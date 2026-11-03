use crate::diagnostic::{TypeError, TypeWarning};
use sajimora_hir::HirType;
use std::collections::HashMap;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct VariableBinding {
    pub name: String,
    pub ty: HirType,
    pub is_mutable: bool,
    pub scope_id: usize,
    pub is_local_stack: bool,
}

#[derive(Debug, Clone)]
pub struct Scope {
    pub id: usize,
    pub parent: Option<usize>,
    pub bindings: HashMap<String, VariableBinding>,
}

#[derive(Debug, Clone)]
pub struct ScopeManager {
    pub scopes: Vec<Scope>,
    pub current_scope_id: usize,
}

impl Default for ScopeManager {
    fn default() -> Self {
        Self::new()
    }
}

impl ScopeManager {
    pub fn new() -> Self {
        let root = Scope {
            id: 0,
            parent: None,
            bindings: HashMap::new(),
        };
        Self {
            scopes: vec![root],
            current_scope_id: 0,
        }
    }

    pub fn push_scope(&mut self) -> usize {
        let new_id = self.scopes.len();
        let new_scope = Scope {
            id: new_id,
            parent: Some(self.current_scope_id),
            bindings: HashMap::new(),
        };
        self.scopes.push(new_scope);
        self.current_scope_id = new_id;
        new_id
    }

    pub fn pop_scope(&mut self) -> usize {
        let prev_id = self.current_scope_id;
        if let Some(parent) = self.scopes[prev_id].parent {
            self.current_scope_id = parent;
        }
        prev_id
    }

    pub fn current_scope_id(&self) -> usize {
        self.current_scope_id
    }

    /// Declares a variable in the current lexical scope.
    ///
    /// - Rejects duplicate identifiers in the same scope with `TypeError::DuplicateIdentifier` (`[E101]`).
    /// - Emits `TypeWarning::ShadowingOuterBinding` (`[W102]`) if shadowing an identifier from an outer scope.
    pub fn declare_variable(
        &mut self,
        name: &str,
        ty: HirType,
        is_mutable: bool,
        is_local_stack: bool,
    ) -> Result<Option<TypeWarning>, TypeError> {
        let curr = &self.scopes[self.current_scope_id];

        // 1. Same-scope shadowing is a fatal error [E101]
        if curr.bindings.contains_key(name) {
            return Err(TypeError::DuplicateIdentifier {
                name: name.to_string(),
                span: None,
            });
        }

        // 2. Nested-scope shadowing generates a compiler warning [W102]
        let mut warning = None;
        if let Some(parent_id) = curr.parent {
            if self.lookup_from_scope(name, parent_id).is_some() {
                warning = Some(TypeWarning::ShadowingOuterBinding {
                    name: name.to_string(),
                    span: None,
                });
            }
        }

        // 3. Register binding
        let binding = VariableBinding {
            name: name.to_string(),
            ty,
            is_mutable,
            scope_id: self.current_scope_id,
            is_local_stack,
        };
        self.scopes[self.current_scope_id]
            .bindings
            .insert(name.to_string(), binding);

        Ok(warning)
    }

    /// Resolves an identifier starting from the current scope and ascending the lexical tree.
    pub fn lookup(&self, name: &str) -> Option<&VariableBinding> {
        self.lookup_from_scope(name, self.current_scope_id)
    }

    /// Resolves an identifier starting from a given scope ID.
    pub fn lookup_from_scope(&self, name: &str, mut scope_id: usize) -> Option<&VariableBinding> {
        loop {
            let scope = &self.scopes[scope_id];
            if let Some(binding) = scope.bindings.get(name) {
                return Some(binding);
            }
            match scope.parent {
                Some(parent_id) => scope_id = parent_id,
                None => break,
            }
        }
        None
    }
}
