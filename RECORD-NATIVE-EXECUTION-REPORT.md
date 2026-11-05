# Record Native Execution Report

**Date:** 2026-11-05
**Baseline:** `a697a53` (Checkpoint B) plus interpreter helper commit `78a5497`.
**Scope:** Whole-record handle model executed through the real `.sjm` pipeline
(`frontend.sjm` -> `checker.sjm` -> `c7_lower.sjm` -> `c7_native.sjm` -> PE32+)
and through the C7 interpreter (`c7_exec.sjm`). No Rust or Cranelift code
generation is involved in any stage after Stage 0.

## 1. Result

| Fixture | Shape | Stage 0 JIT | C7 interpreter | Native PE | Match |
|---|---|---|---|---|---|
| `one_field` | 1-field record, field read | 7 | 7 | 7 | yes |
| `many_fields` | 25 fields, reverse init order, read last | 24 | 24 | 24 | yes |
| `params_returns` | record parameter + record return | 30 | 30 | 30 | yes |
| `assignment` | whole-record `set a to b`, then field read | 9 | 9 | 9 | yes |
| `nested` | 3-level nested literal + `o.mid.inner.y` | Stage 0 parse error | 2 | 2 | C7 == native |

`nested` is a documented Stage 0 frontend limitation ("Undefined variable
'Middle { inner: Inner { x: 1'"); the C7 parser/lowerer and the native backend
agree on the independently expected value 2.

Reproduction (per fixture):

```text
cp verification/aggregate/record/fixtures/<name>.sjm verification/frontend/work/input.sjm
target/frontend/frontend.exe
target/frontend/checker.exe
target/frontend/c7_lower.exe
target/frontend/c7_native.exe
verification/pure_backend/work/native.exe ; echo $?
sjm.exe run verification/aggregate/record/fixtures/<name>.sjm   # prints Exit Status Code
```

All five fixtures produced `STATUS 0` from `c7_native`, and the native
executable exit code equalled the value above.

## 2. Lowering evidence

`python verification/aggregate/record/run_record_tests.py` -> 13/13 checks:

* positive: `one_field`, `many_fields` (offsets 0..192), `nested`
  (op18 offsets 0,0,8), `params_returns` (arity 2/1/0, handle return),
  `assignment` (handle copies), `list_field_decl`.
* fail-closed: `invalid_field`, `duplicate_field`, `missing_field`,
  `invalid_member`, `field_set` (all end in `STATUS 1`, exit 9).
* empty record: grammar cannot express a zero-field declaration; a
  handcrafted AST exercises `RecordAlloc(0)` and emits `op16 imm 0`.

IR contract as implemented:

* `op16 RecordAlloc(d, field_count)` -> `MovRI RCX,n; Call -1001; RAX -> d`.
* `op17 FieldStore(handle, value, 8*index)` -> machine op 29.
* `op18 FieldLoad(dest, handle, 8*index)` -> machine op 28.
* Field offsets are `8 * declaration index`; nested records and lists are
  handles (8 bytes); whole-record assignment copies the handle.

## 3. Emitter/allocator evidence

* `python verification/pure_backend/probe_encoder_bytes.py` -> 50/50 byte
  cases including ops 28/29 disp8/disp32, RSP/R12 SIB and invalid inputs.
* `python verification/aggregate/probe_aggregate_ir.py` -> 10/10:
  `rec_base=66`, `rec_empty=1`, `rec_spill=55`, `call_abs=66`, `call_pos=66`,
  `field_stores=10`, `field_loads=10`, `callee_stack_ok=1`,
  `spills_exercised=1`, `invalid_stays_invalid=1`.
* `sjm run sjm-core/codegen/pure_regalloc.sjm` -> exit `1048575` (unchanged
  self-test result).

## 4. Native runtime path

Record handles are allocated by the hand-emitted `rt_rec_alloc` stub
(blob offset 52, ID `-1001`) from a 64 MiB zeroed `.bss` bump arena whose
cursor/limit live in a 16-byte `.data` section. Blocks are 16-byte aligned
with a minimum of 8 bytes and are loader-zeroed; `rt_rec_alloc` returns an
absolute pointer by adding the fixed image base. Arena exhaustion terminates
with exit code 134 (probe verified).

## 5. Limits and non-claims

* Record fields beyond Int/Named (Bool, List) are rejected by the lowerer's
  parameter/return gates until the list work lands.
* Field assignment is rejected by design; the compiler source does not use it.
* Zero-field record declarations are not expressible in the current grammar.
* Stage 0 accepts some invalid record programs (unknown/missing/duplicate
  fields, undeclared record types) that the C7 pipeline rejects; the QA
  baseline records these as Stage 0 defects.
* No Stage 1 self-hosting claim. No record field is a struct value: only
  handles are copied.
