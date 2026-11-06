# Runtime Capability Matrix

**Date:** 2026-11-04
**Scope:** Stage 0 host runtime and dynamic storage foundation. This is **not** a Stage 1 certification.
**Evidence:** `verification/foundation/FOUNDATION-EVIDENCE.json` (14/14 cases).

Classification: **PASS** = implemented and execution-tested; **PARTIAL** = implemented with a documented limit; **BLOCKED** = not available.

| # | Capability | JIT | AOT (Windows) | AOT (Linux) | Status | Evidence / note |
|---|---|---|---|---|---|---|
| 1 | Dynamic byte buffer (`host_buf_new`) | PASS | PASS | BLOCKED | **PASS (Windows)** | `foundation_dynamic.sjm` checks initial length 0. |
| 2 | Growable buffer append (`host_buf_push`) | PASS | PASS | BLOCKED | **PASS (Windows)** | Growth to 1000 elements; AOT capacity doubling via `HeapAlloc`/`RtlMoveMemory`. |
| 3 | Length/index read (`host_buf_len/get`) | PASS | PASS | BLOCKED | **PASS (Windows)** | Indexed reads; safe out-of-bounds get returns 0. |
| 4 | Indexed write (`host_buf_set`) | PASS | PASS | BLOCKED | **PASS (Windows)** | In-place set; OOB returns 1. |
| 5 | External file read (`host_read_file`) | PASS | PASS | BLOCKED | **PASS (Windows)** | Proof reads real `foundation_in.sjm`; returns `[status, bytes...]`. |
| 6 | External file write (`host_write_file`) | PASS | PASS | BLOCKED | **PASS (Windows)** | Proof persists `foundation_out.txt` (`14`). |
| 7 | Separate-process reload | PASS | PASS | BLOCKED | **PASS (Windows)** | `foundation_reload.sjm` exits with the persisted value. |
| 8 | File capability gate | PASS | PASS | BLOCKED | **PASS** | Missing `read files`/`write files` permission ⇒ E201. |
| 9 | Dynamic token arrays | PASS | PASS | BLOCKED | **PASS (Windows)** | Proof tokenizes external source into two growable `List<Int>` arrays. |
| 10 | Dynamic AST/IR arrays | PARTIAL | PARTIAL | BLOCKED | **PARTIAL** | Parallel `List<Int>` arrays are available; no typed record arrays. The feasibility proof parses/evaluates directly; a full AST is future work. |
| 11 | Symbol table | PASS | PASS | BLOCKED | **PASS (Windows)** | Parallel key/value buffers + linear search; update-in-place tested. |
| 12 | Collection iteration | PASS | PASS | BLOCKED | **PASS** | `for` over `host_buf_len` with `host_buf_get`. |
| 13 | Bounds behavior | PASS | PASS | BLOCKED | **PASS** | Safe get/set; raw index OOB aborts 134 in both backends. |
| 14 | Deterministic file behavior | PASS | PASS | BLOCKED | **PASS** | No timestamps/randomness; exact bytes checked. |
| 15 | Explicit errors | PASS | PASS | BLOCKED | **PASS** | Read/write status ints; no silent success. |
| 16 | Capability restrictions | PASS | PASS | BLOCKED | **PASS** | Only declared `io.fs.read/write`; memory builtins require no capability. |
| 17 | No hidden global state | PARTIAL | PARTIAL | BLOCKED | **PARTIAL** | File I/O uses OS cwd/handles; no compiler globals. Raw index abort uses a process exit. |
| 18 | Deterministic cleanup/free | BLOCKED | BLOCKED | BLOCKED | **PARTIAL** | No `host_free`; buffers are reclaimed at process exit. Single-owner rules documented. |
| 19 | Command-line args (`host_argc/arg`) | PASS | PASS | BLOCKED | **PASS** | Implemented via `GetCommandLineA` with quote stripping and bounds check; verified across 4-stage native pipeline. |
| 20 | Raw allocation (`host_alloc/realloc/free`) | NOT EXPOSED | NOT EXPOSED | NOT EXPOSED | **PARTIAL / not required** | Growable buffer is the allocation primitive; no unrestricted pointer API. |
| 21 | Process spawn/exec | PASS | PASS | BLOCKED | **PASS** | Implemented via `CreateProcessA`, `WaitForSingleObject`, `GetExitCodeProcess`, `CloseHandle`. |
| 22 | Stage 0 parse/type fail-closed | PASS | PASS | PASS | **PASS** | `sjm run` now rejects parse/type errors before execution; 5 Rust tests. |
| 23 | Stage 1 compiler | BLOCKED | BLOCKED | BLOCKED | **BLOCKED** | Not implemented; foundation only. |
| 24 | Stage 2/3 self-hosting | BLOCKED | BLOCKED | BLOCKED | **BLOCKED** | No Stage 1. |
| 25 | Rust independence of final compiler | BLOCKED | BLOCKED | BLOCKED | **BLOCKED** | Stage 0 remains Rust/Cranelift; pure runtime host I/O for Stage 1/2/3 not yet implemented. |
| 26 | Clean-environment rebuild | BLOCKED | BLOCKED | BLOCKED | **BLOCKED** | Requires a Stage 1 compiler and transcript. |

## Summary

- **Resolved foundation blockers:** source input, artifact output, separate-process reload, dynamic buffers, growable token/symbol arrays, capability gating, failure statuses, JIT/AOT bounds parity, Stage 0 fail-closed behavior.
- **Remaining Stage 1 blockers:** a real source-driven `.sjm` frontend/compiler, integration with the pure backend/PE path, a pure (non-Rust) Stage 1/2/3 runtime implementation, Linux AOT host I/O, argv/raw allocation if required, and the sequential bootstrap transcript.
- **Not claimed:** Stage 1, Stage 2, Stage 3, or self-hosting.

The foundation is sufficient to begin a genuine source-driven compiler implementation; it is not a compiler.
