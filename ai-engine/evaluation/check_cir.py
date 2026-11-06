import json

with open('benchmarks/reports/phase2_3_results_1.5B_Round3.json') as f:
    cases = json.load(f)['cases']

cir_cases = [c for c in cases if c['category'] == 'salsa_rowan_orchestration']

with open('benchmarks/phase2_3_eval_150.json') as f:
    all_raw = {c['case_id']: c for c in json.load(f)}

print(f"Total CIR cases: {len(cir_cases)}")
valid_json = 0
salsa_query_matches = 0
rowan_node_matches = 0
authority_gate_matches = 0
all_three_matches = 0

for c in cir_cases:
    exp = all_raw[c['case_id']]['expected_json']['execution']
    try:
        got = json.loads(c['raw_output'])['execution']
        valid_json += 1
        
        sq_ok = got.get('salsa_query') == exp.get('salsa_query')
        rn_ok = got.get('cst_target_node') == exp.get('cst_target_node')
        ag_ok = got.get('authority_gate') == exp.get('authority_gate')
        
        if sq_ok: salsa_query_matches += 1
        if rn_ok: rowan_node_matches += 1
        if ag_ok: authority_gate_matches += 1
        if sq_ok and rn_ok and ag_ok: all_three_matches += 1
        else:
            print(f"Case {c['case_id']} -> GOT: {got} | EXP: {exp}")
    except Exception as e:
        print(f"Case {c['case_id']} Error: {e}")

print(f"\nValid JSON: {valid_json} / 25")
print(f"Salsa Query Matches: {salsa_query_matches} / 25")
print(f"Rowan CST Node Matches: {rowan_node_matches} / 25")
print(f"Authority Gate Matches: {authority_gate_matches} / 25")
print(f"All 3 Exact Matches: {all_three_matches} / 25")
