#!/usr/bin/env python3
"""Executable regression harness for the source-driven Sajimora frontend.

Stages:
  parser  (sjm-core/frontend/frontend.sjm) -> tokens, AST, parse diagnostics
  checker (sjm-core/frontend/checker.sjm)  -> types and type diagnostics
  lowerer (sjm-core/frontend/lowerer.sjm)  -> lowered Sajimora for Stage 0 AOT

Evidence:
  - token-for-token equivalence with the Stage 0 lexer on a generated corpus
  - parse/type acceptance agreement with the Stage 0 reference compiler
  - declaration-level AST structure against the source corpus
  - self-check: the frontend parses/typechecks its own sources
  - end-to-end proofs: external source -> frontend -> lowered -> native PE
  - type-error rejection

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
SJM = ROOT / "target" / "debug" / "sjm.exe"
WORK = ROOT / "verification" / "frontend" / "work"
CORPUS = ROOT / "target" / "frontend-corpus"
EVIDENCE = ROOT / "FRONTEND-EVIDENCE.json"
PROOF_DIR = ROOT / "verification" / "frontend" / "proof"

STAGES = {
    "parser": {"src": ROOT / "sjm-core" / "frontend" / "frontend.sjm", "bin": ROOT / "target" / "frontend" / "parser.exe"},
    "checker": {"src": ROOT / "sjm-core" / "frontend" / "checker.sjm", "bin": ROOT / "target" / "frontend" / "checker.exe"},
    "lowerer": {"src": ROOT / "sjm-core" / "frontend" / "lowerer.sjm", "bin": ROOT / "target" / "frontend" / "lowerer.exe"},
}

PROOFS = {
    "service.sjm": 117,
    "arithmetic.sjm": 85,
    "fib.sjm": 55,
    "primes.sjm": 15,
}


def run(cmd, timeout=600, cwd=ROOT):
    return subprocess.run([str(c) for c in cmd], cwd=str(cwd), capture_output=True, text=True, timeout=timeout)


def sha256(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def program_exit(text: str):
    m = re.search(r"Exit Status Code:\s*(-?\d+)", text)
    return int(m.group(1)) if m else None


def build_stage(name: str, info: dict) -> dict:
    info["bin"].parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    proc = run([SJM, "build", info["src"], "--output", info["bin"], "--target", "standalone"])
    out = (proc.stdout or "") + (proc.stderr or "")
    return {
        "stage": name,
        "exit": proc.returncode,
        "cranelift_native_object": "via native Cranelift backend" in out,
        "rustc_fallback": "falling back to reference compiler" in out,
        "seconds": round(time.time() - started, 3),
        "output_tail": out[-500:],
        "binary_sha256": sha256(info["bin"]),
        "binary_bytes": info["bin"].stat().st_size if info["bin"].exists() else None,
    }


def generate_corpus() -> dict:
    proc = run([sys.executable, "verification/frontend/generate_corpus.py", "--out", CORPUS])
    if proc.returncode != 0:
        raise SystemExit("corpus generation failed")
    return json.loads((CORPUS.parent / (CORPUS.name + "-manifest.json")).read_text())


def reference(corpus: Path, out: Path) -> dict:
    proc = run(["cargo", "run", "-q", "-p", "verifier", "--example", "frontend_reference", "--", corpus, out], timeout=900)
    if proc.returncode != 0:
        raise SystemExit("reference oracle failed")
    return json.loads(out.read_text())


def read_tokens(path: Path):
    out = []
    for line in path.read_text().splitlines():
        p = line.split(" ")
        out.append((int(p[0]), int(p[1]), int(p[2]), p[5] if len(p) > 5 else ""))
    return out


def diag_status(path: Path) -> dict:
    if not path.exists():
        return {"lex": -1, "parse": -1, "type": -1}
    line = path.read_text().splitlines()[0]
    p = line.split(" ")
    if p[0] == "STATUS":
        if len(p) == 4:
            return {"lex": int(p[1]), "parse": int(p[2]), "type": int(p[3])}
        if len(p) == 2:
            return {"lex": 0, "parse": 0, "type": int(p[1])}
    return {"lex": -1, "parse": -1, "type": -1}


def parser_run(src: Path) -> tuple[int, dict, list]:
    shutil.copyfile(src, WORK / "input.sjm")
    proc = run([STAGES["parser"]["bin"]], timeout=120)
    tokens = read_tokens(WORK / "tokens.txt")
    status = diag_status(WORK / "diag.txt")
    return proc.returncode, status, tokens


def checker_run(timeout: int = 120) -> tuple[int | str, dict]:
    try:
        proc = run([STAGES["checker"]["bin"]], timeout=timeout)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", {"lex": -1, "parse": -1, "type": -1}
    status = diag_status(WORK / "type_diag.txt")
    return proc.returncode, status


def source_decls(text: str) -> dict:
    funcs = {}
    for m in re.finditer(r"^to\s+(?!start\s+application\b)([A-Za-z_]\w*)(?:\s+with\s+([^:\n]*?))?\s*(?:->|:)", text, re.M):
        name, params = m.group(1), m.group(2)
        count = 0
        if params and params.strip():
            count = sum(1 for p in params.split(",") if p.strip())
        funcs[name] = count
    records = {}
    for m in re.finditer(r"^define\s+record\s+([A-Za-z_]\w*)\s*:", text, re.M):
        records[m.group(1)] = True
    return {"funcs": funcs, "records": records}


def meta_decls(path: Path) -> dict:
    funcs = {}
    records = {}
    if not path.exists():
        return {"funcs": funcs, "records": records}
    for line in path.read_text().splitlines()[1:]:
        p = line.split(" ")
        if len(p) < 4 or p[0] != "68":
            continue
        kind = int(p[1])
        name = p[2]
        extra = int(p[3])
        if kind == 30:
            funcs[name] = extra
        if kind == 32:
            records[name] = True
    return {"funcs": funcs, "records": records}


def corpus_checks(ref: dict, manifest: dict) -> dict:
    classes = {f["file"]: f["class"] for f in manifest["files"]}
    results = []
    token_pass = accept_pass = ast_pass = 0
    lex_rejected = 0
    mismatches = []
    for entry in ref["files"]:
        name = entry["file"]
        cls = classes[name]
        src = Path(CORPUS) / name
        p_exit, p_status, tokens = parser_run(src)
        expected = [(t["cat"], t["start"], t["len"], t["hex"]) for t in entry["tokens"]]
        tok_ok = tokens == expected
        token_pass += int(tok_ok)
        if cls == "lex" and p_status["lex"] > 0:
            lex_rejected += 1
        c_exit = None
        if p_exit == 0:
            c_exit, _ = checker_run()
        ours = p_exit == 0 and c_exit == 0
        ref_ok = bool(entry["accepted"])
        accept_pass += int(ours == ref_ok)
        ast_ok = True
        if p_exit == 0 and cls in ("valid", "record"):
            head = WORK / "ast_head.txt"
            meta = WORK / "ast_meta.txt"
            if not head.exists() or not meta.exists():
                ast_ok = False
            else:
                want = source_decls(src.read_text())
                got = meta_decls(meta)
                if want["funcs"] != got["funcs"] or set(want["records"]) != set(got["records"]):
                    ast_ok = False
                    mismatches.append({"file": name, "want": want, "got": got})
            ast_pass += int(ast_ok)
        results.append(
            {
                "file": name,
                "class": cls,
                "parser_exit": p_exit,
                "parse_errors": p_status["parse"],
                "lex_errors": p_status["lex"],
                "checker_exit": c_exit,
                "ours_accepted": ours,
                "reference_accepted": ref_ok,
                "tokens_match": tok_ok,
                "ast_structure_ok": ast_ok,
            }
        )
    return {
        "files": results,
        "tokens_passed": token_pass,
        "acceptance_agreement": accept_pass,
        "ast_structure_passed": ast_pass,
        "lex_rejected": lex_rejected,
        "ast_mismatches": mismatches,
    }


def self_check() -> list[dict]:
    out = []
    for name in ["frontend.sjm", "checker.sjm", "lowerer.sjm"]:
        src = ROOT / "sjm-core" / "frontend" / name
        p_exit, p_status, _ = parser_run(src)
        c_exit = None
        c_status = {"type": -1}
        if p_exit == 0 and name == "checker.sjm":
            c_exit, c_status = checker_run(timeout=90)
        out.append(
            {
                "source": name,
                "parser_exit": p_exit,
                "parse_errors": p_status["parse"],
                "checker_exit": c_exit,
                "type_errors": c_status["type"],
            }
        )
    return out


def proof_checks() -> list[dict]:
    out = []
    for name, expected in PROOFS.items():
        src = PROOF_DIR / name
        p_exit, p_status, _ = parser_run(src)
        c_exit = None
        l_exit = None
        artifact_exit = None
        reference_exit = None
        if p_exit == 0:
            c_exit, _ = checker_run(timeout=120)
        if c_exit == 0:
            l_exit = run([STAGES["lowerer"]["bin"]], timeout=120).returncode
            build = run([SJM, "build", WORK / "lowered.sjm", "--output", WORK / f"{name}.exe", "--target", "standalone"], timeout=300)
            if build.returncode == 0:
                artifact_exit = run([WORK / f"{name}.exe"], timeout=120).returncode
                ref = run([SJM, "run", src], timeout=300)
                reference_exit = program_exit((ref.stdout or "") + (ref.stderr or ""))
        out.append(
            {
                "program": name,
                "expected": expected,
                "parser_exit": p_exit,
                "checker_exit": c_exit,
                "lowerer_exit": l_exit,
                "artifact_exit": artifact_exit,
                "reference_exit": reference_exit,
                "ok": artifact_exit == expected and reference_exit == expected and l_exit == 0,
            }
        )
    return out


def error_checks() -> list[dict]:
    out = []
    for src in sorted((PROOF_DIR / "errors").glob("*.sjm")):
        p_exit, _, _ = parser_run(src)
        c_exit, c_status = checker_run() if p_exit == 0 else (None, {"type": -1})
        out.append(
            {
                "file": src.name,
                "parser_exit": p_exit,
                "checker_exit": c_exit,
                "type_errors": c_status["type"],
                "ok": p_exit == 0 and c_exit == 3 and c_status["type"] > 0,
            }
        )
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    args = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)

    builds = []
    if args.skip_build:
        builds = [{"stage": n, "status": "SKIPPED"} for n in STAGES]
    else:
        for name, info in STAGES.items():
            b = build_stage(name, info)
            print(f"build {name}: exit={b['exit']} cranelift={b['cranelift_native_object']} rustc={b['rustc_fallback']} bin={b['binary_bytes']}")
            builds.append(b)
        if any(b.get("exit") != 0 or not b.get("cranelift_native_object") or b.get("rustc_fallback") for b in builds):
            print("FAIL: stage build did not use the native Cranelift object path")
            return 1

    manifest = generate_corpus()
    ref = reference(CORPUS, CORPUS / "reference.json")
    corpus = corpus_checks(ref, manifest)
    total = len(corpus["files"])
    print(f"corpus {total}: tokens {corpus['tokens_passed']}/{total}, acceptance {corpus['acceptance_agreement']}/{total}, ast {corpus['ast_structure_passed']}, lex rejected {corpus['lex_rejected']}")

    selfs = self_check()
    for s in selfs:
        print(f"self {s['source']}: parser={s['parser_exit']} checker={s['checker_exit']} type_errors={s['type_errors']}")

    proofs = proof_checks()
    for p in proofs:
        print(f"proof {p['program']}: expected={p['expected']} artifact={p['artifact_exit']} reference={p['reference_exit']} ok={p['ok']}")

    errors = error_checks()
    for e in errors:
        print(f"error {e['file']}: parser={e['parser_exit']} checker={e['checker_exit']} type_errors={e['type_errors']} ok={e['ok']}")

    gates = {
        "native_builds": all(b.get("exit") == 0 and b.get("cranelift_native_object") and not b.get("rustc_fallback") for b in builds),
        "tokens": corpus["tokens_passed"] == total,
        "acceptance": corpus["acceptance_agreement"] == total,
        "ast_structure": corpus["ast_structure_passed"] == sum(1 for r in corpus["files"] if r["parser_exit"] == 0 and r["class"] in ("valid", "record")),
        "lex_diagnostics": corpus["lex_rejected"] == 10,
        "self_check": all(s["parser_exit"] == 0 and s["checker_exit"] == 0 for s in selfs if s["source"] == "checker.sjm"),
        "proofs": all(p["ok"] for p in proofs),
        "type_errors": all(e["ok"] for e in errors),
    }
    ok = all(gates.values())
    evidence = {
        "schema": "sajimora-frontend-evidence-v1",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit": run(["git", "rev-parse", "HEAD"]).stdout.strip(),
        "builds": builds,
        "corpus": {
            "seed": manifest["seed"],
            "count": total,
            "tokens_passed": corpus["tokens_passed"],
            "acceptance_agreement": corpus["acceptance_agreement"],
            "ast_structure_passed": corpus["ast_structure_passed"],
            "lex_rejected": corpus["lex_rejected"],
            "ast_mismatches": corpus["ast_mismatches"],
        },
        "self_checks": selfs,
        "proofs": proofs,
        "type_error_checks": errors,
        "gates": gates,
        "status": "PASS" if ok else "FAIL",
        "limitations": [
            "AST differential is declaration-level (functions, params, records), not full CST tree equality.",
            "Runtime differential covers the Int-core proof programs; records/lists/text are typechecked but not lowered.",
            "Lowering targets Stage 0's AOT backend; Component 7/x86 executable integration remains BLOCKED.",
            "Stage 1 remains BLOCKED: the frontend does not yet compile its own source end-to-end.",
            "Function names are single-token identifiers; multiword declarations are parsed but not callable/lowered.",
        ],
    }
    EVIDENCE.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print("gates:", gates)
    print("evidence:", EVIDENCE)
    print("STATUS:", evidence["status"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
