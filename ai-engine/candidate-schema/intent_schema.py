"""
Intent Interpreter JSON Schema — Dual-Model Architecture v1
Defines structured developer intent emitted by Model A (Qwen 0.5B).
Provides deterministic routing hints for dispatching to simple CLI execution
or handing off to Model B (Qwen 1.5B Round 3) for deep repository reasoning.
"""

INTENT_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {
            "type": "string",
            "description": "Standardized action verb (e.g., check_contract, symbols, lock, export_c, verify_native, graph, check, run_jit, lock_all, parse, serve, build_binary, expand, bench, check_capabilities, lsp, verify_envelope, export_c_lib, define_schema, add_route, define_choices, add_upcast, define_error, connect_database, add_downcast, add_capability, mount_service, connect_mailer, attach_native, set_permission, define_concurrent, read_env, configure_timeout, bind_stream, resolve_dynamic_routes, heal_call_sites, verify_behavior, what_if_simulation)"
        },
        "target_file": {
            "type": "string",
            "description": "Target file or service path"
        },
        "parameters": {
            "type": "object",
            "description": "Extracted key-value parameters and flags"
        },
        "task_category": {
            "type": "string",
            "enum": ["simple_cli", "engineering_reasoning", "clarification_needed"],
            "description": "Routing classification: simple CLI tool vs. deep AST engineering task"
        },
        "requires_engineering_intelligence": {
            "type": "boolean",
            "description": "True if Model B (1.5B) AST dataflow reasoning is required"
        },
        "clarification_prompt": {
            "type": "string",
            "description": "Question to ask user if request is ambiguous"
        }
    },
    "required": ["action"]
}
