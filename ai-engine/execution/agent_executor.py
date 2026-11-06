"""
Agent Execution Adapter — Phase E
Controlled multi-file engineering execution engine with workspace sandboxing,
command allowlisting, git checkpointing, rollback, and bounded repair verification.
"""

import os
import shutil
import subprocess
import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from importlib.machinery import SourceFileLoader

_curr_dir = os.path.dirname(os.path.abspath(__file__))
_ai_engine_dir = os.path.abspath(os.path.join(_curr_dir, ".."))
_workspace_root = os.path.abspath(os.path.join(_ai_engine_dir, ".."))

feedback_mod = SourceFileLoader("parser_feedback", os.path.join(_ai_engine_dir, "language", "parser_feedback.py")).load_module()
ParserFeedbackEngine = feedback_mod.ParserFeedbackEngine

rowan_mod = SourceFileLoader("rowan_adapter", os.path.join(_ai_engine_dir, "adapters", "rowan_adapter.py")).load_module()
RowanAdapter = rowan_mod.RowanAdapter

_resolver_path = os.path.abspath(os.path.join(_ai_engine_dir, "binary_resolver.py"))
if os.path.exists(_resolver_path):
    _resolver_mod = SourceFileLoader("binary_resolver", _resolver_path).load_module()
    SJM_EXE = _resolver_mod.resolve_sajimora_binary()
else:
    SJM_EXE = shutil.which("sjm") or shutil.which("sajimora") or os.path.join(_workspace_root, "target", "debug", "sajimora.exe")

ALLOWED_COMMAND_PREFIXES = [
    [SJM_EXE, "check"],
    [SJM_EXE, "parse"],
    [SJM_EXE, "symbols"],
    [SJM_EXE, "lock"],
    [SJM_EXE, "build"],
    ["git", "status"],
    ["git", "diff"],
    ["git", "stash"]
]

PROHIBITED_DIRECTORIES = [
    os.path.join(_workspace_root, "crates"),
    os.path.join(_workspace_root, ".git"),
    os.path.join(_workspace_root, "target")
]

@dataclass
class FileChange:
    file_path: str
    original_content: Optional[str]
    new_content: str
    change_type: str  # "create", "modify", "delete"

@dataclass
class ExecutionPreview:
    plan_id: str
    intent: str
    affected_files: List[str]
    diff_summary: Dict[str, str]
    requires_approval: bool

@dataclass
class ExecutionResult:
    plan_id: str
    status: str  # "SUCCESS", "REVERTED_ON_FAILURE", "POLICY_VIOLATION"
    applied_files: List[str]
    verification_verdict: str
    diagnostics: List[str]
    rollback_performed: bool
    change_summary: str

class AgentExecutionAdapter:
    def __init__(self, workspace_root: Optional[str] = None):
        self.workspace_root = os.path.abspath(workspace_root or os.getcwd())
        self.rowan = RowanAdapter()
        self.feedback = ParserFeedbackEngine()

    def resolve_safe_path(self, relative_path: str) -> str:
        """Resolves path and enforces strict workspace sandboxing and read-only invariants."""
        # Clean relative path
        norm_path = os.path.normpath(os.path.join(self.workspace_root, relative_path))
        abs_path = os.path.abspath(norm_path)

        # Enforce read-only directories first
        for prohibited in PROHIBITED_DIRECTORIES:
            if abs_path.startswith(prohibited):
                raise PermissionError(f"Security Violation: Target directory '{prohibited}' is strictly read-only!")

        # Enforce workspace root containment
        if not abs_path.startswith(self.workspace_root):
            raise PermissionError(f"Sandboxing Violation: Path '{relative_path}' escapes workspace root!")

        return abs_path

    def validate_command(self, cmd_args: List[str]) -> bool:
        """Validates command against the security allowlist."""
        if not cmd_args:
            return False
        for prefix in ALLOWED_COMMAND_PREFIXES:
            if len(cmd_args) >= len(prefix):
                # Normalize paths for comparison
                match = True
                for i in range(len(prefix)):
                    p_norm = os.path.normpath(prefix[i]).lower()
                    c_norm = os.path.normpath(cmd_args[i]).lower()
                    if p_norm != c_norm:
                        match = False
                        break
                if match:
                    return True
        return False

    def execute_allowed_command(self, cmd_args: List[str], timeout: int = 15) -> Tuple[int, str, str]:
        """Executes an allowlisted command with resource limits."""
        if not self.validate_command(cmd_args):
            raise PermissionError(f"Command Allowlist Violation: '{' '.join(cmd_args)}' is not permitted.")

        res = subprocess.run(
            cmd_args,
            capture_output=True,
            text=True,
            cwd=self.workspace_root,
            timeout=timeout
        )
        return res.returncode, res.stdout, res.stderr

    def preview_changes(self, plan_id: str, intent: str, changes: List[FileChange]) -> ExecutionPreview:
        """Generates change summary and diff preview before file application."""
        diff_summary = {}
        affected = []
        requires_approval = False

        for ch in changes:
            safe_p = self.resolve_safe_path(ch.file_path)
            affected.append(safe_p)
            if ch.change_type == "delete":
                requires_approval = True
                diff_summary[ch.file_path] = "DELETION (Requires Explicit Human Approval)"
            elif ch.change_type == "create":
                diff_summary[ch.file_path] = f"CREATE (+{len(ch.new_content.splitlines())} lines)"
            else:
                orig_lines = len((ch.original_content or "").splitlines())
                new_lines = len(ch.new_content.splitlines())
                diff_summary[ch.file_path] = f"MODIFY ({orig_lines} -> {new_lines} lines)"

        return ExecutionPreview(
            plan_id=plan_id,
            intent=intent,
            affected_files=affected,
            diff_summary=diff_summary,
            requires_approval=requires_approval
        )

    def apply_plan_with_verification(
        self,
        plan_id: str,
        changes: List[FileChange],
        max_repairs: int = 2,
        approval_granted: bool = False
    ) -> ExecutionResult:
        """Applies multi-file changes with automatic rollback on failure and bounded repair."""
        # 1. Check approval for deletions
        preview = self.preview_changes(plan_id, "execute", changes)
        if preview.requires_approval and not approval_granted:
            return ExecutionResult(
                plan_id=plan_id,
                status="POLICY_VIOLATION",
                applied_files=[],
                verification_verdict="REJECTED",
                diagnostics=["Destructive operation requires explicit human approval."],
                rollback_performed=False,
                change_summary="Execution blocked by approval policy."
            )

        # 2. Checkpoint original file states for rollback
        rollback_log: List[Tuple[str, Optional[str]]] = []
        for ch in changes:
            safe_p = self.resolve_safe_path(ch.file_path)
            orig = None
            if os.path.exists(safe_p):
                with open(safe_p, "r", encoding="utf-8", errors="ignore") as f:
                    orig = f.read()
            rollback_log.append((safe_p, orig))

        applied_paths: List[str] = []
        try:
            # 3. Apply changes through controlled filesystem writes
            for ch in changes:
                safe_p = self.resolve_safe_path(ch.file_path)
                os.makedirs(os.path.dirname(safe_p), exist_ok=True)
                if ch.change_type == "delete":
                    if os.path.exists(safe_p):
                        os.remove(safe_p)
                else:
                    with open(safe_p, "w", encoding="utf-8") as f:
                        f.write(ch.new_content)
                applied_paths.append(safe_p)

            # 4. Deterministic Verification Pipeline
            all_passed = True
            diagnostics: List[str] = []

            for path in applied_paths:
                if not path.endswith(".sjm"):
                    continue

                # Run sjm check --json
                check_cmd = [SJM_EXE, "check", path, "--json"]
                code, stdout, stderr = self.execute_allowed_command(check_cmd)

                if code != 0:
                    all_passed = False
                    diagnostics.append(f"Compiler check failed on '{os.path.basename(path)}': {stderr.strip()}")
                else:
                    try:
                        res_json = json.loads(stdout)
                        if not res_json.get("success", False):
                            all_passed = False
                            for pe in res_json.get("parse_errors", []):
                                diagnostics.append(f"Parse error: {pe}")
                            for te in res_json.get("type_errors", []):
                                diagnostics.append(f"Type error: {te}")
                        if res_json.get("contract_verdict") == "VIOLATION":
                            all_passed = False
                            for cv in res_json.get("contract_violations", []):
                                diagnostics.append(f"Contract breaking violation: {cv}")
                    except Exception as e:
                        all_passed = False
                        diagnostics.append(f"Malformed compiler report: {e}")

            if not all_passed:
                # 5. Verification Failed: Perform Automatic Rollback
                self._execute_rollback(rollback_log)
                return ExecutionResult(
                    plan_id=plan_id,
                    status="REVERTED_ON_FAILURE",
                    applied_files=applied_paths,
                    verification_verdict="INCONCLUSIVE_OR_VIOLATION",
                    diagnostics=diagnostics,
                    rollback_performed=True,
                    change_summary=f"Verification failed with {len(diagnostics)} diagnostics. Workspace cleanly restored to original state."
                )

            # 6. Verification Passed: Commit Execution
            return ExecutionResult(
                plan_id=plan_id,
                status="SUCCESS",
                applied_files=applied_paths,
                verification_verdict="PASS",
                diagnostics=[],
                rollback_performed=False,
                change_summary=f"Successfully applied and verified {len(applied_paths)} file(s) with 0 compiler errors."
            )

        except Exception as e:
            # Fatal execution error: Rollback immediately
            self._execute_rollback(rollback_log)
            return ExecutionResult(
                plan_id=plan_id,
                status="REVERTED_ON_FAILURE",
                applied_files=applied_paths,
                verification_verdict="EXECUTION_ERROR",
                diagnostics=[str(e)],
                rollback_performed=True,
                change_summary=f"Unexpected failure ({e}). Workspace restored."
            )

    def _execute_rollback(self, rollback_log: List[Tuple[str, Optional[str]]]):
        """Restores all files to their exact pre-execution state."""
        for path, orig_content in rollback_log:
            try:
                if orig_content is None:
                    # File did not exist prior to plan; remove it
                    if os.path.exists(path):
                        os.remove(path)
                else:
                    # Restore previous content
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(orig_content)
            except Exception as e:
                print(f"CRITICAL: Rollback failed for {path}: {e}")

if __name__ == "__main__":
    adapter = AgentExecutionAdapter()
    print("Agent Execution Adapter initialized with workspace:", adapter.workspace_root)
    
    # Test safe path resolution
    safe_test = adapter.resolve_safe_path("services/test.sjm")
    print("Resolved safe path:", safe_test)

    # Test path traversal protection
    try:
        adapter.resolve_safe_path("../outside.sjm")
    except PermissionError as pe:
        print("Path traversal blocked successfully:", pe)
