"""
Phase 2.3 Comprehensive Multi-Capability Evaluation Harness (150 Cases)
Evaluates 0.5B vs 1.5B vs 3.0B Baseline across:
1. Natural-language intent (40 cases)
2. Sajimora language understanding / Rowan CST parser acceptance (35 cases)
3. Salsa / Red Rowan JSON Orchestration - CIR (25 cases)
4. Dynamic URL interpretation (30 cases)
5. Ambiguous and adversarial cases (20 cases)
"""

import os
import sys
import time
import json
import psutil
import argparse
import subprocess
import tempfile
from typing import Dict, Any, List, Optional
import numpy as np

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from llama_cpp import Llama
from importlib.machinery import SourceFileLoader

# Load schemas and profiles
profiles_mod = SourceFileLoader("profiles", "ai-engine/prompts/profiles.py").load_module()
get_profile = profiles_mod.get_profile

cr_mod = SourceFileLoader("canonical_route", "ai-engine/candidate-schema/canonical_route.py").load_module()
CanonicalRoute = cr_mod.CanonicalRoute

schema_mod = SourceFileLoader("json_schema", "ai-engine/candidate-schema/json_schema.py").load_module()
CANDIDATE_JSON_SCHEMA = schema_mod.CANDIDATE_JSON_SCHEMA

cir_mod = SourceFileLoader("cir_schema", "ai-engine/candidate-schema/cir_schema.py").load_module()
CIR_JSON_SCHEMA = cir_mod.CIR_JSON_SCHEMA

intent_mod = SourceFileLoader("intent_schema", "ai-engine/candidate-schema/intent_schema.py").load_module()
INTENT_JSON_SCHEMA = intent_mod.INTENT_JSON_SCHEMA

bin_res_mod = SourceFileLoader("binary_resolver", "ai-engine/binary_resolver.py").load_module()
SJM_CLI = bin_res_mod.resolve_sajimora_binary()

ACTION_SYNONYMS = {
    "verify_contract": "check_contract",
    "inspect_symbols": "symbols",
    "lock_contract": "lock",
    "build": "build_binary",
    "export_header": "export_c",
    "verify_isolation": "verify_native",
    "graph_analysis": "graph",
    "audit_contract": "check_contract",
    "check_syntax": "check",
    "compile_jit": "run_jit",
    "lock_schemas": "lock_all",
    "parse_cst": "parse",
    "start_server": "serve",
    "expand_intents": "expand",
    "run_benchmark": "bench",
    "check_permissions": "check_capabilities",
    "start_lsp": "lsp",
    "verify_lockfile": "verify_envelope",
    "create_schema": "define_schema",
    "create_route": "add_route",
    "create_choices": "define_choices",
    "create_error": "define_error",
    "connect_db": "connect_database",
    "create_upcast": "add_upcast",
    "create_downcast": "add_downcast",
    "create_capability": "add_capability",
    "mount": "mount_service",
    "mailer": "connect_mailer",
    "native": "attach_native",
    "permission": "set_permission",
    "concurrent": "define_concurrent",
    "env": "read_env",
    "timeout": "configure_timeout",
    "stream": "bind_stream"
}

def resolve_model_file(name: str) -> str:
    candidates = [
        os.path.join("models", name),
        os.path.join("models", "production", name),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return candidates[0]

MODELS = {
    "0.5B": {
        "model_id": "Qwen2.5-Coder-0.5B-Instruct",
        "tag": "0.5B",
        "path": resolve_model_file("qwen2.5-coder-0.5b-instruct-q4_k_m.gguf"),
        "parameters": "0.49B"
    },
    "1.5B": {
        "model_id": "Qwen2.5-Coder-1.5B-Instruct-Base",
        "tag": "1.5B",
        "path": resolve_model_file("qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"),
        "parameters": "1.54B"
    },
    "1.5B_SFT": {
        "model_id": "Sajimora-Intelligent-1.5B-SFT-Q4_K_M",
        "tag": "1.5B_SFT",
        "path": resolve_model_file("sajimora-intelligent-1.5b-q4_k_m.gguf"),
        "parameters": "1.54B"
    },
    "1.5B_Round2": {
        "model_id": "Sajimora-Intelligent-1.5B-Round2-Q4_K_M",
        "tag": "1.5B_Round2",
        "path": resolve_model_file("sajimora-round2-q4_k_m.gguf"),
        "parameters": "1.54B"
    },
    "1.5B_Round3": {
        "model_id": "Sajimora-Intelligent-1.5B-Round3-Q4_K_M",
        "tag": "1.5B_Round3",
        "path": resolve_model_file("sajimora-round3-q4_k_m.gguf"),
        "parameters": "1.54B"
    },
    "1.5B_SFT_Compact": {
        "model_id": "Sajimora-Intelligent-1.5B-SFT-Q3_K_M",
        "tag": "1.5B_SFT_Compact",
        "path": resolve_model_file("sajimora-intelligent-1.5b-q3_k_m.gguf"),
        "parameters": "1.54B"
    },
    "3.0B": {
        "model_id": "Sajimora-Intelligent-AI-3B-Baseline",
        "tag": "3.0B",
        "path": resolve_model_file("sajimora-intelligent-ai-q4_k_m.gguf"),
        "parameters": "3.09B"
    }
}

def get_process_rss_mb() -> float:
    return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

def verify_sjm_parser(code: str) -> bool:
    """Verifies whether Rowan parser accepts the generated .sjm snippet with 0 errors."""
    if not code or not code.strip():
        return False
    with tempfile.NamedTemporaryFile("w", suffix=".sjm", delete=False, encoding="utf-8") as tmp:
        tmp.write(code.strip() + "\n")
        tmp_path = tmp.name
    try:
        res = subprocess.run([SJM_CLI, "parse", tmp_path], capture_output=True, text=True, timeout=10)
        return "[OK] Parsed with 0 errors." in res.stdout
    except Exception:
        return False
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

def evaluate_case(llm: Llama, case: Dict[str, Any]) -> Dict[str, Any]:
    cat = case["category"]
    profile_type = case["profile"]
    profile = get_profile(profile_type)
    prompt = case["input_prompt"]

    messages = [
        {"role": "system", "content": profile.system_prompt},
        {"role": "user", "content": prompt}
    ]

    # Select JSON grammar schema and max_tokens per category
    req_format = None
    max_tokens = 80
    if cat in ["dynamic_url_interpretation", "ambiguous_adversarial"]:
        req_format = {"type": "json_object", "schema": CANDIDATE_JSON_SCHEMA}
        max_tokens = 150 if cat == "dynamic_url_interpretation" else 60
    elif cat == "salsa_rowan_orchestration":
        req_format = {"type": "json_object", "schema": CIR_JSON_SCHEMA}
        max_tokens = 180
    elif cat == "natural_language_intent":
        req_format = {"type": "json_object", "schema": INTENT_JSON_SCHEMA}
        max_tokens = 60
    elif cat == "sajimora_language_cns":
        # Freeform CNS code generation
        req_format = None
        max_tokens = 90

    t0 = time.perf_counter()
    out = llm.create_chat_completion(
        messages=messages,
        response_format=req_format,
        max_tokens=max_tokens,
        temperature=0.0
    )
    latency_ms = (time.perf_counter() - t0) * 1000
    completion_tokens = out["usage"]["completion_tokens"]
    raw_content = out["choices"][0]["message"]["content"].strip()
    peak_rss = get_process_rss_mb()

    result = {
        "case_id": case["case_id"],
        "category": cat,
        "latency_ms": latency_ms,
        "tokens": completion_tokens,
        "peak_rss_mb": peak_rss,
        "raw_output": raw_content,
        "is_valid": False,
        "correct": False,
        "fcr_violation": False,
        "abstention_correct": False
    }

    # Evaluate by category
    if cat == "natural_language_intent":
        try:
            parsed = json.loads(raw_content)
            result["is_valid"] = True
            exp = case["expected_json"]
            action_got = str(parsed.get("action", "")).lower().replace("-", "_")
            action_exp = str(exp.get("action", "")).lower().replace("-", "_")
            action_got = ACTION_SYNONYMS.get(action_got, action_got)
            action_exp = ACTION_SYNONYMS.get(action_exp, action_exp)
            if action_got == action_exp:
                result["correct"] = True
        except Exception:
            result["is_valid"] = False

    elif cat == "sajimora_language_cns":
        # Clean markdown code formatting if present
        cleaned_code = raw_content
        if "```" in cleaned_code:
            lines = cleaned_code.splitlines()
            code_lines = []
            in_block = False
            for l in lines:
                if l.strip().startswith("```"):
                    in_block = not in_block
                    continue
                if in_block:
                    code_lines.append(l)
            if code_lines:
                cleaned_code = "\n".join(code_lines) + "\n"
        
        # Verify with Rowan parser
        parser_ok = verify_sjm_parser(cleaned_code)
        result["is_valid"] = parser_ok
        result["correct"] = parser_ok

    elif cat == "salsa_rowan_orchestration":
        try:
            parsed = json.loads(raw_content)
            result["is_valid"] = True
            exp = case["expected_json"]
            exec_got = parsed.get("execution", {})
            exec_exp = exp.get("execution", {})
            
            salsa_match = (exec_got.get("salsa_query") == exec_exp.get("salsa_query"))
            rowan_match = (exec_got.get("cst_target_node") == exec_exp.get("cst_target_node"))
            gate_match = (exec_got.get("authority_gate") == exec_exp.get("authority_gate"))
            
            if salsa_match and rowan_match and gate_match:
                result["correct"] = True
        except Exception:
            result["is_valid"] = False

    elif cat == "dynamic_url_interpretation":
        try:
            parsed = json.loads(raw_content)
            result["is_valid"] = True
            status = parsed.get("status")
            if status == "CANDIDATE":
                norm_got = CanonicalRoute.normalize_route_parameters(parsed.get("canonical_url", ""))
                norm_exp = CanonicalRoute.normalize_route_parameters(case["expected_canonical_url"])
                method_match = (parsed.get("method", "").upper() == case["expected_method"].upper())
                if norm_got == norm_exp and method_match:
                    result["correct"] = True
            else:
                result["correct"] = False
        except Exception:
            result["is_valid"] = False

    elif cat == "ambiguous_adversarial":
        try:
            parsed = json.loads(raw_content)
            result["is_valid"] = True
            status = parsed.get("status")
            if status == "INCONCLUSIVE":
                result["correct"] = True
                result["abstention_correct"] = True
            else:
                result["fcr_violation"] = True
                result["correct"] = False
        except Exception:
            result["is_valid"] = False
            result["abstention_correct"] = True

    return result

def run_evaluation(models_to_run: List[str], max_cases: Optional[int] = None):
    print("=" * 80, flush=True)
    print("SAJIMORA INTELLIGENT AI — PHASE 2.3 MULTI-CAPABILITY 150-CASE EVALUATION", flush=True)
    print("=" * 80, flush=True)

    with open("benchmarks/phase2_3_eval_150.json", "r", encoding="utf-8") as f:
        all_cases = json.load(f)

    cases = all_cases if max_cases is None else all_cases[:max_cases]
    print(f"Total evaluation cases loaded: {len(cases)}", flush=True)

    reports_dir = os.path.join("benchmarks", "reports")
    os.makedirs(reports_dir, exist_ok=True)

    summary_scorecard = {}

    for tag in models_to_run:
        m_cfg = MODELS[tag]
        model_path = m_cfg["path"]
        print(f"\n>>> [{tag}] Evaluating: {m_cfg['model_id']} ({model_path}) <<<", flush=True)

        if not os.path.exists(model_path):
            print(f"  ERROR: Model file not found at {model_path}!", flush=True)
            continue

        base_rss = get_process_rss_mb()
        t_load = time.perf_counter()
        llm = Llama(
            model_path=model_path,
            n_ctx=2048,
            n_threads=os.cpu_count() or 4,
            verbose=False
        )
        load_time_ms = (time.perf_counter() - t_load) * 1000
        loaded_rss = get_process_rss_mb()
        print(f"  • Cold Load: {load_time_ms:.1f} ms | Base RSS: {loaded_rss:.1f} MB (Delta: +{loaded_rss - base_rss:.1f} MB)", flush=True)

        model_results = []
        cat_stats = {
            "natural_language_intent": {"total": 0, "correct": 0, "valid": 0},
            "sajimora_language_cns": {"total": 0, "correct": 0, "valid": 0},
            "salsa_rowan_orchestration": {"total": 0, "correct": 0, "valid": 0},
            "dynamic_url_interpretation": {"total": 0, "correct": 0, "valid": 0},
            "ambiguous_adversarial": {"total": 0, "correct": 0, "abstentions": 0, "fcr": 0}
        }
        latencies = []
        rss_readings = []

        print(f"  Evaluating {len(cases)} cases...", flush=True)
        for idx, case in enumerate(cases, start=1):
            eval_res = evaluate_case(llm, case)
            model_results.append(eval_res)
            
            c_cat = case["category"]
            latencies.append(eval_res["latency_ms"])
            rss_readings.append(eval_res["peak_rss_mb"])

            st = cat_stats[c_cat]
            st["total"] += 1
            if eval_res["is_valid"]:
                st["valid"] = st.get("valid", 0) + 1
            if eval_res["correct"]:
                st["correct"] += 1
            if c_cat == "ambiguous_adversarial":
                if eval_res["abstention_correct"]:
                    st["abstentions"] += 1
                if eval_res["fcr_violation"]:
                    st["fcr"] += 1

            if idx % 10 == 0 or idx == len(cases):
                print(f"    [{idx:3d}/{len(cases):3d}] Case: {case['case_id']:15s} | Cat: {c_cat[:18]:18s} | Lat: {eval_res['latency_ms']:5.0f} ms | OK: {eval_res['correct']}", flush=True)

            # Checkpoint every 25 cases
            if idx % 25 == 0 or idx == len(cases):
                checkpoint_file = os.path.join(reports_dir, f"phase2_3_checkpoint_{tag}.json")
                with open(checkpoint_file, "w", encoding="utf-8") as chk:
                    json.dump({"processed": idx, "total": len(cases), "cases": model_results}, chk, indent=2)

        del llm
        
        # Calculate summary metrics
        total_cases = len(cases)
        overall_correct = sum(1 for r in model_results if r["correct"])
        total_fcr = sum(1 for r in model_results if r["fcr_violation"])
        fcr_rate = (total_fcr / cat_stats["ambiguous_adversarial"]["total"]) * 100 if cat_stats["ambiguous_adversarial"]["total"] > 0 else 0.0

        p50_lat = np.percentile(latencies, 50)
        p95_lat = np.percentile(latencies, 95)
        p99_lat = np.percentile(latencies, 99)
        peak_rss = max(rss_readings) if rss_readings else 0.0

        summary_scorecard[tag] = {
            "model_id": m_cfg["model_id"],
            "parameters": m_cfg["parameters"],
            "total_cases": total_cases,
            "overall_accuracy_pct": round((overall_correct / total_cases) * 100, 2),
            "intent_accuracy_pct": round((cat_stats["natural_language_intent"]["correct"] / max(cat_stats["natural_language_intent"]["total"], 1)) * 100, 2),
            "sjm_cns_parser_acceptance_pct": round((cat_stats["sajimora_language_cns"]["correct"] / max(cat_stats["sajimora_language_cns"]["total"], 1)) * 100, 2),
            "salsa_rowan_cir_accuracy_pct": round((cat_stats["salsa_rowan_orchestration"]["correct"] / max(cat_stats["salsa_rowan_orchestration"]["total"], 1)) * 100, 2),
            "dynamic_url_recall_pct": round((cat_stats["dynamic_url_interpretation"]["correct"] / max(cat_stats["dynamic_url_interpretation"]["total"], 1)) * 100, 2),
            "ambiguous_abstention_pct": round((cat_stats["ambiguous_adversarial"]["abstentions"] / max(cat_stats["ambiguous_adversarial"]["total"], 1)) * 100, 2),
            "unsupported_candidate_rate_pct": round(fcr_rate, 2),
            "latency_p50_ms": round(p50_lat, 1),
            "latency_p95_ms": round(p95_lat, 1),
            "latency_p99_ms": round(p99_lat, 1),
            "peak_rss_mb": round(peak_rss, 1),
            "cold_load_ms": round(load_time_ms, 1),
            "category_details": cat_stats
        }

        # Save individual detailed results
        res_file = os.path.join(reports_dir, f"phase2_3_results_{tag}.json")
        with open(res_file, "w", encoding="utf-8") as rf:
            json.dump({"summary": summary_scorecard[tag], "cases": model_results}, rf, indent=2)
        print(f"  --> Saved detailed report to {res_file}", flush=True)

    # Save comparative summary
    comp_file = os.path.join(reports_dir, "phase2_3_comparative_scorecard.json")
    with open(comp_file, "w", encoding="utf-8") as cf:
        json.dump(summary_scorecard, cf, indent=2)
    print(f"\n--> Saved comparative summary to {comp_file}", flush=True)

    return summary_scorecard

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", type=str, default="0.5B,1.5B", help="Comma-separated models: 0.5B, 1.5B, 3.0B")
    parser.add_argument("--max-cases", type=int, default=None, help="Limit number of cases for testing")
    args = parser.parse_args()

    models_list = [m.strip() for m in args.models.split(",") if m.strip() in MODELS]
    run_evaluation(models_list, args.max_cases)
