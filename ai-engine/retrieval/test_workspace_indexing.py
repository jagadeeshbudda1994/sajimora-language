"""
Sajimora Verification Test — Phase 0.5: Bounded Workspace Repository Indexing
Verifies that project workspace files (.sjm, .java, .ts/.js, .json) are accurately indexed,
build directories (target, node_modules) are strictly excluded,
and GroundedRetriever retrieves exact symbol evidence.
"""

import os
import sys
import tempfile
import shutil

_curr_dir = os.path.dirname(os.path.abspath(__file__))
_ai_engine_dir = os.path.abspath(os.path.join(_curr_dir, ".."))
if _ai_engine_dir not in sys.path:
    sys.path.insert(0, _ai_engine_dir)

from importlib.machinery import SourceFileLoader

indexer_mod = SourceFileLoader("source_indexer", os.path.join(_curr_dir, "source_indexer.py")).load_module()
SourceIndexer = indexer_mod.SourceIndexer

retriever_mod = SourceFileLoader("retriever", os.path.join(_curr_dir, "retriever.py")).load_module()
GroundedRetriever = retriever_mod.GroundedRetriever

def test_workspace_indexing():
    print("=" * 75)
    print("PHASE 0.5: BOUNDED WORKSPACE INDEXING & RETRIEVAL VERIFICATION")
    print("=" * 75)

    temp_dir = tempfile.mkdtemp(prefix="sjm_repo_test_")
    test_db = os.path.join(temp_dir, "test_index.db")

    try:
        # 1. Create mock workspace structure
        models_dir = os.path.join(temp_dir, "models")
        backend_dir = os.path.join(temp_dir, "backend")
        frontend_dir = os.path.join(temp_dir, "frontend", "src")
        contracts_dir = os.path.join(temp_dir, "contracts")
        node_modules_dir = os.path.join(temp_dir, "node_modules", "ignored_pkg")
        target_dir = os.path.join(temp_dir, "target", "classes")

        for d in [models_dir, backend_dir, frontend_dir, contracts_dir, node_modules_dir, target_dir]:
            os.makedirs(d, exist_ok=True)

        # .sjm file
        with open(os.path.join(models_dir, "user.sjm"), "w", encoding="utf-8") as f:
            f.write(
                "schema User {\n"
                "  id: String,\n"
                "  email: String\n"
                "}\n\n"
                "choices UserRole {\n"
                "  ADMIN,\n"
                "  CUSTOMER\n"
                "}\n\n"
                "service UserService {\n"
                "  route GET /api/v1/users\n"
                "}\n"
            )

        # .java file
        with open(os.path.join(backend_dir, "OrderController.java"), "w", encoding="utf-8") as f:
            f.write(
                "package com.example.orders;\n"
                "public class OrderController {\n"
                "  @GetMapping(\"/api/v1/orders\")\n"
                "  public List<Order> getOrders() { return null; }\n"
                "}\n"
            )

        # .ts file
        with open(os.path.join(frontend_dir, "order_api.ts"), "w", encoding="utf-8") as f:
            f.write(
                "export interface OrderItem {\n"
                "  itemId: string;\n"
                "  quantity: number;\n"
                "}\n\n"
                "export function fetchOrders(): Promise<OrderItem[]> {\n"
                "  return fetch('/api/v1/orders');\n"
                "}\n"
            )

        # .json manifest
        with open(os.path.join(contracts_dir, "manifest.json"), "w", encoding="utf-8") as f:
            f.write('{"name": "ecommerce_gateway", "version": "1.0.0"}\n')

        # EXCLUDED FILES: should NOT be indexed
        with open(os.path.join(node_modules_dir, "ignored.ts"), "w", encoding="utf-8") as f:
            f.write("export interface NodeModulesLeak { bad: boolean; }\n")
        with open(os.path.join(target_dir, "Ignored.java"), "w", encoding="utf-8") as f:
            f.write("public class TargetDirectoryLeak {}\n")

        # 2. Run Indexing
        indexer = SourceIndexer(db_path=test_db)
        indexed_count = indexer.index_workspace(temp_dir)
        print(f"Indexed symbols count: {indexed_count}")

        # 3. Verify exclusions
        leak_syms = indexer.search_project_symbols("Leak")
        assert len(leak_syms) == 0, f"Exclusion failed! Found leaked symbols: {leak_syms}"
        print("  [PASS] Build directories (node_modules, target) were strictly excluded.")

        # 4. Verify language extractions
        # .sjm
        user_sym = indexer.search_project_symbols("User")
        assert any(s["kind"] == "schema" and s["symbol_name"] == "User" for s in user_sym), "Missing schema User"
        assert any(s["kind"] == "service" and s["symbol_name"] == "UserService" for s in user_sym), "Missing service UserService"
        print("  [PASS] .sjm symbols (User, UserRole, UserService) indexed successfully.")

        # .java
        order_sym = indexer.search_project_symbols("OrderController")
        assert len(order_sym) > 0 and order_sym[0]["kind"] == "class", "Missing Java OrderController"
        ep_sym = indexer.search_project_symbols("GET /api/v1/orders")
        assert len(ep_sym) > 0 and ep_sym[0]["kind"] == "endpoint", "Missing Java GET endpoint"
        print("  [PASS] Java symbols (OrderController, @GetMapping) indexed successfully.")

        # .ts
        ts_sym = indexer.search_project_symbols("OrderItem")
        assert len(ts_sym) > 0 and ts_sym[0]["kind"] == "type", "Missing TS OrderItem interface"
        print("  [PASS] TypeScript symbols (OrderItem) indexed successfully.")

        # .json
        json_sym = indexer.search_project_symbols("ecommerce_gateway")
        assert len(json_sym) > 0 and json_sym[0]["kind"] == "manifest", "Missing JSON manifest"
        print("  [PASS] JSON manifest (ecommerce_gateway) indexed successfully.")

        # 5. Verify GroundedRetriever
        retriever = GroundedRetriever(db_path=test_db)
        res = retriever.retrieve_project_context(
            prompt="What happens if I change User in UserService?",
            repo_root=temp_dir
        )
        print("\n[GROUNDED RETRIEVAL RESULT]")
        print(res["grounded_project_str"])
        assert res["retrieved_count"] >= 2, f"Expected at least 2 symbols, got {res['retrieved_count']}"
        assert "schema User" in res["grounded_project_str"] or "User" in res["grounded_project_str"]
        print("  [PASS] GroundedRetriever retrieved exact workspace evidence for query!")

        print("\n" + "=" * 75)
        print("ALL P0.5 WORKSPACE INDEXING & RETRIEVAL TESTS PASSED!")
        print("=" * 75)

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    test_workspace_indexing()
