# Stage 1 Language Requirements

Baseline: `bcb7337`. Evidence: `STAGE1-BASELINE-EVIDENCE.json`,
`STAGE1-FEATURE-DEPENDENCY-GRAPH.json`, `STAGE1-FEATURE-COVERAGE.json`.

This is the acceptance target for the compiler source, derived from the actual
`.sjm` sources (not synthetic programs).

## 1. Native-path modules

The four-stage native toolchain is:

```
frontend.sjm  -> AST/token artifacts
checker.sjm   -> diagnostics
c7_lower.sjm  -> c7ir.txt
c7_native.sjm -> native.exe
                 = pure_regalloc.sjm + pure_x86_emitter.sjm + c7_native_driver.sjm
```

`lowerer.sjm` is the textual Stage 0 proof path, and `pure_ir.sjm`,
`pure_coff_writer.sjm`, `pure_pe_linker.sjm` and `pure_pipeline.sjm` are not in
the native path (`pure_pipeline.sjm` is explicitly LEGACY/NON-AUTHORITATIVE and
fails to compile on the Stage 0 ambiguity guard).

## 2. Per-module requirements

| Source | Lines | Fns | Records | `List of Int` uses | `host_buf_*` | file I/O | Largest fn |
|---|---:|---:|---:|---:|---:|---:|---:|
| `frontend.sjm` | 2616 | 120 | 14 | 89 | 191 | 8 | ~300 lines |
| `checker.sjm` | 2148 | 121 | 18 | 90 | 175 | 7 | ~300 lines |
| `c7_lower.sjm` | 1878 | 91 | 18 | 84 | 174 | 7 | ~300 lines |
| `c7_native.sjm` | 3135 | 163 | 13 | 52 | 65 | 4 | 241 lines |
| `pure_regalloc.sjm` | 2156 | 99 | 8 | 1 | 12 | 0 | 241 lines |
| `pure_x86_emitter.sjm` | 1127 | 58 | 3 | 3 | 18 | 0 | 210 lines |

Across these modules: **13,060 lines, 652 functions, 74 record definitions,
635 `host_buf_*` calls, 26 file I/O calls, 319 `List of Int` uses**, maximum
11 parameters, functions up to ~300 source lines.

## 3. Constructs actually required

- Record declaration, construction, field read, record parameters/returns,
  nested records, whole-record assignment. **No field assignment** occurs.
- `List of Int` values: literals, indexing, parameters/returns, and
  `host_buf_new/push/len/get/set` (the buffers are handles mutated in place).
- `host_read_file` / `host_write_file` for source and artifact I/O.
- `if/otherwise`, `for` ranges, recursion/mutual recursion, early returns.
- Annotated `let x as T be ...` (205 in frontend, 14 in c7_lower) so record
  fields can be resolved.
- More than 6 parameters/arguments (maximum 11).
- Multiple top-level functions (70–163 per module) and non-Int returns
  (records are returned by value from most functions).

## 4. Not required (defer)

- `for each` — zero uses in the native-path sources.
- String/Text literals — zero in the four stages; diagnostics and paths are
  byte lists (`List of Int`). Strings can be deferred.
- Field assignment, list index assignment, imports/modules, generics beyond
  `List of Int`, floats, maps, exceptions, `while`.
- `pure_coff_writer.sjm`, `pure_pe_linker.sjm`, `pure_ir.sjm`, `pure_pipeline.sjm`
  are not needed for the four-stage native toolchain.

## 5. Ordered minimum feature set

1. **Record aggregate model** — layout, constructors, field loads, nested
   records, record params/returns, whole-record assignment.
2. **Top-level declaration acceptance** — `define record` (AST kind 32) and
   `define choices` (34), plus annotated record locals.
3. **`List of Int` + `host_buf_*` runtime** — literals, indexing, buffer
   handles, bounds behavior, passing/returning handles.
4. **Host file I/O runtime** — source/artifact read/write with capability and
   error status.
5. **Parameter breadth** — >6 arguments, including the 11-argument functions.
6. **Driver/composition** — the four native stages remain separate executables;
   a bootstrap harness composes/invokes them without Stage 0.

## 6. Hard blocker

The current C7 value model is scalar: IR ops 16–19 (RecordAlloc/FieldStore/
FieldLoad/Trap) are explicitly invalidated (`pure_regalloc.sjm:1286-1293`), the
frame is 8-byte slots, and calls carry at most six argument fields. The actual
sources return 22–25-field nested records by value from most functions and
issue 635 buffer calls. This is not a missing opcode; it is a missing aggregate
value/ABI layer and native runtime. See `STAGE1-ABI-DESIGN.md`.

The parser and checker **already accept** the real sources (all probes:
parser=0, checker=0); the failure is at `c7_lower` (exit 9, `STATUS 1`) because
records/lists/member access/host calls are not lowered. That establishes the
lowerer/backend as the implementation target rather than the parser.

No self-hosting claim is made here.
