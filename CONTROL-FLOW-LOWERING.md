# Component 7 Control-Flow Lowering

## 1. Source constructs

The frontend accepts the Revision 3 integer/boolean core:

- `if <expr>:` / optional `otherwise:` (AST kind 22, fields: condition, then
  head, else head).
- `for <name> from <start> to <end>:` (AST kind 23, fields: name, start, end,
  body). The bound is exclusive, matching Stage 0: `index < end`.
- `break` (27) and `continue` (28).
- `return <expr>` and bare `return` (25).
- `let`, `set`, expression statements, calls, comparisons, `and`, `or`,
  unary `-` and `not`.
- Revision 3 has **no while statement** in the parser, AST, HIR or Stage 0
  backend. No while construct was invented; iteration is the for-range loop.

Everything else (records, lists, strings, maps, member access, indexing,
for-each, host calls, floats) fails closed with status 1.

## 2. Basic blocks

`CS` records a flat instruction stream plus a block table of
`(first, len, succ1, succ2)` quadruples. Blocks are reserved before they are
opened so branch targets are known without backpatching. Every block is
self-contained: it ends with a jump, a conditional branch, a return, or an
explicit default return inserted at function end. This makes the later
block-order emission in `lower_func` safe (blocks may be reordered by table
order; branch labels are resolved to block starts).

Scope bindings use a logical `c_ncount` and overwrite stale slots on rebind, so
leaving a branch or loop removes its declarations without leaking shadowed
names.

## 3. Lowering rules

### if / otherwise

1. Lower the condition into the current block.
2. Reserve `then`, `else`, `join`.
3. Emit `BranchIf(cond, then, else)` (IR opcode 13: `imm = then`,
   `a3 = else`) and close the current block with both successors.
4. Lower the then-body into `then`; if it falls through, emit `Jump(join)`.
5. Lower the else-body into `else`; if it falls through, emit `Jump(join)`.
6. Open `join` if either side falls through. If both return, the join is
   unreachable and the rest of the function body is dead; the path is marked
   terminated.

Nested conditionals recurse through the same rule.

### for-range

1. Evaluate `start` and `end` once, before binding the index (matches Stage 0's
   evaluation order, so an outer variable with the same name is visible in the
   bounds).
2. Allocate a fresh vreg for the index, bind the loop name, emit
   `index = start`.
3. Reserve `head`, `body`, `step`, `exit`; `Jump(head)`.
4. `head`: `Const one,1`; `CmpLt(cond,index,end)`;
   `BranchIf(cond, body, exit)`.
5. `body`: push loop targets `(exit, step)`, lower the body in a new scope;
   if it falls through, `Jump(step)`.
6. `step`: `index = index + 1`; `Jump(head)`.
7. `exit`: open, pop the loop scope.

`break` emits `Jump(exit)`, closes the block with `succ = exit`, and marks the
path terminated. `continue` does the same with `step`. Nested loops use the
top of the target stacks. A `break`/`continue` with no enclosing loop fails
closed (`STATUS 1`, exit 9). The frontend checker currently accepts that
malformed form; the lowerer is the enforcing stage.

## 4. Liveness and allocation across blocks

The existing CFG liveness fixed point is reused unchanged in structure: the
successor edges come from the block table, live sets are per `(block, vreg)`,
and interval construction extends intervals to blocks where a vreg is live-in.
The linear-scan allocator then assigns one physical location per vreg across
branches and loop back-edges. No parallel allocator or liveness pass exists.

## 5. Executable coverage

| Case | Expected | C7 | Stage 0 |
|---|---|---|---|
| if true / false | 100 / 200 | 100 / 200 | 100 / 200 |
| nested if | 30 | 30 | 30 |
| loop sum 0..10 | 45 | 45 | 45 |
| zero iterations | 7 | 7 | 7 |
| one iteration | 5 | 5 | 5 |
| if inside loop | 18 | 18 | 18 |
| break/continue | 12 | 12 | 12 |
| nested loops | 18 | 18 | 18 |
| if with `and`/`or` | 42 | 42 | Stage 0 cannot compile `not`; `and`/`or` cases in the corpus pass |
| fallthrough after if | 0 | 0 | 0 |

Corpus categories: conditional 30/30, loop 20/20, nested loop 10/10,
break/continue 10/10, edge (zero iterations, loop-carried) 20/20. All 205
valid programs match Stage 0 and the independent oracle.

## 6. Known Stage 0 divergences

- Chained subtraction (`10 - 1 - 1`) is right-associative in the Stage 0 HIR
  (it returns 10, while its own left-associative grammar implies 8).
  Generated programs fully parenthesize binary expressions.
- Unary `not` is unresolved as an external function in the Stage 0 HIR. C7
  implements it per the grammar; `not` is excluded from Stage 0-compared
  programs and the limitation is recorded in the differential evidence.

Status: **PASS** (for-range; while is not a Revision 3 construct).
