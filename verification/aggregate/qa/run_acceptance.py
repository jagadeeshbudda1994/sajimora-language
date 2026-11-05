#!/usr/bin/env python3
"""Independent acceptance harness for the Sajimora aggregate foundation.

For every fixture the harness runs the four independent observations that the
Stage 1 adversarial audit requires:

    Stage 0 reference   sjm run <fixture>          (Rust/Cranelift bootstrap)
    C7 interpreter      c7_lower -> c7_exec        (pure .sjm pipeline)
    native artifact     c7_lower -> c7_native      (PE32+ executed separately)
    Python oracle       oracle.py                  (no compiler involved)

Output files are compared byte for byte.  Exit codes are compared only in
addition, never instead: the Windows process exit channel is 32 bits wide and
cannot observe aggregates or 64-bit results (audit finding F1).

Failure semantics
-----------------
A stage that cannot run reports BLOCKED with the exact stage exit code,
diagnostic STATUS and artifact state.  It is never reported as PASS.  A stage
selection that omits a required observation yields INCOMPLETE, never PASS.  A
comparison that ran and disagreed yields FAIL.  The oracle wins every conflict.

This harness deliberately does not run the c7_exec/c7_native composers: doing so
would modify sjm-core/frontend and is owned by the integration lead.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
QA_ROOT = HERE
ROOT = HERE.parents[2]
FIXTURES = HERE / "fixtures"
WORK = HERE / "work"
BIN = WORK / "bin"
SANDBOXES = WORK / "sandboxes"
EVIDENCE = WORK / "acceptance-results.json"

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "verification" / "pure_backend"))
import oracle  # noqa: E402
import inspect_pe  # noqa: E402

STAGE_SOURCES = {
    "frontend": ROOT / "sjm-core" / "frontend" / "frontend.sjm",
    "checker": ROOT / "sjm-core" / "frontend" / "checker.sjm",
    "c7_lower": ROOT / "sjm-core" / "frontend" / "c7_lower.sjm",
    "c7_exec": ROOT / "sjm-core" / "frontend" / "c7_exec.sjm",
    "c7_native": ROOT / "sjm-core" / "frontend" / "c7_native.sjm",
}
STAGE_EXES = {name: BIN / (name + ".exe") for name in STAGE_SOURCES}
FORBIDDEN = [b"cranelift", b"rust", b"interpreter", b"sjm-core", b"stage0", b"sjm.exe"]

CATEGORY_BLOCKER = {
    "control": "scalar positive control",
    "records": "c7_lower rejects top-level define record (kind 32); IR ops 16-18/machine 28-29 absent",
    "lists": "c7_lower has no List of Int literal/index/host_buf lowering (host call and list IR absent)",
    "arguments": "c7_lower parameter/argument width does not admit the fixture",
    "recursion": "host file output helper lowering absent (fixture writes a byte-exact artifact)",
    "files": "host_read_file/host_write_file lowering and native file runtime absent",
    "integers": "host file output helper lowering absent",
    "arena": "record allocation/arena runtime absent",
    "malformed-records": "expected checker rejection",
    "unsupported": "expected checker/lowerer rejection",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str | None:
    return sha256_bytes(path.read_bytes()) if path.exists() else None


def signed32(value: int) -> int:
    return value - (1 << 32) if value >= (1 << 31) else value


def status_line(path: Path) -> int | None:
    try:
        parts = path.read_text(encoding="utf-8", errors="replace").split()
        if len(parts) >= 2 and parts[0] == "STATUS":
            return int(parts[1])
    except (OSError, ValueError):
        return None
    return None


def text_of(proc: subprocess.CompletedProcess) -> str:
    return (proc.stdout or "") + (proc.stderr or "")


def tail(text: str, limit: int = 500) -> str:
    text = text.strip()
    return text[-limit:] if len(text) > limit else text


def run(cmd, cwd: Path, timeout: int, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout,
        env=env,
    )


def fresh_dir(path: Path) -> Path:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


def compare_files(expected: dict[str, bytes], actual_dir: Path) -> dict:
    missing: list[str] = []
    mismatched: list[dict] = []
    for name, data in expected.items():
        path = actual_dir / name
        if not path.exists():
            missing.append(name)
            continue
        got = path.read_bytes()
        if got != data:
            mismatched.append({
                "file": name,
                "expected_sha256": sha256_bytes(data),
                "actual_sha256": sha256_bytes(got),
                "expected_bytes": len(data),
                "actual_bytes": len(got),
            })
    return {"ok": not missing and not mismatched, "missing": missing, "mismatched": mismatched}


def artifact_files(directory: Path) -> dict[str, str]:
    out = {}
    if directory.exists():
        for path in sorted(directory.iterdir()):
            if path.is_file() and path.suffix.lower() not in {".exe", ".dll"}:
                out[path.name] = sha256_file(path) or ""
    return out


@dataclass
class CaseResult:
    case_id: str
    category: str
    description: str
    expected_exit: int | str
    stress: bool
    stage0: dict = field(default_factory=dict)
    c7: dict = field(default_factory=dict)
    native: dict = field(default_factory=dict)
    observations: list[str] = field(default_factory=list)

    def to_json(self) -> dict:
        return {
            "case": self.case_id,
            "category": self.category,
            "description": self.description,
            "expected_exit": self.expected_exit,
            "stress": self.stress,
            "stage0": self.stage0,
            "c7": self.c7,
            "native": self.native,
            "observations": self.observations,
        }


class Harness:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.sjm = Path(args.sjm) if args.sjm else None
        self.selected = set(args.stages)
        self.include_stress = args.include_stress
        self.results: list[CaseResult] = []
        self.builds: dict[str, dict] = {}
        self.blocked_stage_binaries: str | None = None
        self.observations: list[str] = []
        self.determinism: dict = {"status": "NOT RUN", "reason": "not attempted"}
        self.stage0_available = False
        self.stage0_reason = ""

    # ------------------------------------------------------------------
    # Toolchain
    # ------------------------------------------------------------------
    def resolve_toolchain(self) -> None:
        candidates = []
        if self.sjm:
            candidates.append(self.sjm)
        env_sjm = os.environ.get("SJM")
        if env_sjm:
            candidates.append(Path(env_sjm))
        candidates.append(ROOT / "target" / "debug" / "sjm.exe")
        candidates.append(ROOT / "target" / "release" / "sjm.exe")
        for candidate in candidates:
            if candidate and candidate.exists():
                self.sjm = candidate.resolve()
                self.stage0_available = True
                self.stage0_reason = ""
                return
        self.sjm = None
        self.stage0_available = False
        self.stage0_reason = (
            "Stage 0 host compiler not found; pass --sjm <path> or set SJM. "
            "Checked: --sjm, $SJM, target/debug/sjm.exe, target/release/sjm.exe"
        )

    def build_stages(self) -> None:
        need = []
        if "c7" in self.selected:
            need += ["frontend", "checker", "c7_lower", "c7_exec"]
        if "native" in self.selected or self.args.determinism:
            need += ["frontend", "checker", "c7_lower", "c7_native"]
        need = sorted(set(need))
        for name in need:
            src = STAGE_SOURCES[name]
            exe = STAGE_EXES[name]
            if exe.exists() and not self.args.rebuild_stages:
                self.builds[name] = {"status": "PRESENT", "exe": str(exe), "sha256": sha256_file(exe)}
                continue
            if not self.stage0_available:
                self.builds[name] = {"status": "BLOCKED", "reason": self.stage0_reason}
                continue
            exe.parent.mkdir(parents=True, exist_ok=True)
            try:
                proc = run([self.sjm, "build", src, "--output", exe, "--target", "standalone"],
                           ROOT, timeout=600)
            except subprocess.TimeoutExpired:
                self.builds[name] = {"status": "BLOCKED", "reason": "build timeout"}
                continue
            out = text_of(proc)
            ok = proc.returncode == 0 and exe.exists() and "native Cranelift backend" in out
            self.builds[name] = {
                "status": "BUILT" if ok else "BLOCKED",
                "exit": proc.returncode,
                "exe": str(exe),
                "sha256": sha256_file(exe),
                "reason": "" if ok else tail(out),
            }
        blocked_builds = [name for name in need
                          if self.builds.get(name, {}).get("status") == "BLOCKED"]
        missing = [name for name in need if not STAGE_EXES[name].exists()]
        if blocked_builds or missing:
            self.blocked_stage_binaries = "stage binaries not accepted: " + (
                "build blocked: " + ", ".join(blocked_builds) if blocked_builds
                else "missing: " + ", ".join(missing)
            )

    def stage_exes_ready(self) -> bool:
        return self.blocked_stage_binaries is None

    # ------------------------------------------------------------------
    # Stage 0
    # ------------------------------------------------------------------
    def run_stage0(self, case: oracle.Case, fixture: Path, sandbox: Path) -> dict:
        if case.stage0 == "skip":
            return {"status": "SKIPPED", "reason": case.skip_reason}
        if not self.stage0_available:
            return {"status": "BLOCKED", "reason": self.stage0_reason}
        fresh_dir(sandbox)
        timeout = 600 if case.stress or case.id in {"list_len100000", "file_write_large"} else 300
        try:
            proc = run([self.sjm, "run", fixture], sandbox, timeout)
        except subprocess.TimeoutExpired:
            return {"status": "BLOCKED", "reason": "Stage 0 timeout"}
        out = text_of(proc)
        match = re.search(r"Exit Status Code:\s*(-?\d+)", out)
        exit_value = int(match.group(1)) if match else None
        files = compare_files(case.expected_files, sandbox)
        detail = {
            "returncode": proc.returncode,
            "signed_returncode": signed32(proc.returncode),
            "reported_exit": exit_value,
            "files": files,
            "artifact_files": artifact_files(sandbox),
            "tail": tail(out),
        }
        mode = case.stage0
        if mode == "match":
            ok = proc.returncode == 0 and exit_value == case.expected_exit and files["ok"]
            detail["status"] = "PASS" if ok else "FAIL"
            if case.expected_exit is not None and not isinstance(case.expected_exit, int):
                detail["status"] = "FAIL"
                detail["reason"] = "oracle mode mismatch"
            return detail
        if mode == "abort":
            ok = signed32(proc.returncode) == 134 and files["ok"]
            detail["status"] = "PASS" if ok else "FAIL"
            detail["reason"] = "" if ok else "expected fail-closed exit 134 and exact pre-abort marker"
            return detail
        if mode == "reject":
            rejected = proc.returncode != 0 and ("FATAL ERROR" in out or "Error:" in out)
            detail["status"] = "PASS" if rejected else "FAIL"
            detail["reason"] = "" if rejected else "Stage 0 accepted a program the contract rejects"
            return detail
        if mode == "grammar_gap":
            rejected = proc.returncode != 0
            detail["status"] = "GAP" if rejected else "GAP-UNEXPECTED"
            detail["reason"] = case.skip_reason
            if rejected:
                self.observations.append(
                    "STAGE0-GRAMMAR-GAP %s: %s" % (case.id, case.skip_reason)
                )
            else:
                self.observations.append(
                    "STAGE0-UNEXPECTED-ACCEPT %s: Stage 0 compiled a fixture expected to need a Stage 1 extension" % case.id
                )
            return detail
        if mode == "observe":
            detail["status"] = "OBSERVED"
            accepted = exit_value is not None
            detail["accepted"] = accepted
            detail["teardown_returncode"] = signed32(proc.returncode)
            if case.expected_exit == "reject":
                if accepted:
                    detail["reason"] = "observed: ran and reported exit %s (contract requires rejection)" % exit_value
                    note = ""
                    if signed32(proc.returncode) != 0:
                        note = " then crashed with return code %s" % signed32(proc.returncode)
                    self.observations.append(
                        "STAGE0-CONTRACT-GAP %s: Stage 0 accepted a program the frozen Stage 1 contract requires to be rejected%s"
                        % (case.id, note)
                    )
                else:
                    detail["reason"] = "observed: rejected"
            return detail
        return {"status": "SKIPPED", "reason": "unknown mode %r" % mode}

    # ------------------------------------------------------------------
    # C7 pipeline
    # ------------------------------------------------------------------
    def prepare_pipeline(self, sandbox: Path, fixture: Path) -> None:
        fresh_dir(sandbox)
        (sandbox / "verification" / "frontend" / "work").mkdir(parents=True)
        (sandbox / "verification" / "pure_backend" / "work").mkdir(parents=True)
        shutil.copyfile(fixture, sandbox / "verification" / "frontend" / "work" / "input.sjm")

    def run_pipeline(self, case: oracle.Case, fixture: Path, sandbox: Path) -> dict:
        if not self.stage_exes_ready():
            return {"status": "BLOCKED", "reason": self.blocked_stage_binaries or "stage binaries missing",
                    "blocker": CATEGORY_BLOCKER.get(case.category, "")}
        self.prepare_pipeline(sandbox, fixture)
        stages = {}
        for name in ("frontend", "checker", "c7_lower"):
            exe = STAGE_EXES[name]
            try:
                proc = run([exe], sandbox, 300)
            except subprocess.TimeoutExpired:
                stages[name] = {"exit": None, "timeout": True}
                return {"status": "BLOCKED", "reason": "%s timeout" % name, "stages": stages,
                        "blocker": CATEGORY_BLOCKER.get(case.category, "")}
            stages[name] = {
                "exit": proc.returncode,
                "signed_exit": signed32(proc.returncode),
                "tail": tail(text_of(proc), 300),
            }
            if proc.returncode != 0:
                break
        fw = sandbox / "verification" / "frontend" / "work"
        pw = sandbox / "verification" / "pure_backend" / "work"
        type_codes: list[str] = []
        try:
            for line in (fw / "type_diag.txt").read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("D "):
                    type_codes.append(line.strip())
        except OSError:
            pass
        diag = {
            "frontend_diag": status_line(fw / "diag.txt"),
            "type_diag": status_line(fw / "type_diag.txt"),
            "c7_diag": status_line(pw / "c7_diag.txt"),
            "type_diag_codes": type_codes,
        }
        artifacts = {
            "c7ir": (pw / "c7ir.txt").exists(),
            "native_exe": (pw / "native.exe").exists(),
        }
        stages_out = {
            "stages": stages,
            "diagnostics": diag,
            "artifacts": artifacts,
            "c7ir_sha256": sha256_file(pw / "c7ir.txt"),
        }
        # Clean rejection: parser/checker/lowerer fail closed and no artifact appears.
        checker_reject = stages.get("checker", {}).get("exit") == 3 and (diag["type_diag"] or 0) >= 1
        lower_reject = stages.get("c7_lower", {}).get("exit") == 9 and diag["c7_diag"] == 1
        parser_reject = (stages.get("frontend", {}).get("exit", 0) not in (0, None)
                         and diag["frontend_diag"] == 1)
        clean_reject = (not artifacts["c7ir"] and not artifacts["native_exe"]
                        and (checker_reject or lower_reject or parser_reject))
        def blocked_reason(failed: str) -> str:
            exit_code = stages.get(failed, {}).get("exit")
            if failed == "frontend":
                return ("frontend exit %s (frontend diag STATUS %s): parser/lexer cannot express "
                        "this fixture in the current stage" % (exit_code, diag.get("frontend_diag")))
            if failed == "checker":
                return ("checker exit 3 with %d diagnostic(s): a valid fixture was rejected before "
                        "lowering" % len(type_codes))
            return ("c7_lower exit %s (c7_diag STATUS %s): %s"
                    % (exit_code, diag.get("c7_diag"),
                       CATEGORY_BLOCKER.get(case.category, "construct not implemented in this baseline")))

        if clean_reject and case.expected_exit == "reject":
            stages_out["status"] = "REJECTED"
            stages_out["reason"] = (
                "checker exit 3 with %d diagnostic(s)" % len(type_codes) if checker_reject
                else ("c7_lower exit 9 with STATUS 1" if lower_reject else "parser rejected")
            )
            return stages_out
        if clean_reject:
            failed = next((n for n in ("frontend", "checker", "c7_lower")
                           if stages.get(n, {}).get("exit", 0) != 0), "unknown")
            stages_out["status"] = "BLOCKED"
            stages_out["reason"] = blocked_reason(failed)
            return stages_out
        if any(stages.get(name, {}).get("exit", 0) != 0 for name in ("frontend", "checker", "c7_lower")):
            failed = next((n for n in ("frontend", "checker", "c7_lower")
                           if stages.get(n, {}).get("exit", 0) != 0), "unknown")
            stages_out["status"] = "BLOCKED"
            stages_out["reason"] = blocked_reason(failed) + " (diagnostics %s)" % diag
            return stages_out
        stages_out["status"] = "LOWERED"
        if not artifacts["c7ir"]:
            stages_out["status"] = "BLOCKED"
            stages_out["reason"] = "c7_lower exited 0 but wrote no c7ir.txt"
        return stages_out

    def run_c7(self, case: oracle.Case, pipeline: dict, sandbox: Path) -> dict:
        if case.c7 == "skip":
            return {"status": "SKIPPED", "reason": case.skip_reason or "interpreter stress run excluded"}
        if case.c7 == "stress" and not self.include_stress:
            return {"status": "SKIPPED", "reason": "stress case excluded (pass --include-stress)"}
        if pipeline.get("status") == "REJECTED":
            if case.expected_exit == "reject":
                return {"status": "PASS", "reason": "rejected before artifact", "pipeline": pipeline}
            return {
                "status": "BLOCKED",
                "reason": "pipeline rejected a valid fixture before the interpreter: %s"
                          % (pipeline.get("stages") or pipeline.get("diagnostics")),
                "pipeline": pipeline,
            }
        if pipeline.get("status") != "LOWERED":
            return {"status": "BLOCKED", "reason": pipeline.get("reason", "pipeline blocked"), "pipeline": pipeline}
        if case.expected_exit == "reject":
            return {"status": "FAIL", "reason": "interpreter pipeline produced C7 IR for a program the contract rejects",
                    "pipeline": pipeline}
        pw = sandbox / "verification" / "pure_backend" / "work"
        for leftover in (pw / "c7_result.txt", pw / "c7_run_diag.txt", pw / "c7_emit.txt"):
            if leftover.exists():
                leftover.unlink()
        timeout = 600 if case.stress or case.id in {"list_len100000", "file_write_large", "arena_exhaust"} else 300
        try:
            proc = run([STAGE_EXES["c7_exec"]], sandbox, timeout)
        except subprocess.TimeoutExpired:
            return {"status": "BLOCKED", "reason": "c7_exec timeout", "pipeline": pipeline}
        result = None
        try:
            result = int((pw / "c7_result.txt").read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            result = None
        diag = status_line(pw / "c7_run_diag.txt")
        files = compare_files(case.expected_files, sandbox)
        detail = {
            "returncode": proc.returncode,
            "signed_returncode": signed32(proc.returncode),
            "result": result,
            "diag": diag,
            "files": files,
            "tail": tail(text_of(proc)),
            "pipeline": pipeline,
        }
        if case.expected_exit == "abort:134":
            ok = signed32(proc.returncode) == 134 and files["ok"]
            detail["status"] = "PASS" if ok else "FAIL"
            detail["reason"] = "" if ok else "expected interpreter abort 134 with exact marker"
            return detail
        if case.c7 == "stress":
            if proc.returncode == 0 and result == case.expected_exit and files["ok"]:
                detail["status"] = "STRESS-PASS"
            elif proc.returncode != 0 and not files["mismatched"]:
                detail["status"] = "STRESS-FAIL-CLOSED"
            else:
                detail["status"] = "FAIL"
                detail["reason"] = "silent wrong result or corrupted partial output"
            return detail
        # Driver diagnostic convention: STATUS 0 = success, STATUS 1 = failure.
        if proc.returncode != 0 or diag != 0:
            detail["status"] = "BLOCKED"
            detail["reason"] = "c7_exec exit %s, diag %s (interpreter/runtime helper unavailable)" % (
                proc.returncode, diag)
            return detail
        ok = result == case.expected_exit and files["ok"]
        detail["status"] = "PASS" if ok else "FAIL"
        if not ok:
            detail["reason"] = "interpreter result/file mismatch"
        return detail

    # ------------------------------------------------------------------
    # Native artifact
    # ------------------------------------------------------------------
    def run_native(self, case: oracle.Case, pipeline: dict, sandbox: Path, run_dir: Path) -> dict:
        if case.native == "skip":
            return {"status": "SKIPPED", "reason": case.skip_reason or "native stress run excluded"}
        if case.native == "stress" and not self.include_stress:
            return {"status": "SKIPPED", "reason": "stress case excluded (pass --include-stress)"}
        if pipeline.get("status") == "REJECTED":
            if case.expected_exit == "reject":
                return {"status": "PASS", "reason": "rejected before native artifact", "pipeline": pipeline}
            return {
                "status": "BLOCKED",
                "reason": "pipeline rejected a valid fixture before the native stage: %s"
                          % (pipeline.get("stages") or pipeline.get("diagnostics")),
                "pipeline": pipeline,
            }
        if pipeline.get("status") != "LOWERED":
            return {"status": "BLOCKED", "reason": pipeline.get("reason", "pipeline blocked"), "pipeline": pipeline}
        if case.expected_exit == "reject":
            return {"status": "FAIL", "reason": "native pipeline produced C7 IR for rejected source", "pipeline": pipeline}
        pw = sandbox / "verification" / "pure_backend" / "work"
        for leftover in (pw / "native.exe", pw / "native_diag.txt", pw / "native_meta.txt"):
            if leftover.exists():
                leftover.unlink()
        timeout = 600 if case.stress or case.id in {"list_len100000", "file_write_large", "arena_exhaust"} else 300
        try:
            proc = run([STAGE_EXES["c7_native"]], sandbox, timeout)
        except subprocess.TimeoutExpired:
            return {"status": "BLOCKED", "reason": "c7_native timeout", "pipeline": pipeline}
        exe = pw / "native.exe"
        diag = status_line(pw / "native_diag.txt")
        detail = {
            "compile_exit": proc.returncode,
            "compile_diag": diag,
            "compile_tail": tail(text_of(proc), 400),
            "pipeline": pipeline,
        }
        if proc.returncode != 0 or diag != 0 or not exe.exists():
            detail["status"] = "BLOCKED"
            detail["reason"] = "c7_native exit %s, diag %s, artifact=%s" % (
                proc.returncode, diag, exe.exists())
            return detail
        detail["sha256"] = sha256_file(exe)
        detail["size"] = exe.stat().st_size
        try:
            pe = inspect_pe.validate(exe)
            detail["pe"] = {
                "machine": pe["machine"],
                "subsystem": pe["subsystem"],
                "image_base": pe["image_base"],
                "entry_rva": pe["entry_rva"],
                "sections": [s["name"] for s in pe["sections"]],
                "bss_raw_size": next((s["raw_size"] for s in pe["sections"] if s["name"] == ".bss"), None),
                "imports": pe["imports"],
            }
        except Exception as exc:  # noqa: BLE001 - reported as evidence
            detail["pe"] = {"error": str(exc)}
        raw = exe.read_bytes().lower()
        detail["forbidden_strings"] = [token.decode() for token in FORBIDDEN if token in raw]
        # Separate process: fresh directory, no compiler/IR present.
        fresh_dir(run_dir)
        run_exe = run_dir / "native.exe"
        shutil.copyfile(exe, run_exe)
        detail["run_dir_pre"] = sorted(p.name for p in run_dir.iterdir())
        env = {
            "SystemRoot": os.environ.get("SystemRoot", "C:\\Windows"),
            "PATH": os.environ.get("PATH", "C:\\Windows\\System32"),
            "TEMP": os.environ.get("TEMP", str(run_dir)),
            "TMP": os.environ.get("TMP", str(run_dir)),
        }
        try:
            ran = subprocess.run([str(run_exe)], cwd=str(run_dir), capture_output=True,
                                 text=True, errors="replace", timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            detail["status"] = "FAIL"
            detail["reason"] = "native execution timeout"
            return detail
        files = compare_files(case.expected_files, run_dir)
        detail.update({
            "run_returncode": ran.returncode,
            "run_signed_returncode": signed32(ran.returncode),
            "run_files": files,
            "run_tail": tail(text_of(ran)),
            "run_dir_post": sorted(p.name for p in run_dir.iterdir()),
        })
        if case.expected_exit == "abort:134":
            ok = signed32(ran.returncode) == 134 and files["ok"]
            detail["status"] = "PASS" if ok else "FAIL"
            detail["reason"] = "" if ok else "expected native fail-closed exit 134 with exact marker"
            return detail
        if case.native == "stress":
            if ran.returncode == 0 and files["ok"]:
                detail["status"] = "STRESS-PASS"
            elif ran.returncode != 0 and not files["mismatched"]:
                detail["status"] = "STRESS-FAIL-CLOSED"
            else:
                detail["status"] = "FAIL"
                detail["reason"] = "stress run did not fail closed cleanly"
            return detail
        exit_observable = isinstance(case.expected_exit, int) and 0 <= case.expected_exit < (1 << 31)
        exit_ok = True
        if exit_observable:
            exit_ok = signed32(ran.returncode) == case.expected_exit
        detail["exit_observable"] = exit_observable
        detail["exit_matches"] = exit_ok
        ok = files["ok"] and exit_ok
        detail["status"] = "PASS" if ok else "FAIL"
        if not ok:
            detail["reason"] = (
                "native output files mismatch" if not files["ok"]
                else "native exit %s != expected %s" % (signed32(ran.returncode), case.expected_exit)
            )
        return detail

    # ------------------------------------------------------------------
    # Determinism
    # ------------------------------------------------------------------
    def determinism_check(self, cases: list[oracle.Case]) -> dict:
        if not self.args.determinism:
            return {"status": "NOT RUN", "reason": "disabled by --no-determinism"}
        if "native" not in self.selected:
            return {"status": "BLOCKED", "reason": "native stage not selected"}
        if not self.stage_exes_ready():
            return {"status": "BLOCKED", "reason": self.blocked_stage_binaries or "stage binaries missing"}
        case = next((c for c in cases if c.id == self.args.determinism_case), None)
        if case is None:
            return {"status": "BLOCKED", "reason": "determinism case %r not in oracle" % self.args.determinism_case}
        fixture = FIXTURES / (case.id + ".sjm")
        hashes = []
        runs = []
        for round_no in (1, 2):
            sandbox = fresh_dir(SANDBOXES / ("det-%s-%d" % (case.id, round_no)))
            pipeline = self.run_pipeline(case, fixture, sandbox)
            if pipeline.get("status") != "LOWERED":
                return {
                    "status": "BLOCKED",
                    "reason": "determinism pipeline blocked: %s" % pipeline.get("reason"),
                    "case": case.id,
                    "round": round_no,
                    "pipeline": pipeline,
                }
            pw = sandbox / "verification" / "pure_backend" / "work"
            try:
                proc = run([STAGE_EXES["c7_native"]], sandbox, 300)
            except subprocess.TimeoutExpired:
                return {"status": "BLOCKED", "reason": "determinism c7_native timeout", "case": case.id}
            exe = pw / "native.exe"
            diag = status_line(pw / "native_diag.txt")
            if proc.returncode != 0 or diag != 0 or not exe.exists():
                return {
                    "status": "BLOCKED",
                    "reason": "determinism c7_native exit %s diag %s artifact=%s" % (
                        proc.returncode, diag, exe.exists()),
                    "case": case.id,
                }
            exe_hash = sha256_file(exe)
            ir_hash = sha256_file(pw / "c7ir.txt")
            run_dir = fresh_dir(sandbox / "run")
            shutil.copyfile(exe, run_dir / "native.exe")
            try:
                ran = subprocess.run([str(run_dir / "native.exe")], cwd=str(run_dir),
                                     capture_output=True, text=True, errors="replace", timeout=300,
                                     env={"SystemRoot": os.environ.get("SystemRoot", "C:\\Windows"),
                                          "PATH": os.environ.get("PATH", ""),
                                          "TEMP": str(run_dir), "TMP": str(run_dir)})
            except subprocess.TimeoutExpired:
                return {"status": "FAIL", "reason": "determinism native run timeout", "case": case.id}
            runs.append({"returncode": ran.returncode, "files": artifact_files(run_dir),
                         "exit": signed32(ran.returncode)})
            hashes.append({"c7ir": ir_hash, "native_exe": exe_hash})
        ok = len(hashes) == 2 and hashes[0] == hashes[1] and runs[0] == runs[1]
        return {
            "status": "PASS" if ok else "FAIL",
            "case": case.id,
            "rounds": hashes,
            "runs": runs,
            "reason": "" if ok else "two independent compilations/executions differ",
        }

    # ------------------------------------------------------------------
    # Aggregate gates
    # ------------------------------------------------------------------
    def derive(self) -> dict:
        required_reject = [r for r in self.results if r.expected_exit == "reject"]
        stage0_required = ["match", "abort", "reject"]
        stage0_ran = []
        stage0_mismatch = []
        for result in self.results:
            mode = oracle.CASES_BY_ID[result.case_id].stage0
            if mode in stage0_required:
                stage0_ran.append(result.stage0)
                if result.stage0.get("status") == "FAIL":
                    stage0_mismatch.append(result.case_id)

        def state(entries: list[dict], ok_states: set[str]) -> bool:
            return all(e.get("status") in ok_states for e in entries)

        def tri(entries: list[dict], ok_states: set[str], block_states: set[str]) -> bool | None:
            if any(e.get("status") == "FAIL" for e in entries):
                return False
            if any(e.get("status") in block_states for e in entries):
                return None
            return all(e.get("status") in ok_states for e in entries)

        c7_entries = [r.c7 for r in self.results]
        native_entries = [r.native for r in self.results]
        reject_entries = [r for r in required_reject]
        reject_status = []
        for result in reject_entries:
            c7 = result.c7
            native = result.native
            valid = (c7.get("status") == "PASS" and native.get("status") == "PASS")
            blocked = (c7.get("status") == "BLOCKED" or native.get("status") == "BLOCKED")
            reject_status.append((result.case_id, valid, blocked))

        malformed_ok = True
        if any(blocked for _, _, blocked in reject_status if blocked):
            malformed_state = None
        elif any(not valid for _, valid, _ in reject_status):
            malformed_state = False
        else:
            malformed_state = True

        file_mismatches = []
        for result in self.results:
            for stage_name in ("stage0", "c7", "native"):
                entry = getattr(result, stage_name)
                if entry.get("status") not in ("PASS", "FAIL", "STRESS-PASS", "STRESS-FAIL-CLOSED"):
                    continue
                files = entry.get("files") or entry.get("run_files") or {}
                if files and files.get("missing"):
                    file_mismatches.append("%s/%s missing %s" % (result.case_id, stage_name, files["missing"]))
                if files and files.get("mismatched"):
                    file_mismatches.append("%s/%s mismatched %s" % (
                        result.case_id, stage_name,
                        [m["file"] for m in files["mismatched"]]))

        abort_entries = []
        abort_blocked = False
        abort_failed = False
        for result in self.results:
            case = oracle.CASES_BY_ID[result.case_id]
            if case.expected_exit != "abort:134":
                continue
            for stage_name, mode in (("stage0", case.stage0), ("c7", case.c7), ("native", case.native)):
                if mode in ("skip",):
                    continue
                entry = getattr(result, stage_name)
                abort_entries.append({"case": result.case_id, "stage": stage_name,
                                      "status": entry.get("status")})
                if entry.get("status") == "FAIL":
                    abort_failed = True
                if entry.get("status") == "BLOCKED":
                    abort_blocked = True
        abort_state = False if abort_failed else (None if abort_blocked else True)

        native_pairs = [(r, r.native) for r in self.results
                        if r.native.get("sha256") and r.native.get("status") in
                        ("PASS", "FAIL", "STRESS-PASS", "STRESS-FAIL-CLOSED")]
        aggregate_pairs = [(r, e) for r, e in native_pairs
                           if oracle.CASES_BY_ID[r.case_id].category != "control"]
        pe_state = None
        pe_details = []
        if aggregate_pairs:
            pe_ok = True
            for result, entry in aggregate_pairs:
                pe = entry.get("pe") or {}
                if "error" in pe:
                    pe_ok = False
                    pe_details.append(pe["error"])
                    continue
                sections = pe.get("sections") or []
                bss = pe.get("bss_raw_size")
                imports = pe.get("imports") or []
                dlls = [i["dll"].lower() for i in imports]
                funcs = [f["name"] for i in imports for f in i["functions"] if isinstance(f, dict)]
                ok = (len(sections) >= 3 and ".data" in sections and ".bss" in sections
                      and bss == 0 and "kernel32.dll" in dlls and "ExitProcess" in funcs
                      and not entry.get("forbidden_strings"))
                pe_ok = pe_ok and ok
                if not ok:
                    pe_details.append({
                        "case": result.case_id,
                        "sections": sections, "bss_raw_size": bss,
                        "dlls": dlls,
                        "forbidden": entry.get("forbidden_strings"),
                    })
            pe_state = pe_ok
        io_import_state = None
        io_entries = [r for r in self.results
                      if oracle.CASES_BY_ID[r.case_id].io and r.native.get("sha256")
                      and r.native.get("status") == "PASS"]
        if io_entries:
            io_ok = True
            for result in io_entries:
                imports = (result.native.get("pe") or {}).get("imports") or []
                funcs = {f["name"] for i in imports for f in i["functions"] if isinstance(f, dict)}
                need = {"CreateFileA", "ReadFile", "WriteFile", "CloseHandle"}
                io_ok = io_ok and need.issubset(funcs) and bool({"GetFileSize", "GetFileSizeEx"} & funcs)
            io_import_state = io_ok

        separate_state = None
        separate_entries = [r.native for r in self.results
                            if r.native.get("sha256")
                            and r.native.get("status") in
                            ("PASS", "FAIL", "STRESS-PASS", "STRESS-FAIL-CLOSED")]
        if separate_entries:
            separate_state = all(
                e.get("run_dir_pre") == ["native.exe"] for e in separate_entries
            )

        control = next((r for r in self.results if r.case_id == "control_scalar"), None)
        if control is None or self.selected != {"stage0", "c7", "native"}:
            control_state = None
        elif not self.stage0_available or not self.stage_exes_ready():
            control_state = None
        else:
            pe = control.native.get("pe") or {}
            control_state = (
                control.stage0.get("status") == "PASS"
                and control.c7.get("status") == "PASS"
                and control.native.get("status") == "PASS"
                and "error" not in pe
                and not control.native.get("forbidden_strings")
            )

        observed_stage0 = "stage0" in self.selected
        observed_c7 = "c7" in self.selected
        observed_native = "native" in self.selected
        fixture_ids = {path.stem for path in FIXTURES.glob("*.sjm")}
        case_ids = set(oracle.CASES_BY_ID)
        corpus_missing = sorted(case_ids - fixture_ids)
        corpus_extra = sorted(fixture_ids - case_ids)

        gates = {
            "oracle_valid": not oracle.validate_oracle(),
            "fixture_corpus": not corpus_missing and not corpus_extra,
            "stage0_reference": (None if (not self.stage0_available or not observed_stage0)
                                 else (False if stage0_mismatch else True)),
            "stage1_c7": (None if not observed_c7
                          else tri(c7_entries, {"PASS", "SKIPPED", "STRESS-PASS", "STRESS-FAIL-CLOSED"},
                                   {"BLOCKED"})),
            "stage1_native": (None if not observed_native
                              else tri(native_entries, {"PASS", "SKIPPED", "STRESS-PASS", "STRESS-FAIL-CLOSED"},
                                       {"BLOCKED"})),
            "malformed_and_unsupported_rejected": (None if not (observed_c7 and observed_native)
                                                   else malformed_state),
            "byte_exact_outputs": not file_mismatches,
            "fail_closed_abort": abort_state,
            "pe_contract": pe_state,
            "io_import_contract": io_import_state,
            "determinism": (None if self.determinism.get("status") == "BLOCKED"
                            else (True if self.determinism.get("status") == "PASS" else
                                  (False if self.determinism.get("status") == "FAIL" else None))),
            "separate_process": separate_state,
            "positive_control": control_state,
        }
        return {
            "gates": gates,
            "file_mismatches": file_mismatches,
            "corpus": {"missing": corpus_missing, "extra": corpus_extra},
            "malformed": [{"case": c, "valid": v, "blocked": b} for c, v, b in reject_status],
            "abort": abort_entries,
            "pe_details": pe_details,
        }

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def select_cases(self) -> list[oracle.Case]:
        cases = list(oracle.CASES)
        if self.args.case:
            wanted = set()
            for item in self.args.case:
                wanted.update(part.strip() for part in item.split(",") if part.strip())
            unknown = wanted - set(oracle.CASES_BY_ID)
            if unknown:
                raise SystemExit("unknown --case: %s" % ", ".join(sorted(unknown)))
            cases = [c for c in cases if c.id in wanted]
        if self.args.limit:
            cases = cases[: self.args.limit]
        return cases

    def run_case(self, case: oracle.Case, index: int, total: int) -> CaseResult:
        fixture = FIXTURES / (case.id + ".sjm")
        if not fixture.exists():
            raise SystemExit("missing fixture: %s" % fixture)
        result = CaseResult(case.id, case.category, case.description, case.expected_exit, case.stress)
        if self.args.verbose:
            print("[%d/%d] %s" % (index, total, case.id))
        if "stage0" in self.selected:
            result.stage0 = self.run_stage0(
                case, fixture, SANDBOXES / ("stage0-" + case.id))
        else:
            result.stage0 = {"status": "SKIPPED", "reason": "stage0 not selected"}
        pipeline = None
        if ("c7" in self.selected) or ("native" in self.selected):
            pipeline = self.run_pipeline(case, fixture, SANDBOXES / ("stage1-" + case.id))
            result.c7 = (self.run_c7(case, pipeline, SANDBOXES / ("stage1-" + case.id))
                         if "c7" in self.selected
                         else {"status": "SKIPPED", "reason": "c7 not selected"})
            result.native = (self.run_native(case, pipeline, SANDBOXES / ("stage1-" + case.id),
                                             SANDBOXES / ("run-" + case.id))
                             if "native" in self.selected
                             else {"status": "SKIPPED", "reason": "native not selected"})
        else:
            result.c7 = {"status": "SKIPPED", "reason": "c7 not selected"}
            result.native = {"status": "SKIPPED", "reason": "native not selected"}
        result.observations = [o for o in self.observations if o.endswith(case.id) or (" %s:" % case.id) in o]
        return result

    def main(self) -> int:
        self.resolve_toolchain()
        self.build_stages()
        cases = self.select_cases()
        SANDBOXES.mkdir(parents=True, exist_ok=True)
        started = time.time()
        for index, case in enumerate(cases, 1):
            self.results.append(self.run_case(case, index, len(cases)))
        self.determinism = self.determinism_check(cases)
        derived = self.derive()
        elapsed = round(time.time() - started, 1)
        gates = derived["gates"]
        any_false = any(value is False for value in gates.values())
        any_none = any(value is None for value in gates.values())
        complete_selection = self.selected == {"stage0", "c7", "native"}
        if any_false:
            status = "FAIL"
        elif any_none:
            status = "BLOCKED"
        elif not complete_selection:
            status = "INCOMPLETE"
        else:
            status = "PASS"
        stage0_entries = [r.stage0 for r in self.results]
        c7_entries = [r.c7 for r in self.results]
        native_entries = [r.native for r in self.results]

        def counts(entries: list[dict]) -> dict:
            out: dict[str, int] = {}
            for entry in entries:
                key = entry.get("status", "UNKNOWN")
                out[key] = out.get(key, 0) + 1
            return out

        blocked_reasons = {}
        for result in self.results:
            for stage_name, entry in (("stage0", result.stage0), ("c7", result.c7), ("native", result.native)):
                if entry.get("status") == "BLOCKED":
                    blocked_reasons.setdefault(stage_name, []).append({
                        "case": result.case_id,
                        "reason": entry.get("reason", ""),
                    })

        evidence = {
            "schema": "sajimora-aggregate-qa-v1",
            "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "git_commit": run(["git", "rev-parse", "HEAD"], ROOT, 30).stdout.strip(),
            "toolchain": {
                "sjm": str(self.sjm) if self.sjm else None,
                "sjm_sha256": sha256_file(self.sjm) if self.sjm else None,
                "stages": self.builds,
                "composers_run": False,
                "note": "c7_exec.sjm/c7_native.sjm are used as committed; the QA harness never runs the composers.",
            },
            "selection": sorted(self.selected),
            "fixture_count": len(oracle.CASES),
            "cases_run": len(self.results),
            "seconds": elapsed,
            "summary": {
                "stage0": counts(stage0_entries),
                "c7": counts(c7_entries),
                "native": counts(native_entries),
            },
            "gates": gates,
            "blocked": blocked_reasons,
            "observations": sorted(set(self.observations)),
            "corpus": derived["corpus"],
            "file_mismatches": derived["file_mismatches"],
            "malformed": derived["malformed"],
            "abort": derived["abort"],
            "pe_details": derived["pe_details"],
            "determinism": self.determinism,
            "results": [r.to_json() for r in self.results],
            "status": status,
        }
        WORK.mkdir(parents=True, exist_ok=True)
        EVIDENCE.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        if self.args.json_out:
            Path(self.args.json_out).write_text(json.dumps(evidence, indent=2), encoding="utf-8")

        print("fixtures: %d  cases run: %d  seconds: %s" % (len(oracle.CASES), len(self.results), elapsed))
        for stage_name in ("stage0", "c7", "native"):
            print("%-7s %s" % (stage_name, counts({"stage0": stage0_entries, "c7": c7_entries,
                                                   "native": native_entries}[stage_name])))
        print("gates:")
        for name, value in gates.items():
            print("  %-38s %s" % (name, {True: "PASS", False: "FAIL", None: "BLOCKED"}[value]))
        if self.observations:
            print("observations (Stage 0 contract gaps, informational):")
            for observation in sorted(set(self.observations)):
                print("  -", observation)
        if blocked_reasons:
            print("blocked reasons:")
            for stage_name, entries in blocked_reasons.items():
                sample = entries[0]
                print("  %-7s %d cases; e.g. %s: %s" % (
                    stage_name, len(entries), sample["case"], sample["reason"]))
        print("determinism:", self.determinism.get("status"), self.determinism.get("reason", ""))
        print("evidence:", EVIDENCE)
        print("STATUS:", status)
        return 0 if status == "PASS" else (1 if status == "FAIL" else 2)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sjm", help="Stage 0 host compiler (default: $SJM, target/debug/sjm.exe)")
    parser.add_argument("--stages", default="stage0,c7,native",
                        help="comma list of stage0,c7,native (oracle always runs)")
    parser.add_argument("--case", action="append", help="run only these case ids (comma separated)")
    parser.add_argument("--limit", type=int, default=0, help="run at most N cases")
    parser.add_argument("--rebuild-stages", action="store_true",
                        help="rebuild the five .sjm pipeline stages with the Stage 0 host")
    parser.add_argument("--include-stress", action="store_true",
                        help="run stress probes (100k recursion, interpreter arena)")
    parser.add_argument("--determinism", dest="determinism", action="store_true", default=True,
                        help="compile a case twice and compare IR/PE/output hashes (default)")
    parser.add_argument("--no-determinism", dest="determinism", action="store_false")
    parser.add_argument("--determinism-case", default="rec_25_fields")
    parser.add_argument("--json-out", help="write a copy of the evidence JSON here")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    selected = {part.strip() for part in args.stages.split(",") if part.strip()}
    unknown = selected - {"stage0", "c7", "native"}
    if unknown:
        parser.error("unknown --stages entries: %s" % ", ".join(sorted(unknown)))
    args.stages = sorted(selected)
    return args


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    return Harness(args).main()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
