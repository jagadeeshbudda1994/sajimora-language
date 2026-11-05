# Native Heap Design

**Status: design frozen; implementation not started.**

## Selected: bump arena in a zero-raw `.bss` section

- One 64 MiB uninitialized RW section (`VirtualSize = 0x4000000`,
  `RawSize = 0`, characteristics `0xC0000080`).
- A 16-byte `.data` block holds `cursor` and `limit`; the cursor is initialized
  to the arena RVA and patched by the PE writer after section layout.
- Allocation rounds to 16 bytes, checks `cursor + need <= limit`, returns the
  old cursor and advances. Failure exits 134 (the established abort code).
- No free/GC; process exit reclaims memory. No fragmentation. Addresses are
  image-relative and deterministic; they are never printed or persisted.

## Rejected alternative: HeapAlloc/VirtualAlloc

Unbounded but requires extra kernel32 imports, generalized ILT/IAT/hint-name
entries, and non-deterministic addresses (harmless only if never observed).
Kept as a documented escape hatch if the 64 MiB ceiling binds. List buffers
alone are ~0.8 MB at 100k elements; the compiler's live set is far below the
ceiling.

## Runtime layout

- Record: `field_count * 8` bytes, 16-byte aligned, zeroed by the arena.
- List handle: 24-byte `{data:u64@0, len:u64@8, cap:u64@16}`; `data` points to
  an arena block of `cap*8` bytes. `new` starts cap 4; `push` doubles and copies
  on growth; handle identity is stable.
- No metadata headers beyond the list handle; records carry no field-count
  header (the compiler knows the type).

## PE changes

- Add `.bss`: VA after `.idata`, `SizeOfUninitializedData = 0x4000000`,
  `SizeOfImage` adjusted; `RawSize=0` and `RawPtr` at EOF.
- Add `.data` (16 bytes) for cursor/limit; RW initialized data.
- No new imports for the arena path; `.idata` stays
  `kernel32!ExitProcess` only. File I/O will add imports in its own contract.
- Deterministic: same IR -> same section layout/bytes; arena contents are
  runtime state and never serialized.

## Tests

- Allocation sizes 0/1/25 fields; alignment; cursor monotonicity; exhaustion
  returns fail-closed without corrupting previous blocks.
- List 0/1/64/1000/100000 elements with doubling boundaries; aliasing and
  growth; get/set/length; no stale data exposure.
- PE: independent validator asserts 3+ sections, `.bss` zero-raw/size/flags,
  `.data` initialized, entry unchanged; dumpbin headers/imports.
- Byte-exact output, not exit codes, for large values.
