# Stage 1 Host Runtime and File I/O

**Status: BLOCKED — design only; no Stage 1 runtime exists.**
Current evidence: `STAGE1-FEATURE-COVERAGE.json`; host semantics reference:
`BOOTSTRAP-HOST-ABI.md`, `RUNTIME-CAPABILITY-MATRIX.md`.

## Required operations

The compiler stages read source/AST/IR and write tokens, diagnostics, AST, IR
and executables. Across the four native-path stages:

- 635 `host_buf_*` calls (new/push/len/get/set),
- 26 `host_read_file`/`host_write_file` calls,
- source files can be large (the compiler itself is 13k lines).

Semantics to preserve:

- `host_read_file(path)` → `[status, byte...]`, status 0/1.
- `host_write_file(path, data)` → 0/1; low byte of each Int.
- Buffers: empty new, doubling push, bounded get/set with statuses.
- Capabilities `io.fs.read`/`io.fs.write` enforced by the checker.
- No silent success on missing paths or failures.

## Proposed native runtime

- PE imports: `CreateFileA`, `ReadFile`, `WriteFile`, `GetFileSizeEx`,
  `CloseHandle`, plus `ExitProcess` and a heap allocator
  (`GetProcessHeap`/`HeapAlloc` or `VirtualAlloc`).
- Generalize the import descriptor/ILT/IAT writer from one import to a list;
  keep deterministic layout and relocations.
- Runtime wrappers read the whole file into a growable buffer, prepend the
  status byte, and write files with checked lengths. Process-lifetime handles;
  no GC.
- Entry stub initializes any runtime state (if needed) before `start`.

## Planned tests (not executed — blocked)

- read empty, 1-byte, >64KB, and the 13k-line compiler source;
- write artifacts and compare bytes; missing path, permission failure, invalid
  directory, empty file;
- buffer growth >1000, bounds statuses, large sources;
- capability-denied source rejected at check time;
- native vs Stage 0 byte-for-byte output and deterministic reruns.

No runtime code or import changes were made in this milestone.
