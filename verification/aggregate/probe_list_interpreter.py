#!/usr/bin/env python3
"""Exercise the in-language interpreter's list helper semantics.

Builds a hand-written Func that calls the reserved runtime helpers directly
(-1002 buf_new, -1003 buf_push, -1004 buf_len, -1005 buf_get, -1006 buf_set)
through IR op14, lowers it with the real allocator, runs it on the machine
interpreter, and compares the returned value with an independent Python
expectation.

Usage: python verification/aggregate/probe_list_interpreter.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SJM = Path(os.environ.get("SJM_EXE", ROOT / "target" / "debug" / "sjm.exe"))
if not SJM.exists():
    fallback = Path("E:/sajimora/target/debug/sjm.exe")
    if fallback.exists():
        SJM = fallback
REGALLOC = ROOT / "sjm-core" / "codegen" / "pure_regalloc.sjm"
WORK = ROOT / "verification" / "aggregate" / "work"
PROBE = WORK / "list_interpreter_probe.sjm"
OUT = WORK / "list_interpreter_probe.txt"

CUT = "# Assertions."

# Independent oracle. The same sequence is emitted below; every index is
# tracked here so the expected value never derives from the interpreter.
PUSHED = [10, 20, 30, 40, 50, 60, 70, 80, 90]
SET_INDEX = 1
SET_VALUE = 99
OOB_INDEX = 9
FINAL = PUSHED[:]
FINAL[SET_INDEX] = SET_VALUE
LEN = len(FINAL)
# result = len*10^6 + first*10^5 + second*10^3 + last*10 + oob + set_status
EXPECT = (
    LEN * 1_000_000
    + FINAL[0] * 100_000
    + FINAL[1] * 1_000
    + FINAL[-1] * 10
    + 0
    + 1
)

DRIVER = '''
to li_emit with out as List of Int, n as Int -> returns List of Int:
    let mutable b be out
    let mutable x be n
    let t0 be host_buf_new()
    let mutable t be t0
    if x == 0:
        set t to host_buf_push(t, 48)
    for k from 0 to 24:
        if x > 0:
            let d be x - (x / 10) * 10
            set t to host_buf_push(t, d + 48)
            set x to x / 10
    let ln be host_buf_len(t)
    for k from 0 to ln:
        set b to host_buf_push(b, host_buf_get(t, ln - 1 - k))
    set b to host_buf_push(b, 10)
    return b

to li_compile with f as Func -> returns Code:
    let lv be compute_liveness(f)
    let a0 be allocate_func(f, lv)
    let a be compute_frame(f, a0)
    return lower_func(f, a)

to li_path_out -> returns List of Int:
    return List of Int [118, 101, 114, 105, 102, 105, 99, 97, 116, 105, 111, 110, 47, 97, 103, 103, 114, 101, 103, 97, 116, 101, 47, 119, 111, 114, 107, 47, 108, 105, 115, 116, 95, 105, 110, 116, 101, 114, 112, 114, 101, 116, 101, 114, 95, 112, 114, 111, 98, 101, 46, 116, 120, 116, 0]

to build_list_probe -> returns Func:
    let mutable f be make_empty_func()
    set f to func_vregs(f, {NVREGS})
{INSTRUCTIONS}
    set f to func_block(f, 0, {NINST}, 0 - 1, 0 - 1)
    return f

to start application with permission to write files -> returns Int:
    let f be build_list_probe()
    let c be li_compile(f)
    let mutable first be zero_vec()
    set first to vset(first, 0, 0)
    set first to vset(first, 1, c.code_count)
    let mutable count be zero_vec()
    set count to vset(count, 0, c.code_count)
    set count to vset(count, 1, 0)
    let r be run_out(c, first, count, 0, zero_vec(), 0, 4000000)
    let mutable out be host_buf_new()
    set out to li_emit(out, c.code_valid)
    set out to li_emit(out, r.ro_ok)
    set out to li_emit(out, r.ro_bad)
    set out to li_emit(out, r.ro_value)
    return host_write_file(li_path_out(), out)
'''


def _emit_ir(callee: int, args: list[int], nxt: int) -> tuple[list[tuple], int, int]:
    dest = nxt
    slots = [0] * 6
    for k, a in enumerate(args):
        slots[k] = a
    return [(14, dest, slots[0], slots[1], len(args), slots[2], slots[3], slots[4], slots[5], callee)], nxt + 1, dest


def _const(value: int, nxt: int) -> tuple[tuple, int, int]:
    return (0, nxt, 0, 0, value, 0, 0, 0, 0, 0), nxt + 1, nxt


def _add(a: int, b: int, nxt: int) -> tuple[tuple, int, int]:
    return (2, nxt, a, b, 0, 0, 0, 0, 0, 0), nxt + 1, nxt


def _mul(a: int, b: int, nxt: int) -> tuple[tuple, int, int]:
    return (4, nxt, a, b, 0, 0, 0, 0, 0, 0), nxt + 1, nxt


def build_instructions() -> tuple[str, int, int]:
    insts = []
    nxt = 0

    def add(inst):
        nonlocal nxt
        insts.append(inst)

    def call(callee, args):
        nonlocal nxt
        inst, nxt, dest = _emit_ir(callee, args, nxt)
        add(inst[0])
        return dest

    def const(v):
        nonlocal nxt
        inst, nxt, dest = _const(v, nxt)
        add(inst)
        return dest

    def addv(a, b):
        nonlocal nxt
        inst, nxt, dest = _add(a, b, nxt)
        add(inst)
        return dest

    def mulv(a, b):
        nonlocal nxt
        inst, nxt, dest = _mul(a, b, nxt)
        add(inst)
        return dest

    handle = call(-1002, [])
    cur = handle
    for v in PUSHED:
        cur = call(-1003, [cur, const(v)])
    handle = cur
    ln = call(-1004, [handle])
    idx1 = const(SET_INDEX)
    call(-1006, [handle, idx1, const(SET_VALUE)])
    get1 = call(-1005, [handle, idx1])
    get0 = call(-1005, [handle, const(0)])
    get8 = call(-1005, [handle, const(8)])
    idx9 = const(OOB_INDEX)
    oob = call(-1005, [handle, idx9])
    set_status = call(-1006, [handle, idx9, const(7)])

    acc = mulv(ln, const(1_000_000))
    acc = addv(acc, mulv(get0, const(100_000)))
    acc = addv(acc, mulv(get1, const(1_000)))
    acc = addv(acc, mulv(get8, const(10)))
    acc = addv(acc, oob)
    acc = addv(acc, set_status)
    add((15, 0, acc, 0, 0, 0, 0, 0, 0, 0))

    lines = [
        f"    set f to func_inst(f, {i[0]}, {i[1]}, {i[2]}, {i[3]}, {i[4]}, {i[5]}, {i[6]}, {i[7]}, {i[8]}, {i[9]})"
        for i in insts
    ]
    return "\n".join(lines), len(insts), nxt



def build_probe() -> str:
    src = REGALLOC.read_text(encoding="utf-8")
    if CUT not in src:
        raise SystemExit(f"cut marker {CUT!r} not found")
    instructions, ninst, nvregs = build_instructions()
    driver = (DRIVER.replace('{INSTRUCTIONS}', instructions)
              .replace('{NINST}', str(ninst))
              .replace('{NVREGS}', str(nvregs)))
    return src[: src.index(CUT)] + driver


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    PROBE.write_text(build_probe(), encoding="utf-8")
    p = subprocess.run(
        [str(SJM), "run", str(PROBE)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=600,
    )
    if p.returncode != 0 or not OUT.exists():
        print("FAIL: probe did not run", p.stdout[-2000:], p.stderr[-2000:])
        return 2
    got_raw = [int(x) for x in OUT.read_text(encoding="utf-8").split()]
    if len(got_raw) != 4:
        print(f"FAIL: expected 4 values, got {got_raw}")
        return 2
    valid, ok, bad, got = got_raw
    print(f"code_valid={valid} run_ok={ok} run_bad={bad} value={got}")
    good = valid == 1 and ok == 1 and bad == 0 and got == EXPECT
    print(f"list interpreter probe: got={got} expected={EXPECT} {'OK' if good else 'MISMATCH'}")
    print("STATUS:", "PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
