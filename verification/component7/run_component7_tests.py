#!/usr/bin/env python3
"""Executable + mutation tests for Component 7 (pure_regalloc.sjm).

Read-only with respect to the repository: every mutated module is written to a
temporary directory. Run from the repository root:

    python verification/component7/run_component7_tests.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SJM = os.path.join(ROOT, "target", "debug", "sjm.exe")
MODULE = os.path.join(ROOT, "sjm-core", "codegen", "pure_regalloc.sjm")
EXPECTED_MASK = (1 << 20) - 1


def run_module(path):
    proc = subprocess.run(
        [SJM, "run", path], cwd=ROOT, capture_output=True, text=True, timeout=300
    )
    text = proc.stdout + proc.stderr
    match = re.search(r"Exit Status Code:\s+(-?\d+)", text)
    if not match:
        return None, text.strip()[-400:]
    return int(match.group(1)), text.strip()[-400:]


def check_module(path):
    proc = subprocess.run(
        [SJM, "check", path], cwd=ROOT, capture_output=True, text=True, timeout=300
    )
    return proc.returncode, (proc.stdout + proc.stderr).strip()[-400:]


def build_and_run(path, workdir):
    exe = os.path.join(workdir, "component7.exe")
    proc = subprocess.run(
        [SJM, "build", path, "-o", exe], cwd=workdir, capture_output=True, text=True, timeout=600
    )
    if proc.returncode != 0 or not os.path.exists(exe):
        return None, (proc.stdout + proc.stderr).strip()[-400:]
    run = subprocess.run([exe], capture_output=True, text=True, timeout=300)
    return run.returncode, (run.stdout + run.stderr).strip()[-200:]


MUTATIONS = [
    (
        "branch polarity Jne -> Je",
        "set cc to emit(cc, 16, 0, 0, imm)",
        "set cc to emit(cc, 15, 0, 0, imm)",
    ),
    (
        "spill slot stride 8 -> 4",
        "return cc * 8 + sl * 8",
        "return cc * 8 + sl * 4",
    ),
    (
        "frame pad removed",
        "let frame be local + pad",
        "let frame be local",
    ),
    (
        "division lowered to subtraction",
        "set cc to emit(cc, 24, 0, dr, 0)",
        "set cc to emit(cc, 5, 0, dr, 0)",
    ),
    (
        "unsupported opcode becomes a move",
        "if op == 99:\n        set cc to code_invalid(cc)",
        "if op == 99:\n        set cc to emit(cc, 0, 0, 0, 0)",
    ),
    (
        "liveness drops live-out",
        "if live_in(lv, s1, v) == 1:\n                            set ovv to 1",
        "if live_in(lv, s1, v) == 2:\n                            set ovv to 1",
    ),
    (
        "prologue pushes rsp instead of rbp",
        "set c to emit(c, 19, 0, 15, 0)",
        "set c to emit(c, 19, 0, 14, 0)",
    ),
    (
        "return move reversed",
        "set cc to emit(cc, 0, 0, p, 0)\n        set cc to emit_epilogue(a, cc)",
        "set cc to emit(cc, 0, p, 0, 0)\n        set cc to emit_epilogue(a, cc)",
    ),
]


def main():
    if not os.path.exists(SJM):
        print("FAIL: Stage 0 host compiler not found at", SJM)
        return 1

    failures = []
    code, detail = check_module(MODULE)
    print("check:", code, detail.splitlines()[-1] if detail else "")
    if code != 0:
        failures.append("sjm check")

    got, detail = run_module(MODULE)
    print("baseline JIT exit status:", got, "(expected", EXPECTED_MASK, ")")
    if got != EXPECTED_MASK:
        failures.append("baseline executable tests")

    with tempfile.TemporaryDirectory(prefix="component7-") as workdir:
        source = open(MODULE, encoding="utf-8").read()
        for name, old, new in MUTATIONS:
            count = source.count(old)
            print(f"mutation [{name}]: pattern count = {count}", end=" ... ")
            if count != 1:
                print("NOT APPLIED")
                failures.append(name + " (pattern)")
                continue
            mutated = source.replace(old, new)
            path = os.path.join(workdir, "mutant.sjm")
            open(path, "w", encoding="utf-8").write(mutated)
            mutated_code, _ = run_module(path)
            if mutated_code is None:
                print("detected (compilation/execution error)")
            elif mutated_code != EXPECTED_MASK:
                print("detected (exit status", mutated_code, ")")
            else:
                print("NOT DETECTED")
                failures.append(name)

        native_code, detail = build_and_run(MODULE, workdir)
        print("Stage 0 AOT exit:", native_code, "(expected", EXPECTED_MASK, ")")
        native_blocked = native_code != EXPECTED_MASK

    print()
    if failures:
        print("FAIL: Component 7 gate:", len(failures), "problem(s)")
        for item in failures:
            print(" -", item)
        return 1
    print("PASS: Component 7 JIT execution +", len(MUTATIONS), "mutations detected")
    if native_blocked:
        print("BLOCKED: Stage 0 AOT (Rust/Cranelift) diverges on this module;")
        print("         native PE acceptance cannot be claimed. See remediation report.")
        return 2
    print("PASS: Stage 0 AOT native executable matches the JIT result")
    return 0


if __name__ == "__main__":
    sys.exit(main())
