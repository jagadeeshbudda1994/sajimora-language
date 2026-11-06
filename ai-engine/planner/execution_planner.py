"""
Deterministic Execution Planner — Phase B
Maps validated CIR v1.0 proposals to ordered, policy-checked execution plans using the Capability Registry.
"""

import uuid
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict
from importlib.machinery import SourceFileLoader
import os
import json

_curr_dir = os.path.dirname(os.path.abspath(__file__))
_ai_engine_dir = os.path.abspath(os.path.join(_curr_dir, ".."))
DEFAULT_MANIFEST_PATH = os.path.join(_ai_engine_dir, "registry", "sajimora_capability_manifest.json")

cir_mod = SourceFileLoader("cir_model", os.path.join(_ai_engine_dir, "candidate-schema", "cir_model.py")).load_module()
CompactIntermediateRepresentation = cir_mod.CompactIntermediateRepresentation

class ExecutionStep(BaseModel):
    model_config = ConfigDict(extra="forbid")
    step_index: int
    capability_id: str
    display_name: str
    subsystem: str
    authority_gate: str
    permission: str
    inputs: Dict[str, Any]
    rollback_supported: bool = True
    description: str

class ExecutionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    schema_version: str = "1.0"
    intent: str
    domain: str
    service: Optional[str] = None
    file: Optional[str] = None
    steps: List[ExecutionStep]
    policy_checks_passed: bool
    requires_human_approval: bool
    final_authority_gate: str
    constraints_enforced: Dict[str, Any]

class ExecutionPlanner:
    def __init__(self, manifest_path: str = DEFAULT_MANIFEST_PATH):
        if not os.path.exists(manifest_path):
            raise FileNotFoundError(f"Capability manifest not found at {manifest_path}")
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        self.capabilities = {c["capability_id"]: c for c in manifest.get("capabilities", [])}

    def plan(self, cir: CompactIntermediateRepresentation) -> ExecutionPlan:
        # 1. Policy & Safety Boundaries
        if cir.constraints.allow_destructive_changes:
            raise PermissionError("Policy Violation: Destructive changes are disabled by default. Explicit approval required.")

        if not cir.execution_scope.workspace_relative:
            raise ValueError("Policy Violation: Operations outside workspace are prohibited.")

        if cir.target.file and (".." in cir.target.file or os.path.isabs(cir.target.file)):
            raise ValueError(f"Security Violation: Path traversal detected in target file '{cir.target.file}'")

        steps: List[ExecutionStep] = []
        intent = cir.intent
        domain = cir.target.domain
        service = cir.target.service
        file_path = cir.target.file or f"services/{domain}.sjm"

        # 2. Deterministic Mapping by Intent
        if intent == "evaluate_contract_evolution":
            # Step 1: Input file to Salsa
            steps.append(self._create_step(1, "salsa.source_input", {"path": file_path, "text": "<SOURCE_LOADER>"}))
            # Step 2: Lower CST to HIR
            steps.append(self._create_step(2, "salsa.lower_hir", {"path": file_path}))
            # Step 3: Check envelope integrity
            steps.append(self._create_step(3, "contract.envelope_integrity", {}))
            # Step 4: Deterministic VerdictAuthority evaluation
            steps.append(self._create_step(4, "contract.evaluate_evolution", {"baseline": ".sajimora/contract.lock"}))
            final_gate = "VerdictAuthority"

        elif intent == "modify_existing_service":
            # Step 1: Lossless Rowan CST parsing
            steps.append(self._create_step(1, "rowan.parse_cst", {"file": file_path}))
            # Step 2: Salsa HIR lowering
            steps.append(self._create_step(2, "salsa.lower_hir", {"path": file_path}))
            # Step 3: Check breaking change invariants
            steps.append(self._create_step(3, "contract.evaluate_evolution", {"baseline": ".sajimora/contract.lock"}))
            # Step 4: Compiler check & wire validation
            steps.append(self._create_step(4, "cli.check", {"file": file_path, "json": True}))
            final_gate = "VerdictAuthority"

        elif intent == "create_new_service":
            # Step 1: Parse proposed CST
            steps.append(self._create_step(1, "rowan.parse_cst", {"file": file_path}))
            # Step 2: HIR symbol resolution
            steps.append(self._create_step(2, "salsa.lower_hir", {"path": file_path}))
            # Step 3: Check wire contract and types
            steps.append(self._create_step(3, "cli.check", {"file": file_path, "json": True}))
            # Step 4: Generate baseline lockfile
            steps.append(self._create_step(4, "cli.lock", {"file": file_path}))
            final_gate = "VerdictAuthority"

        elif intent == "expand_intent_annotation":
            # Step 1: Extract intent slots
            steps.append(self._create_step(1, "ai.slot_tagger", {"file": file_path}))
            # Step 2: TruthGate grounding verification
            steps.append(self._create_step(2, "ai.truth_gate", {"evidence_required": cir.evidence_requirements}))
            # Step 3: In-place rewrite
            steps.append(self._create_step(3, "ai.expand_engine", {"file": file_path}))
            final_gate = "TruthGate"

        elif intent == "build_native_binary":
            # Step 1: Pre-build check
            steps.append(self._create_step(1, "cli.check", {"file": file_path, "json": True}))
            # Step 2: Cranelift native compilation
            steps.append(self._create_step(2, "cli.build_native", {"file": file_path, "output": f"bin/{domain}.exe"}))
            final_gate = "CompilerTypeChecker"

        elif intent == "run_verification_checks":
            # Step 1: Full CLI check
            steps.append(self._create_step(1, "cli.check", {"file": file_path, "json": True}))
            # Step 2: Contract evolution check
            steps.append(self._create_step(2, "contract.evaluate_evolution", {"baseline": ".sajimora/contract.lock"}))
            final_gate = "VerdictAuthority"

        else:
            # Default structured verification flow
            steps.append(self._create_step(1, "rowan.parse_cst", {"file": file_path}))
            steps.append(self._create_step(2, "salsa.lower_hir", {"path": file_path}))
            steps.append(self._create_step(3, "cli.check", {"file": file_path, "json": True}))
            final_gate = "VerdictAuthority"

        return ExecutionPlan(
            intent=intent,
            domain=domain,
            service=service,
            file=file_path,
            steps=steps,
            policy_checks_passed=True,
            requires_human_approval=False,
            final_authority_gate=final_gate,
            constraints_enforced=cir.constraints.model_dump()
        )

    def _create_step(self, index: int, capability_id: str, inputs: Dict[str, Any]) -> ExecutionStep:
        cap = self.capabilities.get(capability_id)
        if not cap:
            raise KeyError(f"Capability '{capability_id}' not found in registered manifest!")

        return ExecutionStep(
            step_index=index,
            capability_id=capability_id,
            display_name=cap["display_name"],
            subsystem=cap["subsystem"],
            authority_gate=cap["authority_gate"],
            permission=cap["permission"],
            inputs=inputs,
            rollback_supported=True,
            description=cap["description"]
        )

if __name__ == "__main__":
    from importlib.machinery import SourceFileLoader
    cir_mod = SourceFileLoader("cir_model", "ai-engine/candidate-schema/cir_model.py").load_module()

    sample_cir = cir_mod.validate_cir({
        "schema_version": "1.0",
        "intent": "modify_existing_service",
        "target": {"domain": "payment_service", "service": "PaymentAPI", "file": "services/payment.sjm"},
        "requirements": ["add_currency_field", "preserve_backward_compatibility", "update_related_tests"],
        "constraints": {
            "preserve_existing_behavior": True,
            "require_tests": True,
            "allow_destructive_changes": False
        },
        "evidence_requirements": ["target_declaration", "dependent_references"],
        "execution_scope": {"allowed_crates": ["sajimora-contract", "sajimora-hir"], "workspace_relative": True},
        "clarification_needed": {"required": False}
    })

    planner = ExecutionPlanner()
    plan = planner.plan(sample_cir)
    print("Generated Deterministic Execution Plan:")
    print(f"Plan ID: {plan.plan_id}")
    print(f"Final Gate: {plan.final_authority_gate}")
    for s in plan.steps:
        print(f"  Step {s.step_index}: [{s.capability_id}] ({s.subsystem}) Gate: {s.authority_gate}")
        print(f"    Inputs: {s.inputs}")
