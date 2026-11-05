# List Runtime Execution Report

**Date:** 2026-11-05
**Status:** list construction, growth, reads, mutation, aliasing, list
parameters/returns and 11-argument calls execute natively and match Stage 0.
**Scope:** real `.sjm` sources through `frontend.sjm` -> `checker.sjm` ->
`c7_lower.sjm` -> `c7_native.sjm` -> PE32+, executed in a separate process.

## 1. IR and ABI

* List literal -> `Call -1002` (`host_buf_new`) then one `Call -1003`
  (`host_buf_push`) per element; the stable handle threads through the calls.
* `xs[i]` -> `Call -1005` (`host_buf_get`) with `(list, index)`.
* `host_buf_set(xs, i, v)` -> `Call -1006` with `(list, index, value)`; the
  status result (0 written / 1 rejected) is a normal Int vreg.
* `host_buf_len` -> `-1004`; `host_read_file` -> `-1007`; `host_write_file`
  -> `-1008`.
* 15-integer IR text: `op d s1 s2 imm a3 a4 a5 a6 callee a7 a8 a9 a10 a11`.
  Arguments 7..11 travel in `Func.aexts` and are lowered to
  `[rbp+...]` stack slots above the 32-byte shadow space.
* Call destinations: any non-negative vreg; `-1` only means "discard".
  Previously `99` was the discard marker, which silently dropped results when
  a program legitimately used vreg 99 (observed as a zero-length read-back in
  the file roundtrip); the readers now fail closed on any other negative
  destination.

Native list representation (shared with records): handle -> `{data, len, cap}`,
capacity 4 at creation, doubling through the 64 MiB arena, stable handle.
`len(null)=0`; `get` null/negative/OOB -> 0; `set` null/negative/OOB -> 1 with
no write; `push` on null/exhaustion aborts with exit 134.

## 2. Tests

`python verification/aggregate/list/run_list_tests.py` -> **18/18 PASS**
(each fixture compares native exit, Stage 0 exit and an independent Python
oracle, and asserts the 15-integer IR shape):

| Fixture | Coverage | Result |
|---|---|---|
| `empty_list` | `List of Int []`, len 0 | 0/0/0 |
| `singleton` | one element, `xs[0]` + `host_buf_get` | 77 |
| `build64` | 64 pushes in a loop, len/first/last/sum | 4242 |
| `push1000` | growth across 512 -> 1024 capacity | 4242 |
| `push100000` | 100,000 pushes, arena doubling stress | 4242 |
| `alias` | handle copy: `set b[0]` visible through `a` | 99 |
| `index_write` | `host_buf_set` write, read-back, OOB status | 107042 |
| `bounds` | `get(-1)=0`, `get(len)=0`, `set(len)=1` | 5 |
| `list_funcs` | list parameters/returns, empty-list argument | 4242 |
| `sum11` | 11 arguments: direct, pressure, recursion | 4242 |
| `list_loop_break` | lists in loops with break/continue | 4242 |

Fail-closed checks (parser/checker accept, `c7_lower` exits 9 with
`STATUS 1`): unknown set flag, non-index target, member-style set, 12
parameters, `List of Boolean` literal. The grammar has no `set xs[i] to v`
form (Stage 0 rejects it too: `UnexpectedToken KwTo/LBracket`); mutation is
expressed with `host_buf_set`.

`python verification/aggregate/native/run_file_io_tests.py` -> 7/7 covers
lists built, written and read back byte-exactly (see the native runtime
report).

## 3. Semantics notes and limits

* `xs[i]` lowers to the checked getter: out-of-range reads yield 0. Stage 0's
  `[]` operator instead raises `FATAL RUNTIME PANIC [E303]`; Stage 0's own
  `host_buf_get` also returns 0. The frozen list ABI selects the checked
  return so the backend has no unwinding path; tests that need a Stage 0
  comparison use `host_buf_get` for out-of-range probes.
* Element type is Int only. `List of record` needs an element-typed arena ABI
  that does not exist; the lowerer fails closed (documented, tested).
* The C7 interpreter executes -1002..-1006 with the same semantics
  (`probe_list_interpreter.py`: 10,099,901 against the Python oracle) but has
  no file helpers, so file tests compare Stage 0 against native only.
* No Stage 1 self-hosting claim.
