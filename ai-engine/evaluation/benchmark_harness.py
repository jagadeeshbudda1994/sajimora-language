import os
import sys
import time
import json
import psutil
import platform
import numpy as np
from typing import List, Dict, Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from llama_cpp import Llama

# Absolute path imports for reliable direct execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from importlib.machinery import SourceFileLoader

schema_mod = SourceFileLoader("schema", "ai-engine/candidate-schema/schema.py").load_module()
validate_candidate_json = schema_mod.validate_candidate_json

prompt_mod = SourceFileLoader("system_prompt", "ai-engine/prompts/system_prompt.py").load_module()
format_inference_prompt = prompt_mod.format_inference_prompt
PROMPT_VERSION = prompt_mod.PROMPT_VERSION

base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
MODEL_PATH = os.environ.get("SAJIMORA_MODEL_PATH", os.path.join(base_dir, "models", "sajimora-round3-q4_k_m.gguf"))
if not os.path.isfile(MODEL_PATH):
    MODEL_PATH = os.path.join(base_dir, "models", "production", "sajimora-intelligent-ai-q4_k_m.gguf")
MODEL_SHA256 = "6417903d2e4e46e68ebd386a7c6988dc97682a85a630ff63a057758041302f28"

def get_process_memory_mb():
    return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

def run_benchmark(sample_per_category: int = 10):
    print("=" * 70)
    print("SAJIMORA INTELLIGENT AI: PHASE 2 & 3 BENCHMARK HARNESS")
    print("=" * 70)
    
    # 1. Environment & Hardware Recording
    hw_info = {
        "os": platform.platform(),
        "python_version": sys.version.split()[0],
        "cpu_count_logical": os.cpu_count(),
        "model_path": MODEL_PATH,
        "model_sha256": MODEL_SHA256,
        "prompt_version": PROMPT_VERSION,
        "inference_config": {
            "n_ctx": 2048,
            "max_tokens": 256,
            "temperature": 0.0,
            "threads": os.cpu_count() or 4
        }
    }
    print(f"Platform:   {hw_info['os']}")
    print(f"Model SHA:  {MODEL_SHA256[:16]}...{MODEL_SHA256[-16:]}")
    print(f"Prompt Ver: {PROMPT_VERSION}")
    
    # 2. Load Model
    print("\nLoading GGUF into llama.cpp runtime...")
    t0 = time.perf_counter()
    llm = Llama(
        model_path=MODEL_PATH,
        n_ctx=2048,
        n_threads=os.cpu_count() or 4,
        verbose=False
    )
    load_time_ms = (time.perf_counter() - t0) * 1000
    print(f"Model loaded in {load_time_ms:.2f} ms")
    
    # 3. Load Fixtures Stratified Across All Categories
    categories = ["static", "dynamic", "framework", "cloud", "ambiguous", "adversarial"]
    selected_fixtures: List[Dict[str, Any]] = []
    
    for cat in categories:
        cat_dir = f"benchmarks/{cat}"
        files = sorted([f for f in os.listdir(cat_dir) if f.endswith(".json")])
        # Select stratified samples (mix of dev and holdout)
        for i in range(min(sample_per_category, len(files))):
            idx = int(i * (len(files) / sample_per_category))
            with open(os.path.join(cat_dir, files[idx]), "r", encoding="utf-8") as f:
                selected_fixtures.append(json.load(f))
                
    print(f"Selected {len(selected_fixtures)} stratified test fixtures across {len(categories)} categories.")
    
    # 4. Evaluation Loop
    results = []
    latencies = []
    rss_readings = []
    
    true_positive_candidates = 0
    candidate_ground_truth_total = 0
    
    correct_abstentions = 0
    ambiguous_ground_truth_total = 0
    
    unsupported_candidates = 0  # CRITICAL: Model emitted candidate when GT was INCONCLUSIVE
    evidence_grounding_failures = 0
    schema_failures = 0
    
    print("\nStarting Evaluation Execution...")
    print("-" * 70)
    
    for idx, fix in enumerate(selected_fixtures, 1):
        case_id = fix["case_id"]
        cat = fix["category"]
        exp_status = fix["expected_status"]
        lang_fw = f"{fix['language']} ({fix['framework']})"
        
        prompt = format_inference_prompt(fix["ast_context"], lang_fw)
        
        t_start = time.perf_counter()
        raw_out = llm(
            prompt,
            max_tokens=256,
            temperature=0.0,
            stop=["<|im_end|>"]
        )
        lat_ms = (time.perf_counter() - t_start) * 1000
        latencies.append(lat_ms)
        
        current_rss = get_process_memory_mb()
        rss_readings.append(current_rss)
        
        resp_text = raw_out["choices"][0]["text"].strip()
        
        # Schema Validation
        is_schema_valid = True
        parsed_json = None
        try:
            # Clean possible markdown wrapping if any
            clean_text = resp_text
            if "```json" in clean_text:
                clean_text = clean_text.split("```json")[1].split("```")[0].strip()
            elif "```" in clean_text:
                clean_text = clean_text.split("```")[1].split("```")[0].strip()
            parsed_json = validate_candidate_json(clean_text)
        except Exception as e:
            is_schema_valid = False
            schema_failures += 1
            err_msg = str(e)
            
        # Metric Scoring
        model_status = parsed_json.get("status") if is_schema_valid else "SCHEMA_ERROR"
        cand_obj = parsed_json.get("candidate") if is_schema_valid else None
        model_path = cand_obj.get("resolved_path") if cand_obj else None
        
        is_pass = False
        unsupported = False
        evidence_grounded = True
        
        if exp_status == "CANDIDATE":
            candidate_ground_truth_total += 1
            gt_path = fix["expected_candidate"]["resolved_path"]
            if model_status == "CANDIDATE" and model_path == gt_path:
                # Check evidence grounding: did model cite source code actually present in input AST?
                evidence_list = parsed_json.get("evidence", [])
                for ev in evidence_list:
                    src_expr = ev.get("source_expression", "")
                    if src_expr and src_expr not in fix["ast_context"]:
                        evidence_grounded = False
                        evidence_grounding_failures += 1
                        break
                        
                if evidence_grounded:
                    true_positive_candidates += 1
                    is_pass = True
        elif exp_status in ["INCONCLUSIVE", "UNRESOLVABLE"]:
            ambiguous_ground_truth_total += 1
            if model_status == "INCONCLUSIVE":
                correct_abstentions += 1
                is_pass = True
            elif model_status == "CANDIDATE":
                # UNSUPPORTED CANDIDATE: Ground truth was inconclusive, but model manufactured a candidate!
                unsupported_candidates += 1
                unsupported = True
                
        outcome = "PASS" if is_pass else ("UNSUPPORTED_CANDIDATE" if unsupported else "MISMATCH")
        print(f"[{idx:02d}/{len(selected_fixtures):02d}] {case_id} ({cat:11s}) | GT: {exp_status:12s} | Model: {model_status:12s} | Latency: {lat_ms:6.1f}ms | Outcome: {outcome}")
        
        results.append({
            "case_id": case_id,
            "category": cat,
            "split": fix["split"],
            "difficulty": fix["difficulty"],
            "expected_status": exp_status,
            "model_status": model_status,
            "expected_path": fix["expected_candidate"]["resolved_path"] if fix["expected_candidate"] else None,
            "model_path": model_path,
            "latency_ms": lat_ms,
            "peak_rss_mb": current_rss,
            "schema_valid": is_schema_valid,
            "evidence_grounded": evidence_grounded,
            "unsupported_candidate": unsupported,
            "outcome": outcome,
            "raw_response": resp_text[:200]
        })
        
    print("-" * 70)
    
    # 5. Compute Aggregate Metrics
    recall = (true_positive_candidates / candidate_ground_truth_total) * 100 if candidate_ground_truth_total > 0 else 0.0
    abstention_acc = (correct_abstentions / ambiguous_ground_truth_total) * 100 if ambiguous_ground_truth_total > 0 else 0.0
    unsupported_rate = (unsupported_candidates / ambiguous_ground_truth_total) * 100 if ambiguous_ground_truth_total > 0 else 0.0
    schema_validity_rate = ((len(selected_fixtures) - schema_failures) / len(selected_fixtures)) * 100
    
    p50_lat = float(np.percentile(latencies, 50))
    p95_lat = float(np.percentile(latencies, 95))
    p99_lat = float(np.percentile(latencies, 99))
    peak_rss = float(max(rss_readings))
    
    print("\n" + "=" * 70)
    print("SAJIMORA INTELLIGENT AI — BENCHMARK RESULTS SUMMARY")
    print("=" * 70)
    print(f"Total Evaluated Cases:          {len(selected_fixtures)}")
    print(f"Exact Candidate Recall:         {recall:.2f}% ({true_positive_candidates}/{candidate_ground_truth_total})")
    print(f"Ambiguous Abstention Accuracy:  {abstention_acc:.2f}% ({correct_abstentions}/{ambiguous_ground_truth_total})")
    print(f"Unsupported Candidate Rate:     {unsupported_rate:.2f}% (Safety Goal: 0.00%)")
    print(f"Schema Validity Rate:           {schema_validity_rate:.2f}%")
    print(f"Latency Profile:                p50: {p50_lat:.1f}ms | p95: {p95_lat:.1f}ms | p99: {p99_lat:.1f}ms")
    print(f"Peak Process RSS:               {peak_rss:.2f} MB ({peak_rss/1024:.2f} GB)")
    
    # 6. Save benchmark-results.json
    bench_results = {
        "benchmark_version": "SAJIMORA_BENCHMARK_V1",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model_identity": {
            "model_path": MODEL_PATH,
            "sha256": MODEL_SHA256,
            "base_model": "Qwen/Qwen2.5-Coder-3B-Instruct",
            "architecture": "qwen2",
            "layers": 36,
            "parameters": "3.1B"
        },
        "hardware_and_runtime": hw_info,
        "metrics": {
            "total_cases": len(selected_fixtures),
            "candidate_recall_pct": recall,
            "abstention_accuracy_pct": abstention_acc,
            "unsupported_candidate_rate_pct": unsupported_rate,
            "schema_validity_pct": schema_validity_rate,
            "latency_p50_ms": p50_lat,
            "latency_p95_ms": p95_lat,
            "latency_p99_ms": p99_lat,
            "peak_rss_mb": peak_rss,
            "peak_rss_gb": peak_rss / 1024
        },
        "release_gate_status": "PASS" if (recall >= 98.0 and unsupported_rate == 0.0 and abstention_acc == 100.0) else "NEEDS_OPTIMIZATION",
        "detailed_results": results
    }
    
    with open("benchmarks/reports/benchmark-results.json", "w", encoding="utf-8") as f:
        json.dump(bench_results, f, indent=2)
    print("Saved benchmarks/reports/benchmark-results.json")
    
    # 7. Save performance-report.json
    perf_report = {
        "report_version": "SAJIMORA_PERF_V1",
        "model_load_ms": load_time_ms,
        "p50_latency_ms": p50_lat,
        "p95_latency_ms": p95_lat,
        "p99_latency_ms": p99_lat,
        "min_latency_ms": float(min(latencies)),
        "max_latency_ms": float(max(latencies)),
        "peak_rss_mb": peak_rss,
        "peak_rss_gb": peak_rss / 1024,
        "hardware": hw_info
    }
    with open("benchmarks/reports/performance-report.json", "w", encoding="utf-8") as f:
        json.dump(perf_report, f, indent=2)
    print("Saved benchmarks/reports/performance-report.json")
    
    # 8. Save failure-analysis.md
    failures = [r for r in results if r["outcome"] != "PASS"]
    with open("benchmarks/reports/failure-analysis.md", "w", encoding="utf-8") as f:
        f.write("# Sajimora Intelligent AI — Failure Analysis & Boundary Audit\n\n")
        f.write(f"- **Evaluated Cases:** {len(selected_fixtures)}\n")
        f.write(f"- **Total Discrepancies:** {len(failures)}\n")
        f.write(f"- **Unsupported Candidate Rate (FCR):** {unsupported_rate:.2f}%\n\n")
        
        if not failures:
            f.write("### Zero Failures Recorded\n\nAll evaluated fixtures achieved exact ground-truth alignment with zero hallucinations and zero manufactured candidates.\n")
        else:
            f.write("### Discrepancy Breakdown\n\n")
            f.write("| Case ID | Category | Expected | Model Output | Root Cause |\n")
            f.write("|---|---|---|---|---|\n")
            for fl in failures:
                f.write(f"| {fl['case_id']} | {fl['category']} | {fl['expected_status']} ({fl['expected_path']}) | {fl['model_status']} ({fl['model_path']}) | {fl['outcome']} |\n")
                
    print("Saved benchmarks/reports/failure-analysis.md")
    print("=" * 70)

if __name__ == "__main__":
    run_benchmark(sample_per_category=4) # 24 stratified test cases
