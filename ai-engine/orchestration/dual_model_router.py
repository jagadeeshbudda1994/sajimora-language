"""
Dual-Model Deterministic Orchestration Router — Phase B, C, D & Phase 0.3
Coordinates sequential, process-isolated execution of Model A (0.5B Intent Interpreter)
and Model B (1.5B Round 3 Engineering Specialist) under the Single-Model Resident Policy.

Incorporates:
- Correction 1: Process-isolated execution guaranteeing 100% native memory reclamation.
- Correction 2: Framework capability awareness (Express, NestJS, Spring Boot, FastAPI, Gin).
- Correction 3: Deterministic Salsa/Rowan capability registry binding.
- Correction 4: Strict ambiguity detection & elimination of silent check_contract fallback.
- Correction 5: Expanded token budget (250 tokens) preventing truncated JSON strings.
- Phase 0.3: Stateful ClarificationSession retaining original prompt and accumulated slots across turns.
"""

import os
import json
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass
from importlib.machinery import SourceFileLoader

_curr_dir = os.path.dirname(os.path.abspath(__file__))
_ai_engine_dir = os.path.abspath(os.path.join(_curr_dir, ".."))

manager_mod = SourceFileLoader("model_manager", os.path.join(_curr_dir, "model_manager.py")).load_module()
SingleModelManager = manager_mod.SingleModelManager
get_process_rss_mb = manager_mod.get_process_rss_mb

ts_mod = SourceFileLoader("treesitter_bridge", os.path.join(_curr_dir, "treesitter_bridge.py")).load_module()
TreeSitterEvidenceBridge = ts_mod.TreeSitterEvidenceBridge
FrameworkSupportStatus = ts_mod.FrameworkSupportStatus

cap_mod = SourceFileLoader("capability_registry", os.path.join(_curr_dir, "capability_registry.py")).load_module()
build_deterministic_cir = cap_mod.build_deterministic_cir
resolve_capability = cap_mod.resolve_capability
ACTION_NORMALIZATION = cap_mod.ACTION_NORMALIZATION

session_mod = SourceFileLoader("clarification_session", os.path.join(_curr_dir, "clarification_session.py")).load_module()
ClarificationSessionStore = session_mod.ClarificationSessionStore
ClarificationSession = session_mod.ClarificationSession

profiles_mod = SourceFileLoader("profiles", os.path.join(_ai_engine_dir, "prompts", "profiles.py")).load_module()
get_profile = profiles_mod.get_profile

intent_schema_mod = SourceFileLoader("intent_schema", os.path.join(_ai_engine_dir, "candidate-schema", "intent_schema.py")).load_module()
INTENT_JSON_SCHEMA = intent_schema_mod.INTENT_JSON_SCHEMA

cand_schema_mod = SourceFileLoader("json_schema", os.path.join(_ai_engine_dir, "candidate-schema", "json_schema.py")).load_module()
CANDIDATE_JSON_SCHEMA = cand_schema_mod.CANDIDATE_JSON_SCHEMA

sim_mod = SourceFileLoader("simulation_bridge", os.path.join(_curr_dir, "simulation_bridge.py")).load_module()
run_what_if_simulation = sim_mod.run_what_if_simulation
run_endpoint_impact = sim_mod.run_endpoint_impact

retriever_mod = SourceFileLoader("retriever", os.path.join(_ai_engine_dir, "retrieval", "retriever.py")).load_module()
GroundedRetriever = retriever_mod.GroundedRetriever

cir_model_mod = SourceFileLoader("cir_model", os.path.join(_ai_engine_dir, "candidate-schema", "cir_model.py")).load_module()
CompactIntermediateRepresentation = cir_model_mod.CompactIntermediateRepresentation

planner_mod = SourceFileLoader("execution_planner", os.path.join(_ai_engine_dir, "planner", "execution_planner.py")).load_module()
ExecutionPlanner = planner_mod.ExecutionPlanner

executor_mod = SourceFileLoader("agent_executor", os.path.join(_ai_engine_dir, "execution", "agent_executor.py")).load_module()
AgentExecutionAdapter = executor_mod.AgentExecutionAdapter
FileChange = executor_mod.FileChange

ENGINEERING_ACTIONS = {
    "resolve_dynamic_routes",
    "heal_call_sites",
    "verify_behavior",
    "what_if_simulation",
    "generate_sjm_schema",
    "expand",
    "complex_refactor",
    "synthesize_invariants",
    "dynamic_url_resolution",
    "expand_intent"
}

@dataclass
class DualModelOrchestrationResult:
    developer_query: str
    structured_intent: Dict[str, Any]
    routed_tier: str  # "simple_cli", "engineering_specialist", "clarification", "unsupported", "what_if_simulation"
    model_a_latency_ms: float
    model_b_latency_ms: float
    worker_a_rss_peak_mb: float
    worker_b_rss_peak_mb: float
    orchestrator_rss_mb: float
    ast_evidence: Optional[Dict[str, Any]] = None
    engineering_output: Optional[Dict[str, Any]] = None
    cir_proposal: Optional[Dict[str, Any]] = None
    execution_plan: Optional[Dict[str, Any]] = None
    execution_status: str = "PENDING_VERIFICATION"
    session_id: Optional[str] = None
    notes: str = ""

class DualModelRouter:
    """
    Orchestrates the two-stage intelligence workflow with process isolation:
    Developer Plain-English -> Worker A (0.5B Intent) -> Router -> Tree-sitter -> Worker B (1.5B Eng) -> Salsa/Rowan CIR.
    """
    def __init__(self, workspace_root: Optional[str] = None):
        self.workspace_root = workspace_root or os.path.abspath(os.path.join(_ai_engine_dir, ".."))
        self.model_manager = SingleModelManager()
        self.ts_bridge = TreeSitterEvidenceBridge(self.workspace_root)
        self.profile_intent = get_profile("intent_interpreter")
        self.profile_engineering = get_profile("repository_intelligence")
        self.session_store = ClarificationSessionStore
        self.retriever = GroundedRetriever()
        self.planner = ExecutionPlanner()
        self.executor = AgentExecutionAdapter(self.workspace_root)

    def process_developer_request(
        self,
        user_prompt: str,
        context_file: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> DualModelOrchestrationResult:
        """
        Executes end-to-end dual-model orchestration with stateful multi-turn session retention.
        Guarantees child process isolation for model inferences.
        """
        # =====================================================================
        # STAGE 0: Multi-Turn Conversation State & Ambiguity Heuristics
        # =====================================================================
        session = ClarificationSessionStore.get_or_create(session_id, initial_prompt=user_prompt)
        session.add_user_turn(user_prompt)

        words = user_prompt.strip().split()
        is_trivial_ambiguous = (
            len(words) <= 2 and words[0].lower() in ["fix", "update", "improve", "help", "do", "clean", "run", "make"]
        )

        # Build composite grounded prompt if this turn is answering a previous question
        if len(session.turns) > 1:
            effective_prompt = session.get_grounded_composite_prompt(user_prompt)
        else:
            effective_prompt = user_prompt

        # Fast-path for extreme ambiguity without context
        if is_trivial_ambiguous and len(session.turns) == 1:
            clarification_q = f"Your request '{user_prompt}' is ambiguous. What specific task, service, or contract would you like to target?"
            session.set_pending_question(clarification_q)
            return DualModelOrchestrationResult(
                developer_query=user_prompt,
                structured_intent={"action": "clarification_needed", "task_category": "clarification_needed"},
                routed_tier="clarification",
                model_a_latency_ms=0.0,
                model_b_latency_ms=0.0,
                worker_a_rss_peak_mb=0.0,
                worker_b_rss_peak_mb=0.0,
                orchestrator_rss_mb=get_process_rss_mb(),
                cir_proposal=None,
                execution_status="AWAITING_CLARIFICATION",
                session_id=session.session_id,
                notes=clarification_q
            )

        # =====================================================================
        # STAGE 1: Model A (0.5B) — Natural Language Intent Interpretation
        # =====================================================================
        repo_root = context_file if (context_file and os.path.isdir(context_file)) else self.workspace_root
        grounded_evidence = self.retriever.retrieve_project_context(effective_prompt, repo_root=repo_root)
        model_a_prompt = effective_prompt
        if grounded_evidence["grounded_project_str"]:
            model_a_prompt = f"{effective_prompt}\n\n{grounded_evidence['grounded_project_str']}"

        intent_messages = [
            {"role": "system", "content": self.profile_intent.system_prompt},
            {"role": "user", "content": model_a_prompt}
        ]

        worker_a_res = self.model_manager.run_isolated_inference(
            role="model_a_intent",
            messages=intent_messages,
            response_format={"type": "json_object", "schema": INTENT_JSON_SCHEMA},
            max_tokens=250,
            temperature=0.0
        )

        lat_a_ms = worker_a_res.get("wall_time_ms", 0.0)
        worker_a_rss = worker_a_res.get("rss_peak_mb", 0.0)
        raw_intent_str = worker_a_res.get("content", "{}")

        try:
            structured_intent = json.loads(raw_intent_str)
        except Exception:
            structured_intent = {"action": "clarification_needed", "raw": raw_intent_str}

        action_raw = str(structured_intent.get("action", "clarification_needed")).lower().strip()
        action = ACTION_NORMALIZATION.get(action_raw, action_raw)
        structured_intent["action"] = action
        target_file = context_file or structured_intent.get("target_file")

        # =====================================================================
        # STAGE 2: Ambiguity & Clarification Gate
        # =====================================================================
        is_clarification = (
            structured_intent.get("task_category") == "clarification_needed" or
            action == "clarification_needed" or
            action == "clarify"
        )
        if is_clarification:
            clarification_q = structured_intent.get("clarification_prompt") or f"Could you please clarify your request regarding '{user_prompt}'?"
            session.set_pending_question(clarification_q)
            session.merge_slots(structured_intent.get("parameters", {}))
            return DualModelOrchestrationResult(
                developer_query=user_prompt,
                structured_intent=structured_intent,
                routed_tier="clarification",
                model_a_latency_ms=lat_a_ms,
                model_b_latency_ms=0.0,
                worker_a_rss_peak_mb=worker_a_rss,
                worker_b_rss_peak_mb=0.0,
                orchestrator_rss_mb=get_process_rss_mb(),
                cir_proposal=None,
                execution_status="AWAITING_CLARIFICATION",
                session_id=session.session_id,
                notes=clarification_q
            )

        # Check for unmapped actions (eliminating silent fallback to check_contract)
        cap = resolve_capability(action, fallback_to_safe_default=False)
        if cap is None:
            clarification_q = f"The requested action '{action_raw}' is not recognized in Sajimora's capability registry. Did you mean to verify contracts, run a simulation, or inspect symbols?"
            session.set_pending_question(clarification_q)
            return DualModelOrchestrationResult(
                developer_query=user_prompt,
                structured_intent=structured_intent,
                routed_tier="clarification",
                model_a_latency_ms=lat_a_ms,
                model_b_latency_ms=0.0,
                worker_a_rss_peak_mb=worker_a_rss,
                worker_b_rss_peak_mb=0.0,
                orchestrator_rss_mb=get_process_rss_mb(),
                cir_proposal=None,
                execution_status="AWAITING_CLARIFICATION",
                session_id=session.session_id,
                notes=clarification_q
            )

        # =====================================================================
        # STAGE 3: Intent Resolved — Merge State & Determine Routing
        # =====================================================================
        session.merge_slots(structured_intent.get("parameters", {}))
        session.mark_resolved(action)

        domain = structured_intent.get("domain", "system")
        cir_proposal = build_deterministic_cir(action, domain=domain, target_file=target_file)

        # Construct and validate Execution Plan via ExecutionPlanner (P1.1)
        execution_plan = None
        if cir_proposal:
            try:
                cir_pydantic = CompactIntermediateRepresentation.model_validate(cir_proposal)
                plan_obj = self.planner.plan(cir_pydantic)
                execution_plan = plan_obj.model_dump()
            except Exception as e:
                execution_plan = {
                    "intent": action,
                    "domain": domain,
                    "file": target_file,
                    "status": "ADVISORY_PLAN_ONLY",
                    "note": str(e)
                }

        # What-If Simulation branch (Sub-second in-memory simulation)
        if action == "what_if_simulation":
            sim_res = run_what_if_simulation(structured_intent.get("parameters", {}), hint_path=target_file)
            if sim_res.get("success"):
                verdict = sim_res.get("verdict", "COMPLETED")
                breaking_cnt = sim_res.get("breakingConsumersCount", 0)
                files = sim_res.get("affectedFiles", [])
                rec = sim_res.get("recommendation", "")
                notes_str = f"Verdict: {verdict}. Breaking consumers: {breaking_cnt}. Affected files: {', '.join(files) if files else 'none'}. {rec}".strip()
                status = "COMPLETED"
            else:
                notes_str = f"What-If simulation prepared: {sim_res.get('error', 'Ready for CLI dispatch')}"
                status = "READY_FOR_WHAT_IF_DISPATCH"

            return DualModelOrchestrationResult(
                developer_query=user_prompt,
                structured_intent=structured_intent,
                routed_tier="what_if_simulation",
                model_a_latency_ms=lat_a_ms,
                model_b_latency_ms=0.0,
                worker_a_rss_peak_mb=worker_a_rss,
                worker_b_rss_peak_mb=0.0,
                orchestrator_rss_mb=get_process_rss_mb(),
                cir_proposal=cir_proposal,
                execution_plan=execution_plan,
                engineering_output=sim_res if sim_res.get("success") else None,
                execution_status=status,
                session_id=session.session_id,
                notes=notes_str
            )

        # Advisory Endpoint Impact branch
        if action == "endpoint_impact":
            impact_res = run_endpoint_impact(structured_intent.get("parameters", {}), hint_path=target_file)
            return DualModelOrchestrationResult(
                developer_query=user_prompt,
                structured_intent=structured_intent,
                routed_tier="endpoint_impact",
                model_a_latency_ms=lat_a_ms,
                model_b_latency_ms=0.0,
                worker_a_rss_peak_mb=worker_a_rss,
                worker_b_rss_peak_mb=0.0,
                orchestrator_rss_mb=get_process_rss_mb(),
                cir_proposal=cir_proposal,
                execution_plan=execution_plan,
                engineering_output=impact_res if impact_res.get("success") else None,
                execution_status="COMPLETED" if impact_res.get("success") else "READY_FOR_CLI_DISPATCH",
                session_id=session.session_id,
                notes=f"Endpoint impact analysis executed in {round(impact_res.get('latency_ms', 0), 2)}ms."
            )

        is_engineering = (
            action in ENGINEERING_ACTIONS or 
            structured_intent.get("requires_engineering_intelligence", False) or
            (target_file is not None and any(target_file.endswith(ext) for ext in [
                ".ts", ".tsx", ".js", ".jsx", ".java", ".py", ".sjm",
                ".go", ".rs", ".php", ".rb", ".cs", ".swift"
            ]))
        )

        # If simple CLI task, we do NOT load Model B
        if not is_engineering:
            return DualModelOrchestrationResult(
                developer_query=user_prompt,
                structured_intent=structured_intent,
                routed_tier="simple_cli",
                model_a_latency_ms=lat_a_ms,
                model_b_latency_ms=0.0,
                worker_a_rss_peak_mb=worker_a_rss,
                worker_b_rss_peak_mb=0.0,
                orchestrator_rss_mb=get_process_rss_mb(),
                cir_proposal=cir_proposal,
                execution_plan=execution_plan,
                execution_status="READY_FOR_CLI_DISPATCH",
                session_id=session.session_id,
                notes="Simple CLI task executed without Model B overhead."
            )

        # =====================================================================
        # STAGE 4: Tree-sitter Deterministic Structural AST Extraction
        # =====================================================================
        ast_evidence = {}
        framework_notes = ""
        if target_file:
            ast_evidence = self.ts_bridge.build_grounded_evidence_slice(target_file)
            framework_notes = ast_evidence.get("advisory_warning") or ""

            # Check framework support status
            if ast_evidence.get("abstention_recommended"):
                return DualModelOrchestrationResult(
                    developer_query=user_prompt,
                    structured_intent=structured_intent,
                    routed_tier="unsupported",
                    model_a_latency_ms=lat_a_ms,
                    model_b_latency_ms=0.0,
                    worker_a_rss_peak_mb=worker_a_rss,
                    worker_b_rss_peak_mb=0.0,
                    orchestrator_rss_mb=get_process_rss_mb(),
                    ast_evidence=ast_evidence,
                    cir_proposal=cir_proposal,
                    execution_plan=execution_plan,
                    execution_status="ABSTAINED_UNSUPPORTED_FRAMEWORK",
                    session_id=session.session_id,
                    notes=framework_notes
                )

        # =====================================================================
        # STAGE 5: Model B (1.5B Round 3) — Engineering Intelligence Worker
        # =====================================================================
        eng_prompt = (
            f"Action: {action}\n"
            f"Target: {target_file}\n"
            f"Developer Query: {user_prompt}\n"
            f"AST Evidence: {json.dumps(ast_evidence, indent=2)}\n"
        )
        if grounded_evidence.get("grounded_project_str"):
            eng_prompt += f"\nWorkspace Evidence:\n{grounded_evidence['grounded_project_str']}\n"
        eng_messages = [
            {"role": "system", "content": self.profile_engineering.system_prompt},
            {"role": "user", "content": eng_prompt}
        ]

        worker_b_res = self.model_manager.run_isolated_inference(
            role="model_b_engineering",
            messages=eng_messages,
            response_format={"type": "json_object", "schema": CANDIDATE_JSON_SCHEMA},
            max_tokens=200,
            temperature=0.0
        )

        lat_b_ms = worker_b_res.get("wall_time_ms", 0.0)
        worker_b_rss = worker_b_res.get("rss_peak_mb", 0.0)
        raw_eng_str = worker_b_res.get("content", "{}")

        try:
            engineering_output = json.loads(raw_eng_str)
        except Exception:
            engineering_output = {"status": "INCONCLUSIVE", "raw": raw_eng_str}

        return DualModelOrchestrationResult(
            developer_query=user_prompt,
            structured_intent=structured_intent,
            routed_tier="engineering_specialist",
            model_a_latency_ms=lat_a_ms,
            model_b_latency_ms=lat_b_ms,
            worker_a_rss_peak_mb=worker_a_rss,
            worker_b_rss_peak_mb=worker_b_rss,
            orchestrator_rss_mb=get_process_rss_mb(),
            ast_evidence=ast_evidence,
            engineering_output=engineering_output,
            cir_proposal=cir_proposal,
            execution_plan=execution_plan,
            execution_status="COMPLETED",
            session_id=session.session_id,
            notes=framework_notes
        )
