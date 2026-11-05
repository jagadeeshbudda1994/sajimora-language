# Record Implementation Design

**Status: BLOCKED — design only, not implemented.**
Prerequisites: the aggregate handle ABI in `STAGE1-ABI-DESIGN.md` and the
native runtime.

## Requirements (from the actual sources)

- 74 record definitions across the native-path modules; the largest are
  `TC` (checker, 25 fields), `CS` (c7_lower, 22 fields), `Toks`/`Ast`.
- Nested records (e.g. `TC` contains `Ast`/`Toks`; `CS` contains `Ast`/`Toks`;
  `TR` contains `TC`), list fields, record parameters and record returns.
- Construction with named fields; whole-record assignment; **no field
  assignment** anywhere in the compiler sources.
- Checker must validate field names/types, duplicate fields, unknown fields and
  missing initializers.

## Proposed implementation

1. Checker/lowerer record table: name token → ordered field names/types.
2. Handle representation: record value is an 8-byte pointer to a zeroed arena
   block; field `k` is `[ptr + 8*k]`. Scalars and list/nested handles occupy one
   slot each.
3. Constructor: `RecordAlloc(field_count)` + store each named initializer.
4. Member chain: load handle, then load field; nested chains recurse.
5. Params/returns: pass/return handles in the existing scalar ABI (RCX/RDX/R8/
   R9/stack, RAX). Register allocation and spills are unchanged.
6. Whole-record assignment: handle copy. This is observationally safe for the
   compiler sources because no field is mutated; if general value semantics are
   required, implement a deep copy in the runtime.
7. Typecheck invalid field access and record misuse before lowering; lowerer
   fails closed on anything unresolved.
8. Runtime allocation failures and null handles fail closed.

## Planned tests (not executed — feature blocked)

- empty/1-field/large (64+) records; nested depth 5–10;
- record construction and every field type;
- record parameters, returns, whole-record assignment;
- unknown field, missing field, wrong type, nested invalid access;
- copy/alias behavior vs Stage 0; layout/lifetime/arena exhaustion;
- native vs interpreter vs Stage 0 vs Python oracle, with **file-based output**
  (not exit codes) for multi-field results.

## Why not implemented now

The scalar C7 IR/frame/ABI has no aggregate representation; IR ops 16–19 are
invalidated and `c7_lower` rejects record declarations. Implementing this is the
first prerequisite of the ABI design and touches the checker field table,
lowerer, native runtime and PE import/allocation layer. No record code was
changed in this milestone.
