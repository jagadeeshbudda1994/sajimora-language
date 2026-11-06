"""
SAJIMORA P1.1 Adversarial Concurrency Test Harness
Verifies workspace isolation, atomic staging synchronization, and collision-free
concurrent compilation under multi-process contention.
"""

import os
import sys
import time
import shutil
import hashlib
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
WORK_DIR = ROOT / "verification" / "driver" / "work_p1_1"

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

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

def compile_and_verify(src_path: Path, out_path: Path, expected_val: int):
    rc, stdout, stderr, dur = run_cmd([str(SAJIMORA_EXE), "compile", str(src_path), "-o", str(out_path)])
    assert rc == 0, f"Build {src_path} failed: {stdout}\n{stderr}"
    assert out_path.exists(), f"Output binary missing: {out_path}"
    rc_run, _, _, _ = run_cmd([str(out_path)])
    assert rc_run == expected_val, f"Expected exit {expected_val}, got {rc_run} for {out_path}"
    return {
        "src": src_path,
        "out": out_path,
        "rc": rc,
        "expected_val": expected_val,
        "duration": dur
    }

def make_source_file(path: Path, return_val: int):
    code = f"to start application -> returns Int:\n    return {return_val}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")

def make_syntax_err_file(path: Path):
    code = "to start application -> returns Int:\n    return ((\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")

def make_type_err_file(path: Path):
    code = 'to start application -> returns Int:\n    return "not an integer"\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")

def test_1_two_simultaneous_builds():
    print("\n--- Test 1: 2 Simultaneous Builds (Different Source Files) ---")
    src1 = WORK_DIR / "test1_a.sjm"
    out1 = WORK_DIR / "test1_a.exe"
    src2 = WORK_DIR / "test1_b.sjm"
    out2 = WORK_DIR / "test1_b.exe"
    make_source_file(src1, 101)
    make_source_file(src2, 102)

    with ThreadPoolExecutor(max_workers=2) as executor:
        f1 = executor.submit(compile_and_verify, src1, out1, 101)
        f2 = executor.submit(compile_and_verify, src2, out2, 102)
        r1 = f1.result()
        r2 = f2.result()

    print(f"[PASS] 2 simultaneous builds completed cleanly (durs: {r1['duration']:.2f}s, {r2['duration']:.2f}s)")

def test_2_four_simultaneous_builds():
    print("\n--- Test 2: 4 Simultaneous Builds (Different Outputs) ---")
    jobs = []
    for i in range(1, 5):
        src = WORK_DIR / f"test2_{i}.sjm"
        out = WORK_DIR / f"test2_{i}.exe"
        val = 110 + i
        make_source_file(src, val)
        jobs.append((src, out, val))

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(compile_and_verify, s, o, v) for s, o, v in jobs]
        results = [f.result() for f in futures]

    print(f"[PASS] 4 simultaneous builds verified with distinct exit codes {[r['expected_val'] for r in results]}")

def test_3_eight_simultaneous_builds():
    print("\n--- Test 3: 8 Simultaneous Builds (High-Contention Stress) ---")
    jobs = []
    for i in range(1, 9):
        src = WORK_DIR / f"test3_{i}.sjm"
        out = WORK_DIR / f"test3_{i}.exe"
        val = 20 + i
        make_source_file(src, val)
        jobs.append((src, out, val))

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(compile_and_verify, s, o, v) for s, o, v in jobs]
        results = [f.result() for f in futures]
    total_dur = time.perf_counter() - t_start

    print(f"[PASS] 8 simultaneous builds passed under full pipeline lock contention in {total_dur:.2f}s total")

def test_4_same_source_concurrent_builds():
    print("\n--- Test 4: Concurrent Builds of the SAME Source File ---")
    shared_src = WORK_DIR / "test4_shared.sjm"
    make_source_file(shared_src, 88)

    jobs = []
    for i in range(1, 5):
        out = WORK_DIR / f"test4_shared_out_{i}.exe"
        jobs.append((shared_src, out, 88))

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(compile_and_verify, s, o, v) for s, o, v in jobs]
        results = [f.result() for f in futures]

    hashes = [sha256_file(r["out"]) for r in results]
    assert len(set(hashes)) == 1, f"Binary hashes differed across same-source concurrent builds: {hashes}"
    print(f"[PASS] 4 concurrent builds of identical source produced bit-for-bit identical outputs ({hashes[0][:16]}...)")

def test_5_concurrent_success_and_failure():
    print("\n--- Test 5: Concurrent Success and Failure Interleaving ---")
    src_ok1 = WORK_DIR / "test5_ok1.sjm"
    out_ok1 = WORK_DIR / "test5_ok1.exe"
    make_source_file(src_ok1, 15)

    src_syntax_err = WORK_DIR / "test5_syntax_err.sjm"
    out_syntax_err = WORK_DIR / "test5_syntax_err.exe"
    make_syntax_err_file(src_syntax_err)

    src_type_err = WORK_DIR / "test5_type_err.sjm"
    out_type_err = WORK_DIR / "test5_type_err.exe"
    make_type_err_file(src_type_err)

    src_ok2 = WORK_DIR / "test5_ok2.sjm"
    out_ok2 = WORK_DIR / "test5_ok2.exe"
    make_source_file(src_ok2, 25)

    def compile_job(src_p, out_p):
        rc, stdout, stderr, dur = run_cmd([str(SAJIMORA_EXE), "compile", str(src_p), "-o", str(out_p)])
        return {"src": src_p, "out": out_p, "rc": rc, "stdout": stdout, "stderr": stderr, "dur": dur}

    with ThreadPoolExecutor(max_workers=4) as executor:
        f_ok1 = executor.submit(compile_job, src_ok1, out_ok1)
        f_syn = executor.submit(compile_job, src_syntax_err, out_syntax_err)
        f_typ = executor.submit(compile_job, src_type_err, out_type_err)
        f_ok2 = executor.submit(compile_job, src_ok2, out_ok2)

        r_ok1 = f_ok1.result()
        r_syn = f_syn.result()
        r_typ = f_typ.result()
        r_ok2 = f_ok2.result()

    # Successful builds must pass completely
    assert r_ok1["rc"] == 0, f"OK1 failed unexpectedly: {r_ok1['stdout']}"
    assert r_ok2["rc"] == 0, f"OK2 failed unexpectedly: {r_ok2['stdout']}"
    assert out_ok1.exists() and run_cmd([str(out_ok1)])[0] == 15
    assert out_ok2.exists() and run_cmd([str(out_ok2)])[0] == 25

    # Failing builds must fail cleanly without corrupting state or hanging
    assert r_syn["rc"] != 0, "Syntax error build unexpectedly succeeded"
    assert "Frontend parsing error" in r_syn["stdout"] or "[FAIL]" in r_syn["stdout"]
    assert not out_syntax_err.exists(), "Syntax error produced unexpected binary"

    assert r_typ["rc"] != 0, "Type error build unexpectedly succeeded"
    assert "type check error" in r_typ["stdout"].lower() or "[FAIL]" in r_typ["stdout"]
    assert not out_type_err.exists(), "Type error produced unexpected binary"

    print("[PASS] Failing builds reported accurate diagnostics and did not contaminate concurrent valid builds")

def test_6_concurrent_builds_with_spaces():
    print("\n--- Test 6: Concurrent Builds With Paths Containing Spaces ---")
    space_dir = WORK_DIR / "sub folder with spaces"
    space_dir.mkdir(parents=True, exist_ok=True)

    jobs = []
    for i in range(1, 5):
        src = space_dir / f"space src {i}.sjm"
        out = space_dir / f"space out {i}.exe"
        val = 60 + i
        make_source_file(src, val)
        jobs.append((src, out, val))

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(compile_and_verify, s, o, v) for s, o, v in jobs]
        results = [f.result() for f in futures]

    print("[PASS] 4 concurrent builds with spaces in directory and file names succeeded")

def test_7_repeated_concurrency_stress():
    print("\n--- Test 7: Repeated Concurrency Stress (5 Rounds of 4 Simultaneous Builds) ---")
    rounds = 5
    total_builds = 0
    t0 = time.perf_counter()

    for r in range(rounds):
        jobs = []
        for i in range(1, 5):
            src = WORK_DIR / f"stress_r{r}_{i}.sjm"
            out = WORK_DIR / f"stress_r{r}_{i}.exe"
            val = 70 + i
            make_source_file(src, val)
            jobs.append((src, out, val))

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(compile_and_verify, s, o, v) for s, o, v in jobs]
            results = [f.result() for f in futures]
            total_builds += len(results)

    total_time = time.perf_counter() - t0
    print(f"[PASS] {total_builds} builds across {rounds} stress rounds completed without a single error ({total_time:.2f}s total)")

def test_8_workspace_isolation_and_cleanup():
    print("\n--- Test 8: Workspace Staging Cleanup Verification ---")
    lock_file = ROOT / "verification" / "workspaces" / "pipeline.lock"
    assert lock_file.exists(), f"Pipeline lock file should exist in idle state: {lock_file}"

    ws_dir = ROOT / "verification" / "workspaces"
    if ws_dir.exists():
        for sub in ws_dir.iterdir():
            if sub.is_dir() and sub.name.startswith("ws_"):
                in_sjm = sub / "input.sjm"
                assert not in_sjm.exists(), f"Leftover input.sjm in {sub}"
                diag_txt = sub / "diag.txt"
                assert not diag_txt.exists(), f"Leftover diag.txt in {sub}"
                nat_exe = sub / "native.exe"
                assert not nat_exe.exists(), f"Leftover native.exe in {sub}"

    print("[PASS] Workspaces verified: intermediate files cleaned, lock released safely in idle state")

def main():
    print("=" * 65)
    print("SAJIMORA P1.1 ADVERSARIAL CONCURRENCY TEST SUITE")
    print("=" * 65)

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR, ignore_errors=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    tests = [
        test_1_two_simultaneous_builds,
        test_2_four_simultaneous_builds,
        test_3_eight_simultaneous_builds,
        test_4_same_source_concurrent_builds,
        test_5_concurrent_success_and_failure,
        test_6_concurrent_builds_with_spaces,
        test_7_repeated_concurrency_stress,
        test_8_workspace_isolation_and_cleanup
    ]

    passed = 0
    start_all = time.perf_counter()
    try:
        for t in tests:
            t()
            passed += 1
    finally:
        if WORK_DIR.exists():
            shutil.rmtree(WORK_DIR, ignore_errors=True)

    total_dur = time.perf_counter() - start_all
    print("\n" + "=" * 65)
    print(f"ALL CONCURRENCY TESTS PASSED: {passed}/{len(tests)} in {total_dur:.2f}s")
    print("=" * 65)

if __name__ == "__main__":
    main()
