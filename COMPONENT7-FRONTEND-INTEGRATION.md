# Component 7 frontend integration

## Pipeline

```
external .sjm source
  -> parser (frontend.sjm)      : tokens + AST
  -> checker (checker.sjm)      : types
  -> c7_lower (c7_lower.sjm)    : Component 7 IR artifact (c7ir.txt)
  -> c7_exec (c7_exec.sjm)      : Func construction -> CFG liveness
                                  -> interval allocation -> ABI lowering
                                  -> in-language Code interpreter
                                  -> pure x86 encoder invoked on Code
```

`c7_lower` and `c7_exec` are new stages. The frozen frontend stages and
Component 7 source are unchanged; `c7_exec` is composed from the existing
`pure_regalloc.sjm` and `pure_x86_emitter.sjm` with their test drivers removed.

## IR artifact

A compact integer-only format:

```
<func_count>
<param_count> <vreg_count> <inst_count> <block_count>
<param vreg> ...
<op> <dest> <src1> <src2> <imm> <a3> <a4> <a5> <a6> <callee>   (per inst)
<block_first> <block_len> <succ1> <succ2>                       (per block)
```

`c7_lower` emits start first (function 0), an optional helper second
(function 1), and fails closed for anything outside the accepted subset.
`c7_exec` builds `Func`s with `make_empty_func`, `func_vregs`, `func_param`,
`func_inst`, `func_block`, then calls the existing
`compute_liveness`/`allocate_func`/`lower_func` and a wrapper around
`machine_step` with a 200,000-step limit.

## Supported subset and results

- Straight-line integer programs: arithmetic (+ - * /), literals, variables,
  `let`/`let mutable`/`set`, returns, absolute/recursive-free calls, up to two
  functions, up to six arguments.
- 100 generated programs: **100/100** through the pipeline, **100/100** C7
  result == Stage 0 reference, **100/100** C7 result == independently computed
  expected value.
- The encoder was invoked on the lowered `Code` for all 100 programs; each
  produced a nonzero encoded byte count/checksum. Bytes are not persisted
  (see `NATIVE-ARTIFACT-REPORT.md`).
- Fail-closed: conditionals, loops, records, lists, member/index expressions,
  multiword names, >2 functions, >64 vregs/insts/blocks or invalid Code exit
  9 with `STATUS 1`. Four unsupported fixtures are rejected this way.
- The eight Component 7 mutation tests still pass.

## Why the subset is narrow

The fixed 64-slot `Vec` and `Code` buffers, the two-function interpreter and
the missing record/list/host lowering make larger programs fail closed. A
first 100-program corpus with larger expressions caused 11 `Code`-capacity
failures (lowered machine ops >64); those cases failed closed rather than
producing wrong output. The final corpus is deliberately sized within the
backend envelope.

## Classification

- Integer-core frontend ↔ Component 7 integration: **PARTIAL**.
  Arithmetic/variables/assignments/functions/calls/returns are real and
  differentially verified; conditionals, loops and recursion are not yet
  emitted by `c7_lower`, although Component 7's allocator/lowering/interpreter
  support the needed jump/branch ops.
- Allocator/liveness/spilling/ABI reuse: **PASS** (unchanged, mutation tests).
- Native artifact generation: **BLOCKED**.
- Self-hosting: **BLOCKED**; no claim.
