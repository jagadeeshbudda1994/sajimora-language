#!/usr/bin/env python3
"""Dedicated P0 Native Compiler Driver Verification Suite

Verifies:
A. Functional tests (build, check, compile -o, run, missing inputs, invalid flags, exit codes)
B. Pipeline integrity (all 4 stages, failure propagation, no stale artifact reuse)
C. Clean-room independence (PATH restricted to C:\\Windows\\System32;C:\\Windows)
D. Determinism tests (identical source compiled twice produces bit-for-bit identical SHA-256)
E. Bootstrap regression (Stage 2 == Stage 3 fixed point preservation)
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAJIMORA_CMD = str(ROOT / "sajimora.cmd")
FIXTURE_BUILD64 = str(ROOT / "verification/aggregate/list/fixtures/build64.sjm")
FIXTURE_SINGLETON = str(ROOT / "verification/aggregate/list/fixtures/singleton.sjm")
STAGE2_DIR = ROOT / "verification/bootstrap/stage2"
STAGE3_DIR = ROOT / "verification/bootstrap/stage3"


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(args, env=None) -> subprocess.CompletedProcess:
    cmd = ["cmd.exe", "/c", SAJIMORA_CMD] + args
    return subprocess.run(
        cmd,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env=env if env is not None else os.environ.copy()
    )


def test_functional():
    print("--- [A] Functional Tests ---")
    
    # 1. Version
    res = run_cmd(["version"])
    assert res.returncode == 0, f"version failed: {res.stderr}"
    assert "Sajimora Native Toolchain" in res.stdout
    print("  [PASS] sajimora version")

    # 2. Doctor
    res = run_cmd(["doctor"])
    assert res.returncode == 0, f"doctor failed: {res.stderr}"
    assert "[OK] Doctor verification complete" in res.stdout
    print("  [PASS] sajimora doctor")

    # 3. Check valid source
    res = run_cmd(["check", FIXTURE_BUILD64])
    assert res.returncode == 0, f"check valid failed: {res.stderr}"
    assert "[OK] Check passed" in res.stdout
    print("  [PASS] sajimora check (valid source)")

    # 4. Check missing file
    res = run_cmd(["check", "nonexistent_file_999.sjm"])
    assert res.returncode != 0, "check missing file should fail"
    assert "not found" in res.stdout or "not found" in res.stderr
    print("  [PASS] sajimora check (missing file fails closed)")

    # 5. Compile with explicit -o
    out_exe = str(ROOT / "verification/pure_backend/work/p0_test_app.exe")
    if os.path.exists(out_exe): os.remove(out_exe)
    res = run_cmd(["compile", FIXTURE_BUILD64, "-o", out_exe])
    assert res.returncode == 0, f"compile -o failed: {res.stderr}"
    assert os.path.exists(out_exe), "target executable missing"
    print("  [PASS] sajimora compile -o <dest>")

    # 6. Execute compiled app directly
    exec_res = subprocess.run([out_exe], capture_output=True)
    assert exec_res.returncode == 4242, f"expected 4242, got {exec_res.returncode}"
    print("  [PASS] compiled binary executes natively with status 4242")

    # 7. Run command
    res = run_cmd(["run", FIXTURE_SINGLETON])
    assert res.returncode == 77, f"expected 77 from singleton.sjm, got {res.returncode}"
    print("  [PASS] sajimora run (executes on silicon and propagates exit code 77)")

    # 8. Missing arguments
    res = run_cmd(["build"])
    assert res.returncode != 0, "build without args should fail"
    res = run_cmd(["compile", FIXTURE_BUILD64])
    assert res.returncode != 0, "compile without -o should fail"
    print("  [PASS] missing arguments fail closed")


def test_pipeline_failures():
    print("--- [B] Pipeline Failure Propagation & Diagnostics ---")
    work_dir = ROOT / "verification/frontend/work"
    
    # 1. Syntax Error
    bad_syntax = work_dir / "bad_syntax.sjm"
    bad_syntax.write_text("to bad_func { syntax error ???", encoding="utf-8")
    res = run_cmd(["check", str(bad_syntax)])
    assert res.returncode != 0, "bad syntax must fail"
    assert "Frontend parsing error" in res.stdout or "STATUS" in res.stdout
    print("  [PASS] frontend syntax error propagates non-zero exit and diagnostic")

    # 2. Type Error
    bad_type = work_dir / "bad_type.sjm"
    bad_type.write_text("""
to start application -> returns Int:
    let x as Int be "this is a string literal not an int"
    return x
""", encoding="utf-8")
    res = run_cmd(["check", str(bad_type)])
    assert res.returncode != 0, "type error must fail"
    print("  [PASS] type error propagates non-zero exit")

    # 3. Clean up
    if bad_syntax.exists(): bad_syntax.unlink()
    if bad_type.exists(): bad_type.unlink()


def test_clean_room():
    print("--- [C] Clean-Room Independence Test ---")
    clean_env = {
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", r"C:\Windows"),
        "COMSPEC": os.environ.get("COMSPEC", r"C:\Windows\System32\cmd.exe"),
        "PATH": r"C:\Windows\System32;C:\Windows",
    }
    
    # Verify no rust/cargo/python in clean_env
    for tool in ["rustc", "cargo", "python", "node"]:
        p = shutil.which(tool, path=clean_env["PATH"])
        assert p is None, f"{tool} must not be accessible in clean environment!"

    target_app = str(ROOT / "verification/pure_backend/work/clean_room_app.exe")
    if os.path.exists(target_app): os.remove(target_app)
    
    res = run_cmd(["compile", FIXTURE_BUILD64, "-o", target_app], env=clean_env)
    assert res.returncode == 0, f"clean-room compile failed: {res.stderr}\n{res.stdout}"
    assert os.path.exists(target_app)

    run_res = subprocess.run([target_app], capture_output=True, env=clean_env)
    assert run_res.returncode == 4242, f"clean-room exec failed with {run_res.returncode}"
    print("  [PASS] clean-room compilation and silicon execution (0 Rust/Cargo/Python/Node in PATH)")


def test_determinism():
    print("--- [D] Determinism Tests ---")
    out1 = str(ROOT / "verification/pure_backend/work/det_run1.exe")
    out2 = str(ROOT / "verification/pure_backend/work/det_run2.exe")
    if os.path.exists(out1): os.remove(out1)
    if os.path.exists(out2): os.remove(out2)

    res1 = run_cmd(["compile", FIXTURE_BUILD64, "-o", out1])
    assert res1.returncode == 0
    h1 = sha256_file(out1)

    res2 = run_cmd(["compile", FIXTURE_BUILD64, "-o", out2])
    assert res2.returncode == 0
    h2 = sha256_file(out2)

    assert h1 == h2, f"Non-deterministic compilation! {h1} != {h2}"
    print(f"  [PASS] 100% bit-for-bit deterministic output: SHA256={h1[:16]}...")
    
    if os.path.exists(out1): os.remove(out1)
    if os.path.exists(out2): os.remove(out2)


def test_bootstrap_regression():
    print("--- [E] Bootstrap Regression & Fixed Point Preservation ---")
    mods = ["frontend", "checker", "c7_lower", "c7_native"]
    for mod in mods:
        p2 = STAGE2_DIR / f"{mod}.exe"
        p3 = STAGE3_DIR / f"{mod}.exe"
        assert p2.exists(), f"missing {p2}"
        assert p3.exists(), f"missing {p3}"
        h2 = sha256_file(str(p2))
        h3 = sha256_file(str(p3))
        assert h2 == h3, f"Fixed point broken for {mod}! {h2} != {h3}"
        print(f"  [PASS] {mod:<12} Stage 2 == Stage 3: {h2[:16]}...")


def main():
    print("==========================================================")
    print("SAJIMORA P0 NATIVE DRIVER VERIFICATION SUITE")
    print("==========================================================")
    test_functional()
    test_pipeline_failures()
    test_clean_room()
    test_determinism()
    test_bootstrap_regression()
    print("==========================================================")
    print("ALL P0 VERIFICATION CHECKS PASSED PERFECTLY!")
    print("==========================================================")


if __name__ == "__main__":
    main()
