# Stage 1 Native Backend Integration

**Status: BLOCKED for aggregates/runtime; the scalar native subset remains PASS.**
Evidence: `NATIVE-ARTIFACT-EVIDENCE.json`, `STAGE1-FEATURE-COVERAGE.json`,
`STAGE1-ABI-DESIGN.md`.

## 1. What is already real and frozen

- C7 IR, CFG liveness, linear-scan allocation, spilling and Windows x64 ABI
  lowering are validated (205/205 native differential, 8/8 mutations).
- The pure emitter produces real bytes; branch/call relocations are resolved;
  PE32+ output with a deterministic `.text`/`.idata` image is validated by
  `dumpbin` and an independent parser.
- Generated artifacts import only `kernel32!ExitProcess` and execute standalone.

These components must not be replaced. Stage 1 integration extends them.

## 2. Missing integration

1. **Aggregate handles**: records/lists represented as 8-byte pointers in the
   existing scalar vreg/frame model (see `STAGE1-ABI-DESIGN.md`). No allocator or
   liveness redesign.
2. **Runtime functions**: record arena, host-buffer list runtime, file I/O
   wrappers, bounds/status handling.
3. **Import table**: generalize from `ExitProcess` to a deterministic list of
   kernel32 imports (heap + file APIs), with ILT/IAT/hint-name entries and
   relocation/PE layout checks.
4. **Lowerer integration**: record/list/member/index/host-call lowering, field
   tables, annotated lets, >6 arguments, Int-only gate removal.
5. **Entry initialization**: runtime arena/buffer state initialized before
   `start`; file handles process-lifetime.
6. **Observability**: Stage 1 verification must compare artifact bytes/output
   files, not 32-bit exit codes.

## 3. Planned native tests (not executed — blocked)

- native record construction/read/nesting/params/returns/copy;
- list growth/bounds/records-as-fields/args/returns;
- host read/write of empty/large/compiler-sized files, invalid paths;
- >6 params, large functions, spill-heavy aggregates, deep recursion;
- native vs interpreter vs Stage 0 vs Python oracle with exact file output;
- PE imports/relocations/determinism and absence of Rust/Cranelift/interpreter.

## 4. Risks

- Aggregate handle copy vs value semantics; arena exhaustion.
- Import table/relocation growth without breaking the validated PE path.
- File I/O error/EOF paths and large buffers.
- Code size/rel32 range/compile time for 13k-line sources.
- Hidden fallback temptation: no Stage 0/interpreter may execute the artifact.

No native aggregate or runtime code was added in this milestone.
