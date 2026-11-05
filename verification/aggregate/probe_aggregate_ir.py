#!/usr/bin/env python3
"""Compose a probe against pure_regalloc and verify aggregate IR lowering.

The committed probe takes the library portion of
``sjm-core/codegen/pure_regalloc.sjm`` (everything before ``# Assertions.``)
and appends a driver that builds real CFGs for:

  * RecordAlloc / FieldStore / FieldLoad (IR 16/17/18) lowered to machine
    ops 28/29 plus the reserved ``rt_rec_alloc`` helper call (-1001);
  * an empty record (allocation must be non-null and zeroed);
  * a record large enough to force spills, exercising the R10/R11 spill
    paths of ops 28/29;
  * an 11-argument call, with extra arguments (a7..a11) supplied through
    ``func_xarg`` both by absolute index (6..10) and by position (0..4).

The probe runs the lowered machine code on the in-language interpreter and
writes the observed values to ``verification/aggregate/work/ir_probe.txt``.
This script compares them with expectations computed independently in
Python. Nothing here weakens the module's own assertions.

Usage: python verification/aggregate/probe_aggregate_ir.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SJM = Path(os.environ.get("SJM_EXE", ROOT / "target" / "debug" / "sjm.exe"))
if not SJM.exists():
    # Development worktrees share the build artifacts of the primary checkout.
    fallback = Path("E:/sajimora/target/debug/sjm.exe")
    if fallback.exists():
        SJM = fallback
REGALLOC = ROOT / "sjm-core" / "codegen" / "pure_regalloc.sjm"
WORK = ROOT / "verification" / "aggregate" / "work"
PROBE = WORK / "aggregate_ir_probe.sjm"
OUT = WORK / "ir_probe.txt"

CUT = "# Assertions."

# Independent oracle. Field values and call arguments are chosen here and the
# same numbers are emitted into the generated probe below.
BASE_FIELDS = [11, 22, 33]
SPILL_FIELDS = list(range(1, 11))
CALL_ARGS = list(range(1, 12))

EXPECT = {
    "rec_base": sum(BASE_FIELDS),
    "rec_empty": 1,  # handle != 0 AND field 0 == 0 -> 1 only when both hold
    "rec_spill": sum(SPILL_FIELDS),
    "call_abs": sum(CALL_ARGS),
    "call_pos": sum(CALL_ARGS),
    "field_stores": len(SPILL_FIELDS),
    "field_loads": len(SPILL_FIELDS),
    "callee_stack_ok": 1,
    "spills_exercised": 1,
    "invalid_stays_invalid": 1,
}
ORDER = [
    "rec_base",
    "rec_empty",
    "rec_spill",
    "call_abs",
    "call_pos",
    "field_stores",
    "field_loads",
    "callee_stack_ok",
    "spills_exercised",
    "invalid_stays_invalid",
]


def rec_base_builder() -> str:
    b = [
        "to build_rec_base -> returns Func:",
        "    let mutable f be make_empty_func()",
        "    set f to func_vregs(f, 9)",
        "    set f to func_inst(f, 16, 0, 0, 0, 3, 0, 0, 0, 0, 0)",
    ]
    for k, value in enumerate(BASE_FIELDS, start=1):
        b.append(f"    set f to func_inst(f, 0, {k}, 0, 0, {value}, 0, 0, 0, 0, 0)")
    for k in range(1, 4):
        off = (k - 1) * 8
        b.append(f"    set f to func_inst(f, 17, 0, 0, {k}, {off}, 0, 0, 0, 0, 0)")
    for k in range(1, 4):
        off = (k - 1) * 8
        b.append(f"    set f to func_inst(f, 18, {3 + k}, 0, 0, {off}, 0, 0, 0, 0, 0)")
    b.append("    set f to func_inst(f, 2, 7, 4, 5, 0, 0, 0, 0, 0, 0)")
    b.append("    set f to func_inst(f, 2, 8, 7, 6, 0, 0, 0, 0, 0, 0)")
    b.append("    set f to func_inst(f, 15, 0, 8, 0, 0, 0, 0, 0, 0, 0)")
    b.append("    set f to func_block(f, 0, 13, 0 - 1, 0 - 1)")
    b.append("    return f")
    return "\n".join(b)


def rec_empty_builder() -> str:
    b = [
        "to build_rec_empty -> returns Func:",
        "    let mutable f be make_empty_func()",
        "    set f to func_vregs(f, 5)",
        "    set f to func_inst(f, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0)",
        "    set f to func_inst(f, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0)",
        "    set f to func_inst(f, 7, 2, 0, 1, 0, 0, 0, 0, 0, 0)",
        "    set f to func_inst(f, 18, 3, 0, 0, 0, 0, 0, 0, 0, 0)",
        "    set f to func_inst(f, 2, 4, 2, 3, 0, 0, 0, 0, 0, 0)",
        "    set f to func_inst(f, 15, 0, 4, 0, 0, 0, 0, 0, 0, 0)",
        "    set f to func_block(f, 0, 6, 0 - 1, 0 - 1)",
        "    return f",
    ]
    return "\n".join(b)


def rec_spill_builder() -> str:
    n = len(SPILL_FIELDS)
    b = [
        "to build_rec_spill -> returns Func:",
        "    let mutable f be make_empty_func()",
        "    set f to func_vregs(f, 30)",
        f"    set f to func_inst(f, 16, 0, 0, 0, {n}, 0, 0, 0, 0, 0)",
    ]
    for k, value in enumerate(SPILL_FIELDS, start=1):
        b.append(f"    set f to func_inst(f, 0, {k}, 0, 0, {value}, 0, 0, 0, 0, 0)")
    for k in range(1, n + 1):
        b.append(
            f"    set f to func_inst(f, 17, 0, 0, {k}, {(k - 1) * 8}, 0, 0, 0, 0, 0)"
        )
    for k in range(1, n + 1):
        b.append(
            f"    set f to func_inst(f, 18, {n + k}, 0, 0, {(k - 1) * 8}, 0, 0, 0, 0, 0)"
        )
    b.append(f"    set f to func_inst(f, 2, {2 * n + 1}, {n + 1}, {n + 2}, 0, 0, 0, 0, 0, 0)")
    cur = 2 * n + 1
    for k in range(3, n + 1):
        nxt = cur + 1
        b.append(
            f"    set f to func_inst(f, 2, {nxt}, {cur}, {n + k}, 0, 0, 0, 0, 0, 0)"
        )
        cur = nxt
    b.append(f"    set f to func_inst(f, 15, 0, {cur}, 0, 0, 0, 0, 0, 0, 0)")
    total_insts = 1 + n + n + n + (n - 1) + 1
    b.append(f"    set f to func_block(f, 0, {total_insts}, 0 - 1, 0 - 1)")
    b.append("    return f")
    return "\n".join(b)


def sum11_callee_builder() -> str:
    b = [
        "to build_sum11 -> returns Func:",
        "    let mutable f be make_empty_func()",
        "    set f to func_vregs(f, 21)",
    ]
    for k in range(11):
        b.append(f"    set f to func_param(f, {k})")
    b.append("    set f to func_inst(f, 2, 11, 0, 1, 0, 0, 0, 0, 0, 0)")
    cur = 11
    for k in range(2, 11):
        nxt = cur + 1
        b.append(f"    set f to func_inst(f, 2, {nxt}, {cur}, {k}, 0, 0, 0, 0, 0, 0)")
        cur = nxt
    b.append(f"    set f to func_inst(f, 15, 0, {cur}, 0, 0, 0, 0, 0, 0, 0)")
    b.append("    set f to func_block(f, 0, 12, 0 - 1, 0 - 1)")
    b.append("    return f")
    return "\n".join(b)


def caller11_builder(name: str, positional: bool) -> str:
    b = [
        f"to {name} -> returns Func:",
        "    let mutable f be make_empty_func()",
        "    set f to func_vregs(f, 12)",
    ]
    for k in range(11):
        b.append(f"    set f to func_param(f, {k})")
    b.append("    set f to func_inst(f, 14, 11, 0, 1, 11, 2, 3, 4, 5, 1)")
    for pos in range(5):
        k = pos + 6
        key = pos if positional else k
        b.append(f"    set f to func_xarg(f, {key}, {k})")
    b.append("    set f to func_inst(f, 15, 0, 11, 0, 0, 0, 0, 0, 0, 0)")
    b.append("    set f to func_block(f, 0, 2, 0 - 1, 0 - 1)")
    b.append("    return f")
    return "\n".join(b)


def bad_field_builder() -> str:
    b = [
        "to build_bad_field -> returns Func:",
        "    let mutable f be make_empty_func()",
        "    set f to func_vregs(f, 1)",
        "    set f to func_inst(f, 17, 0, 0, 0, 0 - 8, 0, 0, 0, 0, 0)",
        "    set f to func_inst(f, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0)",
        "    set f to func_block(f, 0, 2, 0 - 1, 0 - 1)",
        "    return f",
    ]
    return "\n".join(b)


DRIVER = f'''
to ag_emit with out as List of Int, n as Int -> returns List of Int:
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

to ag_compile with f as Func -> returns Code:
    let lv be compute_liveness(f)
    let a0 be allocate_func(f, lv)
    let a be compute_frame(f, a0)
    return lower_func(f, a)

to ag_has_spill with f as Func -> returns Int:
    let lv be compute_liveness(f)
    let a0 be allocate_func(f, lv)
    let a be compute_frame(f, a0)
    if a.spill_count > 0:
        return 1
    return 0

to ag_path_out -> returns List of Int:
    return List of Int [118, 101, 114, 105, 102, 105, 99, 97, 116, 105, 111, 110, 47, 97, 103, 103, 114, 101, 103, 97, 116, 101, 47, 119, 111, 114, 107, 47, 105, 114, 95, 112, 114, 111, 98, 101, 46, 116, 120, 116, 0]

{rec_base_builder()}

{rec_empty_builder()}

{rec_spill_builder()}

{sum11_callee_builder()}

{caller11_builder("build_caller_abs", positional=False)}

{caller11_builder("build_caller_pos", positional=True)}

{bad_field_builder()}

to args11 -> returns Vec:
    let mutable a be zero_vec()
    set a to vset(a, 0, 1)
    set a to vset(a, 1, 2)
    set a to vset(a, 2, 3)
    set a to vset(a, 3, 4)
    set a to vset(a, 4, 5)
    set a to vset(a, 5, 6)
    set a to vset(a, 6, 7)
    set a to vset(a, 7, 8)
    set a to vset(a, 8, 9)
    set a to vset(a, 9, 10)
    set a to vset(a, 10, 11)
    return a

to start application with permission to write files -> returns Int:
    let f_base be build_rec_base()
    let c_base be ag_compile(f_base)
    let r_base be run_program(c_base, make_empty_code(), 0, zero_vec(), 0)

    let f_empty be build_rec_empty()
    let c_empty be ag_compile(f_empty)
    let r_empty be run_program(c_empty, make_empty_code(), 0, zero_vec(), 0)

    let f_spill be build_rec_spill()
    let c_spill be ag_compile(f_spill)
    let r_spill be run_program(c_spill, make_empty_code(), 0, zero_vec(), 0)

    let f_sum be build_sum11()
    let c_sum be ag_compile(f_sum)
    let f_abs be build_caller_abs()
    let c_abs be ag_compile(f_abs)
    let r_abs be run_program(c_abs, c_sum, 0, args11(), 11)
    let f_pos be build_caller_pos()
    let c_pos be ag_compile(f_pos)
    let r_pos be run_program(c_pos, c_sum, 0, args11(), 11)

    let f_bad be build_bad_field()
    let c_bad be ag_compile(f_bad)
    let mut_bad be 0
    let mutable bad_ok be mut_bad
    if c_bad.code_valid == 0:
        set bad_ok to 1

    let mutable out be host_buf_new()
    set out to ag_emit(out, r_base)
    set out to ag_emit(out, r_empty)
    set out to ag_emit(out, r_spill)
    set out to ag_emit(out, r_abs)
    set out to ag_emit(out, r_pos)
    set out to ag_emit(out, count_op(c_spill, 29))
    set out to ag_emit(out, count_op(c_spill, 28))
    set out to ag_emit(out, callee_loads_stack(c_sum))
    set out to ag_emit(out, ag_has_spill(f_spill))
    set out to ag_emit(out, bad_ok)
    return host_write_file(ag_path_out(), out)
'''


def build_probe() -> str:
    src = REGALLOC.read_text(encoding="utf-8")
    if CUT not in src:
        raise SystemExit(f"cut marker {CUT!r} not found in {REGALLOC}")
    lib = src[: src.index(CUT)]
    return lib + DRIVER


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
    if p.returncode != 0:
        print("FAIL: probe run", p.stdout[-2000:], p.stderr[-2000:])
        return 2
    if not OUT.exists():
        print("FAIL: probe produced no output file")
        return 2
    values = [int(x) for x in OUT.read_text(encoding="utf-8").split()]
    if len(values) != len(ORDER):
        print(f"FAIL: expected {len(ORDER)} values, got {values}")
        return 2
    actual = dict(zip(ORDER, values))
    ok = True
    for name in ORDER:
        passed = actual[name] == EXPECT[name]
        ok = ok and passed
        print(f"{name}: actual={actual[name]} expected={EXPECT[name]} {'OK' if passed else 'MISMATCH'}")
    print("STATUS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
