"""
Sajimora Language Assistant Engine — Phase C
Translates plain-English developer instructions into valid Sajimora (.sjm) Controlled Natural Syntax.
Features bounded multi-turn self-correction using native Rowan parser diagnostics.
"""

import os
import re
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from importlib.machinery import SourceFileLoader

# Load profiles
profiles_mod = SourceFileLoader("profiles", "ai-engine/prompts/profiles.py").load_module()
get_profile = profiles_mod.get_profile

# Load feedback engine
feedback_mod = SourceFileLoader("parser_feedback", "ai-engine/language/parser_feedback.py").load_module()
ParserFeedbackEngine = feedback_mod.ParserFeedbackEngine
ValidationResult = feedback_mod.ValidationResult

from llama_cpp import Llama

@dataclass
class AssistantGenerationResult:
    prompt: str
    final_code: str
    is_valid: bool
    attempts: int
    validation: ValidationResult
    latency_ms: float
    history: List[Dict[str, Any]]

class SajimoraLanguageAssistant:
    def __init__(self, model_path: str = "models/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf", max_repairs: int = 2):
        self.model_path = model_path
        self.max_repairs = max_repairs
        self.feedback_engine = ParserFeedbackEngine()
        self.profile = get_profile("sajimora_language_assistant")
        self._llm: Optional[Llama] = None

    def _ensure_llm(self):
        if self._llm is None:
            if not os.path.exists(self.model_path):
                raise FileNotFoundError(f"Model file not found at {self.model_path}")
            self._llm = Llama(
                model_path=self.model_path,
                n_ctx=2048,
                n_threads=os.cpu_count() or 4,
                verbose=False
            )

    def clean_code(self, raw_text: str) -> str:
        """Strips markdown code fences and cleans trailing whitespace."""
        cleaned = raw_text.strip()
        if "```" in cleaned:
            lines = cleaned.splitlines()
            code_lines = []
            in_block = False
            for l in lines:
                if l.strip().startswith("```"):
                    in_block = not in_block
                    continue
                if in_block:
                    code_lines.append(l)
            if code_lines:
                cleaned = "\n".join(code_lines)
        return cleaned.strip() + "\n"

    def generate_sjm(self, user_prompt: str) -> AssistantGenerationResult:
        """Generates valid .sjm code from user prompt with bounded parser repair."""
        self._ensure_llm()
        t0 = time.perf_counter()

        messages = [
            {"role": "system", "content": self.profile.system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        history = []

        # Turn 1: Initial Generation
        out = self._llm.create_chat_completion(
            messages=messages,
            max_tokens=150,
            temperature=0.0
        )
        raw_code = out["choices"][0]["message"]["content"]
        current_code = self.clean_code(raw_code)
        validation = self.feedback_engine.validate_code(current_code)
        history.append({
            "attempt": 1,
            "code": current_code,
            "is_valid": validation.is_valid,
            "errors": validation.error_count
        })

        attempt = 1
        # Bounded Repair Loop (max_repairs iterations)
        while not validation.is_valid and attempt <= self.max_repairs:
            attempt += 1
            feedback = self.feedback_engine.format_diagnostic_feedback(validation)

            # Append assistant response and feedback prompt
            messages.append({"role": "assistant", "content": current_code})
            messages.append({"role": "user", "content": feedback})

            out = self._llm.create_chat_completion(
                messages=messages,
                max_tokens=150,
                temperature=0.0
            )
            raw_code = out["choices"][0]["message"]["content"]
            current_code = self.clean_code(raw_code)
            validation = self.feedback_engine.validate_code(current_code)
            history.append({
                "attempt": attempt,
                "code": current_code,
                "is_valid": validation.is_valid,
                "errors": validation.error_count
            })

        latency_ms = (time.perf_counter() - t0) * 1000

        return AssistantGenerationResult(
            prompt=user_prompt,
            final_code=current_code,
            is_valid=validation.is_valid,
            attempts=attempt,
            validation=validation,
            latency_ms=latency_ms,
            history=history
        )

if __name__ == "__main__":
    assistant = SajimoraLanguageAssistant(model_path="models/qwen2.5-coder-0.5b-instruct-q4_k_m.gguf")
    prompt = "Define schema DeviceMetric version 1 with device_id as Text, cpu_pct as Float, and memory_mb as Int"
    print(f"Testing generation for prompt: '{prompt}'...")
    res = assistant.generate_sjm(prompt)
    print(f"Generated (Attempt {res.attempts}, Valid: {res.is_valid}, Latency: {res.latency_ms:.0f} ms):")
    print(res.final_code)
