# Stage 3 Bootstrap Execution Report

Baseline: `4c6cefe` (frozen at session start). Branch
`remediation/component7-bootstrap-2026-11-04`. All statements below are backed by executed
commands; machine-recorded values are in `STAGE3-BOOTSTRAP-EVIDENCE.json`.

## 1. Status, kept separate as required

| Level | Status | What that means |
|---|---|---|
| Aggregate foundation | **PASS** | all pre-existing suites re-run green in isolation after the changes |
| Stage 1 construction | **PASS** | the four tool binaries rebuilt by Stage 0 from the tracked sources |
| Stage 2 construction | **PASS** | all four modules compiled by the Stage 1 toolchain, `STATUS 0` |
| Stage 2 execution | **PARTIAL PASS** | `frontend`, `checker`, `c7_lower` now execute real modules; the emitter `c7_native` aborts 134 = arena exhaustion |
| Stage 3 execution | **BLOCKED (envelope)** | Stage 3 build cannot finish because the Stage 2 emitter needs more arena than the approved 128 MiB |
| Bootstrap fixed point | **demonstrated only with diagnostic capacity, 2 of 4 modules** | not achieved end-to-end; see §4 |
| Self-hosting claim | **NOT MADE** | — |

## 2. What changed since the blocked baseline

1. **Root cause fixed** (`STAGE2-CORRUPTION-ROOT-CAUSE.md`): `rt_read_file` read `ReadFile`'s DWORD
   byte count as a qword, comparing an uninitialized high half. One-byte effect on the emitted blob;
   regression gate + generator-drift gate added.
2. **Compiler allocation fix**: `append_int` no longer allocates a digit list per integer
   (`sjm-core/frontend/{frontend,checker,c7_lower,lowerer}.sjm`, `c7_native_driver.sjm`,
   `c7_exec_driver.sjm`). Verified semantically byte-identical by A/B on an unchanged 4,000-line input.
3. **Arena envelope 64 MiB → 128 MiB**, approved by the mission owner after measurement, recorded in
   `NATIVE-HEAP-DESIGN.md` with the falsified assumption and the measured demand table. The single
   constant lives in `sjm-core/frontend/c7_native_driver.sjm` (`bss_size`), and the harness literal
   that used to hardcode `4000000 .bss` now derives from `ARENA_SIZE`.

## 3. Stage 2 execution, measured

Method: each Stage 2 binary run with a private sandbox as cwd; the arena cursor read live from the
process's `.data` slot (`cursor`, `limit` are image RVAs) with `ReadProcessMemory`.

| Run | Before (64 MiB, pre-fix) | Now (128 MiB, both fixes) | Peak arena |
|---|---|---|---|
| Stage 2 `checker.exe` on `lowerer.sjm` | exit 134 | **exit 0**, `type_diag.txt` `2fe27c7007e03dcb` and `types.txt` `768e81972ba92806` byte-identical to Stage 1 | 7.31 MiB |
| Stage 2 `frontend.exe` on `checker.sjm` | exit 134 | **exit 0** | 54.82 MiB |
| Stage 2 `frontend.exe` on `frontend.sjm` | exit 134 → then exit 3 | **exit 0** | 63.58 MiB (at 64 MiB it failed at 63.58 + ~1 MiB write copy) |
| Stage 2 `c7_lower.exe` on `frontend.sjm` | not reached | **exit 0** | — |
| Stage 2 `c7_native.exe` on `frontend.sjm` IR | not reached | **exit 134** | 127.94 MiB of 128.00 MiB = 100.0 % |

The last line is the only remaining blocker, and it is a capacity limit, not a correctness fault: the
abort is the documented exhaustion path (`arena_take` returns 0 → `rt_buf_push` → `ExitProcess(134)`)
at a cursor that has consumed the whole envelope.

## 4. Fixed point — how far it got, and honestly labelled

Clean chain attempt (unmodified Stage 2 binaries, 128 MiB):

```
python verification/bootstrap/run_bootstrap_chain.py --stage 2   # builds Stage 3 from Stage 2 tools
stage3 frontend: BLOCKED: c7_native exit 134
STATUS: FAIL (stage 3 blocked)
```

Diagnostic demonstration (to answer "is the fixed point even reachable?"): a *copy* of the Stage 2
emitter was patched to a 1 GiB `.bss` — only `VirtualSize`, `SizeOfImage` and the process's own
`.data` limit; the emitter still writes its own envelope constant into every output PE.

| Module | Emitted Stage-3 candidate | Stage 2 binary | Identical | Production binary? |
|---|---|---|---|---|
| `frontend` | `1aeae2055f051caa` (141,312 B) | `1aeae2055f051caa` | **yes** | **no** — 1 GiB diagnostic emitter, `STATUS 0`, exit 0, 407 s, peak 216.95 MiB |
| `c7_native` | `3f8a028ab5b0569f` (158,208 B) | `3f8a028ab5b0569f` | **yes** | **no** — same diagnostic emitter, exit 0, 489 s, peak 137.31 MiB |
| `checker`, `c7_lower` | not attempted | — | unknown | — |

So the byte-identical fixed point is *demonstrated* for two modules under sufficient capacity, but it
has **not** been produced by an unmodified toolchain, and it has not been produced for all four
modules. That is a real result, not a claim of completion.

## 5. Measured capacity requirement

| Consumer | Peak | Note |
|---|---|---|
| `frontend.exe` on `checker.sjm` | 54.82 MiB | fits 64 MiB |
| `frontend.exe` on `frontend.sjm` | 63.58 MiB + ~1 MiB write copy | fails 64 MiB, fits 128 MiB |
| `frontend.exe` on `c7_lower.sjm` | 64.44 MiB | fails 64 MiB, fits 128 MiB |
| `frontend.exe` on `c7_native.sjm` | 91.66 MiB | fits 128 MiB |
| **`c7_native.exe` (emitter) on `frontend.sjm` IR** | **216.95 MiB** | **exceeds 128 MiB** |
| `c7_native.exe` on `c7_native.sjm` IR | 137.31 MiB | fits 128 MiB |

Minimum viable envelope ≈ 220 MiB → **256 MiB recommended** (≈15 % headroom); 512 MiB if the source
volume is expected to grow. The owner asked to stop and report rather than approve further, so the
envelope in the tree remains 128 MiB.

Why the emitter is the heavy one: with no reclamation, its arena must hold the parsed IR, every
per-function register-allocation and code-buffer structure, the concatenated `.text`, and the doubling
copies of all of them simultaneously; the earlier `append_int` fix removed a large share but the
emitter's own structures dominate. Reducing it further means changing
`sjm-core/codegen/pure_regalloc.sjm` / `pure_x86_emitter.sjm`, which
`verification/pure_backend/run_backend_differential.py` lists in its `FROZEN` set — an architecture
change, out of scope here.

## 6. Exact steps to finish Stage 3

1. `sjm-core/frontend/c7_native_driver.sjm`: `let bss_size be 268435456` (+ the two doc mentions),
   `python verification/pure_backend/compose_c7_native.py`.
2. Rebuild Stage 1: `target/debug/sjm.exe build sjm-core/frontend/<m>.sjm --target standalone -o target/frontend/<m>.exe`
   for the four modules (Stage 0 builds are not byte-reproducible; that is expected).
3. `python verification/bootstrap/run_bootstrap_chain.py --all` → Stage 2 (4), Stage 3 (4),
   fixed-point comparison, functional pass.
4. Re-run `verification/aggregate/run_native_runtime_tests.py` (its `.bss` expectation now derives
   from `ARENA_SIZE`, so update `ARENA_SIZE = 0x10000000` there and the `probe_exhaust` magnitude to
   exceed the new envelope).
5. Commit the generated sources so `native_composition_clean` / `executor_composed` /
   `sources_committed` can report true.
6. Clean-checkout reproducibility run.

## 7. Evidence integrity notes

- Two suites cannot report PASS while the generated sources are uncommitted
  (`native_composition_clean`, `executor_composed`, `sources_committed` are `git diff --quiet HEAD`
  checks). Every *semantic* gate in them is true; see the gate dump in `STAGE3-BOOTSTRAP-EVIDENCE.json`.
- The harnesses share `target/frontend/*.exe` and `verification/{frontend,pure_backend}/work` and are
  **not parallel-safe**; a contended run produced six spurious failures that all disappeared when the
  same suites were re-run alone. A stray background chain was also found mutating the work dirs late
  in the session and was stopped; the decisive gates were then re-run in isolation.
- The diagnostic 1 GiB emitter copy is the only binary in §4 that is not a production artifact; that
  is flagged in the evidence JSON (`production_binary: false`) and in the table above.
- Retained reproduction tooling (all under git-ignored `target/wave1/lead/`): cursor samplers,
  abort-site/register/frame patch probes, handle-provenance trampoline, `minidbg.py`,
  `diffrun.py`, `run_regressions.py`, `write_evidence.py`, and every chain log quoted here.
