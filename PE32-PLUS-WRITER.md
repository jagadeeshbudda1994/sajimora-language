# PE32+ Writer

Source: `build_pe`/`build_idata` in `sjm-core/frontend/c7_native_driver.sjm`.
The writer emits a deterministic, x86-64 console executable with no CRT.

## 1. Image layout

| Region | RVA | File offset | Size |
|---|---|---|---|
| Headers (DOS+PE+COFF+optional+sections) | — | 0x000 | 0x200 |
| `.text` | 0x1000 | 0x200 | `align(text_len, 0x200)` |
| `.idata` | `align(0x1000+text_len, 0x1000)` | `0x200 + text_raw` | 0x200 |

- Section alignment 0x1000; file alignment 0x200.
- `SizeOfImage = align(idata_rva + idata_len, 0x1000)`.
- `SizeOfHeaders = 0x200`.
- Entry point = `.text` RVA + stub offset (the stub is appended after all
  function bodies).
- Fixed image base `0x140000000`; `DllCharacteristics = 0` (no ASLR/dynamic
  base). There is no `.reloc` section; control flow is RIP-relative.

## 2. Headers

- DOS: `MZ`, `e_lfanew = 0x40`.
- PE signature at 0x40: `50 45 00 00`.
- COFF at 0x44:
  - Machine `0x8664`, NumberOfSections 2.
  - TimeDateStamp 0 (deterministic), no symbol table.
  - SizeOfOptionalHeader 240 (`0xF0`), Characteristics `0x0022`
    (`EXECUTABLE_IMAGE | LARGE_ADDRESS_AWARE`).
- Optional header at 0x58, PE32+ magic `0x20B`:
  - SizeOfCode = `.text` raw size; SizeOfInitializedData = `.idata` raw size.
  - AddressOfEntryPoint = entry; BaseOfCode = 0x1000.
  - ImageBase = 0x140000000; Section/File alignment as above.
  - OS/subsystem version 6.0; subsystem 3 (console).
  - SizeOfImage/SizeOfHeaders as computed; checksum 0.
  - Stack/heap reserve 0x100000, commit 0x1000.
  - NumberOfRvaAndSizes = 16.
  - Data directory 1 (Import) = `.idata` RVA, size 40.
- Section table at 0x148:
  - `.text`: VirtualSize text_len, VA 0x1000, RawSize aligned, RawPtr 0x200,
    characteristics `0x60000020` (code | execute | read).
  - `.idata`: VirtualSize 99, VA idata_rva, RawSize 0x200, RawPtr computed,
    characteristics `0xC0000040` (initialized data | read | write).

The `.idata` section must be writable because the loader writes resolved
function addresses into the IAT.

## 3. Import table (`.idata`, 99 bytes)

| Offset | Content |
|---|---|
| 0 | Import descriptor: OriginalFirstThunk = idata_rva+40, TimeDateStamp 0, ForwarderChain 0, Name = idata_rva+86, FirstThunk = idata_rva+56 |
| 20 | Zero descriptor (20 bytes) |
| 40 | ILT: `u64 idata_rva+72`, `u64 0` |
| 56 | IAT: `u64 idata_rva+72`, `u64 0` |
| 72 | `u16 0` + `"ExitProcess\0"` |
| 86 | `"kernel32.dll\0"` |

All descriptor pointers are image RVAs, not section-relative offsets (the
minimal prototype caught that distinction). The loader replaces the IAT slot
with the real `ExitProcess` address; the entry stub calls through it.

## 4. Determinism

All timestamps, checksums and version fields are fixed; no path, random value
or process-dependent data is embedded. Compiling the same IR twice produces
byte-identical files; the native harness checks this (`deterministic: true`).

## 5. Validation

Independent validation is performed by:

- `verification/pure_backend/inspect_pe.py` — a standalone parser that checks
  MZ/e_lfanew, PE/COFF, PE32+ magic, machine, section alignment, entry point,
  section characteristics, raw/virtual bounds, the import directory, the
  descriptor/ILT/IAT/hint-name/DLL-name chain, and IAT/ILT agreement.
- `dumpbin -headers` / `dumpbin -imports` (MSVC 14.44) — machine x64, PE32+,
  section table, `kernel32.dll!ExitProcess`.
- Execution of every generated `.exe` as a separate Windows process.

All 205 generated artifacts pass both inspectors and execute with the expected
results.

## 6. Deliberate limitations

- No base relocations/ASLR: the image must load at its preferred base.
- No exception directory/unwind metadata, resources, certificates, debug
  directories, TLS or delay imports.
- One external import (`kernel32.dll!ExitProcess`) is sufficient for the
  supported language subset; there is no CRT or standard library.
- Exit codes are passed through `ExitProcess` as a 32-bit value; the harness
  normalizes signed 32-bit results.

A small genuine executable was prioritised over broad PE feature coverage, as
required by the milestone.
