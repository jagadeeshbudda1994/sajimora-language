"""
Phase B Comprehensive Pipeline Integration Test Suite
Validates Source Indexing, Retrieval, CIR Pydantic Model, and Execution Planner.
"""

import os
import sys
import unittest
from importlib.machinery import SourceFileLoader

# Dynamically load Phase B modules
indexer_mod = SourceFileLoader("source_indexer", "ai-engine/retrieval/source_indexer.py").load_module()
SourceIndexer = indexer_mod.SourceIndexer

retriever_mod = SourceFileLoader("retriever", "ai-engine/retrieval/retriever.py").load_module()
GroundedRetriever = retriever_mod.GroundedRetriever

cir_mod = SourceFileLoader("cir_model", "ai-engine/candidate-schema/cir_model.py").load_module()
CompactIntermediateRepresentation = cir_mod.CompactIntermediateRepresentation
validate_cir = cir_mod.validate_cir

planner_mod = SourceFileLoader("execution_planner", "ai-engine/planner/execution_planner.py").load_module()
ExecutionPlanner = planner_mod.ExecutionPlanner

class TestPhaseBPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.indexer = SourceIndexer()
        cls.retriever = GroundedRetriever()
        cls.planner = ExecutionPlanner()

    # -------------------------------------------------------------------------
    # 1. Source Indexing & Database Tests
    # -------------------------------------------------------------------------
    def test_database_existence_and_size(self):
        db_path = "ai-engine/retrieval/source_index.db"
        self.assertTrue(os.path.exists(db_path), "Database file must exist")
        size_kb = os.path.getsize(db_path) / 1024
        self.assertLess(size_kb, 500, f"Database must be compact (< 500 KB), got {size_kb:.1f} KB")

    def test_capability_search(self):
        salsa_caps = self.indexer.search_capabilities("salsa")
        self.assertGreaterEqual(len(salsa_caps), 1, "Must find at least one Salsa capability")
        self.assertEqual(salsa_caps[0]["subsystem"], "salsa_hir")

        verdict_caps = self.indexer.search_capabilities("VerdictAuthority")
        self.assertGreaterEqual(len(verdict_caps), 1, "Must find VerdictAuthority capability")
        self.assertEqual(verdict_caps[0]["authority_gate"], "VerdictAuthority")

    def test_symbol_search(self):
        syms = self.indexer.search_symbols("VerdictAuthority")
        self.assertGreaterEqual(len(syms), 1, "Must locate VerdictAuthority symbol in sajimora-contract")
        self.assertEqual(syms[0]["crate"], "sajimora-contract")

    # -------------------------------------------------------------------------
    # 2. Source-Grounded Retrieval Tests
    # -------------------------------------------------------------------------
    def test_grounded_retrieval(self):
        res = self.retriever.retrieve_context_for_intent("evaluate_contract_evolution", "payment_service")
        self.assertIn("GROUNDED SAJIMORA COMPILER INTERFACES", res["grounded_context_str"])
        self.assertIn("contract.evaluate_evolution", res["grounded_context_str"])
        self.assertIn("VerdictAuthority", res["grounded_context_str"])
        self.assertLessEqual(res["retrieved_count"], 4, "Context must remain bounded to max items")

    # -------------------------------------------------------------------------
    # 3. CIR Pydantic Model Validation Tests
    # -------------------------------------------------------------------------
    def test_valid_cir_proposal(self):
        valid_payload = {
            "schema_version": "1.0",
            "intent": "modify_existing_service",
            "target": {"domain": "payment_service", "service": "PaymentAPI", "file": "services/payment.sjm"},
            "requirements": ["add_currency_field", "preserve_backward_compatibility"],
            "constraints": {
                "preserve_existing_behavior": True,
                "require_tests": True,
                "allow_destructive_changes": False,
                "strict_zero_breakage": True
            },
            "evidence_requirements": ["target_declaration"],
            "execution_scope": {"allowed_crates": ["sajimora-contract"], "workspace_relative": True},
            "clarification_needed": {"required": False}
        }
        cir = validate_cir(valid_payload)
        self.assertEqual(cir.intent, "modify_existing_service")
        self.assertEqual(cir.target.domain, "payment_service")

    def test_invalid_cir_intent_rejected(self):
        invalid_payload = {
            "schema_version": "1.0",
            "intent": "arbitrary_untrusted_action",
            "target": {"domain": "payment_service"},
            "requirements": ["req1"],
            "constraints": {"preserve_existing_behavior": True, "require_tests": True, "allow_destructive_changes": False}
        }
        with self.assertRaises(Exception):
            validate_cir(invalid_payload)

    def test_invalid_cir_extra_fields_rejected(self):
        payload_with_extra = {
            "schema_version": "1.0",
            "intent": "define_data_schema",
            "target": {"domain": "user_service"},
            "requirements": ["create_schema"],
            "constraints": {"preserve_existing_behavior": True, "require_tests": True, "allow_destructive_changes": False},
            "unauthorized_field": "exploit"
        }
        with self.assertRaises(Exception):
            validate_cir(payload_with_extra)

    # -------------------------------------------------------------------------
    # 4. Deterministic Execution Planner Tests
    # -------------------------------------------------------------------------
    def test_plan_evaluate_evolution(self):
        cir = validate_cir({
            "schema_version": "1.0",
            "intent": "evaluate_contract_evolution",
            "target": {"domain": "telemetry"},
            "requirements": ["schema_compatibility"],
            "constraints": {"preserve_existing_behavior": True, "require_tests": True, "allow_destructive_changes": False},
            "execution_scope": {"workspace_relative": True},
            "clarification_needed": {"required": False}
        })
        plan = self.planner.plan(cir)
        self.assertTrue(plan.policy_checks_passed)
        self.assertEqual(plan.final_authority_gate, "VerdictAuthority")
        self.assertEqual(len(plan.steps), 4)
        cap_ids = [s.capability_id for s in plan.steps]
        self.assertEqual(cap_ids, [
            "salsa.source_input",
            "salsa.lower_hir",
            "contract.envelope_integrity",
            "contract.evaluate_evolution"
        ])

    def test_plan_intent_expansion(self):
        cir = validate_cir({
            "schema_version": "1.0",
            "intent": "expand_intent_annotation",
            "target": {"domain": "auth", "file": "services/auth.sjm"},
            "requirements": ["expand_inline_prompt"],
            "constraints": {"preserve_existing_behavior": True, "require_tests": True, "allow_destructive_changes": False},
            "execution_scope": {"workspace_relative": True},
            "clarification_needed": {"required": False}
        })
        plan = self.planner.plan(cir)
        self.assertEqual(plan.final_authority_gate, "TruthGate")
        cap_ids = [s.capability_id for s in plan.steps]
        self.assertEqual(cap_ids, ["ai.slot_tagger", "ai.truth_gate", "ai.expand_engine"])

    def test_policy_path_traversal_rejected(self):
        cir = validate_cir({
            "schema_version": "1.0",
            "intent": "modify_existing_service",
            "target": {"domain": "malicious", "file": "../outside/secret.sjm"},
            "requirements": ["steal_secret"],
            "constraints": {"preserve_existing_behavior": True, "require_tests": True, "allow_destructive_changes": False},
            "execution_scope": {"workspace_relative": True},
            "clarification_needed": {"required": False}
        })
        with self.assertRaises(ValueError) as ctx:
            self.planner.plan(cir)
        self.assertIn("Security Violation: Path traversal", str(ctx.exception))

    def test_policy_destructive_changes_rejected(self):
        cir = validate_cir({
            "schema_version": "1.0",
            "intent": "modify_existing_service",
            "target": {"domain": "payment"},
            "requirements": ["drop_all_tables"],
            "constraints": {"preserve_existing_behavior": False, "require_tests": False, "allow_destructive_changes": True},
            "execution_scope": {"workspace_relative": True},
            "clarification_needed": {"required": False}
        })
        with self.assertRaises(PermissionError) as ctx:
            self.planner.plan(cir)
        self.assertIn("Destructive changes are disabled by default", str(ctx.exception))

if __name__ == "__main__":
    unittest.main()
