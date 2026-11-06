"""
Sajimora Intelligent AI — Framework-Independent Canonical Route Representation
Workstream C Implementation
"""

import re
from typing import List, Set, Optional, Dict, Any

PARAM_REGEX = re.compile(r"^(?::([a-zA-Z0-9_]+)|\{([a-zA-Z0-9_]+)\}|<([a-zA-Z0-9_]+)>|\[([a-zA-Z0-9_]+)\])$")

class CanonicalSegment:
    def __init__(self, raw: str):
        self.raw = raw
        m = PARAM_REGEX.match(raw)
        if m:
            self.is_param = True
            # Extract first non-None group
            self.param_name = next(g for g in m.groups() if g is not None)
            self.param_name_norm = self.param_name.lower().replace("_", "").replace("-", "")
        else:
            self.is_param = False
            self.param_name = None
            self.param_name_norm = None
            self.literal = raw

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CanonicalSegment):
            return False
        if self.is_param != other.is_param:
            return False
        if self.is_param:
            # Semantic equivalence: Normalized parameter name match
            return self.param_name_norm == other.param_name_norm
        return self.literal == other.literal

    def render(self, style: str = "openapi") -> str:
        if not self.is_param:
            return self.literal
        if style.lower() in ["express", "gin", "chi", "koa"]:
            return f":{self.param_name}"
        elif style.lower() in ["django", "rails"]:
            return f"<{self.param_name}>"
        else: # openapi, spring, fastapi, nestjs, rfc6570
            return f"{{{self.param_name}}}"

    def __repr__(self) -> str:
        return f"Param({self.param_name})" if self.is_param else f"Lit({self.literal})"


class CanonicalRoute:
    def __init__(self, raw_path: str, http_method: str = "GET", query_params: Optional[List[str]] = None):
        self.http_method = (http_method or "GET").strip().upper()
        self.raw_path = raw_path or "/"
        self.query_params = set(query_params or [])
        
        # Strip query strings from path if accidentally included
        clean_path = self.raw_path.split("?")[0].strip()
        # Clean leading/trailing slashes and split
        parts = [p for p in clean_path.split("/") if p]
        self.segments: List[CanonicalSegment] = [CanonicalSegment(p) for p in parts]

    @classmethod
    def normalize_route_parameters(cls, raw_path: str) -> str:
        """Normalizes route template parameters (e.g. :id -> {id})."""
        return cls(raw_path).render("openapi")

    @property
    def path_variables(self) -> List[str]:
        return [seg.param_name for seg in self.segments if seg.is_param and seg.param_name]

    def render(self, style: str = "openapi") -> str:
        rendered_path = "/" + "/".join(seg.render(style) for seg in self.segments)
        return rendered_path

    def is_semantically_equivalent(self, other: "CanonicalRoute") -> bool:
        """Evaluates semantic route equivalence separately from exact string syntax."""
        if not isinstance(other, CanonicalRoute):
            return False
        if self.http_method != other.http_method:
            return False
        if len(self.segments) != len(other.segments):
            return False
        for s1, s2 in zip(self.segments, other.segments):
            if s1 != s2:
                return False
        return True

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CanonicalRoute):
            return False
        return self.is_semantically_equivalent(other)

    def __repr__(self) -> str:
        return f"CanonicalRoute({self.http_method} {self.render('openapi')})"
