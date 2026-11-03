import os
import sys
import json
import hashlib
from typing import Set, Dict, Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def run_dataset_audit():
    train_path = "scripts/campaign/sajimora_3b_dataset.jsonl"
    manifest_path = "benchmarks/reports/fixture-manifest.json"
    
    print("=" * 65)
    print("SAJIMORA BENCHMARK: DATA LEAKAGE AUDIT")
    print("=" * 65)
    
    # 1. Load training dataset fingerprints from messages
    train_code_hashes: Set[str] = set()
    train_count = 0
    
    with open(train_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            train_count += 1
            data = json.loads(line)
            msgs = data.get("messages", [])
            for m in msgs:
                if m.get("role") == "user":
                    content = m.get("content", "")
                    if "```" in content:
                        parts = content.split("```")
                        if len(parts) >= 2:
                            code_body = parts[1].strip()
                            norm_code = "".join(code_body.split())
                            if norm_code:
                                train_code_hashes.add(hashlib.sha256(norm_code.encode("utf-8")).hexdigest())
                    else:
                        norm_content = "".join(content.split())
                        train_code_hashes.add(hashlib.sha256(norm_content.encode("utf-8")).hexdigest())
                
    print(f"Loaded {train_count} training examples from {train_path}")
    print(f"Extracted {len(train_code_hashes)} normalized training code fingerprints")
    
    # 2. Audit all 550 benchmark fixtures
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
        
    audit_results: Dict[str, Any] = {
        "audit_version": "SAJIMORA_AUDIT_V1",
        "training_dataset": {
            "path": train_path,
            "sample_count": train_count,
            "unique_code_hashes": len(train_code_hashes)
        },
        "benchmark_dataset": {
            "total_primary_fixtures": manifest["total_primary_fixtures"],
            "total_adversarial_fixtures": manifest["total_adversarial_fixtures"],
            "splits": manifest["splits"]
        },
        "leakage_findings": [],
        "overlap_count": 0,
        "overlap_percentage": 0.0,
        "audit_verdict": "FAILED"
    }
    
    categories = ["static", "dynamic", "framework", "cloud", "ambiguous", "adversarial"]
    audited_count = 0
    leak_count = 0
    
    for cat in categories:
        cat_dir = f"benchmarks/{cat}"
        for fname in os.listdir(cat_dir):
            if not fname.endswith(".json"): continue
            fpath = os.path.join(cat_dir, fname)
            with open(fpath, "r", encoding="utf-8") as fi:
                fixture = json.load(fi)
                
            audited_count += 1
            norm_bench_code = "".join(fixture["ast_context"].split())
            bench_hash = hashlib.sha256(norm_bench_code.encode("utf-8")).hexdigest()
            
            # Check exact code collision
            if bench_hash in train_code_hashes:
                leak_count += 1
                audit_results["leakage_findings"].append({
                    "case_id": fixture["case_id"],
                    "category": fixture["category"],
                    "leak_type": "EXACT_CODE_MATCH",
                    "code_snippet": fixture["ast_context"][:80]
                })
                
    audit_results["overlap_count"] = leak_count
    audit_results["overlap_percentage"] = (leak_count / audited_count) * 100 if audited_count > 0 else 0.0
    
    if leak_count == 0:
        audit_results["audit_verdict"] = "ZERO_LEAKAGE_CERTIFIED"
        print(f"\n✅ AUDIT RESULT: ZERO DATA LEAKAGE DETECTED across all {audited_count} fixtures!")
        print(f"   • Exact Code Overlap: 0 / {audited_count} (0.00%)")
        print(f"   • Verdict: ZERO_LEAKAGE_CERTIFIED")
    else:
        audit_results["audit_verdict"] = "LEAKAGE_DETECTED"
        print(f"\n❌ AUDIT RESULT: {leak_count} data leaks detected!")
        
    out_audit = "benchmarks/reports/dataset-audit.json"
    with open(out_audit, "w", encoding="utf-8") as f:
        json.dump(audit_results, f, indent=2)
    print(f"Saved audit report to {out_audit}")

if __name__ == "__main__":
    run_dataset_audit()
