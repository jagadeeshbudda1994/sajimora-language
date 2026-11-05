# Native Runtime Report

**Date:** 2026-11-05
**Status:** arena and list/record helpers integrated and executed; file I/O
stubs authored and independently disassembled, not yet linked into the PE
driver (integration pending).
**Baseline:** `a697a53` plus `78a5497` (interpreter helpers).

## 1. PE32+ layout

The native driver emits a fixed-image-base PE32+ (`0x140000000`, no ASLR, no
relocation table) with four sections:

| Section | Contents | Characteristics |
|---|---|---|
| `.text` | user functions + runtime blobs + 26-byte entry stub | RX |
| `.idata` | import directory, ILT/IAT, hint/name, DLL name | RW |
| `.data` | 16 bytes: arena cursor and limit (RVAs) | RW, initialized |
| `.bss` | 64 MiB arena (zero raw data) | RW, uninitialized |

`SizeOfImage = arena_rva + 0x4000000`; `.bss` has `RawSize=0` and its raw
pointer at EOF. The only import today is `kernel32!ExitProcess`, reached
through the IAT by the entry stub and by the helper abort paths.

## 2. Runtime blob

A 412-byte hand-emitted x86-64 blob is appended after user functions, before
the entry stub. Offsets are fixed and byte-checked:

| Helper | Blob offset | Size | ID |
|---|---|---|---|
| `arena_take` | 0 | 52 | internal |
| `rt_rec_alloc` | 52 | 53 | -1001 |
| `rt_buf_new` | 105 | 72 | -1002 |
| `rt_buf_push` | 177 | 157 | -1003 |
| `rt_buf_len` | 334 | 13 | -1004 |
| `rt_buf_get` | 347 | 30 | -1005 |
| `rt_buf_set` | 377 | 35 | -1006 |

Semantics (identical to Stage 0 `host_buf_*` and to the C7 interpreter
helpers added in `78a5497`):

* record block = `max(8, 8*n)` rounded to 16, loader-zeroed;
* list header `{data, len, cap}`, capacity 4 on creation, doubling growth
  through the arena, stable handle;
* `push` on null or arena exhaustion -> `ExitProcess(134)`;
* `len(null)=0`; `get` null/negative/out-of-range -> 0;
* `set` null/negative/out-of-range -> 1 with no write.

Calls use the Windows x64 scalar ABI (`RCX, RDX, R8, R9`), no return-address
push for helpers in the interpreter, and the native driver relocates each
`Call` to `rt_base + local_offset` or to a user function's `fn_first`.

## 3. Evidence

`python verification/aggregate/run_native_runtime_tests.py` -> STATUS PASS:

* hand-built IR probes: list PASS, record PASS, user_mix exit 1,
  arena exhaust exit 134, legacy scalar `if` exit 7;
* PE section table and `.bss` size `0x4000000` verified with the independent
  `inspect_pe.py` and `dumpbin -headers/-imports`;
* runtime stub bytes byte-exact (412 bytes, 6 patched RIP-relative
  displacements) and deterministic rebuild;
* full scalar suite `python verification/pure_backend/run_native_tests.py` ->
  205/205 native == expected == C7 interpreter == Stage 0, malformed 20/20,
  all gates true (recorded after Checkpoint B).

`python verification/aggregate/probe_list_interpreter.py` independently
verifies the interpreter's list helpers against a Python oracle (10,099,901).

## 4. File I/O stubs (authored, pending linkage)

`verification/aggregate/native/file_stubs.asm` implements:

* `rt_read_file(path_list) -> list` with the Stage 0 contract
  `[status, byte...]` (status 0 success / 1 error), using
  `CreateFileA(GENERIC_READ)`, `GetFileSizeEx`, `ReadFile`, `CloseHandle`;
* `rt_write_file(path_list, data_list) -> Int` (0 success / 1 error), using
  `CreateFileA(GENERIC_WRITE, CREATE_ALWAYS)`, `WriteFile`, `CloseHandle`.

`build_file_stubs.py` assembles it with `ml64` and extracts a 660-byte blob
with 18 REL32 relocation sites (verified by `dumpbin -disasm`):

| Symbol | Sites |
|---|---|
| `arena_take` | 0x18, 0xc4, 0x18f, 0x212 |
| `rt_buf_new` | 0xa4, 0x159 |
| `rt_buf_push` | 0xb3, 0x11d, 0x166 |
| `CreateFileA` | 0x7a, 0x1ee |
| `GetFileSizeEx` | 0x97 |
| `ReadFile` | 0xed |
| `WriteFile` | 0x25f |
| `CloseHandle` | 0x13c, 0x154, 0x26e, 0x283 |

Planned reserved IDs: `-1007 rt_read_file`, `-1008 rt_write_file`.
Integration requires extending the driver's import table from one to six
`kernel32` functions, moving the IAT base accordingly, appending the second
blob after the 412-byte blob, and patching the 18 sites. Until that lands,
`c7_native` rejects `-1007/-1008` and produces `STATUS 1` with no artifact
(fail-closed). The C7 interpreter does not implement file I/O; file tests are
compared between Stage 0 and native execution.

## 5. Limits and non-claims

* Fixed image base: loading elsewhere would invalidate arena pointers; the
  emitted PE declares no relocation table.
* Arena is a bump allocator with no free/GC; growth leaks until process exit.
* 64 MiB ceiling; exhaustion aborts with 134.
* No file I/O execution yet in the PE path; no Stage 1 self-hosting claim.
