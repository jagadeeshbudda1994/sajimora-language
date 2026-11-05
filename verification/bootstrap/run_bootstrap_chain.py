#!/usr/bin/env python3
"""Stage 0 -> 1 -> 2 -> 3 bootstrap chain for the Sajimora C7 compiler.

Stage 1 is the set of tool binaries built by the Stage 0 host from the real
Sajimora sources (frontend.sjm, checker.sjm, c7_lower.sjm, c7_native.sjm).
Stage 2 is produced by running the Stage 1 toolchain on the same sources.
Stage 3 is produced by running the Stage 2 toolchain. The fixed point is
Stage 3 == Stage 2 byte-for-byte, per module.

Every compile also records stage exits, STATUS diagnostics and hashes, and a
functional pass runs all three toolchains on a corpus program and compares
tokens/AST/IR/artifact bytes and the executed program result.

Usage:
  python verification/bootstrap/run_bootstrap_chain.py --stage 1
  python verification/bootstrap/run_bootstrap_chain.py --stage 2
  python verification/bootstrap/run_bootstrap_chain.py --stage 3
  python verification/bootstrap/run_bootstrap_chain.py --all
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FRONTEND_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"
BUILD = ROOT / "target" / "frontend"
OUT = ROOT / "verification" / "bootstrap"

MODULES = {
    "frontend": ROOT / "sjm-core" / "frontend" / "frontend.sjm",
    "checker": ROOT / "sjm-core" / "frontend" / "checker.sjm",
    "c7_lower": ROOT / "sjm-core" / "frontend" / "c7_lower.sjm",
    "c7_native": ROOT / "sjm-core" / "frontend" / "c7_native.sjm",
}
TOOLS = ["frontend", "checker", "c7_lower", "c7_native"]


def run(cmd, timeout=3600):
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def status(path: Path) -> int | None:
    if not path.exists():
        return None
    parts = path.read_text(encoding="utf-8").split()
    if len(parts) >= 2 and parts[0] == "STATUS":
        try:
            return int(parts[1])
        except ValueError:
            return None
    return None


def stage1_dir() -> Path:
    d = OUT / "stage1"
    d.mkdir(parents=True, exist_ok=True)
    for name in TOOLS:
        src = BUILD / f"{name}.exe"
        if not src.exists():
            raise SystemExit(f"Stage 1 tool missing: {src} (build the sources with sjm first)")
        shutil.copyfile(src, d / f"{name}.exe")
    return d


def compile_module(name: str, tools: Path, outdir: Path) -> dict:
    src = MODULES[name]
    rec = {"module": name, "source": str(src.relative_to(ROOT)), "stages": {}}
    FRONTEND_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)
    outdir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, FRONTEND_WORK / "input.sjm")
    native = C7_WORK / "native.exe"
    for stale in (native, C7_WORK / "c7ir.txt", C7_WORK / "c7_diag.txt", C7_WORK / "native_diag.txt"):
        if stale.exists():
            stale.unlink()
    order = [
        ("frontend", FRONTEND_WORK / "tokens.txt", FRONTEND_WORK / "diag.txt"),
        ("checker", FRONTEND_WORK / "type_diag.txt", None),
        ("c7_lower", C7_WORK / "c7ir.txt", C7_WORK / "c7_diag.txt"),
        ("c7_native", native, C7_WORK / "native_diag.txt"),
    ]
    for tool, artifact, diag in order:
        exe = tools / f"{tool}.exe"
        start = time.time()
        p = run([exe])
        rec["stages"][tool] = {
            "exit": p.returncode,
            "seconds": round(time.time() - start, 2),
            "artifact": sha256(artifact) if artifact.exists() else None,
            "artifact_size": artifact.stat().st_size if artifact.exists() else None,
            "status": status(diag) if diag else None,
            "stderr_tail": (p.stderr or "")[-200:],
        }
        if p.returncode != 0:
            rec["blocked"] = f"{tool} exit {p.returncode}"
            return rec
        if diag is not None and status(diag) != 0:
            rec["blocked"] = f"{tool} STATUS {status(diag)}"
            return rec
    dst = outdir / f"{name}.exe"
    shutil.copyfile(native, dst)
    rec["artifact"] = str(dst.relative_to(ROOT))
    rec["sha256"] = sha256(dst)
    rec["size"] = dst.stat().st_size
    rec["blocked"] = None
    return rec


def functional_pass(tools: Path, tag: str, corpus: Path) -> dict:
    """Run a toolchain end-to-end on a corpus source and return digests."""
    rec = {"tag": tag, "corpus": str(corpus.relative_to(ROOT)), "stages": {}}
    shutil.copyfile(corpus, FRONTEND_WORK / "input.sjm")
    native = C7_WORK / "native.exe"
    for stale in (native, C7_WORK / "c7ir.txt", C7_WORK / "c7_diag.txt", C7_WORK / "native_diag.txt"):
        if stale.exists():
            stale.unlink()
    for tool in TOOLS:
        p = run([tools / f"{tool}.exe"])
        rec["stages"][tool] = p.returncode
        if p.returncode != 0:
            rec["blocked"] = f"{tool} exit {p.returncode}"
            return rec
    digests = {
        "tokens": sha256(FRONTEND_WORK / "tokens.txt") if (FRONTEND_WORK / "tokens.txt").exists() else None,
        "ast": sha256(FRONTEND_WORK / "ast.txt") if (FRONTEND_WORK / "ast.txt").exists() else None,
        "ir": sha256(C7_WORK / "c7ir.txt") if (C7_WORK / "c7ir.txt").exists() else None,
        "pe": sha256(native) if native.exists() else None,
    }
    result = run([native], timeout=600).returncode if native.exists() else None
    rec.update(digests)
    rec["program_exit"] = result
    rec["blocked"] = None
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["1", "2", "3"], help="materialize one stage")
    ap.add_argument("--all", action="store_true", help="stage 1, 2, 3 and compare")
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--corpus", default="verification/aggregate/list/fixtures/build64.sjm")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    corpus = ROOT / args.corpus
    evidence: dict = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"), "modules": list(MODULES.keys())}

    s1 = stage1_dir()
    evidence["stage1"] = [{"tool": t, "sha256": sha256(s1 / f"{t}.exe"), "size": (s1 / f"{t}.exe").stat().st_size} for t in TOOLS]

    if args.stage == "1" or args.all:
        s2 = OUT / "stage2"
        results = []
        for name in MODULES:
            r = compile_module(name, s1, s2)
            print(f"stage2 {name}: {'BLOCKED: ' + r['blocked'] if r.get('blocked') else 'OK ' + r['sha256'][:16]}")
            results.append(r)
            if r.get("blocked"):
                break
        evidence["stage2"] = results
        if any(r.get("blocked") for r in results):
            (OUT / "bootstrap-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
            print("STATUS: FAIL (stage 2 blocked)")
            return 1

    if args.stage == "2" or args.all:
        s3 = OUT / "stage3"
        results = []
        for name in MODULES:
            r = compile_module(name, OUT / "stage2", s3)
            print(f"stage3 {name}: {'BLOCKED: ' + r['blocked'] if r.get('blocked') else 'OK ' + r['sha256'][:16]}")
            results.append(r)
            if r.get("blocked"):
                break
        evidence["stage3"] = results
        if any(r.get("blocked") for r in results):
            (OUT / "bootstrap-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
            print("STATUS: FAIL (stage 3 blocked)")
            return 1

    if args.stage == "3" or args.all:
        fixed = {}
        for name in MODULES:
            a = OUT / "stage2" / f"{name}.exe"
            b = OUT / "stage3" / f"{name}.exe"
            fixed[name] = {"stage2": sha256(a), "stage3": sha256(b), "identical": sha256(a) == sha256(b)}
            print(f"fixed point {name}: {'IDENTICAL' if fixed[name]['identical'] else 'DIFFERS'} {fixed[name]['stage2'][:16]}")
        evidence["fixed_point"] = fixed

        funcs = []
        for tag, tools in (("stage1", s1), ("stage2", OUT / "stage2"), ("stage3", OUT / "stage3")):
            r = functional_pass(tools, tag, corpus)
            if r.get("blocked"):
                print(f"functional {tag}: BLOCKED {r['blocked']}")
            else:
                print(f"functional {tag}: tokens={str(r['tokens'])[:12]} ir={str(r['ir'])[:12]} "
                      f"pe={str(r['pe'])[:12]} exit={r['program_exit']}")
            funcs.append(r)
        evidence["functional"] = funcs
        agree = all(
            f.get("tokens") == funcs[0].get("tokens")
            and f.get("ast") == funcs[0].get("ast")
            and f.get("ir") == funcs[0].get("ir")
            and f.get("pe") == funcs[0].get("pe")
            and f.get("program_exit") == funcs[0].get("program_exit")
            for f in funcs
        )
        evidence["functional_agree"] = agree
        ok = all(v["identical"] for v in fixed.values()) and agree
        (OUT / "bootstrap-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        print("fixed point:", "PASS" if all(v["identical"] for v in fixed.values()) else "FAIL")
        print("functional equivalence:", "PASS" if agree else "FAIL")
        print("STATUS:", "PASS" if ok else "FAIL")
        return 0 if ok else 1

    (OUT / "bootstrap-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print("stage materialized")
    return 0


if __name__ == "__main__":
    sys.exit(main())
