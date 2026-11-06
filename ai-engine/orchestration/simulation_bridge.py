"""
Sajimora Simulation Bridge — Phase 0.4
Connects natural-language intent router to native sub-second What-If simulation
and Advisory Endpoint Impact engines.
"""

import os
import sys
import json
import shutil
import subprocess
import time
from typing import Dict, Any, Optional

def find_sajimora_binary() -> Optional[str]:
    """Finds the Sajimora CLI executable, preferring target/debug in workspace."""
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    
    # 1. Workspace build artifacts
    for sub in [os.path.join("target", "debug", "sajimora.exe"),
                os.path.join("target", "release", "sajimora.exe"),
                os.path.join("target", "debug", "sajimora"),
                os.path.join("target", "release", "sajimora")]:
        cand = os.path.join(workspace_root, sub)
        if os.path.isfile(cand):
            return cand

    # 2. PATH resolution
    which_bin = shutil.which("sajimora")
    if which_bin:
        return which_bin

    return None

def find_default_repo(hint_path: Optional[str] = None) -> str:
    """Finds a repository containing .sajimora, falling back to known benchmarks or workspace."""
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    # 1. Check hint path
    if hint_path:
        cand = os.path.abspath(hint_path)
        while cand and cand != os.path.dirname(cand):
            if os.path.isdir(os.path.join(cand, ".sajimora")):
                return cand
            cand = os.path.dirname(cand)

    # 2. Check current working directory
    cwd = os.getcwd()
    if os.path.isdir(os.path.join(cwd, ".sajimora")):
        return cwd

    # 3. Check workspace root
    if os.path.isdir(os.path.join(workspace_root, ".sajimora")):
        return workspace_root

    # 4. Check known benchmark repos (e.g. E:\thingsboard)
    for known in [r"E:\thingsboard", r"C:\thingsboard", "/workspace/thingsboard"]:
        if os.path.isdir(os.path.join(known, ".sajimora")):
            return known

    return cwd

def run_what_if_simulation(params: Dict[str, Any], hint_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Executes in-memory mutation simulation via `sajimora what-if --json`.
    Returns structured results including verdict, breakingConsumersCount, and affectedFiles.
    """
    start_t = time.perf_counter()
    bin_path = find_sajimora_binary()
    if not bin_path:
        return {
            "success": False,
            "error": "Sajimora binary not found. Please build the CLI (cargo build -p sajimora-cli).",
            "latency_ms": 0.0
        }

    repo_dir = params.get("repo") or params.get("repo_root") or find_default_repo(hint_path)

    # Map natural-language parameters to CLI flags
    target_dto = (
        params.get("entity") or
        params.get("target_dto") or
        params.get("type") or
        params.get("target") or
        "User"
    )
    field = params.get("field") or params.get("target_field")
    new_type = params.get("new_type") or params.get("type_to")
    new_name = params.get("new_name") or params.get("rename_to") or params.get("to")
    route = params.get("route") or params.get("endpoint")

    # Determine mutation kind
    mutation = params.get("mutation")
    if not mutation:
        if route:
            mutation = "DELETE_ENDPOINT"
        elif new_type:
            mutation = "CHANGE_TYPE"
        elif new_name:
            mutation = "RENAME_FIELD"
        elif params.get("delete") or params.get("remove"):
            mutation = "REMOVE_FIELD"
        else:
            mutation = "CHANGE_TYPE" if new_type else "RENAME_FIELD"

    cmd = [
        bin_path,
        "what-if",
        "--repo", repo_dir,
        "--mutation", str(mutation).upper(),
        "--json"
    ]

    if target_dto:
        cmd.extend(["--type", str(target_dto)])
    if field:
        cmd.extend(["--field", str(field)])
    if new_type:
        cmd.extend(["--new-type", str(new_type)])
    if new_name:
        cmd.extend(["--new-name", str(new_name)])
    if route:
        cmd.extend(["--route", str(route)])

    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
        dur_ms = (time.perf_counter() - start_t) * 1000.0

        if proc.returncode != 0:
            err_msg = proc.stderr.strip() or proc.stdout.strip()
            return {
                "success": False,
                "error": err_msg or f"what-if exited with status {proc.returncode}",
                "latency_ms": dur_ms,
                "cmd": cmd
            }

        parsed = json.loads(proc.stdout)
        parsed["success"] = True
        parsed["latency_ms"] = dur_ms
        return parsed

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": "what-if simulation timed out after 10s",
            "latency_ms": (time.perf_counter() - start_t) * 1000.0
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "latency_ms": (time.perf_counter() - start_t) * 1000.0
        }

def run_endpoint_impact(params: Dict[str, Any], hint_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Executes advisory endpoint impact mapping via `sajimora endpoint-impact`.
    """
    start_t = time.perf_counter()
    bin_path = find_sajimora_binary()
    if not bin_path:
        return {
            "success": False,
            "error": "Sajimora binary not found.",
            "latency_ms": 0.0
        }

    repo_dir = params.get("repo") or params.get("repo_root") or find_default_repo(hint_path)
    mode = params.get("mode", "workingTreeVsHead")

    cmd = [
        bin_path,
        "endpoint-impact",
        "--repo", repo_dir,
        "--mode", mode
    ]

    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15)
        dur_ms = (time.perf_counter() - start_t) * 1000.0

        report_file = os.path.join(repo_dir, ".sajimora", "endpoint-impact.json")
        if os.path.isfile(report_file):
            with open(report_file, "r", encoding="utf-8") as f:
                report_data = json.load(f)
            report_data["success"] = True
            report_data["latency_ms"] = dur_ms
            return report_data

        return {
            "success": proc.returncode == 0,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "latency_ms": dur_ms
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "latency_ms": (time.perf_counter() - start_t) * 1000.0
        }
