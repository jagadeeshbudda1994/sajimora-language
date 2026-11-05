# Stage 1 Aggregate ABI and Runtime Design

**Status: DESIGN ONLY — not implemented.** This contract is the prerequisite for
Stage 1 implementation. It preserves the validated scalar Component 7
allocator/liveness/PE pipeline and adds an aggregate handle model rather than
replacing the register allocator.

## 1. Why handles, not aggregate vregs

The compiler sources use records up to 25 fields, nested two levels, and return
them by value from most functions. Changing every vreg/spill slot to a
multi-word aggregate would touch liveness, linear scan, spilling, ABI lowering
and the interpreter at once.

Instead, an aggregate **value is an 8-byte handle** held in the existing scalar
vreg/frame slot:

- Record handle = pointer to an immutable record block in a process-lifetime
  arena.
- List handle = pointer to a host-buffer object (the existing `host_buf_*`
  model).
- Nested records/lists are handles stored in 8-byte fields.
- Scalars remain Int/Bool in 8-byte slots.

Liveness/register allocation/relocations are unchanged: handles are scalars.
The native emitter needs no new operand class.

## 2. Record layout and semantics

- Field slots in declaration order, 8 bytes each, index resolved by the
  checker/lowerer field table. No packing/bitfields; all compiler fields are
  Int or handle.
- `RecordAlloc(nfields)` returns a zeroed block; the constructor stores every
  initializer. All fields of the compiler's records are explicitly initialized.
- Field read = `load [handle + field_index*8]`; nested chains follow handles.
- Whole-record assignment copies the handle. The compiler sources contain **no
  field assignment** (verified), so handle aliasing is not observable. If
  general value semantics are required later, whole-record assignment must
  deep-copy; this must be decided before implementation.
- Record parameters/returns pass handles in the existing integer argument
  registers/stack slots and return RAX; no new ABI class.
- Arena allocation: `VirtualAlloc`/`HeapAlloc` at startup, bump pointer; no
  free (process lifetime), no GC. Arena growth must fail closed with a status
  rather than fault if exhausted.

## 3. List/host-buffer runtime

`host_buf_*` semantics must match `BOOTSTRAP-HOST-ABI.md` exactly:

| Call | Semantics |
|---|---|
| `host_buf_new()` | empty handle |
| `host_buf_push(h,v)` | append, return same handle; growth doubling |
| `host_buf_len(h)` | length (0 for null) |
| `host_buf_get(h,i)` | value or 0 if `i<0`/`i>=len` |
| `host_buf_set(h,i,v)` | in-place; status 0, or 1 if out of range |

List literals allocate and push; indexing uses `host_buf_get` semantics (raw
`xs[i]` OOB aborts 134 is a separate language rule and must be preserved).
Handles are mutable objects; ownership is process-lifetime with aliasing allowed
by the language.

## 4. Native runtime and imports

The generated PE must import the APIs used by the runtime:

- `VirtualAlloc` or `GetProcessHeap`/`HeapAlloc` for arena and buffer growth.
- `CreateFileA`, `ReadFile`, `WriteFile`, `GetFileSizeEx`, `CloseHandle` for
  `host_read_file`/`host_write_file`.
- `ExitProcess` for process termination.

The PE writer's import descriptor table must be generalized from one import to
a list (ILT/IAT/hint-name entries), preserving the validated layout and
determinism. Runtime wrappers are emitted once per image (position fixed before
relocation), or implemented as hand-written machine-code stubs in `.text`.

File I/O contract: `host_read_file` returns `[status, bytes...]` with status 0
on success and 1 on error; `host_write_file` returns 0/1, low byte of each
element. Handles are process-lifetime; no free is required. Capabilities remain
a checker concern (`io.fs.read`/`io.fs.write`).

## 5. C7 IR and lowerer changes

- Prefer lowering record/list operations to **runtime calls** (scalar handle
  arguments) so the existing IR opcodes and allocator stay valid. IR ops 16–19
  can remain invalid unless profiling shows a benefit.
- `c7_lower` additions:
  - top-level `define record`/`define choices` → type/field tables;
  - record construction → alloc + field stores;
  - member chains → field loads;
  - list literals/indexing → runtime calls;
  - host calls → extern/runtime symbols;
  - annotated `let` types;
  - Int-only return/parameter gates replaced by scalar/handle tags;
  - >6 arguments: extend the call record/frame to N stack arguments. The
    existing `compute_frame` already accounts for `max_args`; the IR call
    encoding and `lower_ir` loop need extension.
- The checker already parses/typechecks the real sources; add field tables and
  diagnostics only where missing.

## 6. Stage 1 toolchain and harness

Keep the four native executables (parser, checker, c7_lower, c7_native)
separate; they communicate through files as today. Stage 1 is the set of
executables compiled by Stage 0 from the real sources. Stage 1 compiles the
same sources to Stage 2; Stage 2 to Stage 3. A harness orchestrates file
copies/invocations, but all compilation is performed by the stage executables.

Verification must use artifact bytes, not exit codes:
- exact output files for tokens/AST/IR/executables;
- SHA-256 of every stage artifact;
- compile the same source with Stage 1/2/3 and compare behavior on a fixed
  valid+invalid corpus;
- anti-circular: change a compiler comment/constant, rebuild, and prove the
  stage output changes accordingly;
- clean-environment run without Rust/Cranelift/Stage 0 available to the stage
  executables.

## 7. Risks

1. Record copy vs alias semantics and nested lifetime.
2. Runtime import table/relocation generalization and entry-time initialization.
3. File I/O failure/EOF and large-source buffers.
4. Code size/rel32 range and compile time for 13k-line sources.
5. Byte-exact verification and observability (no exit-code-only proof).

These are implementation prerequisites, not yet delivered.
