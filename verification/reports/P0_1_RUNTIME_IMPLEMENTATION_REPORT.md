# Sajimora P0.1 — Native Runtime Capability Implementation Report

**Date:** 2026-11-06  
**Auditor / Implementer:** Principal Compiler Architect & Native Runtime Engineer  
**Repository:** `E:\sajimora`  
**Branch:** `remediation/component7-bootstrap-2026-11-04`  
**Status:** COMPLETE (All Capabilities Implemented & 100% Verified)

---

## 1. Executive Summary

Sajimora P0.1 has successfully implemented and verified the native runtime capabilities required for a pure native Sajimora executable to coordinate the complete compiler pipeline without `CMD.EXE` or `PowerShell` orchestration wrappers.

### Key Milestones Achieved:
1. **Capability A (Command-Line Arguments):** Implemented `host_argc()` and `host_arg(index)` with quoted token support, space preservation, and fail-closed bounds checking.
2. **Capability B (Native Process Management):** Implemented `host_spawn(path, cmdline)`, `host_wait(handle)`, `host_process_exit_code(handle)`, and `host_close_process(handle)` with zero resource leaks and automatic thread handle reclamation.
3. **Capability C (Memory Strategy):** Established and validated the **Independent Process Execution** model. By coordinating the 4 compiler stages as subprocesses, each stage retains its clean, dedicated 128 MiB monotonic `.bss` arena, completely avoiding in-process arena exhaustion.
4. **PE & ABI Integration:** Expanded Win32 import table to 10 kernel32 APIs (392 bytes `.idata`), resolved 30 REL32 relocations in the 1605-byte native stub blob, and mapped callee IDs `-1009` through `-1014` through the compiler frontend, checker, lowerer, and native emitter.
5. **Fixed-Point Convergence:** Stage 1 $\rightarrow$ Stage 2 $\rightarrow$ Stage 3 reproducible self-hosting fixed point verified **byte-for-byte identical** across all 4 compiler modules.
6. **Clean-Room Verification:** Verified in complete environment isolation (NO Rust, NO Cargo, NO Python, NO Node in `PATH`).

---

## 2. Architecture & Implementation Specifics

### 2.1 Capability A: Command-Line Arguments
- **Native Implementation:** `rt_get_argc` and `rt_get_arg` in `verification/aggregate/native/file_stubs.asm`.
- **Operating System Boundary:** Queries `kernel32!GetCommandLineA`.
- **Parsing Mechanics:**
  - Tokenizes arguments separated by whitespace (spaces and tabs).
  - Handles double-quoted spans (`"..."`), preserving interior whitespace while stripping delimiter quotes.
  - Bounds checked: negative indices or indices $\ge \text{argc}$ safely return an empty list (`[]`).
- **Sajimora Interface:**
  - `host_argc() -> Int`: Returns total argument count (executable name is index 0).
  - `host_arg(index: Int) -> List of Int`: Returns argument string as `List of Int`.

### 2.2 Capability B: Native Process Management
- **Native Implementation:** `rt_spawn_process`, `rt_wait_process`, `rt_process_exit_code`, and `rt_close_process` in `verification/aggregate/native/file_stubs.asm`.
- **Operating System Boundary:**
  - `kernel32!CreateProcessA`
  - `kernel32!WaitForSingleObject`
  - `kernel32!GetExitCodeProcess`
  - `kernel32!CloseHandle`
- **Resource Invariants:**
  - `hThread` is closed immediately upon `CreateProcessA` success, completely eliminating thread handle leaks.
  - `hProcess` is returned as a 64-bit integer handle.
  - `rt_wait_process` waits indefinitely (`INFINITE = 0xFFFFFFFF`) for process termination.
  - `rt_process_exit_code` reads the 32-bit exit status without sign extension corruption.
  - `rt_close_process` frees the process handle cleanly.
  - Invalid handles ($\le 0$) fail closed immediately, returning `-1`.
- **Sajimora Interface:**
  - `host_spawn(path: List of Int, cmdline: List of Int) -> Int`
  - `host_wait(handle: Int) -> Int`
  - `host_process_exit_code(handle: Int) -> Int`
  - `host_close_process(handle: Int) -> Int`

### 2.3 PE `.idata` & Relocation Layout
- **Import Table Layout:**
  - 10 functions from `kernel32.dll`: `ExitProcess`, `CreateFileA`, `GetFileSizeEx`, `ReadFile`, `WriteFile`, `CloseHandle`, `GetCommandLineA`, `CreateProcessA`, `WaitForSingleObject`, `GetExitCodeProcess`.
  - Import directory table: 40 bytes.
  - ILT: 88 bytes at RVA offset `+40`.
  - IAT: 88 bytes at RVA offset `+128`.
  - Hint/Name table: 162 bytes starting at RVA offset `+216`.
  - DLL Name: `"kernel32.dll\0"` starting at RVA offset `+378` (2-byte aligned).
  - Total `.idata` size: 392 bytes.
- **Relocations:**
  - 30 `REL32` sites in `file_stubs_blob.json` patched by `patch_file_stubs` in `c7_native_driver.sjm`.
  - Stubs size: 1605 bytes.

---

## 3. Dedicated Verification Suite Evidence

A dedicated integration test suite was authored in Sajimora source and executed natively:
- **Test Fixtures:**
  - `verification/driver/test_child.sjm` (returns exit code 42).
  - `verification/driver/test_native_runtime.sjm` (comprehensive assertion harness).
  - `verification/driver/run_native_runtime_tests.py` (orchestration harness).

### Verification Transcript:
```
=== Sajimora P0.1 Native Runtime Capability Verification ===
Step 1: Compiling test_child.sjm through 4-stage native compiler pipeline...
PASS: Compiled verification\driver\bin\test_child.exe
Step 2: Compiling test_native_runtime.sjm through 4-stage native compiler pipeline...
PASS: Compiled verification\driver\bin\test_native_runtime.exe
Step 3: Executing test_native_runtime.exe with arguments...
Process exited with code: 0
PASS: test_native_runtime executed all assertions successfully!
=== All Native Runtime Capability Tests PASSED ===
```

### Assertions Verified in `test_native_runtime.exe`:
1. `host_argc()` returned exactly `4` when passed `arg1 "arg two with spaces" arg3`.
2. `host_arg(0)` was non-empty (executable path).
3. `host_arg(1)` matched `"arg1"` byte-for-byte.
4. `host_arg(2)` matched `"arg two with spaces"` byte-for-byte with quotes stripped and whitespace preserved.
5. `host_arg(-1)` and `host_arg(9999)` returned empty lists `[]` (length 0).
6. `host_spawn("test_child.exe", ...)` launched the child process and returned positive handle.
7. `host_wait(h)` returned `0` (`WAIT_OBJECT_0`).
8. `host_process_exit_code(h)` returned `42`.
9. `host_close_process(h)` returned `0`.
10. `host_spawn("nonexistent.exe", ...)` safely failed closed, returning `-1`.
11. `host_wait(-1)`, `host_process_exit_code(-1)`, and `host_close_process(-1)` all safely failed closed returning `-1`.

---

## 4. Full Regression Suite Results

| Test Suite | Harness | Result | Notes |
|---|---|---|---|
| **File I/O Acceptance** | `verification/aggregate/native/run_file_io_tests.py` | **PASS (7/7)** | Verified 10-import layout, small/empty/large file reads, write roundtrip, invalid path handling. |
| **Native Runtime Foundation** | `verification/aggregate/run_native_runtime_tests.py` | **PASS (6/6)** | List/record/user_mix/exhaust/legacy_if probes pass, 128 MiB `.bss` arena validated. |
| **Foundation Regression** | `verification/foundation/run_foundation_tests.py` | **PASS (14/14)** | External-file proofs, dynamic structures, bounds parity pass. |
| **Component 7 Regression** | `verification/component7/run_component7_tests.py` | **PASS (9/9)** | JIT baseline and all 8 mutant kill patterns detected. |
| **Clean-Room Test** | `verification/bootstrap/clean_room_test.ps1` | **PASS (4/4)** | Rebuilt all 4 modules with NO Rust/Cargo/Python/Node in `PATH`; matched Stage 2 bit-for-bit. |
| **Clean-Room Fixed Point** | `verification/bootstrap/clean_room_fixed_point.ps1` | **PASS** | Gen 1 == Gen 2 SHA-256 match. |

---

## 5. Stage 2 $\rightarrow$ Stage 3 Fixed-Point Binary Hashes

All 4 compiler modules converged to identical SHA-256 hashes:

| Compiler Module | Stage 2 SHA-256 | Stage 3 SHA-256 | Convergence Status | Binary Size |
|---|---|---|---|---|
| `frontend.exe` | `c23271e84573955c48b7f7e91d5757788e0cff0b21a08ea110d952ae9289255a` | `c23271e84573955c48b7f7e91d5757788e0cff0b21a08ea110d952ae9289255a` | **BIT-FOR-BIT IDENTICAL** | 141,824 B |
| `checker.exe` | `feb5d36c3762a889f5bc30ae04ff7e163cba731e5f0d2c0e86b240578641ba59` | `feb5d36c3762a889f5bc30ae04ff7e163cba731e5f0d2c0e86b240578641ba59` | **BIT-FOR-BIT IDENTICAL** | 125,952 B |
| `c7_lower.exe` | `2cd533ecb12cf9624599926b48431940960533087fa28186ea33575ba27f8a32` | `2cd533ecb12cf9624599926b48431940960533087fa28186ea33575ba27f8a32` | **BIT-FOR-BIT IDENTICAL** | 142,848 B |
| `c7_native.exe` | `032d716a717eb06f9ea3c547a0dfb50611fa197a6863896272f0b3aa5b6333f4` | `032d716a717eb06f9ea3c547a0dfb50611fa197a6863896272f0b3aa5b6333f4` | **BIT-FOR-BIT IDENTICAL** | 202,240 B |

---

## 6. Conclusion

With P0.1 complete:
- The Sajimora runtime possesses native command-line argument processing and child process execution primitives.
- The stage boundaries are fully equipped for a native driver executable (`sajimora.exe`) written in Sajimora to ingest command-line arguments and spawn `frontend.exe`, `checker.exe`, `c7_lower.exe`, and `c7_native.exe` directly as child processes.
- The repository is ready to author the native compiler driver in Sajimora.
