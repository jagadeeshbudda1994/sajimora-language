"""
Phase D Comprehensive Adapter Test Suite
Tests Salsa Incremental Query Memoization and Rowan Syntax-Aware AST Transformations.
"""

import os
import unittest
from importlib.machinery import SourceFileLoader

salsa_mod = SourceFileLoader("salsa_adapter", "ai-engine/adapters/salsa_adapter.py").load_module()
SalsaAdapter = salsa_mod.SalsaAdapter

rowan_mod = SourceFileLoader("rowan_adapter", "ai-engine/adapters/rowan_adapter.py").load_module()
RowanAdapter = rowan_mod.RowanAdapter

class TestPhaseDAdapters(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.salsa = SalsaAdapter()
        cls.rowan = RowanAdapter()
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        candidate_demo = os.path.join(repo_root, "examples", "intent_demo.sjm")
        cls.demo_path = candidate_demo if os.path.exists(candidate_demo) else r"E:\sajimora-lang\examples\intent_demo.sjm"

    # -------------------------------------------------------------------------
    # 1. Salsa Incremental Semantic Adapter Tests
    # -------------------------------------------------------------------------
    def test_salsa_symbol_query(self):
        res = self.salsa.query_symbols(self.demo_path)
        self.assertIn("User", res.symbol_table.schemas)
        self.assertIn("Role", res.symbol_table.choices)
        self.assertIn("UserService", res.symbol_table.services)

    def test_salsa_memoization_cache_hit(self):
        # Query 1
        res1 = self.salsa.query_symbols(self.demo_path)
        # Query 2 (identical file)
        res2 = self.salsa.query_symbols(self.demo_path)
        self.assertTrue(res2.from_cache, "Subsequent query on identical content must hit Salsa cache")
        self.assertEqual(res1.content_hash, res2.content_hash)
        stats = self.salsa.get_cache_stats()
        self.assertGreater(stats["cache_hits"], 0)

    def test_salsa_cache_invalidation_on_change(self):
        source_v1 = "define schema Sensor version 1:\n    id is Text\n"
        source_v2 = "define schema Sensor version 2:\n    id is Text\n    rate is Int\n"
        
        # Query v1
        res_v1 = self.salsa.query_symbols("virtual_sensor.sjm", source_text=source_v1)
        self.assertFalse(res_v1.from_cache)
        self.assertEqual(res_v1.symbol_table.schemas["Sensor"].version, 1)

        # Query v2 (changed content)
        res_v2 = self.salsa.query_symbols("virtual_sensor.sjm", source_text=source_v2)
        self.assertFalse(res_v2.from_cache, "Modified content must trigger recomputation")
        self.assertEqual(res_v2.symbol_table.schemas["Sensor"].version, 2)

    def test_salsa_manual_invalidation(self):
        self.salsa.query_symbols(self.demo_path)
        self.salsa.invalidate(self.demo_path)
        stats = self.salsa.get_cache_stats()
        self.assertNotIn(self.demo_path, self.salsa._memoized_cache)

    # -------------------------------------------------------------------------
    # 2. Rowan Syntax-Aware Transformation Tests
    # -------------------------------------------------------------------------
    def test_rowan_add_field_preserves_trivia(self):
        source = (
            "# Top Comment\n"
            "define schema Account version 1:\n"
            "    id is UUID\n"
        )
        updated = self.rowan.add_field_to_schema(source, "Account", "balance", "Float", default_val="0.0")
        self.assertIn("# Top Comment", updated, "Comments must be preserved")
        self.assertIn("balance is Float, default 0.0", updated)
        val = self.rowan.parse_and_validate(updated)
        self.assertTrue(val.is_valid, f"Modified source must parse with 0 errors: {val.raw_stderr}")

    def test_rowan_add_choices_variant(self):
        source = (
            "define choices for Status:\n"
            "    Pending, Active\n"
        )
        updated = self.rowan.add_choices_variant(source, "Status", "Archived")
        self.assertIn("Pending, Active, Archived", updated)
        val = self.rowan.parse_and_validate(updated)
        self.assertTrue(val.is_valid)

    def test_rowan_add_route_to_service(self):
        source = (
            "define error ApiError:\n"
            "    NotFound(message is Text) with status 404\n\n"
            "define service Gateway using database as db (read):\n"
            "    to get_index from GET \"/\" -> returns Text or ApiError:\n"
            "        return found\n"
        )
        updated = self.rowan.add_route_to_service(source, "Gateway", "POST", "/api/v1/telemetry", "Text", "ApiError")
        self.assertIn('POST "/api/v1/telemetry"', updated)
        val = self.rowan.parse_and_validate(updated)
        self.assertTrue(val.is_valid, f"Service with added route must parse: {val.raw_stderr}")

    def test_rowan_missing_schema_raises_error(self):
        source = "define schema Valid version 1:\n    id is Int\n"
        with self.assertRaises(ValueError):
            self.rowan.add_field_to_schema(source, "NonExistentSchema", "field", "Text")

if __name__ == "__main__":
    unittest.main()
