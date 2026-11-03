"""
Salsa Incremental Semantic Adapter — Phase D
Wraps Salsa query execution, dependency tracking, input hashing, and memoization.
"""

import os
import hashlib
import subprocess
import re
import tempfile
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from importlib.machinery import SourceFileLoader

_resolver_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "binary_resolver.py"))
if os.path.exists(_resolver_path):
    _resolver_mod = SourceFileLoader("binary_resolver", _resolver_path).load_module()
    SJM_CLI = _resolver_mod.resolve_sajimora_binary()
else:
    SJM_CLI = os.environ.get("SAJIMORA_BIN", r"E:\sajimora-lang\target\release\sjm.exe")

@dataclass
class HirField:
    name: str
    type_repr: str
    default_val: Optional[str] = None

@dataclass
class HirSchema:
    name: str
    version: int
    fields: List[HirField] = field(default_factory=list)
    upcasts: int = 0
    downcasts: int = 0

@dataclass
class HirRoute:
    name: str
    method: str
    path: str
    returns: str
    inferred_capabilities: List[str] = field(default_factory=list)

@dataclass
class HirService:
    name: str
    routes: List[HirRoute] = field(default_factory=list)
    inferred_capabilities: List[str] = field(default_factory=list)

@dataclass
class SalsaSymbolTable:
    schemas: Dict[str, HirSchema] = field(default_factory=dict)
    choices: Dict[str, List[str]] = field(default_factory=dict)
    errors: Dict[str, Dict[str, int]] = field(default_factory=dict)
    services: Dict[str, HirService] = field(default_factory=dict)

@dataclass
class SalsaQueryResult:
    file_path: str
    content_hash: str
    symbol_table: SalsaSymbolTable
    raw_output: str
    from_cache: bool = False

class SalsaAdapter:
    def __init__(self, cli_path: str = SJM_CLI):
        self.cli_path = cli_path
        if not os.path.exists(self.cli_path):
            raise FileNotFoundError(f"sjm.exe binary not found at {self.cli_path}")
        self._memoized_cache: Dict[str, SalsaQueryResult] = {}
        self.cache_hits: int = 0
        self.cache_misses: int = 0

    def compute_hash(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def query_symbols(self, file_path: str, source_text: Optional[str] = None) -> SalsaQueryResult:
        """Incrementally queries Salsa HIR SymbolTable for a given source file."""
        is_temp = False
        target_path = file_path

        if source_text is not None:
            content = source_text
            # Write to temp file for CLI
            with tempfile.NamedTemporaryFile("w", suffix=".sjm", delete=False, encoding="utf-8") as tmp:
                tmp.write(source_text)
                target_path = tmp.name
                is_temp = True
        else:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Source file not found at {file_path}")
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

        content_hash = self.compute_hash(content)

        # Check Salsa memoized query cache
        if file_path in self._memoized_cache:
            cached = self._memoized_cache[file_path]
            if cached.content_hash == content_hash:
                self.cache_hits += 1
                if is_temp and os.path.exists(target_path):
                    try:
                        os.remove(target_path)
                    except OSError:
                        pass
                return SalsaQueryResult(
                    file_path=file_path,
                    content_hash=content_hash,
                    symbol_table=cached.symbol_table,
                    raw_output=cached.raw_output,
                    from_cache=True
                )

        # Cache miss: Execute Salsa lower_hir_query via CLI
        self.cache_misses += 1
        try:
            res = subprocess.run(
                [self.cli_path, "symbols", target_path],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=10
            )
            if res.returncode != 0:
                raise RuntimeError(f"Salsa symbol lowering failed: {res.stderr}")
            
            raw_out = res.stdout
            sym_table = self._parse_symbol_output(raw_out)
            result = SalsaQueryResult(
                file_path=file_path,
                content_hash=content_hash,
                symbol_table=sym_table,
                raw_output=raw_out,
                from_cache=False
            )
            # Update memoized query storage
            self._memoized_cache[file_path] = result
            return result
        finally:
            if is_temp and os.path.exists(target_path):
                try:
                    os.remove(target_path)
                except OSError:
                    pass

    def invalidate(self, file_path: str):
        """Invalidates Salsa tracked query memoization for a file."""
        if file_path in self._memoized_cache:
            del self._memoized_cache[file_path]

    def get_cache_stats(self) -> Dict[str, Any]:
        total = self.cache_hits + self.cache_misses
        ratio = (self.cache_hits / total * 100.0) if total > 0 else 0.0
        return {
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "total_queries": total,
            "hit_ratio_pct": round(ratio, 2),
            "memoized_files": len(self._memoized_cache)
        }

    def _parse_symbol_output(self, text: str) -> SalsaSymbolTable:
        table = SalsaSymbolTable()

        # Parse Choices
        choices_block = re.findall(r"(\w+)\s*->\s*\[([^\]]+)\]", text)
        for name, variants_str in choices_block:
            variants = [v.strip() for v in variants_str.split(",")]
            table.choices[name] = variants

        # Parse Schemas
        schema_matches = re.finditer(r"(\w+)\s*\(v(\d+)\):\s*(\d+)\s*field\(s\)", text)
        for sm in schema_matches:
            s_name = sm.group(1)
            s_ver = int(sm.group(2))
            schema = HirSchema(name=s_name, version=s_ver)
            table.schemas[s_name] = schema

        # Parse Fields
        field_matches = re.finditer(r"-\s*(\w+):\s*([^\n(]+)(?:\(default:\s*([^)]+)\))?", text)
        for fm in field_matches:
            f_name = fm.group(1)
            f_type = fm.group(2).strip()
            f_def = fm.group(3).strip() if fm.group(3) else None
            if table.schemas:
                last_schema = list(table.schemas.values())[-1]
                last_schema.fields.append(HirField(name=f_name, type_repr=f_type, default_val=f_def))

        # Parse Services & Routes
        service_matches = re.finditer(r"(\w+):\s*\n\s*-\s*Route", text)
        for svc_m in service_matches:
            svc_name = svc_m.group(1)
            service = HirService(name=svc_name)
            table.services[svc_name] = service

        route_matches = re.finditer(r"Route '([^']+)':\s*([A-Z]+)\s*([^\s]+)\s*->\s*([^\n]+)", text)
        for rm in route_matches:
            r_name = rm.group(1)
            method = rm.group(2)
            route_path = rm.group(3)
            ret_type = rm.group(4)
            if table.services:
                last_svc = list(table.services.values())[-1]
                last_svc.routes.append(HirRoute(name=r_name, method=method, path=route_path, returns=ret_type))

        return table

if __name__ == "__main__":
    adapter = SalsaAdapter()
    demo_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "examples", "intent_demo.sjm"))
    
    # 1. First Query (Cache Miss)
    res1 = adapter.query_symbols(demo_path)
    print(f"Query 1: From Cache: {res1.from_cache} | Schemas: {list(res1.symbol_table.schemas.keys())}")

    # 2. Second Query (Cache Hit)
    res2 = adapter.query_symbols(demo_path)
    print(f"Query 2: From Cache: {res2.from_cache} | Schemas: {list(res2.symbol_table.schemas.keys())}")

    print("Cache Stats:", adapter.get_cache_stats())
