# Native artifact report

## Verdict: BLOCKED

The pure backend does **not** currently generate a persisted executable.
The C7 frontend integration executes through the in-language interpreter and
invokes the existing encoder only to encode lowered `Code` metrics. No Stage 0
native compilation is used as a hidden fallback for the C7 path.

## Requirement-by-requirement

| Requirement | Status | Evidence |
|---|---|---|
| Real machine-code generation | PARTIAL | `encode_machine_inst`/`encode_*` produce `EncodedInst` bytes; encoder self-test exits 213 |
| Encoder invoked on real lowered code | PASS | `c7_exec` encodes all 100 integrated programs; nonzero byte counts/checksums in `c7_emit.txt` |
| Byte buffer | **BLOCKED** | `CodeBuffer` has only `byte_count/inst_count/checksum/last_byte/capacity`; `append_inst` stores no bytes; no serialization API |
| Jump/call relocation | **BLOCKED** | `lower_func` resolves labels to instruction indices; `encode_jmp/je/jne/call` take rel32 values; no instruction-size/layout pass or fixups |
| Symbol resolution | **BLOCKED** | Calls carry function indices (0/1), not addresses/symbols; no symbol table or linker |
| COFF/PE generation | **BLOCKED** | no COFF/PE writer, section/header/optional-header generation, imports, entry stub or base relocations |
| Entry point / runtime linkage | **BLOCKED** | no PE entry stub, `ExitProcess` import table, or runtime ABI for host/list/record operations |
| Persisted executable output | **BLOCKED** | no code path writes an executable artifact |
| Independent execution | **BLOCKED** | nothing native to execute from the pure path |

## Encoder coverage gaps affecting artifacts

- Machine opcodes 25 (`MovMRSP`) and 26 (`MovRMSP`), used for stack arguments
  beyond the fourth, are not handled by `encode_machine_inst`; the dispatcher
  falls through to `ret`. This silently mis-encodes those programs.
- `CodeBuffer` does not retain bytes, so even the successfully encoded
  instruction stream cannot be emitted.
- Jump and call targets are not byte offsets; the encoder interprets them as
  relative displacements directly, which is only valid for synthetic tests.

## Capacity context

- The 64-slot `Code` cap means a function's lowered machine stream cannot
  exceed 64 entries. Spills can exhaust it even when IR is under 64; the
  integration corpus is sized to fit and larger cases fail closed.
- A native artifact path would also need to place multiple functions, build a
  function address table, patch call rel32 values, and provide a PE entry
  stub plus runtime imports. None of this exists.

## What would be required (not implemented)

1. Byte storage in `CodeBuffer` (append actual bytes, serialize).
2. Two-pass layout: encode to get instruction lengths, compute byte offsets,
   then re-encode jumps/calls with rel32 fixups.
3. Function layout/address table and cross-function call fixups.
4. COFF/PE writer: DOS/PE headers, one or more sections, import descriptor
   for `ExitProcess`, entry point.
5. A runtime ABI for any feature beyond pure integer arithmetic.
6. Independent execution/verification of the persisted artifact.

No mock or synthetic executable was produced. The integration's executable
evidence is interpreter-based and compares against Stage 0 plus independently
computed expected values.
