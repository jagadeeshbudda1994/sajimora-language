# TypeScript Semantic Coverage: 652-Mismatch Root-Cause Analysis

Production code was inspected read-only and was not modified. Classification is based on a deterministic stage replay of all 652 frozen mismatches.

## Accounting

- Frozen mismatches: 652
- Classified: 652
- Unclassified: 0
- Check: **652 = 652**

## Root-cause frequency

| Root cause | Count | Pipeline stage | Query groups | Priority |
|---|---:|---|---|---|
| RC005_VIRTUAL_PATH_CANONICALIZATION_MISMATCH | 245 | EVIDENCE_GENERATION | T1-OVER, T1-PROP, T1-SIG, T2-BARREL, T3-COND, T3-MAPPED, T3-TMPLIT, T3-TUPLE, T3-UNION, T3-UTIL, T5-MERGE | P0 |
| RC001_IDENTICAL_INPUT_EXPECTED_PRESERVED | 127 | INPUT_CONTRACT | T1-HERIT, T1-RET, T2-BARREL, T2-EXPORTS, T3-COND, T3-MAPPED, T3-TMPLIT, T3-UTIL, T4-ASYNC, T4-CB, T6-DECOR, T6-HOC, T6-MIXIN, T6-POLY, T6-SYMLINK | P0_MEASUREMENT |
| RC004_CROSS_PROGRAM_TYPE_ASSIGNABILITY | 119 | EVIDENCE_GENERATION | T1-SIG, T2-ALIAS, T2-BARREL, T4-ENUM, T5-AMBIENT | P0 |
| RC002_GENERIC_CONSTRAINT_OMITTED_FROM_CHANGE_FINGERPRINT | 40 | CHANGED_SEMANTIC_ENTITIES | T1-GEN | P0 |
| RC007_JSX_CONSUMER_DISCOVERY_SELF_REFERENCE_ONLY | 40 | ACTUAL_REFERENCES_CONSUMERS | T4-JSX | P1 |
| RC008_WORKSPACE_DEPENDENCY_CLOSURE_UNAVAILABLE | 35 | PROJECT_GRAPH_MODULE_RESOLUTION | T2-WKSP | P1 |
| RC006_OPERATIONAL_FRAGMENT_UNSUPPORTED | 17 | EVIDENCE_GENERATION | T5-BODY | P2 |
| RC009_PROJECT_ENVIRONMENT_CHANGE_NOT_RECONSTRUCTED | 13 | PROJECT_GRAPH_COMPILER_ENVIRONMENT | T2-EXPORTS | P1 |
| RC011_COMPILER_STATIC_PRESERVATION_REJECTED_BY_AUTHORITY | 10 | FROZEN_VERDICT_AUTHORITY | T2-PROJREF | P1_PRODUCT_CONTRACT |
| RC003_ADDITIVE_EXPORT_LEGITIMATE_NOT_APPLICABLE | 3 | EVIDENCE_GENERATION | T2-ENV | P0_MEASUREMENT |
| RC010_RELOCATION_IDENTITY_AMBIGUOUS | 3 | CROSS_VERSION_SEMANTIC_IDENTITY | T2-ENV | P2 |

## Taxonomy details

### RC005_VIRTUAL_PATH_CANONICALIZATION_MISMATCH (245)

- Category: EVIDENCE_GENERATION
- Description: Extracted entity paths are frequently rooted (`/src/...`) while snapshot keys are relative (`src/...`). Candidate-context preflight calls readTextFile without normalization and emits MISSING_SEALED_CONSUMER_SOURCE despite source being present.
- Stage: EVIDENCE_GENERATION
- Patterns: {"VIOLATED->UNKNOWN":146,"PRESERVED->UNKNOWN":99}
- Families: IF-01, IF-02, IF-03, IF-06
- Evidence/component: TypeScriptCandidateContext.ts and virtual snapshot path contract
- Direction: Establish one canonical virtual-path representation at snapshot boundaries and use canonical reads everywhere.
- Genericity: GENERIC
- Risk: MEDIUM; priority: P0

### RC001_IDENTICAL_INPUT_EXPECTED_PRESERVED (127)

- Category: APPLICABILITY
- Description: Parent and candidate snapshots are byte-identical. The analyzer correctly finds no semantic change and creates no obligations, while the campaign oracle expects PRESERVED.
- Stage: INPUT_CONTRACT
- Patterns: {"PRESERVED->NOT_APPLICABLE":127}
- Families: IF-01, IF-04, IF-06, IF-10
- Evidence/component: None; campaign query construction/oracle semantics
- Direction: Define no-change controls as NOT_APPLICABLE or exclude them from change-verdict accuracy while retaining them as invariance tests.
- Genericity: CAMPAIGN_CONTRACT
- Risk: LOW; priority: P0_MEASUREMENT

### RC004_CROSS_PROGRAM_TYPE_ASSIGNABILITY (119)

- Category: TYPE_RELATION
- Description: The candidate TypeChecker is asked to compare a candidate ts.Type with a parent ts.Type owned by a different Program/TypeChecker. Cross-program type objects do not form a valid TypeScript assignability relation and safe changes are reported as API_NOT_ASSIGNABLE.
- Stage: EVIDENCE_GENERATION
- Patterns: {"PRESERVED->VIOLATED":119}
- Families: IF-01
- Evidence/component: TypeScriptProviderApiEvaluator.ts
- Direction: Compare contracts inside one checker-owned compatibility environment or lower both revisions to a sound cross-version type IR with directional rules.
- Genericity: GENERIC
- Risk: HIGH; priority: P0

### RC002_GENERIC_CONSTRAINT_OMITTED_FROM_CHANGE_FINGERPRINT (40)

- Category: CHANGE_DETECTION
- Description: Generic type-parameter constraints change, but the signature fingerprint remains `(x: T) => T`; dependencyHash/typeParameters differ and are ignored when assigning UNCHANGED.
- Stage: CHANGED_SEMANTIC_ENTITIES
- Patterns: {"VIOLATED->NOT_APPLICABLE":20,"PRESERVED->NOT_APPLICABLE":20}
- Families: IF-05
- Evidence/component: TypeCheckerSemanticAnalyzer.ts; TypeScriptProductionAdapter.ts identity/change comparison
- Direction: Include normalized type-parameter constraints/defaults and other public generic semantics in API fingerprints and semantic deltas.
- Genericity: GENERIC
- Risk: MEDIUM; priority: P0

### RC007_JSX_CONSUMER_DISCOVERY_SELF_REFERENCE_ONLY (40)

- Category: JSX_SEMANTICS
- Description: Reference discovery finds the props type reference inside the provider component but misses the JSX consumer in the separate consumer file. Evaluation then rejects the self-reference as PROVIDER_CONSUMER_OVERLAP.
- Stage: ACTUAL_REFERENCES_CONSUMERS
- Patterns: {"VIOLATED->UNKNOWN":20,"PRESERVED->UNKNOWN":20}
- Families: IF-08
- Evidence/component: TypeCheckerSemanticAnalyzer.ts JSX/reference discovery; TypeScriptCandidateContext.ts
- Direction: Resolve JSX tag symbols through aliases to component/props identities and exclude provider-internal references from external consumer completeness.
- Genericity: GENERIC
- Risk: HIGH; priority: P1

### RC008_WORKSPACE_DEPENDENCY_CLOSURE_UNAVAILABLE (35)

- Category: WORKSPACE_PROJECT_GRAPH
- Description: Workspace package imports cannot be reconstructed in the sealed compiler environment, so provider evidence emits DEPENDENCY_CLOSURE_UNAVAILABLE and no confirmed consumers are found.
- Stage: PROJECT_GRAPH_MODULE_RESOLUTION
- Patterns: {"VIOLATED->UNKNOWN":18,"PRESERVED->UNKNOWN":17}
- Families: IF-01
- Evidence/component: TypeScriptProjectGraphBuilder.ts; ProgramSetManager.ts; sealed compiler host/module resolver
- Direction: Build workspace/package edges from manifests and lockfiles, then resolve each revision using its actual project/package topology.
- Genericity: GENERIC
- Risk: HIGH; priority: P1

### RC006_OPERATIONAL_FRAGMENT_UNSUPPORTED (17)

- Category: EVIDENCE_GENERATION
- Description: Behavioral obligations reach the restricted operational evaluator, which cannot materialize/prove the changed fragment and emits OPERATIONAL_FRAGMENT_UNSUPPORTED; consumer checks also encounter the path boundary.
- Stage: EVIDENCE_GENERATION
- Patterns: {"PRESERVED->UNKNOWN":9,"VIOLATED->UNKNOWN":8}
- Families: IF-09
- Evidence/component: TypeScriptOperationalEvaluator.ts; TypeScriptCandidateContext.ts
- Direction: Expand only formally justified operational fragments and retain UNKNOWN for behavior outside the supported proof domain.
- Genericity: GENERIC
- Risk: HIGH; priority: P2

### RC009_PROJECT_ENVIRONMENT_CHANGE_NOT_RECONSTRUCTED (13)

- Category: MODULE_RESOLUTION
- Description: A changed package/exports environment is represented as unresolved identity PROJECT_ENVIRONMENT_CHANGED instead of reconstructing and comparing the two resolution environments.
- Stage: PROJECT_GRAPH_COMPILER_ENVIRONMENT
- Patterns: {"VIOLATED->UNKNOWN":13}
- Families: IF-01
- Evidence/component: TypeScriptProductionAdapter.ts environment change boundary; project/package resolver
- Direction: Reconstruct parent and candidate package-export resolution independently and compare selected declarations with provenance.
- Genericity: GENERIC
- Risk: HIGH; priority: P1

### RC011_COMPILER_STATIC_PRESERVATION_REJECTED_BY_AUTHORITY (10)

- Category: ASSURANCE_BOUNDARY
- Description: Every obligation has COMPILER_STATIC/PRESERVED evidence, but the core marks non-F0 preservation UNCERTIFIED_UNKNOWN and frozen VerdictAuthority intentionally rejects certification.
- Stage: FROZEN_VERDICT_AUTHORITY
- Patterns: {"PRESERVED->UNKNOWN":10}
- Families: IF-01
- Evidence/component: ProductionVerificationCore.ts assurance classification; TypeScriptProductionF0Materializer.ts evidence availability; VerdictAuthority unchanged
- Direction: Provide qualifying F0 proof for a narrowly defined property, or expose compiler type-compatibility as a non-authoritative result without calling it certified behavioral preservation.
- Genericity: GENERIC
- Risk: VERY_HIGH; priority: P1_PRODUCT_CONTRACT

### RC003_ADDITIVE_EXPORT_LEGITIMATE_NOT_APPLICABLE (3)

- Category: APPLICABILITY
- Description: A newly exported declaration has no historical contract or historical consumer to preserve; provider evaluation explicitly emits EXPORTED_API_ADDED/NOT_APPLICABLE.
- Stage: EVIDENCE_GENERATION
- Patterns: {"PRESERVED->NOT_APPLICABLE":3}
- Families: IF-01
- Evidence/component: TypeScriptProviderApiEvaluator.ts
- Direction: Retain the semantic rule; align reporting so additive API is distinguished from preservation rather than weakening NOT_APPLICABLE.
- Genericity: CAMPAIGN_CONTRACT
- Risk: LOW; priority: P0_MEASUREMENT

### RC010_RELOCATION_IDENTITY_AMBIGUOUS (3)

- Category: SEMANTIC_IDENTITY
- Description: A renamed/relocated declaration is matched only heuristically and deliberately marked AMBIGUOUS_IDENTITY, preventing certification.
- Stage: CROSS_VERSION_SEMANTIC_IDENTITY
- Patterns: {"PRESERVED->UNKNOWN":3}
- Families: IF-01
- Evidence/component: TypeScriptProductionAdapter.ts relocation identity mapping
- Direction: Use export graph, alias lineage, module resolution and declaration semantics to prove relocations; retain ambiguity when proof is absent.
- Genericity: GENERIC
- Risk: HIGH; priority: P2

## Required focused analyses

### Zero obligations

167 mismatches generated zero obligations: 127 byte-identical parent/candidate controls (RC001), and 40 real generic-constraint changes hidden by incomplete fingerprints (RC002).

### NOT_APPLICABLE

170 mismatches returned NOT_APPLICABLE: 127 legitimate no-change cases (RC001), 40 incorrect applicability failures after missed generic changes (RC002), and 3 legitimate additive-export cases (RC003).

### Decidable to UNKNOWN

363 decidable cases returned UNKNOWN: 245 path-canonicalization failures (RC005), 17 restricted operational fragments (RC006), 40 missed JSX consumers/self-reference overlap (RC007), 35 workspace dependency closures (RC008), 13 unreconstructed project environments (RC009), 3 ambiguous relocations (RC010), and 10 intentional authority rejections of compiler-static preservation (RC011).

### False VIOLATED

All 119 false VIOLATED results are RC004. Every violation came from API_COMPATIBILITY using TYPESCRIPT_DIRECTIONAL_PROVIDER_ASSIGNABILITY_V1; no consumer or behavioral evaluator produced these false violations.

### PRESERVED blockage

Of 427 expected PRESERVED cases: 119 became false VIOLATED (RC004); 99 became UNKNOWN through path canonicalization (RC005); 17 through workspace closure (RC008); 20 through JSX discovery (RC007); 9 through unsupported operational proof (RC006); 3 through ambiguous identity (RC010); 10 had complete COMPILER_STATIC/PRESERVED evidence but frozen authority intentionally rejected non-F0 preservation (RC011); 127 were identical-input NOT_APPLICABLE controls (RC001); 20 missed generic changes (RC002); and 3 were legitimate additive-export NOT_APPLICABLE cases (RC003).

## Ranked engineering backlog

1. P0: establish canonical virtual paths end-to-end (RC005, 245).
2. P0: replace cross-Program ts.Type comparison with a sound same-checker or cross-version IR relation (RC004, 119).
3. P0: include public generic constraints/defaults in semantic fingerprints (RC002, 40).
4. P0 measurement: separate identical-input and additive-API applicability controls from preservation accuracy (RC001 + RC003, 130; no production weakening).
5. P1: implement compiler-proven JSX consumer discovery (RC007, 40).
6. P1: reconstruct workspace dependency closure (RC008, 35).
7. P1: reconstruct changed package/export environments per revision (RC009, 13).
8. P1 product contract: add qualifying proof only for narrowly supported preservation properties or report compiler compatibility separately; do not modify frozen authority (RC011, 10 observed after other blockers).
9. P2: strengthen relocation identity proof using export/alias lineage (RC010, 3).
10. P2: expand formally justified operational fragments while retaining UNKNOWN elsewhere (RC006, 17).

The complete mismatch-to-root-cause mapping, obligation/reference status, and evidence summary is in semantic_coverage_failure_ledger_652.json. Raw per-stage evidence is in semantic_coverage_mismatch_diagnostic_v1.json.
