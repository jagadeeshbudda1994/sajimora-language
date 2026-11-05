# Stage 1 Host Runtime and File I/O

**Status: lowering implemented; native file runtime PENDING.**
Owner of this document: Agent 5 (host-call lowering). The native PE file
runtime (imports + stubs) is owned by the integration lead; nothing here
implements or fakes it.

## 1. What the compiler stages need from the host

The four native-path stages read source/AST/IR and write tokens, diagnostics,
AST, IR and executables:

- `host_buf_*` calls (new/push/len/get/set) over lists of bytes/ints,
- `host_read_file(path)` -> `[status, byte...]` (status 0 on success),
- `host_write_file(path, data)` -> 0/1 (low byte of each Int),
- capabilities `io.fs.read` / `io.fs.write` encoded in the `start` declaration
  (`permission to read files, write files` = 3) and enforced by the checker.

The list half of this contract is implemented end-to-end in the generated
natives (see section 2). The file half is lowered but cannot execute yet
(section 4).

## 2. Lowering map (implemented in `c7_lower.sjm`)

Builtins are recognised by name hash exactly as in `checker.sjm`
(`h = h*131 + byte mod 2^31`); they resolve before user functions. Arity and
operand kinds are re-checked so a stale/hand-built AST fails closed.

| Builtin | Checker code | Reserved callee | argc | Result |
|---|---|---|---|---|
| `host_buf_new` | 1 | -1002 `rt_buf_new` | 0 | List of Int (vtype 101) |
| `host_buf_push` | 2 | -1003 `rt_buf_push` | 2 | List of Int (101) |
| `host_buf_len` | 3 | -1004 `rt_buf_len` | 1 | Int (1) |
| `host_buf_get` | 4 | -1005 `rt_buf_get` | 2 | Int (1) |
| `host_buf_set` | 5 | -1006 `rt_buf_set` | 3 | Int (1) |
| `host_read_file` | 6 | -1007 `rt_read_file` | 1 | List of Int (101) |
| `host_write_file` | 7 | -1008 `rt_write_file` | 2 | Int (1) |

`List of Int` literals use -1002/-1003; `xs[i]` uses -1005; `set xs[i] to v`
(parser extension, see `LIST-IMPLEMENTATION-DESIGN.md`) uses -1006.

## 3. Reserved ID namespace (frozen)

User functions keep non-negative indices `0..nf-1`; runtime helpers are
negative and cannot collide:

```
-1001 rt_rec_alloc(field_count) -> handle        (implemented, native + interpreter)
-1002 rt_buf_new()              -> handle        (implemented, native)
-1003 rt_buf_push(h, v)         -> h             (implemented, native)
-1004 rt_buf_len(h)             -> len, null 0   (implemented, native)
-1005 rt_buf_get(h, i)          -> v, OOB 0      (implemented, native)
-1006 rt_buf_set(h, i, v)       -> 0 ok / 1 OOB  (implemented, native)
-1007 rt_read_file(path)        -> list handle   (RESERVED, no runtime)
-1008 rt_write_file(path, data) -> status        (RESERVED, no runtime)
```

Reader rules:

- `c7_native_driver.sjm` (`rt_callee_ok`): accepts -1001..-1006 only; -1007 and
  -1008 have no stub, so a module that calls them fails closed at compile time
  with `STATUS 1`, exit 9 and **no** `native.exe` artifact.
- `c7_exec_driver.sjm` (`callee_ok`): accepts -1001..-1008; any other negative
  value fails closed. Execution of -1002..-1008 in the in-language interpreter
  is not implemented (integration lead); it aborts cleanly with `STATUS 1`.

## 4. Pending native file runtime (integration lead)

The generated image currently imports only `kernel32!ExitProcess` and has one
runtime blob (arena + -1001..-1006). File I/O needs, at minimum:

- imports `CreateFileA`, `ReadFile`, `WriteFile`, `GetFileSizeEx`, `CloseHandle`
  (and failure handling that returns status 1 rather than exiting),
- `-1007`: open the NUL-terminated path list, size it, allocate through the
  arena, read all bytes, return a handle whose payload is `[status, bytes...]`,
- `-1008`: write `data.len - 1` low bytes (or the whole list, per the Stage 0
  convention already used by the compiler stages) and return 0/1,
- deterministic `.idata` layout (one descriptor per DLL, sorted imports) and the
  relocation of the new stubs alongside the existing 412-byte blob,
- failure to open/read/write must produce a status, never a crash or a silently
  empty file.

Until that lands, `verification/aggregate/host/run_host_call_tests.py` is the
contract: source lowers to a `Call -1007/-1008` with the right argc, and both
backends fail closed.

## 5. Evidence

- `python verification/aggregate/host/run_host_call_tests.py` — lowered calls,
  native/interpreter fail-closed, reserved-namespace probes (-1001 accepted,
  -1007 rejected, -1009 rejected), and a list-only control program that does
  compile and run with the file permissions declared.
- `python verification/aggregate/list/run_list_tests.py` — the -1002..-1006 half
  of the table, executed natively and compared with Stage 0.
- `python verification/aggregate/run_native_runtime_tests.py` — byte-level
  checks of the existing 412-byte runtime blob.
