# Frontend IR and backend integration

## Pipeline

```
external .sjm source
  -> parser stage   (frontend.sjm)  : lex + parse -> ast.txt / ast_head.txt
  -> checker stage  (checker.sjm)   : typecheck    -> types.txt / type_diag.txt
  -> lowering stage (lowerer.sjm)   : Int core     -> lowered.sjm
  -> Stage 0 AOT backend (sjm build)-> independent native PE
  -> execute the PE and compare with the reference compiler
```

Each stage is a genuine `.sjm` program built by Stage 0's native Cranelift
object path (no rustc fallback). The stages are separate processes because the
combined parser+checker module exceeded the working envelope of the current
Stage 0 native codegen during development; splitting also makes the artifact
boundary explicit. The parser/checker stages consume each other's artifacts
through files, not through hidden in-process state.

## Lowering

`lowerer.sjm` reads the AST and emits a **lowered Sajimora program** for the
Int core subset:

- functions with Int parameters/returns, `let`/`let mutable`, `set`,
  `if`/`otherwise`, `for` ranges, `return`, `break`/`continue`;
- Int arithmetic and comparisons, boolean `and`/`or`, user calls, parentheses;
- every binary expression is parenthesized to avoid precedence/associativity
  surprises in the backend;
- unsupported constructs (records, lists, text, floats, member/index nodes,
  multiword names, non-Int signatures) cause a clean `lower_diag STATUS 1` and
  exit 9 instead of a silent miscompile.

The emitted `lowered.sjm` is the IR consumed by the existing Stage 0 backend.
It is compiled by `sjm build` (native Cranelift object -> PE) and executed as a
separate process. This satisfies source-driven compilation, IR generation,
existing-backend integration, and independent executable output for the tested
Int core. It is not a Component 7/x86 executable path.

## Proof results

| Program | Source | Expected | Artifact exit | Reference `sjm run` |
|---|---|---|---|---|
| `service.sjm` (gcd + collatz) | external file | 117 | 117 | 117 |
| `arithmetic.sjm` (even/odd loop + arithmetic) | external file | 85 | 85 | 85 |
| `fib.sjm` (recursion) | external file | 55 | 55 | 55 |
| `primes.sjm` (nested loops + early return) | external file | 15 | 15 | 15 |

The expected values were computed independently in Python; the artifacts were
built by Stage 0's native Cranelift backend and executed as independent PEs.
The frontend never embeds the source or the expected result: the input is read
from an external file and the lowered program is written to an external file.

## Blocked / not integrated

- **Component 7 / x86 emitter executable integration**: the validated allocator,
  lowering and encoder remain separate; there is no host capability to map/run
  emitted code and no pure PE writer wired into this pipeline, and Component 7
  uses a 64-slot IR representation. No claim of that integration is made.
- **Records/lists/text lowering** is not implemented; they are parsed and
  typechecked but rejected by the lowering stage.
- **Stage 1 self-hosting** remains BLOCKED: the frontend does not compile its
  own source end-to-end (the lowering subset is Int-only).
