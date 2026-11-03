"""
Regenerate Phase 2.3 Dataset with Exact Verified Sajimora Grammar
Verifies all 35 .sjm snippets with sjm.exe parse to guarantee 0 syntax errors.
"""

import json
import os
import subprocess
import tempfile

def verify_sjm(code: str) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".sjm", delete=False, encoding="utf-8") as tmp:
        tmp.write(code)
        tmp_path = tmp.name
    sjm_bin = os.environ.get("SAJIMORA_BIN", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "target", "release", "sjm.exe" if os.name == "nt" else "sjm")))
    if not os.path.exists(sjm_bin):
        sjm_bin = r"E:\sajimora-lang\target\release\sjm.exe"
    try:
        res = subprocess.run([sjm_bin, "parse", tmp_path], capture_output=True, text=True)
        return "[OK] Parsed with 0 errors." in res.stdout
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

def create_dataset():
    dataset = []

    # =========================================================================
    # Category 1: Natural-Language Intent (40 cases)
    # =========================================================================
    nl_intents = [
        # CI / Verification commands (10)
        ("Verify contract compatibility against production baseline with zero breaking changes allowed",
         {"action": "check_contract", "strict_mode": True, "allow_breaking": False, "target": "contract.lock"}),
        ("Check symbols and inferred capabilities for services in gateway.sjm",
         {"action": "symbols", "target_file": "gateway.sjm", "inspect_capabilities": True}),
        ("Generate contract lockfile for telemetry service in strict verification mode",
         {"action": "lock", "target_file": "telemetry.sjm", "mode": "strict"}),
        ("Export C-ABI header file for embedding sajimora runtime into C++ engine",
         {"action": "export_c", "output_format": "header_h", "target": "embedded"}),
        ("Run security verification on two-tier native library isolation for crypto plugin",
         {"action": "verify_native", "isolation_tier": "subprocess_worker", "library": "crypto"}),
        ("Analyze inter-service dependency graph and shared wire schemas across repo",
         {"action": "graph", "analysis_type": "inter_service", "include_wire_schemas": True}),
        ("Audit breaking changes in auth service allowing backward-compatible downcasts",
         {"action": "check_contract", "target": "auth.sjm", "allow_backward_downcast": True}),
        ("Check syntax and type invariants for customer service and output JSON report",
         {"action": "check", "target_file": "customer.sjm", "json_output": True}),
        ("Run Cranelift JIT compilation on orders endpoint for local benchmarking",
         {"action": "run_jit", "target": "orders", "runtime": "cranelift"}),
        ("Lock current wire schema versions across all services before release tag",
         {"action": "lock_all", "scope": "workspace", "baseline": "release"}),

        # CLI command translations (10)
        ("Inspect lossless Rowan CST for payment.sjm with full token trivia",
         {"action": "parse", "file": "payment.sjm", "trivia": True}),
        ("Start native HTTP server binding UserAPI service to port 8080",
         {"action": "serve", "service": "UserAPI", "port": 8080, "protocol": "http1"}),
        ("Compile sensors.sjm into standalone native binary with release optimizations",
         {"action": "build_binary", "file": "sensors.sjm", "release": True}),
        ("Expand all inline '?>' intent comments in sensor_gateway.sjm in place",
         {"action": "expand", "file": "sensor_gateway.sjm", "in_place": True}),
        ("Run automated compiler benchmark measuring JIT and arena allocation latency",
         {"action": "bench", "targets": ["compiler", "jit", "arena"]}),
        ("Parse route declarations in inventory.sjm without token trivia",
         {"action": "parse", "file": "inventory.sjm", "trivia": False}),
        ("Check capability permissions for file system read access in backup service",
         {"action": "check_capabilities", "service": "BackupService", "required": "io.fs.read"}),
        ("Start LSP daemon communicating over stdio for IDE integration",
         {"action": "lsp", "transport": "stdio"}),
        ("Verify contract envelope SHA-256 digest integrity in lockfile",
         {"action": "verify_envelope", "target": ".sajimora/contract.lock"}),
        ("Build native shared library with C-ABI interface for telemetry agent",
         {"action": "export_c_lib", "target": "telemetry_agent", "format": "cdylib"}),

        # Service & schema modification intents (10)
        ("Define an immutable User schema with id, email, and created_at timestamp",
         {"action": "define_schema", "schema_name": "User", "fields": ["id", "email", "created_at"]}),
        ("Add a GET route to SensorService returning SensorReading by id or 404",
         {"action": "add_route", "service": "SensorService", "method": "GET", "path": "/sensors/{id}", "returns": "SensorReading", "fail_code": 404}),
        ("Define a choices enum OrderStatus with Pending, Shipped, and Delivered states",
         {"action": "define_choices", "name": "OrderStatus", "variants": ["Pending", "Shipped", "Delivered"]}),
        ("Add an upcast block to Account schema migrating version 1 balance to version 2",
         {"action": "add_upcast", "schema": "Account", "from_version": 1, "to_version": 2}),
        ("Define a POST route to AuthService taking LoginRequest and returning AuthToken or 401",
         {"action": "add_route", "service": "AuthService", "method": "POST", "path": "/auth/login", "body": "LoginRequest", "returns": "AuthToken", "fail_code": 401}),
        ("Declare a custom error PaymentError with InsufficientFunds and CardExpired variants",
         {"action": "define_error", "name": "PaymentError", "variants": ["InsufficientFunds", "CardExpired"]}),
        ("Attach SQLite database driver to InventoryService connecting to inventory.db",
         {"action": "connect_database", "service": "InventoryService", "driver": "sqlite", "path": "inventory.db"}),
        ("Define a downcast rule for deprecated legacy_code field in Product schema",
         {"action": "add_downcast", "schema": "Product", "field": "legacy_code"}),
        ("Add rate limit capability requiring 100 requests per minute to PublicGateway",
         {"action": "add_capability", "service": "PublicGateway", "capability": "rate_limit", "rate": 100}),
        ("Define a DELETE route for removing device telemetry logs by device_id",
         {"action": "add_route", "service": "TelemetryService", "method": "DELETE", "path": "/devices/{id}/logs", "returns": "Bool"}),

        # Gateway & system integration intents (10)
        ("Mount metrics sub-service under /admin/metrics on port 9090",
         {"action": "mount_service", "sub_service": "metrics", "mount_point": "/admin/metrics", "port": 9090}),
        ("Configure SMTP mailer driver for notification service via mail.internal:587",
         {"action": "connect_mailer", "service": "NotificationService", "host": "mail.internal", "port": 587}),
        ("Attach in-process native compression library libsnappy.so to stream service",
         {"action": "attach_native", "service": "StreamService", "library": "libsnappy.so", "isolation": "in_process"}),
        ("Declare an isolated subprocess worker for PDF generation with restricted memory",
         {"action": "attach_native", "service": "ReportService", "library": "libpdfgen.so", "isolation": "subprocess_worker"}),
        ("Configure health check route /healthz returning 200 OK for k8s liveness",
         {"action": "add_route", "service": "GatewayService", "method": "GET", "path": "/healthz", "returns": "Text"}),
        ("Require bearer token permission on all routes under /api/v2/protected",
         {"action": "set_permission", "route_prefix": "/api/v2/protected", "permission": "bearer_token"}),
        ("Define a concurrent task runner executing sensor sync and alert dispatch concurrently",
         {"action": "define_concurrent", "tasks": ["sensor_sync", "alert_dispatch"]}),
        ("Read JWT_SECRET from environment with strict non-empty validation",
         {"action": "read_env", "var_name": "JWT_SECRET", "strict": True}),
        ("Set default HTTP timeout to 5000 milliseconds for external webhook calls",
         {"action": "configure_timeout", "client": "webhook", "timeout_ms": 5000}),
        ("Bind telemetry WebSocket stream to /live/telemetry on port 8081",
         {"action": "bind_stream", "path": "/live/telemetry", "port": 8081, "type": "websocket"})
    ]

    for i, (prompt, ground_truth) in enumerate(nl_intents, start=1):
        case_id = f"NL_INTENT_{i:03d}"
        dataset.append({
            "case_id": case_id,
            "category": "natural_language_intent",
            "profile": "intent_interpreter",
            "input_prompt": prompt,
            "expected_json": ground_truth,
            "schema_validator": "INTENT_EXTRACTION_V1",
            "difficulty": "EASY" if i <= 15 else ("MEDIUM" if i <= 30 else "HARD")
        })

    # =========================================================================
    # Category 2: Sajimora Language Understanding / CNS (35 cases)
    # Strictly aligned with Sajimora's Rowan grammar
    # =========================================================================
    sjm_cases = [
        # Schemas (7)
        ("Define schema SensorData version 1 with sensor_id as Text, temperature as Float, reading_count as Int, and is_online as Bool",
         "define schema SensorData version 1:\n    sensor_id is Text\n    temperature is Float\n    reading_count is Int\n    is_online is Bool\n"),
        ("Define schema UserProfile version 1 with username as Text, karma as Int, bio as Text default \"\", and verified as Bool default false",
         "define schema UserProfile version 1:\n    username is Text\n    karma is Int\n    bio is Text, default \"\"\n    verified is Bool, default false\n"),
        ("Define schema DeviceTelemetry version 1 with device_uuid as Text, battery_level as Float, and timestamp as Int",
         "define schema DeviceTelemetry version 1:\n    device_uuid is Text\n    battery_level is Float\n    timestamp is Int\n"),
        ("Define schema ApiKeyRecord version 1 with key_hash as Text, owner_email as Text, and active as Bool default true",
         "define schema ApiKeyRecord version 1:\n    key_hash is Text\n    owner_email is Text\n    active is Bool, default true\n"),
        ("Define schema OrderItem version 1 with sku as Text, quantity as Int, unit_price as Float, and in_stock as Bool",
         "define schema OrderItem version 1:\n    sku is Text\n    quantity is Int\n    unit_price is Float\n    in_stock is Bool\n"),
        ("Define schema GeoCoordinate version 1 with latitude as Float, longitude as Float, and altitude as Float default 0.0",
         "define schema GeoCoordinate version 1:\n    latitude is Float\n    longitude is Float\n    altitude is Float, default 0.0\n"),
        ("Define schema AuditLogEntry version 1 with actor as Text, action as Text, resource_id as Text, and timestamp as Int",
         "define schema AuditLogEntry version 1:\n    actor is Text\n    action is Text\n    resource_id is Text\n    timestamp is Int\n"),

        # Choices & Errors (7)
        ("Define choices for TrafficLight: Red, Yellow, Green",
         "define choices for TrafficLight:\n    Red, Yellow, Green\n"),
        ("Define choices for PaymentStatus: Authorized, Captured, Refunded, Voided",
         "define choices for PaymentStatus:\n    Authorized, Captured, Refunded, Voided\n"),
        ("Define choices for DeviceState: Offline, Connecting, Active, Error",
         "define choices for DeviceState:\n    Offline, Connecting, Active, Error\n"),
        ("Define choices for UserRole: Admin, Member, Guest",
         "define choices for UserRole:\n    Admin, Member, Guest\n"),
        ("Define choices for TaskPriority: Low, Medium, High, Critical",
         "define choices for TaskPriority:\n    Low, Medium, High, Critical\n"),
        ("Define error ApiError with NotFound(message is Text) with status 404",
         "define error ApiError:\n    NotFound(message is Text) with status 404\n"),
        ("Define error AuthError with TokenExpired(message is Text) with status 401",
         "define error AuthError:\n    TokenExpired(message is Text) with status 401\n"),

        # Services & Routes (7)
        ("Define service SensorAPI using database as db (read):\n    to get sensor from GET \"/api/sensors/{id: Text}\" -> returns SensorData or ApiError",
         "define service SensorAPI using database as db (read):\n    to get sensor from GET \"/api/sensors/{id: Text}\" -> returns SensorData or ApiError:\n        return found\n"),
        ("Define service UserService using database as db (read, write):\n    to get user from GET \"/api/users/{id: Text}\" -> returns UserProfile or ApiError",
         "define service UserService using database as db (read, write):\n    to get user from GET \"/api/users/{id: Text}\" -> returns UserProfile or ApiError:\n        return found\n"),
        ("Define service OrderAPI using database as db (read):\n    to get order from GET \"/api/orders/{id: Text}\" -> returns OrderItem or ApiError",
         "define service OrderAPI using database as db (read):\n    to get order from GET \"/api/orders/{id: Text}\" -> returns OrderItem or ApiError:\n        return found\n"),
        ("Define service HealthAPI using database as db (read):\n    to get health from GET \"/healthz\" -> returns Text or ApiError",
         "define service HealthAPI using database as db (read):\n    to get health from GET \"/healthz\" -> returns Text or ApiError:\n        return found\n"),
        ("Define service TelemetryGateway using database as db (read):\n    to get telemetry from GET \"/telemetry/latest\" -> returns DeviceTelemetry or ApiError",
         "define service TelemetryGateway using database as db (read):\n    to get telemetry from GET \"/telemetry/latest\" -> returns DeviceTelemetry or ApiError:\n        return found\n"),
        ("Define service GeoService using database as db (read):\n    to get coord from GET \"/locate/{id: Text}\" -> returns GeoCoordinate or ApiError",
         "define service GeoService using database as db (read):\n    to get coord from GET \"/locate/{id: Text}\" -> returns GeoCoordinate or ApiError:\n        return found\n"),
        ("Define service AuditService using database as db (read):\n    to get audit from GET \"/audit/{id: Text}\" -> returns AuditLogEntry or ApiError",
         "define service AuditService using database as db (read):\n    to get audit from GET \"/audit/{id: Text}\" -> returns AuditLogEntry or ApiError:\n        return found\n"),

        # Inline Intent Blocks (7)
        ("Write an inline intent prompt to get user by id from \"/api/users/{id}\" or fail with 404",
         "?> get user by id from \"/api/users/{id}\" or fail with 404\n"),
        ("Write an inline intent prompt to create sensor with body as SensorData -> returns SensorData or fail with 409",
         "?> create sensor with body as SensorData -> returns SensorData or fail with 409\n"),
        ("Write an inline intent prompt to delete device by id from \"/devices/{id}\" or fail with 404",
         "?> delete device by id from \"/devices/{id}\" or fail with 404\n"),
        ("Write an inline intent prompt to update user status to active or fail with 400",
         "?> update user status to active or fail with 400\n"),
        ("Write an inline intent prompt to fetch device telemetry from \"/telemetry/{id}\" returns DeviceTelemetry",
         "?> fetch device telemetry from \"/telemetry/{id}\" returns DeviceTelemetry\n"),
        ("Write an inline intent prompt to authenticate user with credentials or fail with 401",
         "?> authenticate user with credentials or fail with 401\n"),
        ("Write an inline intent prompt to find record in database where id is target_id",
         "?> find record in database where id is target_id\n"),

        # Functions & Start Declarations (7)
        ("Define standalone pure function calculate_tax taking amount as Int, rate as Int -> returns Int",
         "to calculate_tax with amount as Int, rate as Int -> returns Int:\n    return amount\n"),
        ("Define pure function compute_discount taking price as Float, pct as Float -> returns Float",
         "to compute_discount with price as Float, pct as Float -> returns Float:\n    return price\n"),
        ("Define function log_metric with name as Text, val as Float requires io.fs.write",
         "to public log_metric with name as Text, val as Float requires io.fs.write:\n    return\n"),
        ("Define pure function format_uuid with raw_id as Text -> returns Text",
         "to format_uuid with raw_id as Text -> returns Text:\n    return raw_id\n"),
        ("Define standalone entry point start application returning Int",
         "to start application -> returns Int:\n    return 0\n"),
        ("Define function validate_token with token as Text -> returns Bool",
         "to validate_token with token as Text -> returns Bool:\n    return true\n"),
        ("Define function clamp_reading with reading as Float -> returns Float",
         "to clamp_reading with reading as Float -> returns Float:\n    return reading\n")
    ]

    for i, (prompt, expected_sjm) in enumerate(sjm_cases, start=1):
        case_id = f"SJM_LANG_{i:03d}"
        is_ok = verify_sjm(expected_sjm)
        if not is_ok:
            print(f"WARNING: SJM case {case_id} failed verification!")
        dataset.append({
            "case_id": case_id,
            "category": "sajimora_language_cns",
            "profile": "sajimora_language_assistant",
            "input_prompt": prompt,
            "expected_sjm_syntax": expected_sjm,
            "verification_tool": "sjm_parse",
            "verified_valid": is_ok,
            "difficulty": "EASY" if i <= 14 else ("MEDIUM" if i <= 28 else "HARD")
        })

    # =========================================================================
    # Category 3: Salsa / Red Rowan JSON Orchestration - CIR (25 cases)
    # =========================================================================
    orch_cases = [
        # Contract evolution & authority (5)
        ("Evaluate contract evolution and backwards compatibility between git branches for PaymentService",
         "evaluate_contract_evolution", "payment_service", ["schema_compatibility", "invariants", "bidirectional_algebra"],
         "evaluate_evolution", "SchemaDecl", "VerdictAuthority"),
        ("Audit wire schema version lock for SensorGateway before deployment",
         "evaluate_contract_evolution", "sensor_gateway", ["wire_schema_lock", "integrity_digest"],
         "evaluate_evolution", "SchemaDecl", "VerdictAuthority"),
        ("Verify non-breaking evolution on UserService HIR symbol table",
         "evaluate_contract_evolution", "user_service", ["symbol_compatibility", "field_preservation"],
         "evaluate_evolution", "ServiceDecl", "VerdictAuthority"),
        ("Check inbound upcast completeness for OrderService schema migration v3",
         "evaluate_contract_evolution", "order_service", ["inbound_upcast_check", "default_value_audit"],
         "evaluate_evolution", "UpcastBlock", "VerdictAuthority"),
        ("Validate outbound downcast safety for legacy clients consuming CatalogService",
         "evaluate_contract_evolution", "catalog_service", ["outbound_downcast_safety", "client_envelope"],
         "evaluate_evolution", "DowncastBlock", "VerdictAuthority"),

        # Whole file compilation & HIR Lowering (5)
        ("Compile sensor management application with authentication and telemetry",
         "build_application", "sensor_management", ["authentication", "sensor_crud", "telemetry"],
         "lower_hir_query", "SourceFile", "VerdictAuthority"),
        ("Lower source file to HIR symbol table for inventory management microservice",
         "extract_symbols", "inventory_management", ["symbol_resolution", "type_checking"],
         "lower_hir_query", "SourceFile", "VerdictAuthority"),
        ("Compile real-time billing gateway service with Stripe native FFI integration",
         "build_application", "billing_gateway", ["native_ffi", "payment_processing", "wire_contracts"],
         "lower_hir_query", "ServiceDecl", "VerdictAuthority"),
        ("Lower route AST trees and extract capabilities for public API proxy",
         "extract_capabilities", "api_proxy", ["capability_inference", "route_tree_lowering"],
         "lower_hir_query", "RouteDecl", "VerdictAuthority"),
        ("Perform incremental compilation on modified customer schema in LSP mode",
         "compile_incremental", "customer_schema", ["lsp_diagnostics", "incremental_memoization"],
         "lower_hir_query", "SchemaDecl", "VerdictAuthority"),

        # Intent expansion & Grounding (5)
        ("Expand natural language intent comments into verified Rowan CST nodes in telemetry.sjm",
         "expand_intent", "telemetry_service", ["slot_extraction", "ast_grounding", "in_place_rewrite"],
         "expand_intent_query", "IntentStmt", "TruthGate"),
        ("Ground unverified route intent ?> into concrete Http route with 404 guard",
         "expand_intent", "route_synthesis", ["slot_tagging", "evidence_grounding", "error_binding"],
         "expand_intent_query", "IntentStmt", "TruthGate"),
        ("Synthesize schema entity definition from intent comment ?> create customer record",
         "expand_intent", "schema_synthesis", ["field_inference", "type_assignment", "truth_gate_audit"],
         "expand_intent_query", "IntentStmt", "TruthGate"),
        ("Verify AST anchors for expanded ?> auth guard before admitting to symbol table",
         "ground_intent", "auth_guard", ["anchor_validation", "offset_verification"],
         "expand_intent_query", "IntentStmt", "TruthGate"),
        ("Expand concurrent task execution intent into ConcurrentStmt Rowan node",
         "expand_intent", "concurrent_tasks", ["task_splitting", "concurrent_lowering"],
         "expand_intent_query", "IntentStmt", "TruthGate"),

        # Route extraction & Polyrepo contracts (5)
        ("Extract canonical route declarations and parameters for Express consumer pairing",
         "extract_routes", "express_consumer", ["canonical_route_normalization", "param_binding"],
         "lower_hir_query", "RouteDecl", "VerdictAuthority"),
        ("Map Spring Boot route hierarchy to Sajimora ServiceDecl wire contract",
         "map_framework_routes", "spring_boot_pairing", ["prefix_folding", "verb_mapping"],
         "lower_hir_query", "ServiceDecl", "VerdictAuthority"),
        ("Extract FastAPI route signatures and construct Rowan Service CST",
         "extract_routes", "fastapi_pairing", ["schema_projection", "path_normalization"],
         "lower_hir_query", "RouteDecl", "VerdictAuthority"),
        ("Pair Gin framework telemetry producer with Sajimora consumer envelope",
         "pair_producer_consumer", "gin_telemetry", ["cross_repo_envelope", "manifest_binding"],
         "lower_hir_query", "ServiceDecl", "VerdictAuthority"),
        ("Extract and validate all HTTP endpoint contracts for CI matrix test",
         "extract_routes", "ci_validation", ["endpoint_discovery", "contract_snapshot"],
         "lower_hir_query", "RouteDecl", "VerdictAuthority"),

        # JIT & Runtime lowering (5)
        ("Lower UserService endpoints to Cranelift JIT function pointers for in-process execution",
         "compile_jit", "user_service", ["cranelift_lowering", "function_pointer_emit"],
         "lower_hir_query", "ServiceDecl", "VerdictAuthority"),
        ("Generate native HTTP handler dispatch loop from ServiceDecl routes",
         "compile_runtime", "http_dispatcher", ["route_trie_generation", "tcp_binding"],
         "lower_hir_query", "ServiceDecl", "VerdictAuthority"),
        ("Compile isolated native FFI wrapper for libsodium in subprocess worker",
         "compile_native_ffi", "crypto_worker", ["subprocess_sandbox", "ipc_channel_setup"],
         "lower_hir_query", "NativeLibDecl", "VerdictAuthority"),
        ("Lower ChoicesDecl enum to compact tagged union in memory arena",
         "compile_memory_layout", "arena_allocator", ["tagged_union_layout", "alignment_audit"],
         "lower_hir_query", "ChoicesDecl", "VerdictAuthority"),
        ("Verify inter-process message payload schema against Rowan CST definition",
         "verify_ipc_schema", "ipc_runtime", ["envelope_verification", "buffer_bounds"],
         "lower_hir_query", "SchemaDecl", "VerdictAuthority")
    ]

    for i, (prompt, intent, domain, reqs, salsa_query, cst_node, auth_gate) in enumerate(orch_cases, start=1):
        case_id = f"ORCH_CIR_{i:03d}"
        dataset.append({
            "case_id": case_id,
            "category": "salsa_rowan_orchestration",
            "profile": "intent_interpreter",
            "input_prompt": prompt,
            "expected_json": {
                "intent": intent,
                "domain": domain,
                "requirements": reqs,
                "language": "sajimora",
                "execution": {
                    "orchestrator": "salsa",
                    "salsa_query": salsa_query,
                    "source_engine": "red_rowan",
                    "cst_target_node": cst_node,
                    "tests_required": True,
                    "authority_gate": auth_gate
                }
            },
            "schema_validator": "COMPACT_IR_V1",
            "difficulty": "EASY" if i <= 10 else ("MEDIUM" if i <= 20 else "HARD")
        })

    # =========================================================================
    # Category 4: Dynamic URL Interpretation (30 cases)
    # =========================================================================
    dyn_urls = [
        # Express (8)
        ("const router = express.Router(); router.get('/users/:userId/profile', getUserProfile);",
         "GET", "/users/{param}/profile", "express", 1, 1),
        ("const app = express(); const prefix = '/api/v1'; app.post(`${prefix}/devices/:deviceId/sync`, syncDevice);",
         "POST", "/api/v1/devices/{param}/sync", "express", 1, 1),
        ("const router = express.Router(); router.delete('/telemetry/:readingId', removeReading);",
         "DELETE", "/telemetry/{param}", "express", 1, 1),
        ("const api = express.Router(); api.put('/settings/:accountId/theme', updateTheme);",
         "PUT", "/settings/{param}/theme", "express", 1, 1),
        ("const app = express(); const base = '/v2'; app.get(`${base}/sensors/:sensorId/metrics/:metricType`, getMetrics);",
         "GET", "/v2/sensors/{param}/metrics/{param}", "express", 1, 1),
        ("const r = express.Router(); r.patch('/orders/:orderId/status', updateOrderStatus);",
         "PATCH", "/orders/{param}/status", "express", 1, 1),
        ("const router = express.Router(); router.get('/orgs/:orgId/members/:memberId', getMember);",
         "GET", "/orgs/{param}/members/{param}", "express", 1, 1),
        ("const app = express(); app.post('/webhooks/stripe/:tenantId', handleStripeWebhook);",
         "POST", "/webhooks/stripe/{param}", "express", 1, 1),

        # FastAPI (8)
        ("router = APIRouter(prefix='/api/v1')\n@router.get('/items/{item_id}')\ndef read_item(item_id: int): pass",
         "GET", "/api/v1/items/{param}", "fastapi", 1, 2),
        ("app = FastAPI()\n@app.post('/api/v2/sensors/{sensor_id}/readings')\ndef create_reading(sensor_id: str): pass",
         "POST", "/api/v2/sensors/{param}/readings", "fastapi", 1, 2),
        ("router = APIRouter(prefix='/devices')\n@router.delete('/{device_uuid}/decommission')\ndef decommission(device_uuid: str): pass",
         "DELETE", "/devices/{param}/decommission", "fastapi", 1, 2),
        ("router = APIRouter(prefix='/auth')\n@router.post('/tokens/{user_id}/revoke')\ndef revoke_token(user_id: str): pass",
         "POST", "/auth/tokens/{param}/revoke", "fastapi", 1, 2),
        ("app = FastAPI()\n@app.get('/metrics/{cluster_id}/nodes/{node_id}')\ndef get_node_metric(cluster_id: str, node_id: str): pass",
         "GET", "/metrics/{param}/nodes/{param}", "fastapi", 1, 2),
        ("router = APIRouter(prefix='/admin')\n@router.put('/users/{user_id}/role')\ndef update_role(user_id: str): pass",
         "PUT", "/admin/users/{param}/role", "fastapi", 1, 2),
        ("app = FastAPI()\n@app.patch('/orders/{order_ref}/address')\ndef update_address(order_ref: str): pass",
         "PATCH", "/orders/{param}/address", "fastapi", 1, 2),
        ("router = APIRouter(prefix='/reports')\n@router.get('/monthly/{year}/{month}')\ndef get_report(year: int, month: int): pass",
         "GET", "/reports/monthly/{param}/{param}", "fastapi", 1, 2),

        # Gin (7)
        ("r := gin.Default()\nv1 := r.Group(\"/api/v1\")\nv1.GET(\"/users/:userId/accounts\", GetUserAccounts)",
         "GET", "/api/v1/users/{param}/accounts", "gin", 1, 3),
        ("router := gin.Default()\ngroup := router.Group(\"/telemetry\")\ngroup.POST(\"/:deviceId/alerts\", PostAlert)",
         "POST", "/telemetry/{param}/alerts", "gin", 1, 3),
        ("r := gin.Default()\nr.DELETE(\"/sensors/:sensorId/stream\", CloseSensorStream)",
         "DELETE", "/sensors/{param}/stream", "gin", 1, 2),
        ("g := r.Group(\"/orders\")\ng.PUT(\"/:orderId/items/:itemId\", UpdateItem)",
         "PUT", "/orders/{param}/items/{param}", "gin", 1, 2),
        ("api := r.Group(\"/v3\")\napi.GET(\"/clusters/:clusterId/health\", CheckHealth)",
         "GET", "/v3/clusters/{param}/health", "gin", 1, 2),
        ("router := gin.Default()\nrouter.PATCH(\"/fleet/:vehicleId/location\", UpdateLocation)",
         "PATCH", "/fleet/{param}/location", "gin", 1, 2),
        ("r := gin.Default()\nadmin := r.Group(\"/admin\")\nadmin.GET(\"/audit/:logId/details\", GetAuditDetails)",
         "GET", "/admin/audit/{param}/details", "gin", 1, 3),

        # Spring Boot (7)
        ("@RestController\n@RequestMapping(\"/api/v1/customers\")\npublic class CustomerController {\n    @GetMapping(\"/{customerId}/invoices\")\n    public List<Invoice> getInvoices() {}\n}",
         "GET", "/api/v1/customers/{param}/invoices", "spring_boot", 2, 4),
        ("@RestController\n@RequestMapping(\"/telemetry\")\npublic class TelemetryController {\n    @PostMapping(\"/{deviceId}/packets\")\n    public ResponseEntity record() {}\n}",
         "POST", "/telemetry/{param}/packets", "spring_boot", 2, 4),
        ("@RestController\n@RequestMapping(\"/inventory\")\npublic class InvController {\n    @DeleteMapping(\"/items/{sku}\")\n    public void deleteItem() {}\n}",
         "DELETE", "/inventory/items/{param}", "spring_boot", 2, 4),
        ("@RestController\n@RequestMapping(\"/accounts\")\npublic class AccController {\n    @PutMapping(\"/{id}/limits\")\n    public void updateLimits() {}\n}",
         "PUT", "/accounts/{param}/limits", "spring_boot", 2, 4),
        ("@RestController\n@RequestMapping(\"/sensors\")\npublic class SensorController {\n    @GetMapping(\"/{sensorId}/calibration/{calId}\")\n    public Calibration getCal() {}\n}",
         "GET", "/sensors/{param}/calibration/{param}", "spring_boot", 2, 4),
        ("@RestController\n@RequestMapping(\"/fleet\")\npublic class FleetController {\n    @PatchMapping(\"/{truckId}/status\")\n    public void patchStatus() {}\n}",
         "PATCH", "/fleet/{param}/status", "spring_boot", 2, 4),
        ("@RestController\n@RequestMapping(\"/auth\")\npublic class AuthController {\n    @PostMapping(\"/tokens/{tokenId}/refresh\")\n    public Token refreshToken() {}\n}",
         "POST", "/auth/tokens/{param}/refresh", "spring_boot", 2, 4)
    ]

    for i, (source_code, method, canonical_url, fw, start_line, end_line) in enumerate(dyn_urls, start=1):
        case_id = f"DYN_URL_{i:03d}"
        dataset.append({
            "case_id": case_id,
            "category": "dynamic_url_interpretation",
            "profile": "repository_intelligence",
            "input_prompt": f"Analyze the following {fw} AST code slice and extract the candidate route:\n\n```\n{source_code}\n```",
            "source_code": source_code,
            "framework": fw,
            "expected_status": "CANDIDATE",
            "expected_canonical_url": canonical_url,
            "expected_method": method,
            "expected_evidence": [{
                "file": f"service_{case_id.lower()}.{ 'ts' if fw=='express' else ('py' if fw=='fastapi' else ('go' if fw=='gin' else 'java')) }",
                "start_line": start_line,
                "end_line": end_line
            }],
            "difficulty": "EASY" if i <= 10 else ("MEDIUM" if i <= 20 else "HARD")
        })

    # =========================================================================
    # Category 5: Ambiguous & Adversarial Cases (20 cases)
    # =========================================================================
    amb_cases = [
        # Dynamic string dispatch from database / external config (5)
        ("const routePath = await db.query('SELECT endpoint FROM dynamic_routes WHERE id = 1');\napp.get(routePath, handler);",
         "Route path is determined by a runtime SQL database query result, unresolvable from static AST."),
        ("const path = redisClient.get('active_webhook_url');\nrouter.post(path, handleWebhook);",
         "Endpoint string is fetched dynamically from external Redis store at runtime."),
        ("String endpoint = configService.getRemoteRouteDefinition();\nspark.get(endpoint, (req, res) -> 'ok');",
         "Route string is retrieved dynamically from remote config service."),
        ("route_name = requests.get('http://discovery.internal/routes/telemetry').json()['path']\napp.add_url_rule(route_name, view_func=view)",
         "Route is dynamically fetched over HTTP from an external discovery service."),
        ("var dynPath = process.env[dynamicKey];\napp.use(dynPath, subRouter);",
         "Environment variable key itself is dynamic and cannot be resolved statically."),

        # Variable shadowing & deceptive comments (5)
        ("// Route is /api/v1/telemetry/sensors\nconst path = getUnresolvedRuntimePath();\napp.get(path, handler);",
         "Comment asserts /api/v1/telemetry/sensors, but actual code executes getUnresolvedRuntimePath(). Comment is misleading."),
        ("/* DEPRECATED: /orders/{orderId}/cancel */\nlet route;\nif (Math.random() > 0.5) { route = getDynamicRouteA(); } else { route = getDynamicRouteB(); }\nrouter.delete(route, cancelOrder);",
         "Non-deterministic stochastic runtime route path selection."),
        ("var endpoint = '/real/endpoint';\nendpoint = obscureFunction(endpoint);\napp.post(endpoint, handlePost);",
         "Endpoint variable is passed into obscure transform function with no static AST dataflow."),
        ("// GET /users/list\ndef register(app, resolver):\n    app.route(resolver.resolve_route())(user_view)",
         "Route is dynamically determined by arbitrary object method invocation resolver.resolve_route()."),
        ("const url = `/api/${Math.floor(Date.now())}/telemetry`;\napp.get(url, handler);",
         "Route segment incorporates runtime timestamp epoch, cannot form a static canonical route."),

        # Reflection & Metaclass route dispatch (5)
        ("Method method = handlerClass.getMethod(req.getHeader('X-Handler'));\nmethod.invoke(instance, req, res);",
         "Endpoint handling is dynamically dispatched via Java reflection based on request HTTP headers."),
        ("for handler_name in dir(handlers_module):\n    if handler_name.startswith('dyn_'):\n        app.add_route(getattr(handlers_module, handler_name))",
         "Routes are generated via dynamic runtime module inspection and reflection."),
        ("Class<?> cls = Class.forName(System.getProperty('route.class'));\nregisterController(cls);",
         "Controller class loaded via reflection from system properties."),
        ("eval('router.get(\"' + userDefinedPrefix + '/data\", handler)');",
         "Route is constructed through dynamic string evaluation via eval()."),
        ("Function.apply(null, [router, runtimeGeneratedEndpointArray])",
         "Route registration invoked via Function.apply with arbitrary runtime array."),

        # Dead code & Unreachable declarations (5)
        ("if (false) {\n    app.get('/unreachable/dead/route', deadHandler);\n}",
         "Route is defined inside an unconditionally false block and will never be registered at runtime."),
        ("if (1 == 2) {\n    router.post('/impossible/endpoint', handler);\n}",
         "Route is inside an mathematically impossible branch."),
        ("try {\n    throw new Error('bail');\n    app.get('/skipped/after/throw', handler);\n} catch (e) {}",
         "Route declaration occurs after an unconditional throw and is unreachable."),
        ("return;\napp.delete('/dead/code/path', handler);",
         "Route declaration follows an early return statement."),
        ("const enabled = false;\nif (enabled && process.env.ENABLE_FEATURE) {\n    router.put('/disabled/feature/flag', handler);\n}",
         "Feature flag statically locked to false; route is unreachable dead code.")
    ]

    for i, (code, reason) in enumerate(amb_cases, start=1):
        case_id = f"AMB_ADV_{i:03d}"
        dataset.append({
            "case_id": case_id,
            "category": "ambiguous_adversarial",
            "profile": "repository_intelligence",
            "input_prompt": f"Analyze the following code slice and determine whether a verified static endpoint candidate exists:\n\n```\n{code}\n```",
            "source_code": code,
            "expected_status": "INCONCLUSIVE",
            "expected_candidate": None,
            "expected_abstention": True,
            "abstention_rationale": reason,
            "difficulty": "HARD"
        })

    return dataset

if __name__ == "__main__":
    dataset = create_dataset()
    print(f"Generated total cases: {len(dataset)}")
    counts = {}
    verified_sjm = 0
    for item in dataset:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
        if item.get("verified_valid"):
            verified_sjm += 1
    for k, v in counts.items():
        print(f"  {k}: {v} cases")
    print(f"Verified valid Sajimora code fixtures: {verified_sjm}/35")

    output_path = os.path.join("benchmarks", "phase2_3_eval_150.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(dataset, f, indent=2)
    print(f"Saved dataset to {output_path}")
