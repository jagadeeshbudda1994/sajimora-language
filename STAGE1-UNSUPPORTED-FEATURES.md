# Stage 1 Unsupported Features and Reproduced Blockers

## 1. Measured failure

Every real compiler source parses and typechecks with the current frontend,
then **fails at the C7 lowerer**:

| Input | Parser | Checker | c7_lower | Diag |
|---|---:|---:|---:|---|
| `sjm-core/frontend/frontend.sjm` | 0 | 0 | **9** | `STATUS 1` |
| `sjm-core/frontend/c7_lower.sjm` | 0 | 0 | **9** | `STATUS 1` |
| `sjm-core/codegen/pure_regalloc.sjm` | 0 | 0 | **9** | `STATUS 1` |
| `sjm-core/runtime/dynamic_list.sjm` | 0 | 0 | **9** | `STATUS 1` |
| `verification/pure_backend/unsupported/record.sjm` | 0 | 0 | **9** | `STATUS 1` |

Reproduction:

```
cp <source>.sjm verification/frontend/work/input.sjm
target/frontend/frontend.exe
target/frontend/checker.exe
target/frontend/c7_lower.exe      # exits 9
cat verification/pure_backend/work/c7_diag.txt   # STATUS 1
```

The checker accepting the sources is meaningful: the parser/typechecker are
not the blocker. The lowerer/backend/runtime are.

## 2. Exact gates and missing constructs

### Top-level declarations

`c7_lower.sjm:1826-1839` accepts only AST kind 30 (`to` function) and kind 35
(`start application`). `define record` (kind 32) and `define choices` (34) set
`bad = 1`, aborting with `STATUS 1`/exit 9. Every compiler source begins with
record declarations.

### Scalar return/parameter gates

- `c7_lower.sjm:1743`: every parameter type must be Int (tag 1).
- `c7_lower.sjm:1843,1858`: start/function return types must be Int.
- `c7_lower.sjm:1738`: at most 6 parameters.
- `c7_lower.sjm:1456`: at most 6 call arguments.
The sources return records from most functions and use up to 11 parameters.

### Records and member access

- Record construction, field reads, nested records and record parameters are
  not lowered. `lower_expr` has no MemberExpr case (`c7_lower.sjm:1552`).
- IR opcodes 16–19 (RecordAlloc/FieldStore/FieldLoad/Trap) are invalidated in
  `pure_regalloc.sjm:1286-1293`.
- The frame allocator is scalar (`local = 32 + out_args*8 + spills*8`); there
  is no aggregate ABI. The actual sources use 22–25-field records nested two
  levels deep and return them by value.

### Lists and host buffers

- No `List of Int` literal, index read, list parameter/return or list type
  handling in the lowerer; `lower_expr` has no IndexExpr case.
- No `host_buf_new/push/len/get/set` lowering: these calls are not helper
  functions and fail name resolution in `lower_call`.
- The generated PE has no heap/list runtime (see below). Across the four
  stages there are **635 `host_buf_*` calls** and **319 `List of Int` uses**.

### Host file I/O

- No `host_read_file`/`host_write_file` lowering.
- The native PE imports **only `kernel32.dll!ExitProcess`**; there is no file
  API, heap allocator or list runtime in the artifact. The sources issue **26
  file I/O calls** and rely on 635 buffer calls.

### Parameter breadth

The C7 call record has six argument slots (`s1,s2,a3,a4,a5,a6` plus argc).
Supporting 7–11 arguments requires extending the IR call encoding, call
lowering and stack-argument emission. The existing ABI already reserves
outgoing stack space, but the frontend gates and IR shape stop at six.

### Annotated record locals

The parser stores `let x as T be ...` (AST field `c`), but `c7_lower` ignores
it and has no record type/field table. 205 annotated locals exist in
`frontend.sjm`, 14 in `c7_lower.sjm`.

## 3. Native runtime absence

`inspect_pe.py` on a committed native artifact reports:

```
imports: kernel32.dll -> [ExitProcess]
sections: .text, .idata only
```

There is no allocation, buffer, string or file runtime. Compiler behaviors
cannot be observed through a 32-bit exit code alone; Stage 1 verification needs
byte-exact artifact output (see `STAGE1-ADVERSARIAL-AUDIT.md` F1).

## 4. Legacy / stale paths rejected

- `pure_pipeline.sjm` is marked LEGACY/NON-AUTHORITATIVE and fails to compile
  (`ambiguous field 'kind'`). It is not a Stage 1 compiler.
- `target/stage1_sjm_compiler.exe` (3,072 B, SHA-256 `118290ed…`) is rustc/PDB
  output; `target/stage2_compiler.exe` and `stage3_compiler.exe` are identical
  2,560-byte rustc mocks (`143fe624…`). They are rejected and must not be used
  as bootstrap evidence.
- `verification/bootstrap` contains **no** `stage1_compiler.exe` or build
  transcript; the existing `BOOTSTRAP-EVIDENCE.json` is stale and reports
  BLOCKED.

## 5. Consequence

The failures are not missing tests or diagnostics: they are unimplemented
language/runtime capabilities. Stage 1 cannot be claimed, and no Stage 1→2→3
chain exists. The required implementation is specified in
`STAGE1-ABI-DESIGN.md` and `STAGE1-NATIVE-INTEGRATION.md`.
