# Native Runtime Interface

**Status: design frozen; implementation not started.**

## Runtime symbol namespace

- User functions retain indices `0..nf-1`; the entry is `nf-1`.
- Runtime helpers use a reserved virtual-ID namespace handled by the native
  driver and the interpreter; IDs never collide with user indices.
- Records: `rt_rec_alloc(field_count) -> handle`.
- Lists: `rt_buf_new`, `rt_buf_push`, `rt_buf_len`, `rt_buf_get`, `rt_buf_set`.
- Files: `rt_read_file(path_handle) -> list_handle`, `rt_write_file(path_handle,
  data_handle) -> status`.
- Future `clone` reserved; not used.

## Calling convention

- Windows x64: integer/handle args in RCX/RDX/R8/R9, args 5–11 on the stack above
  shadow space, result RAX. Helpers are leaf functions; they preserve RBX, RSI,
  RDI and R12–R15. Call sites are 16-byte aligned and already reserve shadow
  space.
- The caller's allocator pool is callee-saved only, so helper calls cannot
  clobber live user values.

## Code generation

- Preferred: hand-written machine stubs emitted once per image, with RIP-relative
  displacements patched after section layout, like the existing entry stub.
- Record field load/store may use new machine ops with `[base+disp]` addressing
  rather than calls (hot path); allocation remains the helper.
- No Cranelift, Rust or interpreter code is linked into the artifact.
- File I/O stubs import kernel32 `CreateFileA`, `ReadFile`, `WriteFile`,
  `GetFileSizeEx`, `CloseHandle` through a generalized ILT/IAT table. The arena
  path needs no imports.
- Runtime init sets arena cursor/limit; no shutdown/free.

## Error behavior

- Arena exhaustion and raw-index out-of-range: exit 134 (fail closed).
- Null/out-of-range safe get: 0; safe set: status 1.
- File errors: status 1 in the returned list/status, never silent success.
- Missing/invalid capabilities are rejected by the checker before lowering.

## PE requirements

- Add `.data`/`.bss` for arena state/space; preserve `.text`/`.idata` layout,
  entry stub, deterministic section ordering and fixed image base.
- Generalize import descriptors to a list, preserving offset/relocation
  correctness and byte determinism.
- Independent inspector must validate 3+ sections, imports, entry and zero-raw
  `.bss`.

## Verification

- File/byte-exact outputs for aggregate results; never exit codes alone.
- Native vs Stage 0 vs C7 interpreter vs Python oracle.
- Separate-process execution after the compiler exits; no Stage 0/Rust/Cranelift
  available to the stage executables.
