# Stage 1 Independence Audit

## 1. Current native subset

The validated native milestone is independent within its scalar observable
subset:

- 205/205 artifacts execute as separate processes with expected results;
- imports are only `kernel32.dll!ExitProcess`;
- none of `cranelift`, `rust`, `interpreter`, `sjm-core`, `stage0` appears in
  the artifacts;
- 200 distinct artifact hashes; isolated execution from an external temp
  directory passes;
- deterministic repeated compilation;
- emitter bytes match an independent Python model 44/44;
- PE headers/imports pass both `dumpbin` and an independent parser.

This does **not** establish Stage 1 independence because there is no Stage 1
compiler or artifact.

## 2. Stage 1 status

**BLOCKED.** No Stage 1/2/3 artifacts or build transcripts exist. The existing
`target/stage*.exe` files are rejected:

| Artifact | Size | SHA-256 | Verdict |
|---|---:|---|---|
| `target/stage1_sjm_compiler.exe` | 3,072 | `118290eda1ae03678af7a1d6f4f713e81feeaaebd5693ad1c7cc992c20af2397` | Rust/PDB output, not a Sajimora compiler |
| `target/stage2_compiler.exe` | 2,560 | `143fe624b7c717b6df5841bca69723d589e60cdef4367c07a934d3b8d7ea7b57` | identical Rust mock |
| `target/stage3_compiler.exe` | 2,560 | `143fe624b7c717b6df5841bca69723d589e60cdef4367c07a934d3b8d7ea7b57` | identical Rust mock |

`verification/bootstrap` has no `stage1_compiler.exe` or
`build-transcript.json`. The old `BOOTSTRAP-EVIDENCE.json` reports BLOCKED and
its "no source-driven frontend" note is stale relative to the current
source-driven frontend, but its stage conclusions remain correct.

## 3. Hidden-fallback risks

- The compiler stages themselves are Stage 0/Cranelift-compiled executables.
  That is acceptable only as the bootstrap host; Stage 1 artifacts must be
  produced by the Sajimora pipeline and run without Stage 0.
- A Stage 1 harness must remove/rename Stage 0, Rust, Cranelift and linker
  tools from the stage environment and verify that artifacts still build/run.
- No Stage 1 claim is made; there is no opportunity for a hidden fallback to
  have produced a Stage 1 artifact because none exists.
- The stale Rust stage mocks must not be resurrected as evidence.

## 4. Independent findings accepted

The Agent 8 audit (`STAGE1-ADVERSARIAL-AUDIT.md`) is accepted:

- **F1 HIGH**: 32-bit exit codes cannot observe aggregate/string/file results;
  Stage 1 verification must be byte-exact.
- **F2 HIGH**: fixed in `bcb7337`; acceptance now fails on skipped builds or missing regressions, and requires PASS for mutations/capacity.
- **F3 MEDIUM**: fixed in `bcb7337`; the legacy harness now uses exact equality.
- **F4 MEDIUM**: rejection must require STATUS/no-artifact checks.
- **F5 MEDIUM**: boundary tests for >6 args, large functions, deep recursion are
  absent.
- **F6–F8**: dirty evidence tree, thin artifact diversity, stale docs.

These are prerequisites for a credible Stage 1 acceptance run.

## 5. Verdict

- Native subset independence: **PASS** (scoped).
- Stage 1 independence: **BLOCKED** (no artifacts; missing runtime/ABI).
- Self-hosting: **not claimed**.
