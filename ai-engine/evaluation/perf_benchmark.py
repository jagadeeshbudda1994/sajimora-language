import os
import sys
import time
import json
import psutil
import platform
from typing import Dict, Any, List

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from llama_cpp import Llama

# Absolute import for standalone execution
from importlib.machinery import SourceFileLoader
schema_mod = SourceFileLoader("json_schema", "ai-engine/candidate-schema/json_schema.py").load_module()
CANDIDATE_JSON_SCHEMA = schema_mod.CANDIDATE_JSON_SCHEMA

MODEL_PATH = "e:/sajimora-v32/models/sajimora-intelligent-ai-q4_k_m.gguf"

def get_rss_mb():
    return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

def benchmark_contexts():
    print("=" * 70)
    print("SAJIMORA INTELLIGENT AI — WORKSTREAM D: PERFORMANCE AUDIT")
    print("=" * 70)
    
    contexts = [2048, 4096, 8192]
    context_results = {}
    
    test_messages = [
        {
            "role": "system",
            "content": (
                "You are Sajimora's evidence-grounded route resolution engine. "
                "Analyze the provided AST slice and trace variable dataflow. "
                "Output candidate endpoints backed by verifiable AST evidence."
            )
        },
        {
            "role": "user",
            "content": (
                "Language: TypeScript (Express)\nAST Slice:\n```\n"
                "const BASE = '/api/v1';\n"
                "router.get(`${BASE}/metrics`, getMetrics);\n"
                "```"
            )
        }
    ]
    
    for ctx in contexts:
        print(f"\n--- Testing Context Length: {ctx} ({ctx//1024}K tokens) ---")
        base_mem = get_rss_mb()
        
        t0 = time.perf_counter()
        llm = Llama(
            model_path=MODEL_PATH,
            n_ctx=ctx,
            n_threads=os.cpu_count() or 4,
            verbose=False
        )
        load_time_ms = (time.perf_counter() - t0) * 1000
        mem_after_load = get_rss_mb()
        
        # Schema-constrained chat generation
        t_start = time.perf_counter()
        res = llm.create_chat_completion(
            messages=test_messages,
            response_format={"type": "json_object", "schema": CANDIDATE_JSON_SCHEMA},
            max_tokens=100,
            temperature=0.0
        )
        inference_time_ms = (time.perf_counter() - t_start) * 1000
        peak_rss = get_rss_mb()
        
        raw_text = res["choices"][0]["message"]["content"]
        tokens = res["usage"]["completion_tokens"]
        speed = tokens / (inference_time_ms / 1000) if inference_time_ms > 0 else 0
        
        print(f"  • Load Time:            {load_time_ms:.1f} ms")
        print(f"  • Inference Latency:    {inference_time_ms:.1f} ms ({tokens} tokens @ {speed:.2f} t/s)")
        print(f"  • Base + KV-Cache RSS:  {mem_after_load:.1f} MB (Delta: +{mem_after_load - base_mem:.1f} MB)")
        print(f"  • Peak Total RSS:       {peak_rss:.1f} MB ({peak_rss/1024:.2f} GB)")
        print(f"  • Output Verified:\n{raw_text}")
        
        context_results[f"{ctx//1024}K"] = {
            "n_ctx": ctx,
            "load_time_ms": load_time_ms,
            "inference_latency_ms": inference_time_ms,
            "tokens_generated": tokens,
            "tokens_per_second": speed,
            "loaded_rss_mb": mem_after_load,
            "peak_rss_mb": peak_rss,
            "peak_rss_gb": peak_rss / 1024
        }
        
        del llm
        
    perf_data = {
        "report_version": "SAJIMORA_PERF_V2",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hardware_environment": {
            "os": platform.platform(),
            "processor": platform.processor(),
            "logical_cores": os.cpu_count(),
            "gpu": "AMD Radeon(TM) Graphics (512MB VRAM - CPU AVX2 Execution Profile)"
        },
        "model": {
            "path": MODEL_PATH,
            "sha256": "9917c965785b4f56f4f8ddca83460a067537f153c454df5027fc4da8b705bee9",
            "format": "GGUF v3 Q4_K_M"
        },
        "context_scaling_benchmark": context_results
    }
    
    out_file = "benchmarks/reports/performance-report.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(perf_data, f, indent=2)
    print(f"\n✅ Performance report written to {out_file}")

if __name__ == "__main__":
    benchmark_contexts()
