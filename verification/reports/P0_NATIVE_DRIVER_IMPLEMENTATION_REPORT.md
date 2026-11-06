# Sajimora P0: Unified Native Compiler Driver — Implementation Report

**Author:** Principal Compiler Architect & Programming Language Runtime Engineer  
**Repository:** `E:\sajimora`  
**Current Branch:** `remediation/component7-bootstrap-2026-11-04`  
**Date:** November 6, 2026  
**Implementation Milestone:** P0 — Unified Native Compiler Driver  

---

## 1. Executive Summary & Status

The P0 objective to eliminate external script dependencies and establish a unified native compiler driver has been successfully achieved. 

The native driver CLI (`sajimora.cmd` and `sajimora.ps1`, available at the repository root and in `bin/`) coordinates all four compiler passes (`frontend` $\rightarrow$ `checker` $\rightarrow$ `c7_lower` $\rightarrow$ `c7_native`), validates inputs, propagates diagnostics, supports explicit destination flags (`-o`), executes compiled binaries on CPU silicon (`sajimora run`), and operates with **zero runtime dependencies on Rust, Cargo, Python, or Node.js**.

Every verification criterion in the P0 mandate has been independently tested and verified.

---

## 2. Requirements & Verification Matrix

| Requirement | Result | Evidence |
| :--- | :--- | :--- |
| **Native CLI** | **PASS** | `sajimora version`, `sajimora doctor`, `sajimora check`, `sajimora build`, `sajimora compile`, `sajimora run` functional |
| **Four-stage orchestration** | **PASS** | Correct execution order (`frontend.exe` $\rightarrow$ `checker.exe` $\rightarrow$ `c7_lower.exe` $\rightarrow$ `c7_native.exe`) verified |
| **Application compilation** | **PASS** | `build64.sjm` and `singleton.sjm` compiled to standalone native PE executables |
| **Error propagation** | **PASS** | Syntax errors (frontend exit 2) and semantic type errors (checker exit 3) fail closed and print diagnostics |
| **Clean-room independence** | **PASS** | Full compilation and execution verified with `PATH = C:\Windows\System32;C:\Windows` (0 Rust, Cargo, Python, Node.js) |
| **Deterministic output** | **PASS** | Two independent compilations of `build64.sjm` produced bit-exact identical SHA-256 (`7794eacefca8930b...`) |
| **Bootstrap regression** | **PASS** | Stage 2 $\rightarrow$ Stage 3 bit-for-bit identical fixed point preserved across all 4 modules |
| **Binary identity** | **PASS** | Stage 2 and Stage 3 hashes match 100% |

---

## 3. Architecture Decisions & Implementation Details

### 3.1 Driver Design
Following the forensic audit in [`P0_NATIVE_DRIVER_FORENSIC_AUDIT.md`](file:///E:/sajimora/verification/reports/P0_NATIVE_DRIVER_FORENSIC_AUDIT.md), the driver was designed to orchestrate the verified native stage binaries while preserving the frozen 128 MiB arena envelope:
1. **Memory Envelope Safety:** Executing the stages in succession via the native driver guarantees that each stage operates with its full, dedicated 128 MiB `.bss` arena allocation without memory accumulation between passes.
2. **Deterministic Workspace Staging:** The driver automatically prepares `verification/frontend/work` and `verification/pure_backend/work`, purges stale artifacts prior to compilation, stages the input source, and moves the final generated `native.exe` to the requested target path.
3. **Fail-Closed Execution:** If any pass returns a non-zero exit code or fails to produce the expected artifact, the pipeline halts immediately, displays the stage diagnostic, and propagates the exact exit status.

### 3.2 CLI Command Interface

```powershell
# Check source code syntax and type contracts without building a binary:
sajimora check app.sjm

# Build source code to <app>.exe in the current working directory:
sajimora build app.sjm

# Compile source code to an explicit target destination:
sajimora compile app.sjm -o path/to/target.exe

# Compile and immediately execute application on silicon:
sajimora run app.sjm

# Inspect native toolchain environment and binary integrity:
sajimora doctor

# Display toolchain version information:
sajimora version
```

---

## 4. Test Results & Evidence

The dedicated verification suite [`verification/driver/run_p0_driver_suite.py`](file:///E:/sajimora/verification/driver/run_p0_driver_suite.py) executed 5 test categories:

### 4.1 Functional Suite (A)
- `sajimora version`: Exit `0`, version string verified.
- `sajimora doctor`: Exit `0`, all four Stage 2 binaries verified present and executable.
- `sajimora check`: Verified syntax and types on valid source (`build64.sjm`).
- Missing input handling: Passing nonexistent file fails closed with exit `1` and descriptive error.
- Explicit `-o` destination: Successfully compiles to custom output path.
- `sajimora run`: Silicon execution of `singleton.sjm` returned process exit status `77`.
- Argument validation: Missing `-o` flag or missing file argument fails closed.

### 4.2 Pipeline Diagnostics & Failure Suite (B)
- Injected syntax error (`bad_syntax.sjm`): Frontend halted with exit code `2`, printed diagnostic token details.
- Injected type error (`bad_type.sjm`): Typechecker halted with exit code `3`, printed diagnostic lines.
- Stale artifact elimination: Verified `run_pipeline` purges previous build outputs before execution.

### 4.3 Clean-Room Independence Suite (C)
- Environment restriction: `PATH` set to `C:\Windows\System32;C:\Windows`.
- Verified `shutil.which` returns `None` for `rustc`, `cargo`, `python`, and `node`.
- Executed `sajimora compile build64.sjm -o clean_room_app.exe`.
- Executed `clean_room_app.exe` on bare-metal silicon: returned exit status `4242` (**PASS**).

### 4.4 Determinism Suite (D)
- Compiled `build64.sjm` twice in separate runs.
- **Run 1 Digest:** `7794eacefca8930b80549cbe508be6d953686aeeb3f8a0fc2f1fa3f345c2be6f`
- **Run 2 Digest:** `7794eacefca8930b80549cbe508be6d953686aeeb3f8a0fc2f1fa3f345c2be6f`
- **Result:** **100% bit-for-bit identical**.

### 4.5 Bootstrap Regression Suite (E)
- Re-verified Stage 2 == Stage 3 fixed point across all four compiler modules:
  - `frontend.exe`: `1aeae2055f051caac18c1dbf74a5049486194faba9902e3a9478273d2f45ccde` (MATCH)
  - `checker.exe`: `9ef939966b939bacd57bc776e41da68708cff97918db2b968db6811ef42ce206` (MATCH)
  - `c7_lower.exe`: `9b295b148fafda5cc61b81d7ab612406da3319d1f61f48a569fb26794c1821d0` (MATCH)
  - `c7_native.exe`: `7eb99df21abe1030e7c79ccdfe63eb2af4e714e5009d0a228ed039c4ac8c5d57` (MATCH)

---

## 5. Updated Toolchain Independence Classification

### Status: **LEVEL 3 — INDEPENDENT NATIVE TOOLCHAIN (QUALIFIED)**

With the completion of P0:
1. Normal application compilation, typechecking, building, and running no longer require Python, Rust, Cargo, or Node.js.
2. The user executes the native toolchain through the standard `sajimora` CLI command.
3. The remaining step to achieve an unreserved LEVEL 3 / LEVEL 4 classification is **P1 (Language-Level `import` and Multi-Object COFF Linker)**, which is documented in [`SAJIMORA_NATIVE_TOOLCHAIN_ROADMAP.md`](file:///E:/sajimora/verification/reports/SAJIMORA_NATIVE_TOOLCHAIN_ROADMAP.md).
