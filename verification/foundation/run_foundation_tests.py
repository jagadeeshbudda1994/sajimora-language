#!/usr/bin/env python3
"""Executable bootstrap-foundation test harness.

Proves the minimum host/runtime foundation without claiming Stage 1:
  * external source file -> dynamic token arrays -> parse/evaluate -> persisted
    artifact -> separate-process reload, under Stage 0 JIT and AOT;
  * dynamic buffer growth, indexed read/write, iteration, symbol table, bounds;
  * capability gating for host file access;
  * Stage 0 fail-closed parse/type handling;
  * consistent JIT/AOT bounds behavior.

Run from the repository root:

    python verification/foundation/run_foundation_tests.py
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SJM = ROOT / "target" / "debug" / "sjm.exe"
FOUNDATION = ROOT / "verification" / "foundation"
PROOF = FOUNDATION / "foundation_compiler.sjm"
RELOAD = FOUNDATION / "foundation_reload.sjm"
DYNAMIC = FOUNDATION / "foundation_dynamic.sjm"
EVIDENCE = FOUNDATION / "FOUNDATION-EVIDENCE.json"


def now_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def run(cmd: list[Any], cwd: Path, timeout: int = 300) -> dict[str, Any]:
    try:
        proc = subprocess.run(
            [str(c) for c in cmd], cwd=str(cwd), capture_output=True, text=True, timeout=timeout
        )
        return {
            "command": [str(c) for c in cmd],
            "exit": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except Exception as exc:  # noqa: BLE001
        return {"command": [str(c) for c in cmd], "exit": None, "error": str(exc)}


def program_exit(result: dict[str, Any]) -> int | None:
    text = (result.get("stdout") or "") + (result.get("stderr") or "")
    match = re.search(r"Exit Status Code:\s*(-?\d+)", text)
    return int(match.group(1)) if match else None


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build(binary: Path, source: Path, output: Path, cwd: Path) -> dict[str, Any]:
    return run([binary, "build", source, "-o", output], cwd=cwd, timeout=600)


CASES: list[dict[str, Any]] = []


def record(name: str, ok: bool, detail: Any) -> None:
    CASES.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})
    print(("PASS " if ok else "FAIL ") + name)


def jit_proof_case(work: Path, expression: str, expected: int) -> None:
    case = work / f"jit-{expected}"
    case.mkdir(parents=True, exist_ok=True)
    write(case / "foundation_in.sjm", expression + "\n")
    compile_run = run([SJM, "run", PROOF], cwd=case)
    artifact = case / "foundation_out.txt"
    reload_run = run([SJM, "run", RELOAD], cwd=case)
    actual = artifact.read_text(encoding="ascii").strip() if artifact.exists() else None
    reload_exit = program_exit(reload_run)
    ok = (
        program_exit(compile_run) == 0
        and actual == str(expected)
        and reload_exit == expected
    )
    record(
        f"JIT external-file proof: {expression}",
        ok,
        {
            "compiler_program_exit": program_exit(compile_run),
            "artifact": actual,
            "reload_program_exit": reload_exit,
            "compiler_tail": (compile_run.get("stderr") or "")[-300:],
        },
    )


def aot_proof_case(build_dir: Path, compiler: Path, reload: Path, expression: str, expected: int) -> None:
    case = build_dir / f"aot-{expected}"
    case.mkdir(parents=True, exist_ok=True)
    write(case / "foundation_in.sjm", expression + "\n")
    compile_run = run([compiler], cwd=case)
    artifact = case / "foundation_out.txt"
    reload_run = run([reload], cwd=case)
    actual = artifact.read_text(encoding="ascii").strip() if artifact.exists() else None
    ok = compile_run["exit"] == 0 and actual == str(expected) and reload_run["exit"] == expected
    record(
        f"AOT external-file proof: {expression}",
        ok,
        {
            "compiler_exit": compile_run["exit"],
            "artifact": actual,
            "reload_exit": reload_run["exit"],
        },
    )


def dynamic_case(work: Path) -> None:
    jit = run([SJM, "run", DYNAMIC], cwd=work)
    record("JIT dynamic structures (expected 2047)", program_exit(jit) == 2047, {"program_exit": program_exit(jit)})

    build_dir = work / "aot-build"
    build_dir.mkdir(parents=True, exist_ok=True)
    exe = build_dir / "dynamic.exe"
    b = build(SJM, DYNAMIC, exe, build_dir)
    if not exe.exists():
        record("AOT dynamic structures build", False, {"tail": (b.get("stderr") or "")[-400:]})
        return
    aot = run([exe], cwd=work)
    record("AOT dynamic structures (expected 2047)", aot["exit"] == 2047, {"exit": aot["exit"]})


def capability_gate_case(work: Path) -> None:
    base = """to path -> returns List of Int:
    return List of Int [0]

to start application%s -> returns Int:
    let res be host_read_file(path())
    return 0
"""
    denied = work / "denied.sjm"
    allowed = work / "allowed.sjm"
    write(denied, base % "")
    write(allowed, base % " with permission to read files")
    d = run([SJM, "check", denied], cwd=work)
    a = run([SJM, "check", allowed], cwd=work)
    ok = (
        d["exit"] != 0
        and "E201" in ((d.get("stdout") or "") + (d.get("stderr") or ""))
        and a["exit"] == 0
    )
    record("host file capability gate (denied/allowed)", ok, {"denied_exit": d["exit"], "allowed_exit": a["exit"]})


def stage0_fail_closed_case(work: Path) -> None:
    parse = work / "parse_error.sjm"
    type_err = work / "type_error.sjm"
    write(parse, "import other\n\nto start application -> returns Int:\n    return 7\n")
    write(type_err, 'to f with a as Int -> returns Int:\n    return "x"\n')
    p_check = run([SJM, "check", parse], cwd=work)
    p_run = run([SJM, "run", parse], cwd=work)
    t_run = run([SJM, "run", type_err], cwd=work)
    ok = (
        p_check["exit"] != 0
        and p_run["exit"] != 0
        and program_exit(p_run) is None
        and t_run["exit"] != 0
        and program_exit(t_run) is None
    )
    record("Stage 0 fail-closed parse/type errors", ok, {
        "parse_check_exit": p_check["exit"],
        "parse_run_exit": p_run["exit"],
        "type_run_exit": t_run["exit"],
    })


def bounds_case(work: Path) -> None:
    safe = work / "oob_get.sjm"
    raw = work / "oob_index.sjm"
    write(safe, """to start application -> returns Int:
    let b be host_buf_new()
    set b to host_buf_push(b, 7)
    let v be host_buf_get(b, 5)
    return v + 100
""")
    write(raw, """to start application -> returns Int:
    let xs be List of Int [1, 2]
    let v be xs[5]
    return v
""")
    jit_safe = program_exit(run([SJM, "run", safe], cwd=work))
    jit_raw = run([SJM, "run", raw], cwd=work)
    build_dir = work / "bounds-build"
    build_dir.mkdir(parents=True, exist_ok=True)
    exe_safe = build_dir / "safe.exe"
    exe_raw = build_dir / "raw.exe"
    build(SJM, safe, exe_safe, build_dir)
    build(SJM, raw, exe_raw, build_dir)
    aot_safe = run([exe_safe], cwd=work)["exit"] if exe_safe.exists() else None
    aot_raw = run([exe_raw], cwd=work)["exit"] if exe_raw.exists() else None
    ok = jit_safe == 100 and aot_safe == 100 and jit_raw["exit"] == 134 and aot_raw == 134
    record("bounds: safe get returns 0; raw index aborts 134 (JIT/AOT)", ok, {
        "jit_safe": jit_safe,
        "aot_safe": aot_safe,
        "jit_raw_exit": jit_raw["exit"],
        "aot_raw": aot_raw,
    })


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-regressions", action="store_true")
    args = parser.parse_args()
    if not SJM.exists():
        print("FAIL: Stage 0 compiler missing:", SJM)
        return 1

    work_root = Path(tempfile.mkdtemp(prefix="sajimora-foundation-"))
    build_dir = work_root / "aot"
    build_dir.mkdir(parents=True, exist_ok=True)
    compiler_exe = build_dir / "foundation_compiler.exe"
    reload_exe = build_dir / "foundation_reload.exe"

    cb = build(SJM, PROOF, compiler_exe, build_dir)
    rb = build(SJM, RELOAD, reload_exe, build_dir)
    aot_ok = compiler_exe.exists() and reload_exe.exists()
    record("AOT proof/reload builds", aot_ok, {"compiler_tail": (cb.get("stderr") or "")[-300:], "reload_tail": (rb.get("stderr") or "")[-300:]})

    for expression, expected in [("2 + 3 * 4", 14), ("(10 - 2) * 3", 24), ("100 / 5 - 7", 13)]:
        jit_proof_case(work_root, expression, expected)
        if aot_ok:
            aot_proof_case(build_dir, compiler_exe, reload_exe, expression, expected)
        else:
            record(f"AOT external-file proof: {expression}", False, {"reason": "build failed"})

    dynamic_case(work_root)
    capability_gate_case(work_root)
    stage0_fail_closed_case(work_root)
    bounds_case(work_root)

    if not args.skip_regressions:
        c7 = run([sys.executable, "verification/component7/run_component7_tests.py"], ROOT, timeout=1200)
        record(
            "Component 7 executable + mutation regression",
            c7.get("exit") == 0,
            {"exit": c7.get("exit"), "tail": ((c7.get("stdout") or "") + (c7.get("stderr") or ""))[-500:]},
        )
        emitter = run([SJM, "run", "sjm-core/codegen/pure_x86_emitter.sjm"], ROOT)
        record(
            "Encoder self-tests (expected 213)",
            program_exit(emitter) == 213,
            {"program_exit": program_exit(emitter)},
        )

    passed = sum(1 for c in CASES if c["status"] == "PASS")
    failed = len(CASES) - passed
    evidence = {
        "schema": "sajimora-foundation-evidence-v1",
        "generated_at_utc": now_utc(),
        "git": {
            "commit": run(["git", "rev-parse", "HEAD"], ROOT).get("stdout", "").strip(),
            "branch": run(["git", "branch", "--show-current"], ROOT).get("stdout", "").strip(),
        },
        "environment": {
            "platform": platform.platform(),
            "sjm": str(SJM),
            "sjm_sha256": sha256(SJM),
            "proof_sha256": sha256(PROOF),
            "reload_sha256": sha256(RELOAD),
            "dynamic_sha256": sha256(DYNAMIC),
        },
        "cases": CASES,
        "summary": {"passed": passed, "failed": failed, "status": "PASS" if failed == 0 else "FAIL"},
    }
    EVIDENCE.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(f"\n{passed} passed, {failed} failed")
    print("Evidence:", EVIDENCE)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
