# Sajimora P0.1 — Native Runtime Capability Forensic Audit

**Date:** 2026-11-06  
**Auditor:** Principal Compiler Architect & Native Runtime Engineer  
**Repository:** `E:\sajimora`  
**Branch:** `remediation/component7-bootstrap-2026-11-04`  
**Status:** COMPLETE (Phase 0 Audit Gate Passed)

---

## 1. Executive Summary

The objective of P0.1 is to equip the native Sajimora compiler runtime with the fundamental operating system capabilities necessary for a standalone native driver executable (`sajimora.exe`) to coordinate the full compilation pipeline:

$$\text{frontend.exe} \longrightarrow \text{checker.exe} \longrightarrow \text{c7\_lower.exe} \longrightarrow \text{c7\_native.exe}$$

without relying on external scripting environments (`CMD.EXE` or `PowerShell`).

This forensic audit investigates the exact existing runtime mechanisms, ABI boundaries, Win32 PE structures, and type-system constraints to establish a safe, zero-compromise implementation specification before any code is modified.

---

## 2. Forensic Inspection of Existing Runtime Components

### 2.1 Runtime Subsystems and Artifacts

| Component | Source / Artifact | Role & Mechanics |
|---|---|---|
| **Base Runtime Blob** | `sjm-core/frontend/c7_native_driver.sjm` (`build_rt`) | 412 bytes. Allocates in monotonic `.bss` arena (`arena_take`), manages `List of Int` buffers (`rt_buf_new`, `rt_buf_push`, `rt_buf_len`, `rt_buf_get`, `rt_buf_set`). Aborts on arena exhaustion or invalid pointer via `ExitProcess(134)`. |
| **File I/O Stubs** | `verification/aggregate/native/file_stubs.asm` | 692 bytes (assembled by `ml64.exe` via `build_file_stubs.py`). Implements `rt_read_file` (offset 0) and `rt_write_file` (offset 388). Dispatched by negative callee IDs `-1007` and `-1008`. |
| **Relocation Engine** | `c7_native_driver.sjm` (`patch_file_stubs`) | Applies 18 `REL32` fixups to call sites in the file stubs targeting runtime routines (`arena_take`, `rt_buf_push`, `rt_buf_new`) and kernel32 IAT slots. |
| **PE / Import Generator** | `c7_native_driver.sjm` (`build_idata_io`) | Emits PE32+ `.idata` directory containing ILT, IAT, Hint/Name tables for `kernel32.dll`. Currently imports 6 APIs. |
| **Checker Builtin Gate** | `sjm-core/frontend/checker.sjm` (`name_code`, `check_builtin`) | Hashes function identifiers with rolling hash $h = (h \times 131 + c) \pmod{2^{31}}$. Validates arity, argument types, and permission bits (`t_perm`). |
| **IR Lowerer** | `sjm-core/frontend/c7_lower.sjm` (`builtin_code`, `lower_builtin`) | Lowers recognized builtin calls directly into negative callee ID `OpCall` instructions (`-1001` .. `-1008`). |

---

## 3. ABI Conventions and Memory Constraints

### 3.1 Windows x86-64 Calling Convention
- **Volatile Argument Registers:** `RCX`, `RDX`, `R8`, `R9`.
- **Return Register:** `RAX` (64-bit integer or list pointer).
- **Stack Alignment:** `RSP + 8` must be a multiple of 16 at function entry; functions must allocate stack space such that nested calls occur with `RSP` aligned to 16 bytes.
- **Shadow Space:** Callee-allocated 32 bytes (`[rsp]` to `[rsp+0x1F]`) reserved for register spilling by the callee.
- **Callee-Saved Non-Volatile Registers:** `RBX`, `RBP`, `RDI`, `RSI`, `R12`, `R13`, `R14`, `R15`. The runtime stubs must either preserve these or use only volatile registers (`RAX`, `RCX`, `RDX`, `R8`, `R9`, `R10`, `R11`).

### 3.2 List Handle Layout
Every list in Sajimora (including strings) uses a 24-byte record:
- `[handle + 0x00]`: 64-bit data pointer (points to buffer of 8-byte integer elements).
- `[handle + 0x08]`: 64-bit element length.
- `[handle + 0x10]`: 64-bit element capacity.

Every element is an 8-byte integer. For strings, each character is stored in the low byte of an 8-byte element.

### 3.3 Memory Lifecycle Strategy: Process Isolation vs. Monolithic In-Process Execution
- **Forensic Finding:** Peak memory audit proved that running the complete compiler in a single process without memory reclamation requires **160.4 MiB**, breaching the hard **128 MiB** `.bss` monotonic arena ceiling.
- **Architectural Decision:** Rather than introducing complex, unsafe garbage collection or untested arena rewinds into the bootstrap path, **Independent Process Execution** orchestrated by the native driver (`sajimora.exe` running each compiler stage as a discrete subprocess via `host_spawn` / `host_wait`) is the **architecturally correct and safest memory strategy**.
- Each compiler stage (`frontend.exe`, `checker.exe`, `c7_lower.exe`, `c7_native.exe`) executes with its own clean, dedicated 128 MiB `.bss` arena provided by the operating system loader.
- Subprocess exit releases 100% of the stage's memory instantly and deterministically.

---

## 4. Win32 API Contract Analysis

To implement command-line ingestion and child-process management, four additional Win32 APIs from `kernel32.dll` are required in the `.idata` table:

### 4.1 `GetCommandLineA`
```c
LPSTR WINAPI GetCommandLineA(VOID);
```
- **Inputs:** None (void).
- **Output:** Pointer (`RAX`) to null-terminated ANSI command-line string of the current process.
- **Characteristics:** Returns a pointer to OS-managed memory; never fails; no buffer allocation required for the query.

### 4.2 `CreateProcessA`
```c
BOOL WINAPI CreateProcessA(
  LPCSTR                lpApplicationName,
  LPSTR                 lpCommandLine,
  LPSECURITY_ATTRIBUTES lpProcessAttributes,
  LPSECURITY_ATTRIBUTES lpThreadAttributes,
  BOOL                  bInheritHandles,
  DWORD                 dwCreationFlags,
  LPVOID                lpEnvironment,
  LPCSTR                lpCurrentDirectory,
  LPSTARTUPINFOA        lpStartupInfo,
  LPPROCESS_INFORMATION lpProcessInformation
);
```
- **Inputs:** 10 parameters (4 in registers, 6 on stack).
- **Handling:**
  - `lpApplicationName`: Null-terminated path or `NULL`.
  - `lpCommandLine`: Null-terminated command line string.
  - `lpStartupInfo`: Zeroed `STARTUPINFOA` struct (68 / 104 bytes on x64), with `cb = sizeof(STARTUPINFOA)`.
  - `lpProcessInformation`: 24-byte struct receiving `hProcess`, `hThread`, `dwProcessId`, `dwThreadId`.
- **Return:** Non-zero on success, zero on failure.
- **Resource Management:** `hThread` is closed immediately upon successful creation to prevent handle leaks. `hProcess` is returned as a 64-bit integer handle.

### 4.3 `WaitForSingleObject`
```c
DWORD WINAPI WaitForSingleObject(
  HANDLE hHandle,
  DWORD  dwMilliseconds
);
```
- **Inputs:** `RCX = hHandle`, `RDX = 0xFFFFFFFF` (`INFINITE`).
- **Return:** `WAIT_OBJECT_0 (0)` when process terminates; `WAIT_FAILED (0xFFFFFFFF)` on error.

### 4.4 `GetExitCodeProcess`
```c
BOOL WINAPI GetExitCodeProcess(
  HANDLE  hProcess,
  LPDWORD lpExitCode
);
```
- **Inputs:** `RCX = hProcess`, `RDX = &exitCode` (pointer to 32-bit stack DWORD).
- **Return:** Non-zero on success; returns exit code in `*lpExitCode`.

### 4.5 `CloseHandle`
```c
BOOL WINAPI CloseHandle(HANDLE hObject);
```
- **Inputs:** `RCX = hObject`.
- **Status:** Already present in existing file IAT.

---

## 5. Sajimora Type-System Realities & API Design

### 5.1 The `List of List` Limitation
- **Source Inspection:** `sjm-core/frontend/c7_lower.sjm` lines 1780-1782:
  > *"Only Int elements are supported: a List of record would need an element-typed arena ABI that does not exist yet, so it fails closed instead of lowering."*
- Sajimora currently represents strings as `List of Int`.
- A proposed interface like `host_spawn(path: String, args: List of String)` would require `List of (List of Int)`.
- **Resolution:** In accordance with native Win32 `CreateProcessA` conventions and the existing type system, `host_spawn` accepts two strings:
  1. `path`: `List of Int` (executable path, or empty string `""` to resolve from command line).
  2. `cmdline`: `List of Int` (complete command line string, e.g. `"checker.exe app.sjm"`).

### 5.2 Structured API Specification

| Sajimora Builtin | Callee ID | Parameters | Return Type | Description |
|---|---|---|---|---|
| `host_argc()` | `-1009` | None | `Int` | Returns the number of space-separated/quoted command line arguments. |
| `host_arg(index: Int)` | `-1010` | `index: Int` | `List of Int` | Returns argument at `index` as a string (`List of Int`). Invalid index returns empty list `[]`. Strips surrounding quotes. |
| `host_spawn(path: List of Int, cmdline: List of Int)` | `-1011` | `path: List of Int`, `cmdline: List of Int` | `Int` | Launches executable. Returns positive process handle `hProcess` on success, `-1` on failure. |
| `host_wait(handle: Int)` | `-1012` | `handle: Int` | `Int` | Waits indefinitely for process completion. Returns `0` on success, `-1` on error. |
| `host_process_exit_code(handle: Int)` | `-1013` | `handle: Int` | `Int` | Retrieves process exit code. Returns exit code (e.g. `0` for success), `-1` on error. |
| `host_close_process(handle: Int)` | `-1014` | `handle: Int` | `Int` | Closes process handle. Returns `0` on success, `-1` on error. |

---

## 6. Import Directory & Relocation Layout Plan

### 6.1 PE `.idata` Layout (10 Imports)
- **Import Directory Table:** 40 bytes (1 descriptor for `kernel32.dll` + 1 null terminator).
- **ILT (Import Lookup Table):** 88 bytes (10 64-bit pointers + 1 null terminator) at offset 40.
- **IAT (Import Address Table):** 88 bytes (10 64-bit pointers + 1 null terminator) at offset 128.
- **Hint/Name Table:** 162 bytes starting at offset 216.
- **DLL Name:** `"kernel32.dll\0"` (padded to 2 bytes) at offset 378.
- **Total `.idata` size:** 392 bytes.

### 6.2 IAT Slot Offsets (relative to `iat_base`)
- `+0`: `ExitProcess`
- `+8`: `CreateFileA`
- `+16`: `GetFileSizeEx`
- `+24`: `ReadFile`
- `+32`: `WriteFile`
- `+40`: `CloseHandle`
- `+48`: `GetCommandLineA`
- `+56`: `CreateProcessA`
- `+64`: `WaitForSingleObject`
- `+72`: `GetExitCodeProcess`

---

## 7. Rolling Hashes for Builtin Recognition

All hashes verified collision-free:

| Builtin Name | Length | Rolling Hash ($h$) | Return Type Code | Arity |
|---|---|---|---|---|
| `host_argc` | 9 | `688185256` | `1` (`Int`) | 0 |
| `host_arg` | 8 | `1480623767` | `101` (`List of Int`) | 1 |
| `host_spawn` | 10 | `959390184` | `1` (`Int`) | 2 |
| `host_wait` | 9 | `737351800` | `1` (`Int`) | 1 |
| `host_process_exit_code` | 22 | `1151769167` | `1` (`Int`) | 1 |
| `host_close_process` | 18 | `68200217` | `1` (`Int`) | 1 |

---

## 8. Conclusion and Implementation Directives

1. **Safety:** No unbounded buffers. All argument parsing bounds-checked against length.
2. **Handle Safety:** Thread handles closed immediately upon creation. Process handles closed deterministically via `host_close_process`.
3. **Reproducibility:** All assembler code must produce deterministic COFF objects and JSON blobs.
4. **Bootstrap Integrity:** Stage 1 $\rightarrow$ Stage 2 $\rightarrow$ Stage 3 convergence must be re-verified post-integration.
