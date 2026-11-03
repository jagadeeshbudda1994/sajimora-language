use miette::{Diagnostic, SourceSpan};
use thiserror::Error;

#[derive(Error, Debug, Diagnostic, Clone, PartialEq, Eq)]
pub enum TypeError {
    #[error("Type mismatch: expected {expected}, found {found}")]
    #[diagnostic(code(sjm::types::mismatch))]
    TypeMismatch {
        expected: String,
        found: String,
        #[label("this expression has type {found}")]
        span: Option<SourceSpan>,
    },

    #[error("Unknown type '{name}' is not defined in scope")]
    #[diagnostic(code(sjm::types::unknown_type))]
    UnknownType {
        name: String,
        #[label("referenced here")]
        span: Option<SourceSpan>,
    },

    #[error("Duplicate variable identifier in scope [E101]: variable '{name}' is already defined in this block")]
    #[diagnostic(
        code(sjm::scope::duplicate_identifier),
        help("Choose a distinct identifier for this variable or remove the redeclaration.")
    )]
    DuplicateIdentifier {
        name: String,
        #[label("duplicate definition")]
        span: Option<SourceSpan>,
    },

    #[error("Cannot reassign immutable binding [E103]: binding '{name}' was declared immutable")]
    #[diagnostic(
        code(sjm::mutability::reassign_immutable),
        help("Declare the binding with 'let mutable {name}' to allow reassignment.")
    )]
    ReassignImmutable {
        name: String,
        #[label("immutable binding")]
        span: Option<SourceSpan>,
    },

    #[error("Missing return on execution path [E104]: function '{function}' declares return type '{expected_return}' but does not return a value on all paths")]
    #[diagnostic(
        code(sjm::types::missing_return),
        help("Ensure every execution path terminates with an explicit 'return <value>'.")
    )]
    MissingReturn {
        function: String,
        expected_return: String,
        span: Option<SourceSpan>,
    },

    #[error(
        "Use of moved value [E105]: variable '{name}' was previously moved and is no longer valid"
    )]
    #[diagnostic(
        code(sjm::ownership::use_after_move),
        help("Value was moved to another owner; consider cloning or borrowing.")
    )]
    UseAfterMove {
        name: String,
        #[label("use of moved value")]
        span: Option<SourceSpan>,
    },

    #[error("Cannot return reference to local stack allocation [E106]: reference to local variable '{name}' cannot escape its enclosing scope")]
    #[diagnostic(
        code(sjm::borrowing::local_escape),
        help("Return by value instead of returning a borrowed reference to local memory.")
    )]
    LocalReferenceEscape {
        name: String,
        #[label("escapes enclosing scope")]
        span: Option<SourceSpan>,
    },

    #[error("Exclusive mutable borrowing violation [E107]: cannot borrow '{name}' as mutable because it is already borrowed as immutable")]
    #[diagnostic(
        code(sjm::borrowing::aliasing_mutability_conflict),
        help("Ensure all immutable borrows have ended before creating a mutable borrow.")
    )]
    CannotBorrowMutWhileImmutBorrowed {
        name: String,
        #[label("already borrowed immutably")]
        span: Option<SourceSpan>,
    },

    #[error("Exclusive mutable borrowing violation [E108]: cannot access or borrow '{name}' because it is already exclusively borrowed as mutable")]
    #[diagnostic(
        code(sjm::borrowing::exclusive_borrow_conflict),
        help("Ensure exclusive mutable borrow has ended before borrowing or reading again.")
    )]
    CannotBorrowWhileMutBorrowed {
        name: String,
        #[label("already borrowed mutably")]
        span: Option<SourceSpan>,
    },

    #[error("Borrow conflict [E109]: cannot mutate '{name}' because active borrows exist")]
    #[diagnostic(
        code(sjm::borrowing::mutation_during_borrow),
        help("Ensure all active borrows have ended before modifying this value.")
    )]
    CannotMutateWhileBorrowed {
        name: String,
        #[label("active borrow exists")]
        span: Option<SourceSpan>,
    },

    #[error("Mutation during iteration violation [E301]: cannot mutate collection '{name}' during active iteration")]
    #[diagnostic(
        code(sjm::loops::mutate_during_iteration),
        help(
            "Do not reassign or mutate a collection while a 'for each' loop is iterating over it."
        )
    )]
    CannotMutateDuringIteration {
        name: String,
        #[label("active iteration in progress")]
        span: Option<SourceSpan>,
    },

    #[error("Control flow violation [E302]: break statement used outside of loop context")]
    #[diagnostic(
        code(sjm::control_flow::break_outside_loop),
        help("Remove the 'break' statement or place it inside a 'for' loop.")
    )]
    BreakOutsideLoop {
        #[label("break outside loop")]
        span: Option<SourceSpan>,
    },

    #[error("Control flow violation [E302]: continue statement used outside of loop context")]
    #[diagnostic(
        code(sjm::control_flow::continue_outside_loop),
        help("Remove the 'continue' statement or place it inside a 'for' loop.")
    )]
    ContinueOutsideLoop {
        #[label("continue outside loop")]
        span: Option<SourceSpan>,
    },

    #[error("Undeclared capability: route requires '{capability}', but service only declared '{declared}'")]
    #[diagnostic(
        code(sjm::security::undeclared_capability),
        help("Add '{capability}' to the service declaration: 'using ...'")
    )]
    UndeclaredCapability {
        capability: String,
        declared: String,
        service: String,
        route: String,
    },

    #[error("Undeclared capability requirement [E201]: '{caller}' requires capability '{capability}', but does not declare or possess it")]
    #[diagnostic(
        code(sjm::security::undeclared_capability_caller),
        help("Add 'requires {capability}' to the public function declaration or grant permission at application root.")
    )]
    UndeclaredCapabilityCaller {
        caller: String,
        capability: String,
        callee: Option<String>,
        span: Option<SourceSpan>,
    },

    #[error("Security violation [E202]: sandboxed filesystem access violation: {message}")]
    #[diagnostic(
        code(sjm::security::directory_traversal),
        help("File paths must remain strictly within the sandboxed application directory and cannot contain '../' traversal components.")
    )]
    DirectoryTraversalSecurityViolation {
        message: String,
        span: Option<SourceSpan>,
    },

    #[error("Memory region violation [E031]: ephemeral value '{variable}' from Request Arena cannot escape into Application Store without explicit 'detach()'")]
    #[diagnostic(
        code(sjm::memory::escape_violation),
        help("Wrap the assignment with 'detach({variable})' to perform a verified deep copy into long-lived memory.")
    )]
    MemoryEscapeViolation {
        variable: String,
        origin_region: String,
        target_region: String,
    },
}

#[derive(Error, Debug, Diagnostic, Clone, PartialEq, Eq)]
pub enum TypeWarning {
    #[error("Identifier shadows outer binding [W102]: variable '{name}' shadows an existing binding in an outer scope")]
    #[diagnostic(
        code(sjm::scope::shadowing_warning),
        help("Consider renaming '{name}' to avoid shadowing the outer binding.")
    )]
    ShadowingOuterBinding {
        name: String,
        #[label("shadows outer binding")]
        span: Option<SourceSpan>,
    },

    #[error("Unreachable code [W103]: statement immediately follows an unconditional return")]
    #[diagnostic(
        code(sjm::control_flow::unreachable_code),
        help("Remove unreachable statements after return.")
    )]
    UnreachableCode {
        #[label("unreachable statement")]
        span: Option<SourceSpan>,
    },
}
