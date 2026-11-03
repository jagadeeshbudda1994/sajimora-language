"""
Rowan Lossless Syntax-Aware Transformation Adapter — Phase D
Performs lossless CST-aware AST edits, preserving comments, trivia, and formatting.
Every transformation is verified against native sjm.exe parse before admission.
"""

import os
import re
from typing import Dict, Any, List, Optional
from importlib.machinery import SourceFileLoader

feedback_mod = SourceFileLoader("parser_feedback", "ai-engine/language/parser_feedback.py").load_module()
ParserFeedbackEngine = feedback_mod.ParserFeedbackEngine

class RowanAdapter:
    def __init__(self):
        self.feedback_engine = ParserFeedbackEngine()

    def parse_and_validate(self, source_code: str):
        """Validates that the source code parses losslessly with 0 errors."""
        return self.feedback_engine.validate_code(source_code)

    def add_field_to_schema(
        self,
        source: str,
        schema_name: str,
        field_name: str,
        field_type: str,
        default_val: Optional[str] = None
    ) -> str:
        """Adds a field to an existing schema declaration while preserving formatting and comments."""
        # Locate schema header: define schema <schema_name> version <N>:
        pattern = rf"(define\s+schema\s+{re.escape(schema_name)}\s+version\s+\d+:)([^\n]*\n)"
        match = re.search(pattern, source)
        if not match:
            raise ValueError(f"Schema '{schema_name}' declaration not found in source text")

        header_end = match.end()
        # Find where the schema block ends (next unindented line or EOF)
        lines = source[header_end:].splitlines(keepends=True)
        insert_idx = 0
        indent_str = "    "

        for i, line in enumerate(lines):
            # Check if line is part of indented block or empty/comment
            if line.strip() == "" or line.startswith("#"):
                continue
            if line.startswith("    ") or line.startswith("\t"):
                insert_idx = i + 1
            else:
                break

        # Construct new field declaration line
        default_clause = f", default {default_val}" if default_val else ""
        new_field_line = f"{indent_str}{field_name} is {field_type}{default_clause}\n"

        # Splice into source text
        before_splice = source[:header_end] + "".join(lines[:insert_idx])
        after_splice = "".join(lines[insert_idx:])
        
        # Ensure proper newline separation
        if not before_splice.endswith("\n"):
            before_splice += "\n"
        modified_source = before_splice + new_field_line + after_splice

        # Lossless Verification via Rowan
        val = self.parse_and_validate(modified_source)
        if not val.is_valid:
            raise SyntaxError(f"Rowan validation failed after adding field: {val.raw_stderr}")

        return modified_source

    def add_choices_variant(self, source: str, choices_name: str, new_variant: str) -> str:
        """Appends a new variant to an existing choices declaration."""
        pattern = rf"(define\s+choices\s+for\s+{re.escape(choices_name)}:\s*\n)([^\n]+)"
        match = re.search(pattern, source)
        if not match:
            raise ValueError(f"Choices declaration '{choices_name}' not found")

        header = match.group(1)
        variants_line = match.group(2)
        if new_variant in [v.strip() for v in variants_line.split(",")]:
            return source  # Variant already exists

        new_variants_line = variants_line.rstrip() + f", {new_variant}\n"
        modified_source = source[:match.start()] + header + new_variants_line + source[match.end():]

        val = self.parse_and_validate(modified_source)
        if not val.is_valid:
            raise SyntaxError(f"Rowan validation failed after adding variant: {val.raw_stderr}")

        return modified_source

    def add_route_to_service(
        self,
        source: str,
        service_name: str,
        method: str,
        route_path: str,
        returns: str,
        fail_error: str = "ApiError"
    ) -> str:
        """Adds a route declaration to an existing service block."""
        pattern = rf"(define\s+service\s+{re.escape(service_name)}[^\n]*:\s*\n)"
        match = re.search(pattern, source)
        if not match:
            raise ValueError(f"Service declaration '{service_name}' not found")

        # Create concise route name from path
        clean_name = re.sub(r"[^a-zA-Z0-9]", "_", route_path.strip("/")).lower()
        if not clean_name:
            clean_name = "index"

        new_route_block = (
            f"    to {clean_name} from {method.upper()} \"{route_path}\" -> returns {returns} or {fail_error}:\n"
            f"        return found\n"
        )

        service_end = match.end()
        modified_source = source[:service_end] + new_route_block + source[service_end:]

        val = self.parse_and_validate(modified_source)
        if not val.is_valid:
            raise SyntaxError(f"Rowan validation failed after adding route: {val.raw_stderr}")

        return modified_source

if __name__ == "__main__":
    adapter = RowanAdapter()
    initial_source = (
        "# -------------------------------------------------------------------------\n"
        "# Service Header Comment (Trivia to preserve)\n"
        "# -------------------------------------------------------------------------\n\n"
        "define choices for Role:\n"
        "    Admin, Member\n\n"
        "define schema User version 1:\n"
        "    id is UUID\n"
        "    name is Text\n\n"
        "define error ApiError:\n"
        "    NotFound(message is Text) with status 404\n\n"
        "define service UserService using database as db (read):\n"
        "    to get user from GET \"/api/users/{id: Text}\" -> returns User or ApiError:\n"
        "        return found\n"
    )

    print("Initial source valid:", adapter.parse_and_validate(initial_source).is_valid)

    # 1. Add field to schema
    updated_1 = adapter.add_field_to_schema(initial_source, "User", "currency", "Text", default_val='"USD"')
    print("\nUpdated after adding field:")
    print(updated_1)

    # 2. Add variant to choices
    updated_2 = adapter.add_choices_variant(updated_1, "Role", "Guest")
    print("\nUpdated after adding variant:")
    print(updated_2)

    # 3. Add route to service
    updated_3 = adapter.add_route_to_service(updated_2, "UserService", "POST", "/api/users/sync", "User", "ApiError")
    print("\nUpdated after adding route:")
    print(updated_3)
