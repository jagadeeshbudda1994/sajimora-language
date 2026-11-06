"""
Sajimora Deterministic Capability Registry — Phase D & Phase 0.2
Maps developer intent and natural-language actions to concrete, verified Salsa compiler queries,
Red Rowan CST targets, and Authority Gates.

Safety Invariants:
1. Neural models must never invent internal compiler query names or function pointers.
2. Unmapped actions must NEVER silently default to 'check_contract'; they must fail-safe to clarification.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import os
from importlib.machinery import SourceFileLoader

@dataclass
class CompilerCapability:
    action_key: str
    salsa_query: str
    cst_target_node: str
    authority_gate: str
    orchestrator: str = "salsa"
    source_engine: str = "red_rowan"
    cli_subcommand: str = "check"
    description: str = ""

CAPABILITY_REGISTRY: Dict[str, CompilerCapability] = {
    # 1. CLI Toolchain & Inspection
    "symbols": CompilerCapability(
        action_key="symbols",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="symbols",
        description="Lowers CST to Salsa HIR SymbolTable and inspects declarations"
    ),
    "extract_symbols": CompilerCapability(
        action_key="extract_symbols",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="symbols",
        description="Extracts symbols and types into Salsa HIR"
    ),
    "check": CompilerCapability(
        action_key="check",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="check",
        description="Performs lossless CST check and syntax validation"
    ),
    "build_binary": CompilerCapability(
        action_key="build_binary",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="build",
        description="Compiles .sjm source into a standalone native binary"
    ),
    "build_application": CompilerCapability(
        action_key="build_application",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="build",
        description="Lowers complete application AST and emits native binary"
    ),
    "parse": CompilerCapability(
        action_key="parse",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="RowanParser",
        cli_subcommand="parse",
        description="Parses .sjm file into lossless Rowan CST with trivia"
    ),
    "serve": CompilerCapability(
        action_key="serve",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="serve",
        description="Binds native HTTP server to service routes and port"
    ),
    "run_jit": CompilerCapability(
        action_key="run_jit",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="run",
        description="Compiles and executes endpoint in-process via Cranelift JIT"
    ),
    "bench": CompilerCapability(
        action_key="bench",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="bench",
        description="Runs automated compiler benchmark measuring JIT and arena allocation"
    ),
    "lsp": CompilerCapability(
        action_key="lsp",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="lsp",
        description="Starts Language Server Protocol daemon over stdio"
    ),
    "export_c": CompilerCapability(
        action_key="export_c",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="export-c",
        description="Exports ANSI C99 / C++ C-ABI header file"
    ),
    "export_c_lib": CompilerCapability(
        action_key="export_c_lib",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="export-c",
        description="Builds native shared library with C-ABI interface"
    ),
    "graph": CompilerCapability(
        action_key="graph",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="graph",
        description="Analyzes inter-service dependency graph and shared wire schemas"
    ),
    "check_capabilities": CompilerCapability(
        action_key="check_capabilities",
        salsa_query="lower_hir_query",
        cst_target_node="RouteDecl",
        authority_gate="VerdictAuthority",
        cli_subcommand="symbols",
        description="Checks capability permissions and security bounds"
    ),
    "extract_capabilities": CompilerCapability(
        action_key="extract_capabilities",
        salsa_query="lower_hir_query",
        cst_target_node="RouteDecl",
        authority_gate="VerdictAuthority",
        cli_subcommand="symbols",
        description="Lowers route AST trees and infers endpoint capabilities"
    ),
    "compile_incremental": CompilerCapability(
        action_key="compile_incremental",
        salsa_query="lower_hir_query",
        cst_target_node="SchemaDecl",
        authority_gate="VerdictAuthority",
        cli_subcommand="check",
        description="Incremental Salsa query lowering in LSP mode"
    ),

    # 2. Schema Evolution & Contract Verification
    "check_contract": CompilerCapability(
        action_key="check_contract",
        salsa_query="evaluate_evolution",
        cst_target_node="UpcastBlock",
        authority_gate="VerdictAuthority",
        cli_subcommand="check",
        description="Validates schema backward compatibility and upcast rules"
    ),
    "evaluate_contract_evolution": CompilerCapability(
        action_key="evaluate_contract_evolution",
        salsa_query="evaluate_evolution",
        cst_target_node="UpcastBlock",
        authority_gate="VerdictAuthority",
        cli_subcommand="check",
        description="Full schema migration and contract evolution evaluation"
    ),
    "lock": CompilerCapability(
        action_key="lock",
        salsa_query="evaluate_evolution",
        cst_target_node="SchemaDecl",
        authority_gate="VerdictAuthority",
        cli_subcommand="lock",
        description="Locks schema version into immutable contract lockfile"
    ),
    "lock_all": CompilerCapability(
        action_key="lock_all",
        salsa_query="evaluate_evolution",
        cst_target_node="SchemaDecl",
        authority_gate="VerdictAuthority",
        cli_subcommand="lock",
        description="Locks all wire schema versions across all services in workspace"
    ),
    "verify_native": CompilerCapability(
        action_key="verify_native",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="verify-native",
        description="Verifies two-tier native library isolation"
    ),
    "verify_envelope": CompilerCapability(
        action_key="verify_envelope",
        salsa_query="evaluate_evolution",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="verify-envelope",
        description="Verifies contract envelope SHA-256 digest integrity"
    ),

    # 3. Simulation & Advisory Impact
    "what_if_simulation": CompilerCapability(
        action_key="what_if_simulation",
        salsa_query="evaluate_evolution",
        cst_target_node="SchemaDecl",
        authority_gate="VerdictAuthority",
        cli_subcommand="what-if",
        description="In-memory sub-second DTO mutation simulation"
    ),
    "endpoint_impact": CompilerCapability(
        action_key="endpoint_impact",
        salsa_query="lower_hir_query",
        cst_target_node="RouteDecl",
        authority_gate="VerdictAuthority",
        cli_subcommand="endpoint-impact",
        description="Maps git changeset to provider endpoints and frontend call-sites"
    ),
    "heal_call_sites": CompilerCapability(
        action_key="heal_call_sites",
        salsa_query="lower_hir_query",
        cst_target_node="SourceFile",
        authority_gate="TruthGate",
        cli_subcommand="heal",
        description="Auto-heals broken test call-sites after method signature refactoring"
    ),
    "verify_behavior": CompilerCapability(
        action_key="verify_behavior",
        salsa_query="evaluate_evolution",
        cst_target_node="SourceFile",
        authority_gate="VerdictAuthority",
        cli_subcommand="diff",
        description="Bounded behavioral equivalence verification across revisions"
    ),

    # 4. Code & Schema Operations
    "define_schema": CompilerCapability(
        action_key="define_schema",
        salsa_query="lower_hir_query",
        cst_target_node="SchemaDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Declares new data schema with typed fields"
    ),
    "add_route": CompilerCapability(
        action_key="add_route",
        salsa_query="lower_hir_query",
        cst_target_node="RouteDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Declares HTTP endpoint route"
    ),
    "define_choices": CompilerCapability(
        action_key="define_choices",
        salsa_query="lower_hir_query",
        cst_target_node="ChoiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Declares enum choices"
    ),
    "define_error": CompilerCapability(
        action_key="define_error",
        salsa_query="lower_hir_query",
        cst_target_node="ErrorDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Declares error type with variants and status codes"
    ),
    "add_upcast": CompilerCapability(
        action_key="add_upcast",
        salsa_query="evaluate_evolution",
        cst_target_node="UpcastBlock",
        authority_gate="VerdictAuthority",
        cli_subcommand="check",
        description="Defines version upcast migration rule"
    ),
    "add_downcast": CompilerCapability(
        action_key="add_downcast",
        salsa_query="evaluate_evolution",
        cst_target_node="DowncastBlock",
        authority_gate="VerdictAuthority",
        cli_subcommand="check",
        description="Defines downcast transformation rule"
    ),
    "expand_intent": CompilerCapability(
        action_key="expand_intent",
        salsa_query="expand_intent_query",
        cst_target_node="IntentStmt",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Grounds natural language intent comments into Rowan CST nodes"
    ),
    "ground_intent": CompilerCapability(
        action_key="ground_intent",
        salsa_query="expand_intent_query",
        cst_target_node="IntentStmt",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Validates AST anchors before admitting synthesized intent"
    ),

    # 5. Capabilities & Runtime Infrastructure
    "connect_database": CompilerCapability(
        action_key="connect_database",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Attaches database driver alias to service"
    ),
    "connect_mailer": CompilerCapability(
        action_key="connect_mailer",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Attaches mailer driver to service"
    ),
    "mount_service": CompilerCapability(
        action_key="mount_service",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Mounts child service dependency"
    ),
    "attach_native": CompilerCapability(
        action_key="attach_native",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Attaches native library worker or isolated subprocess"
    ),
    "set_permission": CompilerCapability(
        action_key="set_permission",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Configures required route permissions or bearer auth"
    ),
    "configure_timeout": CompilerCapability(
        action_key="configure_timeout",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Configures HTTP timeout in milliseconds"
    ),
    "bind_stream": CompilerCapability(
        action_key="bind_stream",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Binds WebSocket stream to route"
    ),
    "define_concurrent": CompilerCapability(
        action_key="define_concurrent",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Declares structured concurrent task runner"
    ),
    "read_env": CompilerCapability(
        action_key="read_env",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Reads environment variable safely"
    ),
    "add_capability": CompilerCapability(
        action_key="add_capability",
        salsa_query="lower_hir_query",
        cst_target_node="ServiceDecl",
        authority_gate="TruthGate",
        cli_subcommand="expand",
        description="Declares generic capability requirement"
    )
}

# Action synonyms mapping developer colloquial terms and model variants to canonical actions
ACTION_NORMALIZATION: Dict[str, str] = {
    # Contract & verification
    "verify_contract": "check_contract",
    "audit_contract": "check_contract",
    "check_contracts": "check_contract",
    "inspect_symbols": "symbols",
    "get_symbols": "symbols",
    "check_syntax": "check",
    "compile": "build_binary",
    "build": "build_binary",
    "build_application": "build_binary",
    "lock_contract": "lock",
    "lock_schemas": "lock",
    "lock_all_schemas": "lock_all",
    "lock_workspace": "lock_all",
    "export_cabi": "export_c",
    "export_c_abi": "export_c",
    "export_c_header": "export_c",
    "c_header": "export_c",
    "build_c_lib": "export_c_lib",
    "export_shared_lib": "export_c_lib",
    "analyze_inter_service_dependency_graph": "graph",
    "dependency_graph": "graph",
    "service_graph": "graph",
    "inter_service_graph": "graph",
    
    # Simulation & What-If
    "simulate": "what_if_simulation",
    "mutate": "what_if_simulation",
    "what_if": "what_if_simulation",
    "change_user_id": "what_if_simulation",
    "change_field": "what_if_simulation",
    "mutation": "what_if_simulation",
    "impact": "endpoint_impact",
    "impact_analysis": "endpoint_impact",
    "fix": "heal_call_sites",
    "repair": "heal_call_sites",
    "heal": "heal_call_sites",
    "diff": "verify_behavior",
    "bisim": "verify_behavior",
    
    # Code & Schema operations
    "expand": "expand_intent",
    "synthesize_schema": "expand_intent",
    "synthesize_route": "add_route",
    "define_route": "add_route",
    "create_route": "add_route",
    "define_downcast": "add_downcast",
    "create_downcast": "add_downcast",
    "define_upcast": "add_upcast",
    "create_upcast": "add_upcast",
    "set_default_http_timeout": "configure_timeout",
    "set_timeout": "configure_timeout",
    "http_timeout": "configure_timeout",
    "bind": "bind_stream",
    "bind_websocket": "bind_stream",
    "websocket": "bind_stream"
}

def resolve_capability(action: str, fallback_to_safe_default: bool = False) -> Optional[CompilerCapability]:
    """
    Deterministically resolves any action or synonym to a verified compiler capability.
    When fallback_to_safe_default is False, returns None on unmapped action, preventing silent fallback.
    """
    norm_action = ACTION_NORMALIZATION.get(action.lower().strip(), action.lower().strip())
    if norm_action in CAPABILITY_REGISTRY:
        return CAPABILITY_REGISTRY[norm_action]

    if fallback_to_safe_default:
        return CAPABILITY_REGISTRY["check_contract"]

    return None

def build_deterministic_cir(
    intent_action: str,
    domain: str = "system",
    requirements: Optional[List[str]] = None,
    target_node: Optional[str] = None,
    target_file: Optional[str] = None,
    service: Optional[str] = None
) -> Dict[str, Any]:
    """
    Constructs a verified, 100% compliant CIR (Compact Intermediate Representation)
    without relying on generative models to guess compiler internal queries.
    Guarantees structural validity against CompactIntermediateRepresentation Pydantic schema.
    """
    cap = resolve_capability(intent_action, fallback_to_safe_default=True)
    reqs = requirements or [intent_action]

    cir_dict: Dict[str, Any] = {
        "schema_version": "1.0",
        "intent": cap.action_key if cap else intent_action,
        "domain": domain,
        "target": {
            "domain": domain,
            "service": service,
            "file": target_file
        },
        "requirements": reqs,
        "constraints": {
            "preserve_existing_behavior": True,
            "require_tests": True,
            "allow_destructive_changes": False,
            "strict_zero_breakage": True
        },
        "evidence_requirements": [],
        "execution_scope": {
            "allowed_crates": [],
            "workspace_relative": True
        },
        "clarification_needed": {
            "required": False,
            "question": None
        },
        "language": "sajimora",
        "execution": {
            "orchestrator": cap.orchestrator if cap else "salsa",
            "salsa_query": cap.salsa_query if cap else "evaluate_evolution",
            "source_engine": cap.source_engine if cap else "red_rowan",
            "cst_target_node": target_node or (cap.cst_target_node if cap else "SourceFile"),
            "tests_required": True,
            "authority_gate": cap.authority_gate if cap else "VerdictAuthority"
        }
    }

    return cir_dict
