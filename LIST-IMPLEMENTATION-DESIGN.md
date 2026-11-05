# Dynamic List and Buffer Implementation Design

**Status: implemented for `List of Int` in the Component 7 pipeline.**
Owner: Agent 5 (list and host-call lowering). Frozen contracts:
`STAGE1-IR-EXTENSION.md` (15-integer instructions, reserved callee IDs),
`LIST-HANDLE-ABI.md` and `BOOTSTRAP-HOST-ABI.md` (handle semantics).

## Value model

A list value is an 8-byte handle to an arena object `{data, len, cap}`. It is a
plain scalar to the register allocator, so lists need no allocation change.
Handles are never dereferenced by generated code; only the native helpers
(-1002..-1006) touch the header. There is no free/GC: the process-lifetime
arena is the ownership boundary (`NATIVE-HEAP-DESIGN.md`).

## IR mapping

There are no new IR opcodes. Lists are calls (opcode 14) to the reserved
negative callee namespace, using the frozen ABI
`op d s1 s2 imm a3 a4 a5 a6 callee a7 a8 a9 a10 a11`:

| Source | IR | Callee | argc | Result vtype |
|---|---|---|---|---|
| `List of Int []` | `Call -1002` | -1002 `host_buf_new` | 0 | 101 |
| literal element | `Call -1003(handle, elem)` | -1003 `host_buf_push` | 2 | 101 |
| `xs[i]` | `Call -1005(xs, i)` | -1005 `host_buf_get` | 2 | 1 |
| `host_buf_new()` | `Call -1002` | -1002 | 0 | 101 |
| `host_buf_push(xs, v)` | `Call -1003(xs, v)` | -1003 | 2 | 101 |
| `host_buf_len(xs)` | `Call -1004(xs)` | -1004 | 1 | 1 |
| `host_buf_get(xs, i)` | `Call -1005(xs, i)` | -1005 | 2 | 1 |
| `host_buf_set(xs, i, v)` | `Call -1006(xs, i, v)` | -1006 | 3 | 1 |
| `host_read_file(path)` | `Call -1007(path)` | -1007 | 1 | 101 (runtime pending) |
| `host_write_file(path, data)` | `Call -1008(path, data)` | -1008 | 2 | 1 (runtime pending) |
| `set xs[i] to v` | `Call -1006(xs, i, v)` + fresh discard dest | -1006 | 3 | 1 |

A list literal is `new` followed by one `push` per element; each push produces a
fresh vreg and the handle is threaded through the chain. Example (singleton):

```
14 1 0 0 0 0 0 0 0 -1002 0 0 0 0 0     # r1 = host_buf_new()
0  2 0 0 7 0 0 0 0 0     0 0 0 0 0     # r2 = 7
14 3 1 2 2 0 0 0 0 -1003 0 0 0 0 0     # r3 = host_buf_push(r1, r2)
```

`host_buf_set` returns a status Int (0 written, 1 null/negative/out-of-range).
As a statement it is lowered into a fresh vreg that is never read; there is no
"discard" sentinel (dest exactly -1; any other negative value is malformed and the readers fail closed; dest 99 is a real vreg) because the helper still has to define a value.

Builtin names are recognised with the checker's exact rolling hash
(`h = h*131 + byte mod 2^31`) over the identifier token, so `c7_lower` and
`checker.sjm` can never disagree, and builtins resolve before user functions.

## vtype rules

| Code | Meaning | Produced by |
|---|---|---|
| 1 | Int | literals, arithmetic, `host_buf_len/get/set`, index reads, Int params/returns |
| 2 | Bool | comparisons, Bool params/returns |
| 6 | opaque/annotated `List` | `List of Int` parameter, annotation or function return (`type_vtype` tag 6) |
| 101 | `List of Int` | list literals, `host_buf_new/push`, `host_read_file` |
| 1000+r | record handle | record literals (`LIST-HANDLE-ABI.md` is unchanged) |

Indexing and mutation accept both list forms (`6` and `100..199`); every other
base type fails closed. Parameters, returns and `let` annotations of
`List of Int` therefore interoperate with literal-produced 101 values.

## Alias, bounds and growth semantics

- **Aliasing**: `let b be a` copies the handle, so `host_buf_set(b, ...)` is
  visible through `a` (verified: 9 + 9 = 18 for `[1,2]`).
- **`get`**: null handle, `i < 0`, `i >= len` all return 0.
- **`set`**: null handle, `i < 0`, `i >= len` return 1 and write nothing;
  in-range writes return 0 and mutate in place. Growth never invalidates the
  handle (only the internal `data` pointer moves).
- **`push`**: returns the same handle after doubling capacity; growth chain
  4 -> 8 -> ... verified across 1000 and 100000 pushes.
- **Raw `xs[i]`**: lowered to `host_buf_get`, so an out-of-range read yields 0.
  `LIST-HANDLE-ABI.md` specifies the language raw-index *abort* rule (exit 134)
  instead; that needs a distinct aborting helper (for example a future
  `-1009 rt_buf_get_checked`) and is **not** implemented here. Programs that
  rely on trapping must use explicit range checks for now. See
  `LIST-NATIVE-TESTS.md` for the exact Stage 0 divergence.

## Grammar gap: indexed assignment

`set xs[0] to v` is **not** in the language: `frontend.sjm` `parse_set` only
accepts `name` or `name.field` targets, and Stage 0 rejects the same program
with `UnexpectedToken { expected: KwTo, found: LBracket }`. List element writes
are therefore written with the builtin: `host_buf_set(xs, i, v)` (a bare call
statement), which both compilers accept.

`c7_lower` still implements the lowering for the future parser extension: a
kind 21 (`Set`) node with `c == 2` whose `a` is a kind 17 (`Index`) node lowers
to `Call -1006(base, index, value)`. Any other non-zero `c` (member writes,
unknown flags, non-index targets) fails closed. Because `c == 1` already means
"member target" with `a` = token, c == 2 (never emitted by the current parser)
is the only unambiguous index marker.

## What fails closed (STATUS 1, exit 9)

- List elements that are not Int (Bool, Text, record, nested list) and list
  element type annotations that are not `Int` (`List of record` is out of scope
  for this scalar-handle ABI).
- Indexing a non-list base, or a non-Int index expression.
- `host_buf_*` arity mismatches and non-list first arguments (belt and braces
  on top of the checker).
- `set` with a member/unknown target, and `set xs[i]` when `a` is not a kind 17
  node.
- `host_read_file`/`host_write_file` at **native compile time**: the IR lowers
  to -1007/-1008, but `c7_native` has no stub and rejects them (no artifact).
  `c7_exec` accepts the IDs in its reader and the interpreter aborts cleanly
  because the helpers are not implemented there either.
- Return/parameter types outside Int, Bool, List, named record.

## Supported today

- List literals (empty, singleton, arbitrary length), `List of Int` params,
  returns, `let` bindings and aliases.
- `host_buf_new/push/len/get/set` with the Stage 0 semantics.
- Indexing and element mutation through the builtin.
- Lists stored in record fields: the field load yields a list vtype, so
  `bag.xs[i]` and `host_buf_len(bag.xs)` lower and run natively (verified:
  `[1,2,3]` summed to 6 natively and under Stage 0).

## Out of scope / pending

- `List of Text`, `List of Record`, nested lists, maps, strings.
- Native file I/O (-1007/-1008): import table, stubs, `CreateFileA/ReadFile/
  WriteFile`; see `STAGE1-HOST-RUNTIME.md`.
- Interpreter support for -1002..-1008 in `c7_exec` (owned by the integration
  lead; the IR reader already accepts the IDs).
- The aborting raw-index rule (exit 134).
