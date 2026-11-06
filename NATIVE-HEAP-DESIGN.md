# Native Heap Design

**Status: design frozen (envelope revised 2026-11-05, see "Envelope revision" below).**

## Selected: bump arena in a zero-raw `.bss` section

- One uninitialized RW section (`VirtualSize = 0x8000000` = 128 MiB,
  `RawSize = 0`, characteristics `0xC0000080`).
- A 16-byte `.data` block holds `cursor` and `limit`; the cursor is initialized
  to the arena RVA and patched by the PE writer after section layout.
- Allocation rounds to 16 bytes, checks `cursor + need <= limit`, returns the
  old cursor and advances. Failure exits 134 (the established abort code).
- No free/GC; process exit reclaims memory. No fragmentation. Addresses are
  image-relative and deterministic; they are never printed or persisted.

## Envelope revision (2026-11-05): 64 MiB -> 128 MiB

The original ceiling was chosen on the assumption, recorded below, that "the
compiler's live set is far below the ceiling". That assumption was falsified by
measurement on the C7-built Stage 2 toolchain (peak arena cursor sampled from the
live process, after the `rt_read_file` count-width fix and the `append_int`
temporary-list removal):

| Module compiled by the C7-built frontend | Peak arena demand |
|---|---|
| `checker.sjm` | 54.82 MiB |
| `frontend.sjm` | 63.58 MiB + ~1 MiB write copy |
| `c7_lower.sjm` | 64.44 MiB |
| `c7_native.sjm` | 91.66 MiB |

Before the `append_int` optimization the same workloads needed 91.9 MiB and
122.6 MiB. Demand is dominated by unreachable allocations, not by the live set:
with no free, every `push`-growth leaves its old buffer behind (cumulatively
~2x the final capacity) and each of the five output dumps keeps its own large
buffer alive until process exit.

Scope of the change: one constant (`bss_size`) in
`sjm-core/frontend/c7_native_driver.sjm`, plus `.bss` `VirtualSize`,
`SizeOfImage` and the `.data` limit, all derived from it. Unchanged: handle
layout, alignment policy, `cursor + need <= limit` check, abort code 134,
doubling growth, initial capacity 4, the "no free/GC" model, determinism
(zero-raw section, image-relative addresses). It is not a workaround for any
correctness defect; the corruption fix is separate and independently verified
(`STAGE2-CORRUPTION-ROOT-CAUSE.md`). Approved by the mission owner on
2026-11-05 after the re-measurement was presented.

## Rejected alternative: HeapAlloc/VirtualAlloc

Unbounded but requires extra kernel32 imports, generalized ILT/IAT/hint-name
entries, and non-deterministic addresses (harmless only if never observed).
Kept as a documented escape hatch if the arena ceiling binds again. List buffers
alone are ~0.8 MB at 100k elements; the earlier claim that "the compiler's live
set is far below the ceiling" did not hold, because the ceiling has to cover
*cumulative* allocations, not the live set.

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
