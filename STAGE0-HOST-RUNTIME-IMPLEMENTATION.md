# Stage 0 Host Runtime Implementation

**Status:** Implemented and tested (Windows); Stage 0 only.
**Related:** `BOOTSTRAP-HOST-ABI.md`, `DYNAMIC-MEMORY-DESIGN.md`, `RUNTIME-CAPABILITY-MATRIX.md`.

---

## 1. Deliberate architecture

The host runtime is implemented in **Stage 0** (the Rust/Cranelift reference toolchain). It is a narrow host layer, not compiler semantics:

- The language surface is a fixed set of reserved `host_*` builtins; no grammar changes.
- The type checker validates signatures and the capability checker enforces `io.fs.read`/`io.fs.write`.
- The JIT and AOT backends implement the same ABI.
- Stage 1/2/3 will need the same ABI implemented without Rust; that is future work and is **not** claimed here.

No Sajimora code is compiled by a hidden Rust compiler substitution in this milestone. The `.sjm` feasibility proof is compiled by Stage 0 JIT/AOT; the host functions provide only storage and file I/O.

---

## 2. Type checker and capability gate

- `crates/compiler/sajimora-types/src/checker.rs:578` — `check_host_builtin` recognizes the seven builtins and returns:
  - `List<Int>` for `host_buf_new`, `host_buf_push`, `host_read_file`;
  - `Int` for `host_buf_len`, `host_buf_get`, `host_buf_set`, `host_write_file`;
  - argument count and type mismatches produce `TypeError::TypeMismatch`.
- `crates/compiler/sajimora-types/src/capability.rs:308` — `host_read_file` contributes `io.fs.read`, `host_write_file` contributes `io.fs.write`; buffer builtins contribute no capability.
- `is_host_builtin` (`capability.rs:368`) prevents the unresolved-external E201 check from rejecting the reserved builtins.
- Missing file permission is still rejected: the existing application-root capability check emits E201 (`test_m4_root_missing` behavior preserved).

The start declaration uses the existing permission syntax:

```sajimora
to start application with permission to read files, write files -> returns Int:
```

---

## 3. JIT runtime

File: `crates/compiler/sajimora-codegen/src/standalone.rs`

| Function | Implementation |
|---|---|
| `host_buf_new` (`:123`) | `sjm_list_new(4)` |
| `host_buf_push` (`:128`) | `sjm_list_push`, returns the same handle |
| `host_buf_len` (`:134`) | `sjm_list_len` |
| `host_buf_get` (`:139`) | safe bounds check; returns 0 on null/OOB |
| `host_buf_set` (`:153`) | bounds check; mutates; returns 0/1 |
| `host_read_file` (`:169`) | `std::fs::read`; returns `[0, bytes...]` or `[1]` |
| `host_write_file` (`:187`) | `std::fs::write`; one byte per element; returns 0/1 |

The functions are registered as JIT symbols and declared in `StandaloneCompiler::new` with matching signatures, so `.sjm` calls resolve to the host implementations. Paths are converted to UTF-8 strings from the byte-list, stopping at the first NUL.

`host_buf_get` intentionally does **not** call `sjm_list_get`; it returns 0 on OOB. Raw language indexing still calls `sjm_list_get` and aborts via `sjm_runtime_bounds_panic` under `sjm run`.

---

## 4. AOT runtime (Windows)

File: `crates/compiler/sajimora-codegen/src/native_object.rs`

Signatures are declared in `ensure_runtime_fn`; the definitions are emitted in `compile_host_runtime` (`:501`) and its methods (`:516-1040`).

| Function | Implementation |
|---|---|
| `host_buf_new` | calls `sjm_list_new(4)` |
| `host_buf_push` | calls `sjm_list_push`; returns the handle |
| `host_buf_len` / `host_buf_get` | wrappers or bounds-checked reads |
| `host_buf_set` | bounds-checked store |
| `host_read_file` | `CreateFileA` + `GetFileSize` + `ReadFile` + `CloseHandle` |
| `host_write_file` | `CreateFileA` + `WriteFile` + `CloseHandle` |

### 4.1 Dynamic list growth

`compile_builtin_list_push` (`:313`) now grows the list when `len >= cap`:

1. `malloc` a `2 * cap` element block with `HeapAlloc(..., HEAP_ZERO_MEMORY)`;
2. copy `len * 8` bytes with `RtlMoveMemory`;
3. `HeapFree` the old data;
4. update `ptr`/`cap` in the same header;
5. append the new value and increment `len`.

This fixes a real foundation defect found during testing: before growth, the fifth append was silently dropped and the token stream lost its last value. The Component 7 foundation suite and the 1,000-element dynamic test now pass.

### 4.2 Path packing

A `List<Int>` stores one byte per 64-bit element. Passing that array directly to `CreateFileA` would expose only the first character (the next bytes are zeros). The AOT runtime therefore:

1. allocates a contiguous `len + 1` byte block;
2. packs the low byte of each element into it;
3. passes the packed pointer to `CreateFileA`;
4. frees the packed path immediately after the call.

The path list is NUL-terminated; the extra allocated byte is zeroed. This was verified by the external-file proof (the prior bug opened a file named `f`).

### 4.3 Byte conversion

- **Read:** the file is read into the list data buffer, then each raw byte is expanded backwards into one `i64` element; status is stored at element 0.
- **Write:** data elements are packed into a temporary byte buffer (low 8 bits), written with `WriteFile`, then freed. The source buffer is not mutated.

### 4.4 Bounds

- `host_buf_get` returns 0 on null/OOB.
- `host_buf_set` returns 1 on null/OOB.
- `sjm_list_get` (raw indexing) calls `ExitProcess(134)` on null/OOB, matching the JIT abort behavior.

### 4.5 Win32 imports

`CreateFileA`, `GetFileSize`, `ReadFile`, `WriteFile`, `CloseHandle`, `GetProcessHeap`, `HeapAlloc`, `HeapFree`, `RtlMoveMemory`, `ExitProcess`. The object is linked with `kernel32.lib`; no extra SDK libraries are required for the foundation.

---

## 5. Stage 0 fail-closed correctness

`crates/cli/sjm-cli/src/commands/run.rs:10` now parses the source before lowering and typechecks before either the standalone or service path. Parse or type errors print a fatal error and `exit(1)`; no program executes. This closes the previous fail-open behavior where `sjm run` executed files with parser errors.

The `sjm build` path already parsed and typechecked. Regression tests: `crates/cli/sjm-cli/tests/stage0_fail_closed_test.rs` (5 tests, pass).

---

## 6. JIT/AOT consistency

| Behavior | JIT | AOT |
|---|---|---|
| Buffer growth | `Vec` doubling | capacity doubling via HeapAlloc/RtlMoveMemory |
| File read result | `[status, bytes]` | `[status, bytes]` |
| File write result | 0/1 | 0/1 |
| Safe get OOB | 0 | 0 |
| Safe set OOB | 1 | 1 |
| Raw index OOB | exit 134 | exit 134 |
| Capability gate | E201 | E201 |

The foundation harness compares observable outputs for three expressions and the dynamic test under both backends.

---

## 7. Platform notes

- **Windows JIT:** Rust `std::fs`; UTF-8 paths; works on any Rust-supported Windows host.
- **Windows AOT:** Win32 ANSI path handling; requires `kernel32`; tested on Windows 10.0.26200.
- **Linux JIT:** Rust `std::fs`; portable, but not exercised in this Windows session.
- **Linux AOT:** **BLOCKED** — the AOT runtime emits Win32 calls. A libc-based implementation behind the same ABI is required.
- **Final production compiler:** the Stage 0 host runtime is Rust. Stage 1/2/3 must implement the ABI through the pure backend/OS calls; no Rust runtime is accepted in the final toolchain.

---

## 8. Known limits

- No `host_argc`/`host_arg`; the proof uses fixed relative paths.
- No explicit `host_free`; cleanup is process-lifetime.
- No typed AST/record arrays; integer buffers are available.
- No Linux AOT implementation.
- `host_read_file`/`write_file` status is a simple 0/1; no errno detail.
- The AOT path packer truncates bytes to low 8 bits; non-byte integer data is not valid for file I/O.

These are documented and classified in `RUNTIME-CAPABILITY-MATRIX.md`.
