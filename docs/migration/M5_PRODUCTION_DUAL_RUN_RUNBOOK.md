> **STATUS (2026-11-04): BLOCKED.** No genuine Stage 1 compiler exists in this
> repository. The independent audit found the previous Stage 1 binaries were
> 2.5 KB ExitProcess stubs. This document is a target runbook only and must not
> be cited as evidence of a working dual-run deployment. See
> `verification/REMEDIATION-2026-11-04.md`.

# Sajimora Migration Milestone M5: Production Dual-Run & Hot-Standby Runbook

## 1. Overview
This runbook governs the production execution of Milestone M5 as mandated by Section 3 of the **Sajimora Unified Master Specification v1.0**.
Following the successful self-hosting compilation and verification of Stage 1 (Milestones M0–M3.5), this policy defines the dual-run execution parameters and fail-closed hot-standby fallback.

---

## 2. Dual-Run Architecture

```
                       [Incoming Compilation Request]
                                     │
                     ┌───────────────┴───────────────┐
                     ▼                               ▼
       [Primary: Sajimora Stage 1]      [Standby: Rust Verifier Engine]
                     │                               │
                     └───────────────┬───────────────┘
                                     ▼
                   [Independent Reference Verifier Oracle]
                                     │
                    ┌────────────────┴────────────────┐
         (Equivalence Verified)               (Divergence Detected)
                    │                                 │
                    ▼                                 ▼
         [Serve Stage 1 Artifact]            [FAIL-CLOSED FALLBACK]
                                           [Serve Rust Artifact + Alert]
```

---

## 3. Automated Rollback Triggers

Any of the following automated conditions immediately abort Stage 1 artifact promotion and route production traffic to the Rust reference toolchain:

1. **AST or IR Hash Divergence:** Any bitwise or semantic divergence between Stage 1 and Rust compiler outputs (`EquivalenceStatus::Divergent`).
2. **Contract Integrity Digest Mismatch:** Discrepancy in canonical SHA-256 integrity hash calculation or Ed25519 signature payload.
3. **Execution Latency SLA Violation:** If Stage 1 compiler execution time exceeds 1.5x the Rust reference compiler baseline.
4. **Memory Arena Leak / Exhaustion:** Failure to reclaim memory within the lexical request lifecycle.

---

## 4. 90-Day Hot-Standby Policy

- **Standby Duration:** 90 continuous production calendar days.
- **Authoritative Fallback:** The Rust reference compiler and verifier binaries remain fully built, tested, and ready in production images.
- **Decommissioning Gate:** Only upon zero divergence incidents across 100,000 continuous production compilations during the 90-day period may the Rust compiler be marked cold-standby.

