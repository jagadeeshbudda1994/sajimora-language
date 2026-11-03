"""
Compact Intermediate Representation (CIR) Schema
Aligned with Salsa incremental query engine and Red Rowan CST interfaces in Sajimora
"""

CIR_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {
            "type": "string",
            "description": "High-level architectural action"
        },
        "domain": {
            "type": "string",
            "description": "Functional domain of the application or service"
        },
        "requirements": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Required capabilities, entities, and features"
        },
        "language": {
            "type": "string",
            "enum": ["sajimora"]
        },
        "execution": {
            "type": "object",
            "properties": {
                "orchestrator": {
                    "type": "string",
                    "enum": ["salsa"]
                },
                "salsa_query": {
                    "type": "string",
                    "description": "Incremental Salsa query"
                },
                "source_engine": {
                    "type": "string",
                    "enum": ["red_rowan"]
                },
                "cst_target_node": {
                    "type": "string",
                    "description": "Rowan CST SyntaxKind node"
                },
                "tests_required": {
                    "type": "boolean"
                },
                "authority_gate": {
                    "type": "string",
                    "enum": ["VerdictAuthority", "TruthGate"]
                }
            },
            "required": ["orchestrator", "salsa_query", "source_engine", "cst_target_node", "authority_gate"]
        }
    },
    "required": ["intent", "domain", "requirements", "language", "execution"]
}
