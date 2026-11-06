# Sajimora P1.2.1 Empirical Verification Report
## Worker 2: Long-Running Process & Stage-Marker Staleness Under Contention

- **Target System**: `sajimora.exe` native standalone compiler toolchain
- **Test Harness**: `verification/driver/p1_2_1_qa/test_p1_2_1_long_running.py`
- **Empirical Artifact**: `verification/driver/p1_2_1_qa/report_p1_2_1_empirical.json`
- **Execution Date**: 2026-11-06
- **Test Mode**: Real subprocess execution, real compiler stages (`frontend.exe`, `checker.exe`, `c7_lower.exe`, `c7_native.exe`), multi-process contention.

---

### 1. Executive Summary & Core Discovery

The P1.2 staging pipeline lock mechanism in `sajimora_driver.sjm` introduces an active stage marker (`verification/workspaces/pipeline.active`) and a staleness heuristic in `acquire_pipeline_lock`. 

Under the P1.2 heuristic:
1. When a process encounters an active lock (`pipeline.lock` deleted, `pipeline.active` present), it samples `read_active_stage()`.
2. If `cur_stage == last_stage`, it increments `stale_count` on each iteration of a busy-wait loop (`for s from 0 to 1500000: dummy_accum += s`).
3. If `stale_count > 2000`, the competing process **unilaterally assumes the lock owner has died**, calls `clean_shared_staging()`, deletes `pipeline.active`, recreates `pipeline.lock`, and **forcibly reclaims the staging lock**.

#### Critical Vulnerability Discovered:
Because native execution of the 1,500,000 addition loop takes ~4.5ms–5.0ms per iteration, **`stale_count` reaches 2000 in approximately 9.2 to 10.5 seconds**. 
Consequently:
- If ANY active compiler stage (`frontend.exe`, `checker.exe`, `c7_lower.exe`, `c7_native.exe`) executes for **greater than ~9.5 seconds without changing the active stage marker**, competing processes **falsely declare the active build dead and evict it**.
- The competitor then wipes shared staging files (`clean_shared_staging()`), overwrites `verification/frontend/work/input.sjm`, and executes concurrent compiler passes into the same shared staging directory.
- This causes **catastrophic silent binary corruption** (Build A produces Build B's or Build C's binary while reporting `[OK] Compiled`), **pipeline collisions** (RC 4 or 15), or **broken binaries** that fail at runtime.

---

### 2. Empirical Test Results Matrix

| Case | Stage Hold Duration | Active Stage | False Eviction Occurred? | Eviction Latency (ms) | Staging Corrupted? | Build A RC | Build A Binary Correct? | Build B RC | Build C RC |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Case A** | 5.0s (Sub-threshold) | Stage 2 (Frontend) | **No** | N/A | No | `0` | **YES** (Exit code `105` matches expected `105`) | `0` (Exit `205`) | `0` (Exit `305`) |
| **Case B** | 15.0s (Super-threshold) | Stage 2 (Frontend) | **YES** | `10,260.01 ms` (~10.26s) | **Yes** (Overwritten by B) | `0` | **NO — SILENT CORRUPTION** (Exit code `215` instead of `115`) | `0` (Exit `215`) | `0` (Exit `315`) |
| **Case C** | 30.0s (Super-threshold) | Stage 2 (Frontend) | **YES** | `9,256.34 ms` (~9.26s) | **Yes** (Overwritten by B) | `0` | **NO — SILENT CORRUPTION** (Exit code `230` instead of `130`) | `0` (Exit `230`) | `0` (Exit `330`) |
| **Case D** | Realistic Long Compile (`pure_coff_writer.sjm`, >10s in Frontend) | Stage 2 (Frontend, 100% active CPU) | **YES** | `9,923.01 ms` (~9.92s) | **Yes** (Pipeline collision) | `0` | **NO — RUNTIME CORRUPTION** (Exit code `214` instead of expected `0`) | `0` (Exit `250`) | `0` (Exit `251`) |

---

### 3. Detailed Case Analyses

#### Case A: 5-Second Unchanged Stage Hold
- **Setup**: Build A starts compilation (`src_a` returning `105`). At Stage 2 (`frontend.exe`), Build A is suspended for 5.0 seconds. Competitors Build B (`205`) and Build C (`305`) are launched immediately into lock acquisition contention.
- **Timeline**:
  - `t=0.00s`: Build A launches.
  - `t=0.045s`: Build A acquires lock and enters Stage 2.
  - `t=0.050s`: Stage 2 suspended for 5.0s; Build B and C launched.
  - `t=5.07s`: Hold expires. Competitors accumulated `stale_count` of ~1000–1100 (below the 2000 threshold). **No eviction occurred.**
  - `t=5.07s`: Build A resumed. Passes frontend, checker, lowerer, and native backend. Each stage transition resets `stale_count` to 0.
  - `t=6.20s`: Build A completes with RC 0. Binary executes with return code `105` (100% correct).
  - `t=12.86s`: Build B acquires lock and finishes with RC 0 (binary returns `205`).
  - `t=12.86s`: Build C acquires lock and finishes with RC 0 (binary returns `305`).
- **Verdict**: **PASS**. Sub-10s stage holds remain safely below the 2000-spin threshold.

#### Case B: 15-Second Unchanged Stage Hold
- **Setup**: Build A starts compilation (`src_a` returning `115`). At Stage 2, Build A is suspended for 15.0 seconds. Competitors Build B (`215`) and Build C (`315`) are launched.
- **Timeline**:
  - `t=0.00s`: Build A launches and acquires Stage 2 at `t=0.038s`.
  - `t=0.040s`: Stage 2 held unchanged. Competitors B and C launched.
  - `t=10.26s` (+10,260.01ms): Competitor B reaches `stale_count > 2000`. **False eviction triggered!** Competitor B calls `clean_shared_staging()`, deletes `pipeline.active`, recreates `pipeline.lock`, and steals the lock.
  - `t=10.30s`: Competitor B writes its source code (`src_b`, returning `215`) into `verification/frontend/work/input.sjm`.
  - `t=15.08s`: Build A hold period expires and Build A is resumed.
  - `t=18.18s`: Build A finishes Stage 2, but its downstream pipeline now executes against Competitor B's inputs and outputs! Build A blindly copies Competitor B's output executable into `Case_B_15s_a.exe`!
- **Data Integrity Impact**:
  - `Case_B_15s_a.exe` returns exit code **215** instead of the expected **115**.
  - Build A driver reports: `[OK] Compiled 'Case_B_15s_a.sjm' -> 'Case_B_15s_a.exe'`.
- **Verdict**: **CRITICAL FAILURE (Silent Binary Corruption)**.

#### Case C: 30-Second Unchanged Stage Hold
- **Setup**: Build A starts compilation (`src_a` returning `130`). At Stage 2, Build A is suspended for 30.0 seconds. Competitors Build B (`230`) and Build C (`330`) are launched.
- **Timeline**:
  - `t=0.00s`: Build A acquires lock and enters Stage 2 at `t=0.044s`.
  - `t=9.26s` (+9,256.34ms): False eviction occurred. Lock stolen by competitor.
  - `t=30.09s`: Build A resumed after 30.05s hold.
  - `t=33.35s`: Staging files were overwritten and regenerated multiple times by B and C. Build A finishes and copies the binary left in staging.
- **Data Integrity Impact**:
  - `Case_C_30s_a.exe` returns exit code **230** (Build B's return code) instead of **130**.
- **Verdict**: **CRITICAL FAILURE (Silent Binary Corruption)**.

#### Case D: Realistic Long-Running Compilation (Uninterrupted)
- **Setup**: Build A compiles `sjm-core/codegen/pure_coff_writer.sjm` (42,261 bytes, legitimate compiler component). **NO PROCESS SUSPENSION**. Build A runs at 100% active CPU. Frontend stage naturally requires ~10 seconds. Competitors Build B (`250`) and Build C (`251`) launch while Build A is actively compiling.
- **Timeline**:
  - `t=0.00s`: Build A starts compiling `pure_coff_writer.sjm`.
  - `t=0.034s`: Build A acquires lock and enters Stage 2 (`frontend.exe`).
  - `t=0.035s`: Competitors B and C are launched.
  - `t=9.92s` (+9,923.01ms): Competitor B or C reaches `stale_count > 2000` because Build A has been in Stage 2 for >9.9 seconds.
  - `t=9.92s`: **False eviction triggered on an actively running compiler stage!**
  - Competitor steals lock and interrupts staging files while Build A is still executing downstream passes.
  - `t=28.34s`: Build A completes with RC 0, but the output binary `Case_D_realistic_a.exe` is corrupted. When run, it exits abnormally with status **214** instead of **0**.
- **Verdict**: **CRITICAL FAILURE (Runtime Binary Failure / Execution Corruption)**.

---

### 4. Root-Cause Analysis in Production Driver

In `sajimora_driver.sjm`, lines 180–208:
```sajimora
to acquire_pipeline_lock -> returns Int:
    let c_dir be ensure_work_dirs()
    let mutable last_stage be 0 - 1
    let mutable stale_count be 0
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
        let mutable dummy_accum be 0
        for s from 0 to 1500000:
            set dummy_accum to dummy_accum + s
    return 1
```

1. **Static 2000-Count Threshold**: `stale_count > 2000` is reached after `2000 * ~4.8ms = ~9.6 seconds`.
2. **False Assumption of Progress**: The driver assumes that if `cur_stage` has not changed within ~9.6 seconds, the owning process must be dead. However, compiling medium-to-large files in pure Sajimora recursive-descent frontend (`frontend.exe`) legitimately takes 10 to 60+ seconds.
3. **No Process Liveness Check**: The driver does not verify whether the PID that acquired the lock is still alive in the operating system before evicting it.
4. **Catastrophic Impact**: Evicting a living build destroys workspace isolation, corrupts shared staging files (`input.sjm`, `native.exe`), and causes silent binary substitution.

---

### 5. Concrete Recommendations for Driver Architects

1. **PID-Based Lock Ownership**: The lock holder must write its PID and child stage PID to `pipeline.active` (e.g., `PID:STAGE:TIMESTAMP`). Competitors must check OS process liveness (e.g., via `OpenProcess` / OS handle query) rather than a wall-clock loop counter.
2. **Heartbeat / Stage Sub-progress**: If long stages remain active, the stage process or driver should periodically touch/timestamp a heartbeat file so competitors know the stage is making forward progress.
3. **Dynamic / Substantially Larger Timeout**: If a tick counter is retained, the eviction threshold must accommodate realistic compilations (e.g., at least 300 seconds rather than 9.6 seconds).
4. **Isolated Per-Build Staging**: Rather than all builds sharing `verification/frontend/work/input.sjm` and `verification/pure_backend/work/native.exe`, builds should stage exclusively inside their unique workspace directory (`verification/workspaces/ws_<PID>_<HASH>/`).
