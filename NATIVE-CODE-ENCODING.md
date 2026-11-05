# Native x86-64 Code Encoding

Sources: `sjm-core/codegen/pure_x86_emitter.sjm` (encoder library),
`sjm-core/frontend/c7_native_driver.sjm` (per-function byte emission),
`sjm-core/frontend/c7_native.sjm` (deterministic composition).

## 1. Real byte storage

`CodeBuffer` now owns a host-buffer byte list in addition to counts/checksum:

```
CodeBuffer { bytes, byte_count, inst_count, checksum, last_byte, capacity, is_valid }
```

`append_inst` appends the `EncodedInst` bytes (`b0..b(len-1)` + `len`). Invalid
instructions poison the buffer and add no bytes. The native driver reuses this
buffer for every function, so the bytes written into `.text` are exactly the
encoder output, not a checksum or a later reconstruction.

## 2. Instruction encodings

| Op | Form | Bytes |
|---|---|---|
| 0 | mov r64, r64 | `REX.W 89 /r` (reg=src, rm=dst) |
| 1 | mov r64, imm64 | `REX.W B8+rd imm64` |
| 2 | mov r64, [rbp−off] | `REX.W 8B /r`, mod=01 disp8 (−127..128) or mod=10 disp32 |
| 3 | mov [rbp−off], r64 | `REX.W 89 /r` |
| 4 | add r64, r64 | `REX.W 01 /r` |
| 5 | sub r64, r64 | `REX.W 29 /r` |
| 6 | imul r64, r/m64 | `REX.W 0F AF /r` (reg=dst, rm=src) |
| 7 | cmp r64, r64 | `REX.W 39 /r` |
| 8–13 | sete/setne/setl/setle/setg/setge | `0F 9x C0` then `REX.W 0F B6 /r` |
| 14 | jmp rel32 | `E9 rel32` |
| 15 | je rel32 | `0F 84 rel32` |
| 16 | jne rel32 | `0F 85 rel32` |
| 17 | call rel32 | `E8 rel32` |
| 18 | ret (RAX) | `C3`; otherwise `mov rax, src; C3` |
| 19/20 | push/pop | `50+rd` / `41 50+rd` for r8–r15 |
| 21/22 | sub/add rsp, imm32 | `48 81 EC/C4 imm32` |
| 23 | cqo | `48 99` |
| 24 | idiv r/m64 | `REX.W F7 /7` |
| 25 | mov [rsp+off], r64 | `REX.W 89 /r`, SIB `24`, disp8/disp32 |
| 26 | mov r64, [rsp+off] | `REX.W 8B /r`, SIB `24`, disp8/disp32 |
| 27 | mov rbp, rsp | `48 89 E5` |

REX = `0x40 | W*8 | R*4 | B`; `phys_to_hw` maps the 16 C7 physical register ids
to x86 hardware numbers. ModRM uses mod/reg/rm with register numbers masked to
3 bits; REX carries the high bit. RSP-relative memory requires SIB `0x24`
(scale=0, index=none, base=RSP).

The allocator only uses RBX, RSI, RDI, R12–R15; R10/R11 are spill scratch.
RAX holds returns/division, RCX/RDX/R8/R9 are ABI argument registers.

## 3. Correctness defects found and fixed

1. **`setcc` wrote only AL.** The upper 56 bits of the destination kept stale
   data, so a true comparison could look false (and vice versa). Each setcc is
   now `setcc al; movzx r64, al`, which materialises 0/1 in the full register.
   This was found by native execution (if/recursion returned wrong branches),
   not by the interpreter, which models full-register setcc values.
2. **Negative 64-bit immediates were negated.** `split_u64_byte(-1, k)`
   returned the bytes of +1. The splitter now performs a floor-division
   two's-complement decomposition, so `mov rax, -1` is all `FF`.
3. **IMUL operand order** in the independent reference was wrong, not the
   emitter; the reference now uses reg=dst, rm=src like the emitter.

## 4. Prologue, epilogue and stack

`lower_func` emits:

```
push rbp
mov rbp, rsp
push <each used callee-saved pool register>
sub rsp, frame
... parameters and body ...
add rsp, frame
pop <callee-saved in reverse>
pop rbp
ret
```

`compute_frame` chooses a frame that keeps RSP 16-byte aligned at every call.
Arguments 1–4 use RCX/RDX/R8/R9; arguments 5–6 are written above the 32-byte
shadow space with opcode 25 and read by the callee at `[rbp+48]`/`[rbp+56]`.
The entry stub aligns RSP before calling the start function (see
`NATIVE-RUNTIME-DESIGN.md`).

## 5. Failure behaviour

- Unsupported opcode (<0, >27), invalid physical register, invalid
  instruction flag, negative stack offset, negative RSP adjustment → an
  invalid `EncodedInst` (len 0, is_valid 0).
- `append_inst` poisons the `CodeBuffer`; the native driver aborts with
  `STATUS 1` and exit 9.
- No instruction ever falls through to RET, MOV or NOP.

## 6. Evidence

- `sjm run sjm-core/codegen/pure_x86_emitter.sjm` → **213**; the extended
  suite asserts exact bytes for stack-relative loads/stores, disp32,
  unsupported opcodes, invalid registers, invalid flags and buffer poisoning.
- `python verification/pure_backend/probe_encoder_bytes.py` → **44/44**
  cases match an independent Python encoder, including negative immediates,
  disp8/disp32 boundaries, high registers, setcc zero-extension, relative
  branches/calls and all invalid cases. Evidence: `ENCODER-BYTE-EVIDENCE.json`.
- All 205 native executables are accepted by `dumpbin -headers/-imports` and
  by the independent PE inspector; execution validates the bytes end-to-end.

Status: **PASS** for the supported opcode set.
