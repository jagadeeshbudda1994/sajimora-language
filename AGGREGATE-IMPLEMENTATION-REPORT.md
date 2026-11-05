# Aggregate Implementation Report

**Date:** 2026-11-05
**Mission:** Aggregate Value and Native Runtime Foundation, Phase 3 (parallel
implementation) followed by integration and bootstrap.
**Final status:** aggregate foundation **PASS**; real compiler modules
**compile**; Stage 1 → Stage 2 → Stage 3 **BLOCKED at Stage 2 execution** by a
C7 backend corruption in large programs. **No self-hosting claim.**

## 1. What was implemented

| Area | Implementation | Evidence |
|---|---|---|
| Records | op16/17/18 handle IR, machine ops 28/29, nested member chains, record params/returns, whole-record assignment, fail-closed field writes/duplicates/missing fields | 13/13 lowering, 5/5 native (== Stage 0) |
| Lists | literal -> `-1002/-1003`, index -> `-1005`, `host_buf_set` -> `-1006`, growth/alias/bounds, list params/returns | 19/19 native (== Stage 0), 0/1/64/1000/100000 elements |
| 11 arguments | 15-integer IR, `Func.aexts`, stack args 5..11, both readers | sum11 direct/pressure/recursion |
| Host calls | `host_buf_*` builtin resolution by name hash; `host_read_file/write_file` -> `-1007/-1008` | 5/5 host-call suite |
| Native file I/O | ml64-assembled Win32 stubs (692 B, 18 relocations), six-import `.idata`, conditional file blob, `.bss` 64 MiB arena | 7/7 file I/O, byte-exact write/read |
| Sentinel repair | call destination `-1` = discard; any other negative fails closed; vreg 99 is a real destination | write/read roundtrip regression |
| Lowerer fixes | unary minus/not result vtypes; choice declarations are type-only; `cs_emit15` takes an `MI` record so no function exceeds the 11-argument ABI | real-module compilation |

## 2. Real compiler modules compiled natively

Through `frontend.sjm -> checker.sjm -> c7_lower.sjm -> c7_native.sjm`
(Stage 0 host builds the tools; the C7 backend emits the PE):

| Module | IR bytes | PE bytes | STATUS |
|---|---|---|---|
| `lowerer.sjm` | 308,257 | 99,328 | 0 |
| `checker.sjm` | 376,521 | 121,344 | 0 |
| `frontend.sjm` | 440,839 | 140,800 | 0 |
| `c7_lower.sjm` | 418,379 | 137,728 | 0 |
| `c7_native.sjm` (composed compiler) | 484,868 | 157,696 | 0 |

`c7_lower.sjm` compiling itself is the deepest single check here; the composed
`c7_native.sjm` includes `pure_regalloc`, the x86-64 emitter and the PE driver
(192 functions).

## 3. Bootstrap chain

- **Stage 1** = the four tool binaries built by the Stage 0 host from the
  Sajimora sources (recorded hashes in `AGGREGATE-DIFFERENTIAL-EVIDENCE.json`).
- **Stage 2** = the same four tools produced by running the Stage 1 toolchain
  on the sources. All four compiled with `STATUS 0`.
- **Stage 2 execution:** the C7-built checker aborts (`ExitProcess 134`) during
  a file read on even a minimal source; the C7-built frontend also aborts after
  writing a 515 KB AST for a 73 KB input. Instrumented evidence locates the
  abort in `rt_buf_push` growth with a list handle whose low 32 bits are
  `image_base + 0x4A`, consistent with an arena-cursor wrap from a corrupted
  list capacity. The Stage 1 checker (same source, host build) processes the
  same input successfully.
- **Stage 3 / fixed point:** not attempted because Stage 2 is not functional.
  No Stage 1, Stage 2, Stage 3 or clean-bootstrap claim is made.

## 4. Regression certification

The final tree passes:

- `python verification/pure_backend/run_native_tests.py`: 205/205
  native == expected == C7 interpreter == Stage 0; malformed 20/20; all gates
  true; deterministic; phase0/backend/foundation/frontend regressions PASS.
- `verification/aggregate/record/run_record_tests.py` 13/13 and
  `run_record_native_tests.py` 5/5.
- `verification/aggregate/list/run_list_tests.py` 19/19.
- `verification/aggregate/host/run_host_call_tests.py` 5/5.
- `verification/aggregate/native/run_file_io_tests.py` 7/7.
- `verification/aggregate/run_native_runtime_tests.py` PASS (412-byte base
  blob, PE `.text/.idata/.data/.bss`, deterministic rebuild).
- `probe_encoder_bytes.py` 50/50; `probe_aggregate_ir.py` 10/10;
  `probe_list_interpreter.py` 10,099,901 == oracle.

## 5. Known limits

- `List of record` is not in the list ABI; the lowerer fails closed.
- `set xs[i] to v` is not in the Revision 3 grammar (Stage 0 rejects it too);
  mutation uses `host_buf_set`.
- Index reads use the checked getter (OOB -> 0); Stage 0's `[]` panics.
- The C7 interpreter has no host file access, so file tests compare Stage 0
  against native only.
- Native file I/O requires `kernel32` and a fixed image base
  (`0x140000000`, no relocation table).
- The Stage 2 execution defect above blocks the bootstrap chain.

## 6. Reproduce

```text
python verification/pure_backend/run_native_tests.py
python verification/aggregate/record/run_record_tests.py
python verification/aggregate/record/run_record_native_tests.py
python verification/aggregate/list/run_list_tests.py
python verification/aggregate/host/run_host_call_tests.py
python verification/aggregate/native/run_file_io_tests.py
python verification/aggregate/run_module_compile.py --modules frontend,checker,lowerer,c7_lower,c7_native
python verification/bootstrap/run_bootstrap_chain.py --stage 1
```
