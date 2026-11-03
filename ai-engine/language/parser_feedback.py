"""
Sajimora Parser Feedback and Diagnostic Engine — Phase C
Integrates with sjm.exe to validate Rowan CST parser acceptance and parse syntax diagnostics.
"""

import os
import subprocess
import tempfile
import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from importlib.machinery import SourceFileLoader

_resolver_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "binary_resolver.py"))
if os.path.exists(_resolver_path):
    _resolver_mod = SourceFileLoader("binary_resolver", _resolver_path).load_module()
    SJM_CLI_PATH = _resolver_mod.resolve_sajimora_binary()
else:
    SJM_CLI_PATH = os.environ.get("SAJIMORA_BIN", r"E:\sajimora-lang\target\release\sjm.exe")

@dataclass
class ParseDiagnostic:
    expected: str
    found: str
    offset: int
    length: int
    raw_message: str

@dataclass
class ValidationResult:
    is_valid: bool
    error_count: int
    diagnostics: List[ParseDiagnostic]
    raw_stdout: str
    raw_stderr: str

class ParserFeedbackEngine:
    def __init__(self, cli_path: str = SJM_CLI_PATH):
        self.cli_path = cli_path
        if not os.path.exists(self.cli_path):
            raise FileNotFoundError(f"sjm.exe binary not found at {self.cli_path}")

    def validate_code(self, sjm_code: str, timeout: int = 10) -> ValidationResult:
        """Validates Sajimora code snippet against native sjm.exe parse."""
        if not sjm_code or not sjm_code.strip():
            return ValidationResult(
                is_valid=False,
                error_count=1,
                diagnostics=[ParseDiagnostic(expected="declaration", found="empty", offset=0, length=0, raw_message="Empty code snippet")],
                raw_stdout="",
                raw_stderr="Code snippet is empty"
            )

        with tempfile.NamedTemporaryFile("w", suffix=".sjm", delete=False, encoding="utf-8") as tmp:
            tmp.write(sjm_code.strip() + "\n")
            tmp_path = tmp.name

        try:
            res = subprocess.run(
                [self.cli_path, "parse", tmp_path],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return self._parse_output(res.stdout, res.stderr)
        except subprocess.TimeoutExpired:
            return ValidationResult(
                is_valid=False,
                error_count=1,
                diagnostics=[],
                raw_stdout="",
                raw_stderr="Parser timed out"
            )
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def _parse_output(self, stdout: str, stderr: str) -> ValidationResult:
        is_ok = ("[OK] Parsed with 0 errors." in stdout) and ("Syntax Error(s) Encountered" not in stderr)
        if is_ok:
            return ValidationResult(
                is_valid=True,
                error_count=0,
                diagnostics=[],
                raw_stdout=stdout,
                raw_stderr=""
            )

        # Parse diagnostics from stderr
        diagnostics: List[ParseDiagnostic] = []
        count_match = re.search(r"===\s*(\d+)\s*Syntax Error\(s\) Encountered\s*===", stderr)
        error_count = int(count_match.group(1)) if count_match else 1

        pattern = r'UnexpectedToken\s*\{\s*expected:\s*"([^"]+)",\s*found:\s*"([^"]+)",\s*span:\s*SourceSpan\s*\{\s*offset:\s*SourceOffset\((\d+)\),\s*length:\s*(\d+)\s*\}\s*\}'
        for m in re.finditer(pattern, stderr):
            diagnostics.append(ParseDiagnostic(
                expected=m.group(1),
                found=m.group(2),
                offset=int(m.group(3)),
                length=int(m.group(4)),
                raw_message=m.group(0)
            ))

        return ValidationResult(
            is_valid=False,
            error_count=max(error_count, len(diagnostics)),
            diagnostics=diagnostics,
            raw_stdout=stdout,
            raw_stderr=stderr
        )

    def format_diagnostic_feedback(self, result: ValidationResult) -> str:
        """Formats diagnostics into actionable repair feedback for the language assistant."""
        if result.is_valid:
            return "Code is valid. Zero errors."

        feedback_lines = [
            f"The generated Sajimora code has {result.error_count} syntax error(s):"
        ]
        for d in result.diagnostics[:3]:  # Top 3 most relevant errors
            feedback_lines.append(f"• At character offset {d.offset}: Expected '{d.expected}', but found '{d.found}'.")

        feedback_lines.append("\nSajimora Syntax Rules Reminder:")
        feedback_lines.append("- Schema: 'define schema <Name> version <N>:\\n    <field> is <Type>[, default <val>]'")
        feedback_lines.append("- Choices: 'define choices for <Name>:\\n    <Variant1>, <Variant2>'")
        feedback_lines.append("- Error: 'define error <Name>:\\n    <Variant>(message is Text) with status <Code>'")
        feedback_lines.append("- Service: 'define service <Name> using database as db (read):\\n    to get <name> from GET \"<route>\" -> returns <Type> or <Error>:\\n        return found'")
        feedback_lines.append("- Pure function: 'to <name> with <arg> as <Type> -> returns <Type>:\\n    return <expr>'")
        feedback_lines.append("- Inline intent: '?> <intent description>'")
        feedback_lines.append("\nPlease output the corrected raw Sajimora code only without markdown formatting.")
        return "\n".join(feedback_lines)

if __name__ == "__main__":
    feedback_engine = ParserFeedbackEngine()

    # Valid snippet test
    valid_code = "define schema User version 1:\n    id is UUID\n    name is Text\n"
    res = feedback_engine.validate_code(valid_code)
    print("Valid test is_valid:", res.is_valid, "error_count:", res.error_count)

    # Invalid snippet test
    invalid_code = "schema User is\n    id: UUID\n"
    res_bad = feedback_engine.validate_code(invalid_code)
    print("Invalid test is_valid:", res_bad.is_valid, "error_count:", res_bad.error_count)
    print("Formatted feedback:\n", feedback_engine.format_diagnostic_feedback(res_bad))
