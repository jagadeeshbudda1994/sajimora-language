"""
Sajimora Source Indexing Engine — Phase B
Extracts symbols, declarations, and capabilities into a lightweight SQLite index.
Memory footprint: < 15 MB. Strictly read-only against indexed targets.
"""

import os
import sqlite3
import re
import json
from typing import List, Dict, Any, Optional

INDEX_DB_PATH = os.path.join("ai-engine", "retrieval", "source_index.db")

class SourceIndexer:
    def __init__(self, db_path: str = INDEX_DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS symbols (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                crate TEXT NOT NULL,
                file_path TEXT NOT NULL,
                symbol_name TEXT NOT NULL,
                kind TEXT NOT NULL,
                signature TEXT,
                documentation TEXT,
                provenance TEXT
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sym_name ON symbols(symbol_name)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_crate ON symbols(crate)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_kind ON symbols(kind)")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS capabilities (
                capability_id TEXT PRIMARY KEY,
                subsystem TEXT NOT NULL,
                display_name TEXT NOT NULL,
                description TEXT NOT NULL,
                authority_gate TEXT NOT NULL,
                permission TEXT NOT NULL,
                provenance_json TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    def index_capability_manifest(self, manifest_path: str = "ai-engine/registry/sajimora_capability_manifest.json"):
        if not os.path.exists(manifest_path):
            raise FileNotFoundError(f"Capability manifest not found at {manifest_path}")

        with open(manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        for cap in data.get("capabilities", []):
            cur.execute("""
                INSERT OR REPLACE INTO capabilities 
                (capability_id, subsystem, display_name, description, authority_gate, permission, provenance_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                cap["capability_id"],
                cap["subsystem"],
                cap["display_name"],
                cap["description"],
                cap["authority_gate"],
                cap["permission"],
                json.dumps(cap.get("provenance", {}))
            ))
        conn.commit()
        conn.close()
        print(f"Indexed {len(data.get('capabilities', []))} capabilities from manifest.")

    def index_crate_repository(self, crate_repo_path: str = r"E:\sajimora"):
        crates_dir = os.path.join(crate_repo_path, "crates", "compiler")
        if not os.path.exists(crates_dir):
            crates_dir = os.path.join(crate_repo_path, "crates")
        if not os.path.exists(crates_dir):
            return

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        count = 0

        for crate_name in os.listdir(crates_dir):
            src_dir = os.path.join(crates_dir, crate_name, "src")
            if not os.path.exists(src_dir):
                continue

            for root, _, files in os.walk(src_dir):
                for f in files:
                    if not f.endswith(".rs"):
                        continue
                    full_p = os.path.join(root, f)
                    rel_p = os.path.relpath(full_p, crate_repo_path)
                    
                    with open(full_p, "r", encoding="utf-8", errors="ignore") as rf:
                        text = rf.read()

                    # Extract public structs
                    for match in re.finditer(r"pub\s+struct\s+(\w+)", text):
                        cur.execute("INSERT INTO symbols (crate, file_path, symbol_name, kind, signature, documentation, provenance) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                    (crate_name, rel_p, match.group(1), "struct", f"pub struct {match.group(1)}", None, rel_p))
                        count += 1

                    # Extract public enums
                    for match in re.finditer(r"pub\s+enum\s+(\w+)", text):
                        cur.execute("INSERT INTO symbols (crate, file_path, symbol_name, kind, signature, documentation, provenance) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                    (crate_name, rel_p, match.group(1), "enum", f"pub enum {match.group(1)}", None, rel_p))
                        count += 1

                    # Extract public functions
                    for match in re.finditer(r"pub\s+(?:async\s+)?fn\s+(\w+)\s*\(([^)]*)\)(?:\s*->\s*([^{]+))?", text):
                        fn_name = match.group(1)
                        args = match.group(2).strip().replace("\n", " ")
                        ret = match.group(3).strip() if match.group(3) else "()"
                        sig = f"pub fn {fn_name}({args}) -> {ret}"
                        cur.execute("INSERT INTO symbols (crate, file_path, symbol_name, kind, signature, documentation, provenance) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                    (crate_name, rel_p, fn_name, "function", sig, None, rel_p))
                        count += 1

        conn.commit()
        conn.close()
        print(f"Indexed {count} symbols from {crate_repo_path}.")

    def search_capabilities(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        q = f"%{query}%"
        cur.execute("""
            SELECT capability_id, subsystem, display_name, description, authority_gate, permission, provenance_json
            FROM capabilities
            WHERE capability_id LIKE ? OR display_name LIKE ? OR description LIKE ? OR subsystem LIKE ?
            LIMIT ?
        """, (q, q, q, q, limit))
        rows = cur.fetchall()
        conn.close()

        results = []
        for r in rows:
            results.append({
                "capability_id": r[0],
                "subsystem": r[1],
                "display_name": r[2],
                "description": r[3],
                "authority_gate": r[4],
                "permission": r[5],
                "provenance": json.loads(r[6])
            })
        return results

    def search_symbols(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        q = f"%{query}%"
        cur.execute("""
            SELECT crate, file_path, symbol_name, kind, signature, provenance
            FROM symbols
            WHERE symbol_name LIKE ? OR signature LIKE ?
            LIMIT ?
        """, (q, q, limit))
        rows = cur.fetchall()
        conn.close()

        results = []
        for r in rows:
            results.append({
                "crate": r[0],
                "file_path": r[1],
                "symbol_name": r[2],
                "kind": r[3],
                "signature": r[4],
                "provenance": r[5]
            })
        return results

if __name__ == "__main__":
    indexer = SourceIndexer()
    indexer.index_capability_manifest()
    indexer.index_crate_repository()
    
    print("\nTest Search 'salsa':")
    for item in indexer.search_capabilities("salsa"):
        print(" ", item["capability_id"], ":", item["description"])

    print("\nTest Search 'VerdictAuthority':")
    for sym in indexer.search_symbols("VerdictAuthority"):
        print(" ", sym["symbol_name"], "(", sym["crate"], ") ->", sym["signature"])
