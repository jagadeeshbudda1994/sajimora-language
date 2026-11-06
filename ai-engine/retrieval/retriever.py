"""
Source-Grounded Retrieval Engine — Phase 0.5
Retrieves relevant capability definitions and project workspace evidence (.sjm, .java, .ts, .json)
to ground Model A (intent interpreter) and Model B (engineering specialist) as verifiable data.
"""

from typing import List, Dict, Any, Optional, Set
from importlib.machinery import SourceFileLoader
import os
import re

_curr_dir = os.path.dirname(os.path.abspath(__file__))
indexer_mod = SourceFileLoader("source_indexer", os.path.join(_curr_dir, "source_indexer.py")).load_module()
SourceIndexer = indexer_mod.SourceIndexer

class GroundedRetriever:
    def __init__(self, db_path: Optional[str] = None):
        self.indexer = SourceIndexer(db_path) if db_path else SourceIndexer()

    def retrieve_context_for_intent(self, intent: str, domain: Optional[str] = None, max_items: int = 4) -> Dict[str, Any]:
        """Retrieves targeted capabilities and symbols for a given intent/domain."""
        keywords = []
        if intent:
            keywords.extend(intent.split("_"))
        if domain:
            keywords.extend(domain.split("_"))

        matched_caps = []
        seen_caps = set()

        for kw in keywords:
            if len(kw) < 3:
                continue
            caps = self.indexer.search_capabilities(kw, limit=max_items)
            for c in caps:
                cid = c["capability_id"]
                if cid not in seen_caps:
                    seen_caps.add(cid)
                    matched_caps.append(c)

        if not matched_caps:
            matched_caps = self.indexer.search_capabilities("salsa", limit=2)
            matched_caps.extend(self.indexer.search_capabilities("contract", limit=2))

        formatted_lines = [
            "GROUNDED SAJIMORA COMPILER INTERFACES (DATA REFERENCE ONLY):"
        ]
        for cap in matched_caps[:max_items]:
            prov = cap.get("provenance", {})
            sig = prov.get("signature") or prov.get("command") or cap["display_name"]
            formatted_lines.append(
                f"- [{cap['capability_id']}] ({cap['subsystem']}) Gate: {cap['authority_gate']}\n"
                f"  Summary: {cap['description']}\n"
                f"  Interface: {sig}"
            )

        grounded_context = "\n".join(formatted_lines)
        return {
            "grounded_context_str": grounded_context,
            "capabilities": matched_caps[:max_items],
            "retrieved_count": len(matched_caps[:max_items])
        }

    def retrieve_project_context(self, prompt: str, repo_root: Optional[str] = None, max_items: int = 5) -> Dict[str, Any]:
        """
        Extracts symbol keywords from the developer prompt and retrieves matching project evidence.
        Covers .sjm, .java, .ts/.js, and .json workspace files.
        """
        # Extract potential symbol words: alphanumeric, CamelCase, or snake_case
        tokens = re.findall(r"\b[A-Za-z0-9_]{3,}\b", prompt)
        
        # Stopwords to avoid searching generic English words
        stopwords = {
            "the", "and", "for", "with", "all", "what", "happens", "change",
            "verify", "check", "make", "application", "service", "from", "into",
            "under", "routes", "route", "token", "auth", "permission", "permissions"
        }
        
        candidate_kws = [t for t in tokens if t.lower() not in stopwords]
        
        matched_symbols = []
        seen = set()

        for kw in candidate_kws:
            syms = self.indexer.search_project_symbols(kw, repo_root=repo_root, limit=max_items)
            for s in syms:
                key = (s["file_path"], s["symbol_name"], s["line_number"])
                if key not in seen:
                    seen.add(key)
                    matched_symbols.append(s)

        if not matched_symbols:
            return {
                "grounded_project_str": "",
                "symbols": [],
                "retrieved_count": 0
            }

        lines = ["GROUNDED WORKSPACE EVIDENCE:"]
        for sym in matched_symbols[:max_items]:
            lines.append(
                f"- [{sym['language']}:{sym['kind']}] {sym['symbol_name']} in {sym['file_path']} (line {sym['line_number']})\n"
                f"  Signature: {sym['signature']}"
            )

        return {
            "grounded_project_str": "\n".join(lines),
            "symbols": matched_symbols[:max_items],
            "retrieved_count": len(matched_symbols[:max_items])
        }

    def get_combined_grounding(self, prompt: str, intent: Optional[str] = None, domain: Optional[str] = None, repo_root: Optional[str] = None) -> str:
        """Returns combined compiler interfaces and project symbol grounding."""
        parts = []
        
        proj_res = self.retrieve_project_context(prompt, repo_root=repo_root)
        if proj_res["grounded_project_str"]:
            parts.append(proj_res["grounded_project_str"])

        if intent:
            comp_res = self.retrieve_context_for_intent(intent, domain=domain)
            if comp_res["grounded_context_str"]:
                parts.append(comp_res["grounded_context_str"])

        return "\n\n".join(parts)
