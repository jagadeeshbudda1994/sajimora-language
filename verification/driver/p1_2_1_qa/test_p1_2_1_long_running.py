"""
SAJIMORA P1.2.1 Long-Running Process Test Harness
Worker 2: Verification of Stage-Marker Staleness and False-Eviction Dynamics

Target: E:\\sajimora\\sajimora.exe
Test Cases:
  - Case A: 5 seconds unchanged stage hold
  - Case B: 15 seconds unchanged stage hold
  - Case C: 30 seconds unchanged stage hold
  - Case D: Realistic long-running compilation (>10s in frontend.exe)
"""

import os
import sys
import time
import json
import shutil
import hashlib
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional

# Force unbuffered output
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

try:
    import psutil
except ImportError:
    psutil = None

# Paths
ROOT = Path(__file__).resolve().parent.parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
QA_DIR = ROOT / "verification" / "driver" / "p1_2_1_qa"
WORK_DIR = QA_DIR / "work"
WORKSPACES_DIR = ROOT / "verification" / "workspaces"
LOCK_FILE = WORKSPACES_DIR / "pipeline.lock"
ACTIVE_FILE = WORKSPACES_DIR / "pipeline.active"

# Shared staging paths
STAGING_FE_INPUT = ROOT / "verification" / "frontend" / "work" / "input.sjm"
STAGING_FE_DIAG = ROOT / "verification" / "frontend" / "work" / "diag.txt"
STAGING_CK_DIAG = ROOT / "verification" / "frontend" / "work" / "type_diag.txt"
STAGING_NT_OUT = ROOT / "verification" / "pure_backend" / "work" / "native.exe"

def read_active_marker() -> Optional[str]:
    """Read pipeline.active cleanly handling null bytes and trailing whitespace."""
    if not ACTIVE_FILE.exists():
        return None
    try:
        raw = ACTIVE_FILE.read_bytes().decode("utf-8", errors="ignore")
        cleaned = raw.replace("\x00", "").strip()
        if not cleaned:
            return None
        return cleaned.split()[0]
    except Exception:
        return None

def sha256_file(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None

def clean_environment():
    """Ensure no lingering compiler processes are running and pipeline lock is in idle state."""
    subprocess.run(["taskkill", "/F", "/IM", "sajimora.exe", "/IM", "frontend.exe", "/IM", "checker.exe", "/IM", "c7_lower.exe", "/IM", "c7_native.exe"], capture_output=True)
    time.sleep(0.15)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    WORKSPACES_DIR.mkdir(parents=True, exist_ok=True)
    
    # Restore idle lock state
    if ACTIVE_FILE.exists():
        try:
            ACTIVE_FILE.unlink(missing_ok=True)
        except Exception:
            pass
    LOCK_FILE.write_text("1\n", encoding="utf-8")
    time.sleep(0.05)

def make_source_file(path: Path, ret_val: int) -> Path:
    code = f"to start application -> returns Int:\n    return {ret_val}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")
    return path

def run_executable(path: Path, timeout: float = 10.0) -> int:
    try:
        proc = subprocess.run([str(path)], capture_output=True, timeout=timeout)
        return proc.returncode
    except Exception as e:
        return -999

def run_case_held_stage(case_name: str, hold_seconds: float) -> Dict[str, Any]:
    """
    Test Cases A, B, C:
    Launch Build A, wait for stage 2 (frontend.exe), suspend stage process for hold_seconds,
    launch Build B and Build C during hold, observe eviction and staging corruption,
    resume Build A, and record metrics.
    """
    print(f"\n=======================================================")
    print(f"Executing {case_name}: Stage Hold = {hold_seconds:.1f}s")
    print(f"=======================================================")
    clean_environment()

    src_a = WORK_DIR / f"{case_name}_a.sjm"
    out_a = WORK_DIR / f"{case_name}_a.exe"
    src_b = WORK_DIR / f"{case_name}_b.sjm"
    out_b = WORK_DIR / f"{case_name}_b.exe"
    src_c = WORK_DIR / f"{case_name}_c.sjm"
    out_c = WORK_DIR / f"{case_name}_c.exe"

    val_a = 100 + int(hold_seconds)
    val_b = 200 + int(hold_seconds)
    val_c = 300 + int(hold_seconds)

    make_source_file(src_a, val_a)
    make_source_file(src_b, val_b)
    make_source_file(src_c, val_c)

    # 1. Start Build A
    t_start_a = time.perf_counter()
    proc_a = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_a), "-o", str(out_a)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    pid_a = proc_a.pid

    # Wait for Build A to acquire lock and enter stage 2 (frontend)
    t_acq = None
    child_stage_proc = None
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 8.0:
        if proc_a.poll() is not None:
            break
        marker = read_active_marker()
        if marker == "2":
            if t_acq is None:
                t_acq = time.perf_counter()
            if psutil:
                try:
                    p_obj = psutil.Process(pid_a)
                    children = p_obj.children(recursive=True)
                    for c in children:
                        if c.name().lower() == "frontend.exe":
                            child_stage_proc = c
                            break
                except Exception:
                    pass
            if child_stage_proc:
                break
        time.sleep(0.005)

    assert t_acq is not None, f"{case_name}: Build A failed to reach stage 2"
    assert child_stage_proc is not None, f"{case_name}: Build A frontend.exe process not found"

    acq_latency_ms = (t_acq - t_start_a) * 1000.0
    print(f"  [+] Build A (PID: {pid_a}) reached Stage 2 (frontend PID: {child_stage_proc.pid}) in {acq_latency_ms:.1f}ms")

    # Capture staging file state right at start of stage 2
    initial_fe_input_hash = sha256_file(STAGING_FE_INPUT)

    # 2. Suspend both Build A driver and the frontend stage process to hold stage marker unchanged
    print(f"  [+] Suspending Build A (PID: {pid_a}) and Stage 2 process (PID: {child_stage_proc.pid}) for {hold_seconds:.1f}s...")
    try:
        p_obj_a = psutil.Process(pid_a)
        for c in p_obj_a.children(recursive=True):
            try:
                c.suspend()
            except Exception:
                pass
    except Exception as e:
        print(f"  [-] Error suspending: {e}")

    # 3. Launch competing invocations Build B and Build C while Build A is held
    t_competitors_start = time.perf_counter()
    proc_b = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_b), "-o", str(out_b)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    proc_c = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_c), "-o", str(out_c)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # 4. Monitor during the hold period
    false_eviction = False
    eviction_time = None
    eviction_latency_ms = None
    staging_overwritten = False
    staging_wiped = False

    t_hold_start = time.perf_counter()
    while time.perf_counter() - t_hold_start < hold_seconds:
        now = time.perf_counter()
        
        # Check if Build A's stage marker was evicted / altered by B or C
        marker = read_active_marker()
        if marker != "2" and not false_eviction:
            false_eviction = True
            eviction_time = now
            eviction_latency_ms = (now - t_competitors_start) * 1000.0
            print(f"  [!] FALSE EVICTION DETECTED! Stage marker changed to '{marker}' at +{eviction_latency_ms:.1f}ms after competitor launch!")

        if LOCK_FILE.exists() and not false_eviction:
            false_eviction = True
            eviction_time = now
            eviction_latency_ms = (now - t_competitors_start) * 1000.0
            print(f"  [!] FALSE EVICTION DETECTED! pipeline.lock was recreated at +{eviction_latency_ms:.1f}ms after competitor launch!")

        # Check staging input hash
        current_fe_hash = sha256_file(STAGING_FE_INPUT)
        if current_fe_hash is None and initial_fe_input_hash is not None:
            staging_wiped = True
        elif current_fe_hash != initial_fe_input_hash:
            staging_overwritten = True

        time.sleep(0.05)

    hold_actual_s = time.perf_counter() - t_hold_start
    print(f"  [+] Completed hold duration: {hold_actual_s:.2f}s")

    # 5. Resume Build A
    print(f"  [+] Resuming Build A (PID: {pid_a}) and children...")
    try:
        p_obj_a = psutil.Process(pid_a)
        p_obj_a.resume()
        for c in p_obj_a.children(recursive=True):
            try:
                c.resume()
            except Exception:
                pass
    except Exception as e:
        print(f"  [-] Error resuming: {e}")
    t_resumed = time.perf_counter()

    # 6. Wait for all builds to terminate
    stdout_a, stderr_a = proc_a.communicate(timeout=60.0)
    t_end_a = time.perf_counter()
    rc_a = proc_a.returncode
    dur_a_ms = (t_end_a - t_start_a) * 1000.0

    stdout_b, stderr_b = proc_b.communicate(timeout=60.0)
    t_end_b = time.perf_counter()
    rc_b = proc_b.returncode
    dur_b_ms = (t_end_b - t_competitors_start) * 1000.0

    stdout_c, stderr_c = proc_c.communicate(timeout=60.0)
    t_end_c = time.perf_counter()
    rc_c = proc_c.returncode
    dur_c_ms = (t_end_c - t_competitors_start) * 1000.0

    # 7. Check outputs and verify correctness
    a_out_exists = out_a.exists()
    a_exec_rc = run_executable(out_a) if a_out_exists else None
    a_correct = (rc_a == 0 and a_out_exists and a_exec_rc == val_a)

    b_out_exists = out_b.exists()
    b_exec_rc = run_executable(out_b) if b_out_exists else None

    c_out_exists = out_c.exists()
    c_exec_rc = run_executable(out_c) if c_out_exists else None

    print(f"  [+] Results Summary for {case_name}:")
    print(f"      False Eviction: {false_eviction} (latency: {eviction_latency_ms if eviction_latency_ms else 'N/A'})")
    print(f"      Staging Overwritten: {staging_overwritten}, Wiped: {staging_wiped}")
    print(f"      Build A: RC={rc_a}, OutExists={a_out_exists}, ExecRC={a_exec_rc} (Expected={val_a}), Correct={a_correct}")
    print(f"      Build B: RC={rc_b}, OutExists={b_out_exists}, ExecRC={b_exec_rc} (Expected={val_b})")
    print(f"      Build C: RC={rc_c}, OutExists={c_out_exists}, ExecRC={c_exec_rc} (Expected={val_c})")
    print(f"      Durations (ms): Build A={dur_a_ms:.1f}, Build B={dur_b_ms:.1f}, Build C={dur_c_ms:.1f}")

    return {
        "case": case_name,
        "type": "held_stage",
        "target_hold_s": hold_seconds,
        "actual_hold_s": round(hold_actual_s, 3),
        "acq_latency_ms": round(acq_latency_ms, 2),
        "false_eviction": false_eviction,
        "eviction_latency_ms": round(eviction_latency_ms, 2) if eviction_latency_ms else None,
        "staging_overwritten": staging_overwritten,
        "staging_wiped": staging_wiped,
        "build_a": {
            "pid": pid_a,
            "rc": rc_a,
            "duration_ms": round(dur_a_ms, 2),
            "output_exists": a_out_exists,
            "execution_rc": a_exec_rc,
            "expected_rc": val_a,
            "correct": a_correct,
            "stdout": stdout_a.strip(),
            "stderr": stderr_a.strip()
        },
        "build_b": {
            "pid": proc_b.pid,
            "rc": rc_b,
            "duration_ms": round(dur_b_ms, 2),
            "output_exists": b_out_exists,
            "execution_rc": b_exec_rc,
            "expected_rc": val_b
        },
        "build_c": {
            "pid": proc_c.pid,
            "rc": rc_c,
            "duration_ms": round(dur_c_ms, 2),
            "output_exists": c_out_exists,
            "execution_rc": c_exec_rc,
            "expected_rc": val_c
        }
    }

def run_case_realistic_long_compile(case_name: str) -> Dict[str, Any]:
    """
    Test Case D: Realistic long-running compilation without suspension.
    Uses sjm-core/codegen/pure_coff_writer.sjm (which naturally takes ~10s in frontend.exe)
    or c7_native.sjm.
    Build A runs uninterrupted with 100% active CPU in frontend.exe.
    Competitors B and C launch while Build A is running stage 2.
    """
    print(f"\n=======================================================")
    print(f"Executing {case_name}: Realistic Long-Running Compilation")
    print(f"=======================================================")
    clean_environment()

    # Source file: pure_coff_writer.sjm naturally takes ~10.0s in frontend
    src_real = ROOT / "sjm-core" / "codegen" / "pure_coff_writer.sjm"
    out_a = WORK_DIR / f"{case_name}_a.exe"
    src_b = WORK_DIR / f"{case_name}_b.sjm"
    out_b = WORK_DIR / f"{case_name}_b.exe"
    src_c = WORK_DIR / f"{case_name}_c.sjm"
    out_c = WORK_DIR / f"{case_name}_c.exe"

    val_b = 250
    val_c = 251
    make_source_file(src_b, val_b)
    make_source_file(src_c, val_c)

    # 1. Start Build A (Real compilation, NO SUSPENSION)
    t_start_a = time.perf_counter()
    proc_a = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_real), "-o", str(out_a)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    pid_a = proc_a.pid

    # Wait for Build A to enter stage 2 (frontend)
    t_acq = None
    child_fe_pid = None
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 10.0:
        if proc_a.poll() is not None:
            break
        marker = read_active_marker()
        if marker == "2":
            if t_acq is None:
                t_acq = time.perf_counter()
            if psutil:
                try:
                    p_obj = psutil.Process(pid_a)
                    children = p_obj.children(recursive=True)
                    for c in children:
                        if c.name().lower() == "frontend.exe":
                            child_fe_pid = c.pid
                            break
                except Exception:
                    pass
            if child_fe_pid:
                break
        time.sleep(0.005)

    assert t_acq is not None, f"{case_name}: Build A failed to reach stage 2"
    acq_latency_ms = (t_acq - t_start_a) * 1000.0
    print(f"  [+] Build A (PID: {pid_a}) actively executing Stage 2 (frontend PID: {child_fe_pid}) [Latency: {acq_latency_ms:.1f}ms]")

    initial_fe_input_hash = sha256_file(STAGING_FE_INPUT)

    # 2. Launch competing invocations Build B and Build C while Build A is actively compiling
    print(f"  [+] Launching concurrent Build B and Build C against actively compiling Build A...")
    t_competitors_start = time.perf_counter()
    proc_b = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_b), "-o", str(out_b)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    proc_c = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_c), "-o", str(out_c)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # 3. Monitor for false eviction while Build A is running
    false_eviction = False
    eviction_latency_ms = None
    staging_overwritten = False
    staging_wiped = False

    while proc_a.poll() is None:
        now = time.perf_counter()
        
        # Check if active marker was evicted or overwritten by competitor
        marker = read_active_marker()
        # If competitor stole lock, marker changed to 1 or deleted, or lock file recreated
        if marker == "1" and not false_eviction:
            false_eviction = True
            eviction_latency_ms = (now - t_competitors_start) * 1000.0
            print(f"  [!] FALSE EVICTION DETECTED! Competitor stole lock and set active stage to '1' at +{eviction_latency_ms:.1f}ms while Build A is actively executing!")
        
        if LOCK_FILE.exists() and not false_eviction:
            false_eviction = True
            eviction_latency_ms = (now - t_competitors_start) * 1000.0
            print(f"  [!] FALSE EVICTION DETECTED! pipeline.lock was recreated at +{eviction_latency_ms:.1f}ms while Build A is actively executing!")

        cur_fe_hash = sha256_file(STAGING_FE_INPUT)
        if cur_fe_hash is None and initial_fe_input_hash is not None:
            staging_wiped = True
        elif cur_fe_hash != initial_fe_input_hash:
            staging_overwritten = True

        marker = read_active_marker()
        # If competitor stole lock or overwritten staging, eviction occurred
        if (marker == "1" or LOCK_FILE.exists() or staging_overwritten) and not false_eviction:
            false_eviction = True
            eviction_latency_ms = (now - t_competitors_start) * 1000.0
            print(f"  [!] FALSE EVICTION DETECTED! Lock reclaimed/staging overwritten at +{eviction_latency_ms:.1f}ms while Build A is actively compiling!")

    stdout_a, stderr_a = proc_a.communicate()
    t_end_a = time.perf_counter()
    rc_a = proc_a.returncode
    dur_a_ms = (t_end_a - t_start_a) * 1000.0

    stdout_b, stderr_b = proc_b.communicate(timeout=60.0)
    t_end_b = time.perf_counter()
    rc_b = proc_b.returncode
    dur_b_ms = (t_end_b - t_competitors_start) * 1000.0

    stdout_c, stderr_c = proc_c.communicate(timeout=60.0)
    t_end_c = time.perf_counter()
    rc_c = proc_c.returncode
    dur_c_ms = (t_end_c - t_competitors_start) * 1000.0

    a_out_exists = out_a.exists()
    a_exec_rc = run_executable(out_a) if a_out_exists else None
    # For pure_coff_writer, a correct compilation returns 214, whereas corrupted/overwritten by B returns 250
    a_correct = (rc_a == 0 and a_out_exists and a_exec_rc == 214)

    b_out_exists = out_b.exists()
    b_exec_rc = run_executable(out_b) if b_out_exists else None
    c_out_exists = out_c.exists()
    c_exec_rc = run_executable(out_c) if c_out_exists else None

    print(f"  [+] Results Summary for {case_name}:")
    print(f"      False Eviction: {false_eviction} (latency: {eviction_latency_ms if eviction_latency_ms else 'N/A'})")
    print(f"      Staging Overwritten: {staging_overwritten}, Wiped: {staging_wiped}")
    print(f"      Build A: RC={rc_a}, OutExists={a_out_exists}, OutputSize={out_a.stat().st_size if a_out_exists else 0}, ExecRC={a_exec_rc} (Expected=0), Correct={a_correct}")
    print(f"      Build B: RC={rc_b}, OutExists={b_out_exists}, ExecRC={b_exec_rc} (Expected={val_b})")
    print(f"      Build C: RC={rc_c}, OutExists={c_out_exists}, ExecRC={c_exec_rc} (Expected={val_c})")
    print(f"      Durations (ms): Build A={dur_a_ms:.1f}, Build B={dur_b_ms:.1f}, Build C={dur_c_ms:.1f}")

    return {
        "case": case_name,
        "type": "realistic_long_compile",
        "source": str(src_real),
        "acq_latency_ms": round(acq_latency_ms, 2),
        "false_eviction": false_eviction,
        "eviction_latency_ms": round(eviction_latency_ms, 2) if eviction_latency_ms else None,
        "staging_overwritten": staging_overwritten,
        "staging_wiped": staging_wiped,
        "build_a": {
            "pid": pid_a,
            "rc": rc_a,
            "duration_ms": round(dur_a_ms, 2),
            "output_exists": a_out_exists,
            "output_size": out_a.stat().st_size if a_out_exists else 0,
            "execution_rc": a_exec_rc,
            "expected_rc": 0,
            "correct": a_correct,
            "stdout": stdout_a.strip(),
            "stderr": stderr_a.strip()
        },
        "build_b": {
            "pid": proc_b.pid,
            "rc": rc_b,
            "duration_ms": round(dur_b_ms, 2),
            "output_exists": b_out_exists,
            "execution_rc": b_exec_rc,
            "expected_rc": val_b
        },
        "build_c": {
            "pid": proc_c.pid,
            "rc": rc_c,
            "duration_ms": round(dur_c_ms, 2),
            "output_exists": c_out_exists,
            "execution_rc": c_exec_rc,
            "expected_rc": val_c
        }
    }

def main():
    print("=" * 70)
    print("SAJIMORA P1.2.1 LONG-RUNNING COMPILER STAGE VERIFICATION SUITE")
    print("Worker 2: Stage-Marker Staleness & Contention Dynamics")
    print("=" * 70)

    results = {}

    # Case A: 5 seconds hold
    results["Case_A_5s"] = run_case_held_stage("Case_A_5s", 5.0)

    # Case B: 15 seconds hold
    results["Case_B_15s"] = run_case_held_stage("Case_B_15s", 15.0)

    # Case C: 30 seconds hold
    results["Case_C_30s"] = run_case_held_stage("Case_C_30s", 30.0)

    # Case D: Realistic long-running compilation
    results["Case_D_realistic"] = run_case_realistic_long_compile("Case_D_realistic")

    report_path = QA_DIR / "report_p1_2_1_empirical.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 70)
    print(f"VERIFICATION COMPLETE. Empirical metrics saved to {report_path}")
    print("=" * 70)

if __name__ == "__main__":
    main()
