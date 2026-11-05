#!/usr/bin/env python3
"""Execute record fixtures natively through the real C7 pipeline.

Pipeline per fixture:
  source -> frontend.exe -> checker.exe -> c7_lower.exe -> c7_native.exe
         -> verification/pure_backend/work/native.exe

Asserts the native process exit code against an independently stated expected
value, and compares with the Stage 0 JIT where Stage 0 accepts the source.
Every fixture must lower with STATUS 0 and produce an artifact.

Usage: python verification/aggregate/record/run_record_native_tests.py [--skip-build]
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIXTURES = HERE / "fixtures"
FRONTEND_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"
BUILD = ROOT / "target" / "frontend"

STAGES = [
    ("frontend", ROOT / "sjm-core" / "frontend" / "frontend.sjm", BUILD / "frontend.exe"),
    ("checker", ROOT / "sjm-core" / "frontend" / "checker.sjm", BUILD / "checker.exe"),
    ("c7_lower", ROOT / "sjm-core" / "frontend" / "c7_lower.sjm", BUILD / "c7_lower.exe"),
    ("c7_native", ROOT / "sjm-core" / "frontend" / "c7_native.sjm", BUILD / "c7_native.exe"),
]

# fixture -> (expected native exit, independently derived semantics, Stage 0 gap)
CASES = {
    "one_field": (7, "r.a with a=7", None),
    "many_fields": (24, "r.f24 with f24=24", None),
    "params_returns": (30, "sum_pair(make_pair(10,20)) = 10+20", None),
    "assignment": (9, "set a to b; a.value = b.value = 9", None),
    "nested": (2, "o.mid.inner.y with y=2", "Stage 0 cannot parse nested literal/member chain"),
}

STATUS_RE = re.compile(r"Exit Status Code:\s*(-?\d+)")


def find_sjm() -> Path:
    env = os.environ.get("SJM_EXE")
    cands = [Path(env)] if env else []
    cands.append(ROOT / "target" / "debug" / "sjm.exe")
    for c in cands:
        if c.exists():
            return c
    raise SystemExit("sjm.exe not found; pass SJM_EXE=<path>")


def run(cmd, timeout=600):
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)


def build_stages(sjm: Path, skip: bool) -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    for name, src, exe in STAGES:
        if skip and exe.exists():
            print(f"build {name}: SKIPPED")
            continue
        p = run([sjm, "build", src, "--output", exe, "--target", "standalone"])
        if p.returncode != 0 or not exe.exists():
            raise SystemExit(f"build {name} failed (exit {p.returncode})")
        print(f"build {name}: ok")


def read_status(path: Path) -> int | None:
    if not path.exists():
        return None
    parts = path.read_text(encoding="utf-8").split()
    if len(parts) >= 2 and parts[0] == "STATUS":
        try:
            return int(parts[1])
        except ValueError:
            return None
    return None


def stage0_exit(sjm: Path, fixture: Path) -> int | None:
    p = run([sjm, "run", fixture])
    m = STATUS_RE.search((p.stdout or "") + (p.stderr or ""))
    return int(m.group(1)) if m else None


def check(name: str, sjm: Path) -> dict:
    expected, why, gap = CASES[name]
    FRONTEND_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)
    native = C7_WORK / "native.exe"
    for stale in (native, C7_WORK / "c7_diag.txt", C7_WORK / "native_diag.txt", C7_WORK / "c7ir.txt"):
        if stale.exists():
            stale.unlink()
    shutil.copyfile(FIXTURES / f"{name}.sjm", FRONTEND_WORK / "input.sjm")

    exits = {}
    for stage, _src, exe in STAGES:
        p = run([exe])
        exits[stage] = p.returncode
        if p.returncode != 0:
            return {"name": name, "ok": False, "reason": f"{stage} exit {p.returncode}", "exits": exits}

    status = read_status(C7_WORK / "c7_diag.txt")
    native_status = read_status(C7_WORK / "native_diag.txt")
    if status != 0 or native_status != 0:
        return {"name": name, "ok": False, "reason": f"diag c7={status} native={native_status}", "exits": exits}
    if not native.exists():
        return {"name": name, "ok": False, "reason": "native artifact missing", "exits": exits}

    n = run([native], timeout=300)
    s0 = stage0_exit(sjm, FIXTURES / f"{name}.sjm")
    native_ok = n.returncode == expected
    if gap:
        stage0_ok = s0 != expected  # documented Stage 0 gap: must not silently pass
    else:
        stage0_ok = s0 == expected
    ok = native_ok and stage0_ok
    return {
        "name": name,
        "ok": ok,
        "why": why,
        "expected": expected,
        "native_exit": n.returncode,
        "stage0_exit": s0,
        "stage0_gap": gap,
        "exits": exits,
        "artifact": native.stat().st_size,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    args = ap.parse_args()
    sjm = find_sjm()
    print(f"sjm: {sjm}")
    build_stages(sjm, args.skip_build)

    failures = 0
    for name in CASES:
        try:
            r = check(name, sjm)
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {name}: {exc}")
            failures += 1
            continue
        if r["ok"]:
            print(
                f"PASS {name}: native={r['native_exit']} expected={r['expected']} "
                f"stage0={r['stage0_exit']} artifact={r['artifact']} ({r.get('why')})"
            )
        else:
            print(f"FAIL {name}: {r}")
            failures += 1

    print(f"\n{len(CASES)} fixtures, {failures} failure(s)")
    print("STATUS:", "PASS" if failures == 0 else "FAIL")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
