# Aggregate Value Model

**Status: design frozen; implementation not started.**

Three designs were evaluated against the actual sources (74 record types,
25-field maximum, nested depth 3, ~1,005 record-parameter functions, no field
assignment, no list index assignment).

## Design A — pointer/handle records (selected)

- Record value is an 8-byte handle to a process-lifetime arena block; field
  `k` at `handle + 8k`; nested records and lists are handles.
- Whole-record assignment copies the handle. Params/returns pass handles in the
  existing integer ABI; liveness/spills remain one scalar per value.
- No field assignment exists in the compiler sources, so handle copy is
  observationally identical to value copy today. A future field-write feature
  must either be rejected or lower to a runtime clone.
- Allocation: bump arena; no free/GC; process lifetime; exhaustion fails closed.
- Complexity: medium. Main risks: import-table/arena layout, field-table
  correctness, aliasing semantics if field writes are ever added.

## Design B — inline/stack aggregate slots (rejected)

- Multi-word records in frame/vreg space, copied per assignment/parameter/
  return; hidden sret for record returns; liveness/spill per word/group.
- Requires changing the scalar vreg/interval model, spill paths, ABI lowering,
  emitter and every function returning records. Frames explode; 4KB stack
  probes are absent. Complexity: very high. No heap needed and true value
  semantics, but it is a redesign of the validated backend.

## Design C — handles plus clone (deferred)

- Same as A, with whole-record assignment lowered to a shallow/deep clone
  runtime call. Strictly additive but costs a call/copy on every reconstructed
  record and needs type descriptors for deep clone. Kept as the escape hatch if
  field assignment/value semantics are introduced.

## Selection rationale

A preserves the validated scalar allocator, liveness, spills, ABI and PE
pipeline. It handles all actual compiler usage. The only semantic exposure is a
future program that writes a field through an alias; the checker already
rejects field assignment (`checker.sjm:1831`), and the language subset has no
list index assignment. `clone` is reserved as a runtime symbol but not used.

## Compatibility constraints

- Record handles are 8-byte values; `pure_regalloc` intervals/spills unchanged.
- No change to the pool of callee-saved registers or call clobber rules.
- Type/field information stays a frontend/lowerer concern; IR carries offsets.
- No GC; process exit is the ownership boundary.

See `AGGREGATE-ABI.md` and `STAGE1-IR-EXTENSION.md` for the frozen contract.
