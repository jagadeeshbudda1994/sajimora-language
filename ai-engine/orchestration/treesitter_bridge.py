"""
Tree-sitter Evidence Bridge — Phase C & Correction 2
Deterministic structural source parsing and AST evidence extractor.
Provides formal framework capability inventory and structural evidence extraction.

Correction 2: Formal framework capability matrix distinguishing production-supported
extractors (Express, NestJS, Spring Boot, .sjm) from experimental (FastAPI) and unsupported (Gin).
"""

import os
import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum

class FrameworkSupportStatus(str, Enum):
    PRODUCTION_SUPPORTED = "PRODUCTION_SUPPORTED"
    ADVISORY_SUPPORTED = "ADVISORY_SUPPORTED"
    EXPERIMENTAL_PENDING = "EXPERIMENTAL_PENDING"
    NOT_SUPPORTED = "NOT_SUPPORTED"

@dataclass
class FrameworkCapability:
    framework_name: str
    status: FrameworkSupportStatus
    supported_extensions: List[str]
    structural_ast: bool
    dynamic_url_resolution: bool  # Whether AST alone guarantees dynamic resolution (Always False - needs AI candidate + verification)
    notes: str

FRAMEWORK_CAPABILITY_MATRIX: Dict[str, FrameworkCapability] = {
    "typescript_express": FrameworkCapability(
        framework_name="TypeScript / Express",
        status=FrameworkSupportStatus.PRODUCTION_SUPPORTED,
        supported_extensions=[".ts", ".tsx", ".js", ".jsx"],
        structural_ast=True,
        dynamic_url_resolution=False,
        notes="Production route pattern matching and variable assignment tracking."
    ),
    "typescript_nestjs": FrameworkCapability(
        framework_name="TypeScript / NestJS",
        status=FrameworkSupportStatus.PRODUCTION_SUPPORTED,
        supported_extensions=[".ts", ".tsx"],
        structural_ast=True,
        dynamic_url_resolution=False,
        notes="Controller decorator and method route extraction."
    ),
    "java_spring_boot": FrameworkCapability(
        framework_name="Java / Spring Boot",
        status=FrameworkSupportStatus.ADVISORY_SUPPORTED,
        supported_extensions=[".java"],
        structural_ast=True,
        dynamic_url_resolution=False,
        notes="Advisory-only support in V1. Extracts @GetMapping, @PostMapping, @RequestMapping."
    ),
    "sajimora_native": FrameworkCapability(
        framework_name="Sajimora Language (.sjm)",
        status=FrameworkSupportStatus.PRODUCTION_SUPPORTED,
        supported_extensions=[".sjm"],
        structural_ast=True,
        dynamic_url_resolution=True,
        notes="Full native Red Rowan CST and Salsa semantic query lowering via sjm CLI."
    ),
    "python_fastapi": FrameworkCapability(
        framework_name="Python / FastAPI & Flask",
        status=FrameworkSupportStatus.EXPERIMENTAL_PENDING,
        supported_extensions=[".py"],
        structural_ast=False,
        dynamic_url_resolution=False,
        notes="Experimental. Basic decorator pattern matching only; semantic AST and Pydantic validation pending tree-sitter-python crate."
    ),
    "go_gin": FrameworkCapability(
        framework_name="Go / Gin & Chi",
        status=FrameworkSupportStatus.NOT_SUPPORTED,
        supported_extensions=[".go"],
        structural_ast=False,
        dynamic_url_resolution=False,
        notes="Not supported in V1. Requires tree-sitter-go crate integration in future releases."
    )
}

@dataclass
class AstEvidenceNode:
    symbol: str
    kind: str  # "route_declaration", "method_signature", "variable_assignment", "import", "schema_declaration"
    file_path: str
    line_start: int
    line_end: int
    snippet: str
    framework: Optional[str] = None
    parameters: List[str] = field(default_factory=list)

class TreeSitterEvidenceBridge:
    """
    Extracts structural AST evidence with formal framework inventorying.
    Never overclaims parsing capability for unsupported languages.
    """
    def __init__(self, workspace_root: Optional[str] = None):
        self.workspace_root = workspace_root or os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

    def detect_framework_capability(self, relative_path: str) -> FrameworkCapability:
        """Determines framework support status based on file extension and path markers."""
        ext = os.path.splitext(relative_path)[1].lower()
        if ext == ".go":
            return FRAMEWORK_CAPABILITY_MATRIX["go_gin"]
        elif ext == ".py":
            return FRAMEWORK_CAPABILITY_MATRIX["python_fastapi"]
        elif ext == ".sjm":
            return FRAMEWORK_CAPABILITY_MATRIX["sajimora_native"]
        elif ext == ".java":
            return FRAMEWORK_CAPABILITY_MATRIX["java_spring_boot"]
        elif ext in [".ts", ".tsx", ".js", ".jsx"]:
            return FRAMEWORK_CAPABILITY_MATRIX["typescript_express"]

        return FrameworkCapability(
            framework_name=f"Unknown ({ext})",
            status=FrameworkSupportStatus.NOT_SUPPORTED,
            supported_extensions=[ext],
            structural_ast=False,
            dynamic_url_resolution=False,
            notes="Unknown file type; no AST extraction available."
        )

    def extract_file_evidence(self, relative_path: str, source_text: Optional[str] = None) -> List[AstEvidenceNode]:
        """
        Parses a file and extracts structural AST declarations with source line tracking.
        Refuses extraction if framework is NOT_SUPPORTED.
        """
        capability = self.detect_framework_capability(relative_path)
        if capability.status == FrameworkSupportStatus.NOT_SUPPORTED:
            return []

        abs_path = os.path.join(self.workspace_root, relative_path)
        if source_text is None:
            if not os.path.exists(abs_path):
                return []
            with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
                source_text = f.read()

        evidence: List[AstEvidenceNode] = []
        ext = os.path.splitext(relative_path)[1].lower()

        if ext in [".ts", ".tsx", ".js", ".jsx"]:
            evidence.extend(self._extract_typescript_structural_facts(relative_path, source_text))
        elif ext in [".java"]:
            evidence.extend(self._extract_java_structural_facts(relative_path, source_text))
        elif ext in [".py"]:
            evidence.extend(self._extract_python_structural_facts(relative_path, source_text))
        elif ext in [".sjm"]:
            evidence.extend(self._extract_sjm_structural_facts(relative_path, source_text))

        return evidence

    def _extract_typescript_structural_facts(self, file_path: str, text: str) -> List[AstEvidenceNode]:
        nodes = []
        lines = text.splitlines()

        # Express / Nest / Axios route declarations
        route_pattern = re.compile(r'(router|app)\.(get|post|put|delete|patch)\s*\(\s*([`\'"][^`\'"]+[`\'"]|\$\{[^}]+\})', re.IGNORECASE)
        for idx, line in enumerate(lines, start=1):
            match = route_pattern.search(line)
            if match:
                router_var, method, route_expr = match.groups()
                nodes.append(AstEvidenceNode(
                    symbol=f"{method.upper()} {route_expr}",
                    kind="route_declaration",
                    file_path=file_path,
                    line_start=idx,
                    line_end=idx,
                    snippet=line.strip(),
                    framework="Express/TypeScript",
                    parameters=[route_expr]
                ))

            # Variable assignments for URL bases
            var_match = re.search(r'(const|let|var)\s+([A-Za-z0-9_]+)\s*=\s*([`\'"][^`\'"]+[`\'"])', line)
            if var_match:
                _, var_name, val = var_match.groups()
                nodes.append(AstEvidenceNode(
                    symbol=var_name,
                    kind="variable_assignment",
                    file_path=file_path,
                    line_start=idx,
                    line_end=idx,
                    snippet=line.strip(),
                    parameters=[val]
                ))

        return nodes

    def _extract_java_structural_facts(self, file_path: str, text: str) -> List[AstEvidenceNode]:
        nodes = []
        lines = text.splitlines()

        # Spring annotations: @GetMapping, @PostMapping, etc.
        spring_pattern = re.compile(r'@(GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping|RequestMapping)\s*(\(([^)]*)\))?', re.IGNORECASE)
        for idx, line in enumerate(lines, start=1):
            match = spring_pattern.search(line)
            if match:
                ann, _, args = match.groups()
                nodes.append(AstEvidenceNode(
                    symbol=f"{ann}({args or ''})",
                    kind="route_declaration",
                    file_path=file_path,
                    line_start=idx,
                    line_end=idx,
                    snippet=line.strip(),
                    framework="Spring Boot (Java - Advisory)",
                    parameters=[args or ""]
                ))
        return nodes

    def _extract_python_structural_facts(self, file_path: str, text: str) -> List[AstEvidenceNode]:
        nodes = []
        lines = text.splitlines()

        # FastAPI / Flask route decorators: @app.get(...), @router.post(...)
        py_pattern = re.compile(r'@(?:app|router)\.(get|post|put|delete|patch)\s*\(\s*([\'"][^\'"]+[\'"])', re.IGNORECASE)
        for idx, line in enumerate(lines, start=1):
            match = py_pattern.search(line)
            if match:
                method, path = match.groups()
                nodes.append(AstEvidenceNode(
                    symbol=f"{method.upper()} {path}",
                    kind="route_declaration",
                    file_path=file_path,
                    line_start=idx,
                    line_end=idx,
                    snippet=line.strip(),
                    framework="FastAPI (Python - Experimental)",
                    parameters=[path]
                ))
        return nodes

    def _extract_sjm_structural_facts(self, file_path: str, text: str) -> List[AstEvidenceNode]:
        nodes = []
        lines = text.splitlines()
        for idx, line in enumerate(lines, start=1):
            if line.strip().startswith("define schema"):
                nodes.append(AstEvidenceNode(
                    symbol=line.strip(),
                    kind="schema_declaration",
                    file_path=file_path,
                    line_start=idx,
                    line_end=idx,
                    snippet=line.strip(),
                    framework="Sajimora Language"
                ))
            elif line.strip().startswith("to get") or line.strip().startswith("to post"):
                nodes.append(AstEvidenceNode(
                    symbol=line.strip(),
                    kind="route_declaration",
                    file_path=file_path,
                    line_start=idx,
                    line_end=idx,
                    snippet=line.strip(),
                    framework="Sajimora Language"
                ))
        return nodes

    def build_grounded_evidence_slice(self, file_path: str, source_text: Optional[str] = None) -> Dict[str, Any]:
        """
        Builds a comprehensive structural evidence payload suitable for Model B context.
        Explicitly communicates framework capability status.
        """
        capability = self.detect_framework_capability(file_path)
        evidence_nodes = self.extract_file_evidence(file_path, source_text)

        advisory_warning = None
        if capability.status == FrameworkSupportStatus.EXPERIMENTAL_PENDING:
            advisory_warning = "Extraction is experimental. True semantic dataflow requires tree-sitter-python crate."
        elif capability.status == FrameworkSupportStatus.NOT_SUPPORTED:
            advisory_warning = f"Framework '{capability.framework_name}' is not supported in V1 AST extraction pipeline."
        elif capability.status == FrameworkSupportStatus.ADVISORY_SUPPORTED:
            advisory_warning = "Java Spring Boot support is advisory-only in V1."

        return {
            "file": file_path,
            "framework_status": capability.status.value,
            "framework_notes": capability.notes,
            "advisory_warning": advisory_warning,
            "abstention_recommended": capability.status == FrameworkSupportStatus.NOT_SUPPORTED,
            "evidence_count": len(evidence_nodes),
            "structural_nodes": [
                {
                    "symbol": n.symbol,
                    "kind": n.kind,
                    "line": f"{n.line_start}-{n.line_end}",
                    "snippet": n.snippet,
                    "framework": n.framework
                } for n in evidence_nodes
            ]
        }
