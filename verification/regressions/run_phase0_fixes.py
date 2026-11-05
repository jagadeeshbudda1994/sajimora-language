#!/usr/bin/env python3
"""Independent regressions for the three bounded Phase 0 correctness fixes.

1. Chained subtraction is left-associative in the Stage 0 expression parser.
2. Unary `not` has defined truth-table semantics.
3. The frontend checker rejects `break`/`continue` outside a loop.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SJM = ROOT / "target" / "debug" / "sjm.exe"
FIX = ROOT / "verification" / "regressions" / "phase0"
WORK = ROOT / "verification" / "frontend" / "work"
OUT = ROOT / "target" / "regressions"
EVIDENCE = ROOT / "PHASE0-CORRECTNESS-EVIDENCE.json"


def run(cmd, timeout=300):
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)


def exit_code(text: str):
    m = re.search(r"Exit Status Code:\s*(-?\d+)", text)
    return int(m.group(1)) if m else None


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    builds = {}
    for name, src in (("parser", "frontend.sjm"), ("checker", "checker.sjm")):
        exe = OUT / f"{name}.exe"
        p = run([SJM, "build", ROOT / "sjm-core" / "frontend" / src, "--output", exe, "--target", "standalone"])
        builds[name] = {"exit": p.returncode, "exe": str(exe)}
        if p.returncode != 0:
            print(f"FAIL: build {name}")
            return 2

    cases = [
        ("assoc_chain.sjm", 8, "10 - 1 - 1 is (10 - 1) - 1"),
        ("assoc_mixed.sjm", 10, "10 - 1 + 1 is (10 - 1) + 1"),
        ("precedence.sjm", 7, "multiplication binds tighter than addition"),
        ("paren.sjm", 10, "parentheses still override associativity"),
        ("not_zero.sjm", 1, "not 0 is true"),
        ("not_one.sjm", 0, "not 1 is false"),
        ("not_cmp_true.sjm", 0, "not (1 < 2) is false"),
        ("not_cmp_false.sjm", 1, "not (1 > 2) is true"),
        ("not_boolvar_true.sjm", 0, "not true-variable is false"),
        ("not_boolvar_false.sjm", 1, "not false-variable is true"),
        ("bool_local.sjm", 1, "Boolean local used directly in a condition"),
        ("break_good.sjm", 12, "break/continue inside a loop still work"),
    ]
    results = []
    ok = True
    for name, expected, note in cases:
        p = run([SJM, "run", FIX / name], timeout=300)
        got = exit_code((p.stdout or "") + (p.stderr or ""))
        passed = p.returncode == 0 and got == expected
        ok = ok and passed
        results.append({"file": name, "expected": expected, "actual": got, "ok": passed, "note": note})
        print(("PASS" if passed else "FAIL"), name, "expected", expected, "got", got)

    for name in ("break_bad.sjm", "continue_bad.sjm"):
        shutil.copyfile(FIX / name, WORK / "input.sjm")
        p = run([OUT / "parser.exe"])
        c = run([OUT / "checker.exe"]) if p.returncode == 0 else None
        rejected = p.returncode == 0 and c is not None and c.returncode == 3
        ok = ok and rejected
        results.append({
            "file": name,
            "parser_exit": p.returncode,
            "checker_exit": None if c is None else c.returncode,
            "ok": rejected,
            "note": "break/continue outside a loop rejected by the checker",
        })
        print(("PASS" if rejected else "FAIL"), name, "parser", p.returncode, "checker", None if c is None else c.returncode)

    EVIDENCE.write_text(json.dumps({
        "schema": "sajimora-phase0-correctness-v1",
        "builds": builds,
        "results": results,
        "all_pass": ok,
    }, indent=2), encoding="utf-8")
    print("STATUS:", "PASS" if ok else "FAIL")
    print("evidence:", EVIDENCE)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
