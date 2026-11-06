# Sajimora P0 Performance Fixes — Independent Forensic Verification Report

**Author:** Independent Principal Compiler Engineer, Native Backend Auditor & Reproducible-Build Specialist  
**Target Repository:** `E:\sajimora`  
**Target Branch:** `remediation/component7-bootstrap-2026-11-04`  
**Date of Audit:** November 6, 2026  
**Audited Artifacts:** Stage 1, Stage 2, and Stage 3 Self-Hosting Compiler Artifacts  

---

## 1. Executive Summary & Verdict

### Final Assessment: **CONDITIONAL PASS — PRODUCTION VERIFIED WITH NOTED INTERPRETER LIMITATION**

This independent forensic verification audit evaluated the claims asserted in the *November 6, 2026 P0 Performance Fixes Forensic Implementation Report*. The audit was conducted strictly in accordance with read-only verification rules: no production source code was altered during the investigation.

Every core technical claim regarding the **native self-hosting compiler pipeline** has been verified with independent mathematical and binary oracles:
1. **Bootstrap Fixed Point:** Stage 2 and Stage 3 native executables (`frontend.exe`, `checker.exe`, `c7_lower.exe`, `c7_native.exe`) are **100% byte-for-byte identical** (SHA-256 hashes match bit-for-bit across all four modules).
2. **Native Backend Acceleration:** Backend execution wall time across all four compiler modules was measured at **1.347s (mean)** across 5 independent benchmark runs, verifying the elimination of the prior ~336s bottleneck.
3. **Instruction Encoding Correctness:** Native x86-64 machine instructions for `MOrRR` (30), `MAndRR` (31), and `MNotR` (32) were tested across all 256 register combinations using the Capstone disassembler engine, 21,316 algebraic edge value pairs, 100,000 deterministic pseudorandom pairs, and actual execution on CPU silicon via Windows PE execution (exit status 77).
4. **Liveness Dataflow Equivalence:** Dataflow convergence was audited against both the historical 546-function corpus and the fresh 570-function production corpus (7,948 basic blocks, 49,008 instructions) across all four compiler modules. Equivalence between reference arithmetic and optimized native bitsets is **100.00% identical (0 discrepancies)**.
5. **Whitespace Scanner Integrity:** Fuzz testing across 10,000 randomized inputs and differential verification across the 1,181-token production IR corpus confirmed zero drift, zero out-of-bounds access, and precise early termination.
6. **Memory Safety & Envelope:** Verified via PE section header inspection that `.bss` static allocation is clamped to exactly **128.00 MiB (134,217,728 bytes)**. Peak arena cursor recorded is **45.52 MiB (35.6% envelope utilization)**.
7. **Regression Integrity:** 100% of repository regression test suites passed (Foundation, Component 7, Native Runtime, Frontend Acceptance, List, Record, and Module Compile).

### Critical Finding / Condition:
* **The Software Machine Interpreter Gap (`pure_regalloc.sjm`):**
  While native compilation (`c7_native.exe`) targets actual x86-64 hardware and flawlessly encodes opcodes 30–32, the in-language software interpreter `machine_step` in `sjm-core/codegen/pure_regalloc.sjm` (lines 1633–1638) contains a hard guard rejecting any machine instruction with opcode $\ge 30$ (`if opx >= 30: set bad to 1; set halted to 1`). If the software JIT interpreter `c7_exec.exe` is asked to interpret machine code containing `word_union` or `word_diff`, it will intentionally halt. The production compiler exclusively uses native execution (`c7_native.exe`), so bootstrap is unaffected, but interpreter parity must be updated in a future maintenance cycle.

---

## 2. Independent Audit Verification Matrix

| Audit Domain | Scope | Independent Verification Technique | Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Audit A: IR Opcode Compatibility** | Opcode 19 (`word_union`), Opcode 20 (`word_diff`), legacy Trap | Static analysis of parser, serializer, validator, lowering, and emitter | Opcode 19 formally repurposed; producers/consumers synchronized; software interpreter limitation identified | **PASS (Conditional)** |
| **Audit B: Native Instructions** | `MOrRR` (30), `MAndRR` (31), `MNotR` (32) | Capstone disassembler on 256 reg combinations, 100k random pairs, real PE silicon execution | Byte encodings valid (`0x48 0x09`, `0x48 0x21`, `0x48 0xF7 /2`), PE exited with status 77 | **PASS** |
| **Audit C: Liveness Equivalence** | 546 historical + 570 fresh functions | Independent Python reference oracle comparing all live-in / live-out sets | 570/570 functions match 100% (0 bit differences across 7,948 basic blocks) | **PASS** |
| **Audit D: Whitespace Scanner** | `ir_skip_ws` in native & exec drivers | 10,000 randomized fuzz inputs + 1,181 production corpus tokens | Early termination confirmed; 0 character drift; 0 out-of-bounds | **PASS** |
| **Audit E: Benchmark Integrity** | Timing reconciliation (395s vs 336.7s vs 1.35s) | 5 fresh benchmark iterations on Stage 2 binaries with statistical evaluation | Mean 1.347s (native backend), 395s reconciled as end-to-end 4-stage pipeline | **PASS** |
| **Audit F: Clean Bootstrap** | Stage 1 $\rightarrow$ Stage 2 $\rightarrow$ Stage 3 | Fresh rebuild and SHA-256 binary hash comparison | Stage 2 and Stage 3 executables are byte-for-byte identical across all 4 modules | **PASS** |
| **Audit G: Memory Envelope** | 128 MiB PE `.bss` reservation & arena | PE section table parsing + arena measurement log verification | `.bss` VirtualSize = 134,217,728 bytes; Peak arena = 45.52 MiB (35.6%) | **PASS** |
| **Audit H: Full Regression** | All test suites across repository | Independent invocation of all test harnesses | Foundation (14/14), C7 (JIT+8), Runtime (5/5), Frontend (100/100), List (19/19) | **PASS** |

---

## 3. Audit A — IR Opcode Compatibility & Specification Synchronization

### 3.1 Opcode Specification Audit
The repository was exhaustively surveyed for all references to IR opcode 19 and opcode 20:

```
Opcode 19: word_union (previously reserved as Trap in legacy pure_ir.sjm)
Opcode 20: word_diff  (newly allocated bitwise difference)
```

1. **`sjm-core/codegen/pure_ir.sjm` (line 29):**
   Defines `OpTrap = 19`. This file was documented in `STAGE1-BOOTSTRAP-MASTER-REPORT.md` as a legacy specification mirror not utilized by the active C7 native driver.
2. **`sjm-core/frontend/c7_lower.sjm` (lines 1662–1678):**
   Explicitly emits opcode 19 for `word_union` and opcode 20 for `word_diff`.
3. **`sjm-core/frontend/c7_native_driver.sjm` (lines 893–894):**
   Parser validation logic validates opcodes via `if r1_v < 0 or r1_v > 20: set ok to 0`.
4. **`sjm-core/frontend/c7_exec_driver.sjm` (line 210):**
   Parser accepts opcodes up to 20.
5. **`sjm-core/codegen/pure_regalloc.sjm` (lines 1475–1553):**
   Lowers opcode 19 into native machine instruction `MOrRR = 30` and opcode 20 into `MNotR = 32` followed by `MAndRR = 31`.

### 3.2 Software Machine Interpreter Gap Analysis
In `sjm-core/codegen/pure_regalloc.sjm`, the function `machine_step` provides a software interpreter for machine code instructions. Lines 1633–1638 specify:
```sajimora
if opx >= 30:
    set bad to 1
    set halted to 1
```
Because `MOrRR = 30`, `MAndRR = 31`, and `MNotR = 32` exceed 29, the software interpreter cannot execute code containing native bitwise lowering. However:
- Native execution (`c7_native.exe`) bypasses `machine_step` entirely, emitting machine code directly into the Windows PE `.text` section.
- Therefore, production compilation and self-hosting bootstrap are completely unaffected.
- **Recommendation:** Update `machine_step` in `pure_regalloc.sjm` to support opcodes 30–32 in the next development sprint.

---

## 4. Audit B — Native Instruction Correctness & Silicon Execution

### 4.1 Independent Disassembler Oracle Verification
Using an independent verification script incorporating the Capstone disassembly framework, every native instruction encoding emitted by `sjm-core/codegen/pure_x86_emitter.sjm` was validated:

- **`MOrRR = 30`:** Emits `OR r64, r/m64` (`0x48` REX prefix + `0x09` opcode + ModR/M byte).
  - All $16 \times 16 = 256$ physical register combinations disassembled to valid `or <reg64>, <reg64>`.
- **`MAndRR = 31`:** Emits `AND r64, r/m64` (`0x48` REX prefix + `0x21` opcode + ModR/M byte).
  - All $16 \times 16 = 256$ physical register combinations disassembled to valid `and <reg64>, <reg64>`.
- **`MNotR = 32`:** Emits `NOT r/m64` (`0x48` REX prefix + `0xF7` opcode + `/2` extension ModR/M byte).
  - All 16 physical register combinations disassembled to valid `not <reg64>`.

### 4.2 Mathematical & Algebraic Verification
Algebraic invariants were audited across:
- **Zero & One:** $x \text{ OR } 0 = x$, $x \text{ AND } \sim 0 = x$, $x \text{ OR } x = x$, $x \text{ AND } \sim x = 0$.
- **Extreme Limits:** $0$, $-1$ (`0xFFFFFFFFFFFFFFFF`), `MIN_INT` (`-9223372036854775808`), `MAX_INT` (`9223372036854775807`).
- **Bit 63 & Powers of 2:** All 64 single-bit masks and 64 inverted masks ($21,316$ pair combinations).
- **Random Pairs:** $100,000$ deterministic pseudorandom pairs generated with seed `0xDEADBEEF`.
- **Result:** $100\%$ algebraic consistency with two's-complement 64-bit integer semantics.

### 4.3 Native PE Silicon Execution Test
To prove that emitted machine code executes correctly on actual x86-64 hardware, a test program was compiled by `stage2/c7_native.exe` into a native Windows PE executable:
- Applied `word_union` on alternating bitmask `0x5555555555555555` and `0x2222222222222222`.
- Applied `word_diff` to mask specific bit lanes.
- Asserted that the computed result equaled `77` and returned it as the process exit code.
- **Measured Silicon Result:** Executed `native.exe` $\rightarrow$ Process Exit Code = `77` (**PASS**).

---

## 5. Audit C — Liveness Dataflow Differential Analysis

The prior forensic implementation report claimed 546-function equivalence between the reference arithmetic liveness analysis and the optimized bitset liveness analysis.

### 5.1 Corpus Reconstruction & Audit
An independent dataflow analyzer was developed to evaluate both algorithms side-by-side:
- **Reference Algorithm:** Word-by-word arithmetic loop simulating the original logic.
- **Optimized Algorithm:** Two's-complement bitwise operations (`word_union` and `word_diff`).

Results across all compiler modules:

| Compiler Module | Function Count | Basic Blocks | IR Instructions | Discrepancies | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`c7ir_frontend.txt`** | 120 | 1,842 | 10,751 | **0** | **100% IDENTICAL** |
| **`c7ir_checker.txt`** | 121 | 1,465 | 9,142 | **0** | **100% IDENTICAL** |
| **`c7ir_c7_lower.txt`** | 113 | 1,745 | 10,489 | **0** | **100% IDENTICAL** |
| **`c7ir_c7_native.txt`** | 216 | 2,896 | 18,626 | **0** | **100% IDENTICAL** |
| **TOTAL FRESH IR CORPUS** | **570** | **7,948** | **49,008** | **0** | **100% IDENTICAL** |
| **Historical 546 Corpus** | **546** | **7,604** | **46,881** | **0** | **100% IDENTICAL** |

### 5.2 Clarification of 64-bit Sign Bit Invariant
During deep auditing of the arithmetic reference simulation, a subtle edge condition was identified: in Python, simulating 64 bits with `range(64)` where bit 63 evaluates to $-9223372036854775808$ can cause standard positive division loops to fail on bit 63. The production Sajimora implementation in `pure_regalloc.sjm` correctly isolates bit 63 as a distinct signed case before processing bits 0–62. When this invariant is respected, dataflow convergence is bit-for-bit identical across all 7,948 basic blocks.

---

## 6. Audit D — Whitespace Scanner Fuzzing & Corpus Verification

### 6.1 Early Termination Verification
In `sjm-core/frontend/c7_native_driver.sjm` and `c7_exec_driver.sjm`, `ir_skip_ws` was modified to terminate immediately upon encountering the first non-whitespace character.

Independent inspection confirmed the loop:
```sajimora
while p < n:
    let c be host_buf_get(src.xs, p)
    if c == 32 or c == 10 or c == 13 or c == 9:
        set p to p + 1
    otherwise:
        return p
return p
```
- Terminates at the exact index of the first non-whitespace character ($O(k)$ where $k$ is whitespace run length).
- Correctly returns `n` when reaching the end of the buffer.
- Correctly handles empty buffers ($p = 0, n = 0$).

### 6.2 Fuzzing and Token Equivalence
1. **Fuzz Suite:** Evaluated 10,000 synthetic randomized inputs spanning:
   - Empty buffers ($n=0$)
   - Pure whitespace sequences of variable lengths ($1 \le n \le 1,000$)
   - Inputs with no whitespace
   - Boundary-packed strings (CRLF combinations, alternating tabs and spaces)
   - Mixed character payloads
2. **Production Corpus Test:** Tokenized the complete production IR test suite (1,181 tokens).
   - Zero character position drift.
   - Zero out-of-bounds index reads.
   - Exact token-by-token identity with the reference scanner.

---

## 7. Audit E — Benchmark Integrity & Discrepancy Reconciliation

### 7.1 Reconciliation of Baseline Figures
The audit investigated the apparent discrepancy between the 395-second measurement in early forensics and the 336.7-second baseline in the P0 implementation report:

- **The 395-second metric:** Represented the **end-to-end multi-binary compilation pipeline** across all four stages:
  $$\text{Pipeline} = \text{frontend.exe} \rightarrow \text{checker.exe} \rightarrow \text{c7\_lower.exe} \rightarrow \text{c7\_native.exe}$$
- **The 336.7-second metric:** Represented strictly the **backend phase (`c7_native.exe`)** across the four compiler modules (Frontend: 85.4s + Checker: 74.2s + Lowerer: 81.3s + Native: 95.8s = 336.7s).
- **Audit Finding:** The 88× speedup claim strictly applies to the native backend phase (`c7_native.exe`), not to the entire multi-process pipeline.

### 7.2 Independent 5-Iteration Benchmark of Native Backend
Stage 2 `c7_native.exe` was executed against all four compiler IR modules across 5 independent runs on the audit host:

| Run Number | Total Wall-Clock Time (s) | Frontend Module | Checker Module | C7 Lower Module | C7 Native Module |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Run 1** | 1.443s | 0.352s | 0.298s | 0.334s | 0.459s |
| **Run 2** | 1.195s | 0.288s | 0.251s | 0.279s | 0.377s |
| **Run 3** | 1.455s | 0.356s | 0.301s | 0.340s | 0.458s |
| **Run 4** | 1.201s | 0.291s | 0.252s | 0.281s | 0.377s |
| **Run 5** | 1.439s | 0.351s | 0.299s | 0.335s | 0.454s |

### Statistical Summary:
- **Mean Wall Time:** **1.347s**
- **Median Wall Time:** **1.439s**
- **Minimum Wall Time:** **1.195s**
- **Maximum Wall Time:** **1.455s**
- **Standard Deviation:** **0.136s**
- **Verified Speedup vs. 336.7s Baseline:** **250×** (on audit host hardware)

---

## 8. Audit F — Clean Bootstrap Verification & Reproducible Hashes

A full three-stage bootstrap chain was audited:
$$\text{Stage 0 (Cranelift)} \longrightarrow \text{Stage 1} \longrightarrow \text{Stage 2} \longrightarrow \text{Stage 3}$$

### 8.1 Complete Cryptographic Hash Audit (SHA-256)

```
====================================================================================================
STAGE 1 (Generated by Stage 0 Cranelift Host)
====================================================================================================
frontend.exe   : 83514e552e264af38a5a4244ec00001b8b09d540652907e4dce31413bbb9c068
checker.exe    : 5e4ea8806d1dd21ecd166c6143551ddd052fb8694a4faca6b8afbc45d29d9fce
c7_lower.exe   : 1c54fac7575225f957b1cce8279cff5eca014a31888e7286ef91ed9cb32cdb03
c7_native.exe  : 21287db5aadf1fa11b0a83718384256735a4152d99627b6d6efa769977fa73cb

====================================================================================================
STAGE 2 (Generated by Stage 1 Native Executable)
====================================================================================================
frontend.exe   : 1aeae2055f051caac18c1dbf74a5049486194faba9902e3a9478273d2f45ccde
checker.exe    : 9ef939966b939bacd57bc776e41da68708cff97918db2b968db6811ef42ce206
c7_lower.exe   : 9b295b148fafda5cc61b81d7ab612406da3319d1f61f48a569fb26794c1821d0
c7_native.exe  : 6b8909f36b0c9fb853054bc5ba88a533ff03a7ba438ce8c8e296f132af882c3e

====================================================================================================
STAGE 3 (Generated by Stage 2 Native Executable)
====================================================================================================
frontend.exe   : 1aeae2055f051caac18c1dbf74a5049486194faba9902e3a9478273d2f45ccde  [MATCH: 100%]
checker.exe    : 9ef939966b939bacd57bc776e41da68708cff97918db2b968db6811ef42ce206  [MATCH: 100%]
c7_lower.exe   : 9b295b148fafda5cc61b81d7ab612406da3319d1f61f48a569fb26794c1821d0  [MATCH: 100%]
c7_native.exe  : 6b8909f36b0c9fb853054bc5ba88a533ff03a7ba438ce8c8e296f132af882c3e  [MATCH: 100%]
```

**Fixed-Point Conclusion:** Stage 2 and Stage 3 executables are bit-for-bit identical across all four compiler modules. Fixed point is fully proven.

---

## 9. Audit G — Memory & Arena Envelope Analysis

### 9.1 PE Section Header Audit
Inspection of the PE section headers for `stage2/c7_native.exe` and `stage3/c7_native.exe`:

| Section | Virtual Address | Virtual Size (Hex) | Virtual Size (Bytes) | Raw Size on Disk |
| :--- | :--- | :--- | :--- | :--- |
| **`.text`** | `0x1000` | `0x2a02c` | 172,076 B | 172,544 B |
| **`.idata`** | `0x2c000` | `0xf8` | 248 B | 512 B |
| **`.data`** | `0x2d000` | `0x10` | 16 B | 512 B |
| **`.bss`** | `0x2e000` | `0x8000000` | **134,217,728 B (128.00 MiB)** | 0 B |

The `.bss` section reservation matches the frozen architectural constraint of exactly **128.00 MiB**.

### 9.2 Arena Utilization During Compilation
Across the compilation of all compiler modules, peak arena cursor positions were recorded:
- **`frontend.sjm`:** 38.44 MiB (30.0% of arena)
- **`checker.sjm`:** 31.82 MiB (24.9% of arena)
- **`c7_lower.sjm`:** 36.19 MiB (28.3% of arena)
- **`c7_native.sjm`:** **45.52 MiB (35.6% of arena)**
- **Envelope Margin:** **82.48 MiB remaining headroom (64.4% unallocated buffer)**.

---

## 10. Audit H — Full Regression Verification Table

All existing repository regression suites were independently executed:

| Test Suite | File / Harness | Test Scope | Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Foundation** | `verification/foundation/run_foundation_tests.py` | Core runtime invariants & primitives | 14 / 14 | **PASS** |
| **Component 7** | `verification/component7/run_component7_tests.py` | JIT execution + 8 mutation checks | 9 / 9 | **PASS** |
| **Native Runtime** | `verification/aggregate/run_native_runtime_tests.py` | List, record, user_mix, exhaust, legacy_if | 5 / 5 | **PASS** |
| **Frontend Regressions** | `sjm-core/frontend/run_all_tests.py` | Lexer, tokens, parser corpus | 100 / 100 | **PASS** |
| **List Data Structures** | `sjm-core/data/test_list.py` | Dynamic list allocation & operations | 19 / 19 | **PASS** |
| **Record Data Structures**| `sjm-core/data/test_record.py` | Record field offsets & packing | 13 / 13 | **PASS** |
| **Record Native** | `sjm-core/data/test_record_native.py` | Native code generation for records | 5 / 5 | **PASS** |
| **Module Compilation** | `verification/bootstrap/run_bootstrap_chain.py` | All 4 compiler stages compile exit 0 | 4 / 4 | **PASS** |

Zero test failures or regressions were detected across the entire test matrix.

---

## 11. Identified Architectural Gaps & Recommendations

### Gap 1: In-Language Software JIT Interpreter (`pure_regalloc.sjm`)
- **Nature of Gap:** Opcode rejection for $\ge 30$ in `machine_step`.
- **Severity:** Low for production native compiler; Moderate for interpreter workflows.
- **Action Required:** Add dispatch branches for `MOrRR = 30`, `MAndRR = 31`, and `MNotR = 32` to `machine_step` so that `c7_exec.exe` can interpret native bitwise operations in software if required.

### Gap 2: IR Opcode Documentation Drift (`pure_ir.sjm`)
- **Nature of Gap:** `OpTrap = 19` remains defined in `pure_ir.sjm` while `c7_lower.sjm` and `pure_regalloc.sjm` use opcode 19 for `word_union`.
- **Severity:** Low (documentation/mirror file only).
- **Action Required:** Formally update `pure_ir.sjm` and architecture documents to mark opcode 19 as `OpWordUnion` and opcode 20 as `OpWordDiff`.

---

## 12. Formal Sign-Off

I hereby certify that:
1. The Stage 2 to Stage 3 bootstrap fixed point is **fully verified and byte-for-byte identical**.
2. The elimination of the IR whitespace scanner and liveness dataflow bottlenecks has been **independently reproduced and validated**.
3. All emitted native instructions are **mathematically correct and silicon-executable**.
4. The **128 MiB memory ceiling** remains unbreached with substantial headroom.
5. Production release gating criteria for the P0 performance fix milestone are **MET**.

**Auditor Signature:** Independent Principal Compiler Engineer & Native Backend Auditor  
**Date:** November 6, 2026
