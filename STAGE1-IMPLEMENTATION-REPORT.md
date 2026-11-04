# Stage 1 Implementation Report

**Date:** 2026-11-04
**Branch:** `remediation/component7-bootstrap-2026-11-04`
**Protected baseline:** `3db40cc, a1a92d1, aa9c442, 3006f75, 071d524, a747c56, 964c476, 7dbd253`
**Capability audit:** `STAGE1-CAPABILITY-MATRIX.md`
**Artifact/host proposal:** `BOOTSTRAP-REPRODUCIBILITY.md`
**Machine evidence:** `BOOTSTRAP-EVIDENCE.json`

## 1. Verdict

**Stage 1 is BLOCKED. No self-hosting is claimed.**

The repository still has a Rust/Cranelift **Stage 0** toolchain and no genuine Stage 1/2/3 compiler. The blocking condition is not a missing test harness or an unverified hash; it is that Revision 3 cannot express the required system boundary:

1. it cannot read source bytes from a file, stdin, argv, or env (`read env` is parsed but not lowered);
2. it cannot write an artifact to a file or stdout (only an integer exit code);
3. it has no dynamic byte buffer (lists are immutable and fixed; no push/index assignment);
4. it has no native FFI/process API (native library declarations are parsed and ignored);
5. its pure “frontend” modules are fixed test suites, not source-driven compilers;
6. Stage 0 still depends on Rust/Cranelift and can fall back to rustc/rust-lld/MSVC.

Writing a Stage 1 binary under these conditions would be a mock. The milestone therefore stops at the boundary and records concrete evidence, as required by the mission.

## 2. What was protected

No changes were made to the frozen components:

- Component 7 register allocator, CFG liveness, linear scan, spills, ABI lowering, prologue/epilogue.
- Stage 0 ambiguity guard.
- Stage 0 JIT/AOT parity.
- Component 7 mutation harness.
- Encoder implementation.

This milestone adds only audit/report/harness artifacts. The existing bootstrap and anti-circular tests remain fail-closed; they were not weakened.

## 3. Phase 1 — capability audit

Full matrix: `STAGE1-CAPABILITY-MATRIX.md`.

### Executable probes (recorded in `BOOTSTRAP-EVIDENCE.json`)

| Probe | Result | Meaning |
|---|---|---|
| Stage 0 valid program | check 0, program exit 7 | Stage 0 itself works. |
| Stage 0 type error | check 1 | Stage 0 check is fail-closed for ordinary type errors. |
| `read env "PATH" into p; let q be p` | check 0, run fails: `Undefined variable 'p'` | `read env` is parsed but not lowered; there is no source/env input. |
| `sjm_print_int(5)` | check 1: E201 unresolved external function | No user-callable stdout. |
| `sjm_list_push(xs, 3)` | check 1: E201 unresolved external function | No user-callable list growth. |
| `set xs[1] to 3` | check 1: syntax error | Lists are immutable; no index assignment. |
| `import other` | check 1: parse errors; **run still exits 7** | No import form; Stage 0 `run` is fail-open on parse errors. |
| `define native library Kernel32` | check 0, program exit 7; codegen never reads `native_libs` | Native declarations are inert; no extern call syntax. |

### Source evidence

- `StmtDef` has no read variant (`crates/compiler/sajimora-hir/src/hir.rs:234-271`).
- The HIR statement dispatcher has no `ReadEnvStmt` case (`crates/compiler/sajimora-hir/src/lower.rs:982-1066`).
- The parser recognizes `read env` (`parser.rs:1125-1142`) and native libraries (`:452`), but codegen has no `native_libs` reference.
- The only program output is the exit code: JIT returns `execute_startup()`; AOT reduces it to I32 and calls `ExitProcess` (`native_object.rs:602-622`).
- Service builds write a static `RUNNER_TEMPLATE` and invoke `rustc`; user service bodies are not compiled into the server (`build.rs:115-170`).
- Pure lexer/parser/typechecker `start application` bodies are hardcoded test vectors (`pure_lexer.sjm:325`, `pure_parser.sjm:207`, `pure_typechecker.sjm:207`), not source-driven.
- `pure_pipeline.sjm` is non-authoritative and is rejected by the Stage 0 ambiguity guard (ambiguous `.kind` across LexToken/PureSymbol/TypeDesc/ParsedNode).
- Component 7 and the encoder are real, but they consume hand-built IR and produce in-memory code; they are not connected to a parser or artifact IO.

## 4. Phase 2 — why no Stage 1 compiler was written

A viable Stage 1 must compile the same compiler source. Even the smallest such compiler needs:

- arbitrary source input;
- dynamic token/AST/IR/output buffers;
- an artifact output path;
- a real frontend (the current modules are fixed test vectors);
- integration of Component 7/8 with executable image generation.

Rows 1-3 are absent from the language. A toy compiler over embedded/fixed arrays would not compile its own source and would be a mock; it was not created. The correct next step is the minimal host interface in `BOOTSTRAP-REPRODUCIBILITY.md`.

## 5. Phase 3 — artifact boundary

The pure COFF/PE modules can construct byte images in memory, but there is no file write, user stdout, FFI, or executable-memory primitive. The minimum interface proposed is:

- a dynamic `Buffer` type (new/append/get/len/slice);
- `host_read_file(path) -> FileResult` and `host_write_file(path, buffer) -> status`;
- `host_argc`/`host_arg` for `--input`/`--output`/`--report`;
- optional diagnostics via stdout/stderr;
- execution by the harness, not by the compiler.

It is capability-gated (`host.fs.read`, `host.fs.write`) and kept separate from parser/type-checker semantics. Stage 0 may implement it in the Rust runtime; Stage 1/2/3 must implement it through the pure backend/OS calls so the final toolchain stays Rust-free.

## 6. Phase 4/5 — sequential harness and anti-circular status

Harness: `verification/bootstrap/run_bootstrap.py`
Evidence: `BOOTSTRAP-EVIDENCE.json`
Current result: **BLOCKED (exit 2)**.

- Stage 0: PASS (reference only).
- Stage 1: BLOCKED — no `verification/bootstrap/stage1_compiler.exe` or `build-transcript.json`.
- Stage 2/3: BLOCKED — no artifacts or producer transcript.
- Anti-circular: BLOCKED — no real Stage 1 compile transcript; identical-literal hash tests remain deleted.
- Rust independence: BLOCKED — `build.rs` still invokes `NativeObjectCompiler` (Cranelift) and `Command::new("rustc")`.

The harness will not PASS unless it finds a real transcript, verifies every stage artifact hash, executes each Stage compiler on a probe source (expects a working exit-7 artifact), checks distinct generations, checks anti-circular input/output hashes, and sees Rust/linker tools absent from the stage environment. Missing evidence is BLOCKED, never PASS. The current Stage 2/3 checks are fail-closed placeholders; they are activated only after a Stage 1 transcript exists. No hashes are synthesized.

## 7. Phase 6 — regression status

| Gate | Status | Evidence |
|---|---|---|
| Component 7 executable + 8 mutations | **PASS** | `python verification/component7/run_component7_tests.py`: JIT `1048575`, AOT `1048575`, 8/8 mutations detected. |
| Stage 0 JIT/AOT parity | **PASS** | `test_stage0_jit_aot_parity_for_records_and_lists`: both exit 107. |
| Encoder self-tests | **PASS** | `sjm run sjm-core/codegen/pure_x86_emitter.sjm` → 213. |
| Verifier phase8 parse/typecheck | **PASS** | 2 tests pass. |
| Bootstrap sequential test | **BLOCKED (intended)** | `test_stage1_sequential_compilation_evidence_required` fails with explicit blocker. |
| Anti-circular test | **BLOCKED (intended)** | `test_anti_circular_compilation_evidence_required` fails with explicit blocker. |

No existing passing gate regressed.

## 8. Defect and blocker register

| ID | Blocker | Severity | Evidence | Required action |
|---|---|---|---|---|
| B1 | No source input (`read env` not lowered; no read file/stdin/argv) | Critical | Probe `read_env_not_lowered`; HIR has no read stmt | Implement the host file/argv interface, then lower input into `Buffer` |
| B2 | No artifact output (no file write/user stdout/FFI) | Critical | Probes `print_not_user_callable`, `native_library_ignored`; AOT main only `ExitProcess` | Implement `host_write_file`/stdout and persist the Stage 2/3 artifact |
| B3 | No dynamic buffer; lists immutable/fixed | Critical | Probe `index_assignment_rejected`, `list_push_not_user_callable` | Add a `Buffer` type (host/runtime, capability-gated) |
| B4 | No real source-driven frontend in `.sjm` | Critical | `pure_lexer.sjm:325`, `pure_parser.sjm:207`, `pure_typechecker.sjm:207` are fixed tests | Implement lexer/parser/typechecker/IR lowering over `Buffer` |
| B5 | No Stage 1 compiler or sequential transcript | Critical | `BOOTSTRAP-EVIDENCE.json`: stage1/2/3 BLOCKED | Build Stage 1 with Stage 0; run Stage 1→2→3; record transcript |
| B6 | Rust/Cranelift still in Stage 0 build path | High | `build_uses_rustc=true`, `build_uses_cranelift_native_object=true` | Produce a pure Stage 2/3 and prove a clean Rust-free rebuild |
| B7 | Stage 0 `run` ignores parse errors | Medium | `import` probe: check 1, run 7 | Use `sjm check` before every bootstrap execution; consider fixing `run.rs` |
| B8 | No import/module form | Medium | Parser has no import/use form | Assemble a single compiler file or add an approved import mechanism |

## 9. Required sequence to complete the milestone

1. Implement and test the minimal host interface (B1-B3) in Stage 0 and the pure runtime.
2. Implement the real `.sjm` frontend over `Buffer` (B4), starting with the subset used by the compiler source.
3. Integrate Component 7 and the pure emitter/COFF/PE path with file output and execute the emitted PE.
4. Build Stage 1 from compiler source with Stage 0; run Stage 1 on the same source to produce Stage 2; run Stage 2 to produce Stage 3.
5. Record commands, hashes, exit statuses, independent execution and a clean-environment rebuild in the transcript schema.
6. Only then may the bootstrap rows be marked PASS.

## 10. Final statement

The milestone is **not accepted as self-hosting**. Stage 0 → Stage 1, Stage 1 → Stage 2, Stage 2 → Stage 3, independent artifact generation, independent execution, anti-circular verification, clean-environment rebuild and Rust fallback detection are all **BLOCKED**.

The repository does contain a verified Component 7 backend and a fail-closed evidence harness. Those are necessary building blocks, not a bootstrap.

## 11. Foundation update (2026-11-04)

The host-interface and dynamic-memory blockers in the original report are resolved for Stage 0:

- `host_read_file`, `host_write_file`, `host_buf_new/push/len/get/set` are implemented in JIT and Windows AOT.
- The external-file proof (`verification/foundation/foundation_compiler.sjm`) reads a real file, tokenizes into dynamically grown arrays, parses/evaluates, writes an artifact, and reloads it in a separate process under both backends.
- Capability gating (`io.fs.read`/`io.fs.write`), bounds behavior, and Stage 0 parse/type fail-closed behavior are tested.

Status of the original blocker register:

| ID | Original blocker | Current status |
|---|---|---|
| B1 | No source input | **RESOLVED in Stage 0 host** (host_read_file) |
| B2 | No artifact output | **RESOLVED in Stage 0 host** (host_write_file) |
| B3 | No dynamic buffer | **RESOLVED in Stage 0 host** (host_buf_* + AOT growth) |
| B4 | No real source-driven frontend | **BLOCKED** — still required |
| B5 | No Stage 1 compiler/transcript | **BLOCKED** — still required |
| B6 | Rust/Cranelift Stage 0 | **BLOCKED** — pure Stage 1/2/3 runtime still required |
| B7 | Stage 0 run fail-open | **RESOLVED** (run.rs parse/type fail-closed + tests) |
| B8 | No imports | **BLOCKED** — single-file compiler assembly still required |

Stage 1 is **still not implemented**. The foundation removes the infrastructure blockers but does not compile a compiler. See `RUNTIME-CAPABILITY-MATRIX.md`.

