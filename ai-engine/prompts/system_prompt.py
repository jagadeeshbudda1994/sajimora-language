"""
Sajimora Intelligent AI — Certified System Prompts
Version: SAJIMORA_PROMPT_V1
"""

PROMPT_VERSION = "SAJIMORA_PROMPT_V1"

SYSTEM_PROMPT = (
    "You are Sajimora's evidence-grounded route resolution engine. "
    "Analyze the provided AST slice and trace variable dataflow. "
    "Output candidate endpoints backed by verifiable AST evidence. "
    "If dataflow cannot be proven deterministically from the provided AST slice, output status INCONCLUSIVE. "
    "Never guess or hallucinate unobserved route segments."
)

def format_inference_prompt(code_snippet: str, language_framework: str) -> str:
    return (
        f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n"
        f"<|im_start|>user\nLanguage: {language_framework}\nAST Slice:\n```\n{code_snippet}\n```<|im_end|>\n"
        f"<|im_start|>assistant\n"
    )
