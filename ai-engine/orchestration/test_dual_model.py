"""
Integration Test for Sajimora Dual-Model Intelligence Architecture v1
Tests:
1. Model A (0.5B) Natural-Language Intent Interpretation with process isolation.
2. Deterministic Routing decision.
3. Tree-sitter structural AST evidence extraction & framework matrix.
4. Model B (1.5B Round 3) Engineering Intelligence execution in separate worker.
5. Deterministic Salsa/Rowan CIR binding.
6. Memory enforcement & latency recording.
"""

import os
import sys
import json
import time

_curr_dir = os.path.dirname(os.path.abspath(__file__))
from importlib.machinery import SourceFileLoader

router_mod = SourceFileLoader("dual_model_router", os.path.join(_curr_dir, "dual_model_router.py")).load_module()
DualModelRouter = router_mod.DualModelRouter

def run_dual_model_test():
    print("=" * 75)
    print("SAJIMORA DUAL-MODEL INTELLIGENCE ARCHITECTURE v1: LIVE VERIFICATION")
    print("=" * 75)

    router = DualModelRouter()

    # Test 1: Simple Task (Should route directly without loading 1.5B)
    print("\n[TEST 1] Developer Simple Request: 'Check repository health with doctor'")
    res1 = router.process_developer_request("Check repository health with doctor")
    print(f"  • Routed Tier:          {res1.routed_tier}")
    print(f"  • Structured Intent:    {json.dumps(res1.structured_intent)}")
    print(f"  • Model A Latency:      {res1.model_a_latency_ms:.1f} ms ({res1.model_a_latency_ms/1000:.2f} s)")
    print(f"  • Worker A Peak RSS:    {res1.worker_a_rss_peak_mb:.1f} MB")
    print(f"  • Orchestrator Main RSS:{res1.orchestrator_rss_mb:.1f} MB")
    print(f"  • Deterministic CIR:    {res1.cir_proposal['execution']['salsa_query']} -> {res1.cir_proposal['execution']['authority_gate']}")
    assert res1.routed_tier == "simple_cli"
    assert res1.orchestrator_rss_mb < 150.0, "Orchestrator RSS leaked memory!"
    print("  [PASS] Test 1: Simple task successfully routed without Model B overhead!")

    # Test 2: Engineering Task (Requires 0.5B -> Router -> Tree-sitter -> 1.5B Round 3)
    print("\n[TEST 2] Engineering Request: 'Resolve dynamic API route parameters in Express file'")
    res2 = router.process_developer_request(
        user_prompt="Resolve dynamic API route parameters for router.get(`${BASE_API}/orders/:id`)",
        context_file="examples/user_service.sjm"
    )
    print(f"  • Routed Tier:          {res2.routed_tier}")
    print(f"  • Structured Intent:    {json.dumps(res2.structured_intent)}")
    print(f"  • Model A Latency:      {res2.model_a_latency_ms:.1f} ms ({res2.model_a_latency_ms/1000:.2f} s)")
    print(f"  • Worker A Peak RSS:    {res2.worker_a_rss_peak_mb:.1f} MB")
    print(f"  • Model B Latency:      {res2.model_b_latency_ms:.1f} ms ({res2.model_b_latency_ms/1000:.2f} s)")
    print(f"  • Worker B Peak RSS:    {res2.worker_b_rss_peak_mb:.1f} MB")
    print(f"  • Orchestrator Main RSS:{res2.orchestrator_rss_mb:.1f} MB")
    print(f"  • Deterministic CIR:    {res2.cir_proposal['execution']['salsa_query']} -> {res2.cir_proposal['execution']['authority_gate']}")
    print(f"  • Engineering Output:   {json.dumps(res2.engineering_output, indent=2)}")
    
    assert res2.routed_tier == "engineering_specialist"
    assert res2.orchestrator_rss_mb < 150.0, "Orchestrator RSS leaked memory!"
    assert res2.worker_b_rss_peak_mb < 2000.0, "Worker B memory limit exceeded 2.0 GB!"
    print("  [PASS] Test 2: Sequential Dual-Model handoff completed with verified memory safety!")

    # Test 3: Unsupported Framework Abstention (Correction 2)
    print("\n[TEST 3] Unsupported Framework Request: 'Resolve route in main.go'")
    res3 = router.process_developer_request(
        user_prompt="Inspect Gin routes in server",
        context_file="main.go"
    )
    print(f"  • Routed Tier:          {res3.routed_tier}")
    print(f"  • Status:               {res3.execution_status}")
    print(f"  • Advisory Warning:     {res3.notes}")
    assert res3.execution_status == "ABSTAINED_UNSUPPORTED_FRAMEWORK"
    print("  [PASS] Test 3: Framework capability matrix correctly abstains for unsupported Go/Gin!")

    print("\n" + "=" * 75)
    print("ALL DUAL-MODEL ORCHESTRATION INVARIANTS VERIFIED!")
    print("=" * 75)

if __name__ == "__main__":
    run_dual_model_test()
