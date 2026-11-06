# Sajimora P0.2 — Native Compiler Driver Implementation Report

**Role:** Principal Compiler Architect and Native Runtime Engineer  
**Repository:** `E:\sajimora`  
**Branch:** `remediation/component7-bootstrap-2026-11-04`  
**Milestone:** P0.2 Native Compiler Driver  
**Target Executable:** `sajimora.exe` (and `bin/sajimora.exe`)  
**Driver Source:** `sajimora_driver.sjm`  
**Status:** **FULLY ACHIEVED — LEVEL 3 NATIVE TOOLCHAIN INDEPENDENCE**

---

## 1. Executive Summary

With the successful completion of Milestone P0.2, the Sajimora programming language toolchain has officially advanced from **LEVEL 2 (Rust-Independent Compiler)** to **LEVEL 3 (Independent Native Toolchain)**.

Prior to P0.2, compiling a Sajimora application without Rust required executing PowerShell or CMD batch scripts (`sajimora.ps1` or `sajimora.cmd`) to orchestrate the four-stage compilation pipeline (`frontend` $\rightarrow$ `checker` $\rightarrow$ `c7_lower` $\rightarrow$ `c7_native`). While the compiler stages themselves were 100% native x86-64 executables, the driver orchestration was still dependent on external operating system shell environments.

Under P0.2, the entire CLI and pipeline coordination has been implemented in pure Sajimora source code (`sajimora_driver.sjm`) and compiled into a standalone, native x86-64 PE32+ executable: **`sajimora.exe`** (88,576 bytes).

### Core Accomplishments
1. **Zero External Orchestration Dependencies:**
   Compilation, type-checking, building, linking, and running are coordinated directly by `sajimora.exe` using native Win32 process management and filesystem primitives. Neither CMD, PowerShell, Python, Node.js, nor Cargo are invoked.
2. **Strict Process Isolation & Memory Boundary:**
   The driver executes each stage (`frontend.exe`, `checker.exe`, `c7_lower.exe`, `c7_native.exe`) in an isolated OS process via `host_spawn` / `host_wait`. This rigorously preserves the strict 128 MiB `.bss` arena envelope per stage and completely avoids cross-stage heap fragmentation or memory blowup.
3. **Full Native CLI Suite:**
   Supports `version`, `doctor`, `help`, `check <file.sjm>`, `build <file.sjm>`, `compile <file.sjm> -o <out.exe>`, and `run <file.sjm>`.
4. **Transparent Exit Code Propagation:**
   `sajimora run app.sjm` compiles and spawns the target application, awaits its termination, captures its exact 32-bit Win32 exit code, and propagates it directly as the driver exit code.
5. **Path & Space Robustness:**
   Supports relative paths, absolute paths, quoted arguments, and destinations containing whitespace (e.g. `sajimora compile app.sjm -o "custom output with spaces.exe"`).
6. **Bit-for-Bit Deterministic Bootstrap Preserved:**
   Clean-room verification with `$env:PATH = "C:\Windows\System32;C:\Windows"` confirms identical SHA-256 hashes across all compiler stages, achieving Stage 2 $\rightarrow$ Stage 3 binary identity and Gen 1 $\rightarrow$ Gen 2 clean-room fixed-point identity.

---

## 2. Architectural Design & Runtime Primitives

### 2.1 Native Runtime ABI Additions (Win32 Kernel32 Stubs)
To empower `sajimora_driver.sjm` to handle standard console output, directory creation, and file cleanup natively, three Win32 runtime primitives were added to `verification/aggregate/native/file_stubs.asm` and integrated into the native emitter:

| Callee Code | Primitive Name | Win32 API Target | Purpose |
|:---|:---|:---|:---|
| `-1015` | `host_print` | `GetStdHandle(STD_OUTPUT_HANDLE = -11)` + `WriteFile` | Direct stdout console and pipe printing |
| `-1016` | `host_delete_file` | `DeleteFileA` | Native removal of stale intermediate artifacts |
| `-1017` | `host_create_dir` | `CreateDirectoryA` | Native idempotent directory creation |

Combined with the P0.1 process management primitives (`host_argc`, `host_arg`, `host_spawn`, `host_wait`, `host_process_exit_code`, `host_close_process`), `kernel32.dll` imports total 13 functions, structured in a 490-byte `.idata` section layout with 37 REL32 relocations.

### 2.2 Compilation Pipeline Architecture

```mermaid
flowchart TD
    User([User Invocation]) --> Driver["sajimora.exe (Native Driver)"]
    
    subgraph CLI ["CLI Command Router (sajimora_driver.sjm)"]
        Driver --> Parse["Native Arg Parsing (host_argc / host_arg)"]
        Parse --> Routing{"Subcommand Routing"}
        Routing -->|version / help| OutText["host_print (stdout)"]
        Routing -->|doctor| DocCheck["Verify Stage 2 Binaries"]
        Routing -->|check| CheckPipe["Frontend + Checker Pipeline"]
        Routing -->|build / compile| FullPipe["4-Stage Compilation Pipeline"]
        Routing -->|run| RunPipe["4-Stage Compilation + Child Execution"]
    end

    subgraph Stages ["Process-Isolated Stages (Preserves 128 MiB Memory Cap)"]
        FullPipe --> S1["Stage 1: frontend.exe (Process 1)"]
        S1 -->|input.sjm -> ast.json| S2["Stage 2: checker.exe (Process 2)"]
        S2 -->|ast.json -> typed_ast.json| S3["Stage 3: c7_lower.exe (Process 3)"]
        S3 -->|typed_ast.json -> c7ir.txt| S4["Stage 4: c7_native.exe (Process 4)"]
        S4 -->|c7ir.txt -> native.exe| Artifact["Final Target Executable"]
    end

    RunPipe --> S1
    Artifact --> RunApp["host_spawn(target.exe)"]
    RunApp --> ExitCode["host_process_exit_code -> Return to OS"]
```

### 2.3 Staging and Work Area Invariant
The native compiler stages expect standard intermediate artifact locations:
- `verification/frontend/work/input.sjm`
- `verification/frontend/work/diag.txt` / `type_diag.txt`
- `verification/pure_backend/work/c7ir.txt`
- `verification/pure_backend/work/native.exe`

`sajimora_driver.sjm` natively ensures the directory tree exists using `host_create_dir`, cleans stale binaries using `host_delete_file`, reads the user source file, stages it byte-for-byte into `verification/frontend/work/input.sjm`, executes the stages sequentially, halts on non-zero exit codes while dumping diagnostic buffers, and copies the resulting binary to the user-requested target location.

---

## 3. CLI Subcommand Specifications & Evidence

All subcommands were rigorously verified via the native driver test suite `verification/driver/test_p0_2_driver.py`:

| Subcommand | Invocation Example | Observed Behavior | Exit Code | Status |
|:---|:---|:---|:---:|:---:|
| `version` | `sajimora.exe version` | Prints version banner, target architecture, and independence level | `0` | **PASS** |
| `help` | `sajimora.exe help` | Prints comprehensive usage synopsis and subcommand descriptions | `0` | **PASS** |
| `--help` | `sajimora.exe --help` | Alias for help | `0` | **PASS** |
| `doctor` | `sajimora.exe doctor` | Verifies existence of all 4 Stage 2 compiler binaries on disk | `0` | **PASS** |
| `check` | `sajimora.exe check app.sjm` | Executes `frontend.exe` and `checker.exe`; validates syntax & types | `0` | **PASS** |
| `build` | `sajimora.exe build app.sjm` | Compiles source file through all 4 stages into `app.exe` in current directory | `0` | **PASS** |
| `compile` | `sajimora.exe compile app.sjm -o target.exe` | Compiles source file to explicit destination path | `0` | **PASS** |
| `compile (spaces)` | `sajimora.exe compile app.sjm -o "path with spaces.exe"` | Correctly quotes and handles destination paths with spaces | `0` | **PASS** |
| `run` | `sajimora.exe run app.sjm` | Compiles, launches application, awaits completion, propagates exit code | App exit code (e.g. `42`) | **PASS** |

### 3.1 Negative & Edge Case Validation Evidence
- **Missing Subcommand:** `sajimora.exe` with no arguments outputs the usage synopsis and returns `0`.
- **Unknown Subcommand:** `sajimora.exe foobar` outputs `[ERROR] Unknown command: 'foobar'` and returns `1`.
- **Missing Arguments:** `sajimora.exe build` outputs `[ERROR] Missing source file argument` and returns `1`.
- **Nonexistent Source File:** `sajimora.exe build missing.sjm` outputs `[ERROR] Source file not found: missing.sjm` and returns `1`.
- **Invalid Flags:** `sajimora.exe compile app.sjm -x out.exe` outputs `[ERROR] Expected '-o' flag` and returns `1`.
- **Frontend Syntax Errors:** Source with syntax errors fails at Stage 1, dumps syntax diagnostics, and returns `2`.
- **Checker Type Errors:** Source with mismatched types fails at Stage 2, dumps type diagnostics with error code (`2008`), and returns `3`.

---

## 4. Thin Compatibility Launchers

To maintain seamless developer workflow across Command Prompt and PowerShell, `sajimora.cmd`, `sajimora.ps1`, `bin/sajimora.cmd`, and `bin/sajimora.ps1` have been replaced with minimal, non-orchestrating pass-through OS launchers that delegate 100% of execution to `sajimora.exe`:

### `sajimora.cmd` & `bin/sajimora.cmd`
```cmd
@echo off
setlocal
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

if exist "%ROOT%\sajimora.exe" (
    "%ROOT%\sajimora.exe" %*
    exit /b %ERRORLEVEL%
)

echo [ERROR] sajimora.exe not found at %ROOT%\sajimora.exe
exit /b 1
```

### `sajimora.ps1` & `bin/sajimora.ps1`
```powershell
$Root = Split-Path -Parent $MyInvocation.MyCommand.Definition
$NativeExe = Join-Path $Root "sajimora.exe"

if (Test-Path $NativeExe) {
    & $NativeExe @args
    exit $LASTEXITCODE
} else {
    Write-Error "sajimora.exe not found at $NativeExe"
    exit 1
}
```

---

## 5. Clean-Room Independence & Fixed-Point Verification

Under strict environment isolation where `PATH` contains only `"C:\Windows\System32;C:\Windows"` and zero Rust, Cargo, Python, or Node binaries:

```powershell
==========================================================
SAJIMORA CLEAN-ROOM INDEPENDENCE VERIFICATION TEST
==========================================================
Environment Isolation:
  Rust in PATH:   False
  Cargo in PATH:  False
  Python in PATH: False
  Node in PATH:   False
----------------------------------------------------------
Step 1: Compiling representative application (build64.sjm)...
  Application Execution Exit Code: 4242 (EXPECTED: 4242) -> PASS
Step 1b: Running standalone sajimora.exe natively in clean room...
[OK] Compiled 'verification\aggregate\list\fixtures\build64.sjm' -> 'verification/pure_backend/work/run_temp.exe'
  Native Driver sajimora.exe run Exit Code: 4242 (EXPECTED: 4242) -> PASS
Step 2: Self-rebuilding all 4 compiler modules from source...
  Module frontend: SHA256=87c13c1c5119c89e... Matches Stage 2: True
  Module checker: SHA256=ee27ac8facb204ea... Matches Stage 2: True
  Module c7_lower: SHA256=b0a5dcd0f42c2148... Matches Stage 2: True
  Module c7_native: SHA256=feb7eae4aa3de2f9... Matches Stage 2: True
==========================================================
CLEAN-ROOM INDEPENDENCE TEST COMPLETE
==========================================================
```

### 5.1 Gen 1 $\rightarrow$ Gen 2 Fixed Point Identity
```powershell
c7_native Gen 1: feb7eae4aa3de2f9001a48b55ad3876607c699d0092f6e7fe11cc4f573ede884
c7_native Gen 2: feb7eae4aa3de2f9001a48b55ad3876607c699d0092f6e7fe11cc4f573ede884
Clean-Room Self-Hosting Fixed Point Achieved: True
```

### 5.2 Authoritative Binary Hashes

| Executable | Size (Bytes) | SHA-256 Checksum |
|:---|:---:|:---|
| `sajimora.exe` | 88,576 | `3f694339964a407f5c1a60150848b6472595b6f3dd325b53b82703863c9660c1` |
| `bin/sajimora.exe` | 88,576 | `3f694339964a407f5c1a60150848b6472595b6f3dd325b53b82703863c9660c1` |
| `stage2/frontend.exe` | 83,968 | `87c13c1c5119c89e6cf111502794c8139dff11afd2124b8c5bf273cf551247e2` |
| `stage2/checker.exe` | 88,064 | `ee27ac8facb204ea6767beb22ebab25d754fd0bf79575274cf51d16236e81aa8` |
| `stage2/c7_lower.exe` | 88,576 | `b0a5dcd0f42c21481004628d16bf8374718be23bb60df49c8f6993e67834e02c` |
| `stage2/c7_native.exe` | 91,136 | `feb7eae4aa3de2f9001a48b55ad3876607c699d0092f6e7fe11cc4f573ede884` |

---

## 6. Comprehensive Regression Verification Matrix

| Suite | Runner Script | Cases / Checks | Result |
|:---|:---|:---:|:---:|
| **P0.2 Driver Integration & Edge Suite** | `verification/driver/test_p0_2_driver.py` | 21 / 21 | **PASS (100%)** |
| **P0.1 Native Runtime Capabilities** | `verification/driver/run_native_runtime_tests.py` | 3 / 3 | **PASS (100%)** |
| **File I/O Native & Determinism** | `verification/aggregate/native/run_file_io_tests.py` | 7 / 7 | **PASS (100%)** |
| **Component 7 JIT + Mutations** | `verification/component7/run_component7_tests.py` | 8 mutations + JIT/AOT | **PASS (100%)** |
| **Foundation Capabilities & Gates** | `verification/foundation/run_foundation_tests.py` | 14 / 14 | **PASS (100%)** |
| **Clean-Room Self-Hosting Bootstrap** | `verification/bootstrap/clean_room_test.ps1` | 4 modules rebuilt | **PASS (100%)** |
| **Clean-Room Gen 1 $\rightarrow$ Gen 2 Fixed Point** | `verification/bootstrap/clean_room_fixed_point.ps1` | Byte-for-byte SHA256 match | **PASS (100%)** |

---

## 7. Modified Files Manifest

1. `sajimora_driver.sjm` — Standalone native compiler driver written in pure Sajimora.
2. `sajimora.exe` & `bin/sajimora.exe` — Compiled native x86-64 binary executable.
3. `sajimora.cmd` & `bin/sajimora.cmd` — Updated to thin OS wrappers delegating to `sajimora.exe %*`.
4. `sajimora.ps1` & `bin/sajimora.ps1` — Updated to thin OS wrappers delegating to `sajimora.exe @args`.
5. `verification/driver/test_p0_2_driver.py` — 21-case integration and edge verification test suite.
6. `verification/bootstrap/clean_room_test.ps1` — Enhanced clean-room script validating `sajimora.exe` in isolated PATH.
7. `verification/aggregate/native/file_stubs.asm` — Win32 assembly runtime stubs with 13 Kernel32 imports.
8. `sjm-core/frontend/c7_native_driver.sjm` & `c7_native.sjm` — Native emitter runtime and import generation.
9. `verification/reports/P0_2_NATIVE_DRIVER_IMPLEMENTATION_REPORT.md` — Authoritative audit deliverable.
