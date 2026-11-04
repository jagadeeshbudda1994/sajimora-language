# Language lowering capability matrix

Legend: PASS = implemented and executable-tested; PARTIAL = IR/backend support
exists but the frontend does not emit it yet, or only a bounded subset works;
BLOCKED = no representation/runtime/path.

| Feature | Status | Evidence / limit |
|---|---|---|
| Int literals, + - * / | PASS | C7 IR ops 0/2–5; 100-program differential |
| Variables, `let`, `set` | PASS | IR Copy op; flat/stack slots; 100 programs |
| Assignments (`let mutable`/`set`) | PASS | IR Copy; 100 programs |
| Functions/calls/returns | PASS (bounded) | ≤2 functions, ≤6 args; 50 two-function programs |
| Recursion | BLOCKED (frontend) | VM call stack exists (`fn1` self-call), but `c7_lower` emits no branch/return-in-if lowering; no tested recursion path |
| Conditionals | PARTIAL | Component 7 has Jump/BranchIf and block/CFG tests (`build_branch`); `c7_lower` fails closed |
| Loops | PARTIAL | Component 7 has blocks/back-edges (`build_loop`); `c7_lower` fails closed |
| Break/continue | BLOCKED | no frontend lowering |
| Records | BLOCKED | IR ops 16–18 defined, but `lower_ir` explicitly invalidates 16–19; no runtime layout |
| Lists / dynamic collections | BLOCKED | no IR op, interpreter memory model, or host runtime |
| Strings / Text | BLOCKED | no IR representation/runtime |
| Indexing | BLOCKED | no IR address/index lowering; list runtime absent |
| Host runtime calls (`host_*`, file I/O) | BLOCKED | IR has no extern/import/ABI representation; emitter cannot link imports |
| Error handling / traps | BLOCKED | Trap IR op invalidated by `lower_ir` |
| Malformed / unsupported source | PASS (fail closed) | parser/checker diagnostics; c7_lower exit 9 + STATUS 1 |
| Native executable artifact | BLOCKED | encoder has no byte storage/relocation/PE writer (see native report) |
| C7 allocator/liveness/spilling/ABI | PASS | frozen; 8 mutation tests pass |
| 64-slot IR/code capacity | LIMITED | fixed-capacity implementation detail; fail closed above 64 (probe exit 3) |
| Interpreter function count | LIMITED | exactly `fn0`/`fn1`; two functions maximum |
| Interpreter stepping | LIMITED | `c7_exec` wrapper 200,000 steps; original `run_program` 640 |

## Bounded integration subset (verified)

- One or two Int functions.
- Straight-line bodies of `let`, `let mutable`, `set`, expression statements
  and a final `return`.
- Integer expressions with +, -, *, /, calls, parentheses.
- Up to 64 IR instructions, 64 vregs and 64 blocks per function, and lowered
  machine `Code` must also fit 64 slots.

The 100-program corpus is generated independently and all 100 pass the
Stage 0/C7/independent-expected comparison. Anything outside the subset is
rejected rather than miscompiled.
