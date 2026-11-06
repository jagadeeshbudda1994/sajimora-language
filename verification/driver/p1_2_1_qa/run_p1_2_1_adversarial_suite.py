"""
SAJIMORA P1.2.1 Adversarial Recovery & Active-Lock Protection Benchmark Suite
Empirical characterization and verification under current sajimora.exe driver (e767a5a8...).

Isolated Workspace: verification/driver/p1_2_1_qa
Target Binary: sajimora.exe
Constraints:
- ZERO modification to production sources
- Isolated strictly to verification/driver/p1_2_1_qa
- Real OS signals / process kills (taskkill, proc.kill(), proc.terminate())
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
from concurrent.futures import ThreadPoolExecutor
import psutil

# Configuration & Paths
ROOT = Path(__file__).resolve().parent.parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
WORKSPACES_DIR = ROOT / "verification" / "workspaces"
PIPELINE_LOCK = WORKSPACES_DIR / "pipeline.lock"
PIPELINE_ACTIVE = WORKSPACES_DIR / "pipeline.active"
QA_DIR = ROOT / "verification" / "driver" / "p1_2_1_qa"
WORK_DIR = QA_DIR / "work"
REPORT_JSON = QA_DIR / "report_p1_2_1_adversarial.json"

def get_binary_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

def ensure_clean_environment():
    """Kill lingering compiler processes and reset lock state."""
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
    """Abruptly terminate process and children with real OS signals."""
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

    if psutil.pid_exists(pid):
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)

    time.sleep(0.05)
    return not psutil.pid_exists(pid)

def make_source_file(path: Path, return_val: int) -> Path:
    """Create minimal valid Sajimora program."""
    code = f"to start application -> returns Int:\n    return {return_val}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")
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
    """Wait until sajimora.exe acquires the staging pipeline."""
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        if proc.poll() is not None:
            return False
        if not PIPELINE_LOCK.exists():
            return True
        time.sleep(0.005)
    return False

# =========================================================================
# TEST 1: Active Owner Protection vs Concurrent Query Load
# =========================================================================
def run_test_1_active_owner_protection():
    print("\n" + "=" * 75)
    print("TEST 1: Active Owner Protection vs Concurrent Query Load")
    print("=" * 75)

    subtest_results = {}

    # Subtest 1A: Dual-Process Active Lock Protection (1 Owner + 1 Competitor)
    print("\n--- Subtest 1A: 1 Owner + 1 Concurrent Competitor ---")
    ensure_clean_environment()
    src_a = WORK_DIR / "t1a_owner.sjm"
    out_a = WORK_DIR / "t1a_owner.exe"
    src_b = WORK_DIR / "t1a_comp.sjm"
    out_b = WORK_DIR / "t1a_comp.exe"
    make_source_file(src_a, 101)
    make_source_file(src_b, 102)

    t0_a = time.perf_counter()
    proc_a = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_a), "-o", str(out_a)],
        cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    acq_a = wait_for_lock_acquisition(proc_a, timeout=5.0)
    assert acq_a, "Owner A failed to acquire lock"
    print(f"  [+] Owner A acquired lock (PID: {proc_a.pid})")

    t0_b = time.perf_counter()
    proc_b = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_b), "-o", str(out_b)],
        cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )

    # Monitor liveliness of A
    time.sleep(0.2)
    a_alive = psutil.pid_exists(proc_a.pid)
    assert a_alive, "Owner A was prematurely terminated"

    out_stdout_a, _ = proc_a.communicate(timeout=30.0)
    dur_a = time.perf_counter() - t0_a
    out_stdout_b, _ = proc_b.communicate(timeout=30.0)
    dur_b = time.perf_counter() - t0_b

    rc_exec_a = subprocess.run([str(out_a)]).returncode if out_a.exists() else -1
    rc_exec_b = subprocess.run([str(out_b)]).returncode if out_b.exists() else -1

    passed_1a = (proc_a.returncode == 0 and proc_b.returncode == 0 and rc_exec_a == 101 and rc_exec_b == 102)
    print(f"  [+] Subtest 1A Result: Passed={passed_1a} (Owner: {dur_a:.2f}s RC={rc_exec_a}, Comp: {dur_b:.2f}s RC={rc_exec_b})")

    subtest_results["subtest_1a_dual_contention"] = {
        "owner_pid": proc_a.pid,
        "comp_pid": proc_b.pid,
        "owner_dur_s": round(dur_a, 2),
        "comp_dur_s": round(dur_b, 2),
        "owner_rc": proc_a.returncode,
        "comp_rc": proc_b.returncode,
        "owner_output_exit": rc_exec_a,
        "comp_output_exit": rc_exec_b,
        "passed": passed_1a
    }

    # Subtest 1B: Heavy Concurrent Query Load (1 Owner + 4 Competitors)
    print("\n--- Subtest 1B: 1 Owner + 4 Concurrent Competitors ---")
    ensure_clean_environment()
    src_owner = WORK_DIR / "t1b_owner.sjm"
    out_owner = WORK_DIR / "t1b_owner.exe"
    make_source_file(src_owner, 110)

    t0_owner = time.perf_counter()
    proc_owner = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_owner), "-o", str(out_owner)],
        cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    acq_owner = wait_for_lock_acquisition(proc_owner, timeout=5.0)
    assert acq_owner, "Owner failed to acquire lock"
    print(f"  [+] Owner acquired lock (PID: {proc_owner.pid})")

    # Concurrently launch 4 queries
    num_queries = 4
    def worker_fn(idx):
        s = WORK_DIR / f"t1b_q_{idx}.sjm"
        o = WORK_DIR / f"t1b_q_{idx}.exe"
        val = 120 + idx
        make_source_file(s, val)
        t_start = time.perf_counter()
        p = subprocess.Popen(
            [str(SAJIMORA_EXE), "compile", str(s), "-o", str(o)],
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        p.communicate(timeout=45.0)
        dur = time.perf_counter() - t_start
        rc_exec = subprocess.run([str(o)]).returncode if o.exists() else -1
        return {"id": idx, "pid": p.pid, "rc": p.returncode, "dur": round(dur, 2), "exec_rc": rc_exec, "expected": val}

    with ThreadPoolExecutor(max_workers=num_queries) as executor:
        futures = [executor.submit(worker_fn, i) for i in range(1, num_queries + 1)]
        proc_owner.communicate(timeout=30.0)
        dur_owner = time.perf_counter() - t0_owner
        query_res = [f.result() for f in futures]

    rc_owner_exec = subprocess.run([str(out_owner)]).returncode if out_owner.exists() else -1
    print(f"  [+] Owner completed in {dur_owner:.2f}s with RC {proc_owner.returncode} (Exec RC: {rc_owner_exec})")
    for q in query_res:
        print(f"      Query {q['id']} (PID {q['pid']}): RC={q['rc']}, Exec={q['exec_rc']}, Expected={q['expected']} in {q['dur']}s")

    owner_safe = (proc_owner.returncode == 0 and rc_owner_exec == 110)
    all_queries_correct = all(q["rc"] == 0 and q["exec_rc"] == q["expected"] for q in query_res)
    print(f"  [+] Subtest 1B Status: Owner Protected={owner_safe}, All Queries Correct={all_queries_correct}")

    subtest_results["subtest_1b_heavy_load"] = {
        "owner_pid": proc_owner.pid,
        "owner_dur_s": round(dur_owner, 2),
        "owner_rc": proc_owner.returncode,
        "owner_exec_rc": rc_owner_exec,
        "owner_protected": owner_safe,
        "queries": query_res,
        "all_queries_correct": all_queries_correct
    }

    return subtest_results

# =========================================================================
# TEST 2: Genuine Crashed Owner Recovery (SIGKILL, taskkill, terminate)
# =========================================================================
def run_test_2_genuine_crash_recovery():
    print("\n" + "=" * 75)
    print("TEST 2: Genuine Crashed Owner Recovery Across Termination Vectors")
    print("=" * 75)

    methods = ["kill", "taskkill", "terminate"]
    results = []

    for idx, method in enumerate(methods, start=1):
        print(f"\n--- Subtest 2.{idx}: Abrupt Termination via '{method}' ---")
        ensure_clean_environment()

        src_victim = WORK_DIR / f"t2_victim_{method}.sjm"
        make_source_file(src_victim, 200 + idx)

        proc_victim = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src_victim)],
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )

        acq = wait_for_lock_acquisition(proc_victim, timeout=5.0)
        assert acq, "Victim failed to acquire lock"
        time.sleep(0.04)

        # Abruptly kill
        dead = kill_process_tree(proc_victim.pid, method=method)
        proc_victim.wait(timeout=5)
        assert dead, f"Process {proc_victim.pid} remained alive after {method}"
        print(f"  [+] Victim PID {proc_victim.pid} abruptly killed ({method}). OS Dead confirmed: {dead}")

        # Launch waiting recovery build
        src_recov = WORK_DIR / f"t2_recov_{method}.sjm"
        out_recov = WORK_DIR / f"t2_recov_{method}.exe"
        expected_val = 210 + idx
        make_source_file(src_recov, expected_val)

        t_rec_start = time.perf_counter()
        proc_recov = subprocess.Popen(
            [str(SAJIMORA_EXE), "compile", str(src_recov), "-o", str(out_recov)],
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        proc_recov.communicate(timeout=30.0)
        dur_rec = time.perf_counter() - t_rec_start

        rc_exec = subprocess.run([str(out_recov)]).returncode if out_recov.exists() else -1
        recovered = (proc_recov.returncode == 0 and rc_exec == expected_val)
        print(f"  [+] Recovery Result: Recovered={recovered} in {dur_rec:.2f}s (RC: {proc_recov.returncode}, Exec: {rc_exec})")

        results.append({
            "method": method,
            "victim_pid": proc_victim.pid,
            "victim_dead": dead,
            "recov_pid": proc_recov.pid,
            "recov_dur_s": round(dur_rec, 2),
            "recov_rc": proc_recov.returncode,
            "exec_rc": rc_exec,
            "expected_rc": expected_val,
            "recovered": recovered
        })

    return results

# =========================================================================
# TEST 3: Simultaneous Recovery Race (2, 3, 4 Competing Processes)
# =========================================================================
def run_test_3_simultaneous_recovery_race():
    print("\n" + "=" * 75)
    print("TEST 3: Simultaneous Recovery Race (2, 3, 4 Competing Processes)")
    print("=" * 75)

    concurrency_levels = [2, 3, 4]
    level_results = {}

    for num_competitors in concurrency_levels:
        print(f"\n--- Subtest 3 ({num_competitors} Processes Racing on Stale Lock) ---")
        ensure_clean_environment()

        # Crash owner
        src_victim = WORK_DIR / f"t3_victim_n{num_competitors}.sjm"
        make_source_file(src_victim, 300)
        proc_victim = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src_victim)],
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        acq = wait_for_lock_acquisition(proc_victim, timeout=5.0)
        assert acq, "Victim failed to acquire lock"
        time.sleep(0.04)
        kill_process_tree(proc_victim.pid, method="kill")
        proc_victim.wait(timeout=5)
        print(f"  [+] Victim PID {proc_victim.pid} killed mid-compile. Stale lock active.")

        # Concurrently launch N competing processes
        def competitor_fn(idx):
            s = WORK_DIR / f"t3_comp_n{num_competitors}_w{idx}.sjm"
            o = WORK_DIR / f"t3_comp_n{num_competitors}_w{idx}.exe"
            val = 3100 + (num_competitors * 10) + idx
            make_source_file(s, val)
            t_start = time.perf_counter()
            p = subprocess.Popen(
                [str(SAJIMORA_EXE), "compile", str(s), "-o", str(o)],
                cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            p.communicate(timeout=45.0)
            dur = time.perf_counter() - t_start
            rc_exec = subprocess.run([str(o)]).returncode if o.exists() else -1
            return {"worker_id": idx, "pid": p.pid, "rc": p.returncode, "dur": round(dur, 2), "exec_rc": rc_exec, "expected": val}

        t_race_start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=num_competitors) as executor:
            futures = [executor.submit(competitor_fn, i) for i in range(1, num_competitors + 1)]
            comp_results = [f.result() for f in futures]
        total_race_time = time.perf_counter() - t_race_start

        for r in sorted(comp_results, key=lambda x: x["dur"]):
            print(f"      Worker {r['worker_id']} (PID {r['pid']}): Finished in {r['dur']}s (RC: {r['rc']}, Exec: {r['exec_rc']}, Expected: {r['expected']})")

        success_count = sum(1 for r in comp_results if r["rc"] == 0 and r["exec_rc"] == r["expected"])
        split_brain_detected = any(r["rc"] == 0 and r["exec_rc"] != r["expected"] for r in comp_results)
        print(f"  [+] Race Results (N={num_competitors}): Successes={success_count}/{num_competitors}, SplitBrain={split_brain_detected} in {total_race_time:.2f}s")

        level_results[f"n_{num_competitors}"] = {
            "num_competitors": num_competitors,
            "total_time_s": round(total_race_time, 2),
            "success_count": success_count,
            "split_brain_detected": split_brain_detected,
            "workers": comp_results
        }

    return level_results

# =========================================================================
# TEST 4: Repeated Crash-Recovery-Contention Stress Cycles
# =========================================================================
def run_test_4_repeated_stress_cycles(cycles=5):
    print("\n" + "=" * 75)
    print(f"TEST 4: Repeated Crash-Recovery-Contention Stress ({cycles} Cycles)")
    print("=" * 75)
    ensure_clean_environment()

    cycle_records = []
    t_stress_start = time.perf_counter()

    for c in range(1, cycles + 1):
        print(f"\n--- Cycle {c}/{cycles}: Crash -> Contention -> Verify ---")

        # 1. Kill victim
        src_victim = WORK_DIR / f"t4_victim_c{c}.sjm"
        make_source_file(src_victim, 400 + c)
        proc_victim = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src_victim)],
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        acq = wait_for_lock_acquisition(proc_victim, timeout=5.0)
        assert acq, f"Cycle {c}: Failed to acquire lock"
        time.sleep(0.04)
        kill_process_tree(proc_victim.pid, method="kill")
        proc_victim.wait(timeout=5)
        print(f"  [Cycle {c}] Victim PID {proc_victim.pid} killed.")

        # 2. Concurrently launch 2 racers
        def racer_fn(idx):
            s = WORK_DIR / f"t4_racer_c{c}_w{idx}.sjm"
            o = WORK_DIR / f"t4_racer_c{c}_w{idx}.exe"
            val = 4000 + (c * 10) + idx
            make_source_file(s, val)
            t_start = time.perf_counter()
            p = subprocess.Popen(
                [str(SAJIMORA_EXE), "compile", str(s), "-o", str(o)],
                cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            p.communicate(timeout=35.0)
            dur = time.perf_counter() - t_start
            rc_exec = subprocess.run([str(o)]).returncode if o.exists() else -1
            return {"racer_id": idx, "pid": p.pid, "rc": p.returncode, "dur": round(dur, 2), "exec_rc": rc_exec, "expected": val}

        t_c_start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(racer_fn, i) for i in [1, 2]]
            racer_results = [f.result() for f in futures]
        c_dur = time.perf_counter() - t_c_start

        c_success = sum(1 for r in racer_results if r["rc"] == 0 and r["exec_rc"] == r["expected"])
        print(f"  [Cycle {c}] Results: {c_success}/2 succeeded in {c_dur:.2f}s")
        for r in racer_results:
            print(f"      Racer {r['racer_id']}: RC={r['rc']}, Exec={r['exec_rc']}, Expected={r['expected']}")

        cycle_records.append({
            "cycle": c,
            "victim_pid": proc_victim.pid,
            "dur_s": round(c_dur, 2),
            "success_count": c_success,
            "racers": racer_results
        })

    total_stress_time = time.perf_counter() - t_stress_start
    return {
        "cycles": cycles,
        "total_time_s": round(total_stress_time, 2),
        "cycle_records": cycle_records
    }

# =========================================================================
# TEST 5: Recovery Operability Across Varied Termination Stages
# =========================================================================
def run_test_5_varied_stage_termination():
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
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        acq = wait_for_lock_acquisition(proc_victim, timeout=5.0)
        assert acq, "Victim failed to acquire lock"
        time.sleep(delay)

        kill_process_tree(proc_victim.pid, method="kill")
        proc_victim.wait(timeout=5)
        print(f"  [+] Victim PID {proc_victim.pid} killed at {delay*1000:.0f}ms delay.")

        # Test recovery
        src_recov = WORK_DIR / f"t5_recov_d{idx}.sjm"
        out_recov = WORK_DIR / f"t5_recov_d{idx}.exe"
        expected_val = 550 + idx
        make_source_file(src_recov, expected_val)

        t_start = time.perf_counter()
        proc_recov = subprocess.Popen(
            [str(SAJIMORA_EXE), "compile", str(src_recov), "-o", str(out_recov)],
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        proc_recov.communicate(timeout=30.0)
        dur = time.perf_counter() - t_start

        rc_exec = subprocess.run([str(out_recov)]).returncode if out_recov.exists() else -1
        recovered = (proc_recov.returncode == 0 and rc_exec == expected_val)
        print(f"  [+] Stage {idx} recovery: Recovered={recovered} in {dur:.2f}s (RC: {proc_recov.returncode}, Exec: {rc_exec})")

        results.append({
            "delay_ms": delay * 1000,
            "victim_pid": proc_victim.pid,
            "recov_pid": proc_recov.pid,
            "recov_dur_s": round(dur, 2),
            "recov_rc": proc_recov.returncode,
            "exec_rc": rc_exec,
            "recovered": recovered
        })

    return results

# =========================================================================
# Main Entry Point
# =========================================================================
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycles", type=int, default=5)
    args = parser.parse_args()

    sha256 = get_binary_sha256(SAJIMORA_EXE)
    print("=" * 75)
    print("SAJIMORA P1.2.1 ADVERSARIAL RECOVERY TEST SUITE")
    print(f"Target Binary:   {SAJIMORA_EXE}")
    print(f"Binary SHA256:   {sha256}")
    print(f"Workspace:       {QA_DIR}")
    print(f"Timestamp:       {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
    print("=" * 75)

    suite_results = {}
    t0_suite = time.perf_counter()

    try:
        suite_results["test_1_active_owner"] = run_test_1_active_owner_protection()
        suite_results["test_2_crash_recovery"] = run_test_2_genuine_crash_recovery()
        suite_results["test_3_recovery_race"] = run_test_3_simultaneous_recovery_race()
        suite_results["test_4_stress_cycles"] = run_test_4_repeated_stress_cycles(cycles=args.cycles)
        suite_results["test_5_stage_termination"] = run_test_5_varied_stage_termination()
    finally:
        reset_pipeline_lock()

    total_time = time.perf_counter() - t0_suite
    print("\n" + "=" * 75)
    print(f"SUITE FINISHED in {total_time:.2f}s")
    print("=" * 75)

    report_payload = {
        "suite": "Sajimora P1.2.1 Adversarial Recovery Test Suite",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "target_binary": str(SAJIMORA_EXE),
        "target_binary_sha256": sha256,
        "total_duration_s": round(total_time, 2),
        "results": suite_results
    }

    REPORT_JSON.write_text(json.dumps(report_payload, indent=2), encoding="utf-8")
    print(f"[+] Output JSON saved to: {REPORT_JSON}")

if __name__ == "__main__":
    main()
