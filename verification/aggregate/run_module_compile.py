#!/usr/bin/env python3
"""Compile the real Sajimora compiler modules with the C7 pipeline.

For each module this records, without interpretation or substitution:

  source -> frontend.exe -> checker.exe -> c7_lower.exe -> c7_native.exe

and, when lowering succeeds and produces STATUS 0, the native artifact size.
Exit codes and diagnostics are recorded verbatim; a timeout or non-zero stage
is reported as BLOCKED with its exact step. No success is inferred from a
stage merely starting.

Usage:
  python verification/aggregate/run_module_compile.py [--modules frontend,checker,...]
                                                       [--timeout 900] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FRONTEND_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"
BUILD = ROOT / "target" / "frontend"

MODULES = {
    "frontend": ROOT / "sjm-core" / "frontend" / "frontend.sjm",
    "checker": ROOT / "sjm-core" / "frontend" / "checker.sjm",
    "lowerer": ROOT / "sjm-core" / "frontend" / "lowerer.sjm",
    "c7_lower": ROOT / "sjm-core" / "frontend" / "c7_lower.sjm",
    "c7_native": ROOT / "sjm-core" / "frontend" / "c7_native.sjm",
    "c7_exec": ROOT / "sjm-core" / "frontend" / "c7_exec.sjm",
}

STAGES = [
    ("parser", BUILD / "frontend.exe"),
    ("checker", BUILD / "checker.exe"),
    ("c7_lower", BUILD / "c7_lower.exe"),
    ("c7_native", BUILD / "c7_native.exe"),
]


def run(exe: Path, timeout: int) -> dict:
    start = time.time()
    try:
        p = subprocess.run([str(exe)], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)
        return {
            "exit": p.returncode,
            "seconds": round(time.time() - start, 2),
            "stderr_tail": (p.stderr or "")[-300:],
            "timeout": False,
        }
    except subprocess.TimeoutExpired:
        return {"exit": None, "seconds": round(time.time() - start, 2), "stderr_tail": "", "timeout": True}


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


def compile_module(name: str, src: Path, timeout: int, missing: list[str]) -> dict:
    result: dict = {"module": name, "source": str(src.relative_to(ROOT)), "stages": {}}
    if not src.exists():
        result["blocked"] = "source missing"
        missing.append(str(src))
        return result

    FRONTEND_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, FRONTEND_WORK / "input.sjm")

    native = C7_WORK / "native.exe"
    if native.exists():
        native.unlink()
    for stale in ("c7ir.txt", "c7_diag.txt", "native_diag.txt", "native_meta.txt"):
        p = C7_WORK / stale
        if p.exists():
            p.unlink()

    for stage, exe in STAGES:
        if not exe.exists():
            result["blocked"] = f"{stage} executable missing"
            missing.append(str(exe))
            return result
        r = run(exe, timeout)
        result["stages"][stage] = r
        if r["timeout"]:
            result["blocked"] = f"{stage} timeout after {timeout}s"
            return result
        if r["exit"] != 0:
            result["blocked"] = f"{stage} exit {r['exit']}"
            result["diag"] = {
                "frontend": read_status(FRONTEND_WORK / "diag.txt"),
                "checker": read_status(FRONTEND_WORK / "type_diag.txt"),
                "c7_lower": read_status(C7_WORK / "c7_diag.txt"),
                "c7_native": read_status(C7_WORK / "native_diag.txt"),
            }
            return result

    result["c7_diag"] = read_status(C7_WORK / "c7_diag.txt")
    result["native_diag"] = read_status(C7_WORK / "native_diag.txt")
    result["native_artifact"] = native.stat().st_size if native.exists() else None
    ir = C7_WORK / "c7ir.txt"
    result["ir_bytes"] = ir.stat().st_size if ir.exists() else None
    if result["native_artifact"] is None:
        result["blocked"] = "native artifact missing"
    elif result["native_diag"] != 0:
        result["blocked"] = "native diagnostic STATUS != 0"
    else:
        result["blocked"] = None
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modules", default="frontend,checker,lowerer,c7_lower")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--json", default=str(ROOT / "verification" / "aggregate" / "module_compile.json"))
    args = ap.parse_args()

    names = [m.strip() for m in args.modules.split(",") if m.strip()]
    unknown = [m for m in names if m not in MODULES]
    if unknown:
        print(f"unknown modules: {unknown}")
        return 2

    missing: list[str] = []
    results = []
    for name in names:
        print(f"== {name} ==")
        r = compile_module(name, MODULES[name], args.timeout, missing)
        for stage, s in r["stages"].items():
            status = "timeout" if s["timeout"] else f"exit {s['exit']}"
            print(f"  {stage:9s} {status:10s} {s['seconds']:7.2f}s")
        print(f"  c7_diag={r.get('c7_diag')} native_diag={r.get('native_diag')} "
              f"ir={r.get('ir_bytes')} exe={r.get('native_artifact')}")
        print(f"  result: {'BLOCKED: ' + r['blocked'] if r.get('blocked') else 'COMPILED'}")
        results.append(r)

    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "modules": results,
        "compiled": [r["module"] for r in results if not r.get("blocked")],
        "blocked": {r["module"]: r.get("blocked") for r in results if r.get("blocked")},
        "missing_tools": missing,
    }
    out = Path(args.json)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\ncompiled: {report['compiled']}")
    print(f"blocked: {report['blocked']}")
    print(f"evidence: {out}")
    return 0 if not missing else 2


if __name__ == "__main__":
    sys.exit(main())
