# Sajimora P1.2 — Adversarial Crash Recovery & Stale-Lock Resilience Specification

**Role:** Worker 3 — Adversarial QA Engineer  
**Target Repository:** `E:\sajimora`  
**Target Binary:** `sajimora.exe` (Native Compiler Driver)  
**Test Suite Directory:** `verification/driver/p1_2_qa/`  
**Test Harness Script:** `verification/driver/p1_2_qa/test_p1_2_crash_recovery.py`  
**Baseline Evidence Artifact:** `verification/driver/p1_2_qa/report_baseline.json`  
**Status:** **BASELINE EMPIRICALLY CHARACTERIZED & P1.2 SPECIFICATION RATIFIED**  
**Date:** 2026-11-06  

---

## 1. Executive Summary

During milestone P1.1, the Sajimora native compiler driver introduced atomic staging pipeline locking using Win32 kernel file deletion semantics (`host_delete_file("verification/workspaces/pipeline.lock")`) to eliminate concurrent workspace collisions. While P1.1 achieved 100% collision-free isolation for normally terminating builds, it introduced a critical vulnerability to **abnormal process crashes**:

- **The Stale-Lock Trap:** When an active build acquires the staging pipeline, `pipeline.lock` is deleted from disk. If that build process is abruptly terminated (`proc.kill()`, `proc.terminate()`, `taskkill /F /PID`, OS kill, power loss, OOM) before reaching `release_pipeline_lock()`, the lock file is **never rewritten**.
- **Permanent Lockout:** Any subsequent build invocation attempts to acquire the lock by deleting `pipeline.lock`. Because the file no longer exists, subsequent processes spin indefinitely in a 100,000-iteration retry loop (~500+ seconds of 100% CPU core spinning), resulting in complete toolchain starvation.
- **Orphaned Artifacts:** Staging workspaces (`ws_<seq>_<hash>`) and intermediate files (`verification/frontend/work/*`, `verification/pure_backend/work/*`) created by the killed build remain permanently abandoned on disk.

This document presents the complete design, test cases, empirical baseline measurements, and post-P1.2 target specifications of the **P1.2 Adversarial Crash Recovery Test Suite** implemented in `verification/driver/p1_2_qa/test_p1_2_crash_recovery.py`.

---

## 2. Root Cause Analysis: P1.1 Baseline Failure Mechanics

```
               [ Active Build: PID 40892 ]
                          |
                          v
         host_delete_file("pipeline.lock") -> 0 (Lock Acquired)
                          |
             [ pipeline.lock DELETED on disk ]
                          |
         Build is ABRUPTLY KILLED (SIGKILL / taskkill)
                          |
        x-- release_pipeline_lock() NEVER CALLED --x
                          |
========================================================================
                      CRASH STATE
  * pipeline.lock: MISSING (deleted)
  * Owner PID: DEAD (not in OS process table)
  * Orphan workspace: verification/workspaces/ws_33_... abandoned
========================================================================
                          |
             [ Subsequent Build: PID 12364 ]
                          |
                          v
        host_delete_file("pipeline.lock") -> FAIL (File Not Found)
                          |
             [ Enters 100,000 Spin Loop (~10ms per loop) ]
                          |
           --> HANGS / TIMES OUT (Zero Self-Healing) <--
```

### Key Flaws in P1.1 Staging Lock:
1. **Absence of Owner Metadata:** The lock is represented solely by file presence/absence. It contains no owner PID, timestamp, lease counter, or heartbeat.
2. **Indistinguishability of Active vs. Dead Lock:** A waiting process cannot distinguish between an active build currently compiling and a dead build that crashed microseconds ago.
3. **No Automatic Garbage Collection:** Orphaned workspace directories and staging diagnostics are never collected or reclaimed.

---

## 3. Adversarial Test Harness Architecture

The test harness is implemented in Python 3.12 (`verification/driver/p1_2_qa/test_p1_2_crash_recovery.py`) with zero modifications to production compiler code or frozen bootstrap stages. It operates in two formal modes:
- `--mode baseline`: Executes against current `sajimora.exe`, asserts and records baseline failure behavior, and establishes empirical benchmarks.
- `--mode verify_p1_2`: Executes against post-P1.2 drivers, strictly asserting automated self-healing, zero timeouts, atomic lock reclamation, and 100% test completion.

### 3.1 Test Suite Matrix

| Suite ID | Suite Name | Invocations | Failure Mode Tested | Baseline Result (P1.1) | Post-P1.2 Expected |
|---|---|---|---|---|---|
| **Suite 1** | Real Process Termination | 3 terminations (`kill`, `terminate`, `taskkill`) | Abrupt death during staging lock hold | Lock missing, orphans created | PID identified, clean state |
| **Suite 2** | Active-Lock Protection | 2 concurrent builds | False-stale eviction race condition | 100% Protected (No false positive) | 100% Protected (No false positive) |
| **Suite 3** | Stale-Lock Detection | 1 killed + 1 subsequent build | Unassisted recovery from dead lock | **FAILED** (Hangs / Times out) | **PASS** (Auto-recovers <2s) |
| **Suite 4** | Multi-Process Contention | 1 killed + 4 concurrent waiting builds | Competing recovery / stampede | **FAILED** (0/4 succeed; 4/4 timeout) | **PASS** (4/4 succeed; 0/4 timeout) |
| **Suite 5** | Repeated Crash Stress | 5 sequential crash-then-recover cycles | Accumulated corruption / handle leaks | **FAILED** (0/5 unassisted recovery) | **PASS** (5/5 unassisted recovery) |

---

## 4. Empirical Baseline Results (P1.1 Driver)

Execution Command:
```powershell
python verification/driver/p1_2_qa/test_p1_2_crash_recovery.py --mode baseline
```
Execution Timestamp: `2026-11-06T11:45:15Z`  
Total Execution Time: `49.70s`  
Result: **100% Baseline Invariants Confirmed** (Full baseline defect characterization captured).

### 4.1 Suite 1: Real Process Termination Results
All three termination vectors cleanly killed the parent compiler process while holding the pipeline lock:

| Subtest | Termination Method | PID | Lock Acquisition Latency | Process Dead Confirmed | Post-Kill Lock State | Orphan Workspaces |
|---|---|---|---|---|---|---|
| **1.1** | `proc.kill()` (Win32 `TerminateProcess`) | 7880 | 20.82 ms | `True` | `False` (Missing) | 37 |
| **1.2** | `proc.terminate()` | 35284 | 19.24 ms | `True` | `False` (Missing) | 38 |
| **1.3** | `taskkill /F /PID` | 37868 | 20.22 ms | `True` | `False` (Missing) | 39 |

**Empirical Finding:** Staging lock acquisition occurs consistently within `~20 ms` of driver startup. Abrupt termination under all methods leaves the lock permanently deleted and abandons the staging workspace directory.

### 4.2 Suite 2: Active-Lock Protection Results
- **Build A (Owner):** PID 21192 launched and acquired lock.
- **Build B (Competitor):** PID 2520 launched concurrently while Build A was actively compiling.
- **Liveliness Check:** Build A's PID was confirmed active throughout Build B's startup. Build B correctly waited in its spin loop without terminating or corrupting Build A.
- **Build A Completion:** Exited with `RC 0` in 2.8s; generated executable returned expected code `201`.
- **Build B Completion:** Successfully acquired lock once Build A released it; exited with `RC 0`; executable returned expected code `202`.
- **Finding:** Active-lock protection is 100% functional in the baseline. P1.2 must preserve this guarantee to avoid false stale-lock evictions.

### 4.3 Suite 3: Stale-Lock Detection & Baseline Failure Results
- **Victim Build:** PID 40892 launched and killed mid-compile. Lock was left deleted.
- **Subsequent Build:** PID launched to compile `recovery.sjm`.
- **Baseline Observation:**
  - Bounded test timeout: `5.02s`
  - Result: `timed_out = True`, `returncode = -1`
  - Output binary generated: `False` (missing)
  - Diagnostic output: `[None]` (process was CPU-spinning in `acquire_pipeline_lock`)
- **Root-Cause Proof:** Upon manual recreation of `pipeline.lock` (`write_text("1\n")`), the subsequent build succeeded immediately in `3.01s` with exit code `0` and verified output exit code `302`.
- **Finding:** Unassisted recovery rate under P1.1 is **0.0%**. The missing lock file is the sole blocker.

### 4.4 Suite 4: Multi-Process Recovery Contention Results
- **Victim Build:** PID 11376 killed mid-compile.
- **4 Concurrent Waiting Builds:**
  - Worker 1 (PID 12364): `timed_out=True`, `rc=-1`, `dur=6.03s`
  - Worker 2 (PID 35336): `timed_out=True`, `rc=-1`, `dur=6.02s`
  - Worker 3 (PID 5616):  `timed_out=True`, `rc=-1`, `dur=6.04s`
  - Worker 4 (PID 15616): `timed_out=True`, `rc=-1`, `dur=6.05s`
- **Metrics:**
  - Success Count: **0 / 4 (0.0%)**
  - Timeout / Starvation Count: **4 / 4 (100.0%)**
- **Finding:** Concurrent processes competing on a dead lock all starve simultaneously. Zero recovery occurs.

### 4.5 Suite 5: Repeated Crash-and-Recovery Stress Cycles Results
Tested 5 consecutive cycles of `(Start -> Kill mid-compile -> Attempt Recovery -> Reset State)`:

| Cycle | Killed PID | Unassisted Recovery Result | Recovery Latency | Output Generated | Reset Applied | Post-Reset Build |
|---|---|---|---|---|---|---|
| **Cycle 1** | 16028 | **TIMED OUT** | 2.02s | `False` | Manual lock reset | `PASS` (RC 0) |
| **Cycle 2** | 33892 | **TIMED OUT** | 2.02s | `False` | Manual lock reset | `PASS` (RC 0) |
| **Cycle 3** | 29532 | **TIMED OUT** | 2.02s | `False` | Manual lock reset | `PASS` (RC 0) |
| **Cycle 4** | 21276 | **TIMED OUT** | 2.26s | `False` | Manual lock reset | `PASS` (RC 0) |
| **Cycle 5** | 11668 | **TIMED OUT** | 2.01s | `False` | Manual lock reset | `PASS` (RC 0) |

- **Metrics:**
  - Crash-cycle stability: 5 / 5 cycles executed without kernel deadlock.
  - Unassisted recovery success: **0 / 5 (0.0%)**.
  - Recovery success after external reset: **5 / 5 (100.0%)**.

---

## 5. Target Contract & Expected Behavior for Milestone P1.2

To resolve the baseline defects characterized above, Milestone P1.2 must satisfy the following architectural requirements:

### 5.1 Lock Design & Owner Metadata
1. **Persistent Lock File with PID Tag:** Instead of deleting `pipeline.lock`, `pipeline.lock` should contain the owner's Process ID (e.g. ASCII decimal `<pid>\n`).
2. **Atomic Lock Acquisition:** 
   - Lock acquisition must be atomic (e.g. using exclusive file creation `CREATE_NEW` via Win32 `host_create_file` or write if empty).
3. **Stale Lock Detection via OS Liveliness Check:**
   - When a waiting process observes that `pipeline.lock` exists (or is held), it reads the PID from the lock file.
   - It invokes a liveliness probe (e.g. `host_process_is_alive(owner_pid)` using Win32 `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, ...)` and `GetExitCodeProcess`).
   - If the process is alive (`STILL_ACTIVE`), the lock is **ACTIVE**: the waiting process backs off and spins safely.
   - If the process does NOT exist or has terminated, the lock is **STALE**: the waiting process initiates self-healing.

### 5.2 Atomic Stale-Lock Reclamation & Contention Handling
1. **No-Race Stale Lock Steal:** When multiple processes detect a stale lock, the steal must be atomic (e.g., atomic rename or CAS-style file replacement) so that **exactly one** process claims the lock while others resume waiting.
2. **Orphan Workspace Cleanup:** The reclaiming process purges abandoned staging files (`verification/frontend/work/input.sjm`, diagnostics) and purges the crashed process's workspace folder before starting its compile passes.

### 5.3 Acceptance Criteria for P1.2 Driver Verification

When executed with:
```powershell
python verification/driver/p1_2_qa/test_p1_2_crash_recovery.py --mode verify_p1_2
```
The driver must satisfy all 5 verification gates:
- [ ] **Gate 1 (Process Termination):** Killing an active build does not destabilize the host filesystem.
- [ ] **Gate 2 (Active Lock Protection):** An active build holding the lock is never terminated or usurped (100% protection).
- [ ] **Gate 3 (Stale Lock Auto-Recovery):** A subsequent build detects the dead PID, reclaims the lock in `< 2.0s`, and completes with `RC 0` producing a valid executable.
- [ ] **Gate 4 (Multi-Process Recovery Contention):** 4 concurrent waiting builds competing on a stale lock resolve cleanly: all 4 builds complete with `RC 0` (4/4 success).
- [ ] **Gate 5 (Repeated Crash-Stress Cycles):** 5 sequential cycles of crash-and-recover succeed 100% without any manual reset or human intervention.

---

## 6. Artifact Integrity & Isolation Verification

All files created for this task reside strictly within `verification/driver/p1_2_qa/`:
- `verification/driver/p1_2_qa/test_p1_2_crash_recovery.py` (Adversarial test harness)
- `verification/driver/p1_2_qa/report_baseline.json` (Empirical baseline evidence)
- `verification/driver/p1_2_qa/P1_2_ADVERSARIAL_CRASH_RECOVERY_SPEC.md` (This document)

No production compiler files, no driver files (`sajimora_driver.sjm`, `sajimora.exe`), and no bootstrap binaries were modified. Production hashes and fixed-point guarantees remain 100% untouched.
