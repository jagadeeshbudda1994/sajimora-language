#!/usr/bin/env python3
"""Rebuild Stage 2 and Stage 3 compiler modules and verify fixed-point convergence."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE1_DIR = ROOT / "target" / "frontend"
STAGE2_DIR = ROOT / "verification" / "bootstrap" / "stage2"
STAGE3_DIR = ROOT / "verification" / "bootstrap" / "stage3"

FE_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"

MODULES = [
    ("frontend", ROOT / "sjm-core" / "frontend" / "frontend.sjm"),
    ("checker", ROOT / "sjm-core" / "frontend" / "checker.sjm"),
    ("c7_lower", ROOT / "sjm-core" / "frontend" / "c7_lower.sjm"),
    ("c7_native", ROOT / "sjm-core" / "frontend" / "c7_native.sjm"),
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compile_with_stage(compiler_dir: Path, source_path: Path, output_exe: Path) -> tuple[bool, float]:
    FE_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)

    input_file = FE_WORK / "input.sjm"
    shutil.copyfile(source_path, input_file)

    native_exe = C7_WORK / "native.exe"
    for stale in (native_exe, C7_WORK / "c7_diag.txt", C7_WORK / "native_diag.txt", C7_WORK / "c7ir.txt"):
        if stale.exists():
            stale.unlink()

    t0 = time.perf_counter()
    for name in ["frontend", "checker", "c7_lower", "c7_native"]:
        exe = compiler_dir / f"{name}.exe"
        p = subprocess.run([str(exe)], cwd=str(ROOT), capture_output=True, text=True)
        if p.returncode != 0:
            print(f"FAILED: {name}.exe exited with {p.returncode}")
            return False, 0.0

    duration = time.perf_counter() - t0
    if not native_exe.exists():
        print("FAILED: native.exe was not created")
        return False, 0.0

    output_exe.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(native_exe, output_exe)
    return True, duration


def main() -> int:
    print("=================================================================")
    print("SAJIMORA FIXED-POINT CONVERGENCE: STAGE 1 -> STAGE 2 -> STAGE 3")
    print("=================================================================")

    # 1. Compile Stage 2 using Stage 1
    print("\n--- Compiling Stage 2 (using Stage 1 compiler) ---")
    s2_hashes = {}
    for name, src in MODULES:
        dst = STAGE2_DIR / f"{name}.exe"
        ok, dur = compile_with_stage(STAGE1_DIR, src, dst)
        if not ok:
            print(f"FAIL compiling Stage 2 {name}")
            return 1
        h = sha256(dst)
        s2_hashes[name] = h
        print(f"  Stage 2 {name:10}: {dur:.2f}s | {h[:16]}... ({dst.stat().st_size} bytes)")

    # 2. Compile Stage 3 using Stage 2
    print("\n--- Compiling Stage 3 (using Stage 2 compiler) ---")
    s3_hashes = {}
    for name, src in MODULES:
        dst = STAGE3_DIR / f"{name}.exe"
        ok, dur = compile_with_stage(STAGE2_DIR, src, dst)
        if not ok:
            print(f"FAIL compiling Stage 3 {name}")
            return 1
        h = sha256(dst)
        s3_hashes[name] = h
        print(f"  Stage 3 {name:10}: {dur:.2f}s | {h[:16]}... ({dst.stat().st_size} bytes)")

    # 3. Fixed point comparison
    print("\n--- Fixed-Point Verification (Stage 2 == Stage 3) ---")
    all_match = True
    for name, _ in MODULES:
        match = (s2_hashes[name] == s3_hashes[name])
        status = "BIT-FOR-BIT IDENTICAL" if match else "MISMATCH"
        print(f"  {name:10}: {status} (s2={s2_hashes[name][:16]} s3={s3_hashes[name][:16]})")
        if not match:
            all_match = False

    if all_match:
        print("\nSUCCESS: Stage 2 -> Stage 3 Fixed-Point Verified Bit-for-Bit!")
        return 0
    else:
        print("\nFAIL: Stage 2 and Stage 3 diverged.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
