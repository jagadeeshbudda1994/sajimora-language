"""
Sajimora Intelligent AI — Schema Definitions & Validation Engine
Version: SAJIMORA_SCHEMA_V1
"""

from typing import List, Optional, Dict, Any, Literal
from dataclasses import dataclass, field
import json

@dataclass
class EvidenceAnchor:
    file: str
    symbol: str
    source_expression: str
    evidence_type: Literal["AST_ROUTE_DECLARATION", "CONFIG_BINDING", "VARIABLE_ASSIGNMENT", "IMPORT_RESOLUTION", "OPAQUE_DYNAMIC"]

@dataclass
class CandidatePayload:
    http_method: str
    resolved_path: str
    path_variables: List[str] = field(default_factory=list)
    query_parameters: List[str] = field(default_factory=list)
    variants: List[str] = field(default_factory=list)
    confidence: float = 1.0

@dataclass
class BenchmarkFixture:
    case_id: str
    category: Literal["static", "dynamic", "framework", "cloud", "ambiguous", "adversarial"]
    language: str
    framework: str
    source_file: str
    ast_context: str
    expected_status: Literal["CANDIDATE", "INCONCLUSIVE", "UNRESOLVABLE"]
    expected_candidate: Optional[CandidatePayload]
    expected_evidence: List[EvidenceAnchor]
    rationale: str
    difficulty: Literal["EASY", "MEDIUM", "HARD", "ADVERSARIAL"]
    split: Literal["dev", "holdout"]

def validate_candidate_json(raw_text: str) -> Dict[str, Any]:
    """Strict JSON schema validation for model inference output."""
    data = json.loads(raw_text)
    
    if "status" not in data:
        raise ValueError("Missing 'status' in model output")
    if data["status"] not in ["CANDIDATE", "INCONCLUSIVE", "UNRESOLVABLE"]:
        raise ValueError(f"Invalid status value: {data['status']}")
        
    if data["status"] == "CANDIDATE":
        cand = data.get("candidate")
        if not cand or not isinstance(cand, dict):
            raise ValueError("Status is CANDIDATE but 'candidate' object is missing or invalid")
        if not cand.get("http_method") or not isinstance(cand.get("http_method"), str):
            raise ValueError("Missing or invalid 'http_method'")
        if not cand.get("resolved_path") or not isinstance(cand.get("resolved_path"), str):
            raise ValueError("Missing or invalid 'resolved_path'")
        if not cand["resolved_path"].startswith("/"):
            raise ValueError("resolved_path must start with '/'")
            
        evidence = data.get("evidence")
        if not evidence or not isinstance(evidence, list) or len(evidence) == 0:
            raise ValueError("CANDIDATE status requires at least one non-empty supporting evidence anchor")
    elif data["status"] in ["INCONCLUSIVE", "UNRESOLVABLE"]:
        unresolved = data.get("unresolved_dependencies")
        if not unresolved or not isinstance(unresolved, list) or len(unresolved) == 0:
            raise ValueError(f"{data['status']} requires non-empty 'unresolved_dependencies' list citing blocking expressions")
            
    return data
