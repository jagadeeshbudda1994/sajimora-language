#!/usr/bin/env python3
"""Record-lowering verification for Component 7 (`c7_lower.sjm`).

Pipeline per fixture:
  source -> parser (frontend.sjm) -> checker.sjm -> c7_lower.sjm

Only the frontend stages run here; native execution is intentionally
out of scope (the backend implements IR ops 16/17/18 later). The harness
asserts exit codes (0 accepted / 9 fail-closed with STATUS 1) plus the shape
of the emitted record IR:

  op16 RecordAlloc(dest, field_count)
  op17 FieldStore(handle, value, byte_offset)
  op18 FieldLoad(dest, handle, byte_offset)

Byte offsets are 8 * declaration index.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIXTURES = HERE / "fixtures"
FRONTEND_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"
BUILD_DIR = ROOT / "target" / "frontend"

STAGES = {
    "parser": (ROOT / "sjm-core" / "frontend" / "frontend.sjm", BUILD_DIR / "frontend.exe"),
    "checker": (ROOT / "sjm-core" / "frontend" / "checker.sjm", BUILD_DIR / "checker.exe"),
    "c7_lower": (ROOT / "sjm-core" / "frontend" / "c7_lower.sjm", BUILD_DIR / "c7_lower.exe"),
}

# Expected lowerer behaviour per fixture.
POSITIVE = {
    "one_field": "one named field: op16(1), op17@0, op18@0",
    "many_fields": "25 fields in reverse init order: offsets 0..192",
    "nested": "3-level member chain: op18 offsets 0,0,8",
    "params_returns": "record param and record return use scalar handles",
    "assignment": "whole-record assignment is a handle copy (op1)",
    "list_field_decl": "List of Int field type is recorded; unused record lowers cleanly",
}

# fixture -> (expected parser exit, expected checker exit, expected c7_lower exit)
NEGATIVE = {
    "invalid_field": (0, 3, 9),
    "duplicate_field": (0, 0, 9),
    "missing_field": (0, 3, 9),
    "invalid_member": (0, 3, 9),
    "field_set": (0, 3, 9),
}


def find_sjm() -> Path:
    cands = []
    env = os.environ.get("SJM_EXE")
    if env:
        cands.append(Path(env))
    cands.append(ROOT / "target" / "debug" / "sjm.exe")
    # git worktree fallback: the shared main-repo toolchain.
    if len(ROOT.parents) >= 3:
        cands.append(ROOT.parents[2] / "target" / "debug" / "sjm.exe")
    for c in cands:
        if c.exists():
            return c
    raise SystemExit("sjm.exe not found; pass SJM_EXE=<path>")


def run(cmd, timeout=300):
    return subprocess.run(
        [str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout
    )


def build_stages(sjm: Path, skip: bool) -> None:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    for name, (src, exe) in STAGES.items():
        if skip and exe.exists():
            print(f"build {name}: SKIPPED (existing {exe.name})")
            continue
        p = run([sjm, "build", src, "--output", exe, "--target", "standalone"])
        if p.returncode != 0 or not exe.exists():
            tail = ((p.stdout or "") + (p.stderr or ""))[-800:]
            raise SystemExit(f"build {name} failed (exit {p.returncode}):\n{tail}")
        print(f"build {name}: ok")


def prepare(name: str) -> None:
    FRONTEND_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(FIXTURES / f"{name}.sjm", FRONTEND_WORK / "input.sjm")


def status_line() -> int | None:
    path = C7_WORK / "c7_diag.txt"
    if not path.exists():
        return None
    parts = path.read_text(encoding="utf-8").split()
    if len(parts) >= 2 and parts[0] == "STATUS":
        return int(parts[1])
    return None


def read_ir():
    """Parse c7ir.txt into per-function records.

    Module layout: function_count, then per function
    header(params,vregs,insts,blocks), params vreg ids,
    insts * 15 ints (op d s1 s2 imm a3 a4 a5 a6 callee a7..a11),
    blocks * 4 ints.
    """
    path = C7_WORK / "c7ir.txt"
    if not path.exists():
        return None
    toks = path.read_text(encoding="utf-8").split()
    if not toks:
        return None
    pos = 0
    nf = int(toks[pos]); pos += 1
    funcs = []
    for _ in range(nf):
        params, vregs, insts, blocks = (int(toks[pos + k]) for k in range(4)); pos += 4
        pbody = [int(toks[pos + k]) for k in range(params)]; pos += params
        body = []
        for _ in range(insts):
            body.append([int(toks[pos + k]) for k in range(15)])
            pos += 15
        pos += blocks * 4
        funcs.append({"params": params, "vregs": vregs, "body": body, "pbody": pbody})
    return funcs


def ops(body, op):
    return [i for i in body if i[0] == op]


def assert_eq(label, got, want):
    if got != want:
        raise AssertionError(f"{label}: got {got!r}, want {want!r}")


def check_positive(name: str) -> str:
    prepare(name)
    p = run([STAGES["parser"][1]])
    c = run([STAGES["checker"][1]])
    l = run([STAGES["c7_lower"][1]])
    assert_eq(f"{name} parser", p.returncode, 0)
    assert_eq(f"{name} checker", c.returncode, 0)
    assert_eq(f"{name} c7_lower", l.returncode, 0)
    assert_eq(f"{name} status", status_line(), 0)
    funcs = read_ir()
    if not funcs:
        raise AssertionError(f"{name}: no IR produced")
    f0 = funcs[0]
    body = f0["body"]
    if name == "one_field":
        a = ops(body, 16)
        assert_eq("one_field allocs", [(i[1], i[4]) for i in a], [(0, 1)])
        assert_eq("one_field stores", [i[4] for i in ops(body, 17)], [0])
        assert_eq("one_field loads", [i[4] for i in ops(body, 18)], [0])
    elif name == "many_fields":
        a = ops(body, 16)
        assert_eq("many_fields alloc", [(i[1], i[4]) for i in a], [(0, 25)])
        offs = sorted(i[4] for i in ops(body, 17))
        assert_eq("many_fields store offsets", offs, list(range(0, 200, 8)))
        assert_eq("many_fields load offsets", [i[4] for i in ops(body, 18)], [192])
    elif name == "nested":
        assert_eq("nested allocs", [i[4] for i in ops(body, 16)], [2, 2, 2])
        assert_eq("nested store count", len(ops(body, 17)), 6)
        assert_eq("nested load offsets", [i[4] for i in ops(body, 18)], [0, 0, 8])
    elif name == "params_returns":
        assert_eq("params_returns arity", [f["params"] for f in funcs], [2, 1, 0])
        make, total, start = funcs
        assert_eq("make_pair alloc", [(i[1], i[4]) for i in ops(make["body"], 16)], [(2, 2)])
        assert_eq("make_pair store offsets", [i[4] for i in ops(make["body"], 17)], [0, 8])
        assert_eq("make_pair returns handle", ops(make["body"], 15)[0][2], 2)
        assert_eq("sum_pair load offsets", [i[4] for i in ops(total["body"], 18)], [0, 8])
        calls = ops(start["body"], 14)
        assert_eq("start call count", len(calls), 2)
        assert_eq("start callee order", [i[9] for i in calls], [0, 1])
    elif name == "assignment":
        assert_eq("assignment allocs", [i[4] for i in ops(body, 16)], [1, 1])
        assert_eq("assignment stores", [i[4] for i in ops(body, 17)], [0, 0])
        copies = ops(body, 1)
        loads = ops(body, 18)
        assert_eq("assignment copy count", len(copies), 3)
        # last copy is `set a to b`: dest == address of a (load handle),
        # source == address of b (second let copy destination).
        assert_eq("assignment set dest", copies[-1][1], loads[0][2])
        assert_eq("assignment set source", copies[-1][2], copies[1][1])
        assert_eq("assignment load offset", loads[0][4], 0)
    elif name == "list_field_decl":
        assert_eq("list_field_decl no alloc", len(ops(body, 16)), 0)
        assert_eq("list_field_decl no store", len(ops(body, 17)), 0)
        assert_eq("list_field_decl no load", len(ops(body, 18)), 0)
    return POSITIVE.get(name, "")


def check_negative(name: str, expected) -> str:
    exp_parser, exp_checker, exp_lower = expected
    prepare(name)
    p = run([STAGES["parser"][1]])
    assert_eq(f"{name} parser", p.returncode, exp_parser)
    if exp_parser != 0:
        return "parser rejects (zero-field record blocks are not expressible)"
    c = run([STAGES["checker"][1]])
    l = run([STAGES["c7_lower"][1]])
    assert_eq(f"{name} checker", c.returncode, exp_checker)
    assert_eq(f"{name} c7_lower", l.returncode, exp_lower)
    if exp_lower == 9:
        assert_eq(f"{name} status", status_line(), 1)
    return ""


def check_empty_parser() -> str:
    prepare("empty")
    p = run([STAGES["parser"][1]])
    # The grammar requires an indented, non-empty field block, so a
    # zero-field record declaration cannot be parsed. Documented limitation.
    assert_eq("empty parser", p.returncode, 2)
    return "zero-field declaration rejected by parser (grammar limitation)"


def check_handcrafted_empty() -> str:
    """Exercise RecordAlloc(0) at the lowerer boundary.

    The parser cannot express a zero-field record, so a minimal AST is written
    directly (record Empty, start { let e be Empty {}; return 0 }). Token
    indices refer to tokens present in fixtures/empty.sjm.
    """
    prepare("empty")
    ast = (
        "7\n"
        "0 50 1 -1 -1 -1 -1 -1 0 0\n"
        "1 32 4 -1 0 -1 2 4 0 0\n"
        "2 35 3 0 0 -1 -1 -1 0 0\n"
        "3 20 5 0 -1 5 4 -1 0 0\n"
        "4 25 6 -1 -1 -1 -1 -1 0 0\n"
        "5 9 4 -1 -1 -1 -1 4 0 0\n"
        "6 2 0 -1 -1 -1 -1 -1 0 0\n"
    )
    (FRONTEND_WORK / "ast.txt").write_text(ast, encoding="utf-8")
    (FRONTEND_WORK / "ast_head.txt").write_text("1", encoding="utf-8")
    l = run([STAGES["c7_lower"][1]])
    assert_eq("handcrafted empty c7_lower", l.returncode, 0)
    assert_eq("handcrafted empty status", status_line(), 0)
    funcs = read_ir()
    if not funcs:
        raise AssertionError("handcrafted empty: no IR produced")
    body = funcs[0]["body"]
    assert_eq("empty alloc", [(i[1], i[4]) for i in ops(body, 16)], [(0, 0)])
    assert_eq("empty store count", len(ops(body, 17)), 0)
    return "RecordAlloc(0) emits op16 imm 0"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    args = ap.parse_args()

    sjm = find_sjm()
    print(f"sjm: {sjm}")
    build_stages(sjm, args.skip_build)

    failures = []
    checks = 0

    for name in POSITIVE:
        checks += 1
        try:
            note = check_positive(name)
            print(f"PASS {name}: {note}")
        except Exception as exc:  # noqa: BLE001 - report every fixture
            failures.append((name, str(exc)))
            print(f"FAIL {name}: {exc}")

    for name, expected in NEGATIVE.items():
        checks += 1
        try:
            note = check_negative(name, expected)
            print(f"PASS {name}: fail-closed {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append((name, str(exc)))
            print(f"FAIL {name}: {exc}")

    checks += 1
    try:
        note = check_empty_parser()
        print(f"PASS empty: {note}")
    except Exception as exc:  # noqa: BLE001
        failures.append(("empty", str(exc)))
        print(f"FAIL empty: {exc}")

    checks += 1
    try:
        note = check_handcrafted_empty()
        print(f"PASS empty_alloc: {note}")
    except Exception as exc:  # noqa: BLE001
        failures.append(("empty_alloc", str(exc)))
        print(f"FAIL empty_alloc: {exc}")

    print(f"\n{checks} checks run, {len(failures)} failure(s)")
    if failures:
        for name, msg in failures:
            print(f"  - {name}: {msg}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
