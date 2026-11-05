#!/usr/bin/env python3
"""Phase 0 semantics through the native artifact pipeline.

Runs the Phase 0 fixtures through parser -> checker -> c7_lower -> c7_native
and executes the generated .exe, comparing against Stage 0 and the expected
value. Checker-rejected fixtures must fail before lowering.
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
C7 = ROOT / "verification" / "pure_backend" / "work"
OUT = ROOT / "PHASE0-NATIVE-EVIDENCE.json"
STAGES = [ROOT / "target" / "frontend" / "frontend.exe",
          ROOT / "target" / "frontend" / "checker.exe",
          ROOT / "target" / "frontend" / "c7_lower.exe",
          ROOT / "target" / "frontend" / "c7_native.exe"]

CASES = {
    "assoc_chain.sjm": 8,
    "assoc_mixed.sjm": 10,
    "precedence.sjm": 7,
    "paren.sjm": 10,
    "not_cmp_true.sjm": 0,
    "not_cmp_false.sjm": 1,
    "not_boolvar_true.sjm": 0,
    "not_boolvar_false.sjm": 1,
    "bool_local.sjm": 1,
    "break_good.sjm": 12,
}


def run(cmd, timeout=300):
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)


def program_exit(text):
    m = re.search(r"Exit Status Code:\s*(-?\d+)", text)
    return int(m.group(1)) if m else None


def main() -> int:
    results = []
    ok = True
    for name, expected in CASES.items():
        shutil.copyfile(FIX / name, WORK / "input.sjm")
        stages = {}
        for st in STAGES:
            p = run([st])
            stages[st.stem] = p.returncode
            if p.returncode != 0:
                break
        native = None
        if stages.get("c7_native") == 0:
            native = subprocess.run([str(C7 / "native.exe")], capture_output=True, timeout=120).returncode
        ref = run([SJM, "run", FIX / name])
        rex = program_exit((ref.stdout or "") + (ref.stderr or ""))
        passed = native == expected and rex == expected
        ok = ok and passed
        results.append({"file": name, "expected": expected, "native": native,
                        "stage0": rex, "stages": stages, "ok": passed})
        print(("PASS" if passed else "FAIL"), name, "native", native, "stage0", rex, "expected", expected)

    for name in ("break_bad.sjm", "continue_bad.sjm"):
        shutil.copyfile(FIX / name, WORK / "input.sjm")
        p = run([STAGES[0]])
        c = run([STAGES[1]]) if p.returncode == 0 else None
        rejected = p.returncode == 0 and c is not None and c.returncode == 3
        ok = ok and rejected
        results.append({"file": name, "parser": p.returncode,
                        "checker": None if c is None else c.returncode,
                        "rejected": rejected, "ok": rejected})
        print(("PASS" if rejected else "FAIL"), name, "checker rejection")

    OUT.write_text(json.dumps({
        "schema": "sajimora-phase0-native-v1",
        "results": results,
        "all_pass": ok,
        "note": "not <Int> is rejected explicitly by the typed C7 checker (logical not is Bool-only); Stage 0's textual HIR accepts it as == 0. Bool/comparison not is tested end-to-end.",
    }, indent=2), encoding="utf-8")
    print("STATUS:", "PASS" if ok else "FAIL")
    print("evidence:", OUT)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
