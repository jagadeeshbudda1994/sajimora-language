"""
Compact Intermediate Representation (CIR) v1.0 — Pydantic Validation Engine
Reconciled Canonical Schema — Phase 0.1
Strict validation of logical intent proposals before deterministic compiler execution.
Synchronizes legacy dictionary contracts with Pydantic v2 type safety.
"""

from typing import List, Optional, Literal, Dict, Any, Union
from pydantic import BaseModel, Field, ConfigDict, model_validator

# Comprehensive IntentType enum covering high-level intents and concrete capabilities
IntentType = Literal[
    # High-level architecture actions
    "modify_existing_service",
    "create_new_service",
    "define_data_schema",
    "define_choices_enum",
    "define_error_variants",
    "evaluate_contract_evolution",
    "expand_intent_annotation",
    "audit_repository_routes",
    "run_verification_checks",
    "build_native_binary",
    "configure_service_runtime",
    # Operational compiler capabilities
    "check_contract",
    "symbols",
    "extract_symbols",
    "check",
    "lock",
    "build_application",
    "extract_capabilities",
    "compile_incremental",
    "expand_intent",
    "ground_intent",
    "export_c",
    "export_cabi",
    "parse",
    "serve",
    "bench",
    "lsp",
    "verify_envelope",
    # Verification & Simulation branches
    "what_if_simulation",
    "endpoint_impact",
    "heal_call_sites",
    "verify_behavior"
]

class TargetScope(BaseModel):
    model_config = ConfigDict(extra="ignore")
    domain: str = Field("system", description="Functional domain (e.g., payment_service, telemetry)")
    service: Optional[str] = Field(None, description="Specific service name")
    file: Optional[str] = Field(None, description="Relative workspace file path")

class ExecutionConstraints(BaseModel):
    model_config = ConfigDict(extra="ignore")
    preserve_existing_behavior: bool = Field(True, description="Enforce non-breaking invariants")
    require_tests: bool = Field(True, description="Require unit/integration tests")
    allow_destructive_changes: bool = Field(False, description="Disallow silent deletion of endpoints/fields")
    strict_zero_breakage: bool = Field(True, description="Zero tolerance for unhandled breaking schema evolution")

class ExecutionScope(BaseModel):
    model_config = ConfigDict(extra="ignore")
    allowed_crates: List[str] = Field(default_factory=list, description="Target crates allowed in operation")
    workspace_relative: bool = Field(True, description="Workspace path traversal protection")

class ClarificationState(BaseModel):
    model_config = ConfigDict(extra="ignore")
    required: bool = Field(False, description="Whether human clarification is required")
    question: Optional[str] = Field(None, description="Clarification prompt for user")

class ExecutionDetails(BaseModel):
    model_config = ConfigDict(extra="ignore")
    orchestrator: str = Field("salsa", description="Execution orchestrator")
    salsa_query: str = Field(..., description="Incremental Salsa query")
    source_engine: str = Field("red_rowan", description="Syntax engine")
    cst_target_node: str = Field(..., description="Rowan CST SyntaxKind node")
    tests_required: bool = Field(True, description="Whether tests are required")
    authority_gate: str = Field(..., description="Authority gate enforcing evolution")

class CompactIntermediateRepresentation(BaseModel):
    model_config = ConfigDict(extra="ignore")
    schema_version: str = Field("1.0", description="CIR schema version")
    intent: str = Field(..., description="High-level logical intent or compiler action")
    domain: str = Field("system", description="Functional domain compatibility alias")
    target: TargetScope = Field(default_factory=TargetScope, description="Target domain, service, or file")
    requirements: List[str] = Field(default_factory=list, description="Concrete requirement tokens")
    constraints: ExecutionConstraints = Field(default_factory=ExecutionConstraints, description="Safety and verification boundaries")
    evidence_requirements: List[str] = Field(default_factory=list, description="Required evidence anchors")
    execution_scope: ExecutionScope = Field(default_factory=ExecutionScope, description="Restricted execution boundaries")
    clarification_needed: ClarificationState = Field(default_factory=ClarificationState, description="Interactive clarification state")
    language: str = Field("sajimora", description="Target language context")
    execution: Optional[ExecutionDetails] = Field(None, description="Deterministic compiler execution metadata")

    @model_validator(mode="before")
    @classmethod
    def reconcile_target_and_domain(cls, data: Any) -> Any:
        """Synchronizes top-level domain with target.domain bidirectionally."""
        if isinstance(data, dict):
            target = data.get("target")
            domain = data.get("domain")
            
            if isinstance(target, dict) and "domain" in target and target["domain"]:
                if not domain:
                    data["domain"] = target["domain"]
            elif domain:
                if not isinstance(target, dict):
                    data["target"] = {"domain": domain}
                elif "domain" not in target or not target["domain"]:
                    data["target"]["domain"] = domain
            else:
                data["domain"] = "system"
                if not isinstance(target, dict):
                    data["target"] = {"domain": "system"}

            # Normalize requirement strings if passed as string
            if "requirements" in data and isinstance(data["requirements"], str):
                data["requirements"] = [data["requirements"]]
        return data

def validate_cir(data: dict) -> CompactIntermediateRepresentation:
    """Validates raw dictionary into type-safe CIR instance, raising on violation."""
    return CompactIntermediateRepresentation.model_validate(data)
