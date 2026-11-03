//! Cross-Service Graph Engine & Mesh Compatibility Verification
//!
//! Maps inter-service dependencies, shared wire schemas, capability boundaries,
//! and evaluates cross-service evolution invariants across an entire microservice mesh.

use crate::authority::VerdictAuthority;
use crate::envelope::ContractArtifactEnvelope;
use crate::verdict::Verdict;
use sajimora_hir::SymbolTable;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct ServiceNode {
    pub name: String,
    pub file_path: String,
    pub endpoints: Vec<String>,
    pub declared_capabilities: Vec<String>,
    pub provided_schemas: Vec<String>,
    pub referenced_schemas: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct DependencyEdge {
    pub from_service: String,
    pub to_target: String,
    pub kind: String, // "SchemaReference", "SharedCapability"
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct ServiceGraph {
    pub nodes: Vec<ServiceNode>,
    pub edges: Vec<DependencyEdge>,
    pub shared_capabilities: HashMap<String, Vec<String>>,
    pub is_valid: bool,
    pub violations: Vec<String>,
}

pub struct GraphEngine;

impl GraphEngine {
    /// Builds and verifies a multi-service dependency graph from a set of parsed symbol tables
    pub fn build_graph(services: &[(String, &SymbolTable)]) -> ServiceGraph {
        let mut nodes = Vec::new();
        let mut edges = Vec::new();
        let mut shared_caps: HashMap<String, Vec<String>> = HashMap::new();
        let mut violations = Vec::new();

        // 1. Collect all defined schemas across all services
        let mut global_schemas: HashMap<String, String> = HashMap::new(); // schema_name -> defining_service
        for (file_path, table) in services {
            let service_name = table.services.keys().next().cloned().unwrap_or_else(|| {
                std::path::Path::new(file_path)
                    .file_stem()
                    .and_then(|s| s.to_str())
                    .unwrap_or("UnknownService")
                    .to_string()
            });

            for schema_name in table.schemas.keys() {
                if let Some(existing_svc) = global_schemas.get(schema_name) {
                    if existing_svc != &service_name {
                        violations.push(format!(
                            "Schema collision: '{}' is defined in both '{}' and '{}'",
                            schema_name, existing_svc, service_name
                        ));
                    }
                } else {
                    global_schemas.insert(schema_name.clone(), service_name.clone());
                }
            }
        }

        // 2. Build nodes and dependency edges
        for (file_path, table) in services {
            let service_name = table
                .services
                .keys()
                .next()
                .cloned()
                .unwrap_or_else(|| "Service".to_string());

            let mut endpoints = Vec::new();
            let mut declared_capabilities = Vec::new();

            for svc in table.services.values() {
                for cap in &svc.using_capabilities {
                    let cap_name = if let Some(alias) = &cap.alias {
                        format!("{} as {}", cap.resource, alias)
                    } else {
                        cap.resource.clone()
                    };
                    declared_capabilities.push(cap_name.clone());
                    shared_caps
                        .entry(cap.resource.clone())
                        .or_default()
                        .push(service_name.clone());
                }

                for r in &svc.routes {
                    endpoints.push(format!("{} {}", r.method, r.path));
                }
            }

            let provided_schemas: Vec<String> = table.schemas.keys().cloned().collect();
            let mut referenced_schemas = Vec::new();

            // Find schema references in routes
            for svc in table.services.values() {
                for r in &svc.routes {
                    if let Some((_, ty)) = &r.body_param {
                        extract_custom_types(ty, &mut referenced_schemas);
                    }
                    extract_custom_types(&r.return_type, &mut referenced_schemas);
                }
            }
            referenced_schemas.sort();
            referenced_schemas.dedup();

            // Add dependency edges for referenced schemas defined in other services
            for ref_schema in &referenced_schemas {
                if let Some(target_svc) = global_schemas.get(ref_schema) {
                    if target_svc != &service_name {
                        edges.push(DependencyEdge {
                            from_service: service_name.clone(),
                            to_target: target_svc.clone(),
                            kind: format!("SchemaReference({})", ref_schema),
                        });
                    }
                }
            }

            nodes.push(ServiceNode {
                name: service_name,
                file_path: file_path.clone(),
                endpoints,
                declared_capabilities,
                provided_schemas,
                referenced_schemas,
            });
        }

        let is_valid = violations.is_empty();

        ServiceGraph {
            nodes,
            edges,
            shared_capabilities: shared_caps,
            is_valid,
            violations,
        }
    }

    /// Evaluates cross-service contract evolution between current tables and existing locked envelopes
    pub fn verify_mesh_evolution(
        services: &[(String, &SymbolTable)],
        locked_baselines: &HashMap<String, ContractArtifactEnvelope>,
    ) -> Result<(), Vec<String>> {
        let mut violations = Vec::new();

        for (file, table) in services {
            let service_name = table.services.keys().next().cloned().unwrap_or_default();
            let existing = locked_baselines.get(&service_name);

            let verdict = VerdictAuthority::evaluate_evolution(table, existing);
            match verdict {
                Verdict::Pass => {}
                Verdict::Fail(errs) => {
                    for e in errs {
                        violations.push(format!("[{}] Contract Violation: {}", file, e));
                    }
                }
                Verdict::Inconclusive(msg) => {
                    violations.push(format!("[{}] Inconclusive: {}", file, msg));
                }
            }
        }

        if violations.is_empty() {
            Ok(())
        } else {
            Err(violations)
        }
    }
}

fn extract_custom_types(ty: &sajimora_hir::HirType, out: &mut Vec<String>) {
    match ty {
        sajimora_hir::HirType::Custom(name) => out.push(name.clone()),
        sajimora_hir::HirType::Union(left, right) => {
            extract_custom_types(left, out);
            extract_custom_types(right, out);
        }
        sajimora_hir::HirType::Optional(inner) => extract_custom_types(inner, out),
        sajimora_hir::HirType::List(inner) => extract_custom_types(inner, out),
        _ => {}
    }
}
