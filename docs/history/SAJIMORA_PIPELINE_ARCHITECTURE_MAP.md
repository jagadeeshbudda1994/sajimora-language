# Sajimora Pipeline Architecture Mapping

> **Phase 0 Certification Deliverable**  
> Documents the complete production pipeline flow and explicitly distinguishes production paths from legacy paths.

---

## 1. Production Pipeline Architecture

The production pipeline is repository-agnostic, language-agnostic, and enforces conservation of obligations with strict provenance continuity.

```
┌─────────────────────────────────────────────────────────────┐
│ 1. CLI Execution Layer                                      │
│    scripts/sajimora/productionCommand.ts                     │
│    - Resolves parent and candidate Git revisions            │
│    - Materializes sealed repository snapshots               │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Production Verification Core                             │
│    packages/core/.../ProductionVerificationCore.ts          │
│    - Coordinates verification stages                        │
│    - Reconciles ledger statuses                             │
│    - Guarantees empty / all-NA ledgers are NOT_APPLICABLE   │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Language Adapter Layer                                   │
│    packages/analysis/.../TypeScriptProductionAdapter.ts      │
│    - Stage 1 & 2: Project Graph Discovery & Mapping         │
│      (TypeScriptProjectGraphBuilder, AsymmetricProjectMapper)│
│    - Stage 3: TypeChecker-backed Entity Extraction           │
│      (TypeCheckerSemanticAnalyzer, ProgramSetManager)       │
│    - Stage 4: Sealed Reference & Boundary Discovery         │
│      (Explicit dynamic index, import, eval boundaries)      │
│    - Stage 5: Obligation Generation with Provenance         │
│    - Stage 6: Graded Evidence Production (AST inspection)   │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. Certified Proof Lanes & Verifiers                        │
│    packages/analysis/.../certified/integration/F0ProofLane  │
│    - Attempts F0 formal certification for admitted fragments│
│    - ProductionF0BundleProvider & Materializer              │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. Conservation Gate                                        │
│    packages/core/.../ConservationGate.ts                    │
│    - Invariant 1: Zero silent drops (|Accounted| = |Total|) │
│    - Invariant 2: Terminal totality (no duplicate verdicts) │
│    - Invariant 3: Provenance continuity                     │
│    - Invariant 4: Behavior purity (WITNESS cannot preserve) │
│    - Invariant 5: Consumer & target binding verification    │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 6. Authoritative Decision Layer                             │
│    packages/core/.../VerdictAuthorityBridge.ts              │
│    - Authoritative gate precedence:                         │
│      1. Conservation failure -> UNKNOWN (DISCOVERY_FAILURE) │
│      2. Any VIOLATED -> VIOLATED (INCOMPATIBLE_CONSUMER)    │
│      3. Empty / all-NA -> NOT_APPLICABLE                    │
│      4. Any UNKNOWN or COMPILER_STATIC -> UNKNOWN           │
│      5. All F0_FORMAL PRESERVED -> PRESERVED                │
│    (Frozen VerdictAuthority.ts hash preserved intact)       │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Distinction: Production Route vs Legacy Routes

| Pipeline Stage | Production Path (`productionCommand.ts`) | Legacy Path (`analyze.ts`, `TypeScriptV1Adapter`) |
| :--- | :--- | :--- |
| **Adapter** | `TypeScriptProductionAdapter` (v2.1.0) | `TypeScriptV1Adapter` / `TypeScriptCompatibility` |
| **Project Modeling** | Multi-project monorepo graph with asymmetric parent/candidate mapping (`ProgramSetManager`) | Single root or heuristics |
| **Entity Extraction** | Full TypeChecker symbols, overload sets, declaration merging, AST snippets | Regex/AST node visiting |
| **References** | Discovered references + explicit dynamic boundaries (`UNRESOLVED_BOUNDARY`) | Import/call scanning |
| **Obligations** | Formal `VerificationObligation` with unbroken `ProvenanceChain` | Informal diff obligations |
| **Conservation** | Strict `ConservationGate`: throws `ConservationAbortError` on any discrepancy | Advisory counts |
| **Authority** | `VerdictAuthorityBridge` using immutable gate logic | Direct `VerdictAuthority` calls or heuristic fallbacks |
| **Preservation Rule** | COMPILER_STATIC produces route compatibility only; aggregate remains UNKNOWN. Only F0_FORMAL can certify PRESERVED. | Static checks historically allowed local preservation claims. |
| **Behavior Rule** | Pure AST-verified linear scalar divergence for WITNESS; unchanged bodies without formal operational proof remain UNKNOWN. | Naive string regex (`/\*\s*(\d+)/`) matched comments, strings, and dead code. |

---

## 3. Trust Boundaries and Invariants

1. **Frozen Invariant**:  
   `packages/core/src/sajimora/authority/VerdictAuthority.ts`  
   SHA-256: `7bc9af6915eab2f1c4ad7ebf5e1e8181007021ad0c4328cdb30679dc0a0576bc`  
   Never modified or bypassed.

2. **No Heuristic Witnesses**:  
   Regex searching on body text is strictly prohibited. All operational witnesses require AST-level structural analysis confirming closed single-statement pure functions with deterministic input-output evaluation.

3. **No Unadmitted Behavior Preservation**:  
   Identical source text between parent and candidate does NOT authorize behavioral preservation certification without formal operational equivalence verification and sealed dependency isolation.
