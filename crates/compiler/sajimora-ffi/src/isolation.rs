//! Two-Tier Isolation Model for Native Libraries
//!
//! Enforces compile-time and runtime isolation boundaries:
//! • InProcess: Directly loaded with 0 IPC overhead (for trusted crypto / math)
//! • SubprocessWorker: Isolated subprocess worker with capability sandbox

use sajimora_hir::{IsolationKind, SymbolTable};
use std::collections::HashSet;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum NativeExecutionPlan {
    InProcessDirect {
        lib_name: String,
        source_path: String,
    },
    SubprocessIsolated {
        lib_name: String,
        source_path: String,
        sandbox_port: Option<u16>,
    },
}

pub struct NativeLibraryManager;

impl NativeLibraryManager {
    /// Evaluates and plans execution isolation for all declared native libraries in a project
    pub fn plan_native_libraries(
        table: &SymbolTable,
        granted_capabilities: &HashSet<String>,
    ) -> Result<Vec<NativeExecutionPlan>, String> {
        let mut plans = Vec::new();

        for (name, lib) in &table.native_libs {
            // Verify required capabilities against granted set
            for req in &lib.capabilities {
                let cap_str = if let Some(sub) = &req.sub_resource {
                    format!("{}.{}", req.resource, sub)
                } else {
                    req.resource.clone()
                };

                if !granted_capabilities.contains(&cap_str) {
                    return Err(format!(
                        "Native library '{}' requires capability '{}' which has not been granted to this host environment",
                        name, cap_str
                    ));
                }
            }

            match lib.isolation {
                IsolationKind::InProcess => {
                    plans.push(NativeExecutionPlan::InProcessDirect {
                        lib_name: name.clone(),
                        source_path: lib.source.clone(),
                    });
                }
                IsolationKind::SubprocessWorker => {
                    let port = lib
                        .capabilities
                        .iter()
                        .find(|c| {
                            c.resource == "Network" && c.sub_resource.as_deref() == Some("Socket")
                        })
                        .and_then(|c| c.args.iter().find(|(k, _)| k == "port"))
                        .and_then(|(_, v)| v.parse::<u16>().ok());

                    plans.push(NativeExecutionPlan::SubprocessIsolated {
                        lib_name: name.clone(),
                        source_path: lib.source.clone(),
                        sandbox_port: port,
                    });
                }
            }
        }

        Ok(plans)
    }
}
