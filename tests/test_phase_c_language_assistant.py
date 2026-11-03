"""
Phase C Comprehensive Test Suite — Language Assistant & Parser Feedback
Tests native sjm.exe parse validation, diagnostic extraction, and self-correction loop.
"""

import os
import unittest
from importlib.machinery import SourceFileLoader

feedback_mod = SourceFileLoader("parser_feedback", "ai-engine/language/parser_feedback.py").load_module()
ParserFeedbackEngine = feedback_mod.ParserFeedbackEngine
ValidationResult = feedback_mod.ValidationResult
ParseDiagnostic = feedback_mod.ParseDiagnostic

class TestPhaseCLanguageAssistant(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.engine = ParserFeedbackEngine()

    # -------------------------------------------------------------------------
    # 1. Valid Syntax Grammar Acceptance Tests
    # -------------------------------------------------------------------------
    def test_valid_schema_declaration(self):
        code = (
            "define schema UserProfile version 1:\n"
            "    username is Text\n"
            "    karma is Int\n"
            "    verified is Bool, default false\n"
        )
        res = self.engine.validate_code(code)
        self.assertTrue(res.is_valid, f"Valid schema failed parser validation: {res.raw_stderr}")
        self.assertEqual(res.error_count, 0)
        self.assertIn("SourceFile", res.raw_stdout)

    def test_valid_choices_declaration(self):
        code = (
            "define choices for AccountStatus:\n"
            "    Active, Suspended, Pending\n"
        )
        res = self.engine.validate_code(code)
        self.assertTrue(res.is_valid, f"Valid choices failed: {res.raw_stderr}")
        self.assertEqual(res.error_count, 0)
        self.assertIn("ChoicesDecl", res.raw_stdout)

    def test_valid_error_declaration(self):
        code = (
            "define error PaymentError:\n"
            "    InsufficientFunds(message is Text) with status 402\n"
            "    CardExpired(message is Text) with status 400\n"
        )
        res = self.engine.validate_code(code)
        self.assertTrue(res.is_valid, f"Valid error declaration failed: {res.raw_stderr}")
        self.assertEqual(res.error_count, 0)
        self.assertIn("ErrorDecl", res.raw_stdout)

    def test_valid_pure_function(self):
        code = (
            "to calculate_subtotal with price as Float, qty as Int -> returns Float:\n"
            "    return price\n"
        )
        res = self.engine.validate_code(code)
        self.assertTrue(res.is_valid, f"Valid function failed: {res.raw_stderr}")
        self.assertEqual(res.error_count, 0)
        self.assertIn("FunctionDecl", res.raw_stdout)

    def test_valid_intent_statement(self):
        code = '?> get customer by id from "/api/customers/{id}" or fail with 404\n'
        res = self.engine.validate_code(code)
        self.assertTrue(res.is_valid, f"Valid intent failed: {res.raw_stderr}")
        self.assertEqual(res.error_count, 0)
        self.assertIn("IntentStmt", res.raw_stdout)

    # -------------------------------------------------------------------------
    # 2. Invalid Syntax & Diagnostic Extraction Tests
    # -------------------------------------------------------------------------
    def test_invalid_syntax_detection(self):
        # Python/Rust hybrid syntax that is illegal in Sajimora
        bad_code = "fn bad_function(x: int) {\n    return x;\n}\n"
        res = self.engine.validate_code(bad_code)
        self.assertFalse(res.is_valid)
        self.assertGreater(res.error_count, 0)
        self.assertGreater(len(res.diagnostics), 0)
        first_diag = res.diagnostics[0]
        self.assertIn("top-level declaration", first_diag.expected)

    def test_empty_code_rejection(self):
        res = self.engine.validate_code("   \n\t  ")
        self.assertFalse(res.is_valid)
        self.assertEqual(res.error_count, 1)

    # -------------------------------------------------------------------------
    # 3. Diagnostic Feedback Formatting Tests
    # -------------------------------------------------------------------------
    def test_diagnostic_feedback_generation(self):
        bad_code = "schema Device is\n    id: Int\n"
        res = self.engine.validate_code(bad_code)
        feedback = self.engine.format_diagnostic_feedback(res)
        self.assertIn("syntax error(s)", feedback)
        self.assertIn("At character offset", feedback)
        self.assertIn("Sajimora Syntax Rules Reminder", feedback)
        self.assertIn("define schema <Name> version <N>:", feedback)

if __name__ == "__main__":
    unittest.main()
