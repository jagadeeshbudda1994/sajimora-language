"""
Sajimora Verification Test — Phase 0.4: What-If Simulation Integration
Verifies that natural language queries asking 'What happens if I change User ID to UUID?'
are accurately routed to the native in-memory simulation engine without loading 1.5B weights,
and return exact breaking-change impact and consumers.
"""

import sys
import os
import time

_curr_dir = os.path.dirname(os.path.abspath(__file__))
_ai_engine_dir = os.path.abspath(os.path.join(_curr_dir, ".."))
if _ai_engine_dir not in sys.path:
    sys.path.insert(0, _ai_engine_dir)

from importlib.machinery import SourceFileLoader

router_mod = SourceFileLoader("dual_model_router", os.path.join(_curr_dir, "dual_model_router.py")).load_module()
DualModelRouter = router_mod.DualModelRouter

def test_what_if_simulation_nl_integration():
    print("=" * 75)
    print("PHASE 0.4: WHAT-IF SIMULATION & IMPACT ANALYSIS INTEGRATION TEST")
    print("=" * 75)

    router = DualModelRouter()

    # Query directly from User's discovery in audit
    developer_query = "What happens if I change the User ID to UUID?"
    print(f"\n[QUERY] Developer: '{developer_query}'")

    start_t = time.perf_counter()
    result = router.process_developer_request(
        user_prompt=developer_query,
        context_file=r"E:\thingsboard"  # Anchor to benchmark repo
    )
    total_time = (time.perf_counter() - start_t) * 1000.0

    print(f"  • Routed Tier:        {result.routed_tier}")
    print(f"  • Execution Status:   {result.execution_status}")
    print(f"  • Action:             {result.structured_intent.get('action')}")
    print(f"  • Model A Latency:    {round(result.model_a_latency_ms, 2)} ms")
    print(f"  • Model B Latency:    {round(result.model_b_latency_ms, 2)} ms (Zero = unallocated)")
    print(f"  • Total Turn Time:    {round(total_time, 2)} ms")
    print(f"  • Notes:              {result.notes}")

    # Assertions
    assert result.routed_tier == "what_if_simulation", f"Expected what_if_simulation tier, got {result.routed_tier}"
    assert result.execution_status == "COMPLETED", f"Expected COMPLETED, got {result.execution_status}"
    assert result.model_b_latency_ms == 0.0, "Model B must NOT be loaded for sub-second what-if simulations!"

    eng_out = result.engineering_output
    assert eng_out is not None, "Expected structured simulation output in engineering_output"
    assert eng_out.get("success") is True, f"Simulation reported failure: {eng_out.get('error')}"
    assert eng_out.get("verdict") == "BREAKING_CHANGE", f"Expected BREAKING_CHANGE verdict, got {eng_out.get('verdict')}"
    assert eng_out.get("breakingConsumersCount") == 3, f"Expected 3 breaking consumers, got {eng_out.get('breakingConsumersCount')}"
    
    affected_files = eng_out.get("affectedFiles", [])
    assert any("user.service.ts" in f for f in affected_files), f"Expected user.service.ts in affected files, got {affected_files}"

    print("\n[VERIFIED OUTPUT STRUCTURE]")
    print(f"  Verdict:              {eng_out.get('verdict')}")
    print(f"  Breaking Consumers:   {eng_out.get('breakingConsumersCount')}")
    print(f"  Affected Files:       {affected_files}")
    print(f"  Suggested Fix:        {eng_out.get('suggestedFix')}")

    print("\n" + "=" * 75)
    print("ALL P0.4 WHAT-IF SIMULATION TESTS PASSED!")
    print("=" * 75)

if __name__ == "__main__":
    test_what_if_simulation_nl_integration()
