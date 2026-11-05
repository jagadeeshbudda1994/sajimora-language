# List Handle ABI

**Status: design frozen; implementation not started.**

## Representation

```
struct Buffer {
    data: u64   // arena pointer to cap Int slots
    len:  u64
    cap:  u64
}
```

A list value is an 8-byte pointer to this 24-byte header. The header and data
live in the arena; no free/GC. `host_buf_*` mutates in place; aliases are
intended and see the same list.

## Semantics (must match BOOTSTRAP-HOST-ABI.md)

| Operation | Contract |
|---|---|
| `host_buf_new()` | empty list, cap 4, len 0 |
| `host_buf_push(h,v)` | if len==cap grow to max(4,cap*2), copy, then append; returns the same handle |
| `host_buf_len(h)` | len, 0 for null |
| `host_buf_get(h,i)` | value or 0 for null/`i<0`/`i>=len` |
| `host_buf_set(h,i,v)` | in-place; returns 0, or 1 for null/`i<0`/`i>=len` |
| `List of Int [..]` | new + push each element |
| `xs[i]` read | checked list get; out-of-range follows the language raw-index abort rule (exit 134) |
| list parameter/return | 8-byte handle in the scalar ABI |

Growth invalidates only the internal `data` pointer, never the handle; the
handle remains stable. Old data blocks leak until process exit by design.

## Runtime helper ABI

- Helpers: `buf_new()`, `buf_push(h,v)`, `buf_len(h)`, `buf_get(h,i)`,
  `buf_set(h,i,v)`.
- Args use RCX/RDX/R8; return RAX; leaf functions preserving callee-saved
  registers; call sites already have 32-byte shadow space and 16-byte alignment.
- Helper call targets use a reserved runtime-ID namespace remapped by the native
  driver to stub offsets; no collision with user function indices.

## Tests

- 0, 1, 64, 1000, 100000 elements; cap doubling boundaries 3/4, 7/8, 63/64,
  len−1/len; get vs set vs raw-index bounds; negative/huge indices; aliasing
  with growth; two lists interleaved; lists in record fields; list params/
  returns; byte-exact output and deterministic hashes.
- Record field-held lists are blocked until record IR ops land.

## Compatibility

- No change to register allocation: handles are scalar 8-byte values.
- No garbage collector; process exit is the ownership boundary.
- List values never expose addresses in compiler artifacts.
