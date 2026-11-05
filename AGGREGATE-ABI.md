# Aggregate ABI

**Status: frozen contract; implementation not started.**
Companion: `AGGREGATE-VALUE-MODEL.md`, `STAGE1-IR-EXTENSION.md`.

## Representation

- Record value = 8-byte handle to an arena block of `8 * field_count` bytes,
  16-byte aligned.
- Field `k` (declaration order) is at byte offset `8*k`; all field values are
  8 bytes: Int/Bool scalar, list handle, or nested record handle.
- `RecordAlloc(n)` returns a zeroed handle. The lowerer emits stores for every
  initializer. Empty records allocate 0 bytes and return a distinct handle; the
  runtime reserves at least 8 bytes for a valid non-null pointer.
- Nested records are not flattened; member chains follow handles.
- No field assignment is part of the supported model. The checker rejects
  `set x.field`; whole-record assignment copies the handle.

## Ownership and assignment

- Arena memory lives until process exit; no free/GC.
- Whole-record assignment is a handle copy (reference-immutable records). This
  is compatible with every actual compiler-source use because fields are never
  written after construction. If field writes are added, assignment must
  clone or the checker must forbid aliasing.
- List handles are mutable/shared by design (`host_buf_*` semantics); record
  fields holding lists share the list handle.

## Calling convention

- Record/list handles use the existing scalar Windows x64 convention:
  args 1–4 RCX/RDX/R8/R9, args 5–11 on the stack above the 32-byte shadow
  space, return RAX, callee-saved pool RBX/RSI/RDI/R12–R15.
- The callee prologue already loads parameter `p>=4` from
  `[rbp + 48 + 8*(p-4)]`; `compute_frame` already reserves
  `(max_args-4)*8` outgoing slots. Supporting 11 parameters is therefore an IR
  width/gate extension, not a new ABI.
- Record allocation is a runtime helper call using the same convention:
  `rt_rec_alloc(field_count) -> handle` (argument RCX, result RAX).
- Runtime helpers are leaf functions; they preserve callee-saved registers and
  do not require a stack frame beyond the caller's shadow space.

## Memory and errors

- Arena limit is fixed at build time; overflow is a fail-closed process error
  (exit 134 per the raw-index/host-abort convention) or a compiler diagnostic.
- Null/invalid handles are not produced by the compiler; runtime defensive
  checks return 0/1 or trap according to the helper contract.
- No pointer values cross the artifact boundary or appear in compiler output.

## Verification requirements

- Byte-exact file output for record values (not exit codes).
- Record tests: empty, 1, 25 fields; nested 3 levels; params/returns;
  whole-record assignment; no field assignment; invalid field/type.
- All record-handle uses compare against Stage 0, the C7 interpreter and a
  Python oracle.

## Non-negotiable

The allocator, liveness, spill and PE layers keep their scalar invariants. The
only new backend primitives are record field load/store and an allocation
helper; no aggregate vreg groups, no sret ABI, no changes to the callee-saved
pool.
