# Relocation and Symbol Resolution

Sources: `c7_native_driver.sjm` (`emit_func`, driver), `c7_native.sjm`.
No linker is used: the native stage lays out functions, resolves every
reference, and writes the final image.

## 1. Symbols

The function symbol table is `ng_first: Vec`, indexed by IR function index.
Each entry is the function's byte offset in `.text`.

- Helpers are indices `0 .. H-1` in source order; `start application` is
  index `H` (the last IR function).
- The call graph is resolved by name in the frontend lowerer; the IR `Call`
  instruction stores the callee index. Forward references and recursion need
  no special handling because the table is complete before calls are patched.
- There is one external symbol: `kernel32.dll!ExitProcess`. It is resolved by
  the Windows loader through the import table; the generated code calls it
  indirectly through the IAT (see `PE32-PLUS-WRITER.md`).

## 2. Two-pass local branch relocation

`lower_func` resolves block labels to **local instruction indices** within the
function's `Code`. For each function:

1. Encode every instruction once, recording `offs[i]` (byte offset in the
   function) and `len[i]`.
2. Append the function bytes to the global `.text`.
3. For every `Jmp`/`Je`/`Jne` (`op 14/15/16`), compute

   ```
   rel32 = offs[target] - (offs[i] + len[i])
   ```

   and patch the four bytes at `base + offs[i] + (len[i] - 4)`.
   `base` is the function's starting byte offset.

Instruction lengths are independent of the displacement value, so one length
pass is sufficient before patching.

## 3. Function-call relocation

Calls are patched after all functions are laid out:

1. During encoding, each `Call` records the offset of its `E8` rel32 field and
   the callee index (`ng_call_off`, `ng_call_fn`).
2. After the function table is complete:

   ```
   rel32 = fn_first[callee] - (call_field_offset + 4)
   ```

   and the four bytes are patched. This resolves forward calls, recursion and
   mutual recursion.

The entry stub's `call start` is patched the same way (`start` is
`fn_first[nf-1]`), and its `call [rip+IAT]` displacement is patched once the
`.idata` RVA is known.

## 4. Validation and failure modes

- Branch targets must satisfy `0 <= target < instruction_count`; otherwise
  compilation fails with `STATUS 1` and exit 9.
- Call targets must satisfy `0 <= callee < function_count`.
- Every rel32 is checked against `[-2^31, 2^31-1]`; out-of-range values abort
  compilation.
- The IR reader rejects truncated input, invalid opcodes, out-of-range vregs,
  invalid block ranges and invalid successors before encoding.
- Invalid instructions poison the buffer and abort at the driver.
- No relocation is ever silently dropped or resolved to zero.

## 5. Image-base and external relocation policy

The image is linked at the preferred base `0x140000000` with
`DllCharacteristics = 0` (no `DYNAMIC_BASE`). The code uses RIP-relative
control flow and no absolute addresses, so no base relocation section is
required. The loader must be able to map the image at the preferred base; if
it cannot, the process fails to load. This is a deliberate minimal-writer
limitation, documented in `PE32-PLUS-WRITER.md`.

## 6. Evidence

- 205/205 native programs include multi-function calls, recursion, mutual
  recursion, six-argument calls and 10-function chains.
- `bad_call_target` IR is rejected (exit 9, `STATUS 1`, no executable).
- Truncated IR is rejected (exit 9).
- Native results equal the C7 interpreter and Stage 0 for every program.

Status: **PASS** for the supported image model.
