# Bootstrap evidence harness

**Current status: BLOCKED (exit 2).** There is no genuine Stage 1 compiler in this repository.

This directory contains the executable, fail-closed bootstrap evidence harness:

```bash
python verification/bootstrap/run_bootstrap.py
```

It writes `BOOTSTRAP-EVIDENCE.json` at the repository root.

## Exit codes

| Exit | Meaning |
|---|---|
| 0 | Stage 1/2/3 evidence and anti-circular evidence are present and independently validated. |
| 1 | A regression failed, or supplied evidence is invalid. |
| 2 | Bootstrap evidence is missing (current state). |

## What the harness checks

- Stage 0 exists, checks a valid module, rejects an ordinary type error, and executes a probe (exit 7).
- Capability probes: source input (`read env`), stdout, list growth, index assignment, imports, native FFI declarations.
- Stage 1 evidence: `verification/bootstrap/stage1_compiler.exe` plus `build-transcript.json`; hash match, distinct Stage 2 hash, and a compile-contract probe (`--input/--output/--report`, artifact runs with exit 7).
- Anti-circular evidence: a real Stage 1 compile transcript with different input/output hashes and `precompiled_artifacts_absent=true`.
- Regressions (default): Component 7 JIT/AOT executable tests, all eight mutations, encoder self-tests (exit 213), and `sjm check` on the authoritative modules.
- `--cargo` optionally runs the targeted verifier suites.

Stage 2 and Stage 3 are **BLOCKED** until a genuine Stage 1 transcript exists. The harness will not mark them PASS from hashes alone; every stage requires a binary, a producer command, a matching hash, and an independent execution result. Missing evidence is BLOCKED, never PASS.

## Current evidence

`BOOTSTRAP-EVIDENCE.json` records:

- Stage 0: PASS (Rust/Cranelift reference only).
- Stage 1/2/3: BLOCKED.
- Anti-circular: BLOCKED.
- Rust independence: BLOCKED.
- Capability probes: `read env` not lowered; no user stdout; no list push/index assignment; `import` not a top-level form; native library declarations ignored.
- Component 7 regressions: PASS.

No artifact hashes are synthesized. Missing binaries have `binary_sha256: null`.

## Transcript schema (required before PASS)

See `BOOTSTRAP-REPRODUCIBILITY.md` for the minimal host interface and the full `sajimora-bootstrap-transcript-v1` schema. The essential requirements are:

- Stage 1 built by Stage 0 from compiler `.sjm` source.
- Stage 2 built by Stage 1; Stage 3 built by Stage 2.
- Real SHA-256 hashes, commands, exit statuses and independent execution results.
- Stage 1 and Stage 2 must be distinct; a Stage 2/Stage 3 fixpoint requires `"fixpoint": true`.
- No `rustc`, `cargo`, `link.exe` or `rust-lld` in Stage 1/2/3 commands.
- Clean environment flags all false, clean directory true.
- A clean rebuild whose Stage 3 hash matches.

Any missing item produces BLOCKED or FAIL, never PASS.

## Scope

This harness proves the current boundary. It does not compile a Stage 1 compiler, and it does not claim self-hosting. The main blockers are the missing host input/output/dynamic-buffer interface and the absence of a real source-driven `.sjm` frontend. See `STAGE1-CAPABILITY-MATRIX.md` and `STAGE1-IMPLEMENTATION-REPORT.md`.
