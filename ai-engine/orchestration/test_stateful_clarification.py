"""
Stateful Clarification & Dialog Memory Verification Suite — Phase 0.3
Verifies that:
1. Ambiguous initial requests pause execution with AWAITING_CLARIFICATION.
2. A unique ClarificationSession tracks original prompt, turns, and slots.
3. When the developer answers, the context is combined and resolved correctly.
"""

import os
import sys
import json
from importlib.machinery import SourceFileLoader

_curr_dir = os.path.dirname(os.path.abspath(__file__))
_ai_dir = os.path.abspath(os.path.join(_curr_dir, ".."))

router_mod = SourceFileLoader("dual_model_router", os.path.join(_curr_dir, "dual_model_router.py")).load_module()
DualModelRouter = router_mod.DualModelRouter

def test_multi_turn_clarification():
    print("=" * 75)
    print("PHASE 0.3 STATEFUL CLARIFICATION & DIALOG MEMORY VERIFICATION")
    print("=" * 75)

    router = DualModelRouter()
    store = router.session_store
    store.clear()

    # -------------------------------------------------------------------------
    # SCENARIO 1: Trivial Ambiguity ("fix it") -> Clarification -> Resolved Action
    # -------------------------------------------------------------------------
    print("\n[SCENARIO 1: TURN 1] Developer: 'fix it'")
    res1 = router.process_developer_request("fix it")
    
    print(f"  • Status:           {res1.execution_status}")
    print(f"  • Routed Tier:      {res1.routed_tier}")
    print(f"  • Session ID:       {res1.session_id}")
    print(f"  • Question Asked:   {res1.notes}")

    assert res1.execution_status == "AWAITING_CLARIFICATION", f"Expected AWAITING_CLARIFICATION, got {res1.execution_status}"
    assert res1.routed_tier == "clarification"
    assert res1.session_id is not None
    sess_id_1 = res1.session_id

    # Turn 2: Developer responds to the clarification question with specific instructions
    print(f"\n[SCENARIO 1: TURN 2] Developer answering session {sess_id_1[:8]}...:")
    print("  Developer: 'Verify contract backward compatibility for payment service'")
    res2 = router.process_developer_request(
        user_prompt="Verify contract backward compatibility for payment service",
        session_id=sess_id_1
    )

    print(f"  • Status:           {res2.execution_status}")
    print(f"  • Routed Tier:      {res2.routed_tier}")
    print(f"  • Action:           {res2.structured_intent.get('action')}")
    sess1 = store.get(sess_id_1)
    print(f"  • Session Status:   {sess1.status if sess1 else 'None'}")
    print(f"  • Session Turns:    {len(sess1.turns) if sess1 else 0}")

    assert res2.execution_status in ["READY_FOR_CLI_DISPATCH", "COMPLETED"], f"Turn 2 failed to resolve: {res2.execution_status}"
    assert res2.structured_intent.get("action") == "check_contract"
    assert sess1 is not None and sess1.status == "RESOLVED"
    print("  [PASS] Scenario 1: Multi-turn clarification successfully retained context and resolved intent!")

    # -------------------------------------------------------------------------
    # SCENARIO 2: Vague Feature ("Make the application more secure") -> Clarification -> Resolved
    # -------------------------------------------------------------------------
    print("\n[SCENARIO 2: TURN 1] Developer: 'Make the application more secure.'")
    res3 = router.process_developer_request("Make the application more secure.")

    print(f"  • Status:           {res3.execution_status}")
    print(f"  • Routed Tier:      {res3.routed_tier}")
    print(f"  • Session ID:       {res3.session_id}")
    print(f"  • Question Asked:   {res3.notes}")

    assert res3.execution_status == "AWAITING_CLARIFICATION"
    sess_id_2 = res3.session_id

    # Turn 2: Developer clarifies the exact security permission
    print(f"\n[SCENARIO 2: TURN 2] Developer answering session {sess_id_2[:8]}...:")
    print("  Developer: 'Require bearer token permission on all routes under /api/v2/protected'")
    res4 = router.process_developer_request(
        user_prompt="Require bearer token permission on all routes under /api/v2/protected",
        session_id=sess_id_2
    )

    print(f"  • Status:           {res4.execution_status}")
    print(f"  • Routed Tier:      {res4.routed_tier}")
    print(f"  • Action:           {res4.structured_intent.get('action')}")
    print(f"  • Raw Intent:       {res4.structured_intent}")
    sess2 = store.get(sess_id_2)
    print(f"  • Session Status:   {sess2.status if sess2 else 'None'}")

    assert res4.execution_status in ["READY_FOR_CLI_DISPATCH", "COMPLETED"]
    assert res4.structured_intent.get("action") == "set_permission"
    assert sess2 is not None and sess2.status == "RESOLVED"
    print("  [PASS] Scenario 2: Vague requirement dialog successfully retained context and resolved to set_permission!")

    print("\n" + "=" * 75)
    print("ALL P0.3 STATEFUL CLARIFICATION TESTS PASSED!")
    print("=" * 75)

if __name__ == "__main__":
    test_multi_turn_clarification()
