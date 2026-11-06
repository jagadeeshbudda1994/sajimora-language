"""
Sajimora Source Indexing Engine — Phase 0.5
Extracts symbols, declarations, and capabilities into a lightweight SQLite index.
Memory footprint: < 15 MB. Strictly read-only against indexed targets.

Supported Languages for Bounded Project Indexing:
- Sajimora (.sjm)
- Java / Spring Boot (.java)
- TypeScript / JavaScript (.ts, .tsx, .js, .jsx)
- Sealed Manifests & Schemas (.json)
"""

import os
import sys
import sqlite3
import re
import json
from typing import List, Dict, Any, Optional, Set

_curr_dir = os.path.dirname(os.path.abspath(__file__))
INDEX_DB_PATH = os.path.join(_curr_dir, "source_index.db")

EXCLUDED_DIR_NAMES: Set[str] = {
    "node_modules", "target", "dist", "build", ".git", ".gemini",
    ".idea", ".vscode", "venv", ".venv", "__pycache__"
}

ALLOWED_EXTENSIONS: Set[str] = {
    ".sjm", ".java", ".ts", ".tsx", ".js", ".jsx", ".json"
}

class SourceIndexer:
    def __init__(self, db_path: str = INDEX_DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        
        # Compiler internal symbols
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

        # Capability manifest entries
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

        # Bounded Project workspace symbols (.sjm, .java, .ts, .json)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS project_symbols (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                repo_root TEXT NOT NULL,
                file_path TEXT NOT NULL,
                language TEXT NOT NULL,
                symbol_name TEXT NOT NULL,
                kind TEXT NOT NULL,
                signature TEXT,
                line_number INTEGER,
                snippet TEXT
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_proj_sym_name ON project_symbols(symbol_name)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_proj_lang ON project_symbols(language)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_proj_file ON project_symbols(file_path)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_proj_repo ON project_symbols(repo_root)")

        conn.commit()
        conn.close()

    def index_workspace(self, repo_path: str, exclude_compiler_crates: bool = True) -> int:
        """
        Scans and indexes developer project files matching allowed extensions.
        Excludes build directories, node_modules, and optionally compiler crates.
        """
        abs_repo = os.path.abspath(repo_path)
        if not os.path.isdir(abs_repo):
            return 0

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        
        # Clear previous index for this repo
        cur.execute("DELETE FROM project_symbols WHERE repo_root = ?", (abs_repo,))

        count = 0
        batch = []

        for root, dirs, files in os.walk(abs_repo):
            # Prune excluded directories in-place
            dirs[:] = [d for d in dirs if d not in EXCLUDED_DIR_NAMES]
            if exclude_compiler_crates:
                dirs[:] = [d for d in dirs if d != "crates"]

            for f in files:
                _, ext = os.path.splitext(f)
                ext = ext.lower()
                if ext not in ALLOWED_EXTENSIONS:
                    continue

                full_path = os.path.join(root, f)
                rel_path = os.path.relpath(full_path, abs_repo).replace("\\", "/")

                # Skip files inside compiler crates if requested
                if exclude_compiler_crates and rel_path.startswith("crates/"):
                    continue

                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as rf:
                        lines = rf.readlines()
                except Exception:
                    continue

                file_symbols = self._extract_file_symbols(abs_repo, rel_path, ext, lines)
                for sym in file_symbols:
                    batch.append((
                        abs_repo,
                        rel_path,
                        sym["language"],
                        sym["symbol_name"],
                        sym["kind"],
                        sym.get("signature", ""),
                        sym.get("line_number", 1),
                        sym.get("snippet", "")
                    ))
                    count += 1

                if len(batch) >= 500:
                    cur.executemany("""
                        INSERT INTO project_symbols 
                        (repo_root, file_path, language, symbol_name, kind, signature, line_number, snippet)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, batch)
                    batch = []

        if batch:
            cur.executemany("""
                INSERT INTO project_symbols 
                (repo_root, file_path, language, symbol_name, kind, signature, line_number, snippet)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, batch)

        conn.commit()
        conn.close()
        return count

    def _extract_file_symbols(self, repo_root: str, rel_path: str, ext: str, lines: List[str]) -> List[Dict[str, Any]]:
        symbols = []

        # 1. Sajimora specifications (.sjm)
        if ext == ".sjm":
            for idx, line in enumerate(lines, start=1):
                m_schema = re.search(r"schema\s+([A-Za-z0-9_]+)", line)
                if m_schema:
                    symbols.append({
                        "language": "sajimora",
                        "symbol_name": m_schema.group(1),
                        "kind": "schema",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": "".join(lines[max(0, idx-1):min(len(lines), idx+8)])
                    })
                m_choice = re.search(r"choices\s+([A-Za-z0-9_]+)", line)
                if m_choice:
                    symbols.append({
                        "language": "sajimora",
                        "symbol_name": m_choice.group(1),
                        "kind": "choices",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": line.strip()
                    })
                m_error = re.search(r"error\s+([A-Za-z0-9_]+)", line)
                if m_error:
                    symbols.append({
                        "language": "sajimora",
                        "symbol_name": m_error.group(1),
                        "kind": "error",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": line.strip()
                    })
                m_srv = re.search(r"service\s+([A-Za-z0-9_]+)", line)
                if m_srv:
                    symbols.append({
                        "language": "sajimora",
                        "symbol_name": m_srv.group(1),
                        "kind": "service",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": line.strip()
                    })
                m_route = re.search(r"route\s+(GET|POST|PUT|DELETE|PATCH)\s+([^\s{]+)", line)
                if m_route:
                    route_sig = f"{m_route.group(1)} {m_route.group(2)}"
                    symbols.append({
                        "language": "sajimora",
                        "symbol_name": route_sig,
                        "kind": "route",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": line.strip()
                    })

        # 2. Java / Spring Boot (.java)
        elif ext == ".java":
            for idx, line in enumerate(lines, start=1):
                m_cls = re.search(r"(?:public\s+)?(?:abstract\s+)?(?:class|interface|record)\s+([A-Za-z0-9_]+)", line)
                if m_cls:
                    symbols.append({
                        "language": "java",
                        "symbol_name": m_cls.group(1),
                        "kind": "class",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": "".join(lines[max(0, idx-1):min(len(lines), idx+6)])
                    })
                m_ep = re.search(r"@(Get|Post|Put|Delete|Patch)Mapping\s*\(\s*(?:value\s*=\s*)?[\"']([^\"']+)[\"']", line)
                if m_ep:
                    ep_sig = f"{m_ep.group(1).upper()} {m_ep.group(2)}"
                    symbols.append({
                        "language": "java",
                        "symbol_name": ep_sig,
                        "kind": "endpoint",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": "".join(lines[max(0, idx-1):min(len(lines), idx+4)])
                    })

        # 3. TypeScript / JavaScript (.ts, .tsx, .js, .jsx)
        elif ext in [".ts", ".tsx", ".js", ".jsx"]:
            for idx, line in enumerate(lines, start=1):
                m_ts = re.search(r"(?:export\s+)?(?:interface|type|class)\s+([A-Za-z0-9_]+)", line)
                if m_ts:
                    symbols.append({
                        "language": "typescript",
                        "symbol_name": m_ts.group(1),
                        "kind": "type",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": "".join(lines[max(0, idx-1):min(len(lines), idx+6)])
                    })
                m_fn = re.search(r"(?:export\s+)?(?:async\s+)?function\s+([A-Za-z0-9_]+)", line)
                if m_fn:
                    symbols.append({
                        "language": "typescript",
                        "symbol_name": m_fn.group(1),
                        "kind": "function",
                        "signature": line.strip(),
                        "line_number": idx,
                        "snippet": line.strip()
                    })

        # 4. JSON manifests and schemas (.json)
        elif ext == ".json":
            if any(k in rel_path.lower() for k in ["schema", "manifest", "contract", "package.json"]):
                try:
                    data = json.loads("".join(lines))
                    if isinstance(data, dict):
                        name = data.get("name") or data.get("title") or data.get("service")
                        if name:
                            symbols.append({
                                "language": "json",
                                "symbol_name": str(name),
                                "kind": "manifest",
                                "signature": f"JSON config: {name}",
                                "line_number": 1,
                                "snippet": "".join(lines)[:200]
                            })
                except Exception:
                    pass

        return symbols

    def search_project_symbols(self, query: str, repo_root: Optional[str] = None, limit: int = 6) -> List[Dict[str, Any]]:
        """Searches indexed project symbols by name or signature."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        q = f"%{query}%"

        if repo_root:
            abs_repo = os.path.abspath(repo_root)
            cur.execute("""
                SELECT file_path, language, symbol_name, kind, signature, line_number, snippet
                FROM project_symbols
                WHERE repo_root = ? AND (symbol_name LIKE ? OR signature LIKE ?)
                ORDER BY CASE WHEN symbol_name = ? THEN 1 WHEN symbol_name LIKE ? THEN 2 ELSE 3 END
                LIMIT ?
            """, (abs_repo, q, q, query, f"{query}%", limit))
        else:
            cur.execute("""
                SELECT file_path, language, symbol_name, kind, signature, line_number, snippet
                FROM project_symbols
                WHERE symbol_name LIKE ? OR signature LIKE ?
                ORDER BY CASE WHEN symbol_name = ? THEN 1 WHEN symbol_name LIKE ? THEN 2 ELSE 3 END
                LIMIT ?
            """, (q, q, query, f"{query}%", limit))

        rows = cur.fetchall()
        conn.close()

        results = []
        for r in rows:
            results.append({
                "file_path": r[0],
                "language": r[1],
                "symbol_name": r[2],
                "kind": r[3],
                "signature": r[4],
                "line_number": r[5],
                "snippet": r[6]
            })
        return results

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
