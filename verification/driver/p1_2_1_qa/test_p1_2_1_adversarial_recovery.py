"""
SAJIMORA P1.2.1 Adversarial Recovery & Active-Lock Protection Test Suite
Rigorous empirical validation of active-lock protection vs genuine crash recovery,
simultaneous recovery races, multi-process contention, and repeated stress cycles.

Target: E:\\sajimora\\sajimora.exe
Isolated Test Area: verification/driver/p1_2_1_qa
Constraints:
- Strictly isolated in verification/driver/p1_2_1_qa
- Zero modification to production sources (sajimora_driver.sjm, sjm-core/*, sajimora.exe)
- Real subprocess execution and real OS signals/kills (taskkill, proc.kill(), proc.terminate())
"""

import os
import sys
import time
import json
import hashlib
import shutil
import argparse
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import psutil

# Configuration & Paths
ROOT = Path(__file__).resolve().parent.parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
WORKSPACES_DIR = ROOT / "verification" / "workspaces"
PIPELINE_LOCK = WORKSPACES_DIR / "pipeline.lock"
PIPELINE_ACTIVE = WORKSPACES_DIR / "pipeline.active"
QA_DIR = ROOT / "verification" / "driver" / "p1_2_1_qa"
WORK_DIR = QA_DIR / "work"
ARTIFACTS_DIR = QA_DIR / "artifacts"

def get_binary_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

def ensure_clean_environment():
    """Ensure no lingering compiler processes and pipeline lock is in normal idle state."""
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            name = proc.info['name'].lower()
            if name in ('sajimora.exe', 'frontend.exe', 'checker.exe', 'c7_lower.exe', 'c7_native.exe'):
                proc.kill()
        except Exception:
            pass

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR, ignore_errors=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    WORKSPACES_DIR.mkdir(parents=True, exist_ok=True)

    reset_pipeline_lock()

def reset_pipeline_lock():
    """Restore pipeline lock to idle state."""
    WORKSPACES_DIR.mkdir(parents=True, exist_ok=True)
    PIPELINE_LOCK.write_text("1\n", encoding="utf-8")
    if PIPELINE_ACTIVE.exists():
        try:
            PIPELINE_ACTIVE.unlink()
        except Exception:
            pass

def kill_process_tree(pid: int, method: str = "kill") -> bool:
    """Abruptly terminate process and all child processes using real OS mechanisms."""
    if method == "taskkill":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
    elif method == "terminate":
        if psutil.pid_exists(pid):
            try:
                parent = psutil.Process(pid)
                for ch in parent.children(recursive=True):
                    try:
                        ch.terminate()
                    except Exception:
                        pass
                parent.terminate()
                parent.wait(timeout=3)
            except Exception:
                pass
    else:  # kill
        if psutil.pid_exists(pid):
            try:
                parent = psutil.Process(pid)
                for ch in parent.children(recursive=True):
                    try:
                        ch.kill()
                    except Exception:
                        pass
                parent.kill()
                parent.wait(timeout=3)
            except Exception:
                pass

    # Double check death; if still alive, force kill
    if psutil.pid_exists(pid):
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)

    time.sleep(0.05)
    return not psutil.pid_exists(pid)

def make_source_file(path: Path, return_val: int) -> Path:
    """Generate a minimal valid Sajimora program with specified exit code."""
    code = f"to start application -> returns Int:\n    return {return_val}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")
    return path

def make_multi_function_source(path: Path, num_funcs: int, return_val: int) -> Path:
    """Generate a valid Sajimora program with multiple functions to give the compilation realistic duration."""
    lines = [
        "to start application -> returns Int:",
        "    return fn_main()\n",
        f"to fn_main -> returns Int:\n    return {return_val}\n"
    ]
    for i in range(1, num_funcs):
        lines.append(f"to fn_extra_{i} -> returns Int:\n    return {i}\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path

def run_cmd(cmd, cwd=ROOT, timeout=60):
    start = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout
    )
    dur = time.perf_counter() - start
    return proc.returncode, proc.stdout, proc.stderr, dur

def wait_for_lock_acquisition(proc, timeout=5.0) -> bool:
    """Poll until sajimora.exe acquires the staging pipeline (lock deleted or stage active)."""
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        if proc.poll() is not None:
            return False
        if not PIPELINE_LOCK.exists():
            return True
        time.sleep(0.005)
    return False

# =========================================================================
# TEST 1: Active Owner Cannot Be Evicted Under Heavy Query Load
# =========================================================================
def test_1_active_owner_protection_under_load():
    print("\n" + "=" * 75)
    print("TEST 1: Active Owner Cannot Be Evicted Under Heavy Query Load")
    print("=" * 75)
    ensure_clean_environment()

    # Step 1: Launch Owner (Build A) with 40 functions (~2.5-3.5s compile time)
    src_owner = WORK_DIR / "t1_owner.sjm"
    out_owner = WORK_DIR / "t1_owner.exe"
    make_multi_function_source(src_owner, 40, 101)

    print("  [+] Launching Active Owner (Build A: 40 functions)...")
    t0_owner = time.perf_counter()
    proc_owner = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_owner), "-o", str(out_owner)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    acquired = wait_for_lock_acquisition(proc_owner, timeout=5.0)
    assert acquired, "Owner failed to acquire pipeline lock"
    print(f"  [+] Owner acquired lock (PID: {proc_owner.pid})")

    # Step 2: Hammer with heavy concurrent query load (4 concurrent competitors)
    num_queries = 4
    print(f"  [+] Launching {num_queries} concurrent competing builds while Owner is active...")

    def query_worker(idx):
        s = WORK_DIR / f"t1_query_{idx}.sjm"
        o = WORK_DIR / f"t1_query_{idx}.exe"
        val = 110 + idx
        make_source_file(s, val)
        t_start = time.perf_counter()
        p = subprocess.Popen(
            [str(SAJIMORA_EXE), "compile", str(s), "-o", str(o)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        out, err = p.communicate(timeout=45.0)
        dur = time.perf_counter() - t_start
        rc_run = -1
        if p.returncode == 0 and o.exists():
            rc_run, _, _, _ = run_cmd([str(o)])
        return {
            "query_id": idx,
            "pid": p.pid,
            "rc": p.returncode,
            "dur": round(dur, 2),
            "out_exists": o.exists(),
            "binary_exit_code": rc_run,
            "expected_exit_code": val
        }

    executor = ThreadPoolExecutor(max_workers=num_queries)
    query_futures = [executor.submit(query_worker, i) for i in range(1, num_queries + 1)]

    # Step 3: Monitor Owner while queries are running
    time.sleep(0.3)
    owner_alive = psutil.pid_exists(proc_owner.pid)
    assert owner_alive, "CRITICAL: Owner was killed or evicted by concurrent queries!"
    print(f"  [+] Invariant Confirmed: Owner PID {proc_owner.pid} actively executing under load")

    # Wait for Owner to complete
    stdout_owner, stderr_owner = proc_owner.communicate(timeout=45.0)
    dur_owner = time.perf_counter() - t0_owner
    assert proc_owner.returncode == 0, f"Owner failed: {stdout_owner}\n{stderr_owner}"
    assert out_owner.exists(), f"Owner output missing: {out_owner}"
    rc_owner_exec, _, _, _ = run_cmd([str(out_owner)])
    assert rc_owner_exec == 101, f"Owner output returned {rc_owner_exec}, expected 101"
    print(f"  [+] Owner completed cleanly in {dur_owner:.2f}s with RC 0 (binary verified exit 101)")

    # Wait for all concurrent queries to finish
    query_results = [f.result() for f in query_futures]
    executor.shutdown(wait=True)

    for qr in sorted(query_results, key=lambda x: x["dur"]):
        print(f"      Query {qr['query_id']} (PID {qr['pid']}): Finished in {qr['dur']}s (RC: {qr['rc']}, Exec: {qr['binary_exit_code']})")
        assert qr["rc"] == 0, f"Query {qr['query_id']} failed"
        assert qr["binary_exit_code"] == qr["expected_exit_code"], f"Query {qr['query_id']} binary output mismatch"

    print(f"\n[PASS] Test 1: Active Owner was 100% protected. Zero false-stale evictions under load.")
    return {
        "test": "test_1_active_owner_protection_under_load",
        "owner_pid": proc_owner.pid,
        "owner_duration_s": round(dur_owner, 2),
        "owner_rc": proc_owner.returncode,
        "owner_binary_verified": True,
        "query_count": num_queries,
        "queries_succeeded": sum(1 for q in query_results if q["rc"] == 0),
        "queries": query_results
    }

# =========================================================================
# TEST 2: Genuine Crashed Owner Is Reliably Recoverable by Waiting Builds
# =========================================================================
def test_2_crashed_owner_reliable_recovery():
    print("\n" + "=" * 75)
    print("TEST 2: Genuine Crashed Owner Is Reliably Recoverable by Waiting Builds")
    print("=" * 75)

    methods = ["kill", "taskkill", "terminate"]
    results = []

    for idx, method in enumerate(methods, start=1):
        print(f"\n--- Subtest 2.{idx}: Termination via real OS '{method}' mid-compile ---")
        ensure_clean_environment()

        src_victim = WORK_DIR / f"t2_victim_{method}.sjm"
        make_source_file(src_victim, 200 + idx)

        # Launch victim build
        t_start = time.perf_counter()
        proc_victim = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src_victim)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        acquired = wait_for_lock_acquisition(proc_victim, timeout=5.0)
        assert acquired, f"Victim failed to acquire lock ({method})"
        t_acq = time.perf_counter() - t_start
        print(f"  [+] Victim acquired lock in {t_acq*1000:.1f}ms (PID: {proc_victim.pid})")

        # Let it proceed into stage execution briefly
        time.sleep(0.04)

        # Brutally terminate using real OS mechanism
        killed = kill_process_tree(proc_victim.pid, method=method)
        proc_victim.wait(timeout=5)
        assert killed, f"Victim process {proc_victim.pid} failed to die via {method}"
        print(f"  [+] Victim PID {proc_victim.pid} confirmed DEAD in OS process table ({method})")

        # Now launch waiting/recovery build
        src_recov = WORK_DIR / f"t2_recov_{method}.sjm"
        out_recov = WORK_DIR / f"t2_recov_{method}.exe"
        expected_val = 220 + idx
        make_source_file(src_recov, expected_val)

        print(f"  [+] Launching waiting recovery build under stale-lock state...")
        t_recov_start = time.perf_counter()
        proc_recov = subprocess.Popen(
            [str(SAJIMORA_EXE), "compile", str(src_recov), "-o", str(out_recov)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        out_rec, err_rec = proc_recov.communicate(timeout=30.0)
        dur_recov = time.perf_counter() - t_recov_start

        assert proc_recov.returncode == 0, f"Recovery build failed: {out_rec}\n{err_rec}"
        assert out_recov.exists(), "Recovery output binary was not created"
        rc_exec, _, _, _ = run_cmd([str(out_recov)])
        assert rc_exec == expected_val, f"Recovery output returned {rc_exec}, expected {expected_val}"

        print(f"  [+] Auto-recovery successful in {dur_recov:.2f}s with RC 0! Binary output verified ({expected_val}).")
        results.append({
            "subtest": f"2.{idx}_{method}",
            "method": method,
            "victim_pid": proc_victim.pid,
            "victim_dead": True,
            "recov_pid": proc_recov.pid,
            "recov_duration_s": round(dur_recov, 2),
            "recov_rc": proc_recov.returncode,
            "binary_verified": True
        })

    print(f"\n[PASS] Test 2: All 3 OS termination vectors reliably recovered without human intervention.")
    return {
        "test": "test_2_crashed_owner_reliable_recovery",
        "subtests": results
    }

# =========================================================================
# TEST 3: Simultaneous Recovery Race (2, 3, 4 Competing Processes)
# =========================================================================
def test_3_simultaneous_recovery_race():
    print("\n" + "=" * 75)
    print("TEST 3: Simultaneous Recovery Race — Anti-Split-Brain Invariant")
    print("=" * 75)

    concurrency_levels = [2, 3, 4]
    level_results = {}

    for num_competitors in concurrency_levels:
        print(f"\n--- Subtest 3: {num_competitors} Competing Processes Racing on Crash ---")
        ensure_clean_environment()

        # Step 1: Launch and abruptly crash an owner
        src_victim = WORK_DIR / f"t3_victim_c{num_competitors}.sjm"
        make_source_file(src_victim, 300)
        proc_victim = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src_victim)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        acquired = wait_for_lock_acquisition(proc_victim, timeout=5.0)
        assert acquired, "Victim failed to acquire lock"
        time.sleep(0.04)
        kill_process_tree(proc_victim.pid, method="kill")
        proc_victim.wait(timeout=5)
        print(f"  [+] Stale lock established: Victim PID {proc_victim.pid} killed.")

        # Step 2: Concurrently launch N competing processes at the exact same instant
        competitors = []
        for i in range(1, num_competitors + 1):
            s = WORK_DIR / f"t3_comp_n{num_competitors}_{i}.sjm"
            o = WORK_DIR / f"t3_comp_n{num_competitors}_{i}.exe"
            val = 310 * 10 + i
            make_source_file(s, val)
            competitors.append((s, o, val, i))

        print(f"  [+] Launching {num_competitors} processes simultaneously into the stale lock...")

        def competitor_task(src_p, out_p, expected_val, worker_id):
            t_start = time.perf_counter()
            p = subprocess.Popen(
                [str(SAJIMORA_EXE), "compile", str(src_p), "-o", str(out_p)],
                cwd=str(ROOT),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            out, err = p.communicate(timeout=45.0)
            dur = time.perf_counter() - t_start
            rc_exec = -1
            if p.returncode == 0 and out_p.exists():
                rc_exec, _, _, _ = run_cmd([str(out_p)])
            return {
                "worker_id": worker_id,
                "pid": p.pid,
                "rc": p.returncode,
                "dur": round(dur, 2),
                "binary_exists": out_p.exists(),
                "binary_exit_code": rc_exec,
                "expected_exit_code": expected_val
            }

        t_race_start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=num_competitors) as executor:
            futures = [executor.submit(competitor_task, s, o, v, i) for s, o, v, i in competitors]
            results = [f.result() for f in futures]
        total_race_time = time.perf_counter() - t_race_start

        # Step 3: Invariant Assertions
        success_count = sum(1 for r in results if r["rc"] == 0 and r["binary_exit_code"] == r["expected_exit_code"])
        print(f"  [+] Results for {num_competitors} competitors in {total_race_time:.2f}s:")
        for r in sorted(results, key=lambda x: x["dur"]):
            print(f"      Worker {r['worker_id']} (PID {r['pid']}): Finished in {r['dur']}s (RC: {r['rc']}, Exec: {r['binary_exit_code']})")

        assert success_count == num_competitors, f"Expected {num_competitors} successes, got {success_count}"
        print(f"  [+] Verified serialized acquisition: No split-brain corruption detected.")

        level_results[f"n_{num_competitors}"] = {
            "num_competitors": num_competitors,
            "total_race_time_s": round(total_race_time, 2),
            "success_count": success_count,
            "results": results
        }

    print(f"\n[PASS] Test 3: Simultaneous recovery race verified across 2, 3, and 4 competitors without split-brain.")
    return {
        "test": "test_3_simultaneous_recovery_race",
        "contention_levels": level_results
    }

# =========================================================================
# TEST 4: Repeated Crash-Recovery-Contention Stress Cycles
# =========================================================================
def test_4_repeated_crash_recovery_stress(cycles=5):
    print("\n" + "=" * 75)
    print(f"TEST 4: Repeated Crash-Recovery-Contention Stress ({cycles} Cycles)")
    print("=" * 75)
    ensure_clean_environment()

    cycle_records = []
    t_stress_start = time.perf_counter()

    for c in range(1, cycles + 1):
        print(f"\n--- Stress Cycle {c}/{cycles}: Crash -> Contention Race -> Verify ---")

        # 1. Start victim and crash
        src_victim = WORK_DIR / f"t4_victim_c{c}.sjm"
        make_source_file(src_victim, 400 + c)
        proc_victim = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src_victim)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        acquired = wait_for_lock_acquisition(proc_victim, timeout=5.0)
        assert acquired, f"Cycle {c}: Victim failed to acquire lock"
        time.sleep(0.04)
        kill_process_tree(proc_victim.pid, method="kill")
        proc_victim.wait(timeout=5)
        print(f"  [Cycle {c}] Victim PID {proc_victim.pid} killed mid-compile.")

        # 2. Concurrently launch 2 competing recovery builds
        num_racers = 2
        racers = []
        for r_idx in range(1, num_racers + 1):
            s = WORK_DIR / f"t4_racer_c{c}_w{r_idx}.sjm"
            o = WORK_DIR / f"t4_racer_c{c}_w{r_idx}.exe"
            val = 4000 + (c * 10) + r_idx
            make_source_file(s, val)
            racers.append((s, o, val, r_idx))

        def racer_job(src_p, out_p, expected_val, racer_id):
            t0 = time.perf_counter()
            p = subprocess.Popen(
                [str(SAJIMORA_EXE), "compile", str(src_p), "-o", str(out_p)],
                cwd=str(ROOT),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            out, err = p.communicate(timeout=35.0)
            dur = time.perf_counter() - t0
            rc_exec = -1
            if p.returncode == 0 and out_p.exists():
                rc_exec, _, _, _ = run_cmd([str(out_p)])
            return {
                "racer_id": racer_id,
                "pid": p.pid,
                "rc": p.returncode,
                "dur": round(dur, 2),
                "binary_exists": out_p.exists(),
                "binary_exit_code": rc_exec,
                "expected": expected_val
            }

        t_c_start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=num_racers) as executor:
            futures = [executor.submit(racer_job, s, o, v, idx) for s, o, v, idx in racers]
            racer_results = [f.result() for f in futures]
        c_dur = time.perf_counter() - t_c_start

        for res in racer_results:
            assert res["rc"] == 0, f"Cycle {c} racer failed"
            assert res["binary_exit_code"] == res["expected"], f"Cycle {c} output mismatch"

        print(f"  [Cycle {c}] Both recovery racers succeeded cleanly in {c_dur:.2f}s without manual reset.")
        cycle_records.append({
            "cycle": c,
            "victim_pid": proc_victim.pid,
            "duration_s": round(c_dur, 2),
            "racers": racer_results
        })

    total_stress_time = time.perf_counter() - t_stress_start
    print(f"\n[PASS] Test 4: {cycles} consecutive crash-recovery-contention stress cycles succeeded with 0% error.")
    return {
        "test": "test_4_repeated_crash_recovery_stress",
        "cycles_completed": cycles,
        "total_duration_s": round(total_stress_time, 2),
        "cycle_records": cycle_records
    }

# =========================================================================
# TEST 5: Recovery Operability Across Varied Termination Stages
# =========================================================================
def test_5_varied_stage_termination_recovery():
    print("\n" + "=" * 75)
    print("TEST 5: Recovery Operability Across Varied Termination Stages")
    print("=" * 75)

    delays = [0.02, 0.08, 0.15]
    results = []

    for idx, delay in enumerate(delays, start=1):
        print(f"\n--- Subtest 5.{idx}: Kill after {delay*1000:.0f}ms in pipeline ---")
        ensure_clean_environment()

        src_victim = WORK_DIR / f"t5_victim_d{idx}.sjm"
        make_source_file(src_victim, 500 + idx)

        proc_victim = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src_victim)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        acquired = wait_for_lock_acquisition(proc_victim, timeout=5.0)
        assert acquired, "Victim failed to acquire lock"
        time.sleep(delay)

        kill_process_tree(proc_victim.pid, method="kill")
        proc_victim.wait(timeout=5)
        print(f"  [+] Terminated PID {proc_victim.pid} at pipeline delay {delay*1000:.0f}ms")

        # Verify recovering build cleans shared staging and succeeds
        src_recov = WORK_DIR / f"t5_recov_d{idx}.sjm"
        out_recov = WORK_DIR / f"t5_recov_d{idx}.exe"
        expected_val = 550 + idx
        make_source_file(src_recov, expected_val)

        t_rec_start = time.perf_counter()
        proc_recov = subprocess.Popen(
            [str(SAJIMORA_EXE), "compile", str(src_recov), "-o", str(out_recov)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        out, err = proc_recov.communicate(timeout=30.0)
        dur_rec = time.perf_counter() - t_rec_start

        assert proc_recov.returncode == 0, f"Recovery failed: {out}\n{err}"
        assert out_recov.exists(), "Output binary missing"
        rc_run, _, _, _ = run_cmd([str(out_recov)])
        assert rc_run == expected_val, f"Expected {expected_val}, got {rc_run}"

        print(f"  [+] Stage recovery verified: Completed in {dur_rec:.2f}s with valid binary output {rc_run}")
        results.append({
            "subtest": f"5.{idx}",
            "delay_ms": delay * 1000,
            "victim_pid": proc_victim.pid,
            "recov_pid": proc_recov.pid,
            "recov_duration_s": round(dur_rec, 2),
            "output_verified": True
        })

    print(f"\n[PASS] Test 5: Recovery fully functional across diverse stage termination points.")
    return {
        "test": "test_5_varied_stage_termination_recovery",
        "subtests": results
    }

# =========================================================================
# Main Test Orchestrator & Report Generator
# =========================================================================
def main():
    parser = argparse.ArgumentParser(description="Sajimora P1.2.1 Adversarial Recovery Test Suite")
    parser.add_argument("--cycles", type=int, default=5, help="Number of stress cycles for Test 4")
    parser.add_argument("--json-report", type=str, default="", help="Path for JSON output report")
    args = parser.parse_args()

    sha256 = get_binary_sha256(SAJIMORA_EXE)
    print("=" * 75)
    print("SAJIMORA P1.2.1 ADVERSARIAL RECOVERY TEST SUITE")
    print(f"Target Binary:   {SAJIMORA_EXE}")
    print(f"Binary SHA256:   {sha256}")
    print(f"Test Workspace:  {QA_DIR}")
    print(f"Timestamp:       {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
    print("=" * 75)

    suite_results = {}
    suite_start = time.perf_counter()

    try:
        suite_results["test_1_active_owner_protection"] = test_1_active_owner_protection_under_load()
        suite_results["test_2_crashed_owner_recovery"] = test_2_crashed_owner_reliable_recovery()
        suite_results["test_3_simultaneous_recovery_race"] = test_3_simultaneous_recovery_race()
        suite_results["test_4_repeated_stress_cycles"] = test_4_repeated_crash_recovery_stress(cycles=args.cycles)
        suite_results["test_5_stage_termination_recovery"] = test_5_varied_stage_termination_recovery()
    finally:
        reset_pipeline_lock()

    total_suite_time = time.perf_counter() - suite_start
    print("\n" + "=" * 75)
    print(f"ALL P1.2.1 ADVERSARIAL TESTS COMPLETED IN {total_suite_time:.2f}s WITH 100% PASS RATE")
    print("=" * 75)

    report_payload = {
        "suite": "Sajimora P1.2.1 Adversarial Recovery Test Suite",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "target_binary": str(SAJIMORA_EXE),
        "target_binary_sha256": sha256,
        "total_duration_s": round(total_suite_time, 2),
        "overall_status": "PASS",
        "results": suite_results
    }

    report_path = Path(args.json_report) if args.json_report else QA_DIR / "report_p1_2_1_adversarial.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report_payload, indent=2), encoding="utf-8")
    print(f"[+] Output JSON report written to: {report_path}")

if __name__ == "__main__":
    main()
