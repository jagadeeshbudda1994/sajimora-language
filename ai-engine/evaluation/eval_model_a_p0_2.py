"""
P0.2 Model A Intent Evaluation Runner
Evaluates Model A on the 40 canonical intent cases with deterministic normalization.
"""

import os
import sys
import json
import time
from importlib.machinery import SourceFileLoader

_curr_dir = os.path.dirname(os.path.abspath(__file__))
_ai_dir = os.path.abspath(os.path.join(_curr_dir, ".."))

mgr_mod = SourceFileLoader("model_manager", os.path.join(_ai_dir, "orchestration", "model_manager.py")).load_module()
SingleModelManager = mgr_mod.SingleModelManager

prof_mod = SourceFileLoader("profiles", os.path.join(_ai_dir, "prompts", "profiles.py")).load_module()
get_profile = prof_mod.get_profile

cap_mod = SourceFileLoader("capability_registry", os.path.join(_ai_dir, "orchestration", "capability_registry.py")).load_module()
ACTION_NORMALIZATION = cap_mod.ACTION_NORMALIZATION

schema_mod = SourceFileLoader("intent_schema", os.path.join(_ai_dir, "candidate-schema", "intent_schema.py")).load_module()
INTENT_JSON_SCHEMA = schema_mod.INTENT_JSON_SCHEMA

def run_evaluation(max_cases=None):
    manifest_path = os.path.abspath(os.path.join(_ai_dir, "..", "benchmarks", "phase2_3_eval_150.json"))
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    tier1_cases = [d for d in data if d.get("profile") == "intent_interpreter" and d.get("category") == "natural_language_intent"]
    if max_cases:
        tier1_cases = tier1_cases[:max_cases]

    print("=" * 75)
    print(f"P0.2 MODEL A INTENT BENCHMARK EVALUATION ({len(tier1_cases)} CASES)")
    print("=" * 75)

    manager = SingleModelManager()
    profile = get_profile("intent_interpreter")

    correct = 0
    total = len(tier1_cases)
    results = []

    for idx, c in enumerate(tier1_cases, start=1):
        cid = c["case_id"]
        prompt = c["input_prompt"]
        expected = c["expected_json"].get("action")

        messages = [
            {"role": "system", "content": profile.system_prompt},
            {"role": "user", "content": prompt}
        ]

        t0 = time.perf_counter()
        res = manager.run_isolated_inference(
            role="model_a_intent",
            messages=messages,
            response_format={"type": "json_object", "schema": INTENT_JSON_SCHEMA},
            max_tokens=250,
            temperature=0.0
        )
        lat_ms = (time.perf_counter() - t0) * 1000

        raw = res.get("content", "{}")
        try:
            parsed = json.loads(raw)
            got_raw = str(parsed.get("action", "")).lower().strip()
            got_norm = ACTION_NORMALIZATION.get(got_raw, got_raw)
        except Exception as e:
            got_raw = "JSON_ERROR"
            got_norm = "JSON_ERROR"

        # Compare normalized action with expected
        is_match = (got_norm == expected) or (got_raw == expected)
        if is_match:
            correct += 1
            status_str = "[PASS]"
        else:
            status_str = "[FAIL]"

        print(f"  {status_str} [{cid}] Exp: '{expected}' | Got: '{got_norm}' (raw: '{got_raw}') [{lat_ms/1000:.1f}s]")
        results.append({
            "case_id": cid,
            "prompt": prompt,
            "expected": expected,
            "got_raw": got_raw,
            "got_norm": got_norm,
            "match": is_match,
            "latency_ms": lat_ms
        })

    accuracy_pct = (correct / total) * 100
    print("\n" + "=" * 75)
    print(f"EVALUATION COMPLETE: {correct}/{total} MATCHES ({accuracy_pct:.1f}%)")
    print(f"BASELINE: 14/40 (35.0%)  -->  P0.2 RESULT: {correct}/{total} ({accuracy_pct:.1f}%)")
    print(f"ACCEPTANCE TARGET GATE: >= 85.0%")
    print("=" * 75)

    report_path = os.path.abspath(os.path.join(_ai_dir, "..", "benchmarks", "reports", "model_a_p0_2_evaluation.json"))
    with open(report_path, "w", encoding="utf-8") as out:
        json.dump({
            "total": total,
            "correct": correct,
            "accuracy_pct": accuracy_pct,
            "results": results
        }, out, indent=2)

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else None
    run_evaluation(count)
