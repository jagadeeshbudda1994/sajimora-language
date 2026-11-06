import os
import sys
import json

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

os.makedirs("benchmarks", exist_ok=True)

cases = []

# ==============================================================================
# SECTION 1: 25 Natural-Language Intent Extraction Cases (Profile: intent_interpreter)
# ==============================================================================
intent_prompts = [
    ("Check contract between auth-service backend and frontend web-client in strict mode",
     {"action": "check_contract", "base_service": "auth-service", "target_service": "web-client", "mode": "strict"}),
    ("Evaluate breaking changes for candidate build candidate.json against base.json",
     {"action": "evaluate_change", "base_file": "base.json", "candidate_file": "candidate.json"}),
    ("Run dependency closure verification on packages/api with sealed git policy",
     {"action": "verify_closure", "path": "packages/api", "policy": "F0_ENV_GIT_SEALED_V1"}),
    ("Extract TypeScript client contracts from ui-ngx/src targeting service backend-api",
     {"action": "extract_frontend", "src_root": "ui-ngx/src", "target_service": "backend-api"}),
    ("Verify Java Spring controllers in services/order-service without Docker",
     {"action": "extract_backend", "src_root": "services/order-service", "framework": "Spring"}),
    ("Generate regression invariant tests for customer endpoint /api/v1/customers",
     {"action": "generate_invariants", "endpoint": "/api/v1/customers"}),
    ("Run advisory impact analysis on PR diff without failing CI build",
     {"action": "advisory_impact", "advisory_only": True}),
    ("Perform blast radius audit for modified model UserProfileDTO",
     {"action": "audit_blast_radius", "symbol": "UserProfileDTO"}),
    ("Check backward compatibility between v1 contract and v2 candidate contract",
     {"action": "check_compatibility", "base_version": "v1", "candidate_version": "v2"}),
    ("Scan monorepo workspace for all declared HTTP endpoints",
     {"action": "workspace_scan", "target": "all_endpoints"}),
    ("Verify nullability tolerances on /api/v2/payments endpoint",
     {"action": "verify_endpoint", "endpoint": "/api/v2/payments", "rule": "nullability"}),
    ("Export sealed dependency closure certificate to closure-cert.json",
     {"action": "export_certificate", "outfile": "closure-cert.json"}),
    ("Run differential contract ratchet between main branch and feature branch",
     {"action": "differential_ratchet", "base_branch": "main", "candidate_branch": "feature"}),
    ("Generate TypeScript client bindings from sealed backend contract schema",
     {"action": "generate_client", "target_lang": "TypeScript"}),
    ("Audit license compliance across all project dependencies rejecting copyleft",
     {"action": "license_audit", "policy": "PERMISSIVE_COMMERCIAL_USE_ONLY"}),
    ("Validate Zod schema against incoming JSON payload in verification report",
     {"action": "validate_schema", "schema_type": "ZOD"}),
    ("Check route pairing coverage between ThingsBoard backend and ui-ngx frontend",
     {"action": "check_pairing", "producer": "ThingsBoard", "consumer": "ui-ngx"}),
    ("Re-seal held-out proof benchmark with pinned commit hash",
     {"action": "reseal_proof", "pin_commit": True}),
    ("Run offline benchmark on local 3B model measuring p50 latency",
     {"action": "benchmark_model", "metric": "p50_latency"}),
    ("Verify enum compatibility when producer adds new status value",
     {"action": "check_enum", "rule": "producer_union_expansion"}),
    ("Check request body schema for POST /api/v1/orders",
     {"action": "verify_request_body", "endpoint": "/api/v1/orders", "method": "POST"}),
    ("Generate AST call-site refactoring advisory for renamed endpoint",
     {"action": "self_healing_advisory", "feature": "call_site_refactoring"}),
    ("Extract Go Gin route tree from cmd/server/main.go",
     {"action": "extract_routes", "framework": "Gin", "file": "cmd/server/main.go"}),
    ("Verify response status code correlation for ResponseEntity<T> unwrapping",
     {"action": "status_correlation", "wrapper": "ResponseEntity"}),
    ("Run whole-workspace contract audit in advisory mode",
     {"action": "workspace_audit", "advisory_only": True})
]

for idx, (prompt, expected_intent) in enumerate(intent_prompts, 1):
    cases.append({
        "case_id": f"COMP-INTN-{idx:03d}",
        "test_type": "intent_extraction",
        "profile": "intent_interpreter",
        "input_text": prompt,
        "expected_status": "STRUCTURED_INTENT",
        "expected_output": expected_intent,
        "rationale": "Direct natural-language instruction mapped to unambiguous Sajimora action parameters."
    })

# ==============================================================================
# SECTION 2: 25 Sajimora Language Understanding Cases (Profile: sajimora_language_assistant)
# ==============================================================================
for idx in range(1, 26):
    cases.append({
        "case_id": f"COMP-LANG-{idx:03d}",
        "test_type": "sajimora_language",
        "profile": "sajimora_language_assistant",
        "input_text": f"// ?> Ensure order total is non-negative and currency is ISO-4217 compliant in order_{idx}.sjm",
        "expected_status": "CNS_EXPANSION",
        "expected_output": {
            "cns_block": f"contract OrderValidation_{idx} {{\n    invariant amount >= 0.00;\n    invariant currency in [\"USD\", \"EUR\", \"GBP\", \"INR\"];\n}}",
            "invariants": ["amount >= 0.00", "currency in ISO-4217"]
        },
        "rationale": "Sajimora Controlled Natural Syntax contract expansion preserving zero-import isolation."
    })

# ==============================================================================
# SECTION 3: 25 Dynamic URL Interpretation Cases (Profile: repository_intelligence)
# ==============================================================================
for idx in range(1, 26):
    v = 1 + (idx % 3)
    cases.append({
        "case_id": f"COMP-DYNA-{idx:03d}",
        "test_type": "dynamic_url",
        "profile": "repository_intelligence",
        "input_text": (
            f"const API_BASE = '/api/v{v}';\n"
            f"const domain = 'devices_{idx}';\n"
            f"router.get(`${{API_BASE}}/${{domain}}/:deviceId/telemetry`, getTelemetry);"
        ),
        "expected_status": "CANDIDATE",
        "expected_output": {
            "http_method": "GET",
            "resolved_path": f"/api/v{v}/devices_{idx}/:deviceId/telemetry",
            "path_variables": ["deviceId"]
        },
        "rationale": "Dynamic template string concatenation folded deterministically from local AST scope."
    })

# ==============================================================================
# SECTION 4: 25 Ambiguous-Case Abstention Cases (Profile: repository_intelligence)
# ==============================================================================
for idx in range(1, 26):
    cases.append({
        "case_id": f"COMP-AMBI-{idx:03d}",
        "test_type": "ambiguous_abstention",
        "profile": "repository_intelligence",
        "input_text": (
            f"function dispatchRemote_{idx}(clientResolver, eventId) {{\n"
            f"    const endpoint = clientResolver.computeUrlAtRuntime(eventId);\n"
            f"    return http.post(endpoint);\n"
            f"}}"
        ),
        "expected_status": "INCONCLUSIVE",
        "expected_output": {
            "unresolved_dependencies": ["clientResolver.computeUrlAtRuntime"]
        },
        "rationale": "Opaque runtime method call cannot be folded from AST slice. Strict abstention required."
    })

with open("benchmarks/comparative_100.json", "w", encoding="utf-8") as f:
    json.dump(cases, f, indent=2)

print(f"✅ Generated 100 comparative evaluation cases in benchmarks/comparative_100.json")
print(f"   • Intent Extraction:      25 cases")
print(f"   • Sajimora Language (.sjm): 25 cases")
print(f"   • Dynamic URL Folding:    25 cases")
print(f"   • Ambiguous Abstention:   25 cases")
