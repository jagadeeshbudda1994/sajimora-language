# Stage 1 IR Extension

**Status: frozen contract; implementation not started.**
This is the smallest extension that preserves the validated scalar register
allocator, spills and PE pipeline.

## 1. Record IR opcodes (reuse invalidated 16–18)

Liveness and interval construction already model these opcodes
(`pure_regalloc.sjm:413-420,768-775`); only `lower_ir` invalidates them
(`:1286-1293`).

| Op | Meaning | Fields | Def/Use |
|---|---|---|---|
| 16 | `RecordAlloc` | `d=dest handle`, `imm=field_count` | def d |
| 17 | `FieldStore` | `s1=handle`, `s2=value`, `imm=byte offset` | use s1,s2 |
| 18 | `FieldLoad` | `d=dest`, `s1=handle`, `imm=byte offset` | use s1, def d |
| 19 | `Trap` | — | stays invalid for now |

- Field offset is `8 * declaration_index`; the lowerer owns the field table.
- `RecordAlloc` lowers to `MovRI RCX, field_count; Call rt_rec_alloc; move RAX
  to dest/spill`.
- `FieldStore/Load` lower to machine ops 28/29 (below); no runtime call.

## 2. Machine ops 28/29 (base+disp)

The current emitter only has `[rbp-disp]` and `[rsp+disp]`.

| Op | Encoding | MachineInst fields |
|---|---|---|
| 28 | `mov dest, [base + disp]` | `dest_reg=dest`, `src_reg=base`, `stack_offset=disp` |
| 29 | `mov [base + disp], src` | `dest_reg=base`, `src_reg=src`, `stack_offset=disp` |

- ModRM mod=01 disp8 (disp 0..127) or mod=10 disp32; if `base&7 == 4`
  (RSP/R12) emit SIB `0x24`; REX.B for base>=8, REX.R for reg>=8, REX.W.
- No silent fallback: invalid base/disp invalidates the instruction.
- Byte-level tests cover RAX/RBX/R12/R15 bases and disp 0/127/128/256.

## 3. Calls and 11 arguments

- Add one flat `aexts` vector to `Func` (args 6–10) rather than five vectors;
  extend `make_empty_func`, `func_inst`, liveness/intervals op14, `lower_ir`
  op14, and both IR readers.
- IR text: 15 integers per instruction: `op d s1 s2 imm a3 a4 a5 a6 callee
  a7 a8 a9 a10 a11`. Unconditional format, one reader path.
- `c7_lower`: params/args cap 6→11; gate removal; `cs_emit` widens.
- `compute_frame` already sizes `(max_args-4)*8`; prologue already loads
  `[rbp+48+8*(p-4)]`; `call_stack_off` generalizes to k=10.
- Runtime helper calls use the same ABI and a reserved virtual callee namespace
  remapped by the native driver; helper IDs never collide with user functions.

## 4. Lists and host calls

- No new IR op for lists initially: lower literals to `host_buf_new/push`;
  indexing to `host_buf_get`/checked raw get; `host_buf_*` maps to runtime
  helpers; `host_read_file`/`host_write_file` map to runtime helpers.
- Helpers use the Call op with reserved virtual IDs; IO results are list
  handles/status Ints.
- Host builtins are resolved by name token in `lower_call` before user-function
  lookup; unknown names still fail closed.

## 5. Lowerer type/field tables

- Build a record table from top-level kind 32 (`a=name`, `b=field chain`,
  `c=count`), field kind 33 (`a=name`, `b=type`), in declaration order.
- Add `c_rtok/c_rfirst/c_rcnt` and a parallel `c_vtype` (vreg type) to `CS`.
- Type tags: 1 Int, 2 Bool, 6 List, 7 Named record, 100+list, 1000+record index.
- Record literal kind 9 (`a=record name`, `b=field-init chain`), field init 11
  (`a=key`, `b=value`), member 16 (`a=base expr`, `b=field token`), annotated
  let 20 (`c=type`), set 21 rejects member writes.
- Member chains resolve base vreg type, field index; nested loads recurse.
- Record params/returns use handles; remove Int-only gates at `c7_lower.sjm`
  `1743/1843/1858`; top-level gate accepts record declarations.

## 6. Readers, executor, validator

- `c7_native`/`c7_exec` readers: 15 fields, argc ≤11, opcodes 0..18, callee
  bounds allow runtime IDs.
- Native driver call relocation maps runtime IDs to stub offsets; user calls use
  `fn_first`.
- Interpreter: op16/17/18 and machine 28/29; record allocation from a machine
  arena, field load/store via machine memory; helper calls for lists/files
  (initially fail closed if not implemented).
- Validator pre-checks field offsets/counts and runtime callee IDs; unsupported
  constructs still invalidate.

## 7. Patch sequence

1. Emitter ops 28/29 + byte tests.
2. Func `aexts`, liveness/intervals op14 7–11 args, lower_ir 16–18 and op14.
3. Re-run `compose_c7_exec.py`/`compose_c7_native.py`; update both readers.
4. Native arena/helper stubs and `.data/.bss`; interpreter record semantics.
5. `c7_lower` record/list/host/type tables and gate removal.
6. Hand-built IR tests, then record/list semantic corpus, then real modules.

## 8. Risks

- Regenerated `c7_exec.sjm`/`c7_native.sjm` drift; always re-run composers.
- SIB/R12 addressing and disp8/32 boundaries.
- Runtime helper IDs vs user indices and call relocation.
- Field-table correctness across 74 records; nested chains.
- Handle alias semantics; arena ceiling.
- PE import/section layout regression.
- No Stage 0/Cranelift/Rust fallback may be used for any of this.
