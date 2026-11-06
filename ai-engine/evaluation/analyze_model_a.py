"""
Detailed Analysis of Model A (0.5B) Intent Performance
Categorizes all 40 intent cases and the 26 failures.
"""

import json

with open('benchmarks/reports/dual_model_evaluation_report.json', 'r', encoding='utf-8') as f:
    rep = json.load(f)
with open('benchmarks/phase2_3_eval_150.json', 'r', encoding='utf-8') as f:
    cases = {c['case_id']: c for c in json.load(f)}

t1_cases = rep['tiers']['tier1']['cases']

categories = {
    'classification': [],
    'synonym_semantic': [],
    'extraction': [],
    'formatting': []
}

for c in t1_cases:
    if not c['correct']:
        orig = cases[c['case_id']]
        exp_act = orig['expected_json'].get('action', '')
        raw = c['output']
        try:
            parsed = json.loads(raw)
            got_act = parsed.get('action', '')
            
            if not got_act:
                categories['formatting'].append({
                    "case_id": c['case_id'], "prompt": orig['input_prompt'], "expected": exp_act, "got": got_act, "raw": raw
                })
            elif (exp_act == 'export_c' and got_act == 'export_cabi') or \
                 (exp_act == 'lock_all' and got_act == 'lock') or \
                 (exp_act == 'graph' and got_act in ['analyze_inter_service_dependency_graph', 'dependency_graph']) or \
                 (exp_act == 'check' and got_act == 'check_contract') or \
                 (exp_act == 'symbols' and got_act == 'inspect_symbols'):
                categories['synonym_semantic'].append({
                    "case_id": c['case_id'], "prompt": orig['input_prompt'], "expected": exp_act, "got": got_act
                })
            else:
                categories['classification'].append({
                    "case_id": c['case_id'], "prompt": orig['input_prompt'], "expected": exp_act, "got": got_act
                })
        except Exception as e:
            categories['formatting'].append({
                "case_id": c['case_id'], "prompt": orig['input_prompt'], "expected": exp_act, "got": None, "raw": raw, "error": str(e)
            })

print("=" * 75)
print("MODEL A (0.5B) INTENT FAILURE ANALYSIS (26 INCORRECT OF 40 CASES)")
print("=" * 75)
print(f"Total Cases Evaluated:       40")
print(f"Correct Matches:             14 (35.0%)")
print(f"Failures:                    26 (65.0%)")
print(f"  1. Pure Classification:    {len(categories['classification'])} ({len(categories['classification'])/26*100:.1f}%)")
print(f"  2. Synonym/Semantic Match: {len(categories['synonym_semantic'])} ({len(categories['synonym_semantic'])/26*100:.1f}%)")
print(f"  3. Formatting / Schema:    {len(categories['formatting'])} ({len(categories['formatting'])/26*100:.1f}%)")
print(f"  4. Extraction:             {len(categories['extraction'])} ({len(categories['extraction'])/26*100:.1f}%)")

print("\n--- 1. Pure Classification Failures ---")
for item in categories['classification']:
    print(f"  [{item['case_id']}] Prompt: '{item['prompt']}'")
    print(f"    Expected: {item['expected']} | Got: {item['got']}")

print("\n--- 2. Synonym / Semantic Matches ---")
for item in categories['synonym_semantic']:
    print(f"  [{item['case_id']}] Prompt: '{item['prompt']}'")
    print(f"    Expected: {item['expected']} | Got: {item['got']}")

print("\n--- 3. Formatting / Schema Errors ---")
for item in categories['formatting']:
    print(f"  [{item['case_id']}] Got: {item.get('raw')}")

with open('benchmarks/reports/model_a_intent_failure_analysis.json', 'w', encoding='utf-8') as out:
    json.dump({
        "total_cases": 40,
        "correct": 14,
        "incorrect": 26,
        "breakdown": {k: len(v) for k, v in categories.items()},
        "details": categories
    }, out, indent=2)

print("\nDetailed failure analysis saved to benchmarks/reports/model_a_intent_failure_analysis.json")
