#!/usr/bin/env python3
"""G0 clean-build gate for the Sajimora verification harness.

Runs the workspace test suite from a fresh clone at a pinned commit and archives
the raw log plus a machine-readable summary. G0 passes only when cargo exits 0
and every executed test passes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path


SUITE_RE = re.compile(r"^\s+Running (?:unittests )?(.+?)(?: \(target.*\))?$")
RESULT_RE = re.compile(
    r"^test result: (ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored; "
    r"(\d+) measured; (\d+) filtered out"
)
FAILED_TEST_RE = re.compile(r"^test (.+?) \.\.\. FAILED$")
PANIC_RE = re.compile(r"panicked at ([^\n]+):\n(.+)", re.MULTILINE)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_text(args: list[str], cwd: Path | None = None) -> str:
    try:
        return subprocess.check_output(
            args, cwd=str(cwd) if cwd else None, stderr=subprocess.STDOUT, text=True
        ).strip()
    except Exception as exc:  # noqa: BLE001 - environment capture must not abort G0
        return f"<unavailable: {exc}>"


def kill_tree(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    else:
        proc.kill()


def archive_dir(repo: Path, commit: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = repo / "verification" / "artifacts" / "g0" / f"{stamp}-{commit[:8]}"
    suffix = 2
    while out.exists():
        out = repo / "verification" / "artifacts" / "g0" / f"{stamp}-{commit[:8]}-r{suffix}"
        suffix += 1
    out.mkdir(parents=True)
    return out


def parse_log(log_path: Path) -> dict:
    suites: list[dict] = []
    failed_tests: list[dict] = []
    current_suite = "<unknown>"
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = SUITE_RE.match(line)
        if m:
            current_suite = m.group(1).strip()
            continue
        m = FAILED_TEST_RE.match(line)
        if m:
            failed_tests.append({"suite": current_suite, "test": m.group(1)})
            continue
        m = RESULT_RE.match(line)
        if m:
            suites.append(
                {
                    "suite": current_suite,
                    "result": m.group(1),
                    "passed": int(m.group(2)),
                    "failed": int(m.group(3)),
                    "ignored": int(m.group(4)),
                    "measured": int(m.group(5)),
                    "filtered_out": int(m.group(6)),
                }
            )

    counts = {
        "suites": len(suites),
        "passed": sum(s["passed"] for s in suites),
        "failed": sum(s["failed"] for s in suites),
        "ignored": sum(s["ignored"] for s in suites),
        "measured": sum(s["measured"] for s in suites),
        "filtered_out": sum(s["filtered_out"] for s in suites),
    }
    failed_suites = [s for s in suites if s["failed"]]
    text = log_path.read_text(encoding="utf-8", errors="replace")
    panic_messages = [m.group(2).strip() for m in PANIC_RE.finditer(text)]
    taxonomy: dict[str, int] = {}
    for message in panic_messages:
        key = message[:180]
        taxonomy[key] = taxonomy.get(key, 0) + 1
    return {
        "counts": counts,
        "suites": suites,
        "failed_suites": failed_suites,
        "failed_tests": failed_tests,
        "panic_taxonomy": [
            {"message": k, "count": v}
            for k, v in sorted(taxonomy.items(), key=lambda item: -item[1])[:15]
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--commit", default=None, help="commit to pin; default: repo HEAD")
    parser.add_argument("--workdir", type=Path, default=None, help="fresh clone destination")
    parser.add_argument("--out", type=Path, default=None, help="artifact directory")
    parser.add_argument("--timeout", type=int, default=3600, help="test timeout in seconds")
    parser.add_argument("--clean", action="store_true", help="remove the clone after archiving")
    parser.add_argument("--verbose", action="store_true", help="stream cargo output")
    args = parser.parse_args()

    repo = args.repo.resolve()
    if not (repo / ".git").exists():
        print(f"error: {repo} is not a git repository", file=sys.stderr)
        return 2

    commit = args.commit or run_text(["git", "rev-parse", "HEAD"], repo)
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        print(f"error: could not resolve a full commit SHA (got {commit!r})", file=sys.stderr)
        return 2

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    workdir = args.workdir or (repo.parent / ".sajimora-verify" / "g0" / f"{stamp}-{commit[:8]}")
    workdir = workdir.resolve()
    if workdir.exists() and any(workdir.iterdir()):
        print(f"error: workdir is not empty: {workdir}", file=sys.stderr)
        return 2
    workdir.parent.mkdir(parents=True, exist_ok=True)

    out = args.out.resolve() if args.out else archive_dir(repo, commit)
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "cargo-test.log"
    started_at = datetime.now(timezone.utc)
    started = time.monotonic()
    summary: dict = {
        "gate": "G0",
        "spec": "Sajimora Verification Harness Spec, Draft v1, 2026-11-03",
        "status": "ERROR",
        "commit": commit,
        "repo": str(repo),
        "workdir": str(workdir),
        "started_at": started_at.isoformat(),
        "command": [
            "cargo",
            "test",
            "--workspace",
            "--locked",
            "--no-fail-fast",
        ],
        "timeout_seconds": args.timeout,
        "cargo_exit_code": None,
        "timed_out": False,
        "preregistration_sha256": None,
        "counts": {},
        "failed_suites": [],
        "failed_tests": [],
        "checks": {},
        "log": {},
    }
    prereg = repo / "verification" / "preregistration.v1.json"
    if prereg.is_file():
        summary["preregistration_sha256"] = sha256_file(prereg)

    def finish(code: int, status: str) -> int:
        summary["status"] = status
        summary["finished_at"] = datetime.now(timezone.utc).isoformat()
        summary["duration_seconds"] = round(time.monotonic() - started, 3)
        if log_path.exists():
            summary["log"] = {
                "path": str(log_path.relative_to(repo)) if log_path.is_relative_to(repo) else str(log_path),
                "sha256": sha256_file(log_path),
                "bytes": log_path.stat().st_size,
            }
        (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"G0 {status}: {summary['counts'].get('passed', 0)} passed, "
              f"{summary['counts'].get('failed', 0)} failed, "
              f"{summary['counts'].get('ignored', 0)} ignored; log {log_path}")
        return code

    try:
        clone_cmd = ["git", "clone", "--quiet", str(repo), str(workdir)]
        clone = subprocess.run(clone_cmd, capture_output=True, text=True, check=False)
        if clone.returncode != 0:
            summary["error"] = f"git clone failed: {clone.stderr.strip()}"
            return finish(2, "ERROR")
        checkout = subprocess.run(
            ["git", "checkout", "--quiet", commit],
            cwd=workdir,
            capture_output=True,
            text=True,
            check=False,
        )
        if checkout.returncode != 0:
            summary["error"] = f"git checkout {commit} failed: {checkout.stderr.strip()}"
            return finish(2, "ERROR")

        clone_head = run_text(["git", "rev-parse", "HEAD"], workdir)
        clone_status = run_text(["git", "status", "--porcelain"], workdir)
        summary["clone_head"] = clone_head
        summary["clone_dirty"] = [line for line in clone_status.splitlines() if line.strip()]

        machine = {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
            "python": sys.version.split()[0],
            "rustc": run_text(["rustc", "--version"], workdir),
            "cargo": run_text(["cargo", "--version"], workdir),
            "git": run_text(["git", "--version"], workdir),
            "toolchain_file": (workdir / "rust-toolchain.toml").read_text(encoding="utf-8").strip()
            if (workdir / "rust-toolchain.toml").exists()
            else None,
            "cargo_lock_sha256": sha256_file(workdir / "Cargo.lock")
            if (workdir / "Cargo.lock").exists()
            else None,
        }
        (out / "machine.txt").write_text(
            "\n".join(f"{k}: {v}" for k, v in machine.items()) + "\n", encoding="utf-8"
        )
        summary["machine"] = machine

        summary["checks"]["pinned_commit"] = clone_head == commit
        summary["checks"]["clean_clone"] = not summary["clone_dirty"]
        if not summary["checks"]["pinned_commit"] or not summary["checks"]["clean_clone"]:
            summary["error"] = "clone is not at the pinned commit or is dirty before the run"
            return finish(2, "ERROR")

        env = os.environ.copy()
        env["CARGO_TERM_COLOR"] = "never"
        env["RUST_BACKTRACE"] = "1"

        proc = subprocess.Popen(
            ["cargo", "test", "--workspace", "--locked", "--no-fail-fast"],
            cwd=workdir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )

        def pump() -> None:
            assert proc.stdout is not None
            with log_path.open("w", encoding="utf-8") as fh:
                for line in proc.stdout:
                    fh.write(line)
                    fh.flush()
                    if args.verbose:
                        print(line, end="", flush=True)

        reader = threading.Thread(target=pump, daemon=True)
        reader.start()
        try:
            proc.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            summary["timed_out"] = True
            kill_tree(proc)
            proc.wait()
        reader.join(timeout=30)
        summary["cargo_exit_code"] = proc.returncode

        if not log_path.exists():
            summary["error"] = "cargo produced no log"
            return finish(2, "ERROR")

        parsed = parse_log(log_path)
        summary.update(parsed)
        summary["checks"]["tests_all_pass"] = (
            proc.returncode == 0
            and parsed["counts"]["failed"] == 0
            and parsed["counts"]["suites"] > 0
            and not summary["timed_out"]
        )
        pass_g0 = summary["checks"]["tests_all_pass"]
        if args.clean:
            shutil.rmtree(workdir, ignore_errors=True)
            summary["workdir_removed"] = True
        return finish(0 if pass_g0 else 1, "PASS" if pass_g0 else "FAIL")
    except Exception as exc:  # noqa: BLE001 - archive the failure rather than lose it
        summary["error"] = f"{type(exc).__name__}: {exc}"
        return finish(2, "ERROR")


if __name__ == "__main__":
    raise SystemExit(main())
