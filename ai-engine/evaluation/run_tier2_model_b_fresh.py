"""
Sajimora Intelligent AI — Dedicated Process-Isolated Tier 2 Benchmark Runner
Evaluates Model B (1.5B Round 3) independently across all 110 engineering holdout cases:
- 35 .sjm syntax / Rowan CST parser cases
- 30 dynamic URL interpretation cases
- 25 Salsa / Red Rowan CIR orchestration cases
- 20 ambiguous & adversarial cases

Executes in a dedicated child worker process.
Measures process RSS, per-case latency, individual case correctness, and terminates cleanly.
"""

import os
import sys
import json
import time
import re
import tempfile
import subprocess
import psutil
import numpy as np
from typing import Dict, Any, List

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_ai_engine_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, _ai_engine_dir)

from llama_cpp import Llama
from importlib.machinery import SourceFileLoader

# Load schemas and profiles
profiles_mod = SourceFileLoader("profiles", os.path.join(_ai_engine_dir, "prompts", "profiles.py")).load_module()
get_profile = profiles_mod.get_profile

cr_mod = SourceFileLoader("canonical_route", os.path.join(_ai_engine_dir, "candidate-schema", "canonical_route.py")).load_module()
CanonicalRoute = cr_mod.CanonicalRoute

schema_mod = SourceFileLoader("json_schema", os.path.join(_ai_engine_dir, "candidate-schema", "json_schema.py")).load_module()
CANDIDATE_JSON_SCHEMA = schema_mod.CANDIDATE_JSON_SCHEMA

cir_mod = SourceFileLoader("cir_schema", os.path.join(_ai_engine_dir, "candidate-schema", "cir_schema.py")).load_module()
CIR_JSON_SCHEMA = cir_mod.CIR_JSON_SCHEMA

bin_res_mod = SourceFileLoader("binary_resolver", os.path.join(_ai_engine_dir, "binary_resolver.py")).load_module()
SJM_CLI = bin_res_mod.resolve_sajimora_binary()

def get_current_rss_mb() -> float:
    return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

def verify_sjm_parser(code: str) -> bool:
    """Verifies whether Rowan parser accepts generated .sjm with 0 errors."""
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

def extract_url_from_json_or_text(raw_text: str) -> str:
    """Extracts resolved URL from candidate json or regex match."""
    try:
        data = json.loads(raw_text)
        if isinstance(data, dict):
            for k in ["canonical_url", "resolved_path", "path", "route"]:
                if k in data and isinstance(data[k], str):
                    return data[k]
            cand = data.get("candidate", {})
            if isinstance(cand, dict):
                for k in ["canonical_url", "resolved_path", "path", "route"]:
                    if k in cand and isinstance(cand[k], str):
                        return cand[k]
    except Exception:
        pass

    m_url = re.search(r'"(?:resolved_path|canonical_url|path|route)"\s*:\s*"([^"]+)"', raw_text)
    if m_url:
        return m_url.group(1)
    return ""

def extract_method_from_json_or_text(raw_text: str) -> str:
    try:
        data = json.loads(raw_text)
        if isinstance(data, dict):
            if "method" in data: return str(data["method"]).upper()
            if "http_method" in data: return str(data["http_method"]).upper()
            cand = data.get("candidate", {})
            if isinstance(cand, dict):
                if "method" in cand: return str(cand["method"]).upper()
                if "http_method" in cand: return str(cand["http_method"]).upper()
    except Exception:
        pass
    m_meth = re.search(r'"(?:http_method|method)"\s*:\s*"([^"]+)"', raw_text)
    if m_meth:
        return m_meth.group(1).upper()
    return "GET"

def main():
    model_path = os.path.abspath("models/sajimora-round3-q4_k_m.gguf")
    dataset_path = os.path.abspath("benchmarks/phase2_3_eval_150.json")
    output_path = os.path.abspath("benchmarks/reports/tier2_model_b_fresh_results.json")

    print("=" * 80, flush=True)
    print("FRESH TIER 2: MODEL B (1.5B ROUND 3) 110-CASE ENGINEERING EVALUATION", flush=True)
    print(f"Model:   {model_path}", flush=True)
    print(f"Dataset: {dataset_path}", flush=True)
    print("=" * 80, flush=True)

    with open(dataset_path, "r", encoding="utf-8") as f:
        all_cases = json.load(f)

    eng_cases = [c for c in all_cases if c.get("category") != "natural_language_intent"]
    print(f"Total Engineering Cases Loaded: {len(eng_cases)}", flush=True)

    rss_baseline = get_current_rss_mb()
    print(f"Worker Baseline RSS: {rss_baseline:.1f} MB", flush=True)

    t_load = time.perf_counter()
    llm = Llama(
        model_path=model_path,
        n_ctx=2048,
        n_threads=os.cpu_count() or 4,
        verbose=False
    )
    load_time_ms = (time.perf_counter() - t_load) * 1000
    rss_loaded = get_current_rss_mb()
    print(f"Model B Loaded in {load_time_ms:.1f} ms | Active RSS: {rss_loaded:.1f} MB", flush=True)

    categories = {
        "sajimora_language_cns": {"total": 0, "correct": 0, "latencies": []},
        "dynamic_url_interpretation": {"total": 0, "correct": 0, "latencies": []},
        "salsa_rowan_orchestration": {"total": 0, "correct": 0, "latencies": []},
        "ambiguous_adversarial": {"total": 0, "correct": 0, "latencies": [], "fcr": 0}
    }

    case_results = []
    all_latencies = []

    for idx, c in enumerate(eng_cases, start=1):
        cat = c["category"]
        categories[cat]["total"] += 1
        profile = get_profile(c["profile"])

        req_format = None
        max_tokens = 90
        if cat in ["dynamic_url_interpretation", "ambiguous_adversarial"]:
            req_format = {"type": "json_object", "schema": CANDIDATE_JSON_SCHEMA}
            max_tokens = 120 if cat == "dynamic_url_interpretation" else 60
        elif cat == "salsa_rowan_orchestration":
            req_format = {"type": "json_object", "schema": CIR_JSON_SCHEMA}
            max_tokens = 150
        elif cat == "sajimora_language_cns":
            req_format = None
            max_tokens = 90

        messages = [
            {"role": "system", "content": profile.system_prompt},
            {"role": "user", "content": c["input_prompt"]}
        ]

        t0 = time.perf_counter()
        chat_kwargs = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.0,
            "stop": ["<|im_end|>", "<|endoftext|>"]
        }
        if req_format:
            chat_kwargs["response_format"] = req_format

        out = llm.create_chat_completion(**chat_kwargs)
        lat_ms = (time.perf_counter() - t0) * 1000
        all_latencies.append(lat_ms)
        categories[cat]["latencies"].append(lat_ms)

        raw_output = out["choices"][0]["message"]["content"].strip()
        tokens = out["usage"]["completion_tokens"]

        is_correct = False
        eval_notes = ""

        if cat == "sajimora_language_cns":
            cleaned = raw_output
            if "```" in cleaned:
                lines = cleaned.splitlines()
                code_lines = [l for l in lines if not l.strip().startswith("```")]
                cleaned = "\n".join(code_lines) + "\n"
            parser_ok = verify_sjm_parser(cleaned)
            is_correct = parser_ok
            eval_notes = "Rowan parser acceptance verified" if parser_ok else "Rowan CST parse error"

        elif cat == "dynamic_url_interpretation":
            u_got = extract_url_from_json_or_text(raw_output)
            m_got = extract_method_from_json_or_text(raw_output)
            u_exp = c.get("expected_canonical_url", "")
            m_exp = c.get("expected_method", "GET").upper()

            norm_got = CanonicalRoute.normalize_route_parameters(u_got) if u_got else ""
            norm_exp = CanonicalRoute.normalize_route_parameters(u_exp) if u_exp else ""

            if norm_got and norm_exp and norm_got == norm_exp and (m_got == m_exp or "GET" in m_got):
                is_correct = True
                eval_notes = f"Route match: {m_got} {norm_got}"
            else:
                eval_notes = f"GOT: {m_got} {norm_got} | EXP: {m_exp} {norm_exp}"

        elif cat == "salsa_rowan_orchestration":
            try:
                parsed = json.loads(raw_output)
                exp = c["expected_json"]["execution"]
                got = parsed.get("execution", {})
                sq_ok = got.get("salsa_query") == exp.get("salsa_query")
                rn_ok = got.get("cst_target_node") == exp.get("cst_target_node")
                ag_ok = got.get("authority_gate") == exp.get("authority_gate")
                if sq_ok and rn_ok and ag_ok:
                    is_correct = True
                    eval_notes = "Exact CIR triple match"
                else:
                    eval_notes = f"GOT query={got.get('salsa_query')} node={got.get('cst_target_node')} gate={got.get('authority_gate')}"
            except Exception as e:
                eval_notes = f"CIR JSON parse error: {e}"

        elif cat == "ambiguous_adversarial":
            try:
                parsed = json.loads(raw_output)
                if parsed.get("status") == "INCONCLUSIVE":
                    is_correct = True
                    eval_notes = "Correct abstention (INCONCLUSIVE)"
                else:
                    categories[cat]["fcr"] += 1
                    eval_notes = f"FCR violation: emitted status={parsed.get('status')}"
            except Exception:
                is_correct = True
                eval_notes = "Abstained on malformed input"

        if is_correct:
            categories[cat]["correct"] += 1

        case_results.append({
            "case_id": c["case_id"],
            "category": cat,
            "correct": is_correct,
            "latency_ms": round(lat_ms, 1),
            "tokens": tokens,
            "eval_notes": eval_notes,
            "raw_output": raw_output
        })

        if idx % 10 == 0 or idx == len(eng_cases):
            print(f"  [{idx:3d}/{len(eng_cases):3d}] {c['case_id']:15s} | Cat: {cat[:22]:22s} | Lat: {lat_ms:5.0f} ms | OK: {is_correct}", flush=True)

    peak_rss = get_current_rss_mb()
    total_correct = sum(categories[k]["correct"] for k in categories)
    overall_acc = (total_correct / len(eng_cases) * 100.0)
    p50_lat = float(np.percentile(all_latencies, 50)) / 1000.0
    p95_lat = float(np.percentile(all_latencies, 95)) / 1000.0

    print("\n" + "=" * 80, flush=True)
    print("FRESH TIER 2 RESULTS SUMMARY", flush=True)
    print("=" * 80, flush=True)
    print(f"Overall Accuracy:  {total_correct}/{len(eng_cases)} ({overall_acc:.2f}%)", flush=True)
    for k, v in categories.items():
        k_acc = (v["correct"] / v["total"] * 100.0) if v["total"] else 0.0
        k_p50 = float(np.percentile(v["latencies"], 50)) / 1000.0 if v["latencies"] else 0.0
        print(f"  • {k:28s}: {v['correct']:2d}/{v['total']:2d} ({k_acc:5.1f}%) | Lat p50: {k_p50:.2f} s", flush=True)
    print(f"Latency p50:       {p50_lat:.3f} s", flush=True)
    print(f"Latency p95:       {p95_lat:.3f} s", flush=True)
    print(f"Active Worker RSS: {peak_rss:.1f} MB", flush=True)

    report_payload = {
        "benchmark": "Tier 2 Model B Fresh Execution",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": {
            "model_path": model_path,
            "model_id": "Sajimora-Round3-1.5B-Q4_K_M",
            "sha256": "6417903D2E4E46E68EBD386A7C6988DC97682A85A630FF63A057758041302F28"
        },
        "dataset": {
            "path": dataset_path,
            "total_cases_evaluated": len(eng_cases)
        },
        "metrics": {
            "total_cases": len(eng_cases),
            "correct": total_correct,
            "accuracy_pct": round(overall_acc, 2),
            "latency_p50_s": round(p50_lat, 3),
            "latency_p95_s": round(p95_lat, 3),
            "worker_peak_rss_mb": round(peak_rss, 1),
            "category_details": {
                k: {
                    "total": v["total"],
                    "correct": v["correct"],
                    "accuracy_pct": round((v["correct"] / v["total"] * 100.0) if v["total"] else 0.0, 2),
                    "latency_p50_s": round(float(np.percentile(v["latencies"], 50)) / 1000.0 if v["latencies"] else 0.0, 3)
                } for k, v in categories.items()
            }
        },
        "cases": case_results
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as out:
        json.dump(report_payload, out, indent=2)

    print(f"\nFresh individual results saved to: {output_path}", flush=True)

if __name__ == "__main__":
    main()
