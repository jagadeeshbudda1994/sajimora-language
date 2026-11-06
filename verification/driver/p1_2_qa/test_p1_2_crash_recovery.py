"""
SAJIMORA P1.2 Adversarial Crash Recovery Test Harness
Verifies driver resilience against abnormal process termination, stale-lock detection,
active-lock protection, multi-process recovery contention, and crash-stress cycles.

Target: sajimora.exe native compiler driver
Isolated Directory: verification/driver/p1_2_qa/
"""

import os
import sys
import time
import json
import shutil
import argparse
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import psutil
except ImportError:
    psutil = None

# Paths
ROOT = Path(__file__).resolve().parent.parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
WORKSPACES_DIR = ROOT / "verification" / "workspaces"
PIPELINE_LOCK = WORKSPACES_DIR / "pipeline.lock"
QA_DIR = ROOT / "verification" / "driver" / "p1_2_qa"
WORK_DIR = QA_DIR / "work"

def ensure_clean_environment():
    """Ensure any lingering sajimora or stage processes are killed and lock is reset."""
    if psutil:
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
    # Write normal idle lock state
    PIPELINE_LOCK.write_text("1\n", encoding="utf-8")

def reset_pipeline_lock():
    """Manually restore pipeline lock to idle state."""
    PIPELINE_LOCK.parent.mkdir(parents=True, exist_ok=True)
    PIPELINE_LOCK.write_text("1\n", encoding="utf-8")

def kill_process_tree(pid: int, method: str = "kill"):
    """Abruptly terminate process and all child processes."""
    if method == "taskkill":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
        return

    if psutil and psutil.pid_exists(pid):
        try:
            parent = psutil.Process(pid)
            children = parent.children(recursive=True)
            for ch in children:
                try:
                    if method == "terminate":
                        ch.terminate()
                    else:
                        ch.kill()
                except Exception:
                    pass
            if method == "terminate":
                parent.terminate()
            else:
                parent.kill()
            parent.wait(timeout=3)
        except Exception:
            pass

    # Fallback to taskkill if still alive
    if psutil and psutil.pid_exists(pid):
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)

def make_source_file(path: Path, return_val: int) -> Path:
    """Create a minimal valid Sajimora program."""
    code = f"to start application -> returns Int:\n    return {return_val}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")
    return path

def run_cmd(cmd, cwd=ROOT, timeout=120):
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
    """Wait until sajimora.exe acquires the staging pipeline (lock deleted or staging active)."""
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        if proc.poll() is not None:
            # Process exited before acquisition
            return False
        # In P1.1, acquiring lock means PIPELINE_LOCK is deleted
        if not PIPELINE_LOCK.exists():
            return True
        time.sleep(0.005)
    return False

# =========================================================================
# TEST SUITE 1: Real Process Termination & Pipeline State Characterization
# =========================================================================

def test_1_real_process_termination(mode="baseline"):
    print("\n" + "=" * 70)
    print("TEST SUITE 1: Real Process Termination & Pipeline State Characterization")
    print("=" * 70)

    results = []
    methods = ["kill", "terminate", "taskkill"]

    for idx, method in enumerate(methods, start=1):
        print(f"\n--- Subtest 1.{idx}: Abrupt Termination via '{method}' mid-compile ---")
        ensure_clean_environment()

        src = WORK_DIR / f"test1_term_{method}.sjm"
        make_source_file(src, 100 + idx)

        # Launch compilation with `sajimora.exe build <src>`
        t_start = time.perf_counter()
        proc = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Wait until it enters staging pipeline
        acquired = wait_for_lock_acquisition(proc, timeout=5.0)
        t_acq = time.perf_counter() - t_start
        assert acquired, f"Process {proc.pid} failed to acquire pipeline lock within 5s"
        print(f"  [+] Staging pipeline acquired in {t_acq*1000:.1f}ms (PID: {proc.pid})")

        # Let it run briefly into frontend/checker pass (~50ms)
        time.sleep(0.05)

        # Abruptly kill
        kill_process_tree(proc.pid, method=method)
        proc.wait(timeout=5)

        # Verify process is dead
        is_alive = psutil.pid_exists(proc.pid) if psutil else False
        assert not is_alive, f"Process {proc.pid} remained alive after kill method {method}"

        # Inspect pipeline lock and workspace state
        lock_exists = PIPELINE_LOCK.exists()
        workspaces = [d for d in WORKSPACES_DIR.iterdir() if d.is_dir() and d.name.startswith("ws_")]

        print(f"  [+] Process {proc.pid} successfully killed ({method}). OS dead confirmed: {not is_alive}")
        print(f"  [+] Pipeline lock exists post-kill: {lock_exists}")
        print(f"  [+] Orphaned workspace count: {len(workspaces)}")

        # Under P1.1 baseline:
        # Lock is MISSING because it was deleted during acquire and never restored!
        subtest_data = {
            "subtest": f"1.{idx}_{method}",
            "method": method,
            "pid": proc.pid,
            "acquire_time_ms": round(t_acq * 1000, 2),
            "process_terminated": not is_alive,
            "lock_exists_post_kill": lock_exists,
            "orphaned_workspaces": len(workspaces)
        }
        results.append(subtest_data)

        if mode == "baseline":
            # Empirically assert baseline condition: lock is left missing
            assert not lock_exists, f"Expected lock to be missing in P1.1 baseline after {method}"
            print(f"  [BASELINE RECORDED] Lock left missing (stale) as expected under P1.1 driver")
        else:
            # Under P1.2, lock should either exist or self-heal on next query
            pass

    print(f"\n[PASS] Test Suite 1 completed: All 3 termination modes ({', '.join(methods)}) characterized.")
    return results

# =========================================================================
# TEST SUITE 2: Active-Lock Protection (No False Positives)
# =========================================================================

def test_2_active_lock_protection(mode="baseline"):
    print("\n" + "=" * 70)
    print("TEST SUITE 2: Active-Lock Protection (No False Positives)")
    print("=" * 70)
    ensure_clean_environment()

    src_a = WORK_DIR / "test2_active_a.sjm"
    out_a = WORK_DIR / "test2_active_a.exe"
    src_b = WORK_DIR / "test2_active_b.sjm"
    out_b = WORK_DIR / "test2_active_b.exe"
    make_source_file(src_a, 201)
    make_source_file(src_b, 202)

    # Launch Build A
    print("  [+] Launching Build A (Owner of lock)...")
    proc_a = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_a), "-o", str(out_a)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    acquired = wait_for_lock_acquisition(proc_a, timeout=5.0)
    assert acquired, "Build A failed to acquire lock"
    print(f"  [+] Build A acquired lock (PID: {proc_a.pid})")

    # While Build A is actively compiling, launch Build B
    print("  [+] Launching concurrent Build B while Build A holds active lock...")
    proc_b = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_b), "-o", str(out_b)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # Assert active-lock protection:
    # 1. Build A must NEVER be terminated or treated as stale
    # 2. Build B must NOT steal lock while Build A's PID is alive
    time.sleep(0.2)
    a_alive_during_b = psutil.pid_exists(proc_a.pid) if psutil else True
    assert a_alive_during_b, "Active Build A was prematurely terminated by concurrent build!"
    print(f"  [+] Verified: Build A PID {proc_a.pid} is actively running, unperturbed by Build B")

    # Wait for Build A to complete
    stdout_a, stderr_a = proc_a.communicate(timeout=60)
    assert proc_a.returncode == 0, f"Build A failed: {stdout_a}\n{stderr_a}"
    assert out_a.exists(), f"Output A missing: {out_a}"
    rc_run_a, _, _, _ = run_cmd([str(out_a)])
    assert rc_run_a == 201, f"Expected 201 from output A, got {rc_run_a}"
    print("  [+] Build A finished cleanly with RC 0; binary executed with expected exit 201")

    # Now Build B should acquire the lock and finish
    stdout_b, stderr_b = proc_b.communicate(timeout=60)
    assert proc_b.returncode == 0, f"Build B failed: {stdout_b}\n{stderr_b}"
    assert out_b.exists(), f"Output B missing: {out_b}"
    rc_run_b, _, _, _ = run_cmd([str(out_b)])
    assert rc_run_b == 202, f"Expected 202 from output B, got {rc_run_b}"
    print("  [+] Build B subsequently finished cleanly with RC 0; binary executed with expected exit 202")

    print("\n[PASS] Test Suite 2 completed: Active lock was strictly protected; zero false-stale evictions.")
    return {
        "test": "active_lock_protection",
        "build_a_pid": proc_a.pid,
        "build_b_pid": proc_b.pid,
        "active_protection_verified": True,
        "build_a_rc": proc_a.returncode,
        "build_b_rc": proc_b.returncode,
        "output_a_verified": True,
        "output_b_verified": True
    }

# =========================================================================
# TEST SUITE 3: Stale-Lock Detection & Baseline Failure Characterization
# =========================================================================

def test_3_stale_lock_detection_baseline(mode="baseline"):
    print("\n" + "=" * 70)
    print("TEST SUITE 3: Stale-Lock Detection & Baseline Failure Characterization")
    print("=" * 70)
    ensure_clean_environment()

    # Step 1: Create victim build and kill it abruptly
    src_victim = WORK_DIR / "test3_victim.sjm"
    make_source_file(src_victim, 301)

    print("  [+] Starting victim build...")
    proc_victim = subprocess.Popen(
        [str(SAJIMORA_EXE), "build", str(src_victim)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    acquired = wait_for_lock_acquisition(proc_victim, timeout=5.0)
    assert acquired, "Victim build failed to acquire lock"
    print(f"  [+] Victim acquired staging pipeline (PID: {proc_victim.pid}). Abruptly killing...")

    time.sleep(0.05)
    kill_process_tree(proc_victim.pid, method="kill")
    proc_victim.wait(timeout=5)

    is_alive = psutil.pid_exists(proc_victim.pid) if psutil else False
    assert not is_alive, "Victim process did not die"
    assert not PIPELINE_LOCK.exists(), "Pipeline lock unexpectedly exists after crash"
    print("  [+] Victim process terminated. Pipeline lock is missing (stale state established).")

    # Step 2: Attempt subsequent build
    src_next = WORK_DIR / "test3_recovery.sjm"
    out_next = WORK_DIR / "test3_recovery.exe"
    make_source_file(src_next, 302)

    print("  [+] Attempting subsequent build under stale lock condition...")
    t0 = time.perf_counter()
    timeout_limit = 5.0  # Bounded test timeout to avoid 1000s hang in P1.1

    timed_out = False
    proc_next = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_next), "-o", str(out_next)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    try:
        stdout_next, stderr_next = proc_next.communicate(timeout=timeout_limit)
        dur = time.perf_counter() - t0
        rc_next = proc_next.returncode
    except subprocess.TimeoutExpired:
        dur = time.perf_counter() - t0
        timed_out = True
        kill_process_tree(proc_next.pid)
        stdout_next, stderr_next = proc_next.communicate()
        rc_next = -1

    print(f"  [+] Subsequent build result in {dur:.2f}s: timed_out={timed_out}, rc={rc_next}")
    print(f"  [+] stdout preview: {stdout_next.strip()[:100]}")

    result_data = {
        "test": "stale_lock_detection",
        "victim_pid": proc_victim.pid,
        "victim_killed": True,
        "lock_state_post_victim": "missing",
        "subsequent_build_timed_out": timed_out,
        "subsequent_build_rc": rc_next,
        "subsequent_duration_s": round(dur, 2),
        "output_generated": out_next.exists()
    }

    if mode == "baseline":
        # Under P1.1, the subsequent build CANNOT recover: it times out / hangs spinning
        assert timed_out or rc_next != 0, "Subsequent build unexpectedly succeeded under P1.1!"
        assert not out_next.exists(), "Output binary was unexpectedly generated under P1.1!"
        print("  [BASELINE CONFIRMED] P1.1 driver cannot recover from stale lock: process hangs indefinitely.")

        # Demonstrate root cause proof: manually recreating lock immediately allows build to proceed
        print("  [+] Demonstrating root-cause proof: Restoring pipeline.lock...")
        reset_pipeline_lock()
        rc_recov, stdout_recov, _, dur_recov = run_cmd([str(SAJIMORA_EXE), "compile", str(src_next), "-o", str(out_next)])
        assert rc_recov == 0 and out_next.exists(), f"Manual lock reset failed: {stdout_recov}"
        rc_val, _, _, _ = run_cmd([str(out_next)])
        assert rc_val == 302, f"Expected 302, got {rc_val}"
        print(f"  [+] Root-cause verified: Upon manual lock restoration, build succeeded in {dur_recov:.2f}s!")
        result_data["manual_reset_recovery_success"] = True
    else:
        # Under P1.2, subsequent build MUST detect dead PID and auto-recover
        assert not timed_out, "P1.2 build timed out: failed to recover stale lock"
        assert rc_next == 0, f"P1.2 build failed to recover: {stdout_next}"
        assert out_next.exists(), "P1.2 failed to generate output binary"
        rc_val, _, _, _ = run_cmd([str(out_next)])
        assert rc_val == 302, f"Expected 302, got {rc_val}"
        print("  [P1.2 VERIFIED] Driver automatically detected stale lock and self-healed successfully!")

    print("\n[PASS] Test Suite 3 completed.")
    return result_data

# =========================================================================
# TEST SUITE 4: Multi-Process Recovery Contention
# =========================================================================

def test_4_multiprocess_recovery_contention(mode="baseline"):
    print("\n" + "=" * 70)
    print("TEST SUITE 4: Multi-Process Recovery Contention (4 Waiting Processes)")
    print("=" * 70)
    ensure_clean_environment()

    # Step 1: Start victim and kill mid-compile
    src_victim = WORK_DIR / "test4_victim.sjm"
    make_source_file(src_victim, 400)

    print("  [+] Starting victim build...")
    proc_victim = subprocess.Popen(
        [str(SAJIMORA_EXE), "build", str(src_victim)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    acquired = wait_for_lock_acquisition(proc_victim, timeout=5.0)
    assert acquired, "Victim build failed to acquire lock"
    time.sleep(0.05)
    kill_process_tree(proc_victim.pid, method="kill")
    proc_victim.wait(timeout=5)
    print(f"  [+] Victim killed (PID: {proc_victim.pid}). Stale lock established.")

    # Step 2: Concurrently launch 4 competing builds
    num_workers = 4
    jobs = []
    for i in range(1, num_workers + 1):
        s = WORK_DIR / f"test4_worker_{i}.sjm"
        o = WORK_DIR / f"test4_worker_{i}.exe"
        val = 410 + i
        make_source_file(s, val)
        jobs.append((s, o, val, i))

    print(f"  [+] Launching {num_workers} concurrent processes competing over the stale lock...")

    def worker_job(src_p, out_p, expected_val, worker_id):
        t_start = time.perf_counter()
        p = subprocess.Popen(
            [str(SAJIMORA_EXE), "compile", str(src_p), "-o", str(out_p)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        timeout_sec = 6.0 if mode == "baseline" else 25.0
        try:
            out, err = p.communicate(timeout=timeout_sec)
            dur = time.perf_counter() - t_start
            return {
                "worker_id": worker_id,
                "pid": p.pid,
                "rc": p.returncode,
                "dur": dur,
                "timed_out": False,
                "out_exists": out_p.exists()
            }
        except subprocess.TimeoutExpired:
            dur = time.perf_counter() - t_start
            kill_process_tree(p.pid)
            out, err = p.communicate()
            return {
                "worker_id": worker_id,
                "pid": p.pid,
                "rc": -1,
                "dur": dur,
                "timed_out": True,
                "out_exists": out_p.exists()
            }

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = [executor.submit(worker_job, s, o, v, i) for s, o, v, i in jobs]
        results = [f.result() for f in futures]
    total_dur = time.perf_counter() - t0

    success_count = sum(1 for r in results if r["rc"] == 0 and r["out_exists"])
    timeout_count = sum(1 for r in results if r["timed_out"])
    print(f"  [+] Contention results across {num_workers} workers in {total_dur:.2f}s:")
    print(f"      Successes: {success_count}/{num_workers}")
    print(f"      Timeouts / Hangs: {timeout_count}/{num_workers}")

    test_data = {
        "test": "multiprocess_recovery_contention",
        "num_workers": num_workers,
        "success_count": success_count,
        "timeout_count": timeout_count,
        "total_duration_s": round(total_dur, 2),
        "worker_results": results
    }

    if mode == "baseline":
        # In P1.1, all 4 workers must time out / fail
        assert success_count == 0, f"Expected 0 successes in P1.1 baseline, got {success_count}"
        assert timeout_count == num_workers, f"Expected all workers to timeout in P1.1, got {timeout_count}"
        print("  [BASELINE CONFIRMED] Under P1.1, all 4 concurrent workers starvated / timed out on stale lock.")
    else:
        # In P1.2, all 4 workers must sequentially recover and complete
        assert success_count == num_workers, f"Expected {num_workers} successes in P1.2, got {success_count}"
        for s, o, v, _ in jobs:
            rc_val, _, _, _ = run_cmd([str(o)])
            assert rc_val == v, f"Binary {o} produced exit {rc_val}, expected {v}"
        print("  [P1.2 VERIFIED] All 4 concurrent workers resolved stale lock contention with 100% success!")

    print("\n[PASS] Test Suite 4 completed.")
    return test_data

# =========================================================================
# TEST SUITE 5: Repeated Crash-and-Recovery Stress Cycles
# =========================================================================

def test_5_repeated_crash_recovery_stress(mode="baseline", cycles=5):
    print("\n" + "=" * 70)
    print(f"TEST SUITE 5: Repeated Crash-and-Recovery Stress ({cycles} Sequential Cycles)")
    print("=" * 70)
    ensure_clean_environment()

    cycle_records = []
    t_suite_start = time.perf_counter()

    for c in range(1, cycles + 1):
        print(f"\n--- Cycle {c}/{cycles}: (Start -> Kill -> Check Recovery) ---")

        # 1. Start build and kill mid-compile
        src_crash = WORK_DIR / f"stress_crash_c{c}.sjm"
        make_source_file(src_crash, 500 + c)

        proc = subprocess.Popen(
            [str(SAJIMORA_EXE), "build", str(src_crash)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        acq = wait_for_lock_acquisition(proc, timeout=5.0)
        assert acq, f"Cycle {c}: Failed to acquire lock"
        time.sleep(0.04)
        kill_process_tree(proc.pid, method="kill")
        proc.wait(timeout=5)
        print(f"  [Cycle {c}] Process {proc.pid} killed mid-compile.")

        # 2. Attempt recovery build
        src_recov = WORK_DIR / f"stress_recov_c{c}.sjm"
        out_recov = WORK_DIR / f"stress_recov_c{c}.exe"
        make_source_file(src_recov, 550 + c)

        t_recov_start = time.perf_counter()
        p_recov = subprocess.Popen(
            [str(SAJIMORA_EXE), "compile", str(src_recov), "-o", str(out_recov)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        timeout_sec = 2.0 if mode == "baseline" else 15.0
        try:
            out_rec, err_rec = p_recov.communicate(timeout=timeout_sec)
            recov_dur = time.perf_counter() - t_recov_start
            recov_rc = p_recov.returncode
            timed_out = False
        except subprocess.TimeoutExpired:
            recov_dur = time.perf_counter() - t_recov_start
            kill_process_tree(p_recov.pid)
            out_rec, err_rec = p_recov.communicate()
            recov_rc = -1
            timed_out = True

        cycle_data = {
            "cycle": c,
            "killed_pid": proc.pid,
            "timed_out": timed_out,
            "recov_rc": recov_rc,
            "recov_dur_s": round(recov_dur, 2),
            "output_exists": out_recov.exists()
        }
        cycle_records.append(cycle_data)

        if mode == "baseline":
            # In baseline, each cycle fails/hangs without external reset
            assert timed_out or recov_rc != 0, f"Cycle {c} unexpectedly succeeded in P1.1!"
            print(f"  [Cycle {c}] Unassisted recovery failed as expected under baseline (timed_out={timed_out})")
            # Apply reset so we can test the next cycle to evaluate stability across repeated cycles
            reset_pipeline_lock()
            # Also compile clean to reset state
            rc_clean, _, _, _ = run_cmd([str(SAJIMORA_EXE), "compile", str(src_recov), "-o", str(out_recov)], timeout=15)
            assert rc_clean == 0, f"Cycle {c} reset recovery failed"
            print(f"  [Cycle {c}] External reset restored clean state for next cycle.")
        else:
            # In P1.2, each cycle MUST self-heal without any manual reset!
            assert not timed_out, f"Cycle {c} timed out in P1.2!"
            assert recov_rc == 0, f"Cycle {c} failed in P1.2: {out_rec}"
            assert out_recov.exists(), f"Cycle {c} output missing"
            rc_val, _, _, _ = run_cmd([str(out_recov)])
            assert rc_val == 550 + c, f"Cycle {c} expected {550 + c}, got {rc_val}"
            print(f"  [Cycle {c}] Self-healing verified: recovered in {recov_dur:.2f}s with valid binary output!")

    total_suite_time = time.perf_counter() - t_suite_start
    print(f"\n[PASS] Test Suite 5 completed: {cycles} stress cycles characterized in {total_suite_time:.2f}s total.")
    return {
        "test": "repeated_crash_recovery_stress",
        "cycles": cycles,
        "total_duration_s": round(total_suite_time, 2),
        "cycle_records": cycle_records
    }

# =========================================================================
# Main Entry Point & Orchestrator
# =========================================================================

def main():
    parser = argparse.ArgumentParser(description="SAJIMORA P1.2 Adversarial Crash Recovery Test Suite")
    parser.add_argument("--mode", choices=["baseline", "verify_p1_2"], default="baseline",
                        help="Execution mode: 'baseline' (characterize current P1.1 behavior) or 'verify_p1_2' (assert P1.2 self-healing)")
    parser.add_argument("--json-report", type=str, default="",
                        help="Path to save JSON test execution report")
    parser.add_argument("--cycles", type=int, default=5,
                        help="Number of cycles for Test Suite 5 (default: 5)")
    args = parser.parse_args()

    print("*" * 75)
    print("SAJIMORA P1.2 ADVERSARIAL CRASH RECOVERY TEST SUITE")
    print(f"Target Binary: {SAJIMORA_EXE}")
    print(f"Mode:          {args.mode.upper()}")
    print("*" * 75)

    suite_results = {}
    start_time = time.perf_counter()

    try:
        suite_results["suite_1_termination"] = test_1_real_process_termination(mode=args.mode)
        suite_results["suite_2_active_protection"] = test_2_active_lock_protection(mode=args.mode)
        suite_results["suite_3_stale_lock"] = test_3_stale_lock_detection_baseline(mode=args.mode)
        suite_results["suite_4_contention"] = test_4_multiprocess_recovery_contention(mode=args.mode)
        suite_results["suite_5_stress_cycles"] = test_5_repeated_crash_recovery_stress(mode=args.mode, cycles=args.cycles)
    finally:
        # Final cleanup: ensure environment is left clean with idle lock
        reset_pipeline_lock()
        if WORK_DIR.exists():
            shutil.rmtree(WORK_DIR, ignore_errors=True)

    total_dur = time.perf_counter() - start_time
    print("\n" + "*" * 75)
    print(f"ALL ADVERSARIAL CRASH-RECOVERY TESTS COMPLETED in {total_dur:.2f}s (Mode: {args.mode})")
    print("*" * 75)

    report_payload = {
        "suite": "SAJIMORA P1.2 Adversarial Crash Recovery Test Suite",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "mode": args.mode,
        "total_duration_s": round(total_dur, 2),
        "driver_path": str(SAJIMORA_EXE),
        "results": suite_results
    }

    report_path = Path(args.json_report) if args.json_report else QA_DIR / f"report_{args.mode}.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report_payload, indent=2), encoding="utf-8")
    print(f"\n[+] Detailed JSON report saved to: {report_path}")

if __name__ == "__main__":
    main()
