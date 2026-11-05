#!/usr/bin/env python3
"""Native file I/O acceptance: real source programs, real files, real bytes.

Pipeline per case:
  generated source -> frontend.exe -> checker.exe -> c7_lower.exe
                   -> c7_native.exe -> native.exe (separate OS process)
Reference: Stage 0 `sjm run` on the same source.

The Python side owns the file bytes and computes the expected exit value
independently. The write case additionally verifies the produced file content
byte-for-byte, and the PE import contract is checked on the artifact.

The C7 interpreter (c7_exec) has no file helpers yet; that leg is reported
BLOCKED, never counted as a pass.

Usage: python verification/aggregate/native/run_file_io_tests.py [--skip-build]
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT / "verification" / "aggregate" / "work"
FRONTEND_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"
BUILD = ROOT / "target" / "frontend"
sys.path.insert(0, str(ROOT / "verification" / "pure_backend"))
import inspect_pe  # noqa: E402

STAGES = [
    ("frontend", ROOT / "sjm-core" / "frontend" / "frontend.sjm", BUILD / "frontend.exe"),
    ("checker", ROOT / "sjm-core" / "frontend" / "checker.sjm", BUILD / "checker.exe"),
    ("c7_lower", ROOT / "sjm-core" / "frontend" / "c7_lower.sjm", BUILD / "c7_lower.exe"),
    ("c7_native", ROOT / "sjm-core" / "frontend" / "c7_native.sjm", BUILD / "c7_native.exe"),
]

FILE_IMPORTS = ["CreateFileA", "GetFileSizeEx", "ReadFile", "WriteFile", "CloseHandle"]
STATUS_RE = re.compile(r"Exit Status Code:\s*(-?\d+)")

READ_PATH = "verification/aggregate/work/io_read.txt"
WRITE_PATH = "verification/aggregate/work/io_write.txt"
EMPTY_PATH = "verification/aggregate/work/io_empty.txt"
MISSING_PATH = "verification/aggregate/work/io_missing.txt"
LARGE_PATH = "verification/aggregate/work/io_large.txt"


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
            continue
        p = run([sjm, "build", src, "--output", exe, "--target", "standalone"])
        if p.returncode != 0 or not exe.exists():
            raise SystemExit(f"build {name} failed (exit {p.returncode})")
        print(f"build {name}: ok")


def bytes_lit(path: str) -> str:
    return "List of Int [" + ", ".join(str(b) for b in path.encode() + b"\x00") + "]"


def read_source(path: str, expected_value: int, label: str) -> str:
    return f"""# generated file-I/O probe: {label} (expected {expected_value})
to start application with permission to read files, write files -> returns Int:
    let p be {bytes_lit(path)}
    let xs be host_read_file(p)
    let n be host_buf_len(xs)
    let first be host_buf_get(xs, 1)
    let li be n - 1
    let last be host_buf_get(xs, li)
    let mutable s be 0
    for i from 0 to n:
        set s to s + xs[i]
    return s + n * 7 + first * 13 + last * 17 + xs[0] * 1000003
"""


def write_source(path: str, count: int) -> str:
    return f"""# generated file-I/O probe: write {count} bytes then read them back
to start application with permission to read files, write files -> returns Int:
    let p be {bytes_lit(path)}
    let mutable d be host_buf_new()
    for i from 0 to {count}:
        set d to host_buf_push(d, i - (i / 251) * 251)
    let w be host_write_file(p, d)
    let xs be host_read_file(p)
    let n be host_buf_len(xs)
    let li be n - 1
    let mutable s be 0
    for i from 0 to n:
        set s to s + xs[i]
    return w * 1000003 + s + n * 7 + host_buf_get(xs, 1) * 13 + host_buf_get(xs, li) * 17
"""


def scalar_probe_source() -> str:
    return """to start application -> returns Int:
    let xs be List of Int [1, 2, 3]
    return xs[0] + xs[2]
"""


def expected_read(status: int, data: bytes) -> int:
    vals = [status] + list(data)
    n = len(vals)
    first = vals[1] if len(vals) > 1 else 0
    last = vals[n - 1]
    return sum(vals) + n * 7 + first * 13 + last * 17 + vals[0] * 1000003


def pipeline(src_text: str, name: str) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / f"fileio_{name}.sjm"
    path.write_text(src_text, encoding="utf-8")
    FRONTEND_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, FRONTEND_WORK / "input.sjm")
    native = C7_WORK / "native.exe"
    for stale in (native, C7_WORK / "c7_diag.txt", C7_WORK / "native_diag.txt", C7_WORK / "c7ir.txt"):
        if stale.exists():
            stale.unlink()
    exits = {}
    for stage, _src, exe in STAGES:
        p = run([exe])
        exits[stage] = p.returncode
        if p.returncode != 0:
            return {"ok": False, "reason": f"{stage} exit {p.returncode}", "exits": exits, "source": path}
    return {
        "ok": native.exists(),
        "reason": "artifact missing" if not native.exists() else None,
        "exits": exits,
        "source": path,
        "artifact": native,
    }


def stage0_exit(sjm: Path, source: Path) -> int | None:
    p = run([sjm, "run", source])
    m = STATUS_RE.search((p.stdout or "") + (p.stderr or ""))
    return int(m.group(1)) if m else None


def imports_of(artifact: Path) -> list[str]:
    info = inspect_pe.validate(artifact)
    return [f["name"] for imp in info["imports"] for f in imp["functions"] if isinstance(f, dict)]


def case_read(name: str, path: str, data: bytes, sjm: Path) -> str:
    expected = expected_read(0, data)
    r = pipeline(read_source(path, expected, name), name)
    if not r["ok"]:
        raise AssertionError(r["reason"])
    n = run([r["artifact"]])
    s0 = stage0_exit(sjm, r["source"])
    if n.returncode != expected or s0 != expected:
        raise AssertionError(f"native={n.returncode} stage0={s0} expected={expected}")
    return f"file {len(data)}B, native={n.returncode}, stage0={s0}"


def case_invalid(sjm: Path) -> str:
    expected = expected_read(1, b"")
    r = pipeline(read_source(MISSING_PATH, expected, "missing"), "invalid")
    if not r["ok"]:
        raise AssertionError(r["reason"])
    n = run([r["artifact"]])
    s0 = stage0_exit(sjm, r["source"])
    if n.returncode != expected or s0 != expected:
        raise AssertionError(f"native={n.returncode} stage0={s0} expected={expected}")
    return f"missing path -> status 1 (native={n.returncode})"


def case_write(sjm: Path, count: int = 300) -> str:
    data = bytes(i % 251 for i in range(count))
    target = ROOT / WRITE_PATH
    if target.exists():
        target.unlink()
    n_expected = len(data) + 1
    expected = sum(data) + n_expected * 7 + data[0] * 13 + data[-1] * 17
    r = pipeline(write_source(WRITE_PATH, count), "write")
    if not r["ok"]:
        raise AssertionError(r["reason"])
    n = run([r["artifact"]])
    s0 = stage0_exit(sjm, r["source"])
    if n.returncode != expected or s0 != expected:
        raise AssertionError(f"native={n.returncode} stage0={s0} expected={expected}")
    written = target.read_bytes()
    if written != data:
        raise AssertionError(f"file bytes differ: {len(written)}B vs {len(data)}B")
    funcs = imports_of(r["artifact"])
    if "ExitProcess" not in funcs or any(f not in funcs for f in FILE_IMPORTS):
        raise AssertionError(f"artifact imports incomplete: {funcs}")
    return f"wrote/read {len(data)}B byte-exact; imports={funcs}"


def case_scalar_imports() -> str:
    r = pipeline(scalar_probe_source(), "scalar")
    if not r["ok"]:
        raise AssertionError(r["reason"])
    funcs = imports_of(r["artifact"])
    if funcs != ["ExitProcess"]:
        raise AssertionError(f"scalar artifact imports changed: {funcs}")
    return "scalar artifact imports kernel32!ExitProcess only"


def case_determinism(name: str) -> str:
    src = (WORK / f"fileio_{name}.sjm").read_text(encoding="utf-8")
    first = pipeline(src, name + "_det_a")
    second = pipeline(src, name + "_det_b")
    if not (first["ok"] and second["ok"]):
        raise AssertionError("determinism pipeline failed")
    a = hashlib.sha256(first["artifact"].read_bytes()).hexdigest()
    b = hashlib.sha256(second["artifact"].read_bytes()).hexdigest()
    if a != b:
        raise AssertionError("artifact bytes differ across identical builds")
    return f"identical sha256 {a[:16]}..."


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    args = ap.parse_args()
    sjm = find_sjm()
    print(f"sjm: {sjm}")
    build_stages(sjm, args.skip_build)

    WORK.mkdir(parents=True, exist_ok=True)
    read_data = b"SAJIMORA-IO\n" + bytes(range(256)) * 3
    (ROOT / READ_PATH).write_bytes(read_data)
    (ROOT / EMPTY_PATH).write_bytes(b"")
    large = bytes((i * 37 + 11) % 256 for i in range(100_000))
    (ROOT / LARGE_PATH).write_bytes(large)
    missing = ROOT / MISSING_PATH
    if missing.exists():
        missing.unlink()

    cases = [
        ("read_small", lambda: case_read("read_small", READ_PATH, read_data, sjm)),
        ("read_empty", lambda: case_read("read_empty", EMPTY_PATH, b"", sjm)),
        ("read_large", lambda: case_read("read_large", LARGE_PATH, large, sjm)),
        ("invalid_path", lambda: case_invalid(sjm)),
        ("write_roundtrip", lambda: case_write(sjm)),
        ("imports_scalar", lambda: case_scalar_imports()),
        ("determinism", lambda: case_determinism("read_small")),
    ]
    failures = 0
    for name, fn in cases:
        try:
            note = fn()
            print(f"PASS {name}: {note}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"FAIL {name}: {exc}")

    print("BLOCKED c7_exec_file_io: interpreter has no file helpers (native/Stage 0 only)")
    print(f"\n{len(cases)} checks run, {failures} failure(s)")
    print("STATUS:", "PASS" if failures == 0 else "FAIL")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
