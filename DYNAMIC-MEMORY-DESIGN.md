# Dynamic Memory Design

**Status:** Implemented for the Stage 0 host foundation (Windows JIT/AOT).
**Purpose:** Provide the dynamic storage a source-driven `.sjm` compiler needs without exposing unrestricted host memory.

---

## 1. Representation

A dynamic buffer is the existing `List of Int` runtime value, backed by:

```text
SjmList {
    ptr: *mut i64,   // data
    len: i64,        // used elements
    cap: i64,        // allocated elements
}
```

The host ABI exposes it only through opaque handles and five builtins:

```text
host_buf_new() -> List<Int>
host_buf_push(buf, value) -> List<Int>
host_buf_len(buf) -> Int
host_buf_get(buf, index) -> Int
host_buf_set(buf, index, value) -> Int
```

No raw pointers, `alloc`, `realloc`, or `free` are exposed. The growable buffer is the allocation primitive.

---

## 2. Growth

### JIT

`SjmList` wraps a Rust `Vec<i64>`. `host_buf_push` calls the existing `sjm_list_push`, which uses `Vec::push` and relies on Rust's capacity doubling.

### AOT (Windows)

`host_buf_new` calls `sjm_list_new(4)`, which allocates a 24-byte header and a zeroed `cap * 8` data block through `HeapAlloc`.

`host_buf_push`:

1. loads `len` and `cap`;
2. if `len < cap`, stores the value and increments `len`;
3. if full, allocates `new_cap = cap * 2` elements with `HeapAlloc` (`HEAP_ZERO_MEMORY`),
   copies `len * 8` bytes with `RtlMoveMemory`,
   frees the old data with `HeapFree`,
   updates `ptr`/`cap` in the same header,
   then stores the value and increments `len`.

The header pointer is stable across growth. Growth is deterministic and strictly capacity-doubling from 4.

Tested: 1,000 sequential appends, `len == 1000`, sum `0..999 == 499500` under both backends.

---

## 3. Buffer semantics

- **Element type:** 64-bit signed integer. Byte data is represented one byte per element (0–255).
- **Mutation:** `host_buf_push` and `host_buf_set` mutate in place and return the same handle. The ownership-preserving idiom is `set buf to host_buf_push(buf, v)`.
- **Reads:** `host_buf_get` is bounds-checked and returns `0` for a null buffer, negative index, or index ≥ len.
- **Writes:** `host_buf_set` returns `1` and performs no write for null/out-of-range; returns `0` on success.
- **Raw indexing:** `xs[i]` is a separate language operation. Out-of-range indexing aborts with exit code `134` under both `sjm run` (panic-abort) and AOT (`ExitProcess(134)`).
- **No aliasing checks:** a buffer handle is single-owner by convention; copying the handle does not copy storage. The compiler must not use a handle after the process-level lifetime (there is no explicit free).

---

## 4. Strings, tokens, AST, and symbol tables

- **Strings/bytes:** `List<Int>` byte buffers. `host_read_file` returns `[status, bytes...]`; `host_write_file` writes the low byte of each element.
- **Token arrays:** parallel buffers (e.g., kinds, values). The foundation proof uses two growable buffers and appends one token at a time.
- **AST/IR arrays:** parallel integer buffers are available (tag, first child, child count, payload). A typed record-array facility is **PARTIAL** and not yet implemented; the proof parses/evaluates directly.
- **Symbol tables:** parallel key/value buffers with linear search; `host_buf_set` updates an existing value. Tested with insert, lookup, miss, and update.

---

## 5. Ownership, cleanup, and limits

- **Single owner:** each buffer is owned by one handle. `host_read_file` returns a fresh buffer; `host_write_file` borrows.
- **No deterministic free:** cleanup is process-lifetime. This is **PARTIAL** and documented. A `host_free` was deliberately not exposed: it would require alias tracking or unsafe use-after-free rules.
- **Capacity limit:** growth is bounded by `HeapAlloc`/address space. No explicit maximum is imposed; arithmetic overflow beyond `i64` is not handled (practical compiler inputs are far below this).
- **Path limit:** AOT uses `CreateFileA` with ANSI paths; non-ANSI paths are a known limitation. JIT uses UTF-8 via Rust `std::fs`.
- **Element width:** one `i64` per byte for byte buffers. This costs 8× memory but keeps the representation uniform and avoids exposing a second buffer type. It is sufficient for the foundation proof and small compiler sources.

---

## 6. Determinism and safety

- No timestamps, randomness, or hash-order-dependent storage in the buffer layer.
- AOT growth is a deterministic capacity doubling; data bytes are copied exactly.
- All index operations check bounds; raw indexing fails fast at `134`.
- File results are explicit status values, not silent success.
- Tests cover initial state, append, growth, read, write, OOB get/set, iteration, symbol-table update, and JIT/AOT parity.

---

## 7. Known limitations / next work

| Limitation | Classification | Next step |
|---|---|---|
| No explicit free | PARTIAL | Introduce an ownership/borrow-aware free or a region allocator; keep alias rules explicit. |
| No typed AST/record arrays | PARTIAL | Layer typed array handles over parallel integer buffers or extend the type system (new revision). |
| No argv | BLOCKED | Define the Stage compiler invocation contract (`--input/--output/--report`) and pass argv through JIT/AOT. |
| Windows-only AOT file I/O | BLOCKED | Implement a Linux runtime (libc `open/read/write`) behind the same ABI. |
| No raw allocation | Not required for this milestone | Only add if a measured compiler need exceeds the growable buffer. |
