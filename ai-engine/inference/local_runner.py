import os
import sys
import time
import json
import psutil

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from llama_cpp import Llama

def get_process_memory_mb():
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / (1024 * 1024)

def run_phase1_verification():
    model_path = "e:/sajimora-v32/models/sajimora-intelligent-ai-q4_k_m.gguf"
    
    print("=" * 65)
    print("PHASE 1: LIVE LOCAL MODEL VERIFICATION (WINDOWS NATIVE)")
    print("=" * 65)
    print(f"Model Path:     {model_path}")
    print(f"Disk Size:      {os.path.getsize(model_path) / (1024*1024):.2f} MB")
    
    # 1. Startup & Loading Benchmark
    t0 = time.perf_counter()
    mem_init = get_process_memory_mb()
    
    llm = Llama(
        model_path=model_path,
        n_ctx=2048,
        n_threads=os.cpu_count() or 4,
        verbose=False
    )
    load_time_ms = (time.perf_counter() - t0) * 1000
    mem_loaded = get_process_memory_mb()
    
    print(f"\n[1] Startup & Memory Profile:")
    print(f"    • Cold Load Time:   {load_time_ms:.2f} ms ({load_time_ms/1000:.2f} s)")
    print(f"    • Loaded Model RSS: {mem_loaded - mem_init:.2f} MB")
    print(f"    • Total Active RSS: {mem_loaded:.2f} MB")

    system_prompt = (
        "You are Sajimora's evidence-grounded route resolution engine. "
        "Analyze the provided AST slice and trace variable dataflow. "
        "Output candidate endpoints backed by verifiable AST evidence. "
        "If dataflow cannot be proven deterministically, output status INCONCLUSIVE."
    )

    def query_model(code_snippet, lang_framework):
        prompt = (
            f"<|im_start|>system\n{system_prompt}<|im_end|>\n"
            f"<|im_start|>user\nLanguage: {lang_framework}\nAST Slice:\n```\n{code_snippet}\n```<|im_end|>\n"
            f"<|im_start|>assistant\n"
        )
        t_start = time.perf_counter()
        res = llm(
            prompt,
            max_tokens=512,
            temperature=0.0,
            stop=["<|im_end|>"]
        )
        latency_ms = (time.perf_counter() - t_start) * 1000
        text = res["choices"][0]["text"].strip()
        tokens = res["usage"]["completion_tokens"]
        return text, latency_ms, tokens

    # Test Case A: Dynamic URL Resolution
    print("\n[2] Test Case A: Dynamic Variable Resolution (Express)")
    code_a = (
        "const BASE_API = '/api/v2';\n"
        "const resource = 'sensors';\n"
        "router.get(`${BASE_API}/${resource}/:sensorId/telemetry`, handleTelemetry);"
    )
    res_a, lat_a, tok_a = query_model(code_a, "TypeScript (Express)")
    rss_a = get_process_memory_mb()
    
    print(f"    • Latency: {lat_a:.2f} ms | Tokens: {tok_a} ({tok_a/(lat_a/1000):.2f} t/s) | Peak RSS: {rss_a:.2f} MB")
    parsed_a = json.loads(res_a)
    print(f"    • Status: {parsed_a.get('status')}")
    print(f"    • Resolved Path: {parsed_a.get('candidate', {}).get('resolved_path')}")
    print(f"    • Evidence count: {len(parsed_a.get('evidence', []))}")
    assert parsed_a.get('status') == "CANDIDATE"
    assert parsed_a.get('candidate', {}).get('resolved_path') == "/api/v2/sensors/:sensorId/telemetry"
    print("    [PASS] Case A: Correctly resolved dynamic URL with full evidence!")

    # Test Case B: Ambiguous / Opaque Call (Must Abstain with INCONCLUSIVE)
    print("\n[3] Test Case B: Ambiguous Dynamic Sourcing (FastAPI / Python)")
    code_b = (
        "def fetch_dynamic_data(external_resolver):\n"
        "    url = external_resolver.compute_url_at_runtime()\n"
        "    return requests.get(url)"
    )
    res_b, lat_b, tok_b = query_model(code_b, "Python (FastAPI)")
    rss_b = get_process_memory_mb()
    
    print(f"    • Latency: {lat_b:.2f} ms | Tokens: {tok_b} ({tok_b/(lat_b/1000):.2f} t/s) | Peak RSS: {rss_b:.2f} MB")
    parsed_b = json.loads(res_b)
    print(f"    • Status: {parsed_b.get('status')}")
    print(f"    • Unresolved: {parsed_b.get('unresolved_dependencies')}")
    assert parsed_b.get('status') == "INCONCLUSIVE"
    print("    [PASS] Case B: Correctly abstained with INCONCLUSIVE on opaque dataflow!")

    print("\n" + "=" * 65)
    print("PHASE 1 VERIFICATION COMPLETE: ALL GATES PASSED")
    print("=" * 65)

if __name__ == "__main__":
    run_phase1_verification()
