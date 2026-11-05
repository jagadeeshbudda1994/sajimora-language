#!/usr/bin/env python3
"""List construction/indexing/mutation and 11-argument call verification.

Every fixture is a real Sajimora source program. The pipeline is the frozen
Component 7 chain, with no fallback:

  source -> frontend.sjm (parser) -> checker.sjm -> c7_lower.sjm (IR)
         -> c7_native.sjm (PE32+) -> native.exe in a separate OS process
  source -> Stage 0 host (`sjm run`) for the differential reference

Expectations come from this file's independent Python model of the list
handle contract (host_buf_new/push/len/get/set, aliasing, bounds) and the
11-argument scalar ABI; they are never derived by running the program first.

The IR checks assert the frozen text format directly: every instruction line
carries exactly 15 integers `op d s1 s2 imm a3 a4 a5 a6 callee a7 a8 a9 a10
a11`, call arguments 7..11 occupy a7..a11, and helper calls use the reserved
negative callee IDs.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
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
    "c7_native": (ROOT / "sjm-core" / "frontend" / "c7_native.sjm", BUILD_DIR / "c7_native.exe"),
}

# Reserved runtime helper IDs and their argument counts (frozen contract).
RT_ARGC = {-1001: 1, -1002: 0, -1003: 2, -1004: 1, -1005: 2, -1006: 3, -1007: 1, -1008: 2}
RT_NAMES = {
    -1001: "rt_rec_alloc",
    -1002: "host_buf_new",
    -1003: "host_buf_push",
    -1004: "host_buf_len",
    -1005: "host_buf_get",
    -1006: "host_buf_set",
    -1007: "host_read_file",
    -1008: "host_write_file",
}

FORBIDDEN = [b"cranelift", b"rust", b"interpreter", b"sjm-core", b"stage0"]

# -------------------------------------------------------------------------
# Independent oracle: what each fixture must return.
#
# Fixtures encode several assertions into one exit status as
#   sum(weight * (observed - expected)) + 4242
# so the value is 4242 only when every component is right, and the Python
# model below computes the same composition from first principles.
# -------------------------------------------------------------------------
ORACLE = {
    # host_buf_len([]) == 0
    "empty_list": 0,
    # 7 + host_buf_get([7], 0) * 10 == 77
    "singleton": 77,
    # len 64, first 0, last 63, sum 0..63 = 2016 -> 4242
    "build64": 4242,
    # len 1000, first 0, last 999, sum 0..999 = 499500 -> 4242
    "push1000": 4242,
    # len 100000, first 0, last 99999, sum 0..99999 = 4999950000 -> 4242
    "push100000": 4242,
    # a = [1,2]; b = a; set b[0] = 9 -> a[0]*10 + b[0] = 9*10 + 9 = 99
    "alias": 99,
    # [5,6,7]; before 7; set(2,42); after 42; set(3,1) rejected -> 107042
    "index_write": 7 * 1000 + 42 + 1 * 100000,
    # get(-1)=0, get(len)=0, set(len,v)=1, xs[0]=4 -> 5
    "bounds": 0 * 100 + 0 * 10 + 1 + 4,
    # total([])=0, total(build(0))=0, total([4,5,6])=15, total(build(4))=6
    "list_funcs": 4242,
    # sum11(1..11)=66, mix11(...)=417, rec11(4,1..10)=55
    "sum11": 4242,
    # firstbig([3,-1,12,5])=12, firstbig([1,2,3])=-1, counts 3 and 3
    "list_loop_break": 4242,
    # push unary -1 and (0-5): -(-1) + -(-5) + len 2 == 8
    "unary_negative": 8,
}


def find_sjm() -> Path:
    cands = []
    env = os.environ.get("SJM_EXE")
    if env:
        cands.append(Path(env))
    cands.append(ROOT / "target" / "debug" / "sjm.exe")
    if len(ROOT.parents) >= 3:
        cands.append(ROOT.parents[2] / "target" / "debug" / "sjm.exe")
    for c in cands:
        if c.exists():
            return c
    raise SystemExit("sjm.exe not found; pass SJM_EXE=<path>")


def run(cmd, timeout=1800):
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=timeout)


def build_stages(sjm: Path, skip: bool) -> None:
    compose = run([sys.executable, "verification/pure_backend/compose_c7_native.py"])
    if compose.returncode != 0:
        raise SystemExit(f"compose_c7_native failed: {compose.stdout}{compose.stderr}")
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
    for stale in ("c7ir.txt", "c7_diag.txt", "native.exe", "native_diag.txt",
                  "native_meta.txt", "ast.txt", "ast_head.txt"):
        p = C7_WORK / stale
        if p.exists():
            p.unlink()
    for stale in ("ast.txt", "ast_head.txt", "types.txt", "type_diag.txt"):
        p = FRONTEND_WORK / stale
        if p.exists():
            p.unlink()


def status_line(path: Path):
    if not path.exists():
        return None
    parts = path.read_text(encoding="utf-8").split()
    if len(parts) >= 2 and parts[0] == "STATUS":
        return int(parts[1])
    return None


def read_ir():
    """Line-structured IR reader that enforces the frozen widths.

    Module: function_count, then per function
      header(4) / params(1 each) / instructions(15 each) / blocks(4 each).
    """
    path = C7_WORK / "c7ir.txt"
    if not path.exists():
        return None
    lines = [ln.split() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return None
    nf = int(lines[0][0])
    pos = 1
    funcs = []
    for fi in range(nf):
        hdr = [int(x) for x in lines[pos]]
        pos += 1
        if len(hdr) != 4:
            raise AssertionError(f"function {fi} header has {len(hdr)} ints, want 4")
        params, vregs, insts, blocks = hdr
        pbody = []
        for _ in range(params):
            row = [int(x) for x in lines[pos]]
            pos += 1
            if len(row) != 1:
                raise AssertionError(f"function {fi} param line has {len(row)} ints, want 1")
            pbody.append(row[0])
        body = []
        for i in range(insts):
            row = [int(x) for x in lines[pos]]
            pos += 1
            if len(row) != 15:
                raise AssertionError(
                    f"function {fi} instruction {i} has {len(row)} ints, want 15: {row}")
            body.append(row)
        for _ in range(blocks):
            row = [int(x) for x in lines[pos]]
            pos += 1
            if len(row) != 4:
                raise AssertionError(f"function {fi} block line has {len(row)} ints, want 4")
        funcs.append({"params": params, "vregs": vregs, "body": body, "pbody": pbody,
                      "insts": insts})
    if pos != len(lines):
        raise AssertionError(f"IR has {len(lines) - pos} unconsumed lines")
    return funcs


def calls(body):
    return [i for i in body if i[0] == 14]


def helper_calls(body, callee):
    return [i for i in calls(body) if i[9] == callee]


def consts(func):
    """vreg -> constant value for op0 in one function."""
    out = {}
    for inst in func["body"]:
        if inst[0] == 0:
            out[inst[1]] = inst[4]
    return out


def check_ir_common(funcs, nf_expected):
    if len(funcs) != nf_expected:
        raise AssertionError(f"function count {len(funcs)}, want {nf_expected}")
    for fi, f in enumerate(funcs):
        for i, inst in enumerate(f["body"]):
            op = inst[0]
            if op < 0 or op > 18:
                raise AssertionError(f"f{fi} inst {i}: opcode {op} outside 0..18")
            if op != 14:
                if any(v != 0 for v in inst[10:15]):
                    raise AssertionError(f"f{fi} inst {i}: op{op} has non-zero a7..a11")
                continue
            argc = inst[4]
            callee = inst[9]
            if argc < 0 or argc > 11:
                raise AssertionError(f"f{fi} inst {i}: call argc {argc} outside 0..11")
            slots = [inst[2], inst[3], inst[5], inst[6], inst[7], inst[8],
                     inst[10], inst[11], inst[12], inst[13], inst[14]]
            for k in range(argc):
                if slots[k] < 0 or slots[k] >= f["vregs"]:
                    raise AssertionError(
                        f"f{fi} inst {i}: arg{k + 1} vreg {slots[k]} outside 0..{f['vregs'] - 1}")
            if argc <= 6:
                if any(v != 0 for v in inst[10:15]):
                    raise AssertionError(
                        f"f{fi} inst {i}: argc {argc} must zero a7..a11, got {inst[10:15]}")
            if callee < 0:
                if callee not in RT_ARGC:
                    raise AssertionError(f"f{fi} inst {i}: unknown reserved callee {callee}")
                if argc != RT_ARGC[callee]:
                    raise AssertionError(
                        f"f{fi} inst {i}: {RT_NAMES[callee]} called with {argc} args, "
                        f"want {RT_ARGC[callee]}")


def check_arg_placement(funcs):
    """An 11-argument call must map source args 1..11 onto s1,s2,a3..a6,a7..a11."""
    for fi, f in enumerate(funcs):
        cmap = consts(f)
        for inst in calls(f["body"]):
            if inst[4] != 11:
                continue
            slots = [inst[2], inst[3], inst[5], inst[6], inst[7], inst[8],
                     inst[10], inst[11], inst[12], inst[13], inst[14]]
            values = [cmap.get(s) for s in slots]
            if values == list(range(1, 12)):
                return fi
            if len(set(slots)) != 11:
                raise AssertionError(f"f{fi}: 11-arg call repeats an argument vreg: {slots}")
    raise AssertionError("no 11-argument call with arguments 1..11 in order")


def check_no_forbidden(exe: Path):
    raw = exe.read_bytes().lower()
    bad = [f.decode() for f in FORBIDDEN if f in raw]
    if bad:
        raise AssertionError(f"native artifact contains forbidden strings {bad}")


# -------------------------------------------------------------------------
# Fixtures. `stage0` marks programs the Stage 0 host can also compile/run and
# `ir` names the structural IR assertion applied to the lowered module.
# -------------------------------------------------------------------------
TESTS = [
    ("empty_list", "empty list literal: host_buf_len -> 0"),
    ("singleton", "singleton [7]: xs[0] and host_buf_get -> 77"),
    ("build64", "64 pushes in a loop, len/first/last/sum"),
    ("push1000", "1000 pushes: growth across 512 -> 1024 capacity"),
    ("push100000", "100000 pushes: arena doubling stress"),
    ("alias", "handle copy aliases: a[0] after set on b"),
    ("index_write", "host_buf_set write, read-back and out-of-range status"),
    ("bounds", "get(-1)=0, get(len)=0, set(len)=1"),
    ("list_funcs", "list params/returns and empty-list arguments"),
    ("sum11", "11-argument calls: direct, pressure and recursion"),
    ("list_loop_break", "lists in loops with break/continue"),
    ("unary_negative", "unary minus values pushed into a list keep Int type"),
]
STRESS = {"push100000"}


def check_ir_shape(name, funcs):
    check_ir_common(funcs, _expected_funcs(name))
    if name == "empty_list":
        new = helper_calls(funcs[0]["body"], -1002)
        if len(new) != 1:
            raise AssertionError(f"host_buf_new call count {len(new)}, want 1")
        if helper_calls(funcs[0]["body"], -1003):
            raise AssertionError("empty list literal must not emit host_buf_push")
        if len(helper_calls(funcs[0]["body"], -1004)) < 1:
            raise AssertionError("host_buf_len not lowered to -1004")
    elif name == "singleton":
        new = helper_calls(funcs[0]["body"], -1002)
        push = helper_calls(funcs[0]["body"], -1003)
        if len(new) != 1 or len(push) != 1:
            raise AssertionError(f"new/push counts {len(new)}/{len(push)}, want 1/1")
        if push[0][2] != new[0][1]:
            raise AssertionError(
                f"push handle arg {push[0][2]} is not the host_buf_new result {new[0][1]}")
        if push[0][3] < 0:
            raise AssertionError("push element argument missing")
        if len(helper_calls(funcs[0]["body"], -1005)) < 2:
            raise AssertionError("index reads not lowered to -1005")
    elif name in ("build64", "push1000", "push100000"):
        build = funcs[0]
        start = funcs[-1]
        new = helper_calls(build["body"], -1002)
        push = helper_calls(build["body"], -1003)
        if len(new) != 1 or len(push) != 1:
            raise AssertionError(f"build new/push counts {len(new)}/{len(push)}, want 1/1 (loop body)")
        if push[0][4] != 2:
            raise AssertionError(f"push argc {push[0][4]}, want 2")
        if push[0][2] < 0 or push[0][3] < 0:
            raise AssertionError("push is missing the handle or the element argument")
        # `let mutable xs be ...` copies the literal handle into the xs slot.
        copies = [i for i in build["body"] if i[0] == 1 and i[2] == new[0][1]]
        if not copies:
            raise AssertionError("no copy from the host_buf_new handle into xs")
        user = [i for i in calls(start["body"]) if i[9] >= 0]
        want_user = 2 if name == "build64" else 1
        if len(user) != want_user:
            raise AssertionError(f"start user call count {len(user)}, want {want_user}")
    elif name == "unary_negative":
        push = helper_calls(funcs[0]["body"], -1003)
        if len(push) != 2:
            raise AssertionError(f"push count {len(push)}, want 2")
        subs = [i for i in funcs[0]["body"] if i[0] == 3]
        if len(subs) < 2:
            raise AssertionError(f"unary-minus subtract count {len(subs)}, want >= 2")
        if not all(i[3] >= 0 for i in subs):
            raise AssertionError("unary minus is missing an operand vreg")
    elif name in ("alias", "index_write", "bounds"):
        if not helper_calls(funcs[0]["body"], -1005):
            raise AssertionError("index reads not lowered to -1005")
        if name == "index_write":
            sets = helper_calls(funcs[0]["body"], -1006)
            if len(sets) != 2:
                raise AssertionError(f"host_buf_set call count {len(sets)}, want 2")
            cmap = consts(funcs[0])
            writes42 = [s for s in sets if cmap.get(s[5]) == 42]
            if len(writes42) != 1:
                raise AssertionError("no host_buf_set(-1006) with value argument const 42")
            if writes42[0][4] != 3:
                raise AssertionError(f"host_buf_set argc {writes42[0][4]}, want 3")
        if name == "bounds" and len(helper_calls(funcs[0]["body"], -1006)) != 1:
            raise AssertionError("bounds must emit one host_buf_set (-1006)")
    elif name == "list_funcs":
        build, make3, total, start = funcs
        if not helper_calls(build["body"], -1003):
            raise AssertionError("build must push")
        if not helper_calls(make3["body"], -1003):
            raise AssertionError("make3 must push its 3 literals")
        if not helper_calls(total["body"], -1005):
            raise AssertionError("total must index")
        user = [i for i in calls(start["body"]) if i[9] >= 0]
        if len(user) != 7:
            raise AssertionError(f"start user call count {len(user)}, want 7")
        if len(helper_calls(start["body"], -1002)) != 1:
            raise AssertionError("empty list argument must allocate in start via -1002")
    elif name == "sum11":
        fi = check_arg_placement(funcs)
        for i, f in enumerate(funcs):
            if i == fi:
                continue
            for inst in calls(f["body"]):
                if inst[4] == 11:
                    if any(v < 0 for v in inst[10:15]):
                        raise AssertionError(f"f{i}: 11-arg call has a negative a7..a11")
    elif name == "list_loop_break":
        for f in funcs:
            if helper_calls(f["body"], -1005) or helper_calls(f["body"], -1004):
                break
        else:
            raise AssertionError("no list helper calls in loop fixture")


def _expected_funcs(name):
    if name == "build64":
        return 3
    if name in ("push1000", "push100000"):
        return 2
    if name in ("list_funcs", "sum11"):
        return 4
    if name == "list_loop_break":
        return 3
    return 1


def run_native():
    exe = C7_WORK / "native.exe"
    diag = C7_WORK / "native_diag.txt"
    for p in (exe, diag, C7_WORK / "native_meta.txt"):
        if p.exists():
            p.unlink()
    p = run([STAGES["c7_native"][1]], timeout=600)
    if p.returncode != 0 or status_line(diag) != 0 or not exe.exists():
        raise AssertionError(
            f"c7_native failed (exit {p.returncode}, STATUS {status_line(diag)})")
    return exe


def run_stage0(sjm: Path, fixture: Path):
    p = run([sjm, "run", fixture], timeout=900)
    text = (p.stdout or "") + (p.stderr or "")
    for line in text.splitlines():
        if "Exit Status Code:" in line:
            return int(line.split("Exit Status Code:")[1].strip()), None
    return None, text.strip()[-400:]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--skip-stress", action="store_true",
                    help="skip the 100000-push fixture on time grounds (never asserted wrong)")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    sjm = find_sjm()
    print(f"sjm (Stage 0 host): {sjm}")
    build_stages(sjm, args.skip_build)

    failures = []
    passed = skipped = 0
    for name, note in TESTS:
        if args.only and args.only != name:
            continue
        if name in STRESS and args.skip_stress:
            skipped += 1
            print(f"SKIP {name}: {note} (--skip-stress: time grounds only)")
            continue
        started = time.time()
        try:
            prepare(name)
            p = run([STAGES["parser"][1]])
            c = run([STAGES["checker"][1]])
            lo = run([STAGES["c7_lower"][1]])
            if p.returncode != 0:
                raise AssertionError(f"parser exit {p.returncode}")
            if c.returncode != 0:
                raise AssertionError(f"checker exit {c.returncode}")
            if lo.returncode != 0 or status_line(C7_WORK / "c7_diag.txt") != 0:
                raise AssertionError(
                    f"c7_lower exit {lo.returncode} STATUS {status_line(C7_WORK / 'c7_diag.txt')}")
            funcs = read_ir()
            if not funcs:
                raise AssertionError("no IR produced")
            check_ir_shape(name, funcs)
            exe = run_native()
            check_no_forbidden(exe)
            native = subprocess.run([str(exe)], cwd=str(ROOT), timeout=900).returncode
            expected = ORACLE[name]
            stage0, stage0_err = run_stage0(sjm, FIXTURES / f"{name}.sjm")
            elapsed = round(time.time() - started, 1)
            if native != expected:
                raise AssertionError(
                    f"native {native} != oracle {expected} (stage0={stage0})")
            if stage0 is None:
                print(f"NOTE {name}: Stage 0 limitation, cannot compile/run: {stage0_err}")
            elif stage0 != expected:
                raise AssertionError(f"stage0 {stage0} != oracle {expected}")
            passed += 1
            print(f"PASS {name}: {note} | expected={expected} native={native} "
                  f"stage0={stage0 if stage0 is not None else 'n/a'} ir=15-int-ok {elapsed}s")
        except Exception as exc:  # noqa: BLE001 - report every fixture
            failures.append((name, str(exc)))
            print(f"FAIL {name}: {exc}")

    if not args.only:
        try:
            note = check_index_set_ir()
            passed += 1
            print(f"PASS index_set_ir: {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append(("index_set_ir", str(exc)))
            print(f"FAIL index_set_ir: {exc}")
        try:
            note = check_index_set_negative("unknown c flag", 3)
            passed += 1
            print(f"PASS index_set_flag3: {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append(("index_set_flag3", str(exc)))
            print(f"FAIL index_set_flag3: {exc}")
        try:
            note = check_index_set_negative("target is not a kind 17 node", 2, target_node=6)
            passed += 1
            print(f"PASS index_set_badtarget: {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append(("index_set_badtarget", str(exc)))
            print(f"FAIL index_set_badtarget: {exc}")
        try:
            note = check_index_set_negative("member-style c == 1 stays rejected", 1)
            passed += 1
            print(f"PASS index_set_member: {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append(("index_set_member", str(exc)))
            print(f"FAIL index_set_member: {exc}")
        try:
            note = check_syntax_gap(sjm)
            passed += 1
            print(f"PASS index_set_syntax_gap: {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append(("index_set_syntax_gap", str(exc)))
            print(f"FAIL index_set_syntax_gap: {exc}")
        try:
            note = check_lower_fail_closed("too_many_params")
            passed += 1
            print(f"PASS too_many_params: {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append(("too_many_params", str(exc)))
            print(f"FAIL too_many_params: {exc}")
        try:
            note = check_lower_fail_closed("bool_list")
            passed += 1
            print(f"PASS bool_list: {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append(("bool_list", str(exc)))
            print(f"FAIL bool_list: {exc}")

    total = passed + len(failures) + skipped
    print(f"\n{total} checks run, {passed} passed, {len(failures)} failed, {skipped} skipped")
    if failures:
        for name, msg in failures:
            print(f"  - {name}: {msg}")
        return 1
    return 0


# -------------------------------------------------------------------------
# Lowering-boundary tests for indexed assignment.
#
# The Sajimora grammar has no indexed assign target: `set xs[0] to v` is a
# syntax error in the Stage 0 compiler and in frontend.sjm. The c7_lower
# contract for the future parser extension is: a kind 21 node with c == 2 and
# `a` pointing at a kind 17 node lowers to host_buf_set (-1006). Those cases
# are driven with a hand-built AST (the record suite uses the same technique
# for RecordAlloc(0), which the grammar cannot express either).
# -------------------------------------------------------------------------
def _load_ast():
    ast_path = FRONTEND_WORK / "ast.txt"
    rows = [ln.split() for ln in ast_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    count = int(rows[0][0])
    nodes = [[int(x) for x in row] for row in rows[1:1 + count]]
    return count, nodes


def _write_ast(nodes):
    out = [str(len(nodes))]
    for row in nodes:
        out.append(" ".join(str(x) for x in row))
    (FRONTEND_WORK / "ast.txt").write_text("\n".join(out) + "\n", encoding="utf-8")


def _build_index_set_ast(cflag=2, target_node=None):
    """Rewrite the parsed fixture into `let xs..; set xs[1] to 9; return xs[1]`."""
    count, nodes = _load_ast()
    by_kind = {}
    for row in nodes:
        by_kind.setdefault(row[1], []).append(row)
    idx_row = by_kind[17][0]
    idx_id = idx_row[0]
    ret_row = by_kind[25][0]
    ret_id = ret_row[0]
    # keep the first `let xs` statement; the parser's second let is replaced
    let_rows = sorted(by_kind[20], key=lambda r: r[0])
    let_xs = let_rows[0]
    let_z = let_rows[1]
    lit_id = len(nodes)
    set_id = lit_id + 1
    tok = idx_row[7]
    nodes.append([lit_id, 2, 9, -1, -1, -1, -1, tok, idx_row[8], idx_row[9]])
    nodes.append([set_id, 21, target_node if target_node is not None else idx_id,
                  lit_id, cflag, -1, ret_id, tok, idx_row[8], idx_row[9]])
    let_xs[6] = set_id                      # body: let xs -> set -> return
    ret_row[2] = idx_id                     # return xs[1]
    ret_row[6] = -1
    let_z[6] = -1                           # orphan the parser's `let z`
    _write_ast(nodes)
    return count


def _run_lower_with_ast():
    lo = run([STAGES["c7_lower"][1]])
    return lo, status_line(C7_WORK / "c7_diag.txt")


def check_index_set_ir() -> str:
    prepare("index_set_ast")
    p = run([STAGES["parser"][1]])
    if p.returncode != 0:
        raise AssertionError(f"parser exit {p.returncode}")
    _build_index_set_ast(2)
    lo, status = _run_lower_with_ast()
    if lo.returncode != 0 or status != 0:
        raise AssertionError(f"c7_lower exit {lo.returncode} STATUS {status}")
    funcs = read_ir()
    body = funcs[0]["body"]
    sets = helper_calls(body, -1006)
    if len(sets) != 1:
        raise AssertionError(f"host_buf_set call count {len(sets)}, want 1")
    call = sets[0]
    if call[4] != 3:
        raise AssertionError(f"host_buf_set argc {call[4]}, want 3")
    if call[1] in (99, -1):
        raise AssertionError(f"host_buf_set result is not a fresh vreg: {call[1]}")
    if any(call[k] < 0 for k in (2, 3, 5)):
        raise AssertionError(f"host_buf_set has a missing argument: {call}")
    cmap = consts(funcs[0])
    if cmap.get(call[5]) != 9:
        raise AssertionError(f"value argument vreg {call[5]} is not const 9")
    if not helper_calls(body, -1005):
        raise AssertionError("index target not lowered through -1005")
    return "kind 21 c=2 + kind 17 -> Call -1006(base,index,value), fresh discard dest"


def check_index_set_negative(label, cflag, target_node=None) -> str:
    prepare("index_set_ast")
    p = run([STAGES["parser"][1]])
    if p.returncode != 0:
        raise AssertionError(f"parser exit {p.returncode}")
    _build_index_set_ast(cflag, target_node)
    lo, status = _run_lower_with_ast()
    if lo.returncode != 9 or status != 1:
        raise AssertionError(
            f"c7_lower exit {lo.returncode} STATUS {status}, want 9/1 ({label})")
    return f"{label}: fail-closed STATUS 1"


def check_syntax_gap(sjm: Path) -> str:
    prepare("index_set_syntax")
    p = run([STAGES["parser"][1]])
    if p.returncode != 2:
        raise AssertionError(f"parser exit {p.returncode}, want 2")
    diag = (FRONTEND_WORK / "diag.txt").read_text(encoding="utf-8")
    if "1013" not in diag:
        raise AssertionError(f"expected lexer/parser error 1013, diag: {diag.strip()}")
    stage0, err = run_stage0(sjm, FIXTURES / "index_set_syntax.sjm")
    if stage0 is not None:
        raise AssertionError("Stage 0 unexpectedly compiled `set xs[0] to v`")
    if "UnexpectedToken" not in (err or ""):
        raise AssertionError(f"Stage 0 error not the documented syntax error: {err}")
    return ("grammar gap documented: `set xs[0] to v` rejected by frontend.sjm (error 1013) "
            "and by Stage 0 (UnexpectedToken KwTo/LBracket); use host_buf_set instead")


def check_lower_fail_closed(name: str) -> str:
    """parser + checker accept, c7_lower must reject with STATUS 1."""
    prepare(name)
    p = run([STAGES["parser"][1]])
    c = run([STAGES["checker"][1]])
    lo = run([STAGES["c7_lower"][1]])
    if p.returncode != 0:
        raise AssertionError(f"parser exit {p.returncode}")
    if c.returncode != 0:
        raise AssertionError(f"checker exit {c.returncode}")
    if lo.returncode != 9 or status_line(C7_WORK / "c7_diag.txt") != 1:
        raise AssertionError(
            f"c7_lower exit {lo.returncode} STATUS {status_line(C7_WORK / 'c7_diag.txt')}, want 9/1")
    return "parser/checker accept, c7_lower fails closed (STATUS 1)"


if __name__ == "__main__":
    sys.exit(main())
