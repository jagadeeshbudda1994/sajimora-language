use crate::diagnostic::TypeError;
use sajimora_hir::{HirType, RecordDef};
use std::collections::HashMap;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum OwnershipState {
    Owned,
    Moved,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BorrowRecord {
    pub borrowed_var: String,
    pub is_mutable: bool,
    pub created_in_scope: usize,
}

#[derive(Debug, Clone)]
pub struct OwnershipTracker<'a> {
    pub states: HashMap<String, OwnershipState>,
    pub borrows: Vec<BorrowRecord>,
    pub records: &'a HashMap<String, RecordDef>,
}

impl<'a> OwnershipTracker<'a> {
    pub fn new(records: &'a HashMap<String, RecordDef>) -> Self {
        Self {
            states: HashMap::new(),
            borrows: Vec::new(),
            records,
        }
    }

    pub fn init_variable(&mut self, name: &str) {
        self.states.insert(name.to_string(), OwnershipState::Owned);
    }

    /// Checks whether reading or accessing `name` is valid.
    pub fn on_access(&self, name: &str) -> Result<(), TypeError> {
        // 1. Check Use-After-Move [E105]
        if let Some(state) = self.states.get(name) {
            if *state == OwnershipState::Moved {
                return Err(TypeError::UseAfterMove {
                    name: name.to_string(),
                    span: None,
                });
            }
        }

        // 2. Check Aliasing XOR Mutability: Cannot access while exclusively borrowed as mutable [E108]
        if self.is_mutably_borrowed(name) {
            return Err(TypeError::CannotBorrowWhileMutBorrowed {
                name: name.to_string(),
                span: None,
            });
        }

        Ok(())
    }

    /// Simulates moving ownership of `name`.
    /// - If `ty` obeys Value Semantics (Copy), it is not moved.
    /// - If `ty` has Single-Owner Semantics (Heap / Non-Copy), it transitions to `Moved`.
    pub fn on_move(&mut self, name: &str, ty: &HirType) -> Result<(), TypeError> {
        self.on_access(name)?;

        // If it is a Copy type, ownership is not transferred (copied by value)
        if ty.is_copy(self.records) {
            return Ok(());
        }

        // Cannot move a value while it is borrowed
        if self.is_borrowed(name) {
            return Err(TypeError::CannotMutateWhileBorrowed {
                name: name.to_string(),
                span: None,
            });
        }

        self.states.insert(name.to_string(), OwnershipState::Moved);
        Ok(())
    }

    /// Registers a borrow of `name`.
    ///
    /// Enforces:
    /// - Use-after-move prevention [E105]
    /// - Aliasing XOR Mutability:
    ///   - Cannot borrow as mutable while immutably borrowed [E107]
    ///   - Cannot borrow or alias while exclusively borrowed as mutable [E108]
    pub fn on_borrow(
        &mut self,
        name: &str,
        is_mutable: bool,
        is_binding_mut: bool,
        scope_id: usize,
    ) -> Result<(), TypeError> {
        // Must not be moved
        if let Some(state) = self.states.get(name) {
            if *state == OwnershipState::Moved {
                return Err(TypeError::UseAfterMove {
                    name: name.to_string(),
                    span: None,
                });
            }
        }

        if is_mutable {
            // Cannot borrow immutable binding as mutable
            if !is_binding_mut {
                return Err(TypeError::ReassignImmutable {
                    name: name.to_string(),
                    span: None,
                });
            }
            // Cannot borrow as mutable while active immutable borrows exist [E107]
            if self.has_immutable_borrows(name) {
                return Err(TypeError::CannotBorrowMutWhileImmutBorrowed {
                    name: name.to_string(),
                    span: None,
                });
            }
            // Cannot borrow as mutable while already mutably borrowed [E108]
            if self.is_mutably_borrowed(name) {
                return Err(TypeError::CannotBorrowWhileMutBorrowed {
                    name: name.to_string(),
                    span: None,
                });
            }
        } else {
            // Immutable borrow: Cannot borrow while exclusively borrowed as mutable [E108]
            if self.is_mutably_borrowed(name) {
                return Err(TypeError::CannotBorrowWhileMutBorrowed {
                    name: name.to_string(),
                    span: None,
                });
            }
        }

        self.borrows.push(BorrowRecord {
            borrowed_var: name.to_string(),
            is_mutable,
            created_in_scope: scope_id,
        });

        Ok(())
    }

    /// Validates mutating / reassigning `name`.
    /// - Reassigning immutable binding is fatal [E103].
    /// - Mutating while borrowed is forbidden [E109].
    /// - Successful reassignment resets ownership to `Owned`.
    pub fn on_mutate(&mut self, name: &str, is_binding_mut: bool) -> Result<(), TypeError> {
        if !is_binding_mut {
            return Err(TypeError::ReassignImmutable {
                name: name.to_string(),
                span: None,
            });
        }

        if self.is_borrowed(name) {
            return Err(TypeError::CannotMutateWhileBorrowed {
                name: name.to_string(),
                span: None,
            });
        }

        // Reassignment reinitializes the value if it was moved
        self.states.insert(name.to_string(), OwnershipState::Owned);
        Ok(())
    }

    /// Releases all borrows created in the popped lexical scope.
    pub fn pop_scope(&mut self, scope_id: usize) {
        self.borrows.retain(|b| b.created_in_scope != scope_id);
    }

    pub fn is_borrowed(&self, name: &str) -> bool {
        self.borrows.iter().any(|b| b.borrowed_var == name)
    }

    pub fn is_mutably_borrowed(&self, name: &str) -> bool {
        self.borrows
            .iter()
            .any(|b| b.borrowed_var == name && b.is_mutable)
    }

    pub fn has_immutable_borrows(&self, name: &str) -> bool {
        self.borrows
            .iter()
            .any(|b| b.borrowed_var == name && !b.is_mutable)
    }
}
