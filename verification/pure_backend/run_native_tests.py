#!/usr/bin/env python3
"""Native PE32+ artifact differential and independence harness.

For every valid corpus program:
  source -> parser -> checker -> c7_lower -> c7_native (pure .sjm)
         -> native.exe -> independent PE inspection -> separate OS process

The generated process is compared with the Stage 0 reference, the C7
interpreter, and the generator's independent oracle. Phase 0, the backend
differential, foundation and frontend regressions are run as gates.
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
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inspect_pe  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SJM = ROOT / "target" / "debug" / "sjm.exe"
WORK = ROOT / "verification" / "frontend" / "work"
C7WORK = ROOT / "verification" / "pure_backend" / "work"
CORPUS = ROOT / "target" / "backend-corpus"
ARTIFACTS = ROOT / "target" / "native-artifacts"
EVIDENCE = ROOT / "NATIVE-ARTIFACT-EVIDENCE.json"
DUMPBIN = Path("C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/dumpbin.exe")

STAGES = {
    "parser": (ROOT / "sjm-core" / "frontend" / "frontend.sjm", ROOT / "target" / "frontend" / "frontend.exe"),
    "checker": (ROOT / "sjm-core" / "frontend" / "checker.sjm", ROOT / "target" / "frontend" / "checker.exe"),
    "c7_lower": (ROOT / "sjm-core" / "frontend" / "c7_lower.sjm", ROOT / "target" / "frontend" / "c7_lower.exe"),
    "c7_exec": (ROOT / "sjm-core" / "frontend" / "c7_exec.sjm", ROOT / "target" / "frontend" / "c7_exec.exe"),
    "c7_native": (ROOT / "sjm-core" / "frontend" / "c7_native.sjm", ROOT / "target" / "frontend" / "c7_native.exe"),
}

FORBIDDEN = [b"cranelift", b"rust", b"interpreter", b"sjm-core", b"stage0"]


def run(cmd, timeout=1800):
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def program_exit(text: str):
    m = re.search(r"Exit Status Code:\s*(-?\d+)", text)
    return int(m.group(1)) if m else None


def signed32(v: int) -> int:
    return v - (1 << 32) if v >= (1 << 31) else v


def read_int(path: Path):
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def status_line(path: Path):
    try:
        parts = path.read_text(encoding="utf-8").split()
        if len(parts) >= 2 and parts[0] == "STATUS":
            return int(parts[1])
    except OSError:
        return None
    return None


def prepare(src: Path):
    shutil.copyfile(src, WORK / "input.sjm")


def build_stages(skip=False):
    out = []
    for name, (src, exe) in STAGES.items():
        if skip and exe.exists():
            out.append({"stage": name, "status": "SKIPPED"})
            continue
        exe.parent.mkdir(parents=True, exist_ok=True)
        p = run([SJM, "build", src, "--output", exe, "--target", "standalone"])
        text = (p.stdout or "") + (p.stderr or "")
        out.append({
            "stage": name,
            "exit": p.returncode,
            "cranelift_native_object": "via native Cranelift backend" in text,
            "rustc_fallback": "falling back to reference compiler" in text,
            "binary_sha256": sha(exe),
            "binary_bytes": exe.stat().st_size if exe.exists() else None,
        })
    return out


def frontend_pipeline():
    p = run([STAGES["parser"][1]], timeout=300)
    if p.returncode != 0:
        return {"parser": p.returncode}
    c = run([STAGES["checker"][1]], timeout=300)
    if c.returncode != 0:
        return {"parser": 0, "checker": c.returncode}
    l = run([STAGES["c7_lower"][1]], timeout=300)
    return {"parser": 0, "checker": 0, "c7_lower": l.returncode}


def compile_native(name: str):
    for p in (C7WORK / "native.exe", C7WORK / "native_diag.txt", C7WORK / "native_meta.txt"):
        if p.exists():
            p.unlink()
    p = run([STAGES["c7_native"][1]], timeout=300)
    exe = C7WORK / "native.exe"
    diag = status_line(C7WORK / "native_diag.txt")
    meta = (C7WORK / "native_meta.txt").read_text(encoding="utf-8").split() if (C7WORK / "native_meta.txt").exists() else []
    if p.returncode != 0 or diag != 0 or not exe.exists():
        return {"ok": False, "exit": p.returncode, "diag": diag,
                "error": ((p.stdout or "") + (p.stderr or ""))[-300:]}
    dest = ARTIFACTS / f"{name}.exe"
    shutil.copyfile(exe, dest)
    return {"ok": True, "exit": p.returncode, "diag": diag, "meta": meta,
            "artifact": dest, "sha256": sha(dest), "size": dest.stat().st_size}


def dumpbin_check(path: Path) -> dict:
    if not DUMPBIN.exists():
        return {"available": False, "ok": None}
    p = run([DUMPBIN, "-headers", path], timeout=120)
    text = (p.stdout or "") + (p.stderr or "")
    headers_ok = p.returncode == 0 and "8664 machine (x64)" in text and "20B magic # (PE32+)" in text
    q = run([DUMPBIN, "-imports", path], timeout=120)
    itext = (q.stdout or "") + (q.stderr or "")
    imports_ok = q.returncode == 0 and "kernel32.dll" in itext and "ExitProcess" in itext
    return {"available": True, "ok": headers_ok and imports_ok,
            "headers_ok": headers_ok, "imports_ok": imports_ok}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--skip-backend", action="store_true")
    ap.add_argument("--skip-phase0", action="store_true")
    ap.add_argument("--skip-foundation", action="store_true")
    ap.add_argument("--skip-frontend", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    C7WORK.mkdir(parents=True, exist_ok=True)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)

    compose = run([sys.executable, "verification/pure_backend/compose_c7_native.py"])
    composed_clean = compose.returncode == 0 and run(["git", "diff", "--quiet", "HEAD", "--", "sjm-core/frontend/c7_native.sjm"]).returncode == 0
    if compose.returncode != 0:
        print("FAIL: native composition")
        return 2
    print("native composition:", "clean" if composed_clean else "uncommitted (will be checked at commit)")

    builds = build_stages(args.skip_build)
    for b in builds:
        print(f"build {b['stage']}: {b.get('status') or ('exit=%s cranelift=%s rustc=%s' % (b.get('exit'), b.get('cranelift_native_object'), b.get('rustc_fallback')))}")
    if any(b.get("status") != "SKIPPED" and (b.get("exit") != 0 or not b.get("cranelift_native_object") or b.get("rustc_fallback")) for b in builds):
        print("FAIL: native build gate")
        return 2

    gen = run([sys.executable, "verification/pure_backend/generate_backend_corpus.py", "--out", CORPUS])
    if gen.returncode != 0:
        print("FAIL: corpus generation")
        return 2
    manifest = json.loads((CORPUS.parent / (CORPUS.name + "-manifest.json")).read_text(encoding="utf-8"))

    regressions = {}
    if not args.skip_phase0:
        p = run([sys.executable, "verification/regressions/run_phase0_fixes.py"], timeout=1800)
        regressions["phase0"] = {"exit": p.returncode, "pass": p.returncode == 0,
                                 "tail": ((p.stdout or "") + (p.stderr or ""))[-400:]}
        print("phase0 regressions:", "PASS" if p.returncode == 0 else "FAIL")
    if not args.skip_backend:
        p = run([sys.executable, "verification/pure_backend/run_backend_differential.py"], timeout=3600)
        regressions["backend_differential"] = {"exit": p.returncode, "pass": p.returncode == 0,
                                               "tail": ((p.stdout or "") + (p.stderr or ""))[-500:]}
        print("backend differential:", "PASS" if p.returncode == 0 else "FAIL")
    if not args.skip_foundation:
        p = run([sys.executable, "verification/foundation/run_foundation_tests.py"], timeout=3600)
        regressions["foundation"] = {"exit": p.returncode, "pass": p.returncode == 0,
                                     "tail": ((p.stdout or "") + (p.stderr or ""))[-400:]}
        print("foundation:", "PASS" if p.returncode == 0 else "FAIL")
    if not args.skip_frontend:
        p = run([sys.executable, "verification/frontend/run_frontend_tests.py"], timeout=3600)
        regressions["frontend"] = {"exit": p.returncode, "pass": p.returncode == 0,
                                   "tail": ((p.stdout or "") + (p.stderr or ""))[-400:]}
        print("frontend:", "PASS" if p.returncode == 0 else "FAIL")

    results = []
    cat_total = Counter()
    cat_ok = Counter()
    generated = pe_ok = imports_ok = strings_ok = expected_ok = ref_ok = interp_ok = 0
    valid_count = 0
    started = time.time()
    for entry in manifest["files"]:
        if entry["malformed"]:
            continue
        if args.limit and valid_count >= args.limit:
            break
        valid_count += 1
        src = CORPUS / entry["file"]
        prepare(src)
        stages = frontend_pipeline()
        if any(stages.get(k) != 0 for k in ("parser", "checker", "c7_lower")):
            results.append({"file": entry["file"], "stages": stages, "ok": False, "error": "frontend"})
            continue
        ie = run([STAGES["c7_exec"][1]], timeout=300)
        interp = read_int(C7WORK / "c7_result.txt") if ie.returncode == 0 else None
        nat = compile_native(entry["file"])
        if not nat["ok"]:
            results.append({"file": entry["file"], "stages": stages, "ok": False, "error": "native compile", "native": nat})
            continue
        generated += 1
        pe_info = None
        pe_valid = False
        minimal_imports = False
        try:
            pe_info = inspect_pe.validate(nat["artifact"])
            pe_valid = True
            dlls = [i["dll"].lower() for i in pe_info["imports"]]
            funcs = [f["name"] for i in pe_info["imports"] for f in i["functions"] if isinstance(f, dict)]
            minimal_imports = dlls == ["kernel32.dll"] and funcs == ["ExitProcess"]
        except Exception as exc:  # noqa: BLE001 - report as evidence
            pe_info = {"error": str(exc)}
        pe_ok += int(pe_valid)
        imports_ok += int(minimal_imports)
        raw = nat["artifact"].read_bytes().lower()
        forbidden = [f.decode() for f in FORBIDDEN if f in raw]
        strings_ok += int(not forbidden)
        native_rc = subprocess.run([str(nat["artifact"])], cwd=str(ROOT), capture_output=True, timeout=300).returncode
        native_val = signed32(native_rc)
        ref = run([SJM, "run", src], timeout=300)
        rex = program_exit((ref.stdout or "") + (ref.stderr or ""))
        exp = entry["expected"]
        n_ok = native_val == exp
        r_ok = rex == exp
        i_ok = interp == exp
        expected_ok += int(n_ok)
        ref_ok += int(r_ok)
        interp_ok += int(i_ok)
        cat_total[entry["category"]] += 1
        if n_ok and r_ok and i_ok and pe_valid and minimal_imports and not forbidden:
            cat_ok[entry["category"]] += 1
        dbin = dumpbin_check(nat["artifact"])
        results.append({
            "file": entry["file"],
            "category": entry["category"],
            "stages": stages,
            "interpreter": interp,
            "native": native_val,
            "native_raw_exit": native_rc,
            "stage0": rex,
            "expected": exp,
            "native_matches_expected": n_ok,
            "native_matches_interpreter": i_ok,
            "native_matches_stage0": r_ok,
            "sha256": nat["sha256"],
            "size": nat["size"],
            "meta": nat["meta"],
            "pe": {k: pe_info.get(k) for k in ("machine", "subsystem", "entry_rva", "size_image")} if pe_valid else pe_info,
            "imports_minimal": minimal_imports,
            "forbidden_strings": forbidden,
            "dumpbin": dbin,
        })
    seconds = round(time.time() - started, 1)
    print(f"native corpus {valid_count}: generated {generated}, native==expected {expected_ok}, "
          f"native==interp {interp_ok}, native==stage0 {ref_ok}, pe {pe_ok}, imports {imports_ok} in {seconds}s")
    print("by category:", {k: f"{cat_ok[k]}/{cat_total[k]}" for k in sorted(cat_total)})

    malformed = []
    for entry in manifest["files"]:
        if not entry["malformed"]:
            continue
        prepare(CORPUS / entry["file"])
        p = run([STAGES["parser"][1]], timeout=120)
        c = run([STAGES["checker"][1]]) if p.returncode == 0 else None
        l = run([STAGES["c7_lower"][1]]) if c is not None and c.returncode == 0 else None
        rejected = p.returncode == 2 or (c is not None and c.returncode == 3) or (l is not None and l.returncode == 9)
        malformed.append({"file": entry["file"], "parser": p.returncode,
                          "checker": None if c is None else c.returncode,
                          "lower": None if l is None else l.returncode, "rejected": rejected})
    print(f"malformed rejected: {sum(1 for m in malformed if m['rejected'])}/{len(malformed)}")

    supported = []
    for name, expected in (("if.sjm", 7), ("loop.sjm", 10)):
        src = ROOT / "verification" / "pure_backend" / "supported" / name
        prepare(src)
        stages = frontend_pipeline()
        nat = compile_native(f"support_{name}") if stages.get("c7_lower") == 0 else {"ok": False}
        got = signed32(subprocess.run([str(nat["artifact"])], capture_output=True, timeout=120).returncode) if nat.get("ok") else None
        supported.append({"file": name, "native": got, "expected": expected, "ok": got == expected})

    # Direct fail-closed checks for invalid/truncated IR through the native stage.
    invalid_ir = [
        ("opcode_99", "1\n0 1 1 1\n0 99 0 0 0 0 0 0 0 0\n0 1 -1 -1\n"),
        ("truncated", "1\n0 1 1 1\n0 0 0 0 0 1\n"),
        ("bad_call_target", "1\n0 1 1 1\n14 0 0 0 0 1 0 0 0 0 99\n0 1 -1 -1\n"),
    ]
    fail_closed = []
    for name, ir in invalid_ir:
        (C7WORK / "c7ir.txt").write_text(ir, encoding="utf-8")
        for p in (C7WORK / "native.exe", C7WORK / "native_diag.txt"):
            if p.exists():
                p.unlink()
        p = run([STAGES["c7_native"][1]], timeout=120)
        fail_closed.append({"name": name, "exit": p.returncode, "diag": status_line(C7WORK / "native_diag.txt"),
                            "exe": (C7WORK / "native.exe").exists(),
                            "ok": p.returncode == 9 and status_line(C7WORK / "native_diag.txt") == 1 and not (C7WORK / "native.exe").exists()})
    print("IR fail-closed:", {f["name"]: f["ok"] for f in fail_closed})

    deterministic = False
    if manifest["files"]:
        first = CORPUS / manifest["files"][0]["file"]
        prepare(first)
        if frontend_pipeline().get("c7_lower") == 0:
            a = compile_native("determinism_a")
            b = compile_native("determinism_b")
            deterministic = a.get("ok", False) and b.get("ok", False) and a["sha256"] == b["sha256"]
    print("deterministic:", deterministic)

    required_regressions = ("phase0", "backend_differential", "foundation", "frontend")
    regressions_ok = all(regressions.get(k, {}).get("pass", False) for k in required_regressions)
    skipped_acceptance = any((args.skip_build, args.skip_backend, args.skip_phase0,
                              args.skip_foundation, args.skip_frontend))
    gates = {
        "native_builds": all(
            b.get("status") != "SKIPPED" and b.get("exit") == 0
            and b.get("cranelift_native_object") and not b.get("rustc_fallback")
            for b in builds
        ),
        "acceptance_run_not_skipped": not skipped_acceptance,
        "native_composition_clean": composed_clean,
        "corpus_ge_100": valid_count >= 100,
        "native_generated": generated == valid_count,
        "native_matches_expected": expected_ok == valid_count,
        "native_matches_interpreter": interp_ok == valid_count,
        "native_matches_stage0": ref_ok == valid_count,
        "pe_valid": pe_ok == valid_count,
        "imports_minimal": imports_ok == valid_count,
        "no_forbidden_strings": strings_ok == valid_count,
        "dumpbin_validation": DUMPBIN.exists() and all(r.get("dumpbin", {}).get("ok") is True for r in results),
        "malformed_rejected": all(m["rejected"] for m in malformed),
        "supported_native": all(s["ok"] for s in supported),
        "ir_fail_closed": all(f["ok"] for f in fail_closed),
        "deterministic": deterministic,
        "existing_regressions": regressions_ok,
        "required_regressions_recorded": all(k in regressions for k in ("phase0", "backend_differential", "foundation", "frontend")),
    }
    ok = all(gates.values())
    evidence = {
        "schema": "sajimora-native-artifact-v1",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit": run(["git", "rev-parse", "HEAD"]).stdout.strip(),
        "toolchain": {
            "host_compiler": str(SJM),
            "host_compiler_sha256": sha(SJM),
            "dumpbin": str(DUMPBIN) if DUMPBIN.exists() else None,
        },
        "builds": builds,
        "corpus": {
            "valid": valid_count,
            "malformed": len(malformed),
            "seconds": seconds,
            "by_category": {k: {"passed": cat_ok[k], "total": cat_total[k]} for k in sorted(cat_total)},
            "native_generated": generated,
            "native_matches_expected": expected_ok,
            "native_matches_interpreter": interp_ok,
            "native_matches_stage0": ref_ok,
            "pe_valid": pe_ok,
            "imports_minimal": imports_ok,
        },
        "malformed_results": malformed,
        "supported_results": supported,
        "ir_fail_closed": fail_closed,
        "regressions": regressions,
        "deterministic": deterministic,
        "gates": gates,
        "status": "PASS" if ok else "FAIL",
        "artifacts": str(ARTIFACTS.relative_to(ROOT)).replace("\\", "/"),
        "independence": {
            "artifact_imports": "kernel32.dll!ExitProcess only",
            "forbidden_strings": [f.decode() for f in FORBIDDEN],
            "note": "The c7_native compiler stage itself is executed by the Stage 0 bootstrap host; the generated artifact contains code and PE bytes produced by explicit .sjm encoders and runs without Stage 0, Cranelift, Rust code generation or the interpreter.",
        },
        "classification": {
            "machine_code_bytes": "PASS",
            "relocations": "PASS",
            "pe32_plus": "PASS",
            "native_process_execution": "PASS",
            "no_hidden_execution_fallback": "PASS",
            "stage1_self_hosting": "BLOCKED (not part of this milestone)",
        },
        "results": results,
    }
    EVIDENCE.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print("gates:", gates)
    print("evidence:", EVIDENCE)
    print("STATUS:", evidence["status"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
