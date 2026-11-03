//! Salsa Symbol-Table Grounding & Domain Synthesis
//!
//! Grounding maps extracted intent slots against the Salsa incremental Symbol Table:
//! • Matches entity 'User' ──► Existing `schema User version 2`
//! • Matches 'db'          ──► Existing `using database as db (read, write)`
//! • Applies canonical REST conventions and strongly-typed error variants.

use crate::slot_tagger::{IntentAction, IntentSlots};
use sajimora_hir::{HirType, PrimitiveType, SymbolTable};

pub struct Grounder;

impl Grounder {
    /// Grounds intent slots using the symbol table and synthesizes canonical .sjm source lines.
    pub fn ground_and_synthesize(
        slots: &IntentSlots,
        table: &SymbolTable,
    ) -> Result<String, String> {
        // 1. Resolve Entity / Schema
        let (schema_name, matched_schema) = table
            .schemas
            .iter()
            .find(|(name, _)| name.eq_ignore_ascii_case(&slots.entity))
            .map(|(name, s)| (name.clone(), Some(s)))
            .unwrap_or_else(|| {
                let capitalized = if !slots.entity.is_empty() {
                    let mut c = slots.entity.chars();
                    match c.next() {
                        None => String::new(),
                        Some(f) => f.to_uppercase().collect::<String>() + c.as_str(),
                    }
                } else {
                    "Entity".to_string()
                };
                (capitalized, None)
            });

        let entity_lower = schema_name.to_lowercase();

        // 2. Resolve Primary Parameter (e.g. id) and Type
        let param_name = slots.param_name.clone().unwrap_or_else(|| "id".to_string());
        let param_type = if let Some(ref t) = slots.param_type {
            t.clone()
        } else if let Some(schema) = matched_schema {
            schema
                .fields
                .iter()
                .find(|f| f.name == param_name)
                .map(|f| match &f.ty {
                    HirType::Primitive(PrimitiveType::UUID) => "UUID".to_string(),
                    HirType::Primitive(PrimitiveType::Int) => "Int".to_string(),
                    HirType::Primitive(PrimitiveType::Text) => "Text".to_string(),
                    _ => "UUID".to_string(),
                })
                .unwrap_or_else(|| "UUID".to_string())
        } else {
            "UUID".to_string()
        };

        // 3. Resolve Target Storage (e.g. db.users)
        let storage = if let Some(ref s) = slots.target_storage {
            s.clone()
        } else {
            // Find active service database alias
            let db_alias = table
                .services
                .values()
                .flat_map(|s| s.using_capabilities.iter())
                .find(|c| c.resource == "database")
                .and_then(|c| c.alias.clone())
                .unwrap_or_else(|| "db".to_string());
            format!("{}.{}s", db_alias, entity_lower)
        };

        // 4. Resolve Error Definition & Variant
        let (error_name, error_variant, error_message) =
            if let Some((name, err_def)) = table.errors.iter().next() {
                let status = slots.error_status.unwrap_or_else(|| match slots.action {
                    IntentAction::Get | IntentAction::Find => 404,
                    IntentAction::Create => 409,
                    _ => 404,
                });

                let variant = err_def
                    .variants
                    .iter()
                    .find(|v| v.status_code == status)
                    .map(|v| v.name.clone())
                    .unwrap_or_else(|| {
                        if status == 404 {
                            "NotFound".to_string()
                        } else if status == 409 {
                            "Conflict".to_string()
                        } else {
                            err_def
                                .variants
                                .first()
                                .map(|v| v.name.clone())
                                .unwrap_or_else(|| "NotFound".to_string())
                        }
                    });

                let msg = if status == 404 {
                    format!("\"{} not found\"", schema_name)
                } else if status == 409 {
                    format!("\"{} already exists\"", schema_name)
                } else {
                    format!("\"Error processing {}\"", schema_name)
                };

                (name.clone(), variant, msg)
            } else {
                (
                    "ApiError".to_string(),
                    if slots.error_status == Some(409) {
                        "Conflict".to_string()
                    } else {
                        "NotFound".to_string()
                    },
                    format!("\"{} not found\"", schema_name),
                )
            };

        // 5. Synthesize Route Code
        match slots.action {
            IntentAction::Get | IntentAction::Find => {
                let path = slots.route_path.clone().unwrap_or_else(|| {
                    format!(
                        "\"/api/{}s/{{{}: {}}}\"",
                        entity_lower, param_name, param_type
                    )
                });

                // If path did not specify type in {id}, ground it
                let typed_path = if path.contains(&format!("{{{}}}", param_name)) {
                    path.replace(
                        &format!("{{{}}}", param_name),
                        &format!("{{{}: {}}}", param_name, param_type),
                    )
                } else {
                    path
                };

                let method = slots
                    .http_method
                    .clone()
                    .unwrap_or_else(|| "GET".to_string());

                let code = format!(
                    "to get {} from {} {} -> returns {} or {}:\n    find record in {} where {} is {} into found_{}\n        otherwise fail with {}.{}({})\n\n    return found_{}",
                    entity_lower,
                    method,
                    typed_path,
                    schema_name,
                    error_name,
                    storage,
                    param_name,
                    param_name,
                    entity_lower,
                    error_name,
                    error_variant,
                    error_message,
                    entity_lower
                );
                Ok(code)
            }
            IntentAction::Create => {
                let path = slots
                    .route_path
                    .clone()
                    .unwrap_or_else(|| format!("\"/api/{}s\"", entity_lower));

                let method = slots
                    .http_method
                    .clone()
                    .unwrap_or_else(|| "POST".to_string());

                let code = format!(
                    "to create {} from {} {} with body as {} -> returns {} or {}:\n    save body into {} as saved_{}\n        otherwise fail with {}.{}({})\n\n    return saved_{}",
                    entity_lower,
                    method,
                    path,
                    schema_name,
                    schema_name,
                    error_name,
                    storage,
                    entity_lower,
                    error_name,
                    error_variant,
                    error_message,
                    entity_lower
                );
                Ok(code)
            }
            _ => {
                // Generic route fallback
                let path = slots
                    .route_path
                    .clone()
                    .unwrap_or_else(|| format!("\"/api/{}s\"", entity_lower));
                let method = slots
                    .http_method
                    .clone()
                    .unwrap_or_else(|| "GET".to_string());

                let code = format!(
                    "to handle_{} from {} {} -> returns {} or {}:\n    find record in {} where {} is {} into found_{}\n        otherwise fail with {}.{}({})\n\n    return found_{}",
                    entity_lower,
                    method,
                    path,
                    schema_name,
                    error_name,
                    storage,
                    param_name,
                    param_name,
                    entity_lower,
                    error_name,
                    error_variant,
                    error_message,
                    entity_lower
                );
                Ok(code)
            }
        }
    }
}
