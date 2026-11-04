> **REMEDIATION STATUS (2026-11-04): Stage 1, Stage 2 and Stage 3 are NOT
> achieved.** The Stage 1 binaries previously cited were 2.5 KB ExitProcess
> stubs produced by rustc, not compilers. The architecture in section 4 is a
> target, not evidence. The authoritative Component 7 implementation now passes
> JIT, AOT and mutation tests; sequential bootstrap remains blocked. See
> `verification/REMEDIATION-2026-11-04.md`.

# Sajimora Language Capability & Compiler Readiness Audit
**Document ID:** `SJM-AUDIT-2026-P0`  
**Phase:** Phase 0 (Mandatory Compiler Baseline & Readiness Assessment)  
**Status:** FROZEN  

---

## 1. Executive Summary

This document establishes the empirical baseline of the Sajimora compiler (`sjm`) and `.sjm` programming language as of Milestone M5 and A6 completion. It resolves the critical gap identified in the architectural audit: **distinguishing source-level syntax from executable, verified compiler capabilities**.

No module in `sjm-core/` may declare functional parity (L3) or differential behavioral parity (L5) based on compilation alone. All development across Phases 1–8 must adhere to the capabilities, constraints, and architecture documented herein.

---

## 2. Empirical Compiler Toolchain Baseline

### 2.1 Available Toolchain Commands

The Sajimora compiler CLI (`sjm`, package `sajimora-lang-cli`) currently exposes the following verified subcommands:

| Command | Purpose | Verification Status | Backing Engine |
| :--- | :--- | :--- | :--- |
| `sjm check` | Syntactic, type, capability, and intent verification | **Verified** (JSON & Human output) | `sajimora-parser`, `sajimora-hir`, `sajimora-types` |
| `sjm run` | In-process native execution via Cranelift JIT | **Verified** (Exit code returned) | `sajimora-codegen::StandaloneCompiler` |
| `sjm build` | Standalone native binary compilation | **Verified** (Emits `.rs` + `rustc`) | `sajimora-codegen::StandaloneAotEmitter` |
| `sjm parse` | Lossless Concrete Syntax Tree (CST) dump | **Verified** | `sajimora-syntax` (Rowan green/red tree) |
| `sjm symbols` | HIR symbol table and inferred capabilities | **Verified** | `sajimora-hir` database |
| `sjm lock` | Contract hash and wire schema baseline | **Verified** | `sajimora-contract` |
| `sjm expand` | Compile-time AI intent expansion | **Verified** (Fails closed on `E042`) | `sajimora-ai::ExpandEngine` |
| `sjm export-c` | ANSI C99 / C++ C-ABI header export | **Verified** | `sajimora-ffi::c_header` |
| `sjm verify-native` | Two-tier library isolation gate | **Verified** (`InProcess` vs `SubprocessWorker`) | `sajimora-ffi::isolation` |

---

## 3. Language Feature Inventory

### 3.1 Fully Supported Language Features (Demonstrably Implemented)

The existing compiler parses, type-checks, and executes the following constructs:

1. **Top-Level Definitions:**
   - Functions: `to <name> with <param> as <type> -> returns <type>:`
   - Records: `define record <Name>:\n    <field> as <type>`
   - Choices (Enums): `define choices for <Name>:\n    Variant1,\n    Variant2`
   - Services: `define service <Name> using <resource> as <alias> (<capabilities>):`
   - Schemas & Wire Contracts: `define schema <Name> version <v>:`
   - Evolution: `upcast <Name> from <OldName>:` and `downcast`
   - Application Startup: `start application -> returns Int:`

2. **Primitive & Domain Types:**
   - Primitive types: `Int` (i64), `Text` (string reference), `Float` (f64), `Boolean` (bool), `Void`
   - Domain types: `UUID`, `Timestamp`, `Email`
   - Collection type: `List` (backed by runtime `SjmList` with `sjm_list_push`, `sjm_list_len`, `sjm_list_get`)

3. **Expressions & Control Flow:**
   - Binary arithmetic: `+`, `-`, `*`, `/`, `%`
   - Comparisons: `==`, `!=`, `<`, `<=`, `>`, `>=`
   - Conditionals: `if <cond>:\n    ...\notherwise:\n    ...`
   - Immutable bindings: `let <name> be <expr>`
   - Mutable assignment: `set <name> to <expr>`
   - Block returns: `return <expr>`
   - Single-line record literals: `RecordType { field1: val1, field2: val2 }`

4. **Security & Semantic Analysis (Compile-Time):**
   - Affine move semantics and duplicate identifier prevention (`E101`, `E103`, `E105`)
   - Borrow validation and local reference escape prevention (`E106`, `E107`, `E108`, `E109`)
   - Capability gate checking: undeclared resource capabilities rejected at compile time
   - Fail-closed intent gating: `E042` rejects unexpanded `?>` intent blocks

---

### 3.2 Unsupported / Missing Language Features (Critical Constraints)

The following language features are **NOT currently supported** in `.sjm` and must not be used in `sjm-core/` modules:

| Unsupported Feature | Current Behavior / Impact | Required Workaround in `sjm-core/` |
| :--- | :--- | :--- |
| **Multi-line record literals** | Fails with `[Syntax] UnexpectedToken` | All record literals must be formatted strictly on a **single line**: `Type { a: 1, b: 2 }` |
| **Closures / Anonymous Functions** | Parser fails; no closure capture in HIR | Use explicit named top-level or scoped helper functions |
| **Generics / Parametric Polymorphism** | Parser and type-checker reject `<T>` | Use concrete domain types, integer type-tags, or tagged choices |
| **Iterators / For-in Loops** | Parser rejects general iterator loops | Use recursive helper functions or counted integer loops |
| **Dynamic In-Language Crypto** | No native Ed25519 or SHA-256 instructions | Bridge to audited Rust crates via narrow FFI (`ffi/crypto_bridge.sjm`) |
| **In-Language SMT Constraint Solving** | No native Presburger solver in `.sjm` | Utilize Rust `sajimora-solver` reference; defer native implementation |

---

## 4. Bootstrap Compiler Architecture

To achieve true self-hosting without circular dependencies or false parity claims, Sajimora enforces a strict **three-stage bootstrap pipeline**:

```
 ┌─────────────────────────────────────────────────────────┐
 │               Stage 0: Rust Reference Core               │
 │                 (Existing 17 Rust Crates)                │
 └────────────────────────────┬────────────────────────────┘
                              │ Compiles
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │              Stage 1: Native Sajimora Compiler           │
 │       (sjm-core/ compiled into binary by Stage 0)       │
 └────────────────────────────┬────────────────────────────┘
                              │ Compiles
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │            Stage 2: Self-Hosted Sajimora Binary         │
 │   (Stage 1 compiles sjm-core/ producing bit-identical   │
 │        native executable with 0 Rust dependencies)      │
 └─────────────────────────────────────────────────────────┘
```

### 4.1 Stage Invariants
1. **Stage 0 Authority:** The Rust reference implementation remains the source of truth for all semantic checks, cryptographic verification, and type checking until Stage 1 passes all L5 differential tests.
2. **Anti-Circular Boundary:** Stage 1 `.sjm` source code must never assume Stage 2 capabilities. It must compile under Stage 0.
3. **Reproducibility Criterion:** Stage 2 achieves self-hosting when `Stage1(sjm-core) == Stage2(sjm-core)` with matching cryptographic SHA-256 binary digests.

---

## 5. Backend & Code Generation Architecture

### 5.1 Current Backend Assessment
- **JIT Execution (`sjm run`):** Directly implemented using Cranelift (`cranelift-jit`, `cranelift-module`). Translates HIR expressions into Cranelift intermediate representation and executes in-memory. Fast, isolated, zero-HTTP overhead.
- **AOT Build (`sjm build`):** Currently operates via `StandaloneAotEmitter`, which emits a self-contained Rust source file (`.rs`) and invokes the host `rustc` compiler.

### 5.2 Self-Hosting Codegen Path (Phase 8 Requirement)
To eliminate the `rustc` dependency during Milestone C, the `codegen/` subsystem in `sjm-core/` implements:
1. `codegen/ir.sjm`: Lowers high-level AST/HIR into flat, basic-block based three-address code IR.
2. `codegen/backend.sjm`: Target-agnostic instruction selection, virtual register assignment, and spill handling.
3. `codegen/emitter.sjm`: Direct emission of machine code / object format (C-ABI object or PE/ELF binary headers).
4. `codegen/linker.sjm`: Section relocation, symbol resolution, and executable header generation.
5. `codegen/bootstrap.sjm`: Automated Stage 0 → Stage 1 → Stage 2 verification harness.

---

## 6. Cryptography & Native Integration Strategy

Per the architectural audit recommendation, **cryptographic primitives will NOT be rewritten from scratch in `.sjm`**. Reimplementing cryptographic algorithms in unverified new code introduces severe security risks.

The native `.sjm` contracts and security subsystems will interface with audited Rust components through a dedicated narrow FFI bridge:

| Component | Target Location | Implementation Model |
| :--- | :--- | :--- |
| **SHA-256 Digest** | `ffi/crypto_bridge.sjm` | Narrow FFI to Rust `sha2::Sha256` |
| **Ed25519 Verify** | `ffi/crypto_bridge.sjm` | Narrow FFI to Rust `ed25519-dalek::VerifyingKey` |
| **RFC 8785 Canonical JSON** | `contract/canonical.sjm` | Native `.sjm` lexicographic key-sorting algorithm |
| **SMT Presburger Solver** | `verifier/solver.sjm` | Rust reference initially; native `.sjm` deferred to Phase 7 |
| **Ownership Analysis** | `types/ownership.sjm` | Native compile-time analysis pass in `.sjm` (No runtime blocker) |

---

## 7. Phase 0 Audit Conclusion & Approval

- **Language Baseline:** Verified. Construct limitations (single-line records, no generics, no closures) cataloged.
- **Toolchain Baseline:** Verified (`check`, `run`, `build` functional).
- **Backend Architecture:** Formulated and staged across Stages 0, 1, and 2.
- **Crypto Integration:** Narrow FFI bridge approved; zero unverified crypto rewrites.

**Phase 0 is COMPLETE.** Phase 1 implementation is authorized to proceed.

