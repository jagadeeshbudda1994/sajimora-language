#!/usr/bin/env python3
"""Fail-closed Stage 0 -> Stage 1 -> Stage 2 -> Stage 3 bootstrap harness.

This harness never fabricates stage artifacts or hashes. It writes
BOOTSTRAP-EVIDENCE.json and exits:

  0  only when Stage 1/2/3 and anti-circular evidence are genuinely present
     and independently validated;
  1  when a regression fails or supplied evidence is invalid;
  2  when bootstrap evidence is missing (the current state).

Run from the repository root:

    python verification/bootstrap/run_bootstrap.py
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
EVIDENCE_PATH = ROOT / "BOOTSTRAP-EVIDENCE.json"
BOOT_DIR = ROOT / "verification" / "bootstrap"
STAGE1_BIN = BOOT_DIR / "stage1_compiler.exe"
STAGE1_TRANSCRIPT = BOOT_DIR / "build-transcript.json"
STAGE2_BIN = BOOT_DIR / "stage2_compiler.exe"
STAGE3_BIN = BOOT_DIR / "stage3_compiler.exe"
ANTI_TRANSCRIPT = BOOT_DIR / "anti_circular_transcript.json"

PROBE_SOURCE = """to start application -> returns Int:
    return 7
"""


def now_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256(path: Path) -> str | None:
    if not path.exists() or not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd: list[Any], cwd: Path = ROOT, timeout: int = 180) -> dict[str, Any]:
    rendered = [str(c) for c in cmd]
    try:
        proc = subprocess.run(
            rendered, cwd=str(cwd), capture_output=True, text=True, timeout=timeout
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        return {
            "command": rendered,
            "exit": proc.returncode,
            "stdout_tail": stdout[-1200:],
            "stderr_tail": stderr[-1200:],
        }
    except FileNotFoundError as exc:
        return {"command": rendered, "exit": None, "error": str(exc)}
    except subprocess.TimeoutExpired:
        return {"command": rendered, "exit": None, "error": "timeout"}


def program_exit(result: dict[str, Any]) -> int | None:
    text = (result.get("stdout_tail") or "") + (result.get("stderr_tail") or "")
    match = re.search(r"Exit Status Code:\s*(-?\d+)", text)
    return int(match.group(1)) if match else None


def write_probe_source(name: str, source: str) -> Path:
    path = Path(tempfile.gettempdir()) / f"sajimora-bootstrap-{os.getpid()}-{name}.sjm"
    path.write_text(source, encoding="utf-8")
    return path


def probe(name: str, source: str, description: str) -> dict[str, Any]:
    path = write_probe_source(name, source)
    check = run([SJM, "check", path])
    executed = run([SJM, "run", path])
    return {
        "name": name,
        "description": description,
        "source_path": str(path),
        "check_exit": check["exit"],
        "check_tail": (check.get("stdout_tail") or "") + (check.get("stderr_tail") or ""),
        "run_exit": executed["exit"],
        "program_exit": program_exit(executed),
        "run_tail": (executed.get("stdout_tail") or "")
        + (executed.get("stderr_tail") or ""),
    }


def capability_probes() -> list[dict[str, Any]]:
    return [
        probe(
            "stage0_smoke",
            PROBE_SOURCE,
            "Stage 0 can check and execute a valid program (exit 7).",
        ),
        probe(
            "stage0_type_error",
            'to f with a as Int -> returns Int:\n    return "not an int"\n',
            "Stage 0 check rejects an ordinary type error.",
        ),
        probe(
            "read_env_not_lowered",
            'to start application -> returns Int:\n'
            '    read env "PATH" into p\n'
            "    let q be p\n"
            "    return q\n",
            "read env is parsed but not lowered; approved input is host_read_file with io.fs.read.",
        ),
        probe(
            "print_not_user_callable",
            "to start application -> returns Int:\n    sjm_print_int(5)\n    return 7\n",
            "There is no user-callable print/stdout primitive; artifacts use host_write_file.",
        ),
        probe(
            "list_push_not_user_callable",
            "to start application -> returns Int:\n"
            "    let xs be List of Int [1, 2]\n"
            "    sjm_list_push(xs, 3)\n"
            "    return xs[0]\n",
            "Internal sjm_list_push is not user-callable; approved growth is host_buf_push.",
        ),
        probe(
            "index_assignment_rejected",
            "to start application -> returns Int:\n"
            "    let xs be List of Int [1, 2]\n"
            "    set xs[1] to 3\n"
            "    return xs[1]\n",
            "List index assignment is a syntax error; approved mutation is host_buf_set.",
        ),
        probe(
            "import_not_top_level",
            "import other\n\nto start application -> returns Int:\n    return 7\n",
            "There is no import/use form; parse errors are reported by check.",
        ),
        probe(
            "native_library_ignored",
            'define native library Kernel32:\n'
            '    source is "kernel32.dll"\n\n'
            "to start application -> returns Int:\n"
            "    return 7\n",
            "A native library declaration is accepted but codegen never uses it; no extern call syntax exists.",
        ),
        probe(
            "host_buf_dynamic",
            """to start application -> returns Int:
    let b be host_buf_new()
    set b to host_buf_push(b, 10)
    set b to host_buf_push(b, 20)
    let n be host_buf_len(b)
    let v be host_buf_get(b, 1)
    let st be host_buf_set(b, 0, 5)
    let v0 be host_buf_get(b, 0)
    if n == 2:
        if v == 20:
            if st == 0:
                if v0 == 5:
                    return 77
    return 1
""",
            "Approved dynamic buffer ABI (host_buf_*) is callable and mutable.",
        ),
        probe(
            "host_file_capability_denied",
            """to path -> returns List of Int:
    return List of Int [0]

to start application -> returns Int:
    let res be host_read_file(path())
    return 0
""",
            "host_read_file without io.fs.read is rejected at check time.",
        ),
        probe(
            "host_file_capability_allowed",
            """to path -> returns List of Int:
    return List of Int [0]

to start application with permission to read files -> returns Int:
    let res be host_read_file(path())
    return res[0]
""",
            "host_read_file with io.fs.read passes check (runtime status 1 for a missing path).",
        ),
    ]


def inspect_source_evidence() -> dict[str, Any]:
    """Record the static facts the capability matrix depends on."""
    checks = {}

    def contains(rel: str, needle: str) -> bool:
        p = ROOT / rel
        return p.exists() and needle in p.read_text(encoding="utf-8", errors="ignore")

    checks["hir_has_read_env_stmt"] = contains(
        "crates/compiler/sajimora-hir/src/hir.rs", "ReadEnv"
    )
    checks["parser_has_read_env_syntax"] = contains(
        "crates/compiler/sajimora-parser/src/parser.rs", "ReadEnvStmt"
    )
    checks["lower_mentions_read_env"] = contains(
        "crates/compiler/sajimora-hir/src/lower.rs", "ReadEnvStmt"
    )
    checks["codegen_mentions_native_libs"] = any(
        contains(f"crates/compiler/sajimora-codegen/src/{name}", "native_libs")
        for name in ("lib.rs", "standalone.rs", "native_object.rs", "aot.rs")
    )
    checks["build_uses_rustc"] = contains(
        "crates/cli/sjm-cli/src/commands/build.rs", 'Command::new("rustc")'
    )
    checks["build_uses_cranelift_native_object"] = contains(
        "crates/cli/sjm-cli/src/commands/build.rs", "NativeObjectCompiler"
    )
    checks["service_template_is_static"] = contains(
        "crates/cli/sjm-cli/src/commands/build.rs", "RUNNER_TEMPLATE"
    )
    checks["host_builtins_in_typechecker"] = contains(
        "crates/compiler/sajimora-types/src/checker.rs", "check_host_builtin"
    )
    checks["host_file_capability_mapping"] = contains(
        "crates/compiler/sajimora-types/src/capability.rs", "host_read_file"
    )
    checks["host_runtime_jit"] = contains(
        "crates/compiler/sajimora-codegen/src/standalone.rs", "host_read_file"
    )
    checks["host_runtime_aot"] = contains(
        "crates/compiler/sajimora-codegen/src/native_object.rs", "compile_host_runtime"
    )
    checks["stage0_run_fail_closed"] = contains(
        "crates/cli/sjm-cli/src/commands/run.rs", "Fail closed before any compilation"
    )
    return checks


def validate_hash(value: Any, label: str, errors: list[str]) -> str | None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        errors.append(f"{label} is not a SHA-256 hex string")
        return None
    return value.lower()


def validate_transcript(path: Path, label: str, errors: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        errors.append(f"missing {label} transcript at {path}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"{label} transcript is not valid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{label} transcript must be a JSON object")
        return None
    return data


def validate_stage1(regressions: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if not STAGE1_BIN.exists():
        errors.append(f"missing Stage 1 binary at {STAGE1_BIN}")
    if not STAGE1_TRANSCRIPT.exists():
        errors.append(f"missing Stage 1 transcript at {STAGE1_TRANSCRIPT}")
    if errors:
        return {
            "status": "BLOCKED",
            "reason": "No genuine Stage 1 compiler/transcript.",
            "errors": errors,
            "binary": str(STAGE1_BIN),
            "binary_sha256": sha256(STAGE1_BIN),
            "transcript": str(STAGE1_TRANSCRIPT),
        }

    transcript = validate_transcript(STAGE1_TRANSCRIPT, "Stage 1", errors)
    if transcript is None:
        return {"status": "FAIL", "reason": "Invalid transcript", "errors": errors}

    for key in (
        "stage0_command",
        "stage1_compile_command",
        "input_sha256",
        "stage1_sha256",
        "stage2_sha256",
        "stage2_artifact",
    ):
        if not transcript.get(key):
            errors.append(f"Stage 1 transcript missing '{key}'")

    input_hash = validate_hash(transcript.get("input_sha256"), "input_sha256", errors)
    stage1_hash = validate_hash(transcript.get("stage1_sha256"), "stage1_sha256", errors)
    stage2_hash = validate_hash(transcript.get("stage2_sha256"), "stage2_sha256", errors)
    if stage1_hash and stage2_hash and stage1_hash == stage2_hash:
        errors.append("Stage 1 and Stage 2 hashes are identical; self-compilation must produce a distinct artifact")

    actual_stage1 = sha256(STAGE1_BIN)
    if stage1_hash and actual_stage1 and stage1_hash != actual_stage1:
        errors.append("transcript stage1_sha256 does not match the Stage 1 binary")

    stage2_path = transcript.get("stage2_artifact")
    if isinstance(stage2_path, str):
        p = ROOT / stage2_path
        actual_stage2 = sha256(p)
        if actual_stage2 is None:
            errors.append(f"Stage 2 artifact missing at {p}")
        elif stage2_hash and actual_stage2 != stage2_hash:
            errors.append("transcript stage2_sha256 does not match the Stage 2 artifact")

    # Execute the documented compile contract on a tiny probe source.
    if not errors:
        with tempfile.TemporaryDirectory(prefix="sajimora-stage1-") as tmp:
            tmp_path = Path(tmp)
            src = tmp_path / "probe.sjm"
            out = tmp_path / "probe.exe"
            report = tmp_path / "probe.json"
            src.write_text(PROBE_SOURCE, encoding="utf-8")
            compile_run = run(
                [
                    STAGE1_BIN,
                    "--input",
                    src,
                    "--output",
                    out,
                    "--report",
                    report,
                ],
                cwd=tmp_path,
                timeout=300,
            )
            if compile_run["exit"] != 0:
                errors.append(
                    "Stage 1 compile contract failed: "
                    + (compile_run.get("stderr_tail") or compile_run.get("stdout_tail") or "no output")
                )
            elif not out.exists():
                errors.append("Stage 1 exited 0 but produced no artifact")
            else:
                executed = run([out], cwd=tmp_path)
                if executed["exit"] != 7:
                    errors.append(
                        f"Stage 1 artifact behavior mismatch: expected exit 7, got {executed['exit']}"
                    )
                regressions["stage1_contract_probe"] = {
                    "compile": compile_run,
                    "artifact_sha256": sha256(out),
                    "execution_exit": executed["exit"],
                }

    return {
        "status": "PASS" if not errors else "FAIL",
        "reason": "Stage 1 evidence validated" if not errors else "Stage 1 evidence invalid",
        "errors": errors,
        "binary": str(STAGE1_BIN),
        "binary_sha256": actual_stage1,
        "transcript": transcript,
    }


def validate_anti_circular() -> dict[str, Any]:
    errors: list[str] = []
    if not ANTI_TRANSCRIPT.exists():
        return {
            "status": "BLOCKED",
            "reason": "No anti-circular transcript. Identical input/output hashes are not evidence.",
            "path": str(ANTI_TRANSCRIPT),
        }
    data = validate_transcript(ANTI_TRANSCRIPT, "anti-circular", errors)
    if data is None:
        return {"status": "FAIL", "errors": errors}
    inp = validate_hash(data.get("input_sha256"), "input_sha256", errors)
    out = validate_hash(data.get("output_sha256"), "output_sha256", errors)
    command = data.get("command")
    if not isinstance(command, str) or "stage1_compiler" not in command:
        errors.append("anti-circular transcript must record a Stage 1 compile command")
    if inp and out and inp == out:
        errors.append("anti-circular input and output hashes must differ")
    return {
        "status": "PASS" if not errors else "FAIL",
        "reason": "anti-circular transcript validated" if not errors else "anti-circular evidence invalid",
        "errors": errors,
        "transcript": data,
    }


def regressions(do_regressions: bool, do_cargo: bool) -> dict[str, Any]:
    result: dict[str, Any] = {"component7": {"status": "SKIPPED"}, "emitter": {"status": "SKIPPED"}}
    if do_regressions:
        c7 = run(
            [sys.executable, "verification/component7/run_component7_tests.py"],
            timeout=1200,
        )
        result["component7"] = {
            "status": "PASS" if c7["exit"] == 0 else "FAIL",
            "exit": c7["exit"],
            "tail": (c7.get("stdout_tail") or "") + (c7.get("stderr_tail") or ""),
        }
        emitter = run([SJM, "run", "sjm-core/codegen/pure_x86_emitter.sjm"])
        emitter_program = program_exit(emitter)
        result["emitter"] = {
            "status": "PASS" if emitter_program == 213 else "FAIL",
            "exit": emitter["exit"],
            "program_exit": emitter_program,
            "tail": (emitter.get("stdout_tail") or "") + (emitter.get("stderr_tail") or ""),
        }
        checks = {}
        for rel in (
            "sjm-core/codegen/pure_regalloc.sjm",
            "sjm-core/codegen/pure_x86_emitter.sjm",
            "sjm-core/codegen/bootstrap.sjm",
        ):
            r = run([SJM, "check", rel])
            checks[rel] = {"exit": r["exit"], "tail": r.get("stdout_tail") or r.get("stderr_tail")}
        result["checks"] = checks
        result["status"] = (
            "PASS"
            if result["component7"]["status"] == "PASS"
            and result["emitter"]["status"] == "PASS"
            and all(v["exit"] == 0 for v in checks.values())
            else "FAIL"
        )
    if do_cargo:
        cargo = {}
        for test, expectation in (
            ("self_hosting_bootstrap_harness_test", "blocked"),
            ("self_hosting_anti_circular_test", "blocked"),
            ("phase8_differential_parity_test", "pass"),
        ):
            r = run(
                ["cargo", "test", "-p", "verifier", "--test", test],
                timeout=900,
            )
            text = (r.get("stdout_tail") or "") + (r.get("stderr_tail") or "")
            if expectation == "blocked":
                status = "BLOCKED" if "BLOCKED" in text or "FAILED" in text else "UNEXPECTED"
            else:
                status = "PASS" if r["exit"] == 0 else "FAIL"
            cargo[test] = {"status": status, "exit": r["exit"], "tail": text}
        result["cargo"] = cargo
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-regressions",
        action="store_true",
        help="Do not run Component 7 / emitter regressions.",
    )
    parser.add_argument(
        "--cargo",
        action="store_true",
        help="Also run the targeted verifier test suites.",
    )
    args = parser.parse_args()

    if not SJM.exists():
        print("FAIL: Stage 0 compiler missing:", SJM)
        return 1

    reg = regressions(not args.skip_regressions, args.cargo)
    probes = capability_probes()
    source_evidence = inspect_source_evidence()

    stage1 = validate_stage1(reg)
    anti = validate_anti_circular()

    stages = {
        "stage0": {
            "status": "PASS"
            if all(
                p["name"] != "stage0_type_error" or p["check_exit"] == 1
                for p in probes
            )
            and any(p["name"] == "stage0_smoke" and p["program_exit"] == 7 for p in probes)
            else "FAIL",
            "reason": "Rust/Cranelift reference front end; not the production compiler.",
            "compiler": str(SJM),
            "compiler_sha256": sha256(SJM),
        },
        "stage1": stage1,
        "stage2": {
            "status": "BLOCKED" if not STAGE2_BIN.exists() else "FAIL",
            "reason": (
                "No Stage 2 artifact. Stage 1 does not exist."
                if not STAGE2_BIN.exists()
                else "Stage 2 artifact exists without a validated Stage 1 transcript."
            ),
            "binary": str(STAGE2_BIN),
            "binary_sha256": sha256(STAGE2_BIN),
        },
        "stage3": {
            "status": "BLOCKED" if not STAGE3_BIN.exists() else "FAIL",
            "reason": (
                "No Stage 3 artifact. Stage 2 does not exist."
                if not STAGE3_BIN.exists()
                else "Stage 3 artifact exists without a validated Stage 2 transcript."
            ),
            "binary": str(STAGE3_BIN),
            "binary_sha256": sha256(STAGE3_BIN),
        },
    }

    blocked = any(s["status"] == "BLOCKED" for s in stages.values()) or anti["status"] == "BLOCKED"
    failed = any(s["status"] == "FAIL" for s in stages.values()) or anti["status"] == "FAIL"
    acceptance = {
        "stage0_to_stage1": stage1["status"],
        "stage1_to_stage2": "BLOCKED" if not STAGE2_BIN.exists() else "FAIL",
        "stage2_to_stage3": "BLOCKED" if not STAGE3_BIN.exists() else "FAIL",
        "independent_artifact_generation": "BLOCKED"
        if not (STAGE2_BIN.exists() and STAGE3_BIN.exists())
        else "FAIL",
        "independent_execution": "BLOCKED",
        "anti_circular": anti["status"],
        "clean_environment_rebuild": "BLOCKED",
        "rust_fallback_detection": "BLOCKED",
    }

    evidence = {
        "schema": "sajimora-bootstrap-evidence-v1",
        "generated_at_utc": now_utc(),
        "git": {
            "commit": run(["git", "rev-parse", "HEAD"]).get("stdout_tail", "").strip(),
            "branch": run(["git", "branch", "--show-current"]).get("stdout_tail", "").strip(),
        },
        "environment": {
            "platform": platform.platform(),
            "python": sys.version.split()[0],
            "sjm": str(SJM),
            "sjm_sha256": sha256(SJM),
            "rustc_available": bool(subprocess.run(["where", "rustc"], capture_output=True).stdout)
            if os.name == "nt"
            else bool(subprocess.run(["which", "rustc"], capture_output=True).stdout),
        },
        "stage0": stages["stage0"],
        "capability_probes": probes,
        "source_evidence": source_evidence,
        "stages": {"stage1": stage1, "stage2": stages["stage2"], "stage3": stages["stage3"]},
        "acceptance": acceptance,
        "anti_circular": anti,
        "rust_independence": {
            "status": "BLOCKED",
            "reason": "Stage 0 build uses Cranelift and can fall back to rustc; no Stage 2/3.",
            "build_uses_rustc": source_evidence["build_uses_rustc"],
            "build_uses_cranelift_native_object": source_evidence[
                "build_uses_cranelift_native_object"
            ],
        },
        "regressions": reg,
        "blockers": [
            "No real source-driven frontend in .sjm: pure lexer/parser/typechecker remain fixed test suites.",
            "No genuine Stage 1 compiler or sequential transcript.",
            "Host file I/O and dynamic buffers exist only in the Stage 0 host; a pure Stage 1/2/3 runtime implementation is still required.",
            "Linux AOT host I/O is not implemented (Windows kernel32 path only).",
            "host_argc/host_arg and raw host_alloc/realloc/free are not exposed; the proof uses fixed paths and the growable buffer.",
            "Stage 0 still depends on Rust/Cranelift and can invoke rustc/rust-lld/MSVC.",
        ],
    }

    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2), encoding="utf-8")

    print("Stage 0: ", stages["stage0"]["status"])
    print("Stage 1: ", stage1["status"], "-", stage1.get("reason", ""))
    print("Stage 2:  BLOCKED")
    print("Stage 3:  BLOCKED")
    print("Anti-circular:", anti["status"], "-", anti.get("reason", ""))
    print("Regressions:", reg.get("status", "SKIPPED"))
    print("Evidence:", EVIDENCE_PATH)

    if reg.get("status") == "FAIL":
        print("FAIL: regression gate failed")
        return 1
    if failed:
        print("FAIL: invalid bootstrap evidence")
        return 1
    if blocked:
        print("BLOCKED: bootstrap evidence is missing; self-hosting is not claimed.")
        return 2
    print("PASS: sequential bootstrap evidence validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
