# Component 7 Function-Call Architecture

## 1. Function identity and lookup

- All helper functions are emitted first, in source order, with indices
  `0 .. H-1`. The `start application` function is emitted last and has index
  `H`; the executor uses `entry = func_count - 1`.
- Calls are resolved by token comparison against the helper name table built
  from the top-level AST before any function is lowered. This makes forward
  references and self-recursion work without a second pass.
- `start` is not callable (it is not in the helper table); calls to unknown
  names fail closed.
- The IR `Call` record is
  `<op=14> <dest> <arg0> <arg1> <argc> <arg2> <arg3> <arg4> <arg5> <callee>`.
  `dest = 99` denotes a void call (not currently produced by the frontend).

## 2. ABI (unchanged Windows x64 subset)

- Integer arguments: RCX, RDX, R8, R9; arguments 5–6 at `[rbp+48]`,
  `[rbp+56]` in the callee (caller stores them above the 32-byte shadow space
  using rsp-relative opcodes 25/26).
- Return value: RAX. Division: RDX:RAX with `cqo`/`idiv`; remainder in RDX.
- Allocatable registers are callee-saved only: RBX, RSI, RDI, R12–R15.
  Caller-saved RAX/RDX are reserved; R10/R11 are spill scratch.
- Prologue: `push rbp; mov rbp,rsp; push used callee-saved; sub rsp,frame`.
  Epilogue reverses it. `compute_frame` keeps rsp 16-byte aligned at calls.
- Every used callee-saved register is saved and restored by the callee, so a
  caller's values survive nested and recursive calls.

## 3. Machine call/return

`Machine` holds one concatenated `Code` plus `fn_first`/`fn_count`. On
`Call(callee)`:

1. Push `(cur_fn, pc+1)` on the dynamic `ret_fn`/`ret_pc` stacks.
2. `depth += 1`, `rsp -= 8` (models the return address).
3. `cur_fn = callee`, `pc = 0`.

On `Return`:

1. If `depth == 0`, halt with RAX as the result.
2. Else pop the caller function/pc, `depth -= 1`, `rsp += 8`.

Because `pc` is function-local and code is indexed through
`fn_first[cur_fn] + pc`, call targets and branch labels need no global
relocation at execution time. Spill slots, outgoing stack arguments and the
return address all live in the dynamic stack memory, so frames are isolated by
`rbp` exactly as in the ABI lowering.

## 4. Register pressure across calls

No user value is held in a caller-saved register across an instruction.
Values live across a call are either in callee-saved pool registers (saved by
the callee) or in the caller's spill slots (private frame). The interval
builder records call crossings; the linear-scan allocator already prefers
callee-saved registers.

## 5. Executable coverage

| Test | Result |
|---|---|
| 10-function chain `f0..f9` | 10 |
| six parameters (`sum6(1..6)`) | 21 |
| five parameters | 150 |
| mutual recursion `is_even`/`is_odd(10)` | 1 |
| recursive `fib(10)` / `fib(15)` | 55 / 610 |
| recursive `fact(6)` / `fact(10)` | 720 / 3628800 |
| recursive `gcd(48,18)` | 6 |
| functions category in the 205-program differential | 30/30 |
| recursion category | 25/25 |
| pressure with calls across live values | 10/10 |

All values match both the Stage 0 reference and the independent oracle.

## 6. Limits

- At most 6 parameters per function; more fail closed at lowering.
- At most 2,000,000 interpreter steps in the frontend executor; exhaustion
  fails closed.
- Function count is dynamic (no two-function restriction). Native call
  relocation is encoded relative to each function slice for evidence, but no
  byte image or PE is produced.

Status: **PASS**.
