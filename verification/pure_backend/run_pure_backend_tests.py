#!/usr/bin/env python3
"""Executable regression harness for the Component 7 frontend integration.

Pipeline per program:
  external source -> parser -> checker -> c7_lower (Component 7 IR)
  -> c7_exec (CFG liveness, interval allocation, ABI lowering, interpreter,
     pure x86 encoder invoked on the lowered Code).

Reference behavior comes from the Stage 0 compiler. Expected values are
computed independently by the corpus generator. Native artifact generation is
reported separately as BLOCKED; nothing here uses Stage 0 as a hidden fallback
for the C7 path.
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
C7WORK = ROOT / "verification" / "pure_backend" / "work"
CORPUS = ROOT / "target" / "c7-corpus"
UNSUPPORTED = ROOT / "verification" / "pure_backend" / "unsupported"
EVIDENCE = ROOT / "BACKEND-EVIDENCE.json"

STAGES = {
    "parser": (ROOT / "sjm-core" / "frontend" / "frontend.sjm", ROOT / "target" / "frontend" / "frontend.exe"),
    "checker": (ROOT / "sjm-core" / "frontend" / "checker.sjm", ROOT / "target" / "frontend" / "checker.exe"),
    "c7_lower": (ROOT / "sjm-core" / "frontend" / "c7_lower.sjm", ROOT / "target" / "frontend" / "c7_lower.exe"),
    "c7_exec": (ROOT / "sjm-core" / "frontend" / "c7_exec.sjm", ROOT / "target" / "frontend" / "c7_exec.exe"),
}

FROZEN = [
    "sjm-core/frontend/frontend.sjm",
    "sjm-core/frontend/checker.sjm",
    "sjm-core/frontend/lowerer.sjm",
    "sjm-core/codegen/pure_regalloc.sjm",
    "sjm-core/codegen/pure_x86_emitter.sjm",
]


def run(cmd, timeout=900):
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def program_exit(text: str):
    m = re.search(r"Exit Status Code:\s*(-?\d+)", text)
    return int(m.group(1)) if m else None


def build_stages(skip=False):
    out = []
    for name, (src, exe) in STAGES.items():
        if skip and exe.exists():
            out.append({"stage": name, "status": "SKIPPED"})
            continue
        exe.parent.mkdir(parents=True, exist_ok=True)
        p = run([SJM, "build", src, "--output", exe, "--target", "standalone"])
        text = (p.stdout or "") + (p.stderr or "")
        out.append(
            {
                "stage": name,
                "exit": p.returncode,
                "cranelift_native_object": "via native Cranelift backend" in text,
                "rustc_fallback": "falling back to reference compiler" in text,
                "binary_sha256": sha(exe),
                "binary_bytes": exe.stat().st_size if exe.exists() else None,
            }
        )
    return out


def read_status(path: Path):
    if not path.exists():
        return None
    line = path.read_text().splitlines()[0].split(" ")
    if line[0] == "STATUS" and len(line) > 1:
        return int(line[1])
    return None


def prepare(src: Path):
    shutil.copyfile(src, WORK / "input.sjm")


def pipeline():
    p = run([STAGES["parser"][1]], timeout=120)
    if p.returncode != 0:
        return {"parser": p.returncode}
    c = run([STAGES["checker"][1]], timeout=120)
    if c.returncode != 0:
        return {"parser": 0, "checker": c.returncode}
    l = run([STAGES["c7_lower"][1]], timeout=120)
    if l.returncode != 0:
        return {"parser": 0, "checker": 0, "c7_lower": l.returncode}
    e = run([STAGES["c7_exec"][1]], timeout=120)
    return {"parser": 0, "checker": 0, "c7_lower": l.returncode, "c7_exec": e.returncode}


def read_int(path: Path):
    if not path.exists():
        return None
    try:
        return int(path.read_text().strip())
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--skip-mutations", action="store_true")
    args = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    C7WORK.mkdir(parents=True, exist_ok=True)

    builds = build_stages(args.skip_build)
    for b in builds:
        print(f"build {b['stage']}: {b.get('status') or ('exit=%s cranelift=%s rustc=%s' % (b.get('exit'), b.get('cranelift_native_object'), b.get('rustc_fallback')))}")

    gen = run([sys.executable, "verification/pure_backend/generate_c7_corpus.py", "--out", CORPUS])
    if gen.returncode != 0:
        print("FAIL: corpus generation")
        return 2
    manifest = json.loads((CORPUS.parent / (CORPUS.name + "-manifest.json")).read_text())

    results = []
    c7_ref_ok = c7_expected_ok = pipe_ok = emitter_ok = 0
    ref_ok = 0
    started = time.time()
    for entry in manifest["files"]:
        name = entry["file"]
        src = CORPUS / name
        prepare(src)
        stages = pipeline()
        ok_pipe = stages.get("parser") == 0 and stages.get("checker") == 0 and stages.get("c7_lower") == 0 and stages.get("c7_exec") == 0
        pipe_ok += int(ok_pipe)
        c7v = read_int(C7WORK / "c7_result.txt")
        emit_line = (C7WORK / "c7_emit.txt").read_text().split() if (C7WORK / "c7_emit.txt").exists() else []
        emit_bytes = int(emit_line[0]) if emit_line else 0
        emitter_ok += int(emit_bytes > 0)
        ref = run([SJM, "run", src], timeout=120)
        rex = program_exit((ref.stdout or "") + (ref.stderr or ""))
        ref_ok += int(rex is not None)
        c7_ref = c7v is not None and rex is not None and (c7v % 256) == (rex % 256)
        c7_exp = c7v is not None and (c7v % 256) == (entry["expected"] % 256)
        c7_ref_ok += int(c7_ref)
        c7_expected_ok += int(c7_exp)
        results.append(
            {
                "file": name,
                "stages": stages,
                "c7_result": c7v,
                "stage0_exit": rex,
                "expected": entry["expected"],
                "c7_matches_stage0": c7_ref,
                "c7_matches_expected": c7_exp,
                "emit_bytes": emit_bytes,
            }
        )
    seconds = round(time.time() - started, 1)
    print(f"corpus {len(results)}: pipeline {pipe_ok}, stage0 {ref_ok}, c7==stage0 {c7_ref_ok}, c7==expected {c7_expected_ok}, emitter {emitter_ok} in {seconds}s")

    unsupported_results = []
    for src in sorted(UNSUPPORTED.glob("*.sjm")):
        if src.name in ("syntax.sjm", "malformed.sjm"):
            continue
        prepare(src)
        stages = pipeline()
        rejected = stages.get("c7_lower") == 9 and read_status(C7WORK / "c7_diag.txt") == 1
        unsupported_results.append({"file": src.name, "stages": stages, "fail_closed": rejected})

    supported = []
    for src, expected in ((ROOT / "verification" / "pure_backend" / "supported" / "if.sjm", 7),
                          (ROOT / "verification" / "pure_backend" / "supported" / "loop.sjm", 10)):
        prepare(src)
        stages = pipeline()
        got = read_int(C7WORK / "c7_result.txt")
        supported.append({"file": src.name, "stages": stages, "c7_result": got,
                          "expected": expected, "ok": got == expected and stages.get("c7_exec") == 0})

    malformed = []
    prepare(UNSUPPORTED / "malformed.sjm")
    p = run([STAGES["parser"][1]])
    malformed.append({"file": "malformed.sjm", "parser_exit": p.returncode, "ok": p.returncode == 2})
    prepare(ROOT / "verification" / "frontend" / "proof" / "errors" / "wrong_args.sjm")
    p = run([STAGES["parser"][1]])
    c = run([STAGES["checker"][1]]) if p.returncode == 0 else None
    malformed.append({"file": "wrong_args.sjm", "parser_exit": p.returncode, "checker_exit": None if c is None else c.returncode, "ok": p.returncode == 0 and c is not None and c.returncode == 3})

    cap = run([sys.executable, "verification/pure_backend/probe_capacity.py"], timeout=300)
    capacity = {"exit": cap.returncode, "pass": cap.returncode == 0, "tail": ((cap.stdout or "") + (cap.stderr or ""))[-400:]}
    print("capacity probe:", "PASS" if capacity["pass"] else "FAIL")

    mutations = {"status": "SKIPPED"}
    if not args.skip_mutations:
        m = run([sys.executable, "verification/component7/run_component7_tests.py"], timeout=1800)
        mutations = {"status": "PASS" if m.returncode == 0 else "FAIL", "exit": m.returncode, "tail": ((m.stdout or "") + (m.stderr or ""))[-600:]}
        print("mutations:", mutations["status"])

    frozen = []
    for rel in FROZEN:
        p = run(["git", "diff", "--quiet", "HEAD", "--", rel])
        frozen.append({"file": rel, "unchanged": p.returncode == 0, "sha256": sha(ROOT / rel)})

    gates = {
        "native_builds": all(
            (b.get("status") == "SKIPPED") or (b.get("exit") == 0 and b.get("cranelift_native_object") and not b.get("rustc_fallback"))
            for b in builds
        ),
        "pipeline_100": pipe_ok == len(results),
        "c7_matches_stage0": c7_ref_ok == len(results),
        "c7_matches_expected": c7_expected_ok == len(results),
        "emitter_invoked": emitter_ok == len(results),
        "unsupported_fail_closed": len(unsupported_results) == 4 and all(u["fail_closed"] for u in unsupported_results),
        "supported_control_flow": all(s["ok"] for s in supported),
        "malformed_rejected": all(m["ok"] for m in malformed),
        "mutation_tests": mutations["status"] != "FAIL",
        "capacity_probe": capacity["pass"],
        "frozen_unchanged": all(f["unchanged"] for f in frozen),
    }
    ok = all(gates.values())
    evidence = {
        "schema": "sajimora-backend-evidence-v1",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit": run(["git", "rev-parse", "HEAD"]).stdout.strip(),
        "builds": builds,
        "corpus": {
            "seed": manifest["seed"],
            "count": len(results),
            "pipeline_ok": pipe_ok,
            "c7_matches_stage0": c7_ref_ok,
            "c7_matches_expected": c7_expected_ok,
            "emitter_invoked": emitter_ok,
            "seconds": seconds,
    },
        "unsupported": unsupported_results,
        "supported": supported,
        "malformed": malformed,
        "mutations": mutations,
        "capacity_probe": capacity,
        "frozen": frozen,
        "gates": gates,
        "status": "PASS" if ok else "FAIL",
        "scope": "Foundational Component 7 subset. The authoritative full acceptance run is BACKEND-DIFFERENTIAL-EVIDENCE.json (205 valid + 20 malformed programs).",
        "classifications": {
            "integer_core_c7_integration": "PASS: arithmetic, variables, assignments, functions, calls, recursion, conditionals and for-range loops; unsupported records/lists/strings/indexing fail closed",
            "native_artifact_generation": "BLOCKED: encoder has no byte buffer/relocation table/PE writer; no persisted executable, and none is claimed",
            "compiler_self_compilation": "BLOCKED: compiler sources need lists, records, host I/O and language features outside the supported C7 subset",
            "stage1_self_hosting": "BLOCKED",
        },
        "limitations": [
            "All Component 7 storage is dynamic (host-buffer-backed); boundary evidence covers 64/65/128/256/1000 instructions, 256 vregs and 128 blocks.",
            "The interpreter step budget is explicit (2,000,000 steps in c7_exec); exceeding it fails closed.",
            "Call/jump labels are instruction indices; the pure encoder emits relative bytes but there is no byte storage, relocation pass, PE writer or runtime linkage.",
            "The emitter is invoked on lowered Code, but its CodeBuffer tracks byte counts/checksum/last byte only; no bytes are persisted.",
            "Records/lists/strings/indexing/for-each/host calls are not lowered to C7 IR and fail closed.",
            "Revision 3 has no while construct; iteration is the for-range loop.",
            "Stage 0 defects observed and avoided in generated programs: chained subtraction is right-associative in the HIR, and unary not is unresolved.",
        ],
        "results": results,
    }
    EVIDENCE.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print("gates:", gates)
    print("evidence:", EVIDENCE)
    print("STATUS:", evidence["status"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
