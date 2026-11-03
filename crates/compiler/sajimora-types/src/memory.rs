use crate::diagnostic::TypeError;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum MemoryRegion {
    /// Ephemeral allocation slab per request context (cursor resets on route exit).
    RequestArena,
    /// Reference-counted region frame shared among child tasks in structured concurrency.
    TaskScopeArena,
    /// Long-lived global state (caches, pools, store).
    ApplicationStore,
}

impl std::fmt::Display for MemoryRegion {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            MemoryRegion::RequestArena => write!(f, "Request Arena"),
            MemoryRegion::TaskScopeArena => write!(f, "Task Scope Arena"),
            MemoryRegion::ApplicationStore => write!(f, "Application Store"),
        }
    }
}

#[derive(Debug, Default)]
pub struct MemoryScopeTracker {
    variable_regions: HashMap<String, MemoryRegion>,
}

impl MemoryScopeTracker {
    pub fn new() -> Self {
        Self {
            variable_regions: HashMap::new(),
        }
    }

    pub fn bind(&mut self, var_name: impl Into<String>, region: MemoryRegion) {
        self.variable_regions.insert(var_name.into(), region);
    }

    pub fn get_region(&self, var_name: &str) -> Option<MemoryRegion> {
        self.variable_regions.get(var_name).copied()
    }

    /// Validates an assignment or store operation.
    /// Values in `RequestArena` or `TaskScopeArena` cannot be assigned into `ApplicationStore`
    /// without explicit `detach()`.
    pub fn verify_assignment(
        &self,
        var_name: &str,
        target_region: MemoryRegion,
        is_detached: bool,
    ) -> Result<(), TypeError> {
        if let Some(origin) = self.get_region(var_name) {
            if origin != MemoryRegion::ApplicationStore
                && target_region == MemoryRegion::ApplicationStore
                && !is_detached
            {
                return Err(TypeError::MemoryEscapeViolation {
                    variable: var_name.to_string(),
                    origin_region: origin.to_string(),
                    target_region: target_region.to_string(),
                });
            }
        }
        Ok(())
    }
}
