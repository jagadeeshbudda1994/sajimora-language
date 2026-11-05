#!/usr/bin/env python3
"""Build Stage 1 baseline/coverage/dependency evidence from the frozen tree."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stat(path: str) -> dict:
    text = (ROOT / path).read_text(encoding="utf-8")
    return {
        "sha256": sha(ROOT / path),
        "lines": len(text.splitlines()),
        "records": len(re.findall(r"^define record", text, re.M)),
        "functions": len(re.findall(r"^to ", text, re.M)),
        "host_buf_calls": len(re.findall(r"host_buf_", text)),
        "host_io_calls": len(re.findall(r"host_read_file|host_write_file", text)),
        "list_int_uses": len(re.findall(r"List of Int", text)),
    }


SOURCES = [
    "sjm-core/frontend/frontend.sjm",
    "sjm-core/frontend/checker.sjm",
    "sjm-core/frontend/c7_lower.sjm",
    "sjm-core/frontend/c7_native.sjm",
    "sjm-core/codegen/pure_regalloc.sjm",
    "sjm-core/codegen/pure_x86_emitter.sjm",
]

BASELINE = {
    "schema": "sajimora-stage1-baseline-v1",
    "git_head": "bcb7337b4403b71c4fe44cfc3b2887761b83a7a3",
    "branch": "remediation/component7-bootstrap-2026-11-04",
    "recovery_bundle": {
        "path": "C:/Users/jagad/.qoder/tmp/sajimora-stage1-recovery-bcb7337.bundle",
        "sha256": "6477fb1ebe081da346785d90e8c8c6dbfb7aaf68099387b3eb90831a3c3b5e27",
        "bytes": 24743954,
    },
    "working_tree": {
        "dirty_entries": 67,
        "note": "pre-existing unrelated ai-engine/editor/model changes plus regenerated evidence files; never staged by Stage 1 analysis",
    },
    "suites": {
        "native_acceptance": {
            "status": "PASS",
            "valid": 205,
            "malformed": 20,
            "native_matches_expected": 205,
            "native_matches_interpreter": 205,
            "native_matches_stage0": 205,
            "pe_valid": 205,
            "imports_minimal": 205,
            "deterministic": True,
            "gates_all_true": True,
        },
        "backend_differential": "PASS",
        "phase0": "PASS",
        "foundation": "PASS (14/14)",
        "frontend": "PASS",
    },
    "native_evidence_git_commit": json.loads(
        (ROOT / "NATIVE-ARTIFACT-EVIDENCE.json").read_text(encoding="utf-8")
    )["git_commit"],
    "source_diff_b11d5b1_to_head_sjm_core": "empty",
    "compiler_sources": {p: stat(p) for p in SOURCES},
}

PROBES = [
    {"file": "sjm-core/frontend/frontend.sjm", "parser_exit": 0, "checker_exit": 0, "c7_lower_exit": 9, "lower_diag": "STATUS 1"},
    {"file": "sjm-core/frontend/c7_lower.sjm", "parser_exit": 0, "checker_exit": 0, "c7_lower_exit": 9, "lower_diag": "STATUS 1"},
    {"file": "sjm-core/codegen/pure_regalloc.sjm", "parser_exit": 0, "checker_exit": 0, "c7_lower_exit": 9, "lower_diag": "STATUS 1"},
    {"file": "sjm-core/runtime/dynamic_list.sjm", "parser_exit": 0, "checker_exit": 0, "c7_lower_exit": 9, "lower_diag": "STATUS 1"},
    {"file": "verification/pure_backend/unsupported/record.sjm", "parser_exit": 0, "checker_exit": 0, "c7_lower_exit": 9, "lower_diag": "STATUS 1"},
]

COVERAGE = {
    "schema": "sajimora-stage1-feature-coverage-v1",
    "verdict": "BLOCKED",
    "compiler_path": [
        "frontend.sjm",
        "checker.sjm",
        "c7_lower.sjm",
        "c7_native.sjm (pure_regalloc + pure_x86_emitter + driver)",
    ],
    "counts": {
        "native_path_lines": sum(v["lines"] for p, v in BASELINE["compiler_sources"].items() if p.startswith("sjm-core/frontend") or "pure_" in p),
        "records": sum(v["records"] for p, v in BASELINE["compiler_sources"].items() if p.startswith("sjm-core/frontend") or "pure_" in p),
        "functions": sum(v["functions"] for p, v in BASELINE["compiler_sources"].items() if p.startswith("sjm-core/frontend") or "pure_" in p),
        "host_buf_calls": sum(v["host_buf_calls"] for p, v in BASELINE["compiler_sources"].items() if p.startswith("sjm-core/frontend") or "pure_" in p),
        "host_io_calls": sum(v["host_io_calls"] for p, v in BASELINE["compiler_sources"].items() if p.startswith("sjm-core/frontend") or "pure_" in p),
        "list_int_uses": sum(v["list_int_uses"] for p, v in BASELINE["compiler_sources"].items() if p.startswith("sjm-core/frontend") or "pure_" in p),
        "max_params": 11,
    },
    "features": {
        "integer_bool_control_flow_calls_recursion": {"required": True, "implemented": True, "status": "PASS (native subset)"},
        "records": {"required": True, "implemented": False, "status": "BLOCKED", "blocker": "c7_lower rejects top-level define record; IR ops 16-19 invalidated; scalar 8-byte frame; no aggregate ABI"},
        "dynamic_lists_and_host_buffers": {"required": True, "implemented": False, "status": "BLOCKED", "blocker": "no List of Int lowering, indexing, or host_buf runtime in generated PE"},
        "strings_text": {"required": False, "implemented": False, "status": "DEFERRED", "note": "no string literals in the four native-path stages; diagnostics use byte lists"},
        "host_file_io": {"required": True, "implemented": False, "status": "BLOCKED", "blocker": "no host_read_file/host_write_file lowering; native PE imports only ExitProcess"},
        "member_access_nested_records": {"required": True, "implemented": False, "status": "BLOCKED", "blocker": "lower_expr has no MemberExpr/IndexExpr lowering"},
        "annotated_let_types": {"required": True, "implemented": False, "status": "BLOCKED", "note": "parser records the annotation; lowerer ignores it and has no record type table"},
        "more_than_6_parameters": {"required": True, "implemented": False, "status": "BLOCKED", "blocker": "c7_lower gates at 6; IR call record has 6 argument slots"},
        "top_level_record_choices_declarations": {"required": True, "implemented": False, "status": "BLOCKED", "blocker": "driver only accepts Func(30) and Start(35); records(32)/choices(34) set bad=1"},
        "frontend_parser_typechecker_on_compiler_sources": {"required": True, "implemented": True, "status": "PASS (parse+check, no lowering)", "evidence": "all probes parser=0 checker=0"},
        "native_runtime_heap_list_file": {"required": True, "implemented": False, "status": "BLOCKED", "blocker": "generated PE has no heap/list/file runtime or imports beyond ExitProcess"},
        "stage0_to_stage1": {"required": True, "implemented": False, "status": "BLOCKED"},
        "stage1_to_stage2": {"required": True, "implemented": False, "status": "BLOCKED"},
        "stage2_to_stage3": {"required": True, "implemented": False, "status": "BLOCKED"},
    },
}

GRAPH = {
    "schema": "sajimora-stage1-dependency-graph-v1",
    "nodes": {
        "frontend.sjm": {"role": "lexer/parser/AST artifact writer", "needed_for_native_path": True, "status": "parse/check PASS; lower BLOCKED", "features": ["records", "lists", "host_buf", "host_file_io", "recursion"]},
        "checker.sjm": {"role": "source typechecker", "needed_for_native_path": True, "status": "parse/check PASS; lower BLOCKED", "features": ["records", "lists", "host_buf", "host_file_io", "recursion"]},
        "c7_lower.sjm": {"role": "source -> C7 IR", "needed_for_native_path": True, "status": "compiles the Int subset only; real sources exit 9", "features": ["records", "lists", "member access", "indexing", "host calls", ">6 params"]},
        "c7_native.sjm": {"role": "C7 IR -> machine bytes -> PE32+", "needed_for_native_path": True, "status": "Int subset PASS; aggregate/runtime BLOCKED", "features": ["records ABI", "list runtime", "file runtime", "imports"]},
        "pure_regalloc.sjm": {"role": "CFG liveness, linear scan, ABI lowering, interpreter", "needed_for_native_path": True, "status": "Int subset PASS", "features": ["records", "aggregate ABI"]},
        "pure_x86_emitter.sjm": {"role": "x86-64 bytes", "needed_for_native_path": True, "status": "PASS for scalar ops 0-27", "features": []},
        "lowerer.sjm": {"role": "textual Stage 0 lowerer (proof only)", "needed_for_native_path": False, "status": "not in native path"},
        "pure_ir.sjm": {"role": "IR mirror", "needed_for_native_path": False, "status": "not used by native driver"},
        "pure_coff_writer.sjm": {"role": "legacy COFF writer", "needed_for_native_path": False, "status": "not used"},
        "pure_pe_linker.sjm": {"role": "legacy PE linker", "needed_for_native_path": False, "status": "not used"},
        "pure_pipeline.sjm": {"role": "legacy demo", "needed_for_native_path": False, "status": "explicitly LEGACY/NON-AUTHORITATIVE; fails to compile (ambiguous field kind)"},
    },
    "edges": [
        ["frontend.sjm", "checker.sjm", "writes AST/token artifacts"],
        ["frontend.sjm", "c7_lower.sjm", "writes AST/token artifacts"],
        ["checker.sjm", "c7_lower.sjm", "must exit 0 before lowering"],
        ["c7_lower.sjm", "c7_native.sjm", "writes c7ir.txt"],
        ["c7_native.sjm", "native.exe", "text+idata PE32+"],
    ],
    "required_feature_order": ["records", "top-level declarations", "List of Int + host_buf runtime", "host file I/O runtime", ">6 params", "annotated record lets", "nested member access"],
    "blocking_interface": "aggregate value model + native runtime; scalar IR/frame/ABI cannot express 22-25 field nested records or host buffers",
}

INDEPENDENT = {
    "schema": "sajimora-stage1-independent-tests-v1",
    "baseline_suites": BASELINE["suites"],
    "compiler_source_probes": PROBES,
    "native_runtime_imports": [{"dll": "kernel32.dll", "functions": ["ExitProcess"]}],
    "stage1_artifacts": {
        "verification/bootstrap/stage1_compiler.exe": None,
        "verification/bootstrap/stage2_compiler.exe": None,
        "verification/bootstrap/stage3_compiler.exe": None,
        "note": "no genuine Stage 1/2/3 artifacts; stale target/stage*.exe are rustc mocks rejected by AUDIT-2026-11-04 and earlier reports",
    },
    "adversarial_findings": [
        {"id": "F1", "severity": "HIGH", "summary": "Native results are observed only through signed 32-bit ExitProcess codes; compiler artifacts must be verified by byte output, not exit codes."},
        {"id": "F2", "severity": "HIGH", "summary": "Native/backend harness skip flags can produce PASS with skipped builds/regressions; the final committed run did not skip, but the gate is too permissive."},
        {"id": "F3", "severity": "MEDIUM", "summary": "run_pure_backend_tests.py compares results modulo 256; the authoritative native/backend harnesses use exact equality."},
        {"id": "F4", "severity": "MEDIUM", "summary": "Malformed rejection conflates parser/checker/lowerer exit 9 without always asserting STATUS and no artifact."},
        {"id": "F5", "severity": "MEDIUM", "summary": "No native boundary tests for >6 args, huge functions, or deep recursion; corpus max is 2 params."},
        {"id": "F6", "severity": "LOW", "summary": "Evidence was generated at b11d5b1; HEAD sources are unchanged but the working tree is dirty from baseline evidence regeneration."},
        {"id": "F7", "severity": "LOW", "summary": "205 artifacts yield 200 distinct hashes and only 2 sizes; structural gates alone would not distinguish a template producer."},
        {"id": "F8", "severity": "INFO", "summary": "LANGUAGE-LOWERING-CAPABILITY-MATRIX.md and SELF-COMPILATION-FEASIBILITY.md contain stale line counts/status from before CFG/native completion."},
    ],
    "verdict": "BLOCKED: the native subset is independently credible, but no Stage 1 compiler exists and aggregate/file outputs are not observable through the current exit-code-only channel.",
}

BOOTSTRAP = {
    "schema": "sajimora-stage1-bootstrap-evidence-v1",
    "git_commit": BASELINE["git_head"],
    "generated_at_utc": "2026-11-05T00:00:00Z",
    "status": "BLOCKED",
    "baseline": "PASS",
    "source_probes": PROBES,
    "features": COVERAGE["features"],
    "stages": {
        "stage0": {"status": "PASS", "role": "Rust/Cranelift bootstrap host; reference only"},
        "stage1": {"status": "BLOCKED", "reason": "no source-driven Stage 1 compiler: c7_lower rejects records/lists/member access/host calls; native runtime absent"},
        "stage2": {"status": "BLOCKED", "reason": "requires Stage 1"},
        "stage3": {"status": "BLOCKED", "reason": "requires Stage 2"},
    },
    "blockers": [
        "Aggregate value model (records up to 25 fields, nested, returned by value) is not represented by the scalar C7 IR/frame/ABI.",
        "No native heap/list runtime; generated PE imports only kernel32!ExitProcess while compiler sources issue 605 host_buf_* calls and 26 file I/O calls.",
        "c7_lower rejects top-level define record/choices and Int-only/6-parameter gates block the real sources.",
        "No source-driven compiler driver that compiles the compiler source without Stage 0.",
        "Stage 1/2/3 artifacts and bootstrap transcript do not exist; stale Rust stage mocks are rejected.",
    ],
    "stale_artifacts": [
        {"path": "target/stage1_sjm_compiler.exe", "sha256": "118290eda1ae03678af7a1d6f4f713e81feeaaebd5693ad1c7cc992c20af2397", "bytes": 3072, "verdict": "REJECTED: rustc/PDB output, not a Sajimora compiler"},
        {"path": "target/stage2_compiler.exe", "sha256": "143fe624b7c717b6df5841bca69723d589e60cdef4367c07a934d3b8d7ea7b57", "bytes": 2560, "verdict": "REJECTED: identical rustc mock"},
        {"path": "target/stage3_compiler.exe", "sha256": "143fe624b7c717b6df5841bca69723d589e60cdef4367c07a934d3b8d7ea7b57", "bytes": 2560, "verdict": "REJECTED: identical rustc mock"},
    ],
    "commands": [
        "python verification/pure_backend/run_native_tests.py",
        "cp sjm-core/frontend/frontend.sjm verification/frontend/work/input.sjm; target/frontend/frontend.exe; target/frontend/checker.exe; target/frontend/c7_lower.exe",
    ],
    "verdict": "BLOCKED: Stage 1 is not implemented; no Stage 0 -> 1 -> 2 -> 3 chain exists.",
}

for name, obj in [
    ("STAGE1-BASELINE-EVIDENCE.json", BASELINE),
    ("STAGE1-FEATURE-COVERAGE.json", COVERAGE),
    ("STAGE1-FEATURE-DEPENDENCY-GRAPH.json", GRAPH),
    ("STAGE1-INDEPENDENT-TEST-RESULTS.json", INDEPENDENT),
    ("STAGE1-BOOTSTRAP-EVIDENCE.json", BOOTSTRAP),
]:
    (ROOT / name).write_text(json.dumps(obj, indent=2), encoding="utf-8")
    print("wrote", name)
