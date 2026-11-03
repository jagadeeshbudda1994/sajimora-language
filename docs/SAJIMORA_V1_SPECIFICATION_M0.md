# Sajimora v1.0 Language Semantics & Compatibility Specification (M0 Freeze)

> **Document Status:** RATIFIED ARCHITECTURAL SPECIFICATION (M0 FINAL FREEZE)  
> **Target Version:** Sajimora v1.0 GPL  
> **Baseline:** Sajimora v0.5 Microservice & Contract Engine  
> **Invariant:** Zero regression on v0.5 wire contracts, Ed25519 signatures, RFC 8785 canonical hashing, or RequestArena ephemeral memory semantics.

---

## 1. Executive Summary & Semantic Contract

Sajimora v1.0 evolves from a Domain-Specific Systems Language (DSSL) into a General-Purpose Language (GPL) via **Additive Layering**. The compiler pipeline supports two first-class execution models sharing a unified frontend:
1. **Standalone Program Execution:** General-purpose algorithms, CLI tools, scripts, and data processing pipelines executing on a lean, native runtime.
2. **Microservice Service Daemon:** Contract-governed distributed services executing on the high-throughput HTTP/1.1 runtime with O(1) `RequestArena` resets and cryptographic contract enforcement.

---

## 2. Execution, Scoping & Variable Semantics

### 2.1 Lexical Scoping
- All scopes are defined strictly by indentation (`INDENT` and `DEDENT`).
- Variables declared in an outer block are accessible to nested inner blocks.
- **Shadowing Rule:** Declaring a variable with the exact same identifier within the *same* block is a fatal compile-time error (`[E101: Duplicate variable identifier in scope]`). Shadowing in a *nested child block* emits a compiler warning (`[W102: Identifier shadows outer binding]`).

### 2.2 Immutability by Default
- Bindings created with `let` are strictly immutable:
  ```text
  let total be 100
  ```
- Any attempt to reassign an immutable binding causes a fatal error at compile time (`[E103: Cannot reassign immutable binding 'total']`).

### 2.3 Explicit Mutability
- Mutable variables must explicitly declare the `mutable` modifier:
  ```text
  let mutable counter be 0
  set counter to counter + 1
  ```
- Reassignment syntax strictly requires the `set ... to ...` statement form.

### 2.4 Evaluation Order & Evaluation Strategy
- Expressions are evaluated **strictly left-to-right, eager, and deterministic**.
- There is no implicit lazy evaluation. Function parameters are evaluated prior to entering the function body.

### 2.5 Functions & Returns
- Standalone functions are declared using `to <action_name> with <param_list> -> returns <type>:`.
- Non-Void functions require an explicit `return <expr>` statement on all code paths. Reaching the end of a non-Void block without a return is a compile-time fatal error (`[E104: Missing return on execution path]`).
- Void functions exit implicitly at the end of their block or via a bare `return`.

---

## 3. Ownership, Borrowing & Memory Taxonomy

To guarantee memory safety without a garbage collector and without exposing manual lifetime annotations, memory is organized into three distinct tiers:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    SAJIMORA v1.0 MEMORY TAXONOMY                            │
├─────────────────────────────────────────────────────────────────────────────┤
│ 1. Value Semantics (Stack & Registers)                                      │
│    • Applicable to: Int, Float, Boolean, UUID, Timestamp, fixed Records.   │
│    • Semantic: Copied by value on assignment and parameter passing.         │
│    • Allocation: Zero allocation cost; directly on hardware call stack.     │
├─────────────────────────────────────────────────────────────────────────────┤
│ 2. Dynamic Heap Collections (Single-Owner Semantics)                        │
│    • Applicable to: `List of T`, `Map of K to V`, dynamic `Text`.          │
│    • Semantic: Explicit single ownership.                                   │
│    • Assignment: Move semantics (`let b be a` transfers ownership from a).  │
│    • Function Passing: Defaults to borrowed read-only view (`&T`).          │
│    • In-Place Mutation: Requires `mutable` declaration on the owning root.  │
│    • Reclamation: Automatically dropped at end of lexical scope. No GC.    │
│    • Bounds Safety: All indexing operations (`items[i]`) are checked;       │
│      out-of-bounds results in a fail-closed safety panic.                  │
├─────────────────────────────────────────────────────────────────────────────┤
│ 3. Ephemeral Request Arena (Microservice Routes Only)                       │
│    • Applicable to: Microservice HTTP request contexts (`from GET/POST`).   │
│    • Semantic: Ephemeral bump-pointer allocation; O(1) reset with no        │
│      per-object deallocation.                                               │
│    • Boundary: Standalone applications NEVER pay for RequestArena.          │
│    • Escape Rule: Values escaping a route into the application cache MUST   │
│      be explicitly cloned with `detach(v)`.                                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.1 Formal Ownership & Borrowing Rules
1. **Use-After-Move Diagnostic:** Accessing a variable after its ownership has moved produces a fatal compile-time error:
   ```text
   let original be List of Int [1, 2, 3]
   let transferred be original
   print original  # [E105: Use of moved value 'original']
   ```
2. **Aliasing XOR Mutability:** A resource may have either:
   - Any number of concurrent immutable borrows (`&T`), OR
   - Exactly one exclusive mutable borrow (`&mutable T`).
3. **Lexically Bounded Borrow Lifetimes:** Borrows cannot outlive their enclosing lexical block. Returning a borrowed reference to a local stack or block-allocated variable is rejected at compile time (`[E106: Cannot return reference to local stack allocation]`).
4. **Destruction Order:** Local variables are dropped in strict **reverse lexical declaration order (LIFO)** upon exiting their block.

---

## 4. Error Handling vs. Safety Panic Semantics

Sajimora maintains an absolute, formal distinction between **Operational Domain Errors** and **Safety Panics**:

| Condition | Mechanism | Standalone CLI Behavior | Microservice Behavior |
| :--- | :--- | :--- | :--- |
| **Domain / Operational Failure** (User not found, network timeout, validation error) | Explicit Choice Types (`returns User or ApiError`) | Explicit pattern match via `match` or `otherwise` | Route returns HTTP 4xx/5xx mapped from Error variant |
| **Safety Invariant Failure** (Index out-of-bounds, integer overflow, assertion failure) | **Safety Panic** (Fail-Closed) | **Immediate Process Abort** (Exit code 134, zero corruption) | **Request Isolation Unwind**: Aborts current HTTP task, resets `RequestArena`, returns HTTP 500. Worker process survives. |

---

## 5. Transitive Capability & Effect Algebra

Sajimora enforces compile-time security through explicit capabilities. Ambient authority is strictly forbidden.

### 5.1 Capability Determinism & Inference Boundary
To prevent dependencies from silently escalating privilege requirements:
- **Private Functions:** Capabilities are automatically inferred along the local call graph.
- **Public Functions:** **MUST explicitly declare required capabilities** in their function signatures (`to public write_log with msg as Text requires io.fs.write:`).
- **Imported Modules:** Capabilities are strictly checked against declared metadata in the upstream module signature.
- **Application Root:** Must explicitly grant all required capabilities via `with permission to ...`.

### 5.2 Transitive Verification Rule
Every function $F$ has capability set $\text{Cap}(F)$. For any call from $F$ to $G$:
$$\text{Cap}(F) \supseteq \text{Cap}(G)$$
If $G$ requires `io.fs.read` and $F$ does not declare or possess `io.fs.read`, compilation halts with `[E201: Undeclared capability requirement in caller]`.

### 5.3 Standard Capability Hierarchy
```
cap
├── io
│   ├── stdout          # print statements
│   ├── stdin           # ask prompt statements
│   └── fs
│       ├── read        # read text from file
│       └── write       # write text to file
├── net
│   ├── listen          # bind HTTP server
│   └── connect         # outbound network requests
└── db
    ├── read            # database query
    └── write           # database mutation
```

### 5.4 Sandboxed Filesystem Bounds
Declaring `with permission to read files` enforces runtime sandbox invariants:
1. **Path Canonicalization:** All file paths are resolved relative to the sandboxed application directory.
2. **Traversal Prevention:** Paths containing `../` escaping the sandbox root are rejected with a security violation.
3. **Symlink Boundary Checks:** Symlinks pointing outside the project sandbox trigger a runtime error.
4. **Operation Segregation:** `read` cannot mutate; `write` cannot inspect unpermitted paths.

---

## 6. Mixed Standalone & Microservice Projects (Multi-Target Compilation)

A single source repository and shared modules can compile to multiple independent targets:

```text
# math/tax.sjm - Shared pure algorithm
to public calculate tax with amount as Int, rate as Int -> returns Int:
    return (amount * rate) / 100

# service/tax_service.sjm - Microservice endpoint importing shared math
import calculate tax from "../math/tax"
define service TaxService:
    to post calculate from POST "/api/tax" ...
```

### Target Selection:
- **`sjm build --target standalone`**: Compiles pure CLI binaries. Service definitions and HTTP runtimes are completely omitted; Gate 2 is skipped.
- **`sjm build --target service`**: Compiles the high-performance HTTP/DB daemon; activates Gate 2 cryptographic wire-contract verification and RequestArena.

---

## 7. Bounded Iteration & Termination Model

Sajimora enforces structured, bounded iteration:

```text
# Collection iteration
for each item in items:
    print item

# Bounded range iteration
for index from 1 to 100:
    print index
```

### Semantics & Invariants
1. **Finite Collection Iteration:** Iterating over a collection borrows it read-only.
2. **Mutation Prohibition:** Modifying a collection while iterating over it is a fatal compile-time error (`[E301: Cannot mutate collection during active iteration]`).
3. **Range Invariants:** Range boundaries are evaluated once upon loop entry and cannot change during execution.
4. **Optimization Target:** Cranelift automatically vectorizes and unrolls eligible bounded loops as an internal compiler optimization. Vectorization is an optimization target, not a language semantic guarantee.

---

## 8. Module Resolution & Import Semantics

```
my_app/
├── Sajimora.toml
└── src/
    ├── main.sjm
    ├── algorithms/
    │   └── sorting.sjm
    └── models/
        └── user.sjm
```

### Semantics
1. **Visibility:** Top-level declarations are `private` by default. Only declarations marked with `public` can be imported across module boundaries.
2. **Explicit Dependency Graph & Cycle Detection:** The module resolver constructs an explicit dependency DAG prior to Salsa query registration. Cycles halt compilation immediately (`[E050: Cyclic module dependency detected]`).
3. **No Duplicate Imports:** Importing the same module multiple times in a single translation unit is normalized.
4. **Deterministic Initialization:** Modules initialize in topological dependency order.

---

## 9. Capability-Aware Standard Library (`std/`)

The standard library adheres strictly to the capability security model. Standard library functions possess **zero ambient authority**:

```
std/
├── core/
│   ├── types.sjm       # Core primitive aliases and choice types
│   ├── option.sjm      # Optional<T> (Some, None)
│   └── result.sjm      # Result<T, E> (Ok, Error)
├── collections/
│   ├── list.sjm        # List utilities (filter, map, fold, sort)
│   └── map.sjm         # Map utilities (keys, values, merge)
├── io/
│   ├── console.sjm     # requires io.stdout / io.stdin
│   └── filesystem.sjm  # requires io.fs.read / io.fs.write
├── text/
│   └── strings.sjm     # split, trim, regex matching, format
├── math/
│   └── arithmetic.sjm  # abs, min, max, sqrt, trigonometry
└── system/
    └── environment.sjm # requires sys.env.read
```

---

## 10. Gate 1 vs. Gate 2 Verification Boundary

Verification is split cleanly based on **public wire boundaries**:

| AST Construct | Gate 1 (Core Safety) | Gate 2 (Contract Governance) |
| :--- | :--- | :--- |
| Standalone `to fn` | Typecheck, Scopes, Caps | **Skipped** |
| Local `let` binding | Typecheck, Ownership | **Skipped** |
| `define record` | Typecheck, Memory Layout | **Skipped** |
| `for each` loop | Bounds, Mutation Check | **Skipped** |
| `define schema` (internal) | Typecheck, Schema Integrity| **Skipped** |
| `define schema` (public wire)| Typecheck, Schema Integrity| **Evaluated** (Canonical Hash) |
| `define service` | Typecheck, Inferred Caps | **Strictly Enforced** (Ed25519) |
| Route (`from POST ...`) | Typecheck, RequestArena | **Strictly Enforced** (In/Out Invariants) |

---

## 11. Code Generation & Execution Pipeline (Cranelift)

1. **JIT Execution (`sjm run`)**: In-memory native code generation for instant (< 1ms) interactive iteration and development.
2. **AOT Binary Compilation (`sjm build`)**:
   - Emits native `.o` / `.obj` via Cranelift object backend.
   - Links system runtime (C-ABI standard runtime or MSVC/LLD linker).
   - Generates reproducible, stripped standalone binaries.

---

## 12. Section 2.8: Ratified Invariant Matrix (M0 Freeze)

| Invariant | Decision |
| :--- | :--- |
| **Use-After-Move** | Checked at compile-time; produces fatal error `[E105]`. |
| **Borrow Lifetimes** | Lexically bounded; cannot return reference to local stack. |
| **Mutable Borrowing** | Exclusive mutable access (Aliasing XOR Mutability). |
| **Error Propagation** | Explicit choice-based errors; no unchecked exceptions. |
| **Safety Panics** | Fail-closed: Process abort in CLI; request isolation unwind in services. |
| **Capability Inference**| Inferred for private functions; explicitly required on public signatures. |
| **Mixed Targets** | Single source module participates in standalone or service targets via `--target`. |
| **Module Cycles** | Validated via explicit dependency DAG before query execution (`[E050]`). |
| **Arena Reset** | O(1) pointer reset with no per-object deallocation. |
| **Build Output** | JIT for interactive execution; AOT object compilation for release binaries. |
| **Standard Library** | Capability-gated modules with zero ambient authority. |
| **v0.5 Regression** | Permanent golden regression suite in `tests/golden_v05_regression.rs`. |
