#!/usr/bin/env python3
"""Executable regression harness for the source-driven Sajimora frontend.

Phase 1 (lexer) is verified here; later phases extend the same harness.
All evidence is produced by running the compiled `.sjm` frontend against a
deterministically generated corpus and comparing token-for-token with the
existing Stage 0 reference implementation.

Run from the repository root:
    python verification/frontend/run_frontend_tests.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "sjm-core" / "frontend" / "frontend.sjm"
BIN = ROOT / "target" / "frontend" / "frontend.exe"
WORK = ROOT / "verification" / "frontend" / "work"
CORPUS = ROOT / "target" / "frontend-corpus"
REAL_CORPUS = ROOT / "target" / "frontend-corpus-real"
EVIDENCE = ROOT / "verification" / "frontend" / "LEXER-EVIDENCE.json"
SJM = ROOT / "target" / "debug" / "sjm.exe"


def run(cmd: list[str], timeout: int = 600, cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def program_exit(text: str) -> int | None:
    m = re.search(r"Exit Status Code:\s*(-?\d+)", text)
    return int(m.group(1)) if m else None


def build_frontend() -> dict:
    BIN.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    proc = run([SJM, "build", FRONTEND, "--output", BIN, "--target", "standalone"], timeout=600)
    elapsed = time.time() - started
    output = (proc.stdout or "") + (proc.stderr or "")
    cranelift = "via native Cranelift backend" in output
    rustc_fallback = "falling back to reference compiler" in output
    return {
        "command": [str(SJM), "build", str(FRONTEND), "--output", str(BIN), "--target", "standalone"],
        "exit": proc.returncode,
        "cranelift_native_object": cranelift,
        "rustc_fallback": rustc_fallback,
        "seconds": round(elapsed, 3),
        "output_tail": output[-800:],
        "binary_sha256": sha256(BIN),
        "binary_bytes": BIN.stat().st_size if BIN.exists() else None,
    }


def generate_corpus() -> dict:
    proc = run([sys.executable, "verification/frontend/generate_corpus.py", "--out", CORPUS])
    if proc.returncode != 0:
        raise SystemExit("corpus generation failed:\n" + proc.stdout + proc.stderr)
    return json.loads((CORPUS.parent / (CORPUS.name + "-manifest.json")).read_text())


def reference(corpus: Path, out: Path) -> dict:
    proc = run(
        ["cargo", "run", "-q", "-p", "verifier", "--example", "frontend_reference", "--", corpus, out],
        timeout=900,
    )
    if proc.returncode != 0:
        raise SystemExit("reference oracle failed:\n" + proc.stdout + proc.stderr)
    return json.loads(out.read_text())


def read_tokens(path: Path) -> list[tuple[int, int, int, int, int, str]]:
    tokens = []
    for line in path.read_text().splitlines():
        parts = line.split(" ")
        if len(parts) < 6:
            raise ValueError(f"malformed token line: {line!r}")
        tokens.append((int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4]), parts[5]))
    return tokens


def read_diag(path: Path) -> dict:
    status = {"lex": 0, "parse": 0, "type": 0}
    lines = path.read_text().splitlines()
    if lines and lines[0].startswith("STATUS "):
        parts = lines[0].split(" ")
        status = {"lex": int(parts[1]), "parse": int(parts[2]), "type": int(parts[3])}
    return {"status": status, "lines": lines}


def run_one(entry: dict, reference_entry: dict, manifest_class: str) -> dict:
    name = entry["file"]
    shutil.copyfile(CORPUS / name, WORK / "input.sjm")
    proc = run([BIN], timeout=120)
    expected = [(t["cat"], t["start"], t["len"], t["hex"]) for t in reference_entry["tokens"]]
    actual_full = read_tokens(WORK / "tokens.txt")
    actual = [(t[0], t[1], t[2], t[5]) for t in actual_full]
    diag = read_diag(WORK / "diag.txt")
    lex_ok = (diag["status"]["lex"] > 0) if manifest_class == "lex" else (diag["status"]["lex"] == 0)
    return {
        "file": name,
        "class": manifest_class,
        "exit": proc.returncode,
        "tokens_expected": len(expected),
        "tokens_actual": len(actual),
        "tokens_match": actual == expected,
        "lex_errors": diag["status"]["lex"],
        "lex_diagnostic_ok": lex_ok,
        "diag_tail": diag["lines"][-2:],
    }


def jit_parity(name: str) -> dict:
    shutil.copyfile(CORPUS / name, WORK / "input.sjm")
    aot = run([BIN], timeout=120)
    aot_tokens = read_tokens(WORK / "tokens.txt")
    aot_diag = read_diag(WORK / "diag.txt")
    jit = run([SJM, "run", FRONTEND], timeout=300)
    text = (jit.stdout or "") + (jit.stderr or "")
    jit_tokens = read_tokens(WORK / "tokens.txt")
    jit_diag = read_diag(WORK / "diag.txt")
    return {
        "file": name,
        "aot_exit": aot.returncode,
        "jit_program_exit": program_exit(text),
        "tokens_match": aot_tokens == jit_tokens,
        "diag_match": aot_diag["lines"] == jit_diag["lines"],
    }


def real_source_checks() -> list[dict]:
    if REAL_CORPUS.exists():
        shutil.rmtree(REAL_CORPUS)
    REAL_CORPUS.mkdir(parents=True)
    sources = {
        "frontend_self.sjm": FRONTEND,
        "foundation_compiler.sjm": ROOT / "verification" / "foundation" / "foundation_compiler.sjm",
        "pure_regalloc.sjm": ROOT / "sjm-core" / "codegen" / "pure_regalloc.sjm",
    }
    for name, path in sources.items():
        shutil.copyfile(path, REAL_CORPUS / name)
    ref = reference(REAL_CORPUS, REAL_CORPUS / "reference.json")
    results = []
    for entry in ref["files"]:
        name = entry["file"]
        class_ = "real"
        shutil.copyfile(REAL_CORPUS / name, WORK / "input.sjm")
        proc = run([BIN], timeout=120)
        expected = [(t["cat"], t["start"], t["len"], t["hex"]) for t in entry["tokens"]]
        actual = [(t[0], t[1], t[2], t[5]) for t in read_tokens(WORK / "tokens.txt")]
        results.append(
            {
                "file": name,
                "bytes": (REAL_CORPUS / name).stat().st_size,
                "tokens": len(expected),
                "exit": proc.returncode,
                "match": actual == expected,
            }
        )
    return results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--jit-samples", type=int, default=3)
    args = ap.parse_args()

    if not SJM.exists():
        print("FAIL: Stage 0 compiler missing at", SJM)
        return 2
    if not FRONTEND.exists():
        print("FAIL: frontend source missing at", FRONTEND)
        return 2
    WORK.mkdir(parents=True, exist_ok=True)

    build = {"status": "SKIPPED"}
    if not args.skip_build:
        build = build_frontend()
        print(
            "build: exit={exit} cranelift={cranelift_native_object} rustc_fallback={rustc_fallback}".format(
                **build
            )
        )
        if build["exit"] != 0 or not build["cranelift_native_object"] or build["rustc_fallback"]:
            print("FAIL: frontend build did not use the native Cranelift object path")
            return 1

    manifest = generate_corpus()
    classes = {f["file"]: f["class"] for f in manifest["files"]}
    ref = reference(CORPUS, CORPUS / "reference.json")

    started = time.time()
    results = [run_one(entry, entry, classes[entry["file"]]) for entry in ref["files"]]
    seconds = round(time.time() - started, 2)

    token_pass = sum(1 for r in results if r["tokens_match"])
    diag_pass = sum(1 for r in results if r["lex_diagnostic_ok"])
    print(f"corpus: {len(results)} files, token equivalence {token_pass}/{len(results)}, lex diagnostics {diag_pass}/{len(results)}")

    jit_names = ["valid_000.sjm", "token_000.sjm", "lex_000.sjm"][: max(0, args.jit_samples)]
    jit = [jit_parity(n) for n in jit_names]
    for j in jit:
        print(f"jit parity {j['file']}: tokens={j['tokens_match']} diag={j['diag_match']}")

    real = real_source_checks()
    for r in real:
        print(f"real source {r['file']}: {r['bytes']} bytes, {r['tokens']} tokens, match={r['match']}")

    ok = (
        token_pass == len(results)
        and diag_pass == len(results)
        and all(j["tokens_match"] and j["diag_match"] for j in jit)
        and all(r["match"] for r in real)
    )

    git_commit = run(["git", "rev-parse", "HEAD"]).stdout.strip()
    evidence = {
        "schema": "sajimora-frontend-evidence-v1",
        "phase": "lexer",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit": git_commit,
        "build": build,
        "corpus": {"seed": manifest["seed"], "count": manifest["count"], "seconds": seconds},
        "tokens": {"checked": len(results), "passed": token_pass},
        "lexical_diagnostics": {"checked": len(results), "passed": diag_pass},
        "jit_aot_parity": jit,
        "real_sources": real,
        "status": "PASS" if ok else "FAIL",
        "results": results,
    }
    EVIDENCE.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print("evidence:", EVIDENCE)
    print("STATUS:", evidence["status"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
