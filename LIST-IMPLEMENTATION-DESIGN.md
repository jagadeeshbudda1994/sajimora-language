# Dynamic List and Buffer Implementation Design

**Status: BLOCKED — design only, not implemented.**
Prerequisites: aggregate handle ABI and native runtime.

## Requirements

- `List of Int` literals, indexing, parameters/returns, fields in records.
- `host_buf_new/push/len/get/set` with the exact Stage 0 semantics:
  - `new` → empty; `push` appends and returns the same handle with doubling;
  - `len` → length (null → 0);
  - `get` → value or 0 for negative/out-of-range;
  - `set` → in-place, status 0 or 1 for out-of-range.
- 319 `List of Int` uses, 635 `host_buf_*` calls in the native-path modules.
- Bounds: safe get/set statuses; raw `xs[i]` out-of-bounds abort behavior must
  match the language/Stage 0 (documented as exit 134).

## Proposed implementation

1. Handle representation: pointer to `{data*, len, cap}` (the existing host ABI
   object model). Handles are mutable; aliasing is allowed.
2. Runtime functions in the generated image:
   - `buf_new` (allocate metadata + initial capacity),
   - `buf_push` (grow via HeapAlloc/VirtualAlloc, copy, append),
   - `buf_len`, `buf_get` (bounds), `buf_set` (bounds/status).
3. List literal lowering: `new` + repeated `push`.
4. Indexing lowering: `buf_get`; invalid indices follow the specified status or
   trap rule.
5. Lists as record fields and function args/returns are just handles (8-byte
   scalars); no allocator/liveness changes.
6. Ownership: process-lifetime arena/heap; no GC, no free. Growth failure must
   fail closed.
7. Extend `c7_lower` calls for host buffer builtins and list operations; extend
   the PE import/runtime layer.

## Planned tests (not executed — feature blocked)

- empty, 1, 1000, 100k elements; repeated push growth;
- index 0 and len−1; negative, len, huge indices (get/set/raw distinction);
- lists in record fields; nested lists if used (not in compiler sources);
- list args/returns; aliasing and resize; bounds status;
- native vs interpreter vs Stage 0 vs Python oracle with **byte-exact output**
  for large lists (exit codes cannot observe list contents).

## Why not implemented now

The generated PE has no heap/list runtime, and the lowerer has no list literal
or indexing support. No list code was changed in this milestone.
