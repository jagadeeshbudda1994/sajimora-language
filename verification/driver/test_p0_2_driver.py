"""
SAJIMORA P0.2 Comprehensive Native Compiler Driver Verification Suite
Tests all subcommands, negative scenarios, edge cases, space handling, and exit code propagation.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
TEST_CHILD_SJM = ROOT / "verification" / "driver" / "test_child.sjm"
TEST_SYNTAX_ERR = ROOT / "verification" / "driver" / "test_syntax_err.sjm"
TEST_TYPE_ERR = ROOT / "verification" / "driver" / "test_type_err.sjm"

def run_sajimora(*args, timeout=30):
    cmd = [str(SAJIMORA_EXE)] + list(args)
    proc = subprocess.run(
        cmd,
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout
    )
    return proc.returncode, proc.stdout, proc.stderr

def test_p0_2():
    print("=" * 60)
    print("SAJIMORA P0.2 NATIVE DRIVER INTEGRATION & EDGE TEST SUITE")
    print("=" * 60)

    assert SAJIMORA_EXE.exists(), f"Driver binary not found: {SAJIMORA_EXE}"
    print(f"[OK] Found driver executable: {SAJIMORA_EXE} ({SAJIMORA_EXE.stat().st_size} bytes)")

    # 1. sajimora version
    rc, out, err = run_sajimora("version")
    assert rc == 0, f"version failed with rc={rc}"
    assert "Sajimora Native Toolchain" in out, f"Unexpected version out: {out}"
    print("[PASS] sajimora version")

    # 2. sajimora help
    rc, out, err = run_sajimora("help")
    assert rc == 0, f"help failed with rc={rc}"
    assert "Usage:" in out, f"Unexpected help out: {out}"
    print("[PASS] sajimora help")

    # 3. sajimora --help
    rc, out, err = run_sajimora("--help")
    assert rc == 0, f"--help failed with rc={rc}"
    assert "Usage:" in out, f"Unexpected --help out: {out}"
    print("[PASS] sajimora --help")

    # 4. sajimora doctor
    rc, out, err = run_sajimora("doctor")
    assert rc == 0, f"doctor failed with rc={rc}"
    assert "All native compiler stages ready" in out, f"Doctor check failed: {out}"
    print("[PASS] sajimora doctor")

    # 5. Empty args -> prints usage (rc=0)
    rc, out, err = run_sajimora()
    assert rc == 0, f"Empty args expected rc=0, got {rc}"
    assert "Usage:" in out, f"Expected usage on empty args: {out}"
    print("[PASS] empty args -> rc=0 and usage displayed")

    # 6. Unknown command
    rc, out, err = run_sajimora("unknown_command_xyz")
    assert rc == 1, f"Unknown command expected rc=1, got {rc}"
    assert "Unknown command" in out, f"Expected unknown command message: {out}"
    print("[PASS] unknown command -> rc=1 and error displayed")

    # 7. Missing source file for build
    rc, out, err = run_sajimora("build")
    assert rc == 1, f"build without file expected rc=1, got {rc}"
    assert "Usage:" in out, f"Expected usage: {out}"
    print("[PASS] build without file -> rc=1")

    # 8. Missing source file for check
    rc, out, err = run_sajimora("check")
    assert rc == 1, f"check without file expected rc=1, got {rc}"
    print("[PASS] check without file -> rc=1")

    # 9. Missing source file for compile
    rc, out, err = run_sajimora("compile")
    assert rc == 1, f"compile without file expected rc=1, got {rc}"
    print("[PASS] compile without file -> rc=1")

    # 10. Missing source file for run
    rc, out, err = run_sajimora("run")
    assert rc == 1, f"run without file expected rc=1, got {rc}"
    print("[PASS] run without file -> rc=1")

    # 11. Nonexistent source file
    rc, out, err = run_sajimora("build", "nonexistent_source_file_987654.sjm")
    assert rc == 1, f"Nonexistent source expected rc=1, got {rc}"
    assert "Source file not found" in out, f"Expected nonexistent error: {out}"
    print("[PASS] nonexistent source file -> rc=1")

    # 12. Invalid compile flag
    rc, out, err = run_sajimora("compile", str(TEST_CHILD_SJM), "-x", "out.exe")
    assert rc == 1, f"Invalid compile flag expected rc=1, got {rc}"
    assert "Expected '-o' flag" in out, f"Expected invalid flag error: {out}"
    print("[PASS] compile invalid flag -> rc=1")

    # 13. Missing compile output
    rc, out, err = run_sajimora("compile", str(TEST_CHILD_SJM), "-o")
    assert rc == 1, f"compile missing output path expected rc=1, got {rc}"
    print("[PASS] compile missing output path -> rc=1")

    # 14. Syntax error in source
    TEST_SYNTAX_ERR.write_text("to start application with syntax error { [[[", encoding="utf-8")
    try:
        rc, out, err = run_sajimora("build", str(TEST_SYNTAX_ERR))
        assert rc != 0, f"Syntax error expected failure, got rc={rc}"
        assert "Frontend parsing error" in out, f"Expected frontend failure message: {out}"
        print(f"[PASS] syntax error rejected at Stage 1 (rc={rc})")
    finally:
        if TEST_SYNTAX_ERR.exists():
            TEST_SYNTAX_ERR.unlink()

    # 15. Semantic type error in source
    TEST_TYPE_ERR.write_text('to start application -> returns Int:\n    return "string_not_int"\n', encoding="utf-8")
    try:
        rc, out, err = run_sajimora("build", str(TEST_TYPE_ERR))
        assert rc != 0, f"Type error expected failure, got rc={rc}"
        assert "Semantic type check error" in out, f"Expected pipeline failure: {out}"
        print(f"[PASS] semantic error rejected in pipeline (rc={rc})")
    finally:
        if TEST_TYPE_ERR.exists():
            TEST_TYPE_ERR.unlink()

    # 16. Happy path check
    rc, out, err = run_sajimora("check", str(TEST_CHILD_SJM))
    assert rc == 0, f"check failed: {out}\n{err}"
    assert "Check passed" in out, f"Expected check success: {out}"
    print("[PASS] sajimora check")

    # 17. Happy path build
    built_exe = ROOT / "test_child.exe"
    if built_exe.exists():
        built_exe.unlink()
    rc, out, err = run_sajimora("build", str(TEST_CHILD_SJM))
    assert rc == 0, f"build failed: {out}\n{err}"
    assert built_exe.exists(), f"Output binary {built_exe} was not produced"
    assert built_exe.stat().st_size > 0, "Built binary is empty"
    print(f"[PASS] sajimora build produced {built_exe.name} ({built_exe.stat().st_size} bytes)")

    # 18. Verify built binary execution
    proc = subprocess.run([str(built_exe)], capture_output=True)
    assert proc.returncode == 42, f"Built binary returned {proc.returncode}, expected 42"
    print(f"[PASS] built binary executed directly with exit code 42")
    built_exe.unlink()

    # 19. Happy path compile with spaces in output path
    custom_out = ROOT / "verification" / "driver" / "space test output.exe"
    if custom_out.exists():
        custom_out.unlink()
    rc, out, err = run_sajimora("compile", str(TEST_CHILD_SJM), "-o", str(custom_out))
    assert rc == 0, f"compile with spaces failed: {out}\n{err}"
    assert custom_out.exists(), f"Custom output binary {custom_out} was not produced"
    print(f"[PASS] sajimora compile with spaces in destination path produced {custom_out.name}")

    # 20. Verify space-path binary execution
    proc = subprocess.run([str(custom_out)], capture_output=True)
    assert proc.returncode == 42, f"Space-path binary returned {proc.returncode}, expected 42"
    print(f"[PASS] space-path binary executed directly with exit code 42")
    custom_out.unlink()

    # 21. Happy path run (exit code propagation)
    rc, out, err = run_sajimora("run", str(TEST_CHILD_SJM))
    assert rc == 42, f"run command returned {rc}, expected 42 from child process!"
    print(f"[PASS] sajimora run transparently propagated child exit code 42 to driver exit code!")

    print("=" * 60)
    print("ALL 21 SAJIMORA P0.2 DRIVER INTEGRATION TESTS PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    test_p0_2()
