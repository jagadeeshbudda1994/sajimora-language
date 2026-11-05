# Stage 1 Clean-Bootstrap Report

**Status: BLOCKED — not executed; no Stage 1 compiler exists.**

## 1. What was verified in the current environment

- HEAD `bcb7337`; recovery bundle
  `C:/Users/jagad/.qoder/tmp/sajimora-stage1-recovery-bcb7337.bundle`
  (24,743,954 bytes, SHA-256
  `6477fb1ebe081da346785d90e8c8c6dbfb7aaf68099387b3eb90831a3c3b5e27`).
- Baseline suites: native acceptance 205/205, backend differential, Phase 0,
  foundation 14/14, frontend PASS.
- Real compiler sources: parser=0, checker=0, `c7_lower`=9 (`STATUS 1`) for
  `frontend.sjm`, `c7_lower.sjm`, `pure_regalloc.sjm`, `dynamic_list.sjm` and a
  record fixture.

## 2. Why a clean bootstrap cannot be run

A clean Stage 1→2→3 bootstrap requires, at minimum:

1. a Stage 1 compiler produced from the actual sources;
2. file/artifact I/O and dynamic buffers/records/lists implemented natively;
3. the four native stages able to compile their own sources;
4. Stage 1→2 and Stage 2→3 artifacts and transcripts;
5. a stage environment in which Stage 0, Rust, Cranelift, MSVC and external
   linkers are absent/unavailable.

Items 1–4 do not exist. No clean-environment command can produce them without a
hidden Rust/Cranelift/Stage 0 fallback, which is forbidden. Running only the
Stage 0 + native subset in a clean environment would reproduce the baseline,
not Stage 1.

## 3. Reproducible baseline command

```
python verification/pure_backend/run_native_tests.py
```

This builds the current four-stage toolchain with Stage 0, runs 205 native
programs and all regression gates. It is **not** a self-hosting proof; Stage 0
is the compiler that builds the stages.

## 4. Required bootstrap environment for the next mission

- Windows x64 with no Rust/Cranelift/MSVC tools on PATH.
- Stage 0 used **only** to produce Stage 1; then removed/renamed.
- Stage 1 binaries produce Stage 2 using only themselves + OS APIs.
- Stage 2 produces Stage 3; hashes/behavior compared on a fixed corpus.
- Anti-circular source-change test and byte-exact artifact comparison.

Until then, clean bootstrap: **BLOCKED**.
