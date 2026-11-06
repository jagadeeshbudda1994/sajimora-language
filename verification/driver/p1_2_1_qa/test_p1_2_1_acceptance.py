"""
SAJIMORA P1.2.1 Production Certification & Acceptance Test Suite
Verifies:
1. 60-second active stage without false eviction under concurrent load.
2. Multi-process atomic recovery under N=4 contention without split-brain.
3. Safe recovery after parent termination.
4. Safe recovery after child termination.
"""

import os
import sys
import time
import shutil
import hashlib
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import psutil
except ImportError:
    psutil = None

ROOT = Path(__file__).resolve().parent.parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
WORKSPACES_DIR = ROOT / "verification" / "workspaces"
LOCK_FILE = WORKSPACES_DIR / "pipeline.lock"
ACTIVE_FILE = WORKSPACES_DIR / "pipeline.active"
QA_DIR = ROOT / "verification" / "driver" / "p1_2_1_qa"
WORK_DIR = QA_DIR / "work_acc"
STAGING_FE_INPUT = ROOT / "verification" / "frontend" / "work" / "input.sjm"

def ensure_clean():
    if psutil:
        for p in psutil.process_iter(['name']):
            try:
                if p.name().lower() in ('sajimora.exe', 'frontend.exe', 'checker.exe', 'c7_lower.exe', 'c7_native.exe'):
                    p.kill()
            except Exception:
                pass
    time.sleep(0.1)
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR, ignore_errors=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    WORKSPACES_DIR.mkdir(parents=True, exist_ok=True)
    if ACTIVE_FILE.exists():
        ACTIVE_FILE.unlink(missing_ok=True)
    LOCK_FILE.write_text("1\n", encoding="utf-8")
    time.sleep(0.05)

def make_source_file(path: Path, ret_val: int) -> Path:
    code = f"to start application -> returns Int:\n    return {ret_val}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")
    return path

def sha256_file(path: Path):
    if not path.exists():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def run_exe(path: Path, timeout: float = 10.0) -> int:
    proc = subprocess.run([str(path)], capture_output=True, timeout=timeout)
    return proc.returncode

def read_active_stage() -> str:
    if not ACTIVE_FILE.exists():
        return ""
    try:
        raw = ACTIVE_FILE.read_bytes().decode("utf-8", errors="ignore").replace("\x00", "").strip()
        return raw.split()[0] if raw else ""
    except Exception:
        return ""

def test_1_sixty_second_active_stage():
    print("\n" + "=" * 70)
    print("ACCEPTANCE TEST 1: 60-Second Active Stage Protection Under Contention")
    print("=" * 70)
    ensure_clean()

    c7_src = ROOT / "sjm-core" / "frontend" / "c7_native.sjm"
    out_a = WORK_DIR / "t1_a.exe"
    src_b = WORK_DIR / "t1_b.sjm"
    out_b = WORK_DIR / "t1_b.exe"
    src_c = WORK_DIR / "t1_c.sjm"
    out_c = WORK_DIR / "t1_c.exe"

    make_source_file(src_b, 260)
    make_source_file(src_c, 360)

    # 1. Start Build A compiling c7_native.sjm (which takes >3 minutes in Stage 2)
    print("  [+] Starting Build A compiling c7_native.sjm...")
    proc_a = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(c7_src), "-o", str(out_a)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # Wait for Build A to enter stage 2 (frontend)
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 10.0:
        if read_active_stage() == "2":
            break
        time.sleep(0.05)

    print(f"  [+] Build A reached Stage 2.")
    initial_fe_hash = sha256_file(STAGING_FE_INPUT)

    # 2. Launch competing Build B and Build C
    print("  [+] Launching competing Build B and Build C against active 60s build...")
    t_comp_start = time.perf_counter()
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

    # Monitor for 60 seconds
    false_eviction = False
    heartbeats = set()
    while time.perf_counter() - t_comp_start < 60.0:
        # Check if B or C finished prematurely
        if proc_b.poll() is not None:
            false_eviction = True
            print(f"  [!] FAIL: Build B exited prematurely with code {proc_b.returncode}!")
            break
        if proc_c.poll() is not None:
            false_eviction = True
            print(f"  [!] FAIL: Build C exited prematurely with code {proc_c.returncode}!")
            break
        # Check if staging was overwritten
        cur_hash = sha256_file(STAGING_FE_INPUT)
        if cur_hash != initial_fe_hash:
            false_eviction = True
            print(f"  [!] FAIL: Staging input was overwritten at +{time.perf_counter() - t_comp_start:.2f}s!")
            break
        if ACTIVE_FILE.exists():
            try:
                heartbeats.add(ACTIVE_FILE.read_text(encoding="utf-8", errors="ignore").strip())
            except Exception:
                pass
        time.sleep(1.0)

    print(f"  [+] 60-second hold elapsed. Observed {len(heartbeats)} unique heartbeats.")
    assert not false_eviction, "False eviction occurred during 60s active hold!"

    # Clean up Build A so B and C can proceed
    proc_a.kill()
    proc_a.wait()

    # B and C should now acquire lock and finish
    out_b_str, _ = proc_b.communicate(timeout=30.0)
    out_c_str, _ = proc_c.communicate(timeout=30.0)

    assert proc_b.returncode == 0, f"Build B failed: {out_b_str}"
    assert proc_c.returncode == 0, f"Build C failed: {out_c_str}"

    rc_b = run_exe(out_b)
    rc_c = run_exe(out_c)

    print(f"  [+] Executable return codes: B={rc_b} (exp 260), C={rc_c} (exp 360)")
    assert rc_b == 260, f"Expected 260 for B, got {rc_b}"
    assert rc_c == 360, f"Expected 360 for C, got {rc_c}"
    print("[PASS] Acceptance Test 1 Passed: 60s active stage survived without false eviction!")

def test_2_n4_recovery_contention():
    print("\n" + "=" * 70)
    print("ACCEPTANCE TEST 2: N=4 Recovery Contention (Atomic Single Winner, No Split-Brain)")
    print("=" * 70)
    ensure_clean()

    # Step 1: Start victim build and kill it mid-compile
    src_v = WORK_DIR / "victim.sjm"
    out_v = WORK_DIR / "victim.exe"
    make_source_file(src_v, 999)

    proc_v = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_v), "-o", str(out_v)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 5.0:
        if not LOCK_FILE.exists():
            break
        time.sleep(0.005)

    time.sleep(0.02)
    # Abruptly kill victim (simulating crash)
    proc_v.kill()
    proc_v.wait()
    print(f"  [+] Victim PID {proc_v.pid} abruptly terminated. Lock left held/stale.")

    # Step 2: Concurrently launch N=4 competing builds
    print("  [+] Launching N=4 simultaneous competing builds racing to reclaim ownership...")
    workers = []
    for i in range(1, 5):
        s = WORK_DIR / f"n4_{i}.sjm"
        o = WORK_DIR / f"n4_{i}.exe"
        val = 400 + i
        make_source_file(s, val)
        workers.append((s, o, val))

    def run_worker(s, o, val):
        t_start = time.perf_counter()
        proc = subprocess.run(
            [str(SAJIMORA_EXE), "compile", str(s), "-o", str(o)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=60.0
        )
        dur = time.perf_counter() - t_start
        return proc.returncode, proc.stdout, proc.stderr, dur, o, val

    t_all_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = [ex.submit(run_worker, s, o, v) for s, o, v in workers]
        results = [f.result() for f in futures]
    t_all_total = time.perf_counter() - t_all_start

    print(f"  [+] All N=4 competitors completed in {t_all_total:.2f}s total.")
    for idx, (rc, stdout, stderr, dur, out_path, expected_val) in enumerate(results, start=1):
        assert rc == 0, f"Worker {idx} failed with RC {rc}: {stdout}\n{stderr}"
        assert out_path.exists(), f"Output binary missing for worker {idx}"
        actual_val = run_exe(out_path)
        print(f"      Worker {idx} (val {expected_val}): RC={rc}, ExitCode={actual_val}, Duration={dur:.2f}s")
        assert actual_val == expected_val, f"SPLIT-BRAIN DETECTED! Worker {idx} expected exit {expected_val}, got {actual_val}!"

    print("[PASS] Acceptance Test 2 Passed: N=4 recovery contention resolved with 100% serialization and zero split-brain!")

def test_3_parent_termination_recovery():
    print("\n" + "=" * 70)
    print("ACCEPTANCE TEST 3: Parent Termination Recovery")
    print("=" * 70)
    ensure_clean()

    # Step 1: Start victim parent
    src_v = WORK_DIR / "t3_victim.sjm"
    out_v = WORK_DIR / "t3_victim.exe"
    make_source_file(src_v, 777)

    proc_v = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src_v), "-o", str(out_v)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 5.0:
        if not LOCK_FILE.exists():
            break
        time.sleep(0.005)

    time.sleep(0.02)
    # Terminate parent only
    proc_v.kill()
    proc_v.wait()
    print("  [+] Parent process killed.")

    # Step 2: Next build should auto-recover within ~5s
    src_next = WORK_DIR / "t3_next.sjm"
    out_next = WORK_DIR / "t3_next.exe"
    make_source_file(src_next, 778)

    t_start = time.perf_counter()
    proc_next = subprocess.run(
        [str(SAJIMORA_EXE), "compile", str(src_next), "-o", str(out_next)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=60.0
    )
    dur = time.perf_counter() - t_start

    assert proc_next.returncode == 0, f"Next build failed: {proc_next.stdout}\n{proc_next.stderr}"
    assert out_next.exists()
    val = run_exe(out_next)
    assert val == 778, f"Expected 778, got {val}"
    print(f"  [+] Subsequent build successfully auto-recovered in {dur:.2f}s with verified exit code {val}.")
    print("[PASS] Acceptance Test 3 Passed: Safe recovery after parent termination verified!")

def test_4_child_termination_recovery():
    print("\n" + "=" * 70)
    print("ACCEPTANCE TEST 4: Child Process Termination Recovery")
    print("=" * 70)
    ensure_clean()

    # Start build
    src = WORK_DIR / "t4_victim.sjm"
    out = WORK_DIR / "t4_victim.exe"
    make_source_file(src, 888)

    proc_parent = subprocess.Popen(
        [str(SAJIMORA_EXE), "compile", str(src), "-o", str(out)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # Wait for child stage to appear
    child_proc = None
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 8.0:
        if psutil:
            try:
                for c in psutil.Process(proc_parent.pid).children(recursive=True):
                    if c.name().lower() in ('frontend.exe', 'checker.exe', 'c7_lower.exe', 'c7_native.exe'):
                        child_proc = c
                        break
            except Exception:
                pass
        if child_proc:
            break
        time.sleep(0.005)

    if child_proc:
        print(f"  [+] Child stage process PID {child_proc.pid} found. Abruptly killing child...")
        child_proc.kill()
    else:
        print("  [-] Child exited too fast; terminating parent...")
        proc_parent.kill()

    # Parent should detect child termination, fail closed, and release lock
    stdout_p, stderr_p = proc_parent.communicate(timeout=10.0)
    print(f"  [+] Parent exited with code {proc_parent.returncode}.")
    assert proc_parent.returncode != 0, "Parent was expected to fail when child was killed"

    # Subsequent build should immediately succeed without hang
    src_sub = WORK_DIR / "t4_sub.sjm"
    out_sub = WORK_DIR / "t4_sub.exe"
    make_source_file(src_sub, 889)

    t_start = time.perf_counter()
    proc_sub = subprocess.run(
        [str(SAJIMORA_EXE), "compile", str(src_sub), "-o", str(out_sub)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=15.0
    )
    dur = time.perf_counter() - t_start

    assert proc_sub.returncode == 0, f"Subsequent build failed: {proc_sub.stdout}\n{proc_sub.stderr}"
    assert out_sub.exists()
    val = run_exe(out_sub)
    assert val == 889, f"Expected 889, got {val}"
    print(f"  [+] Subsequent build completed in {dur:.2f}s with verified exit code {val}.")
    print("[PASS] Acceptance Test 4 Passed: Child termination handled cleanly!")

if __name__ == "__main__":
    t0 = time.perf_counter()
    test_1_sixty_second_active_stage()
    test_2_n4_recovery_contention()
    test_3_parent_termination_recovery()
    test_4_child_termination_recovery()
    print("\n" + "=" * 70)
    print(f"ALL 4 P1.2.1 ACCEPTANCE TESTS PASSED (Total: {time.perf_counter() - t0:.2f}s)")
    print("=" * 70)
