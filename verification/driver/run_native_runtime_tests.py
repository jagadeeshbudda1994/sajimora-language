#!/usr/bin/env python3
"""Dedicated verification harness for native runtime capabilities:
- Capability A: Command-line arguments (host_argc, host_arg)
- Capability B: Native process management (host_spawn, host_wait, host_process_exit_code, host_close_process)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"
BUILD = ROOT / "target" / "frontend"

STAGES = [
    ("frontend", BUILD / "frontend.exe"),
    ("checker", BUILD / "checker.exe"),
    ("c7_lower", BUILD / "c7_lower.exe"),
    ("c7_native", BUILD / "c7_native.exe"),
]


def compile_sjm(source_path: Path, output_exe: Path) -> bool:
    FRONTEND_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)

    input_file = FRONTEND_WORK / "input.sjm"
    shutil.copyfile(source_path, input_file)

    native_exe = C7_WORK / "native.exe"
    for stale in (native_exe, C7_WORK / "c7_diag.txt", C7_WORK / "native_diag.txt", C7_WORK / "c7ir.txt"):
        if stale.exists():
            stale.unlink()

    for stage_name, exe in STAGES:
        p = subprocess.run([str(exe)], cwd=str(ROOT), capture_output=True, text=True)
        if p.returncode != 0:
            print(f"Stage {stage_name} failed on {source_path}: code {p.returncode}")
            return False

    if not native_exe.exists():
        print("native.exe was not created!")
        return False

    output_exe.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(native_exe, output_exe)
    return True


def main() -> int:
    print("=== Sajimora P0.1 Native Runtime Capability Verification ===")
    out_dir = ROOT / "verification" / "driver" / "bin"
    out_dir.mkdir(parents=True, exist_ok=True)

    child_sjm = ROOT / "verification" / "driver" / "test_child.sjm"
    child_exe = out_dir / "test_child.exe"
    driver_sjm = ROOT / "verification" / "driver" / "test_native_runtime.sjm"
    driver_exe = out_dir / "test_native_runtime.exe"

    print("Step 1: Compiling test_child.sjm through 4-stage native compiler pipeline...")
    if not compile_sjm(child_sjm, child_exe):
        print("FAIL: test_child compilation failed")
        return 1
    print(f"PASS: Compiled {child_exe.relative_to(ROOT)}")

    print("Step 2: Compiling test_native_runtime.sjm through 4-stage native compiler pipeline...")
    if not compile_sjm(driver_sjm, driver_exe):
        print("FAIL: test_native_runtime compilation failed")
        return 1
    print(f"PASS: Compiled {driver_exe.relative_to(ROOT)}")

    print("Step 3: Executing test_native_runtime.exe with arguments...")
    cmd = [str(driver_exe), "arg1", "arg two with spaces", "arg3"]
    p = subprocess.run(cmd, cwd=str(out_dir), capture_output=True, text=True)
    print(f"Process exited with code: {p.returncode}")
    if p.returncode == 0:
        print("PASS: test_native_runtime executed all assertions successfully!")
    else:
        print(f"FAIL: test_native_runtime failed with code {p.returncode}")
        return 1

    print("=== All Native Runtime Capability Tests PASSED ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
