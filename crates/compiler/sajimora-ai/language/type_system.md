# Sajimora Type System Specification (Milestone A1)

## 1. Primitive & Structural Types
- **Scalar Primitives:** `Int` (64-bit signed), `Float` (64-bit IEEE 754), `Text` (UTF-8 immutable string), `Boolean` (`true`/`false`).
- **Domain Primitives:** `UUID` (128-bit RFC 4122), `Timestamp` (ISO 8601 UTC microsecond precision).
- **Records:** Nominally declared immutable structs (`define record Point: x as Int, y as Int`).
- **Schemas:** Versioned contract-first models supporting schema evolution clauses (`upcast`, `downcast`).

## 2. Ownership & Invariants
- **Immutability by Default:** Bindings are declared with `let <name> be <expr>`. Mutable variables require `let mutable <name> be <expr>` (violation triggers `[E103]`).
- **Affine Ownership:** Values are moved unless explicitly copied. Use-after-move triggers `[E105]`.
- **Borrowing Rule:** Exclusive mutable borrowing XOR shared immutable borrowing (`[E107]`, `[E108]`).
- **Local Stack Escape Prevention:** Returning borrowed references to local stack frames is rejected (`[E106]`).

## 3. Explicit Capability Model
- Every external side-effect (database IO, network socket, mailer) requires explicit capability declaration on the enclosing service:
  ```sajimora
  define service UserService using database as db (read, write), mailer as mail (send):
  ```
- Any route invoking an undeclared capability fails at compilation time (`sjm::security::undeclared_capability`).

