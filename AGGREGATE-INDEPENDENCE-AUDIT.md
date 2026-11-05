# Aggregate Independence Audit

**Date:** 2026-11-05
**Scope:** records/lists/strings/host runtime/native backend work in this
phase. **Result: PASS for artifact independence; the bootstrap chain is not
claimed.**

## 1. Backend independence

- All production compilation after the Stage 0 host is performed by `.sjm`
  code: `frontend.sjm`, `checker.sjm`, `c7_lower.sjm`, `pure_regalloc.sjm`,
  `pure_x86_emitter.sjm`, `c7_native_driver.sjm`.
- Generated PE artifacts contain no Rust, Cranelift, stage or interpreter
  strings. The `no_forbidden_strings` gate is true for all 205 corpus
  artifacts (`run_native_tests.py`).
- Imports are `kernel32!ExitProcess` for scalar/aggregate artifacts and
  `kernel32!ExitProcess/CreateFileA/GetFileSizeEx/ReadFile/WriteFile/CloseHandle`
  for modules that call the file builtins. No CRT, no Rust runtime, no
  Cranelift symbols.
- Machine code is emitted by `pure_x86_emitter.sjm`; the PE32+ writer, import
  table, relocations, `.data/.bss` and the runtime stubs are all in the
  `.sjm` driver (the stubs are hand-authored x86 bytes, assembled with ml64
  only to verify encoding and extract relocation offsets at authoring time —
  `verification/aggregate/native/build_file_stubs.py`).
- Deterministic rebuilds: identical SHA-256 across repeated compilations of the
  same source (native suite gate and the file-I/O determinism check).

## 2. Stage 0 boundary

Stage 0 (`sjm.exe`, Rust/Cranelift host) is used only as the bootstrap host to
build the Stage 1 tool binaries from the Sajimora sources, and to provide the
reference `sjm run` execution in differential tests. It never participates in
C7 code generation or in the emitted artifacts.

Stage 1 = the four `.sjm` tool binaries built by Stage 0. Stage 1 compiling
the sources uses only Stage 1 tools and the C7 backend. Stage 2 binaries were
produced entirely by Stage 1; their builds are recorded with SHA-256 in
`AGGREGATE-DIFFERENTIAL-EVIDENCE.json`.

## 3. Interpreter is not a fallback

`c7_exec` is a differential oracle only. It is never invoked by `c7_native`
or by generated artifacts, and it has no file-I/O helpers, so it cannot serve
as a hidden execution path for the bootstrapped tools.

## 4. Adversarial findings

- Tests are mutation-sensitive: the backend differential preserves all eight
  historical mutations; malformed IR is rejected (opcode 99, truncation, bad
  call targets) and malformed sources 20/20.
- The call-destination sentinel defect was found by the file roundtrip and
  fixed (dest `-1` only; vreg 99 is real). A regression fixture
  (`unary_negative`, file roundtrip) covers the class.
- The C7-built checker/frontend abort on file reads in large programs; this
  is reported as a blocker, not masked. Instrumentation shows a corrupted
  list handle/arena cursor, while the same sources built by the host work.

## 5. Claims

- **Supported by evidence:** records, lists, host buffer helpers, 11-argument
  calls, native file I/O, deterministic PE generation, and compilation of the
  real compiler modules through the C7 pipeline.
- **Not claimed:** Stage 1 self-hosting, Stage 2 execution, Stage 3, fixed
  point, clean-environment bootstrap. The chain is blocked at Stage 2
  execution (see `AGGREGATE-DIFFERENTIAL-EVIDENCE.json`).
