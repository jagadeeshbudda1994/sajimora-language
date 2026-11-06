import json
from importlib.machinery import SourceFileLoader

eval_mod = SourceFileLoader("eval_harness", "ai-engine/evaluation/eval_150_harness.py").load_module()

with open("benchmarks/phase2_3_eval_150.json", "r", encoding="utf-8") as f:
    cases = json.load(f)

# Pick 1 from each category
test_cases = [cases[0], cases[40], cases[75], cases[100], cases[130]]
print("Testing 5 stratified cases on 0.5B:")
for c in test_cases:
    print(" ", c["case_id"], c["category"])

from llama_cpp import Llama
llm = Llama(model_path="models/qwen2.5-coder-0.5b-instruct-q4_k_m.gguf", n_ctx=2048, n_threads=8, verbose=False)

for c in test_cases:
    res = eval_mod.evaluate_case(llm, c)
    print(f"Case: {c['case_id']:15s} ({c['category']:28s}) | Valid: {res['is_valid']} | Correct: {res['correct']} | Latency: {res['latency_ms']:.0f} ms")
    print("  Output:", repr(res["raw_output"][:120]))
