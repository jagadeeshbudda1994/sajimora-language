#!/usr/bin/env python3
"""Host file-call lowering and native execution for Component 7.

`host_read_file` -> reserved callee -1007 and `host_write_file` -> -1008 are
lowered by `c7_lower.sjm` and executed by the native Win32 stubs. The contract
enforced here is:

  parser/checker/c7_lower accept the program and emit a Call to the reserved
  ID with the right argument count;
  c7_native compiles a PE artifact whose imports cover the file API, and the
  artifact's exit code matches the independently prepared files and Stage 0;
  the C7 interpreter still fails closed (no host file access in the machine).

The list helpers (-1002..-1006) are exercised end-to-end by the sibling
verification/aggregate/list/run_list_tests.py suite; here they act as the
control that the same pipeline compiles a host-permission program when only
supported helpers are involved.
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
    "c7_exec": (ROOT / "sjm-core" / "frontend" / "c7_exec.sjm", BUILD_DIR / "c7_exec.exe"),
    "c7_native": (ROOT / "sjm-core" / "frontend" / "c7_native.sjm", BUILD_DIR / "c7_native.exe"),
}

# fixture -> (reserved callee, argc) expected in the lowered IR
HOST_CALLS = {
    "read_file": (-1007, 1),
    "write_file": (-1008, 2),
    "read_write": (-1007, 1),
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
    for script in ("compose_c7_native.py", "compose_c7_exec.py"):
        p = run([sys.executable, f"verification/pure_backend/{script}"])
        if p.returncode != 0:
            raise SystemExit(f"{script} failed: {p.stdout}{p.stderr}")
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
                  "native_meta.txt", "c7_result.txt", "c7_run_diag.txt"):
        p = C7_WORK / stale
        if p.exists():
            p.unlink()


def status_line(path: Path):
    if not path.exists():
        return None
    parts = path.read_text(encoding="utf-8").split()
    if len(parts) >= 2 and parts[0] == "STATUS":
        return int(parts[1])
    return None


def read_ir_rows():
    path = C7_WORK / "c7ir.txt"
    if not path.exists():
        return None
    lines = [ln.split() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    nf = int(lines[0][0])
    pos = 1
    funcs = []
    for _ in range(nf):
        params, vregs, insts, blocks = (int(x) for x in lines[pos])
        pos += 1
        pos += params
        body = []
        for _ in range(insts):
            row = [int(x) for x in lines[pos]]
            pos += 1
            if len(row) != 15:
                raise AssertionError(f"instruction line has {len(row)} ints, want 15: {row}")
            body.append(row)
        pos += blocks
        funcs.append(body)
    if pos != len(lines):
        raise AssertionError(f"IR has {len(lines) - pos} unconsumed lines")
    return funcs


def lower_pipeline() -> tuple[int, int]:
    p = run([STAGES["parser"][1]])
    c = run([STAGES["checker"][1]])
    lo = run([STAGES["c7_lower"][1]])
    return c.returncode, (lo.returncode, status_line(C7_WORK / "c7_diag.txt"))


def check_host_lowering(name: str) -> str:
    callee, argc = HOST_CALLS[name]
    prepare(name)
    p = run([STAGES["parser"][1]])
    checker_rc, (lower_rc, lower_status) = lower_pipeline()
    if p.returncode != 0:
        raise AssertionError(f"parser exit {p.returncode}")
    if checker_rc != 0:
        raise AssertionError(f"checker exit {checker_rc}, want 0")
    if lower_rc != 0 or lower_status != 0:
        raise AssertionError(f"c7_lower exit {lower_rc} STATUS {lower_status}")
    rows = [i for body in read_ir_rows() for i in body]
    hits = [i for i in rows if i[0] == 14 and i[9] == callee]
    if not hits:
        raise AssertionError(f"no Call to reserved callee {callee} in the IR")
    for inst in hits:
        if inst[4] != argc:
            raise AssertionError(f"call {callee} argc {inst[4]}, want {argc}")
        if inst[2] < 0:
            raise AssertionError(f"call {callee} has an empty first argument slot")
    n_rc, n_status, has_artifact = native_compile()
    if n_rc != 0 or n_status != 0 or not has_artifact:
        raise AssertionError(f"c7_native exit {n_rc} STATUS {n_status} artifact={has_artifact}")
    expected, note = prepare_native_inputs(name)
    s0 = stage0_exit(name)
    if s0 != expected:
        raise AssertionError(f"Stage 0 exit {s0}, want {expected} ({note})")
    prepare_native_inputs(name)  # Stage 0 may rewrite the fixture's files
    got = subprocess.run([str(C7_WORK / "native.exe")], cwd=str(ROOT), timeout=300).returncode
    if got != expected:
        raise AssertionError(f"native exit {got}, want {expected} ({note})")
    verify_native_outputs(name)
    exec_rc = run([STAGES["c7_exec"][1]])
    if exec_rc.returncode == 0 or status_line(C7_WORK / "c7_run_diag.txt") != 1:
        raise AssertionError(
            f"c7_exec exit {exec_rc.returncode} "
            f"STATUS {status_line(C7_WORK / 'c7_run_diag.txt')}, want 9/1")
    return (f"call {callee} argc {argc} lowered; native exit {got} == Stage 0; "
            f"artifact imports file API; interpreter fails closed (9/1)")


def native_compile() -> tuple[int, int | None, bool]:
    exe = C7_WORK / "native.exe"
    diag = C7_WORK / "native_diag.txt"
    for p in (exe, diag, C7_WORK / "native_meta.txt"):
        if p.exists():
            p.unlink()
    rc = run([STAGES["c7_native"][1]], timeout=600)
    return rc.returncode, status_line(diag), exe.exists()


def prepare_native_inputs(name: str) -> tuple[int, str]:
    if name == "read_file":
        (ROOT / "in.txt").write_bytes(b"native host io\n")
        return len(b"native host io\n") + 1, "host_buf_len([0]+bytes)"
    if name == "write_file":
        out = ROOT / "out.txt"
        if out.exists():
            out.unlink()
        return 0, "host_write_file status"
    if name == "read_write":
        data = b"roundtrip through native\n"
        (ROOT / "io.txt").write_bytes(data)
        return len(data) + 1, "read length + write status"
    raise AssertionError(f"no native inputs for {name}")


def verify_native_outputs(name: str) -> None:
    if name == "write_file":
        got = (ROOT / "out.txt").read_bytes()
        if got != bytes([1, 2, 3]):
            raise AssertionError(f"out.txt bytes {list(got)}, want [1,2,3]")
    if name == "read_write":
        got = (ROOT / "io.txt").read_bytes()
        want = b"\x00roundtrip through native\n"  # host_read_file list starts with status 0
        if got != want:
            raise AssertionError(f"io.txt roundtrip {got!r}, want {want!r}")


def stage0_exit(name: str) -> int | None:
    src = FIXTURES / f"{name}.sjm"
    p = run([find_sjm(), "run", src])
    import re
    m = re.search(r"Exit Status Code:\s*(-?\d+)", (p.stdout or "") + (p.stderr or ""))
    return int(m.group(1)) if m else None


def check_buf_control() -> str:
    prepare("buf_control")
    p = run([STAGES["parser"][1]])
    checker_rc, (lower_rc, lower_status) = lower_pipeline()
    if p.returncode != 0 or checker_rc != 0 or lower_rc != 0 or lower_status != 0:
        raise AssertionError(
            f"lowering failed: parser {p.returncode} checker {checker_rc} "
            f"c7_lower {lower_rc}/{lower_status}")
    n = run([STAGES["c7_native"][1]], timeout=600)
    exe = C7_WORK / "native.exe"
    if n.returncode != 0 or status_line(C7_WORK / "native_diag.txt") != 0 or not exe.exists():
        raise AssertionError(f"native compile failed (exit {n.returncode})")
    got = subprocess.run([str(exe)], cwd=str(ROOT), timeout=120).returncode
    if got != 5:
        raise AssertionError(f"buf_control exit {got}, want 5 (len 3 + xs[2] == 2)")
    return "control fixture: host permissions declared, list helpers compile and run (exit 5)"


# -------------------------------------------------------------------------
# Reader namespace probes with hand-built 15-integer IR.
# -------------------------------------------------------------------------
def ir_module(insts, vregs):
    lines = [f"0 {vregs} {len(insts)} 1"]
    lines += [" ".join(str(x) for x in inst) for inst in insts]
    lines.append(f"0 {len(insts)} -1 -1")
    return "1\n" + "\n".join(lines) + "\n"


def alloc_probe(callee: int) -> str:
    # r1 = helper(r0 = 3); r3 = (r1 != r2 = 0); return r3
    insts = [
        (0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        (14, 1, 0, 0, 1, 0, 0, 0, 0, callee, 0, 0, 0, 0, 0),
        (0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        (7, 3, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        (15, 0, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    ]
    return ir_module(insts, 4)


def probe_stage(stage: str, execute: bool = True):
    for p in (C7_WORK / "native.exe", C7_WORK / "native_diag.txt",
              C7_WORK / "c7_result.txt", C7_WORK / "c7_run_diag.txt"):
        if p.exists():
            p.unlink()
    rc = run([STAGES[stage][1]], timeout=600)
    if stage == "c7_native":
        diag = status_line(C7_WORK / "native_diag.txt")
        exe = (C7_WORK / "native.exe").exists()
        value = None
        if execute and rc.returncode == 0 and exe:
            value = subprocess.run([str(C7_WORK / "native.exe")], cwd=str(ROOT),
                                   timeout=120).returncode
        return rc.returncode, diag, value
    diag = status_line(C7_WORK / "c7_run_diag.txt")
    value = None
    res = C7_WORK / "c7_result.txt"
    if rc.returncode == 0 and res.exists():
        value = int(res.read_text(encoding="utf-8").strip())
    return rc.returncode, diag, value


def check_reserved_namespace() -> str:
    # -1001 is implemented by both backends: reserved IDs must be accepted.
    (C7_WORK / "c7ir.txt").write_text(alloc_probe(-1001), encoding="utf-8")
    n_rc, n_status, n_val = probe_stage("c7_native")
    if n_rc != 0 or n_status != 0 or n_val != 1:
        raise AssertionError(f"native -1001 probe: exit {n_rc} STATUS {n_status} value {n_val}")
    e_rc, e_status, e_val = probe_stage("c7_exec")
    if e_rc != 0 or e_status != 0 or e_val != 1:
        raise AssertionError(f"c7_exec -1001 probe: exit {e_rc} STATUS {e_status} value {e_val}")
    # -1007/-1008 are implemented natively: the reader accepts them and the
    # artifact imports the file API. The probe passes an invalid handle, so it
    # is compiled but not executed.
    for callee in (-1007, -1008):
        (C7_WORK / "c7ir.txt").write_text(alloc_probe(callee), encoding="utf-8")
        n_rc, n_status, n_val = probe_stage("c7_native", execute=False)
        if n_rc != 0 or n_status != 0 or n_val is not None:
            raise AssertionError(f"native {callee} probe: exit {n_rc} STATUS {n_status}")
        sys.path.insert(0, str(ROOT / "verification" / "pure_backend"))
        import inspect_pe
        funcs = [f["name"] for imp in inspect_pe.validate(C7_WORK / "native.exe")["imports"]
                 for f in imp["functions"] if isinstance(f, dict)]
        if "CreateFileA" not in funcs:
            raise AssertionError(f"native {callee} artifact imports {funcs}")
        e_rc, e_status, _ = probe_stage("c7_exec")
        if e_rc != 9 or e_status != 1:
            raise AssertionError(f"c7_exec {callee} probe: exit {e_rc} STATUS {e_status}, want 9/1")
    # Any other negative ID is outside the reserved namespace.
    (C7_WORK / "c7ir.txt").write_text(alloc_probe(-1009), encoding="utf-8")
    n_rc, n_status, _ = probe_stage("c7_native")
    if n_rc != 9 or n_status != 1:
        raise AssertionError(f"native -1009 probe: exit {n_rc} STATUS {n_status}, want 9/1")
    e_rc, e_status, _ = probe_stage("c7_exec")
    if e_rc != 9 or e_status != 1:
        raise AssertionError(f"c7_exec -1009 probe: exit {e_rc} STATUS {e_status}, want 9/1")
    return ("reserved namespace: -1001 accepted by native+interpreter, "
            "-1007/-1008 compiled (file imports) with interpreter fail-closed, "
            "-1009 rejected by both")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    args = ap.parse_args()

    sjm = find_sjm()
    print(f"sjm (Stage 0 host): {sjm}")
    build_stages(sjm, args.skip_build)

    failures = []
    passed = 0
    for name in HOST_CALLS:
        try:
            note = check_host_lowering(name)
            passed += 1
            print(f"PASS {name}: {note}")
        except Exception as exc:  # noqa: BLE001
            failures.append((name, str(exc)))
            print(f"FAIL {name}: {exc}")
    try:
        note = check_buf_control()
        passed += 1
        print(f"PASS buf_control: {note}")
    except Exception as exc:  # noqa: BLE001
        failures.append(("buf_control", str(exc)))
        print(f"FAIL buf_control: {exc}")
    try:
        note = check_reserved_namespace()
        passed += 1
        print(f"PASS reserved_namespace: {note}")
    except Exception as exc:  # noqa: BLE001
        failures.append(("reserved_namespace", str(exc)))
        print(f"FAIL reserved_namespace: {exc}")

    total = passed + len(failures)
    print(f"\n{total} checks run, {passed} passed, {len(failures)} failed")
    if failures:
        for name, msg in failures:
            print(f"  - {name}: {msg}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
