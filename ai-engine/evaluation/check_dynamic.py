import json
import re

with open('benchmarks/reports/phase2_3_results_1.5B_Round3.json') as f:
    cases = json.load(f)['cases']

dyn_cases = [c for c in cases if c['category'] == 'dynamic_url_interpretation']

with open('benchmarks/phase2_3_eval_150.json') as f:
    all_raw = {c['case_id']: c for c in json.load(f)}

correct_count = 0
for c in dyn_cases:
    exp = all_raw[c['case_id']]
    raw = c['raw_output']
    
    m_url = re.search(r'"(?:resolved_path|canonical_url|path)"\s*:\s*"([^"]+)"', raw)
    m_method = re.search(r'"(?:http_method|method)"\s*:\s*"([^"]+)"', raw)
    
    u_got = (m_url.group(1) if m_url else '').strip().rstrip('/')
    m_got = (m_method.group(1) if m_method else '').strip().upper()
    u_exp = exp['expected_canonical_url'].strip().rstrip('/')
    m_exp = exp['expected_method'].strip().upper()
    
    if (u_got == u_exp) and (m_got == m_exp):
        correct_count += 1
    else:
        print(f"Case {c['case_id']} -> GOT: {m_got} {u_got} | EXP: {m_exp} {u_exp}")

print(f"\nTOTAL EXACT MATCHES: {correct_count} / {len(dyn_cases)} ({correct_count/len(dyn_cases)*100:.1f}%)")
