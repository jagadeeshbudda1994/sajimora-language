# Pure backend integration audit

## Freeze status

- Foundation suite: **14/14 PASS**.
- Frontend suite: **PASS** (100/100 token equivalence, 100/100 acceptance,
  4/4 end-to-end proofs, checker self-check 0 errors).
- Component 7 mutation harness: **PASS** (8 mutations, unchanged).
- Frozen files are byte-unchanged: `frontend.sjm`, `checker.sjm`, `lowerer.sjm`,
  `pure_regalloc.sjm`, `pure_x86_emitter.sjm` (`BACKEND-EVIDENCE.json`).

## 1. Current frontend IR representation

The frontend's existing lowerer (`lowerer.sjm`) emits **textual Sajimora**
(`lowered.sjm`) for the Stage 0 AOT backend. It has no Component 7 `Func`/
`Code` representation. The new `c7_lower.sjm` adds a separate integer-core
Component 7 IR artifact (`c7ir.txt`) without modifying the frozen lowerer.

## 2. Current lowerer output

- One `.sjm` text program, parenthesized expressions, Int-only functions.
- Unsupported constructs return `lower_diag STATUS 1` (exit 9).
- Backend: Stage 0 AOT (`sjm build`), not Component 7.

## 3. Component 7 IR representation

- `Func`: vreg/inst/block/param counts plus 16 parallel 64-slot vectors
  (`ops,dsts,src1s,src2s,imms,a3s..a6s,callees,params,block_first/len/succs`).
- IR opcodes 0–19 (Const..Trap) and 99 Invalid.
- `lower_func` produces `Code` machine ops (0–27) with a prologue, parameter
  moves, block lowering and label fixup by **instruction index**.
- `run_program` interprets `Code` for exactly two functions (`fn0`, `fn1`).
- The new `c7_lower.sjm` emits a compact integer IR; `c7_exec.sjm` builds
  `Func`s with the existing builders and calls the existing
  `compute_liveness` / `allocate_func` / `lower_func` / interpreter.

## 4. The 64-slot limitation

- `Vec` has no length field; `zero_vec()` creates exactly 64 zeros.
- `vset` rebuilds a 64-element list with explicit cases 0..63; there is no
  index 64.
- `func_inst` increments `inst_count` after `vset` regardless.
- Executable probe (`verification/pure_backend/probe_capacity.py`):
  - 65 `func_inst` calls -> `inst_count == 65`, while `imms[63]` still holds
    the 64th value; the 65th instruction is silently not stored. Probe exit 3.
  - `vset` at 0/31/32/63 preserves all writes (exit 15), confirming the limit
    is the absent index 64, not broken storage.
- `Code` has the same 64-slot cap. Lowering with spills can exceed 64 machine
  ops even when IR is under 64; 11 of the first 100 straight-line corpus
  programs failed closed exactly this way. The final 100-program corpus is
  sized below this cap.
- Classification: **fixed-capacity implementation detail**, not register
  allocation logic. A general fix would replace `Vec`/`vset` and all 64-slot
  initializers (a data-structure change to the frozen component), not an
  allocator rewrite.

## 5. Register allocation requirements

- CFG liveness uses integer bit masks (`pow2`/`mask_union`/`mask_diff`), one
  bit per vreg. Practical bit capacity is bounded by i64 arithmetic (~62);
  the 64-slot vectors bound vregs to 64.
- Linear scan over intervals; allocation requires every vreg to have an
  interval (`alloc_start != 999`), otherwise `allocate_func` returns an
  invalid allocation. `c7_lower` defines every vreg it creates.
- Pool: RBX, RSI, RDI, R12-R15 (callee-saved). RAX/RDX reserved for
  return/div, RCX/R8/R9 for argument passing, R10/R11 spill scratch.
- Spill slots and frame size are computed; loops with back-edges are extended
  by liveness.

## 6. Calling convention and stack layout (Windows x64)

- Arguments: RCX, RDX, R8, R9, then stack; 32-byte shadow space; 16-byte
  call-site alignment; RAX return; RDX:RAX for `idiv`.
- Prologue: push RBP, mov RBP,RSP, push used callee-saved, sub RSP,frame.
- Epilogue: add RSP,frame, pop callee-saved, pop RBP, ret.
- Interpreter models the same frame; integration tests exercise calls,
  two parameters, division and spills.

## 7. Encoder instruction coverage

- Encodes: mov RR/RI/RM/MR, add/sub/imul, cqo, idiv, cmp, sete/setne/setl/
  setle/setg/setge, jmp/je/jne, call, ret, push/pop, sub/add rsp, mov rbp/rsp.
- Gaps:
  - Machine ops 25 (`MovMRSP`) and 26 (`MovRMSP`) used for 5+ stack arguments
    are not encoded; `encode_machine_inst` falls through to `ret`, silently
    producing a wrong instruction for those cases.
  - Jump/call operands are relative values, but `lower_func` stores label
    **instruction indices** (calls: function indices); there is no instruction
    size/layout pass to convert them to rel32 byte offsets.
  - `CodeBuffer` has `byte_count/inst_count/checksum/last_byte/capacity`
    only; `append_inst` does not store bytes. There is no way to serialize the
    encoded stream.
  - No COFF/PE writer, sections, relocations, symbol table, entry stub,
    import table or runtime linkage.

## 8. Native artifact generation

**BLOCKED.** The pure backend can encode individual instructions (self-test
exit 213) and `c7_exec` invokes the encoder over real lowered `Code`
(100/100 programs report encoded byte counts/checksums), but bytes are not
retained and there is no artifact writer or relocation/link step. No native
executable is produced by the pure path, and the C7 path does not use Stage 0
as a hidden fallback.

## 9. Missing runtime dependencies

- Lists, strings, dynamic collections and indexing have no IR representation
  or interpreter/ABI runtime.
- Record IR ops (16 RecordAlloc, 17 FieldStore, 18 FieldLoad, 19 Trap) are
  explicitly invalidated by `lower_ir`.
- Host calls (file I/O, buffers) have no IR call/import representation.
- The interpreter supports only `fn0`/`fn1` and a fixed 640-step
  `run_program`; `c7_exec` wraps `machine_step` with a 200,000-step limit but
  still only two functions.

## Incompatibilities identified before modification

1. Textual frontend lowering vs Component 7 `Func` IR → new `c7_lower.sjm`.
2. 64-slot fixed vectors (IR and Code) → capacity checks + fail closed; no
   allocator rewrite.
3. Two-function interpreter and 640-step driver → limited integration subset;
   `c7_exec` uses a longer step wrapper, two functions remain.
4. Missing record/list/host lowering and runtime → fail closed.
5. Encoder has no byte storage/labels/PE → native artifacts BLOCKED.

No Component 7 allocator/liveness/lowering/emitter source was modified.
