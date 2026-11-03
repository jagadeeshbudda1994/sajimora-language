"""
Intent Interpreter JSON Schema
Extracts structured developer intent with standardized action verbs
"""

INTENT_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {
            "type": "string",
            "description": "Standardized action verb (e.g., check_contract, symbols, lock, export_c, verify_native, graph, check, run_jit, lock_all, parse, serve, build_binary, expand, bench, check_capabilities, lsp, verify_envelope, export_c_lib, define_schema, add_route, define_choices, add_upcast, define_error, connect_database, add_downcast, add_capability, mount_service, connect_mailer, attach_native, set_permission, define_concurrent, read_env, configure_timeout, bind_stream)"
        },
        "target_file": {
            "type": "string"
        },
        "parameters": {
            "type": "object"
        }
    },
    "required": ["action"]
}
