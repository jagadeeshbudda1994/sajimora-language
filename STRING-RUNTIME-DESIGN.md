# String/Text Runtime Design

**Status: DEFERRED — not required by the four native-path compiler stages.**

## Measured requirement

The native-path compiler sources contain **zero string literals** and use byte
lists (`List of Int`) for source text, paths and diagnostics. `Text` appears in
the language type system but not on the self-hosting path. The mission permits
deferring features not needed to compile the actual compiler source.

## If later required

- Representation: `{len, bytes}` handle (UTF-8) with immutable values or
  explicit buffers.
- Operations: literal, length, character access, concatenation, equality,
  parameters/returns, strings in records/lists.
- Ownership: immutable shared handles or arena-allocated values; no GC unless
  language semantics demand it.
- Native runtime: byte buffer primitives can reuse the list/buffer runtime.

No string runtime was added in this milestone; `c7_lower` still fails closed on
text literals. The Stage 1 acceptance table marks strings **deferred, not
needed** rather than PASS.
