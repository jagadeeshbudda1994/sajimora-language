# List, Host-Call and 11-Argument Native Tests

All fixtures are real Sajimora source programs. Nothing is hand-built IR or a
synthesised artifact; the only hand-built AST is the lowering-boundary case for
grammar the parser cannot express (documented below), exactly like the record
suite's `RecordAlloc(0)` case.

## Environment

- Host compiler: `E:\sajimora\target\debug\sjm.exe` (Stage 0, `sjm 0.5.0`).
  Test scripts look for `target/debug/sjm.exe`, then the parent repo's copy;
  override with `SJM_EXE=<path>`.
- Stages are rebuilt from source on every run:
  `sjm build sjm-core/frontend/<stage>.sjm --output target/frontend/<stage>.exe
  --target standalone` after `python verification/pure_backend/compose_c7_native.py`
  (and `compose_c7_exec.py` for the host suite).
- Pipeline per fixture:
  `input.sjm -> frontend.exe -> checker.exe -> c7_lower.exe -> c7ir.txt
   -> c7_native.exe -> verification/pure_backend/work/native.exe`
  and the process exit status is captured with Python `subprocess` (bash would
  mask it to 8 bits).
- Differential reference: `sjm run <fixture>` prints `Exit Status Code: N`.
- Diagnostics: `verification/pure_backend/work/c7_diag.txt` and
  `native_diag.txt` (`STATUS 0|1`).

## Commands

```
python verification/aggregate/list/run_list_tests.py
python verification/aggregate/host/run_host_call_tests.py
python verification/aggregate/record/run_record_tests.py
python verification/aggregate/run_native_runtime_tests.py
python verification/aggregate/probe_aggregate_ir.py
python verification/pure_backend/probe_encoder_bytes.py
python verification/pure_backend/run_native_tests.py
```

`run_list_tests.py --skip-stress` reports the 100000-push fixture as SKIPPED for
time reasons only; it is never excluded from correctness by default.

## List suite (`verification/aggregate/list`, 16 checks)

Every fixture's exit status is compared against an independent Python model
(`ORACLE` in the runner) and against Stage 0. Several assertions are folded into
one status as `sum(weight * (observed - expected)) + 4242`, so 4242 means every
component matched.

| # | fixture | what it proves | expected | native | Stage 0 |
|---|---|---|---|---|---|
| 1 | `empty_list` | `List of Int []` -> host_buf_len 0; no push emitted | 0 | 0 | 0 |
| 2 | `singleton` | `List of Int [7]`; `xs[0]` and `host_buf_get` both 7 | 77 | 77 | 77 |
| 3 | `build64` | 64 pushes in a loop; len 64, first 0, last 63, sum 2016 | 4242 | 4242 | 4242 |
| 4 | `push1000` | 1000 pushes (growth across 512->1024); len/first/last/sum | 4242 | 4242 | 4242 |
| 5 | `push100000` | 100000 pushes; len 100000, last 99999, sum 4999950000 | 4242 | 4242 | 4242 |
| 6 | `alias` | `let b be a; host_buf_set(b,0,9)` visible through `a` | 99 | 99 | 99 |
| 7 | `index_write` | `host_buf_set(xs,2,42)` read-back; OOB set returns 1 | 107042 | 107042 | 107042 |
| 8 | `bounds` | `get(-1)=0`, `get(len)=0`, `set(len,v)=1`, `xs[0]=4` | 5 | 5 | 5 |
| 9 | `list_funcs` | list params/returns, empty literal arg, `build(0)`, `make3()` | 4242 | 4242 | 4242 |
| 10 | `sum11` | `sum11(1..11)=66`, `mix11` pressure =417, `rec11` =55 | 4242 | 4242 | 4242 |
| 11 | `list_loop_break` | lists in loops with `break`/`continue` | 4242 | 4242 | 4242 |
| 12 | `index_set_ir` | hand-built AST: kind 21 c=2 + kind 17 -> `Call -1006` | IR | IR | n/a |
| 13 | `index_set_flag3` | unknown set-target flag -> STATUS 1 | 9 | n/a | n/a |
| 14 | `index_set_badtarget` | c=2 with a non-kind-17 target -> STATUS 1 | 9 | n/a | n/a |
| 15 | `index_set_member` | member-style `c == 1` stays rejected | 9 | n/a | n/a |
| 16 | `index_set_syntax_gap` | `set xs[0] to v` rejected by parser (1013) and Stage 0 | 2 | n/a | error |

IR assertions applied to every fixture (not just the list ones):

- the module parses as `<count>`, then per function a 4-integer header,
  one integer per parameter, **exactly 15 integers per instruction**, four
  integers per block, with no trailing tokens;
- every `op 14` has `argc` in 0..11 and valid argument vregs;
- every reserved callee has its exact arity
  (-1002:0, -1003:2, -1004:1, -1005:2, -1006:3, -1007:1, -1008:2);
- calls with `argc <= 6` have `a7..a11 == 0`, i.e. the trailing five slots are
  only used for arguments 7..11;
- `sum11`: an 11-argument call maps source arguments 1..11 to
  `s1,s2,a3,a4,a5,a6,a7,a8,a9,a10,a11` in order (checked by tying each slot to
  the vreg that holds the corresponding constant 1..11);
- `singleton`: the `-1003` handle argument is the `-1002` result; the push
  element is a real vreg;

Result: **16/16 pass**, all with Stage 0 agreement (no Stage 0 limitation on
these fixtures).

## Host-call suite (`verification/aggregate/host`, 5 checks)

| # | fixture | what it proves |
|---|---|---|
| 1 | `read_file` | checker 0, c7_lower 0, IR has `Call -1007` argc 1 |
| 2 | `write_file` | IR has `Call -1008` argc 2 |
| 3 | `read_write` | both IDs in one module |
| 4 | `buf_control` | with file permissions declared, a list-only program compiles and runs (exit 5) |
| 5 | `reserved_namespace` | hand-built 15-int IR: -1001 accepted by native and by the interpreter (both return 1); -1007 rejected by both (native: exit 9 + STATUS 1 + no artifact); -1009 rejected by both |

For cases 1-3 the contract asserted is explicitly the fail-closed one:

- parser 0, checker 0, c7_lower 0, `c7_diag.txt` `STATUS 0`;
- `c7_native`: exit 9, `native_diag.txt` `STATUS 1`, **no** `native.exe`;
- `c7_exec`: exit 9, `c7_run_diag.txt` `STATUS 1` (reader accepts -1007/-1008,
  the interpreter has no helper yet).

Result: **5/5 pass**. Native file I/O is pending by design (see
`STAGE1-HOST-RUNTIME.md`).

## Regressions that must stay green

| Command | Result |
|---|---|
| `python verification/aggregate/record/run_record_tests.py` | 13/13 (rebuilt stages) |
| `python verification/aggregate/run_native_runtime_tests.py` | STATUS PASS (list/record/user_mix/exhaust/legacy_if, PE sections, 412-byte stub blob, deterministic rebuild) |
| `python verification/aggregate/probe_aggregate_ir.py` | 10/10, STATUS PASS |
| `python verification/pure_backend/probe_encoder_bytes.py` | 50/50, STATUS PASS |
| `python verification/pure_backend/run_native_tests.py` | see below |

The record and runtime harnesses were updated to read the frozen 15-integer IR
(the old 10-integer reader is not part of the new contract); no assertion was
relaxed.

## Stage 0 limitations observed (reported, not worked around)

1. **Raw index expressions with operators do not parse in Stage 0.**
   `xs[ln - 1]`, `xs[ln-1]`, `xs[1 + 1]` fail with
   `Cranelift Standalone compile error: Undefined variable 'xs[ln'` (and
   `'ln-1'`, `'xs[1'`). `xs[0]`, `xs[63]`, `xs[n]` (a plain identifier) work.
   Reproduction: `sjm run` on a program containing `return xs[ln - 1]`.
   The Stage 1 parser handles all of these; the fixtures avoid the Stage 0
   construct only where the differential would otherwise be impossible.
2. **A multi-element list literal in call-argument position does not parse in
   Stage 0.** `total(List of Int [1, 2])` fails with
   `Undefined variable 'List of Int [1'`, while `total(List of Int [])`,
   `total(List of Int [5])` and `let xs be List of Int [1, 2]` work.
   The Stage 1 parser handles it (fixture `list_funcs` uses a `let` binding so
   the Stage 0 comparison remains possible).
3. **`set xs[0] to v` is not in the grammar** (both compilers). Stage 0:
   `UnexpectedToken { expected: KwTo, found: LBracket }`; Stage 1 parser:
   error 1013. Use `host_buf_set(xs, 0, v)`.
4. **Raw `xs[i]` out-of-range aborts in Stage 0** (`FATAL RUNTIME PANIC [E303]:
   List index 4 out of bounds for length 4`) while the current lowering returns
   0 through `host_buf_get`. The bounds fixture therefore uses `host_buf_get`
   for the out-of-range cases; the aborting rule needs a separate runtime
   helper (`LIST-IMPLEMENTATION-DESIGN.md`).

## Notes on isolation

The harnesses share `verification/frontend/work` and
`verification/pure_backend/work` with the rest of the suite, so only one
pipeline-driving command may run at a time.
