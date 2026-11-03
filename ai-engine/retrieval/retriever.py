"""
Source-Grounded Retrieval Engine — Phase B
Retrieves relevant capability definitions and interface signatures to ground the AI model as data.
"""

from typing import List, Dict, Any, Optional
from importlib.machinery import SourceFileLoader
import os

indexer_mod = SourceFileLoader("source_indexer", "ai-engine/retrieval/source_indexer.py").load_module()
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

        # Search capabilities by primary keywords
        for kw in keywords:
            if len(kw) < 3:
                continue
            caps = self.indexer.search_capabilities(kw, limit=max_items)
            for c in caps:
                cid = c["capability_id"]
                if cid not in seen_caps:
                    seen_caps.add(cid)
                    matched_caps.append(c)

        # Fallback to general toolchain capabilities if none matched
        if not matched_caps:
            matched_caps = self.indexer.search_capabilities("salsa", limit=2)
            matched_caps.extend(self.indexer.search_capabilities("contract", limit=2))

        # Format into concise, grounded prompt block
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

if __name__ == "__main__":
    retriever = GroundedRetriever()
    res = retriever.retrieve_context_for_intent("evaluate_contract_evolution", "payment_service")
    print("Retrieved context:\n")
    print(res["grounded_context_str"])
