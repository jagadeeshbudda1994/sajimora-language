# Component 7 Encoder Correctness

Source: `sjm-core/codegen/pure_x86_emitter.sjm` (pinned commit `e65b11d`).
The emitters are also composed into `c7_exec.sjm` by
`verification/pure_backend/compose_c7_exec.py`.

## 1. Audit result, opcode by opcode

| Machine op | Meaning | Encoding | Status |
|---|---|---|---|
| 0 | MovRR | `48 89 /r` (REX.R/B from src/dst) | correct |
| 1 | MovRI | `48 B8+rd imm64` | correct |
| 2 | MovRM | `48 8B /r` with `[rbp−disp8/32]` | correct |
| 3 | MovMR | `48 89 /r` with `[rbp−disp8/32]` | correct |
| 4 | AddRR | `48 01 /r` | correct |
| 5 | SubRR | `48 29 /r` | correct |
| 6 | ImulRR | `48 0F AF /r` | correct |
| 7 | CmpRR | `48 39 /r` | correct |
| 8–13 | SetE/NE/L/LE/G/GE | `0F 9x /0` (+`41` for r8–r15) | correct |
| 14 | Jmp | `E9 rel32` | correct; target supplied as rel32 |
| 15 | Je | `0F 84 rel32` | correct |
| 16 | Jne | `0F 85 rel32` | correct |
| 17 | Call | `E8 rel32` | correct; target supplied as rel32 |
| 18 | Ret | `C3`, or `mov rax,src; C3` | correct |
| 19 | Push | `50+rd` / `41 50+rd` | correct |
| 20 | Pop | `58+rd` / `41 58+rd` | correct |
| 21 | SubRsp | `48 81 EC imm32` | correct |
| 22 | AddRsp | `48 81 C4 imm32` | correct |
| 23 | Cqo | `48 99` | correct |
| 24 | Idiv | `48 F7 /7` (e.g. `F9` for rcx) | correct |
| 25 | MovMRSP `[rsp+off]←src` | `48 89 /r`, SIB `24`, disp8/32 | **added** |
| 26 | MovRMSP `dst←[rsp+off]` | `48 8B /r`, SIB `24`, disp8/32 | **added** |
| 27 | MovRbpRsp | `48 89 E5` | correct |

## 2. Defects fixed

1. **Silent RET fallback.** The dispatcher ended with `return encode_ret()`,
   so opcodes 25/26 and every opcode ≥28 silently encoded as `RET`.
   Now: opcodes outside 0..27, invalid instruction flags, invalid physical
   register ids, negative frame/stack offsets and negative rsp immediates
   return `make_invalid_inst()` (length 0, `is_valid = 0`).
2. **Missing stack-relative encoders.** 25/26 now use RSP-relative SIB
   addressing with `disp8` for offsets 0..127 and `disp32` above. Verified:
   - `mov [rsp+24], rbx` → `48 89 5C 24 18`
   - `mov rbx, [rsp+24]` → `48 8B 5C 24 18`
   - `mov [rsp+256], rbx` → `48 89 9C 24 00 01 00 00`
3. **Invalid results were counted.** `append_inst` now poisons the
   `CodeBuffer` (`is_valid = 0`), does not add bytes or instructions, and keeps
   the poison sticky. The executor's `emit_code` returns an invalid buffer if
   any instruction fails, and the driver exits 9 instead of writing a result.
4. **Register validation.** `phys_ok` enforces 0..15 for every physical
   register operand; unknown ids (including 99) no longer leak into REX/ModRM
   bit fields.
5. **disp8 boundary.** `[rbp−offset]` uses disp8 only for
   `−127 ≤ offset ≤ 128` (disp8 represents `−128..127`); larger magnitudes use
   disp32.

## 3. Relocation and control-flow offsets

`emit_code` performs two passes over the lowered `Code`:

1. Encode each instruction to obtain its length and byte offset.
2. Re-encode branches/calls with `rel32 = target_offset − (instruction_offset
   + 5)`. Jumps and conditional branches target an instruction index within
   the function; calls target `fn_first[callee]`, the callee's first
   instruction. Targets outside the code or function table invalidate the
   buffer.

This validates offset arithmetic and opcode widths. It does **not** produce a
byte image: `CodeBuffer` still stores only `byte_count`, `inst_count`,
`checksum`, `last_byte`, `capacity` and `is_valid`. There is no relocation
table, symbol table, import table, entry point or PE/COFF writer.

## 4. Executable evidence

- `sjm run sjm-core/codegen/pure_x86_emitter.sjm` exits **213**; the extended
  suite adds 27 checks for opcodes 25/26, disp32, unsupported opcodes, invalid
  registers, invalid flags and buffer poisoning.
- The 205-program differential invokes the encoder on every lowered program and
  requires `byte_count > 0` (205/205).
- The component 7 mutation suite still detects all 8 defects, including
  "unsupported opcode becomes a move" (now doubly guarded by the dispatcher
  and the invalid buffer).

## 5. Status

Encoder correctness for opcodes 0–27: **PASS**. Unsupported instructions
invalidate rather than becoming RET/MOV: **PASS**. Native executable
generation: **BLOCKED** — no bytes, relocation pass, PE writer or runtime
linkage exists, and no executable artifact is claimed.
