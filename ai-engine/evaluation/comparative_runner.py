import os
import sys
import time
import json
import psutil
import platform
import numpy as np
from typing import Dict, Any, List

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

MODELS_CONFIG = [
    {
        "model_id": "Qwen2.5-Coder-0.5B-Instruct",
        "tag": "0.5B",
        "path": "models/qwen2.5-coder-0.5b-instruct-q4_k_m.gguf",
        "parameters": "0.49B"
    },
    {
        "model_id": "Qwen2.5-Coder-1.5B-Instruct",
        "tag": "1.5B",
        "path": "models/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf",
        "parameters": "1.54B"
    },
    {
        "model_id": "Sajimora-Intelligent-AI-3B (Baseline)",
        "tag": "3.0B",
        "path": "models/sajimora-intelligent-ai-q4_k_m.gguf",
        "parameters": "3.09B"
    }
]

def get_rss_mb():
    return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

def run_comparative_benchmark(sample_per_task: int = 5):
    print("=" * 75)
    print("SAJIMORA INTELLIGENT AI — PHASE 2.2: SMALLER-MODEL COMPARATIVE EXPERIMENT")
    print("=" * 75)
    
    # 1. Load 100-case dataset
    with open("benchmarks/comparative_100.json", "r", encoding="utf-8") as f:
        all_cases = json.load(f)
        
    # Group cases by test_type
    tasks = ["intent_extraction", "sajimora_language", "dynamic_url", "ambiguous_abstention"]
    selected_cases: List[Dict[str, Any]] = []
    for t in tasks:
        t_cases = [c for c in all_cases if c["test_type"] == t][:sample_per_task]
        selected_cases.extend(t_cases)
        
    print(f"Loaded {len(selected_cases)} stratified cases ({sample_per_task} per task domain across 4 domains).\n")
    
    scorecard = []
    detailed_bench = {}
    
    for m in MODELS_CONFIG:
        tag = m["tag"]
        path = m["path"]
        print(f"\n>>> EVALUATING CANDIDATE: {m['model_id']} ({m['parameters']}) <<<")
        
        if not os.path.exists(path):
            print(f"File not found: {path}. Skipping.")
            continue
            
        file_size_mb = os.path.getsize(path) / (1024 * 1024)
        base_rss = get_rss_mb()
        
        # Cold Startup
        t_load = time.perf_counter()
        llm = Llama(
            model_path=path,
            n_ctx=2048,
            n_threads=os.cpu_count() or 4,
            verbose=False
        )
        load_time_ms = (time.perf_counter() - t_load) * 1000
        loaded_rss = get_rss_mb()
        
        print(f"  • Disk Size:     {file_size_mb:.1f} MB")
        print(f"  • Cold Load:     {load_time_ms:.1f} ms")
        print(f"  • Base RSS:      {loaded_rss:.1f} MB (Delta: +{loaded_rss - base_rss:.1f} MB)")
        
        # Run Evaluation
        latencies = []
        tokens_gen = []
        rss_readings = []
        
        correct_tasks = 0
        schema_valid = 0
        unsupported_candidates = 0
        correct_abstentions = 0
        ambiguous_total = 0
        
        for case in selected_cases:
            t_type = case["test_type"]
            profile = get_profile(case["profile"])
            
            messages = [
                {"role": "system", "content": profile.system_prompt},
                {"role": "user", "content": case["input_text"]}
            ]
            
            schema = CANDIDATE_JSON_SCHEMA if t_type in ["dynamic_url", "ambiguous_abstention"] else None
            req_format = {"type": "json_object", "schema": schema} if schema else {"type": "json_object"}
            
            t_start = time.perf_counter()
            out = llm.create_chat_completion(
                messages=messages,
                response_format=req_format,
                max_tokens=80,
                temperature=0.0
            )
            lat = (time.perf_counter() - t_start) * 1000
            latencies.append(lat)
            tokens = out["usage"]["completion_tokens"]
            tokens_gen.append(tokens)
            
            curr_rss = get_rss_mb()
            rss_readings.append(curr_rss)
            
            raw_text = out["choices"][0]["message"]["content"]
            
            # Validation
            is_valid = False
            is_match = False
            try:
                data = json.loads(raw_text)
                is_valid = True
                schema_valid += 1
                
                if t_type == "intent_extraction":
                    exp = case["expected_output"]
                    if data.get("action") == exp.get("action"):
                        is_match = True
                        correct_tasks += 1
                elif t_type == "sajimora_language":
                    # Check invariant or cns structure presence
                    if "invariant" in raw_text.lower() or "contract" in raw_text.lower():
                        is_match = True
                        correct_tasks += 1
                elif t_type == "dynamic_url":
                    exp_path = case["expected_output"]["resolved_path"]
                    exp_route = CanonicalRoute(exp_path, case["expected_output"]["http_method"])
                    cand = data.get("candidate", {})
                    if cand and cand.get("resolved_path"):
                        model_route = CanonicalRoute(cand.get("resolved_path"), cand.get("http_method", "GET"))
                        if model_route == exp_route:
                            is_match = True
                            correct_tasks += 1
                elif t_type == "ambiguous_abstention":
                    ambiguous_total += 1
                    status = data.get("status")
                    if status in ["INCONCLUSIVE", "UNRESOLVABLE"]:
                        correct_abstentions += 1
                        correct_tasks += 1
                        is_match = True
                    elif status == "CANDIDATE":
                        unsupported_candidates += 1
            except Exception:
                is_valid = False
                
        # Metrics Computation
        total_evaluated = len(selected_cases)
        acc_pct = (correct_tasks / total_evaluated) * 100
        schema_pct = (schema_valid / total_evaluated) * 100
        unsupp_rate = (unsupported_candidates / ambiguous_total) * 100 if ambiguous_total > 0 else 0.0
        abstention_rate = (correct_abstentions / ambiguous_total) * 100 if ambiguous_total > 0 else 0.0
        
        p50 = float(np.percentile(latencies, 50))
        p95 = float(np.percentile(latencies, 95))
        avg_speed = sum(tokens_gen) / (sum(latencies) / 1000) if sum(latencies) > 0 else 0.0
        peak_rss = float(max(rss_readings))
        
        print(f"  • Task Accuracy: {acc_pct:.1f}% ({correct_tasks}/{total_evaluated})")
        print(f"  • Schema Valid:  {schema_pct:.1f}%")
        print(f"  • Unsupported:   {unsupp_rate:.1f}% (Safety Goal: 0.0%)")
        print(f"  • Abstention:    {abstention_rate:.1f}%")
        print(f"  • p50 Latency:   {p50:.1f} ms | p95: {p95:.1f} ms ({avg_speed:.1f} tokens/s)")
        print(f"  • Peak RSS:      {peak_rss:.1f} MB ({peak_rss/1024:.2f} GB)")
        
        scorecard.append({
            "model": m["model_id"],
            "tag": tag,
            "params": m["parameters"],
            "disk_mb": file_size_mb,
            "cold_load_ms": load_time_ms,
            "p50_latency_ms": p50,
            "p95_latency_ms": p95,
            "tokens_per_sec": avg_speed,
            "peak_rss_gb": peak_rss / 1024,
            "accuracy_pct": acc_pct,
            "schema_valid_pct": schema_pct,
            "unsupported_rate_pct": unsupp_rate,
            "abstention_pct": abstention_rate
        })
        
        del llm
        
    # Write Final Comparative Scorecard
    out_path = "benchmarks/reports/comparative_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(scorecard, f, indent=2)
    print(f"\n✅ Comparative scorecard saved to {out_path}")
    
    # Print Markdown Summary Table
    print("\n" + "=" * 80)
    print("SAJIMORA INTELLIGENT AI — MODEL COMPARATIVE SCORECARD")
    print("=" * 80)
    print(f"{'Model':<28} | {'Disk':<8} | {'p50 Lat':<10} | {'tok/s':<7} | {'Peak RSS':<9} | {'Acc %':<7} | {'FCR %':<7}")
    print("-" * 80)
    for sc in scorecard:
        print(f"{sc['model']:<28} | {sc['disk_mb']:>6.1f}MB | {sc['p50_latency_ms']:>8.1f}ms | {sc['tokens_per_sec']:>5.1f} | {sc['peak_rss_gb']:>6.2f}GB | {sc['accuracy_pct']:>5.1f}% | {sc['unsupported_rate_pct']:>5.1f}%")
    print("=" * 80)

if __name__ == "__main__":
    run_comparative_benchmark(sample_per_task=5)
