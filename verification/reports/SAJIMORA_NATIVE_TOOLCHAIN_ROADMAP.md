# Sajimora Native Toolchain Roadmap

**Document Version:** 1.0  
**Author:** Principal Compiler Architect & Programming Language Runtime Engineer  
**Target:** Full Native Independence (LEVEL 3 $\rightarrow$ LEVEL 4)  
**Date:** November 6, 2026  

---

## Roadmap Overview

Following the successful demonstration of **LEVEL 2 — Rust-Independent Compiler** (achieving self-hosting, reproducible fixed points, and clean-room bootstrap without Rust or Cranelift), this roadmap defines the sequential milestones to elevate Sajimora into a fully autonomous, independent programming language toolchain and development platform.

```mermaid
flowchart LR
    L2["Level 2: Current State<br/>(Rust-Independent Compiler)"] --> P0["P0: Independence Blockers<br/>(Unified Native Driver)"]
    P0 --> P1["P1: Toolchain Completeness<br/>(Imports & Multi-File)"]
    P1 --> P2["P2: Developer Experience<br/>(Native CLI & Diagnostics)"]
    P2 --> P3["P3: Ecosystem Maturity<br/>(Package Manager & Registry)"]
```

---

## P0: Independence Blockers (Path to LEVEL 3)

The single critical architectural blocker preventing Sajimora from claiming LEVEL 3 is the reliance on external driver scripts (PowerShell/Python) to coordinate the four compiler stages.

### P0.1 — Unified In-Memory Native Compiler Driver (`sjm-compile`)
* **Objective:** Merge `frontend.sjm`, `checker.sjm`, `c7_lower.sjm`, and `c7_native.sjm` into a single standalone native binary executable.
* **Scope:**
  - Eliminate disk serialization of intermediate `tokens.txt`, `ast.txt`, `types.txt`, and `c7ir.txt`.
  - Pass AST, type tables, and C7 IR data structures directly through memory cursors in the 128 MiB arena.
  - Provide a standard command-line interface: `sjm.exe <input.sjm> -o <output.exe>`.
* **Dependencies:** In-memory IR representation; Windows Win32 CLI argument parsing stub.
* **Verification Criteria:**
  - Compile `build64.sjm` $\rightarrow$ `app.exe` with a single command on bare-metal Windows with zero external scripts.
  - Compile the unified compiler itself, proving Stage 2 $\rightarrow$ Stage 3 bit-for-bit identity.
* **Estimated Complexity:** Medium (3–5 engineering days).

### P0.2 — Native Process Spawning & I/O Runtime
* **Objective:** Provide basic system interfaces in native `.sjm` without relying on host harnesses.
* **Scope:**
  - Add Win32 `ReadFile`, `WriteFile`, `GetCommandLineW`, and `ExitProcess` platform bindings to the PE import table.
  - Enable compiler executables to read arbitrary input filenames specified on the command line.
* **Dependencies:** PE Import Address Table (IAT) generator in `pure_pe_linker.sjm`.
* **Verification Criteria:** Compile any file from any directory path passed as a CLI argument.
* **Estimated Complexity:** Low (2 engineering days).

---

## P1: Toolchain Completeness

### P1.1 — Language-Level `import` and Multi-File Support
* **Objective:** Enable `.sjm` programs to import other `.sjm` files, eliminating code duplication across compiler modules.
* **Scope:**
  - Lexer & parser support for `import "<path.sjm>"` or `use <module>`.
  - Frontend file-system loader loading imported source buffers into the arena.
  - AST symbol resolution and namespace merging.
* **Dependencies:** P0.2 (Native File I/O).
* **Verification Criteria:** Split `c7_native.sjm` so it imports shared definitions from `pure_ir.sjm` without duplicating records.
* **Estimated Complexity:** High (5–8 engineering days).

### P1.2 — Multi-Object COFF Linker & C-ABI FFI
* **Objective:** Support linking multiple `.obj` files and calling external C dynamic libraries.
* **Scope:**
  - Emit COFF relocatable object files (`.obj`) in addition to complete PE executables.
  - Parse COFF import libraries (`.lib`) to resolve external symbol RVAs.
  - Add native calling conventions for variable arguments and dynamic library loading (`LoadLibraryA`/`GetProcAddress`).
* **Dependencies:** P0.1.
* **Verification Criteria:** Successfully compile and link a Sajimora application that calls an external C library (e.g. SQLite or Raylib).
* **Estimated Complexity:** High (8–12 engineering days).

---

## P2: Developer Experience (Path to LEVEL 4)

### P2.1 — Native Diagnostic & Error Reporting Engine
* **Objective:** Replace numeric error exit codes (e.g., `STATUS 1`) with human-readable source code snippets and span highlights.
* **Scope:**
  - Lossless source span tracking from AST tokens down to machine instructions.
  - Colorized terminal diagnostic printer displaying line, column, and caret indicators.
* **Dependencies:** P0.1.
* **Verification Criteria:** Emit formatted source-annotated compiler diagnostics directly to Windows console `stderr`.
* **Estimated Complexity:** Low–Medium (3 engineering days).

### P2.2 — Native Test Runner (`sjm test`)
* **Objective:** Provide built-in unit and contract testing directly within the native toolchain.
* **Scope:**
  - Discover `test` blocks within `.sjm` files.
  - Execute test fixtures natively in memory, reporting assertion outcomes and test metrics.
* **Dependencies:** P0.1, P1.1.
* **Verification Criteria:** Execute the Foundation test suite using `sjm.exe test` without Python harnesses.
* **Estimated Complexity:** Medium (4 engineering days).

---

## P3: Ecosystem Maturity

### P3.1 — Native Package Manifest & Lockfile (`sjm.toml` / `contract.lock`)
* **Objective:** Formal package management for third-party libraries and dependencies.
* **Scope:**
  - Implement a package manifest parser (`sjm.toml`) defining metadata, entrypoints, and dependencies.
  - Cryptographic dependency lockfile (`contract.lock`) recording SHA-256 digests of resolved package archives.
  - Automated workspace dependency graph solver.
* **Dependencies:** P1.1 (Multi-File Imports).
* **Verification Criteria:** Build a multi-package application with transitive dependencies verified via cryptographic lockfile.
* **Estimated Complexity:** High (10–15 engineering days).

### P3.2 — Decentralized / Git Package Registry
* **Objective:** Distributed package distribution and publishing.
* **Scope:**
  - Git-based dependency fetching over HTTPS.
  - Offline package vendor caching (`vendor/` directory).
  - Cryptographic publisher signature validation using Ed25519 public keys.
* **Dependencies:** P3.1.
* **Verification Criteria:** Fetch, verify, and compile an external Sajimora package hosted on a remote Git repository.
* **Estimated Complexity:** High (10–14 engineering days).

---

## Milestone Summary Matrix

| Milestone | Key Deliverable | Target Level | Complexity | Estimated Effort |
| :--- | :--- | :--- | :--- | :--- |
| **P0.1** | Unified In-Memory Compiler (`sjm-compile`) | **LEVEL 3** | Medium | 3–5 Days |
| **P0.2** | Native Win32 CLI & File I/O Runtime | **LEVEL 3** | Low | 2 Days |
| **P1.1** | Language-Level `import` & Multi-File | **LEVEL 3+** | High | 5–8 Days |
| **P1.2** | COFF Linker & C-ABI FFI | **LEVEL 3+** | High | 8–12 Days |
| **P2.1** | Native Visual Diagnostic Engine | **LEVEL 4** | Low–Medium | 3 Days |
| **P2.2** | Native Test Runner (`sjm test`) | **LEVEL 4** | Medium | 4 Days |
| **P3.1** | Manifest & Cryptographic Lockfile | **LEVEL 4** | High | 10–15 Days |
| **P3.2** | Decentralized Git Package Registry | **LEVEL 4** | High | 10–14 Days |
