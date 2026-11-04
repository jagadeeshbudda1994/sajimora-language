# Bootstrap Host ABI (Revision 3 host extension)

**Status:** Implementation complete for the Stage 0 host (JIT + Windows AOT). Stage 1 is **not** implemented.
**Scope:** The minimum explicit host interface needed by a source-driven `.sjm` compiler.
**Semantics:** Existing Revision 3 grammar and semantics are unchanged. The ABI is a set of reserved builtin calls, resolved by the type checker and code generators. No new syntax is introduced.

---

## 1. Surface

The compiler recognizes these builtins by name:

| Builtin | Signature | Capability | Meaning |
|---|---|---|---|
| `host_buf_new()` | `() -> List of Int` | none | New growable buffer (initial capacity 4). |
| `host_buf_push(buf, value)` | `(List of Int, Int) -> List of Int` | none | Append one 64-bit element; returns the same buffer handle. |
| `host_buf_len(buf)` | `(List of Int) -> Int` | none | Current number of elements. |
| `host_buf_get(buf, index)` | `(List of Int, Int) -> Int` | none | Bounds-checked read; returns `0` if out of bounds. |
| `host_buf_set(buf, index, value)` | `(List of Int, Int, Int) -> Int` | none | Bounds-checked write; returns `0` success / `1` out of bounds. |
| `host_read_file(path)` | `(List of Int) -> List of Int` | `io.fs.read` | Returns `[status, bytes...]`; status `0` success, `1` error. |
| `host_write_file(path, data)` | `(List of Int, List of Int) -> Int` | `io.fs.write` | Writes one byte per element (low 8 bits); `0` success, `1` error. |

Paths and byte data are `List of Int` values: one byte per element. A path list is NUL-terminated (the proof helpers append `0`). The AOT runtime packs the i64 elements into a contiguous ANSI path before `CreateFileA`.

Capability declarations use the existing start-permission syntax:

```sajimora
to start application with permission to read files, write files -> returns Int:
```

The existing capability checker maps `host_read_file` → `io.fs.read` and `host_write_file` → `io.fs.write`. Missing permission is rejected with `E201` before code generation.

---

## 2. Ownership and mutation

- A buffer is an opaque single-owner handle. `host_buf_push` and `host_buf_set` mutate it in place and return the same handle; assigning the result (`set buf to host_buf_push(buf, v)`) is the required ownership-preserving idiom.
- `host_read_file` returns a **new** buffer owned by the caller.
- `host_write_file` borrows both path and data; it does not take ownership.
- There is no exposed raw pointer, `host_alloc`, `host_realloc`, or `host_free`. Dynamic storage is provided by the growable buffer; the process lifetime is the cleanup boundary. This is intentional: exposing raw memory would be an unrestricted host capability.
- Cleanup is **PARTIAL**: buffers are reclaimed when the process exits; there is no deterministic `free` in this foundation.

---

## 3. Errors and bounds

- File operations return explicit status values; they do not silently succeed.
- `host_buf_get` is safe: an out-of-range index returns `0` (indistinguishable from a stored 0, so callers must check length where it matters).
- `host_buf_set` returns `1` on out-of-range; it does not write.
- Raw language indexing (`xs[i]`) is a separate, aborting operation: it exits with code `134` on out-of-range in both JIT (`sjm run`) and AOT. This matches the existing runtime safety panic.
- No hidden global state is used by the ABI; JIT file I/O uses the process working directory, AOT uses the Win32 handle APIs. Determinism holds for fixed paths/contents.

---

## 4. Backend behavior

| Operation | Stage 0 JIT (`sjm run`) | Stage 0 AOT (`sjm build`, Windows) |
|---|---|---|
| Buffer allocation/growth | Rust `Vec<i64>` behind `SjmList` | `HeapAlloc` + `RtlMoveMemory` growth |
| File read | `std::fs::read` | `CreateFileA` + `GetFileSize` + `ReadFile` + `CloseHandle` |
| File write | `std::fs::write` | `CreateFileA` + `WriteFile` + `CloseHandle` |
| Path encoding | UTF-8 bytes | ANSI bytes (Windows `CreateFileA`); non-ANSI paths are a documented limitation |
| Bounds (`host_buf_get/set`) | checked, return 0/1 | checked, return 0/1 |
| Raw index OOB | exit 134 | exit 134 (`ExitProcess(134)`) |
| Capability gate | type checker | type checker |

Linux AOT file I/O is **BLOCKED**: the AOT host runtime currently emits Windows kernel32 calls. The JIT path is portable because it uses Rust `std::fs`; a Linux AOT runtime must be added separately. This does not affect the Stage 0 Windows foundation proof.

---

## 5. Not implemented (explicitly)

| Capability | Status | Reason |
|---|---|---|
| `host_argc` / `host_arg` | BLOCKED | The foundation proof uses fixed relative paths (`foundation_in.sjm`, `foundation_out.txt`). Argv requires a CLI/AOT entry contract and is deferred. |
| `host_alloc` / `host_realloc` / `host_free` | NOT REQUIRED / PARTIAL | The growable buffer is the dynamic allocation primitive. Raw memory APIs would enlarge the trust boundary without a compiler need. Deterministic free is not exposed. |
| Process spawn / exec | BLOCKED | The harness executes stage artifacts; the compiler does not need process control. |
| Network / database / env access | NOT PROVIDED | Outside the minimal compiler I/O boundary. |
| Linux AOT runtime | BLOCKED | Windows-specific kernel32 implementation; documented separately. |

---

## 6. ABI contract summary

1. All arguments are values; no ambient or thread-local hidden state.
2. File paths are NUL-terminated byte lists; data buffers are byte lists.
3. Read result is always `[status, ...]`; status is checked before using bytes.
4. Write returns an explicit status.
5. Buffer operations are bounds-checked; raw indexing is fail-fast.
6. File capabilities must be declared on the application entry point.
7. JIT and AOT implement the same signatures and behavior on Windows.

These rules are executable-tested in `verification/foundation/run_foundation_tests.py` and recorded in `FOUNDATION-EVIDENCE.json`.
