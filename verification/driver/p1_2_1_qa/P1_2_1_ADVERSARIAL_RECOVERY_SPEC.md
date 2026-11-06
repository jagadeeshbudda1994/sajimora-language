# Sajimora P1.2.1 — Adversarial Crash Recovery & Contention Specification

**Role:** Worker 3 — Adversarial Recovery Tester  
**Target Repository:** `E:\sajimora`  
**Target Binary:** `sajimora.exe` (`e767a5a8a22ad09fb9766af50e2228fb9957b468e5b9b0bf73a4cccd5c30027a`)  
**Isolated Test Suite Directory:** `verification/driver/p1_2_1_qa/`  
**Test Harness Scripts:**  
- `verification/driver/p1_2_1_qa/run_p1_2_1_adversarial_suite.py`  
- `verification/driver/p1_2_1_qa/test_p1_2_1_adversarial_recovery.py`  
**Empirical Evidence Artifact:** `verification/driver/p1_2_1_qa/report_p1_2_1_adversarial.json`  
**Status:** **EMPIRICAL CHARACTERIZATION COMPLETED — CRITICAL DEFECTS CATALOGUED**  
**Date:** 2026-11-06  

---

## 1. Executive Summary

Milestone P1.2 introduced a heuristic stage-marker and spin-counter timeout mechanism (`verification/workspaces/pipeline.active` + `stale_count > 2000`) into `sajimora_driver.sjm` to mitigate the permanent stale-lock starvation discovered in P1.1.

This adversarial verification suite empirically evaluated the current native binary `sajimora.exe` (`e767a5a8...`) across 5 rigorous test vectors using real OS-level signals and process kills (`taskkill /F`, `proc.kill()`, `proc.terminate()`).

### High-Level Empirical Findings:
1. **Single-Process Recovery (Test 2):** **100% Functional (3/3).** When an isolated build crashes, a single subsequent waiting process reliably detects the stall after ~12–15 seconds and completes compilation with RC 0 without manual intervention.
2. **Dual Contention (Test 1A & Test 3 N=2):** **100% Functional.** With at most 1 active build and 1 competing process, serialization is preserved cleanly.
3. **Multi-Process Contention & Split-Brain (Test 1B & Test 3 N=3, N=4):** **VULNERABLE.**
   - At N=3 competing recovery processes, **split-brain output corruption** occurred: Worker 3 generated an executable returning exit code `3132` (Worker 2's output) instead of `3133`.
   - At N=4 competing recovery processes, **catastrophic lock collapse** occurred: 4/4 processes terminated with `RC: 4294967295` (-1) in 2.93s.
   - Under heavy query load (1 owner + 4 competitors), 3/4 queries failed with `RC 15`.
4. **Stress Cycle Resilience (Test 4):** **50.0% Success Rate (5/10).** Repeated crash-recovery cycles suffer from cumulative staging collisions and occasional exit-code corruption (e.g. exit code 251 instead of 4052 in Cycle 5).
5. **Early-Stage Crash Cleanup (Test 5):** Crashes during early Frontend (20ms) or Checker (80ms) stages leave partial staging artifacts that cause immediate subsequent recovery builds to fail with `RC 1`.

---

## 2. Quantitative Benchmark Matrix

| Test Vector | Scenario | Target Condition | Empirical Result under Current Driver (`e767a5a8...`) | Status |
|---|---|---|---|---|
| **Test 1A** | 1 Owner + 1 Concurrent Query | Active owner unevicted, competitor queues | Owner: 3.35s (RC 0, Exit 101); Comp: 7.27s (RC 0, Exit 102) | **PASS** |
| **Test 1B** | 1 Owner + 4 Concurrent Queries | Active owner unevicted, all queries queue & succeed | Owner: 4.67s (RC 0, Exit 110); 1/4 queries succeeded, 3/4 failed (RC 15) | **FAIL (Contention)** |
| **Test 2.1** | Crashed via `proc.kill()` (Win32 API) | Auto-heal without manual reset | Recovered in 12.28s, RC 0, binary output 211 verified | **PASS** |
| **Test 2.2** | Crashed via `taskkill /F /PID` | Auto-heal without manual reset | Recovered in 14.31s, RC 0, binary output 212 verified | **PASS** |
| **Test 2.3** | Crashed via `proc.terminate()` | Auto-heal without manual reset | Recovered in 15.17s, RC 0, binary output 213 verified | **PASS** |
| **Test 3 (N=2)** | 2 Competitors Racing on Dead Owner | Exactly 1 wins, 1 queues, zero split-brain | 2/2 succeeded (14.79s, 19.72s), distinct valid binaries | **PASS** |
| **Test 3 (N=3)** | 3 Competitors Racing on Dead Owner | Strict serialization, distinct valid binaries | 2/3 valid; **Worker 3 produced Worker 2's binary (Split-Brain)** | **FAIL (Split-Brain)** |
| **Test 3 (N=4)** | 4 Competitors Racing on Dead Owner | Strict serialization, distinct valid binaries | 0/4 succeeded (all 4 exited with `RC -1` in 2.93s) | **FAIL (Collapse)** |
| **Test 4** | 5 Sequential Crash-Recovery Cycles | 100% recovery without manual intervention | 5/10 racers succeeded (50.0%); output corruption detected in Cycle 5 | **FAIL (Instability)** |
| **Test 5** | Crash at Early/Mid/Late Stages | Clean recovery regardless of kill phase | Early (20ms): FAIL (RC 1); Mid (80ms): FAIL (RC 1); Late (150ms): PASS (RC 0) | **PARTIAL** |

---

## 3. Deep Architectural Root-Cause Analysis

### 3.1 The Spin-Counter Threshold Hazard (`stale_count > 2000`)
In `sajimora_driver.sjm`:
```sjm
to acquire_pipeline_lock -> returns Int:
    ...
    for attempt from 0 to 100000:
        let del be host_delete_file(path_pipeline_lock())
        if del == 0:
            let u0 be update_active_stage(1)
            return 0
        let cur_stage be read_active_stage()
        if cur_stage != last_stage and cur_stage > 0:
            set last_stage to cur_stage
            set stale_count to 0
        otherwise:
            if cur_stage == 0:
                set stale_count to stale_count + 20
            otherwise:
                set stale_count to stale_count + 1
        if stale_count > 2000:
            let d_clean be clean_shared_staging()
            let da be host_delete_file(path_pipeline_active())
            let dummy be List of Int [49, 10, 0]
            let rw be host_write_file(path_pipeline_lock(), dummy)
            set stale_count to 0
            set last_stage to 0 - 1
```

1. **CPU Speed Dependency & Timing Variance:**
   Each spin iteration executes a dummy addition loop of 1,500,000 iterations. Depending on CPU clock frequencies, core throttling, and concurrent process load, 2000 spin iterations corresponds to roughly **~1.5 to ~8.0 seconds**.
2. **False Stale Detection under CPU Load:**
   When 3 or 4 processes run concurrently, CPU core saturation starves the active owner's compiler passes (`frontend.exe`, `checker.exe`). A stage that normally takes 0.5s may stretch to 2.5s. Waiting processes reach `stale_count > 2000` while the owner is **still alive**, prematurely rewriting `pipeline.lock` and purging staging files (`clean_shared_staging()`).
3. **Shared Staging Race Condition:**
   All compiler runs share `verification/frontend/work/input.sjm` and `verification/pure_backend/work/native.exe`. When multiple recovering processes race after eviction, Process B writes its source into `input.sjm` while Process A is midway through frontend parsing. Process A or B then emits an executable containing the other process's code, directly causing the **Split-Brain Output Corruption** observed in Test 3 (N=3).

---

## 4. Recommendations for P1.2.1 Hardening

1. **Kernel-Level Process Liveliness Probing:**
   Replace heuristic spin-counting (`stale_count > 2000`) with actual Win32 OS process liveliness checks (e.g. `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)` / `GetExitCodeProcess`) storing the owner's PID in `pipeline.lock` or `pipeline.active`.
2. **Atomic Lock Reclamation CAS:**
   Ensure stale lock recovery uses atomic file renaming or atomic creation (`CREATE_NEW`) rather than `delete` followed by `write`, eliminating the window where multiple waiting processes believe they both own the recovery right.
3. **Workspace-Isolated Intermediate Staging:**
   Route stage input/output directly through unique workspaces (`verification/workspaces/ws_<seq>_<hash>/`) rather than shared singleton paths (`verification/frontend/work/input.sjm`), preventing any cross-compilation contamination even during abnormal crashes.
