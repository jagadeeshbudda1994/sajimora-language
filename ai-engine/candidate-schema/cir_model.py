"""
Compact Intermediate Representation (CIR) v1.0 — Pydantic Validation Engine
Strict validation of logical intent proposals before deterministic compiler execution.
"""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field, ConfigDict

IntentType = Literal[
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
    "configure_service_runtime"
]

class TargetScope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    domain: str = Field(..., description="Functional domain (e.g., payment_service, telemetry)")
    service: Optional[str] = Field(None, description="Specific service name")
    file: Optional[str] = Field(None, description="Relative workspace file path")

class ExecutionConstraints(BaseModel):
    model_config = ConfigDict(extra="forbid")
    preserve_existing_behavior: bool = Field(True, description="Enforce non-breaking invariants")
    require_tests: bool = Field(True, description="Require unit/integration tests")
    allow_destructive_changes: bool = Field(False, description="Disallow silent deletion of endpoints/fields")
    strict_zero_breakage: bool = Field(True, description="Zero tolerance for unhandled breaking schema evolution")

class ExecutionScope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    allowed_crates: List[str] = Field(default_factory=list, description="Target crates allowed in operation")
    workspace_relative: bool = Field(True, description="Workspace path traversal protection")

class ClarificationState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    required: bool = Field(False, description="Whether human clarification is required")
    question: Optional[str] = Field(None, description="Clarification prompt for user")

class CompactIntermediateRepresentation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1.0"] = "1.0"
    intent: IntentType = Field(..., description="High-level logical intent")
    target: TargetScope = Field(..., description="Target domain, service, or file")
    requirements: List[str] = Field(..., min_length=1, description="Concrete requirement tokens")
    constraints: ExecutionConstraints = Field(..., description="Safety and verification boundaries")
    evidence_requirements: List[str] = Field(default_factory=list, description="Required evidence anchors")
    execution_scope: ExecutionScope = Field(default_factory=ExecutionScope, description="Restricted execution boundaries")
    clarification_needed: ClarificationState = Field(default_factory=ClarificationState, description="Interactive clarification state")

def validate_cir(data: dict) -> CompactIntermediateRepresentation:
    """Validates raw dictionary into type-safe CIR instance, raising on violation."""
    return CompactIntermediateRepresentation.model_validate(data)
