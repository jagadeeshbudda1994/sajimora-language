#!/usr/bin/env python3
"""Executable evidence for the fixed 64-slot vector capacity.

Composes two probes against the frozen Component 7 source:
  A) 65 func_inst calls -> inst_count grows to 65 but the 65th instruction is
     not stored (expected result 3).
  B) vset at indices 0, 31, 32 and 63 -> all four writes are preserved
     (expected result 15), proving the nominal 64-slot behavior works and the
     limit is the absent index 64.
No Component 7 source is modified; the probe is generated in target/.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SJM = ROOT / "target" / "debug" / "sjm.exe"
SRC = ROOT / "sjm-core" / "codegen" / "pure_regalloc.sjm"
OUT = ROOT / "target" / "pure_backend"


PROBE_A = """to start application -> returns Int:
    let mutable f be make_empty_func()
    for k from 0 to 65:
        set f to func_inst(f, 0, 0, 0, 0, k, 0, 0, 0, 0, 0)
    let iv be f.imms
    let xs be iv.xs
    let last be xs[63]
    let ic be f.inst_count
    let mutable r be 0
    if ic == 65:
        set r to r + 2
    if last == 63:
        set r to r + 1
    return r
"""

PROBE_B = """to start application -> returns Int:
    let v0 be vset(zero_vec(), 0, 7)
    let v1 be vset(zero_vec(), 31, 31)
    let v2 be vset(zero_vec(), 32, 32)
    let v3 be vset(zero_vec(), 63, 63)
    let x0 be v0.xs
    let x1 be v1.xs
    let x2 be v2.xs
    let x3 be v3.xs
    let mutable r be 0
    if x0[0] == 7:
        set r to r + 1
    if x1[31] == 31:
        set r to r + 2
    if x2[32] == 32:
        set r to r + 4
    if x3[63] == 63:
        set r to r + 8
    return r
"""


def run_probe(name: str, body: str, expected: int) -> dict:
    source = SRC.read_text()
    i = source.rfind("to start application -> returns Int:")
    if i <= 0:
        raise SystemExit("Component 7 driver not found")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.sjm"
    path.write_text(source[:i] + body)
    exe = OUT / f"{name}.exe"
    b = subprocess.run([str(SJM), "build", str(path), "--output", str(exe), "--target", "standalone"], cwd=str(ROOT), capture_output=True, text=True)
    if b.returncode != 0:
        return {"name": name, "build_exit": b.returncode, "expected": expected, "actual": None, "ok": False}
    r = subprocess.run([str(exe)], cwd=str(ROOT))
    return {"name": name, "build_exit": 0, "expected": expected, "actual": r.returncode, "ok": r.returncode == expected}


def main() -> int:
    a = run_probe("capacity_64", PROBE_A, 3)
    b = run_probe("vset_high", PROBE_B, 15)
    print("capacity_64:", a)
    print("vset_high:", b)
    ok = a["ok"] and b["ok"]
    print("STATUS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
