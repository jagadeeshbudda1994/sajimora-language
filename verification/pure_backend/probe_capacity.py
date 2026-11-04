#!/usr/bin/env python3
"""Executable boundary evidence for dynamically sized Component 7 storage.

Each probe composes the Component 7 library with a generated driver, builds a
native executable through the Stage 0 host compiler, and returns a bitmask of
independent checks. The probes cross the former 64-slot boundary at 64, 65,
128, 256 and 1,000 instructions and also exercise dynamic vregs and blocks.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SJM = ROOT / "target" / "debug" / "sjm.exe"
SRC = ROOT / "sjm-core" / "codegen" / "pure_regalloc.sjm"
OUT = ROOT / "target" / "pure_backend"
EVIDENCE = ROOT / "C7-CAPACITY-EVIDENCE.json"


def compose(body: str) -> str:
    source = SRC.read_text(encoding="utf-8")
    i = source.index("# -------------------------------------------------------------------------\n# Assertions.")
    return source[:i] + body


def run_probe(name: str, body: str, expected: int) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.sjm"
    path.write_text(compose(body), encoding="utf-8")
    exe = OUT / f"{name}.exe"
    b = subprocess.run(
        [str(SJM), "build", str(path), "--output", str(exe), "--target", "standalone"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=600,
    )
    if b.returncode != 0:
        return {"name": name, "expected": expected, "actual": None, "ok": False,
                "error": ((b.stdout or "") + (b.stderr or ""))[-500:]}
    r = subprocess.run([str(exe)], cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    return {"name": name, "expected": expected, "actual": r.returncode, "ok": r.returncode == expected}


INSNS_PROBE = """to start application -> returns Int:
    let n be {n}
    let mutable f be make_empty_func()
    set f to func_vregs(f, 1)
    for k from 0 to n:
        set f to func_inst(f, 0, 0, 0, 0, k, 0, 0, 0, 0, 0)
    set f to func_inst(f, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    set f to func_block(f, 0, n + 1, 0 - 1, 0 - 1)
    let mutable r be 0
    if f.inst_count == n + 1:
        set r to r + 1
    if vec_len(f.ops) == n + 1:
        set r to r + 2
    if vec_get(f.imms, 0) == 0:
        set r to r + 4
    if vec_get(f.imms, n - 1) == n - 1:
        set r to r + 8
    if n > 64:
        if vec_get(f.imms, 63) == 63:
            set r to r + 16
        if vec_get(f.imms, 64) == 64:
            set r to r + 32
    let lv be compute_liveness(f)
    let a0 be allocate_func(f, lv)
    let a be compute_frame(f, a0)
    let c be lower_func(f, a)
    if lv.is_valid == 1:
        if a.is_valid == 1:
            if c.code_valid == 1:
                let got be run_program(c, make_empty_code(), 0, zero_vec(), 0)
                if got == n - 1:
                    set r to r + 64
    return r
"""

VREG_PROBE = """to frame_ok_n with a as Alloc, n as Int -> returns Int:
    let callee be a.callee_count
    let spills be a.spill_count
    let frame be a.frame_size
    let pushes be 1 + callee
    let x be (8 - pushes * 8) - frame
    let q be x / 16
    let mutable r be x - q * 16
    if r < 0:
        set r to r + 16
    let need be spills * 8 + 32
    if r == 0:
        if frame >= need:
            return 1
    return 0

to unique_slots with a as Alloc, n as Int -> returns Int:
    let mutable ok be 1
    for v from 0 to n:
        if alloc_spill(a, v) == 1:
            for w from 0 to n:
                if w != v:
                    if alloc_spill(a, w) == 1:
                        if alloc_slot(a, v) == alloc_slot(a, w):
                            set ok to 0
    return ok

to start application -> returns Int:
    let n be {n}
    let mutable f be make_empty_func()
    set f to func_vregs(f, n + 1)
    for k from 0 to n:
        set f to func_inst(f, 0, k, 0, 0, k, 0, 0, 0, 0, 0)
    for k from 0 to n:
        if k == 0:
            set f to func_inst(f, 1, n, 0, 0, 0, 0, 0, 0, 0, 0)
        otherwise:
            set f to func_inst(f, 2, n, n, k, 0, 0, 0, 0, 0, 0)
    set f to func_inst(f, 15, 0, n, 0, 0, 0, 0, 0, 0, 0)
    set f to func_block(f, 0, 2 * n + 1, 0 - 1, 0 - 1)
    let lv be compute_liveness(f)
    let a0 be allocate_func(f, lv)
    let a be compute_frame(f, a0)
    let c be lower_func(f, a)
    let want be (n * (n - 1)) / 2
    let mutable r be 0
    if f.vreg_count == n + 1:
        set r to r + 1
    if vec_len(f.ops) == 2 * n + 1:
        set r to r + 2
    if lv.is_valid == 1:
        set r to r + 4
    if a.is_valid == 1:
        set r to r + 8
    if a.spill_count > 0:
        set r to r + 16
    if unique_slots(a, n + 1) == 1:
        set r to r + 32
    if frame_ok_n(a, n) == 1:
        set r to r + 64
    if c.code_valid == 1:
        let got be run_program(c, make_empty_code(), 0, zero_vec(), 0)
        if got == want:
            set r to r + 128
    return r
"""

BLOCK_PROBE = """to start application -> returns Int:
    let nb be {n}
    let mutable f be make_empty_func()
    set f to func_vregs(f, 1)
    for b from 0 to nb:
        set f to func_inst(f, 0, 0, 0, 0, b, 0, 0, 0, 0, 0)
        if b < nb - 1:
            set f to func_inst(f, 12, 0, 0, 0, b + 1, 0, 0, 0, 0, 0)
        otherwise:
            set f to func_inst(f, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        set f to func_block(f, b * 2, 2, -1, -1)
    let lv be compute_liveness(f)
    let a0 be allocate_func(f, lv)
    let a be compute_frame(f, a0)
    let c be lower_func(f, a)
    let mutable r be 0
    if f.block_count == nb:
        set r to r + 1
    if lv.is_valid == 1:
        set r to r + 2
    if a.is_valid == 1:
        set r to r + 4
    if c.code_valid == 1:
        set r to r + 8
    if has_back_edge(c) == 0:
        set r to r + 16
    let got be run_program(c, make_empty_code(), 0, zero_vec(), 0)
    if got == nb - 1:
        set r to r + 32
    return r
"""


def main() -> int:
    results = []
    for n in (64, 65, 128, 256, 1000):
        expected = 79 if n == 64 else 127
        results.append(run_probe(f"insns_{n}", INSNS_PROBE.format(n=n), expected))
    for n in (64, 65, 128, 256):
        results.append(run_probe(f"vregs_{n}", VREG_PROBE.format(n=n), 255))
    for nb in (64, 65, 128):
        results.append(run_probe(f"blocks_{nb}", BLOCK_PROBE.format(n=nb), 63))
    for r in results:
        print(r)
    ok = all(r["ok"] for r in results)
    EVIDENCE.write_text(json.dumps({
        "schema": "sajimora-c7-capacity-evidence-v1",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT),
                                     capture_output=True, text=True).stdout.strip(),
        "source": str(SRC.relative_to(ROOT)).replace("\\", "/"),
        "probes": results,
        "all_pass": ok,
    }, indent=2), encoding="utf-8")
    print("STATUS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
