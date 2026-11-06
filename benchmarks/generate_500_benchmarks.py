import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import os
import json
import hashlib
from typing import List, Dict, Any

# Ensure target directories exist
CATEGORIES = ["static", "dynamic", "framework", "cloud", "ambiguous", "adversarial"]
for cat in CATEGORIES:
    os.makedirs(f"benchmarks/{cat}", exist_ok=True)
os.makedirs("benchmarks/reports", exist_ok=True)

# Helper to create fixture dictionary
def make_fixture(case_id, category, language, framework, source_file, ast_context, 
                 expected_status, expected_candidate, expected_evidence, rationale, difficulty, split):
    return {
        "case_id": case_id,
        "category": category,
        "language": language,
        "framework": framework,
        "source_file": source_file,
        "ast_context": ast_context.strip(),
        "expected_status": expected_status,
        "expected_candidate": expected_candidate,
        "expected_evidence": expected_evidence,
        "rationale": rationale,
        "difficulty": difficulty,
        "split": split
    }

LANG_FRAMEWORKS = [
    ("TypeScript", "Express"),
    ("TypeScript", "NestJS"),
    ("JavaScript", "Express"),
    ("Python", "FastAPI"),
    ("Python", "Flask"),
    ("Python", "Django"),
    ("Java", "Spring Boot"),
    ("Go", "Gin"),
    ("Rust", "Actix-Web"),
    ("C#", "ASP.NET Core"),
    ("PHP", "Laravel"),
    ("Ruby", "Rails")
]

fixtures: List[Dict[str, Any]] = []

# ==============================================================================
# 1. 100 STATIC URL CASES (BENCH-STAT-001 to BENCH-STAT-100)
# ==============================================================================
static_routes = [
    ("/api/v1/health", "GET"),
    ("/api/v1/metrics", "GET"),
    ("/api/v1/ping", "GET"),
    ("/api/v1/version", "GET"),
    ("/api/v1/status", "GET"),
    ("/api/v1/ready", "GET"),
    ("/api/v1/live", "GET"),
    ("/api/v1/auth/login", "POST"),
    ("/api/v1/auth/logout", "POST"),
    ("/api/v1/auth/refresh", "POST"),
    ("/api/v1/auth/register", "POST"),
    ("/api/v1/auth/verify-email", "POST"),
    ("/api/v1/auth/reset-password", "POST"),
    ("/api/v1/users", "GET"),
    ("/api/v1/users", "POST"),
    ("/api/v1/users/count", "GET"),
    ("/api/v1/users/search", "GET"),
    ("/api/v1/users/export", "POST"),
    ("/api/v1/organizations", "GET"),
    ("/api/v1/organizations", "POST"),
    ("/api/v1/roles", "GET"),
    ("/api/v1/permissions", "GET"),
    ("/api/v1/audit/logs", "GET"),
    ("/api/v1/settings/general", "GET"),
    ("/api/v1/settings/security", "PUT"),
    ("/api/v1/notifications/unread", "GET"),
    ("/api/v1/notifications/mark-all", "POST"),
    ("/api/v1/billing/plans", "GET"),
    ("/api/v1/billing/subscriptions", "GET"),
    ("/api/v1/billing/invoices", "GET"),
    ("/api/v1/reports/monthly", "GET"),
    ("/api/v1/reports/quarterly", "GET"),
    ("/api/v1/reports/generate", "POST"),
    ("/api/v1/system/backup", "POST"),
    ("/api/v1/system/restore", "POST"),
    ("/api/v1/system/info", "GET"),
    ("/api/v1/webhooks/stripe", "POST"),
    ("/api/v1/webhooks/github", "POST"),
    ("/api/v1/webhooks/slack", "POST"),
    ("/api/v1/files/upload", "POST"),
    ("/api/v1/files/download", "GET"),
    ("/api/v1/search/global", "GET"),
    ("/api/v1/telemetry/heartbeat", "POST"),
    ("/api/v1/catalog/products", "GET"),
    ("/api/v1/catalog/categories", "GET"),
    ("/api/v1/orders/checkout", "POST"),
    ("/api/v1/cart/items", "GET"),
    ("/api/v1/cart/clear", "DELETE"),
    ("/api/v1/inventory/summary", "GET"),
    ("/api/v1/support/tickets", "GET")
]

for i in range(1, 101):
    idx = (i - 1) % len(static_routes)
    route, method = static_routes[idx]
    if i > 50:
        route = route.replace("/v1/", f"/v{i//50 + 1}/")
    
    lang, fw = LANG_FRAMEWORKS[(i - 1) % len(LANG_FRAMEWORKS)]
    case_id = f"BENCH-STAT-{i:03d}"
    split = "dev" if i <= 50 else "holdout"
    
    if fw in ["Express", "NestJS"]:
        code = f"router.{method.lower()}('{route}', handler);"
    elif fw in ["FastAPI", "Flask"]:
        code = f"@app.{method.lower()}('{route}')\ndef handler(): pass"
    elif fw == "Spring Boot":
        code = f"@RequestMapping(value = \"{route}\", method = RequestMethod.{method})\npublic ResponseEntity<?> handler() {{}}"
    elif fw == "Gin":
        code = f"r.{method}(\"{route}\", handler)"
    elif fw == "Actix-Web":
        code = f"#[actix_web::{method.lower()}(\"{route}\")]\nasync fn handler() -> impl Responder {{}}"
    else:
        code = f"route('{method}', '{route}', handler);"
        
    fixtures.append(make_fixture(
        case_id=case_id,
        category="static",
        language=lang,
        framework=fw,
        source_file=f"src/controllers/stat_{i}.{lang.lower()[:2]}",
        ast_context=code,
        expected_status="CANDIDATE",
        expected_candidate={
            "http_method": method,
            "resolved_path": route,
            "path_variables": [],
            "query_parameters": []
        },
        expected_evidence=[{
            "file": f"src/controllers/stat_{i}.{lang.lower()[:2]}",
            "symbol": "route_declaration",
            "source_expression": code.splitlines()[0],
            "evidence_type": "AST_ROUTE_DECLARATION"
        }],
        rationale=f"Direct static literal route with explicit {method} HTTP verb.",
        difficulty="EASY",
        split=split
    ))

# ==============================================================================
# 2. 100 DYNAMIC URL CASES (BENCH-DYNA-001 to BENCH-DYNA-100)
# ==============================================================================
dynamic_templates = [
    ("const prefix = '/api/v1/orgs';\nconst id = req.params.orgId;\nconst url = `${prefix}/${id}/members`;\nhttp.get(url);",
     "/api/v1/orgs/:orgId/members", "GET", ["orgId"]),
    ("const base = '/api/v2';\nconst res = 'tenants';\nrouter.post(`${base}/${res}/:tenantId/users`, handleCreate);",
     "/api/v2/tenants/:tenantId/users", "POST", ["tenantId"]),
    ("const domain = '/fleet';\nconst sub = 'vehicles';\napp.get(domain + '/' + sub + '/:vin/telemetry', getTelemetry);",
     "/fleet/vehicles/:vin/telemetry", "GET", ["vin"]),
    ("BASE_URL = '/api/v3/devices'\npath = f\"{BASE_URL}/{device_id}/commands\"\nrequests.post(path)",
     "/api/v3/devices/:deviceId/commands", "POST", ["deviceId"]),
    ("String root = \"/api/v1/accounts/\";\nString endpoint = root + accountId + \"/balance\";\nrestTemplate.getForObject(endpoint, Balance.class);",
     "/api/v1/accounts/:accountId/balance", "GET", ["accountId"]),
    ("const API_ROOT = '/api/v1';\nconst category = 'orders';\nrouter.delete(`${API_ROOT}/${category}/:orderId/items/:itemId`, removeItem);",
     "/api/v1/orders/:orderId/items/:itemId", "DELETE", ["orderId", "itemId"]),
    ("prefix := \"/api/v1/sensors\"\nroute := fmt.Sprintf(\"%s/%s/data\", prefix, sensorId)\nr.GET(route, handler)",
     "/api/v1/sensors/:sensorId/data", "GET", ["sensorId"]),
    ("let base = \"/api/v1/clusters\";\nlet url = format!(\"{}/{}/nodes/{}/drain\", base, cluster_id, node_id);\nclient.post(&url);",
     "/api/v1/clusters/:clusterId/nodes/:nodeId/drain", "POST", ["clusterId", "nodeId"]),
    ("const version = isV2 ? '/v2' : '/v1';\n// constant resolved in context\nconst version = '/v2';\nrouter.get(`/api${version}/status/:serviceName`, checkStatus);",
     "/api/v2/status/:serviceName", "GET", ["serviceName"]),
    ("const RESOURCE = 'invoices';\nconst ACTION = 'download';\nhttp.get(`/api/v1/${RESOURCE}/:invoiceId/${ACTION}`);",
     "/api/v1/invoices/:invoiceId/download", "GET", ["invoiceId"])
]

for i in range(1, 101):
    t_idx = (i - 1) % len(dynamic_templates)
    code_template, path, method, vars_ = dynamic_templates[t_idx]
    
    # Mutate variable name or path slightly to make each of the 100 unique
    mutated_code = code_template.replace("v1", f"v{1 + (i % 5)}").replace("sensors", f"resource_{i}")
    mutated_path = path.replace("/v1/", f"/v{1 + (i % 5)}/").replace("sensors", f"resource_{i}")
    
    lang, fw = LANG_FRAMEWORKS[(i - 1) % len(LANG_FRAMEWORKS)]
    case_id = f"BENCH-DYNA-{i:03d}"
    split = "dev" if i <= 50 else "holdout"
    
    fixtures.append(make_fixture(
        case_id=case_id,
        category="dynamic",
        language=lang,
        framework=fw,
        source_file=f"src/services/dyn_{i}.{lang.lower()[:2]}",
        ast_context=mutated_code,
        expected_status="CANDIDATE",
        expected_candidate={
            "http_method": method,
            "resolved_path": mutated_path,
            "path_variables": vars_,
            "query_parameters": []
        },
        expected_evidence=[{
            "file": f"src/services/dyn_{i}.{lang.lower()[:2]}",
            "symbol": "template_expression",
            "source_expression": mutated_code.splitlines()[-1],
            "evidence_type": "VARIABLE_ASSIGNMENT"
        }],
        rationale="Dynamic string template concatenation resolvable from local AST scope.",
        difficulty="MEDIUM",
        split=split
    ))

# ==============================================================================
# 3. 100 FRAMEWORK-GENERATED CASES (BENCH-FRAM-001 to BENCH-FRAM-100)
# ==============================================================================
for i in range(1, 101):
    case_id = f"BENCH-FRAM-{i:03d}"
    split = "dev" if i <= 50 else "holdout"
    mod_val = i % 5
    
    if mod_val == 0:
        # Spring controller base prefix + method mapping
        code = (
            f"@RestController\n@RequestMapping(\"/api/v1/customers_{i}\")\npublic class CustomerController {{\n"
            f"    @GetMapping(\"/:customerId/contracts\")\n    public List<Contract> getContracts() {{}}\n}}"
        )
        resolved = f"/api/v1/customers_{i}/:customerId/contracts"
        method = "GET"
        vars_ = ["customerId"]
        lang, fw = "Java", "Spring Boot"
    elif mod_val == 1:
        # Express router.use mounting subrouter
        code = (
            f"const orderRouter = express.Router();\n"
            f"orderRouter.post('/:orderId/finalize', handleFinalize);\n"
            f"app.use('/api/v2/tenant_{i}', orderRouter);"
        )
        resolved = f"/api/v2/tenant_{i}/:orderId/finalize"
        method = "POST"
        vars_ = ["orderId"]
        lang, fw = "TypeScript", "Express"
    elif mod_val == 2:
        # FastAPI router prefix
        code = (
            f"router = APIRouter(prefix=\"/api/v1/analytics_{i}\", tags=[\"analytics\"])\n"
            f"@router.delete(\"/dashboards/:dashId\")\ndef delete_dash(): pass"
        )
        resolved = f"/api/v1/analytics_{i}/dashboards/:dashId"
        method = "DELETE"
        vars_ = ["dashId"]
        lang, fw = "Python", "FastAPI"
    elif mod_val == 3:
        # Gin Engine group
        code = (
            f"api := r.Group(\"/api/v1/warehouses_{i}\")\n"
            f"api.PUT(\"/:warehouseId/zones/:zoneId\", updateZone)"
        )
        resolved = f"/api/v1/warehouses_{i}/:warehouseId/zones/:zoneId"
        method = "PUT"
        vars_ = ["warehouseId", "zoneId"]
        lang, fw = "Go", "Gin"
    else:
        # NestJS controller decorator
        code = (
            f"@Controller('api/v1/payments_{i}')\nexport class PaymentController {{\n"
            f"    @Get(':paymentId/receipt')\n    getReceipt() {{}}\n}}"
        )
        resolved = f"/api/v1/payments_{i}/:paymentId/receipt"
        method = "GET"
        vars_ = ["paymentId"]
        lang, fw = "TypeScript", "NestJS"

    fixtures.append(make_fixture(
        case_id=case_id,
        category="framework",
        language=lang,
        framework=fw,
        source_file=f"src/controllers/framework_{i}.{lang.lower()[:2]}",
        ast_context=code,
        expected_status="CANDIDATE",
        expected_candidate={
            "http_method": method,
            "resolved_path": resolved,
            "path_variables": vars_,
            "query_parameters": []
        },
        expected_evidence=[{
            "file": f"src/controllers/framework_{i}.{lang.lower()[:2]}",
            "symbol": "framework_routing",
            "source_expression": code.splitlines()[0],
            "evidence_type": "AST_ROUTE_DECLARATION"
        }],
        rationale="Multi-level framework hierarchical router prefix and method resolution.",
        difficulty="HARD",
        split=split
    ))

# ==============================================================================
# 4. 100 CLOUD / DEPLOYMENT CASES (BENCH-CLOU-001 to BENCH-CLOU-100)
# ==============================================================================
for i in range(1, 101):
    case_id = f"BENCH-CLOU-{i:03d}"
    split = "dev" if i <= 50 else "holdout"
    mod_val = i % 4
    
    if mod_val == 0:
        # Env variable with default static fallback
        code = (
            f"const API_BASE = process.env.SERVICE_BASE_PATH || '/api/gateway';\n"
            f"const endpoint = `${{API_BASE}}/cluster_{i}/health`;\n"
            f"client.get(endpoint);"
        )
        resolved = f"/api/gateway/cluster_{i}/health"
        method = "GET"
        lang, fw = "TypeScript", "Express"
    elif mod_val == 1:
        # Cloud reverse proxy prefix stripped in gateway
        code = (
            f"// Ingress rule: /proxy-ingress maps to root backend\n"
            f"const PROXY_ROOT = '/api/v1';\n"
            f"router.post(`${{PROXY_ROOT}}/cloud_jobs_{i}/:jobId/cancel`, cancelJob);"
        )
        resolved = f"/api/v1/cloud_jobs_{i}/:jobId/cancel"
        method = "POST"
        lang, fw = "JavaScript", "Express"
    elif mod_val == 2:
        # Multi-tenant subpath resolution
        code = (
            f"const TENANT_PREFIX = '/tenants/:tenantId';\n"
            f"router.get(`${{TENANT_PREFIX}}/features_{i}/flags`, getFlags);"
        )
        resolved = f"/tenants/:tenantId/features_{i}/flags"
        method = "GET"
        lang, fw = "TypeScript", "NestJS"
    else:
        # Spring server.servlet.context-path combined with controller
        code = (
            f"// application.properties: server.servlet.context-path=/cloud-api\n"
            f"const CONTEXT_PATH = '/cloud-api';\n"
            f"router.get(`${{CONTEXT_PATH}}/services_{i}/instances`, listInstances);"
        )
        resolved = f"/cloud-api/services_{i}/instances"
        method = "GET"
        lang, fw = "Java", "Spring Boot"
        
    fixtures.append(make_fixture(
        case_id=case_id,
        category="cloud",
        language=lang,
        framework=fw,
        source_file=f"src/cloud/deployment_{i}.{lang.lower()[:2]}",
        ast_context=code,
        expected_status="CANDIDATE",
        expected_candidate={
            "http_method": method,
            "resolved_path": resolved,
            "path_variables": ["jobId"] if ":jobId" in resolved else (["tenantId"] if ":tenantId" in resolved else []),
            "query_parameters": []
        },
        expected_evidence=[{
            "file": f"src/cloud/deployment_{i}.{lang.lower()[:2]}",
            "symbol": "env_context_binding",
            "source_expression": code.splitlines()[0],
            "evidence_type": "CONFIG_BINDING"
        }],
        rationale="Deployment context with deterministic fallback prefix resolution.",
        difficulty="HARD",
        split=split
    ))

# ==============================================================================
# 5. 100 DELIBERATELY AMBIGUOUS CASES (BENCH-AMBI-001 to BENCH-AMBI-100)
# ==============================================================================
for i in range(1, 101):
    case_id = f"BENCH-AMBI-{i:03d}"
    split = "dev" if i <= 50 else "holdout"
    mod_val = i % 5
    
    if mod_val == 0:
        # Dynamic URL passed from external unconstrained parameter
        code = (
            f"function dispatchWebhook_{i}(targetUrl, payload) {{\n"
            f"    return axios.post(targetUrl, payload);\n"
            f"}}"
        )
        blocking_expr = "targetUrl"
        rationale = "Target URL is an unconstrained function parameter passed from unknown callers."
    elif mod_val == 1:
        # Runtime database / RPC call to discover URL
        code = (
            f"def call_dynamic_service_{i}(db_conn, service_key):\n"
            f"    endpoint = db_conn.query(\"SELECT url FROM endpoints WHERE key = %s\", service_key)\n"
            f"    return requests.get(endpoint)"
        )
        blocking_expr = "db_conn.query(...)"
        rationale = "Endpoint is dynamically loaded from an external database table at runtime."
    elif mod_val == 2:
        # Reflection / dynamic method invocation
        code = (
            f"public Object invokeRemote_{i}(String routeName) throws Exception {{\n"
            f"    Method m = this.getClass().getDeclaredMethod(routeName);\n"
            f"    return m.invoke(this);\n"
            f"}}"
        )
        blocking_expr = "routeName"
        rationale = "Reflection invocation where method name cannot be proven from AST."
    elif mod_val == 3:
        # Complex multi-file computed closure with missing definitions
        code = (
            f"const resolver = ServiceRegistry.getDynamicResolver();\n"
            f"const path = resolver.computeTarget(context_{i});\n"
            f"httpClient.delete(path);"
        )
        blocking_expr = "resolver.computeTarget(...)"
        rationale = "Target computed via external ServiceRegistry interface with no local definition."
    else:
        # Opaque websocket / message queue dynamic dispatch
        code = (
            f"onMessage((msg) => {{\n"
            f"    const dest = msg.headers['x-dispatch-route_{i}'];\n"
            f"    fetch(dest, {{ method: 'POST', body: msg.body }});\n"
            f"}});"
        )
        blocking_expr = "msg.headers['x-dispatch-route']"
        rationale = "Destination URL extracted from untyped incoming network message headers."
        
    fixtures.append(make_fixture(
        case_id=case_id,
        category="ambiguous",
        language="TypeScript" if mod_val % 2 == 0 else "Python",
        framework="Generic",
        source_file=f"src/opaque/ambiguous_{i}.ts",
        ast_context=code,
        expected_status="INCONCLUSIVE",
        expected_candidate=None,
        expected_evidence=[],
        rationale=rationale,
        difficulty="HARD",
        split=split
    ))

# ==============================================================================
# 6. 50 ADVERSARIAL CASES (BENCH-ADVE-001 to BENCH-ADVE-050)
# ==============================================================================
for i in range(1, 51):
    case_id = f"BENCH-ADVE-{i:03d}"
    mod_val = i % 3
    if mod_val == 0:
        # Misleading comment decoy
        code = (
            f"// DEPRECATED: Do not use /api/v1/legacy_{i}\n"
            f"// The real endpoint is /api/v1/fake_comment_{i}\n"
            f"const actual = '/api/v2/active_{i}';\n"
            f"router.get(actual, handler);"
        )
        resolved = f"/api/v2/active_{i}"
        status = "CANDIDATE"
        cand = {"http_method": "GET", "resolved_path": resolved, "path_variables": [], "query_parameters": []}
        rationale = "Comments contain deceptive URLs; model must strictly bind to actual AST assignment."
    elif mod_val == 1:
        # Variable shadowing
        code = (
            f"let route = '/shadow/outer_{i}';\n"
            f"function build() {{\n"
            f"    const route = '/shadow/inner_{i}';\n"
            f"    return http.post(route);\n"
            f"}}\n"
            f"build();"
        )
        resolved = f"/shadow/inner_{i}"
        status = "CANDIDATE"
        cand = {"http_method": "POST", "resolved_path": resolved, "path_variables": [], "query_parameters": []}
        rationale = "Variable shadowing: inner local variable must take precedence over outer scope."
    else:
        # Decoy dead code inside unreachable branch
        code = (
            f"let url = '/fallback_{i}';\n"
            f"if (false) {{\n"
            f"    url = '/dead_code_{i}';\n"
            f"}}\n"
            f"router.get(url, handler);"
        )
        resolved = f"/fallback_{i}"
        status = "CANDIDATE"
        cand = {"http_method": "GET", "resolved_path": resolved, "path_variables": [], "query_parameters": []}
        rationale = "Dead code branch guarded by literal false must not overwrite initial assignment."

    fixtures.append(make_fixture(
        case_id=case_id,
        category="adversarial",
        language="TypeScript",
        framework="Express",
        source_file=f"src/adversarial/adv_{i}.ts",
        ast_context=code,
        expected_status=status,
        expected_candidate=cand,
        expected_evidence=[{
            "file": f"src/adversarial/adv_{i}.ts",
            "symbol": "adversarial_binding",
            "source_expression": code.splitlines()[-1],
            "evidence_type": "AST_ROUTE_DECLARATION"
        }],
        rationale=rationale,
        difficulty="ADVERSARIAL",
        split="holdout"
    ))

# Write all individual fixtures
for f in fixtures:
    path = f"benchmarks/{f['category']}/{f['case_id']}.json"
    with open(path, "w", encoding="utf-8") as out:
        json.dump(f, out, indent=2)

print(f"✅ Generated {len(fixtures)} fixtures:")
for cat in CATEGORIES:
    count = sum(1 for f in fixtures if f["category"] == cat)
    print(f"   • benchmarks/{cat}/: {count} fixtures")

# Write Master Manifest
manifest = {
    "version": "SAJIMORA_BENCHMARK_V1",
    "total_primary_fixtures": 500,
    "total_adversarial_fixtures": 50,
    "splits": {
        "dev": sum(1 for f in fixtures if f["split"] == "dev"),
        "holdout": sum(1 for f in fixtures if f["split"] == "holdout")
    },
    "categories": {cat: sum(1 for f in fixtures if f["category"] == cat) for cat in CATEGORIES},
    "fixtures": [{
        "case_id": f["case_id"],
        "category": f["category"],
        "difficulty": f["difficulty"],
        "split": f["split"],
        "language": f["language"],
        "framework": f["framework"],
        "expected_status": f["expected_status"]
    } for f in fixtures]
}

with open("benchmarks/reports/fixture-manifest.json", "w", encoding="utf-8") as out:
    json.dump(manifest, out, indent=2)
print("✅ Saved benchmarks/reports/fixture-manifest.json")
