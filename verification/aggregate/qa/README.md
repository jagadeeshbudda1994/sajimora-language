# Aggregate Foundation — Independent Acceptance Suite (Agent 6 QA)

Independent, fail-closed acceptance suite for the Stage 1 records/lists/files
foundation.  It is deliberately separate from every implementation: it only
reads `.sjm` fixtures and produces expected results in pure Python.  It never
consults a compiler when computing an expectation.

The suite is meant to be run by the integration lead **after** the aggregate
implementation is merged.  On the frozen baseline (`c5d5302`) it reports
`BLOCKED`, with per-case reasons, instead of a false PASS.

## Files

```
verification/aggregate/qa/
├── README.md                     this file
├── oracle.py                     independent expected results (47 cases)
├── run_acceptance.py             Stage 0 / C7 interpreter / native / oracle harness
├── tools/make_fixtures.py        deterministic fixture generator (no compiler)
├── fixtures/*.sjm                47 fixtures
└── work/                         generated; git-ignored (sandboxes, stage .exe, evidence)
```

Nothing outside `verification/aggregate/qa/` is written by this suite.  In
particular it never runs `compose_c7_exec.py` or `compose_c7_native.py`; those
rewrite `sjm-core/frontend` and are owned by the integration lead.

## Prerequisites

- Windows x64, Python 3.10+.
- A Stage 0 host compiler (`sjm.exe`) for the reference run and for building
  the five source-driven stages.  Pass `--sjm` or set `SJM`; without it the
  suite reports the Stage 0 gates `BLOCKED`, never PASS.
- `sjm build` must work for `sjm-core/frontend/{frontend,checker,c7_lower,
  c7_exec,c7_native}.sjm`.  The harness builds them into `work/bin` unless
  `--rebuild-stages` is supplied.
- No `dumpbin` is required; PE validation uses the independent
  `verification/pure_backend/inspect_pe.py` parser.

## Exact commands

Run from the repository root:

```sh
# 1. Oracle self-check (case counts, duplicate/invalid metadata).
python verification/aggregate/qa/oracle.py

# 2. Regenerate fixtures (idempotent; expected values stay in oracle.py).
python verification/aggregate/qa/tools/make_fixtures.py

# 3. Full acceptance: Stage 0, C7 interpreter, native PE, oracle.
python verification/aggregate/qa/run_acceptance.py \
    --sjm E:/sajimora/target/debug/sjm.exe --rebuild-stages

# 4. Failure triage with only the reference (no C7/native, no determinism).
python verification/aggregate/qa/run_acceptance.py \
    --sjm E:/sajimora/target/debug/sjm.exe --stages stage0 --no-determinism

# 5. One or more cases (comma separated).
python verification/aggregate/qa/run_acceptance.py \
    --sjm E:/sajimora/target/debug/sjm.exe \
    --case rec_25_fields,list_len100000,file_write_large --no-determinism

# 6. Include the stress probes (100k recursion; interpreter arena).
python verification/aggregate/qa/run_acceptance.py \
    --sjm E:/sajimora/target/debug/sjm.exe --include-stress
```

The harness always writes `work/acceptance-results.json`; `--json-out PATH`
writes a second copy.  Exit code: `0` only on PASS, `1` on FAIL, `2` on
BLOCKED/INCOMPLETE.

## What each observation means

For every fixture the harness runs:

| Observation | How it runs | Output channel |
|---|---|---|
| Stage 0 reference | `sjm run <fixture>` with cwd = fresh sandbox | files in sandbox + `Exit Status Code` |
| C7 interpreter | `frontend.exe` → `checker.exe` → `c7_lower.exe` → `c7_exec.exe` with cwd = fresh sandbox and fixed `verification/*/work` paths | `c7_result.txt` + fixture files |
| Native artifact | same frontend/checker/lower → `c7_native.exe` → PE inspector → `native.exe` in a fresh run directory with a minimal environment | process exit + fixture files |
| Python oracle | `oracle.py` only | in-memory expected exit and exact bytes |

Files are compared **byte for byte**.  Exit codes are compared in addition,
never instead.  The Windows process exit channel is 32 bits wide, so a native
exit is only compared when the expected value is in `[0, 2^31)`; the file
comparison remains authoritative (audit finding F1).

Driver diagnostics use two different conventions, and the harness encodes both:

- `c7_lower`, `c7_exec`, `c7_native`: `STATUS 0` = success, `STATUS 1` =
  failure.
- checker `type_diag.txt`: `STATUS N` = number of diagnostics (`0` = success).
- frontend `diag.txt`: `STATUS 0` = success.

## Acceptance gates

A run is `PASS` only when every gate is true and all three stages were
selected.  A gate that cannot be evaluated is `BLOCKED`, never silently true.

| Gate | Requirement |
|---|---|
| `oracle_valid` | Oracle metadata is complete and free of duplicate/invalid cases. |
| `fixture_corpus` | Exactly one `.sjm` per oracle case and no orphan fixtures. |
| `stage0_reference` | Every Stage 0 `match`/`abort`/`reject` case equals the oracle. `grammar_gap` and `observe` cases are recorded as reference gaps, not silently passed. |
| `stage1_c7` | Every C7 case either matches the oracle (value/abort) or cleanly rejects a malformed/unsupported program; any unevaluated case blocks the gate. |
| `stage1_native` | Same for the separately executed PE32+ artifact. |
| `malformed_and_unsupported_rejected` | All nine reject fixtures are rejected by parser/checker/lowerer with a non-zero diagnostic and **no** `c7ir.txt` or `native.exe`. |
| `byte_exact_outputs` | Every executed comparison is byte-identical. No modulo comparisons exist. |
| `fail_closed_abort` | Raw index at `len`, negative index, and arena exhaustion exit `134` and leave the exact pre-abort marker. |
| `pe_contract` | Each aggregate PE validates independently, has `.text`/`.idata`/`.data`/`.bss` (3+ sections), a zero-raw `.bss`, a fixed image base, `kernel32!ExitProcess`, and no `cranelift`/`rust`/`interpreter`/`sjm-core`/`stage0`/`sjm.exe` strings. |
| `io_import_contract` | File-I/O PEs import `CreateFileA`, `ReadFile`, `WriteFile`, `CloseHandle`, and `GetFileSize` or `GetFileSizeEx`. |
| `determinism` | Two independent compilations produce identical `c7ir.txt` and `native.exe` SHA-256; two executions produce identical output hashes. |
| `separate_process` | `native.exe` runs from a directory that contained only the executable, with no compiler/IR and a minimal environment. |
| `positive_control` | The scalar control passes Stage 0, interpreter, and native; this proves the harness can observe real PASS results. |

## Case corpus (47 fixtures)

| Category | Count | Coverage |
|---|---|---|
| records | 9 | empty (Stage-1-only), 1 field, 25 fields, 3-level nested stepwise, 3-level chain (Stage-1-only), out-of-order Boolean/Int, all-field reads, record args/returns, whole-record assignment |
| malformed-records | 6 | unknown field, missing field, duplicate field, wrong field type, field assignment, unknown record type |
| lists | 14 | 0, 1, 64, 1000, 100000 elements; growth at 3/4, 7/8, 63/64; aliasing with growth; get/set and safe bounds; raw index in range; raw index at `len` abort; negative abort; two interleaved lists; list in record; list arg/return |
| arguments | 3 | 11 Int args; 6 vs 7 boundary; 11 args including record and list handles |
| unsupported | 3 | 12 arguments, `List of record`, unknown host builtin |
| recursion | 3 | depth 10k, depth 100k (stress), 20 live locals at depth 1000 |
| files | 6 | empty file, 65 536-byte patterned file, missing file, invalid path, embedded-NUL roundtrip, NUL-terminated path |
| integers | 1 | 0, 1, −1, 2^31−1, 2^31, 2^32, 2^32+5, 2^63−1, −2^31, INT_MIN as exact decimal bytes |
| arena | 1 | 2,000,000 × 25-field records against the fixed arena |
| control | 1 | scalar positive control |

## Current baseline result (commit `c5d5302`, Stage 0 host from `target/debug/sjm.exe`)

```
STATUS: BLOCKED
Stage 0: 36 PASS, 2 GAP, 7 OBSERVED, 2 SKIPPED
C7:      10 PASS (control + 9 clean rejections), 35 BLOCKED, 2 SKIPPED
native:  10 PASS (control + 9 clean rejections), 36 BLOCKED, 1 SKIPPED
```

Gates that already pass: `oracle_valid`, `fixture_corpus`, `stage0_reference`,
`malformed_and_unsupported_rejected`, `byte_exact_outputs`,
`separate_process`, `positive_control`.

Gates blocked by the missing aggregate implementation: `stage1_c7`,
`stage1_native`, `fail_closed_abort`, `pe_contract`, `io_import_contract`,
`determinism`.

Exact blockers observed:

- Records: `c7_lower` exits `9` with `c7_diag STATUS 1` (top-level record
  declarations are rejected; IR ops 16–18 / machine ops 28–29 are absent).
  Empty records are rejected earlier by the frontend (exit `2`).
- Lists, files, integers, recursion artifacts: `c7_lower` exits `9` with
  `STATUS 1` (no `List of Int` literal/index/`host_buf_*` lowering and no
  `host_read_file`/`host_write_file` lowering).
- Eleven-argument fixtures: `c7_lower` exits `9` (the current parameter/
  argument width is six, not eleven).
- Arena exhaustion: native compilation is blocked before the arena can be
  exercised; the interpreter arena run is excluded by default.

The nine malformed/unsupported fixtures already reject correctly through the
source-driven checker/lowerer with `STATUS` diagnostics and no artifact, and
the scalar control passes all four observations.  These results are what make
the current `BLOCKED` verdict meaningful rather than a blanket failure.

## Interface contradictions and reference gaps found

1. **Stage 0 accepts invalid record programs.** Unknown, missing, duplicate,
   and wrong-typed record fields, plus undeclared record types, all run
   successfully (`Exit Status Code` is reported).  `RECORD-IMPLEMENTATION-DESIGN.md`
   requires the checker to reject each of them.  One `rec_unknown_field` run
   also returned `STATUS_HEAP_CORRUPTION` (`0xC0000374`) after reporting exit 1;
   that teardown crash is nondeterministic and reinforces that Stage 0 is the
   reference, not the oracle.
2. **Empty records cannot be expressed by the Stage 0 grammar.**
   `AGGREGATE-ABI.md` specifies a zeroed empty-record handle, but the reference
   parser requires at least one field.  `rec_empty` is therefore a
   Stage-1-only gate; Stage 0's rejection is recorded as `GAP`, not a pass.
3. **Nested member chains are Stage-1-only.** `AGGREGATE-ABI.md` says member
   chains follow handles, while the Stage 0 expression parser only recognizes a
   single `obj.field` (`split_once('.')` in the reference lowering).  A chain
   such as `t.mid.leaf.v` becomes the unknown variable `'t.mid.leaf.v'`.
   `rec_nested3` verifies nesting through stepwise one-level reads;
   `rec_nested3_chain` is the Stage-1-only chain gate.
4. **Stage 0 accepts 12 arguments.** `STAGE1-IR-EXTENSION.md` extends the width
   to 11 and requires unsupported widths to fail closed.  Stage 0 cannot serve
   as the rejection oracle for `>11`; the Stage 1 checker/lowerer must reject.
5. **Stage 0 accepts `List of record`.** `LIST-HANDLE-ABI.md` defines the list
   element representation as `Int` only.  Stage 1 must reject the construct;
   Stage 0 runs it.
6. **There is no Stage 0 arena.** Stage 0 allocates records with `HeapAlloc`
   and lists with heap growth; the frozen Stage 1 ABI uses a fixed arena
   with exit `134` on exhaustion.  Arena exhaustion is therefore a native-only
   gate.  The frozen ABI does not publish the numeric arena limit; the fixture
   allocates 400 MB (2,000,000 × 200-byte records) and the gate fails if that
   does not exhaust the implementation's arena.
7. **Diagnostic STATUS conventions are undocumented and differ.**
   `c7_lower`/`c7_exec`/`c7_native` write `0` for success and `1` for failure;
   the checker writes the diagnostic count; the frontend writes `0` on
   success.  The harness encodes all three.  This is a documentation hazard for
   future integrations.
8. **Runtime helper naming is inconsistent across frozen documents.**
   `AGGREGATE-ABI.md` names `rt_rec_alloc`; Stage 0 uses `sjm_record_new`;
   `LIST-HANDLE-ABI.md` names `buf_*`; `NATIVE-RUNTIME-INTERFACE.md` names
   `rt_buf_*`; the language surface is `host_buf_*`.  The suite treats names as
   implementation-internal, but the contract should standardize them.
9. **File-size import differs.** `NATIVE-RUNTIME-INTERFACE.md` requires
   `GetFileSizeEx`; the Stage 0 AOT runtime uses `GetFileSize`.  The import
   gate accepts either while requiring the rest of the file API.
10. **`Bool` vs `Boolean`.** The aggregate design says `Bool`; the language
    type name is `Boolean`.  Fixtures use `Boolean`.
11. **Stage 0 cannot verify 100k recursion.** The JIT overflows the host stack
    at depth 100,000 (observed).  Depth 10,000 is the mandatory reference
    gate; 100,000 is a native/interpreter stress probe that must either compute
    correctly or fail closed without corrupt output.

No acceptance threshold in this suite was changed to obtain a result.

## Instructions for the integration lead

1. Merge the implementation and run the project's composers first (the lead
   owns `sjm-core/frontend/c7_exec.sjm` and `c7_native.sjm` regeneration; this
   suite intentionally does not run them).
2. Rebuild the five stages and run the full harness:

   ```sh
   python verification/aggregate/qa/run_acceptance.py \
       --sjm <path-to-sjm.exe> --rebuild-stages
   ```

3. Fix every `BLOCKED` by implementing the missing layer, not by weakening a
   gate.  A case counts as accepted only when `work/acceptance-results.json`
   reports `status: PASS` with all gates true.
4. If an interface contradiction above is resolved by amending a frozen
   contract, change `oracle.py`/`README.md` in a separate, reviewable commit
   that states the contract change.  Do not edit expectations to match a
   non-conforming artifact.
5. The suite's positive control (`control_scalar`) proves the harness can
   produce real PASS results; a run where even the control is blocked indicates
   a toolchain/environment problem, not an aggregate result.
