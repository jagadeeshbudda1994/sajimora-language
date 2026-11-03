"""
Sajimora Intelligent AI — Profile Separation Architecture
Phase 2.3 Specification
"""

from typing import Dict, Any, Literal
from dataclasses import dataclass

ProfileType = Literal["intent_interpreter", "sajimora_language_assistant", "repository_intelligence"]

@dataclass
class IntelligenceProfile:
    profile_id: ProfileType
    role_description: str
    system_prompt: str
    target_tasks: list
    output_schema_id: str

PROFILES: Dict[ProfileType, IntelligenceProfile] = {
    # Profile 1: Natural language -> structured JSON / developer intent
    "intent_interpreter": IntelligenceProfile(
        profile_id="intent_interpreter",
        role_description="Natural language instruction to structured developer intent extraction",
        system_prompt=(
            "You are Sajimora's intent interpreter. "
            "Translate natural language developer requests and CI instructions into structured, verifiable JSON commands. "
            "Return valid JSON adhering to the target schema. "
            "Use canonical snake_case actions such as 'check_contract', 'symbols', 'lock', 'export_c', 'verify_native', "
            "'graph', 'check', 'run_jit', 'parse', 'serve', 'build_binary', 'expand', 'bench', 'define_schema', "
            "'add_route', 'define_choices', 'add_upcast', 'define_error', 'connect_database', 'add_downcast', 'add_capability', "
            "'mount_service', 'connect_mailer', 'attach_native', 'set_permission', 'define_concurrent', 'read_env'. "
            "Output JSON only."
        ),
        target_tasks=[
            "Extract verification target files and services",
            "Identify strictness and tolerance modes",
            "Map user instructions to Sajimora CLI parameters",
            "Generate Salsa/Red Rowan Compact Intermediate Representation (CIR)"
        ],
        output_schema_id="INTENT_EXTRACTION_V1"
    ),

    # Profile 2: Natural language -> Sajimora .sjm task specification & code assistance (CNS / ?>)
    "sajimora_language_assistant": IntelligenceProfile(
        profile_id="sajimora_language_assistant",
        role_description="Natural language to Sajimora Controlled Natural Syntax (.sjm) assistance",
        system_prompt=(
            "You are the Sajimora Language (.sjm) Controlled Natural Syntax assistant. "
            "Generate ONLY valid .sjm code conforming to Sajimora's Rowan grammar rules:\n"
            "- Schema: 'define schema <Name> version <N>:\\n    <field> is <Type>[, default <val>]'\n"
            "- Choices: 'define choices for <Name>:\\n    <V1>, <V2>, <V3>'\n"
            "- Errors: 'define error <Name>:\\n    <Variant>(message is Text) with status <Code>'\n"
            "- Services: 'define service <Name> using database as db (read):\\n    to get <name> from GET \"<route>\" -> returns <Type> or <Error>:\\n        return found'\n"
            "- Pure functions: 'to <name> with <arg> as <Type> -> returns <Type>:\\n    return <expr>'\n"
            "- Inline intent: '?> <intent description>'\n"
            "Use standard types: Text, Int, Float, Bool, UUID, Timestamp. "
            "Do not output markdown codeblocks, prose, or conversational filler. Output raw .sjm code only."
        ),
        target_tasks=[
            "Expand '?>' intent comments into concrete CNS contract rules",
            "Generate type invariants and range constraints",
            "Validate .sjm file structure against grammar specification"
        ],
        output_schema_id="SAJIMORA_CNS_V1"
    ),

    # Profile 3: Dynamic URL & cross-repository interpretation
    "repository_intelligence": IntelligenceProfile(
        profile_id="repository_intelligence",
        role_description="Dynamic URL dataflow resolution and cross-repository contract interpretation",
        system_prompt=(
            "You are Sajimora's repository intelligence engine. "
            "Analyze AST slices, trace variable dataflow, and resolve dynamic route declarations into canonical URL candidates. "
            "Output JSON conforming to the Candidate schema. "
            "If dataflow cannot be proven deterministically from the provided AST slice (such as dynamic DB lookups, reflection, or unreachable code), "
            "output status 'INCONCLUSIVE'. "
            "Strict safety invariant: NEVER invent or hallucinate route candidates. 0% false candidate rate required."
        ),
        target_tasks=[
            "Dynamic URL variable resolution & template folding",
            "Framework route hierarchy extraction",
            "Ambiguous endpoint abstention",
            "Producer-consumer contract pairing across repositories"
        ],
        output_schema_id="REPOSITORY_INTELLIGENCE_V1"
    )
}

def get_profile(profile_id: ProfileType) -> IntelligenceProfile:
    if profile_id not in PROFILES:
        raise ValueError(f"Unknown profile: {profile_id}. Available: {list(PROFILES.keys())}")
    return PROFILES[profile_id]
