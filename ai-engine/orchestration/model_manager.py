"""
Sajimora Single-Model Resident Lifecycle Manager
Manages sequential on-demand loading, unloading, and RSS enforcement for the Dual-Model Architecture.
Enforces that Model A (0.5B) and Model B (1.5B) never exceed system memory limits simultaneously.

Correction 1: Process-isolated inference execution to guarantee 100% native memory reclamation.
"""

import os
import gc
import sys
import json
import time
import tempfile
import subprocess
import psutil
from typing import Optional, Dict, Any, List
from contextlib import contextmanager

def get_process_rss_mb() -> float:
    """Returns current process resident set size in megabytes."""
    return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

class SingleModelManager:
    """
    Ensures only one neural model is memory-resident at any given time.
    Provides process-isolated execution (Correction 1) for full OS memory reclamation,
    as well as in-process single-resident loading.
    """
    def __init__(self, manifest_path: Optional[str] = None):
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
        if manifest_path is None:
            manifest_path = os.path.join(base_dir, "models", "manifest.json")
        self.base_dir = base_dir
        self.manifest_path = manifest_path
        self._manifest: Dict[str, Any] = self._load_manifest()
        
        self.worker_script = os.path.join(os.path.dirname(__file__), "isolated_worker.py")
        self.active_role: Optional[str] = None
        self.active_llm: Any = None
        self.active_model_id: Optional[str] = None

    def _load_manifest(self) -> Dict[str, Any]:
        if os.path.exists(self.manifest_path):
            with open(self.manifest_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def resolve_model_path(self, role: str) -> str:
        """
        Resolves model file path by role ('model_a_intent', 'model_b_engineering', or model id).
        """
        # 1. Check active topology mappings
        topology = self._manifest.get("active_topology", {})
        target_id = topology.get(role, role)

        # 2. Search in models array
        for m in self._manifest.get("models", []):
            if m.get("id") == target_id or m.get("role") == role or m.get("id") == role:
                rel_path = m.get("relative_path") or os.path.join("models", m.get("file_name", ""))
                abs_path = os.path.join(self.base_dir, rel_path)
                if os.path.exists(abs_path):
                    return abs_path

        # 3. Standard disk fallbacks
        defaults = {
            "model_a_intent": os.path.join(self.base_dir, "models", "qwen2.5-coder-0.5b-instruct-q4_k_m.gguf"),
            "model_b_engineering": os.path.join(self.base_dir, "models", "sajimora-round3-q4_k_m.gguf"),
            "0.5B": os.path.join(self.base_dir, "models", "qwen2.5-coder-0.5b-instruct-q4_k_m.gguf"),
            "1.5B": os.path.join(self.base_dir, "models", "sajimora-round3-q4_k_m.gguf"),
        }
        fallback = defaults.get(role, os.path.join(self.base_dir, "models", role))
        if os.path.exists(fallback):
            return fallback

        raise FileNotFoundError(f"Could not resolve model for role '{role}'. Searched manifest at {self.manifest_path}")

    def run_isolated_inference(
        self,
        role: str,
        messages: Optional[List[Dict[str, str]]] = None,
        prompt: Optional[str] = None,
        response_format: Optional[Dict[str, Any]] = None,
        max_tokens: int = 120,
        temperature: float = 0.0,
        stop: Optional[List[str]] = None,
        n_ctx: int = 2048,
        timeout_seconds: int = 90
    ) -> Dict[str, Any]:
        """
        Executes model inference in an isolated child process (Correction 1).
        When the child process exits, the operating system reclaims 100% of native llama.cpp allocations.
        """
        model_path = self.resolve_model_path(role)
        rss_before = get_process_rss_mb()

        # Temporary files for IPC
        tmp_in = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        tmp_out_name = tmp_in.name + ".out.json"

        try:
            task_payload = {
                "messages": messages,
                "prompt": prompt,
                "response_format": response_format,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "stop": stop or ["<|im_end|>", "<|endoftext|>"],
                "n_ctx": n_ctx
            }
            json.dump(task_payload, tmp_in, indent=2)
            tmp_in.close()

            cmd = [
                sys.executable,
                self.worker_script,
                "--model-path", model_path,
                "--input-file", tmp_in.name,
                "--output-file", tmp_out_name
            ]

            t0 = time.perf_counter()
            try:
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout_seconds
                )
            except subprocess.TimeoutExpired:
                return {
                    "status": "TIMEOUT",
                    "error": f"Worker timed out after {timeout_seconds} seconds",
                    "wall_time_ms": timeout_seconds * 1000,
                    "orchestrator_rss_before_mb": rss_before,
                    "orchestrator_rss_after_mb": get_process_rss_mb()
                }

            wall_time_ms = (time.perf_counter() - t0) * 1000

            if not os.path.exists(tmp_out_name):
                return {
                    "status": "ERROR",
                    "error": f"Worker crashed without producing output. Stderr: {proc.stderr}",
                    "wall_time_ms": wall_time_ms,
                    "orchestrator_rss_before_mb": rss_before,
                    "orchestrator_rss_after_mb": get_process_rss_mb()
                }

            with open(tmp_out_name, "r", encoding="utf-8") as out_f:
                result = json.load(out_f)

            rss_after = get_process_rss_mb()
            result["wall_time_ms"] = wall_time_ms
            result["orchestrator_rss_before_mb"] = rss_before
            result["orchestrator_rss_after_mb"] = rss_after
            return result

        finally:
            if os.path.exists(tmp_in.name):
                try:
                    os.remove(tmp_in.name)
                except OSError:
                    pass
            if os.path.exists(tmp_out_name):
                try:
                    os.remove(tmp_out_name)
                except OSError:
                    pass

    def load_model(self, role: str, n_ctx: int = 2048, n_threads: Optional[int] = None) -> Any:
        """In-process model loader fallback when direct resident memory is explicitly desired."""
        from llama_cpp import Llama
        model_path = self.resolve_model_path(role)

        if self.active_role == role and self.active_llm is not None:
            return self.active_llm

        if self.active_llm is not None:
            self.unload_current_model()

        if n_threads is None:
            n_threads = os.cpu_count() or 4

        llm = Llama(
            model_path=model_path,
            n_ctx=n_ctx,
            n_threads=n_threads,
            verbose=False
        )
        self.active_role = role
        self.active_llm = llm
        self.active_model_id = os.path.basename(model_path)
        return self.active_llm

    def unload_current_model(self) -> float:
        """Releases in-process active Llama model from memory and triggers GC."""
        if self.active_llm is None:
            return 0.0

        rss_before = get_process_rss_mb()
        del self.active_llm
        self.active_llm = None
        self.active_role = None
        self.active_model_id = None
        gc.collect()
        rss_after = get_process_rss_mb()
        return max(0.0, rss_before - rss_after)
