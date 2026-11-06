"""
Compact Intermediate Representation (CIR) Schema — Phase 0.1 Reconciled
Aligned with Salsa incremental query engine, Red Rowan CST interfaces,
and Canonical Pydantic v2 CompactIntermediateRepresentation.
"""

import os
from importlib.machinery import SourceFileLoader

# Comprehensive JSON Schema representing the canonical CIR contract
CIR_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "schema_version": {
            "type": "string",
            "default": "1.0"
        },
        "intent": {
            "type": "string",
            "description": "High-level architectural action or operational capability"
        },
        "domain": {
            "type": "string",
            "description": "Functional domain of the application or service"
        },
        "target": {
            "type": "object",
            "properties": {
                "domain": {"type": "string"},
                "service": {"type": ["string", "null"]},
                "file": {"type": ["string", "null"]}
            },
            "required": ["domain"]
        },
        "requirements": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Required capabilities, entities, and features"
        },
        "constraints": {
            "type": "object",
            "properties": {
                "preserve_existing_behavior": {"type": "boolean"},
                "require_tests": {"type": "boolean"},
                "allow_destructive_changes": {"type": "boolean"},
                "strict_zero_breakage": {"type": "boolean"}
            }
        },
        "evidence_requirements": {
            "type": "array",
            "items": {"type": "string"}
        },
        "execution_scope": {
            "type": "object",
            "properties": {
                "allowed_crates": {"type": "array", "items": {"type": "string"}},
                "workspace_relative": {"type": "boolean"}
            }
        },
        "clarification_needed": {
            "type": "object",
            "properties": {
                "required": {"type": "boolean"},
                "question": {"type": ["string", "null"]}
            }
        },
        "language": {
            "type": "string",
            "enum": ["sajimora", "typescript", "java", "system"],
            "default": "sajimora"
        },
        "execution": {
            "type": "object",
            "properties": {
                "orchestrator": {
                    "type": "string",
                    "enum": ["salsa", "cli", "native"]
                },
                "salsa_query": {
                    "type": "string",
                    "description": "Incremental Salsa query or CLI command target"
                },
                "source_engine": {
                    "type": "string",
                    "enum": ["red_rowan", "tree_sitter", "hir"]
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
                    "enum": ["VerdictAuthority", "TruthGate", "CompilerTypeChecker"]
                }
            },
            "required": ["orchestrator", "salsa_query", "source_engine", "cst_target_node", "authority_gate"]
        }
    },
    "required": ["intent", "domain", "requirements", "language", "execution"]
}

def get_pydantic_model():
    """Dynamically loads and returns canonical Pydantic model."""
    curr_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(curr_dir, "cir_model.py")
    mod = SourceFileLoader("cir_model", model_path).load_module()
    return mod.CompactIntermediateRepresentation
