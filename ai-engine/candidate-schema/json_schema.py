"""
Sajimora Intelligent AI — JSON Schema for Constrained Grammar Generation
Workstream B Implementation
"""

CANDIDATE_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["CANDIDATE", "RESOLVED", "INCONCLUSIVE", "UNRESOLVABLE"]
        },
        "candidate": {
            "type": ["object", "null"],
            "properties": {
                "http_method": {"type": "string"},
                "resolved_path": {"type": "string"},
                "path_variables": {"type": "array", "items": {"type": "string"}},
                "query_parameters": {"type": "array", "items": {"type": "string"}}
            },
            "required": ["http_method", "resolved_path"]
        },
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "evidence_type": {"type": "string"}
                },
                "required": ["symbol", "evidence_type"]
            }
        },
        "unresolved_dependencies": {
            "type": "array",
            "items": {"type": "string"}
        }
    },
    "required": ["status"]
}
