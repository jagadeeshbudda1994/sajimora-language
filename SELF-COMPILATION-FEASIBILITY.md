# Self-compilation feasibility

## Verdict: BLOCKED

The complete compiler cannot currently be compiled and executed by the
supported pure subset. Stage 1 is not claimed.

## Inventory (compiler sources)

| Source | Lines | Functions | Records | `List of Int` | host_buf_* | host file I/O | if | for | set | Largest function |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| frontend.sjm | 2616 | 120 | 14 | 89 | 191 | 8 | 548 | 58 | 519 | 300 lines |
| checker.sjm | 2123 | 118 | 18 | 90 | 175 | 7 | 447 | 38 | 263 | 300 lines |
| lowerer.sjm | 1658 | 71 | 13 | 69 | 302 | 7 | 331 | 30 | 439 | 300 lines |
| c7_lower.sjm | 1584 | 77 | 17 | 80 | 147 | 7 | 333 | 27 | 228 | 300 lines |
| c7_exec.sjm | 3217 | 159 | 13 | 20 | 19 | 4 | 441 | 56 | 529 | 241 lines |

Counts are lexical (source occurrences), not exact typechecked operations.

## Exact unsupported-feature inventory

1. **Dynamic lists / bytes**: every stage uses `List of Int` and
   `host_buf_push/get/len/new/set`. The C7 IR has no list op, the interpreter
   has no list runtime, and the encoder has no host call/import path.
2. **Records**: every stage defines and constructs records (13–18 record types;
   fields include lists and other records). C7 IR defines RecordAlloc/Field*
   opcodes but `lower_ir` invalidates ops 16–19, so records cannot be lowered
   or executed.
3. **Host file I/O**: the compiler reads source/artifacts and writes tokens,
   AST, diagnostics, IR and results through `host_read_file`/`host_write_file`.
   The pure backend has no extern/UL/import representation.
4. **Control flow**: the compiler uses `if`/`otherwise` (hundreds) and `for`
   loops. Component 7 has Jump/BranchIf and CFG support, but the frontend
   `c7_lower` emits only straight-line bodies. Recursion and early returns are
   not emitted by the lowering stage.
5. **Function/IR capacity**: 70–160 top-level functions per stage; the
   interpreter supports exactly two (`fn0`/`fn1`). Largest functions are 241–300
   source lines, far above the 64-instruction/64-vreg fixed-capacity vectors.
   The 64-slot `Code` stream also caps lowered machine instructions at 64.
6. **Calling/ABI breadth**: more than six arguments and stack-argument
   encodings (machine opcodes 25/26) are unsupported by the encoder.
7. **Native artifact**: the pure backend cannot persist or execute an
   executable; self-compilation would produce a compiler artifact that cannot
   run (see `NATIVE-ARTIFACT-REPORT.md`).
8. **Strings/Text**: compiler diagnostics and names are byte lists today, but
   text/string lowering is absent from the backend.
9. **Error/trap handling**: Trap IR is invalidated; no runtime panic model.

## What is technically feasible now

- Individual tiny Int functions (straight-line, ≤2 functions, ≤64 IR and
  machine ops) can be compiled by the frontend into C7 IR and executed by the
  Component 7 interpreter, with the allocator/liveness/ABI reused and the
  encoder invoked on the lowered Code.
- The frontend itself (lexer/parser/typechecker) remains Stage 0-compiled;
  that is not self-hosting.

## Required milestones before any self-hosting claim

1. Dynamic vector/byte-buffer support in Component 7 (replace the fixed
   64-slot representation) and N-function interpreter support.
2. Frontend lowering for branches, loops, early returns/recursion and
   multi-function programs.
3. A record/list/string memory layout and runtime, including bounds behavior.
4. Host call/import lowering and a pure native artifact/link path (bytes,
   relocations, PE/entry/runtime imports).
5. A clean-environment sequential build of the compiler by itself, with
   equivalence and anti-circular evidence.

Until all of these exist, **Stage 1 remains BLOCKED**.
