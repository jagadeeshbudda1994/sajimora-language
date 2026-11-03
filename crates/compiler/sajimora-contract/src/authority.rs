use crate::canonical::compute_canonical_digest;
use crate::envelope::{
    ContractArtifactEnvelope, EndpointSnapshot, FieldSnapshot, ManifestContent, SchemaSnapshot,
    ServiceSnapshot,
};
use crate::verdict::{ContractViolation, Verdict};
use sajimora_hir::{HirType, SymbolTable};
use std::collections::{BTreeMap, HashSet};

pub struct VerdictAuthority;

impl VerdictAuthority {
    /// Compares the active HIR `SymbolTable` against a previous `ContractArtifactEnvelope`.
    /// Enforces bidirectional algebraic invariants:
    /// 1. Inbound Upcast: Added fields without default values must have an upcast block.
    /// 2. Outbound Downcast: Removed or renamed fields must have a downcast block.
    pub fn evaluate_evolution(
        table: &SymbolTable,
        previous_envelope: Option<&ContractArtifactEnvelope>,
    ) -> Verdict {
        let envelope = match previous_envelope {
            Some(e) => {
                // First verify the previous envelope's integrity before trusting its content
                if !e.verify_integrity() {
                    return Verdict::Inconclusive(
                        "Stored contract artifact envelope has been tampered with: SHA-256 digest mismatch!".to_string(),
                    );
                }
                e
            }
            None => {
                // First build: no previous contract envelope exists, baseline passes
                return Verdict::Pass;
            }
        };

        let lock_schemas = &envelope.manifest.schemas;
        let mut violations = Vec::new();

        for (schema_name, current_schema) in &table.schemas {
            if let Some(prev_schema) = lock_schemas.get(schema_name) {
                let current_ver = current_schema.version.unwrap_or(1);
                let prev_ver = prev_schema.version;

                if current_ver > prev_ver {
                    let current_fields: HashSet<String> = current_schema
                        .fields
                        .iter()
                        .map(|f| f.name.clone())
                        .collect();
                    let prev_fields: HashSet<String> = prev_schema.fields.keys().cloned().collect();

                    // 1. Inbound Check: Newly added fields
                    for field in &current_schema.fields {
                        let is_new = !prev_fields.contains(&field.name);
                        let has_default = field.default_val.is_some();
                        let is_optional = matches!(field.ty, HirType::Optional(_));

                        if is_new && !has_default && !is_optional {
                            let covered_in_upcast = current_schema.upcasts.iter().any(|u| {
                                u.from_version == prev_ver
                                    && u.assignments.iter().any(|(t, _)| t == &field.name)
                            });

                            let covered_by_alias = field
                                .alias
                                .as_ref()
                                .map(|a| {
                                    a.in_version == prev_ver
                                        && prev_fields.contains(&a.previous_name)
                                })
                                .unwrap_or(false);

                            if !covered_in_upcast && !covered_by_alias {
                                violations.push(ContractViolation::MissingInboundUpcast {
                                    schema: schema_name.clone(),
                                    field: field.name.clone(),
                                    previous_version: prev_ver,
                                });
                            }
                        }
                    }

                    // 2. Outbound Check: Removed or renamed fields
                    for prev_field_name in &prev_fields {
                        let still_present = current_fields.contains(prev_field_name);
                        if !still_present {
                            let covered_in_downcast = current_schema.downcasts.iter().any(|d| {
                                d.to_version == prev_ver
                                    && d.assignments.iter().any(|(t, _)| t == prev_field_name)
                            });

                            if !covered_in_downcast {
                                violations.push(ContractViolation::MissingOutboundDowncast {
                                    schema: schema_name.clone(),
                                    field: prev_field_name.clone(),
                                    previous_version: prev_ver,
                                });
                            }
                        }
                    }
                }
            }
        }

        if violations.is_empty() {
            Verdict::Pass
        } else {
            Verdict::Fail(violations)
        }
    }

    /// Creates and cryptographically seals a canonical `ContractArtifactEnvelope` from the `SymbolTable`.
    pub fn create_envelope(
        table: &SymbolTable,
        repository_id: impl Into<String>,
        service_id: impl Into<String>,
        deployment_seq: u64,
    ) -> ContractArtifactEnvelope {
        let mut schemas = BTreeMap::new();
        let mut services = BTreeMap::new();

        // 1. Snapshot Schemas
        for (name, s) in &table.schemas {
            let mut fields = BTreeMap::new();
            for f in &s.fields {
                let optional = matches!(f.ty, HirType::Optional(_));
                let alias_str = f
                    .alias
                    .as_ref()
                    .map(|a| format!("{}@v{}", a.previous_name, a.in_version));
                fields.insert(
                    f.name.clone(),
                    FieldSnapshot {
                        name: f.name.clone(),
                        ty: format!("{:?}", f.ty),
                        optional,
                        has_default: f.default_val.is_some(),
                        alias: alias_str,
                    },
                );
            }

            let fields_json = serde_json::to_value(&fields).unwrap_or_default();
            let sha256_hash = compute_canonical_digest(&fields_json);

            schemas.insert(
                name.clone(),
                SchemaSnapshot {
                    name: name.clone(),
                    version: s.version.unwrap_or(1),
                    fields,
                    sha256_hash,
                },
            );
        }

        // 2. Snapshot Services & Endpoints
        for (name, svc) in &table.services {
            let mut endpoints = Vec::new();
            for r in &svc.routes {
                endpoints.push(EndpointSnapshot {
                    name: r.name.clone(),
                    method: r.method.clone(),
                    path: r.path.clone(),
                    return_type: format!("{:?}", r.return_type),
                    capabilities: r.inferred_capabilities.clone(),
                });
            }

            let declared_caps = svc
                .using_capabilities
                .iter()
                .map(|c| c.alias.clone().unwrap_or_else(|| c.resource.clone()))
                .collect();

            services.insert(
                name.clone(),
                ServiceSnapshot {
                    name: name.clone(),
                    capabilities: declared_caps,
                    endpoints,
                },
            );
        }

        let manifest = ManifestContent { schemas, services };
        let mut envelope =
            ContractArtifactEnvelope::new(repository_id, service_id, deployment_seq, manifest);
        envelope
            .seal()
            .expect("Failed to seal contract artifact envelope");
        envelope
    }
}
