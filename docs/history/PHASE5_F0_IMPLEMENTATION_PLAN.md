# Phase 5 implementation plan: Certified Evidence & Semantic Proof

**Status:** implementation plan for review; no implementation included.  
**Scope:** `TS_FINITE_CONTRACTS_F0` only.  
**Protocol:** `SAJIMORA_CERTIFIED_EVIDENCE_V1`.  
**Controlling design:** the complete approved “Phase 5 — Certified Evidence & Semantic Proof” specification in this task's preceding response (sections 0–17). No repository Markdown copy of that approved specification was found. This plan does not treat the older repository Phase 5 warm-query/artifact descriptions as that specification.  
**Planning date:** 2026-09-19.  
**Inspected HEAD:** `b7327e8fe3dacbe254f7857831a9493702e78756`; the working tree contains substantial pre-existing modifications and untracked work. HEAD alone does not identify the inspected implementation.  
**Deliverable exception:** only this Markdown plan is written, as explicitly requested. Source code, tests, configuration, databases, and existing artifacts are not changed.

## 1. Non-negotiable boundaries

1. Leave `VerdictAuthority.ts` byte-for-byte unchanged. Its gate order, violation precedence, empty-closure behavior, and verdict vocabulary remain frozen.
2. Leave modified-file Case-B identity uncertainty unchanged. No AST/name/type equivalence, unique candidate, Git similarity, compiler ID, or hypothetical edit replay may upgrade it.
3. Keep the Phase 0–4 execution path unchanged when certified mode is not selected. Introduce no silent certified-to-legacy fallback.
4. F0 is an evidence producer and independently checked normalization path, not a second verdict engine.
5. Admit only verified environment inputs, syntax, bindings, contexts, and proof rules. Unsupported or incomplete conditions produce UNKNOWN for the certified obligation.
6. Do not infer deletion from a missing candidate contract. Do not infer a binding from a matching name. Do not infer closure completeness from an empty list of reported failures.
7. No repository/query-specific rules, confidence scores, network acquisition during verification, dependency installation, or repository-code execution.
8. Optimize for provable, computable, replayable, sound results. There is no UNKNOWN-reduction acceptance target.
9. A failed certified evaluation is atomic: neither partial COMPATIBLE nor partial INCOMPATIBLE results can leak to authority. A fully verified negative proof is different from a failed proof attempt.
10. F0 implements exact occurrence coverage. General abstract interpretation, pure superset-only authority, provenance-based identity, and broader TypeScript fragments are excluded.

### 1.1 Recorded safety anchors

Raw-byte SHA-256 at planning time:

| Artifact | SHA-256 |
|---|---|
| `packages/core/src/sajimora/authority/VerdictAuthority.ts` | `7bc9af6915eab2f1c4ad7ebf5e1e8181007021ad0c4328cdb30679dc0a0576bc` |
| `packages/analysis/src/sajimora/languages/typescript/identity/TypeScriptCrossVersionIdentity.ts` | `b5a4680bbaad6068c3d9132c2bb5ee941427fec1b06867648387f42b33ca4eeb` |
| `scripts/campaign/real_campaign_results.json` | `d66b5d277d49770ec27fa5dae8e102c78cb19f6aa4130403d42a7972b7133656` |
| `scripts/campaign/real_campaign_results.golden.json` | `4805ad8a4d84ff45a62826fe51844fabf1cb407a647ce7e971b16d9f8fbb37fd` |

The local TypeScript package reports 5.9.3. This observation is not a compiler-distribution integrity certificate. Re-record the working-tree inventory and relevant hashes before implementation; do not reset or discard existing work to establish a baseline.

## 2. Current implementation connections

Reference IDs below identify existing files, functions, and types. Every proposed module/change in sections 3 and 4 names its connection here. Line numbers describe the inspected working tree and may move during implementation.

| ID | Current file/function/type | Constraint or connection |
|---|---|---|
| R01 | [VerdictAuthority.ts](E:/sajimora-v32/packages/core/src/sajimora/authority/VerdictAuthority.ts:8): `CompleteProofEvidence`, `evaluateProof`, `evaluatePreflight` | Frozen final authority and normalization target. INCOMPATIBLE is examined before completeness. |
| R02 | [AuthorityIntegrationLayer.ts](E:/sajimora-v32/packages/analysis/src/sajimora/compatibility/AuthorityIntegrationLayer.ts:38): `ReconcileOptions`, `reconcileAndIntegrate` | Existing added/omitted/ambiguous/excluded-site reconciliation, structural tree validation, scope clearance. |
| R03 | [proofTree.ts](E:/sajimora-v32/packages/core/src/sajimora/types/proofTree.ts:101): `TypeRelationResult`, `validateProofTree`, `validateSubTree` | Legacy structural checks are not independent semantic replay. Keep unchanged. |
| R04 | [identity.ts](E:/sajimora-v32/packages/core/src/sajimora/types/identity.ts:1): `CrossVersionIdentityBundle`, mapping/lifecycle types; [TypeScriptCrossVersionIdentity.ts](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/identity/TypeScriptCrossVersionIdentity.ts:297): `TypeScriptTargetIdentityMapper.mapOne` | Frozen identity prerequisites; modified-file matches remain UNRESOLVED. |
| R05 | [CandidateDeletionProof.ts](E:/sajimora-v32/packages/analysis/src/sajimora/identity/CandidateDeletionProof.ts:12): `proveCandidateBindingAbsent` | Deletion/absence is separate evidence, not a missing-row inference. F0 initially does not add deletion proof rules. |
| R06 | [GitObjectReader.ts](E:/sajimora-v32/packages/analysis/src/sajimora/snapshots/GitObjectReader.ts:3): `entries`, `blob`, `batchBlobs`; [GitRepository.ts](E:/sajimora-v32/packages/analysis/src/sajimora/snapshots/GitRepository.ts): object transport | Collect original bytes and inventory. Recheck returned content; do not inherit locale sorting as canonical ordering. |
| R07 | [SnapshotFilesystem.ts](E:/sajimora-v32/packages/analysis/src/sajimora/snapshots/SnapshotFilesystem.ts:6): `materialize` | Existing snapshots materialize/copy symlinks on Windows. Certified namespace evidence must retain original Git modes/targets rather than infer them from materialized paths. |
| R08 | [command.ts](E:/sajimora-v32/scripts/sajimora/command.ts:9): `resolveDependencyStore`, `runAnalyzeCommand` | Lockfile comparison is not an exact-byte historical dependency seal. Add explicit certified dispatch, not a stronger label on this result. |
| R09 | [TypeScriptProgramBuilder.ts](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/programs/TypeScriptProgramBuilder.ts): `TypeScriptSnapshotInput`, `TypeScriptProgramBuilder.build`; [DualTypeScriptProgramBuilder.ts](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/programs/DualTypeScriptProgramBuilder.ts): `build`, `compare` | Programs/options and configuration relation are candidate evidence and frozen Phase 3 infrastructure; F0 independently validates its supported environment profile. |
| R10 | [VirtualDependencyResolver.ts](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/programs/VirtualDependencyResolver.ts:62): `mapPath`; [AnalysisContext.ts](E:/sajimora-v32/packages/analysis/src/sajimora/context/AnalysisContext.ts:152): `getUniverseSourceFiles` | Live dependency paths and loaded files are not sealed namespace/coverage evidence. |
| R11 | [CanonicalExtractor.ts](E:/sajimora-v32/packages/analysis/src/sajimora/extractor/CanonicalExtractor.ts:127): `resolveOverloadSignature`; [ConsumerDiscoveryCoordinator.ts](E:/sajimora-v32/packages/analysis/src/sajimora/closures/ConsumerDiscoveryCoordinator.ts:7): `discover` | External declarations currently trigger uncertainty; seven legacy closures remain unchanged, with verified F0 projections supplied separately. |
| R12 | [TypeScriptUsageSpecializer.ts](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/specialization/TypeScriptUsageSpecializer.ts:367): `specializeTypeReference`; [TypeScriptCompatibility.ts](E:/sajimora-v32/packages/analysis/src/sajimora/compatibility/TypeScriptCompatibility.ts:184): `evaluatePhase4Site` | F0 must construct all directional constraints; do not squeeze initialization and downstream obligations into one legacy expected type. |
| R13 | [Phase4SemanticProvider.ts](E:/sajimora-v32/packages/analysis/src/sajimora/compatibility/Phase4SemanticProvider.ts:44): `Phase4SemanticProvider`; [ProofTreeBuilder.ts](E:/sajimora-v32/packages/analysis/src/sajimora/compatibility/ProofTreeBuilder.ts): builders | Existing DTO boundary and presentation tree format; not the F0 proof kernel. |
| R14 | [PipelineB.ts](E:/sajimora-v32/packages/analysis/src/sajimora/pipelines/PipelineB.ts:29): `PipelineBExecutionOptions`, `execute`; final reconciliation at line 635 | Explicit certified entry before legacy semantic discovery/evaluation. Certified calls must not pass through unchecked compatibility callbacks. |
| R15 | [closure.ts](E:/sajimora-v32/packages/core/src/sajimora/types/closure.ts): `RepositoryAnalysisUniverse`, `ClosureEvidence`; [usage.ts](E:/sajimora-v32/packages/core/src/sajimora/types/usage.ts): `UsageSite`; [obligation.ts](E:/sajimora-v32/packages/core/src/sajimora/types/obligation.ts): `ProofObligation`, `SemanticScopeReason` | Exact normalization target. No speculative site may be represented as certainly bound. |
| R16 | [relation.ts](E:/sajimora-v32/packages/core/src/sajimora/types/relation.ts:208): `canonicalJson`; [IndexIdentity.ts](E:/sajimora-v32/packages/analysis/src/sajimora/indexed/IndexIdentity.ts:32): `hashCanonical` | Existing ordering/hash precedents. Certified codec must additionally reject duplicate keys/undefined and type invalid payloads. |
| R17 | [GenerationIndexDatabase.ts](E:/sajimora-v32/packages/analysis/src/sajimora/indexed/GenerationIndexDatabase.ts:105): `beginGeneration`, `putArtifact`, `publish`, `verifyManifestMembers` | Transactional publication precedent; existing `BoundCompletenessCertificate` is not a semantic proof. New store stays separate. |
| R18 | [IndexedPairDeriver.ts](E:/sajimora-v32/packages/analysis/src/sajimora/indexed/IndexedPairDeriver.ts:25): `derive`; [IndexedQueryEngineV2.ts](E:/sajimora-v32/packages/analysis/src/sajimora/indexed/IndexedQueryEngineV2.ts:62): `assertCertificates`, `toUsageSite` | Unresolved mappings must not become deletion because `after` is absent; persisted SAME site flags are not accepted as F0 identity evidence. Leave legacy behavior untouched and bypass it for certified mode. |
| R19 | [IndexedPublicDispatcher.ts](E:/sajimora-v32/packages/analysis/src/sajimora/indexed/IndexedPublicDispatcher.ts): `dispatch`; [WarmIndexedQueryEngine.ts](E:/sajimora-v32/packages/analysis/src/sajimora/query/WarmIndexedQueryEngine.ts:81): `evaluateCommitPair` | Explicit protocol dispatch to a new verified warm path. No live fallback on missing certificates. |
| R20 | [SemanticIngestionWorker.ts](E:/sajimora-v32/packages/analysis/src/sajimora/ingestion/SemanticIngestionWorker.ts:434): `ingestCommitPair`; [PersistentSemanticProvider.ts](E:/sajimora-v32/packages/analysis/src/sajimora/storage/PersistentSemanticProvider.ts): provider; [SemanticIndexDatabase.ts](E:/sajimora-v32/packages/analysis/src/sajimora/storage/SemanticIndexDatabase.ts): completeness records | Existing ingestion is not upgraded in place. New certified ingestion stores proofs and bytes; ordinary cached DTOs are advisory only. |
| R21 | [arguments.ts](E:/sajimora-v32/scripts/sajimora/arguments.ts:4): `AnalyzeArguments`, `parseArguments`; [artifact.ts](E:/sajimora-v32/scripts/sajimora/artifact.ts:473): `serializePhase1Artifact`, `writeArtifactAtomically` | Explicit opt-in and separately versioned certified result artifact. Preserve existing serialized artifacts. |
| R22 | [core Sajimora barrel](E:/sajimora-v32/packages/core/src/sajimora/index.ts), [analysis barrel](E:/sajimora-v32/packages/analysis/src/index.ts), [package.json](E:/sajimora-v32/package.json), [run-tsx.cjs](E:/sajimora-v32/scripts/test-runtime/run-tsx.cjs) | Controlled exports/test registration. Existing runner can execute isolated new tests without a runner change. |
| R23 | [campaign_runner.ts](E:/sajimora-v32/scripts/campaign/campaign_runner.ts:364), [run_real_campaign.ts](E:/sajimora-v32/scripts/campaign/run_real_campaign.ts), [verify_campaign_quality.ts](E:/sajimora-v32/scripts/campaign/verify_campaign_quality.ts:14) | Add a parallel certified campaign harness. Legacy golden counts and the existing unsafe-positive flag are not new proof oracles. |
| R24 | [Phase 0–3 engineering specification](E:/sajimora-v32/SAJIMORA_NEXT_PHASES_ENGINEERING_SPEC.md:580), [Phase 4 specification](E:/sajimora-v32/SAJIMORA_V33_PHASE4_SPEC.md:68), [frozen verdict algebra](E:/sajimora-v32/SAJIMORA_V32_9_SPECIFICATION.md:28) | Preserve historical expectations, lifecycle exclusions, and authority. Older permissive correspondence prose cannot override frozen Case-B. |

## 3. Exact new production modules

All paths in this section are repository-relative proposed additions, not existing files. Prefixes abbreviate directories only; concatenate prefix and filename to obtain the exact path.

**C = `packages/core/src/sajimora/certified/`**

| New file | Responsibility | Existing connection | Stage |
|---|---|---|---|
| `C/contracts.ts` | Seven wire contracts, typed references, F0 terms, fact/rule/conclusion unions, verification result | R01, R03, R04, R15 | PR1 |
| `C/protocol.ts` | Protocol/profile/rule IDs, artifact domains, resource profile, sorting contracts | R16, R18 | PR1 |
| `C/blockers.ts` | Closed certified blocker vocabulary and stage/location payloads; no verdict logic | R01, R15 | PR1 |
| `C/canonicalEncoding.ts` | Strict JSON decode, canonical encode, domain-separated hashes, exact-byte validation | R16 | PR1 |
| `C/schemas.ts` | Runtime validation of all tagged contracts; structural validation only | R03, R15 | PR1 |
| `C/index.ts` | Local export surface; production barrels connect only in integration stage | R22 | PR1 |

**A = `packages/analysis/src/sajimora/certified/`**

| New file | Responsibility | Existing connection | Stage |
|---|---|---|---|
| `A/environment/EnvironmentCollector.ts` | Gather Git bytes, input inventories, metadata and proposed manifests | R06–R10 | PR2 |
| `A/environment/EnvironmentVerifier.ts` | Replay revision, namespace, root/config and historical-basis evidence | R06, R08, R09 | PR2 |
| `A/environment/SealedFilesystem.ts` | Immutable logical namespace; no live filesystem fallbacks | R07, R10 | PR2 |
| `A/environment/RestrictedResolutionVerifier.ts` | Checked F0 resolution probes and package boundaries | R09–R11 | PR2 |
| `A/closure/DependencyClosureProducer.ts` | Produce root/edge/fixed-point claims | R11 | PR3 |
| `A/closure/DependencyClosureVerifier.ts` | Independently enumerate dependencies, roots, negative probes and fixed point | R11, R15 | PR3 |
| `A/fragment/F0Grammar.ts` | Closed syntax/option/context productions and exhaustive classifier | R09, R12 | PR4 |
| `A/fragment/F0BindingVerifier.ts` | Lexical binding, module exports, named aliases and unique declaration groups | R04, R11 | PR4 |
| `A/fragment/F0TypeVerifier.ts` | Independent scalar/record/signature extraction and supported expression typing | R12, R13 | PR4 |
| `A/fragment/FragmentAdmissionVerifier.ts` | Check every admitted syntax node and profile precondition | R02, R15 | PR4 |
| `A/identity/FrozenIdentityGate.ts` | Replay/revalidate frozen identity inputs; never invent correspondence | R04, R05, R18 | PR4 |
| `A/obligations/HistoricalObligationGenerator.ts` | Parent-context constraints and exact context-to-obligation mapping | R12–R15 | PR5 |
| `A/obligations/ObligationVerifier.ts` | Independently reconstruct each required constraint and its direction | R12, R13 | PR5 |
| `A/coverage/CoverageProducer.ts` | Full-domain syntax ledger, exact occurrence and exclusion claims | R11, R15 | PR5 |
| `A/coverage/CoverageVerifier.ts` | Omission checking and real occurrence projection; no heuristic pruning | R02, R11, R15 | PR5 |
| `A/proof/ProofProducer.ts` | Deterministic derivation producer; untrusted for correctness | R12, R13 | PR5 |
| `A/proof/RuleRegistry.ts` | Closed premise/conclusion replay rules | R03, R13 | PR5 |
| `A/proof/ProofChecker.ts` | Verify DAG, all premises, exact relations and negative witnesses | R03, R13 | PR5 |
| `A/proof/VerificationBudget.ts` | Checker-owned size/depth/work accounting | R03 | PR2 |
| `A/integration/CertifiedEvidenceNormalizer.ts` | Checked multi-obligation aggregation into existing DTOs | R01–R03, R13, R15 | PR6 |
| `A/integration/CertifiedEvaluationOrchestrator.ts` | Atomic verified flow, failure preflight, then frozen authority | R01, R02, R14 | PR6 |
| `A/integration/NormalizationVerifier.ts` | Verify normalization and post-reconciliation do not broaden evidence | R01, R02, R15 | PR6 |
| `A/storage/CertifiedArtifactStore.ts` | Separate immutable bytes/certificates store and atomic publication | R17, R20 | PR7 |
| `A/storage/CertifiedIngestionWorker.ts` | Produce/verify/publish certified bundles | R17, R20 | PR7 |
| `A/query/CertifiedWarmQueryEngine.ts` | Reverify loaded bundle and rerun normalizer/authority | R18–R20 | PR7 |
| `A/index.ts` | Public certified analysis exports; no unchecked trusted-token constructor | R22 | PR6 |

**New script modules**

| Exact file | Responsibility | Connection | Stage |
|---|---|---|---|
| `scripts/sajimora/certifiedArtifact.ts` | Certified result/receipt serialization, source of truth is verified bundle | R21 | PR6 |
| `scripts/campaign/run_certified_f0_campaign.ts` | Replay all 28 full query keys under explicit F0 protocol | R23 | PR8 |
| `scripts/campaign/verify_certified_f0_campaign.ts` | Proof/gate/regression assertions, not count optimization | R23 | PR8 |

Do not create a certified wrapper that merely returns legacy `isComplete`, `verified`, or SAME flags. Do not implement optional lineage acquisition, general SMT, abstract interpretation, broad TypeScript resolution, or a second language adapter in these modules.

## 4. Exact modifications and unchanged modules

### 4.1 Required existing-file edits, in later implementation PRs only

| Existing file | Concrete planned edit | Connection/stage |
|---|---|---|
| `package.json` | Add `test:phase5-certified-contracts` in PR1. Add separate later certified suite/campaign commands without changing legacy scripts. | R22; PR1/PR8 |
| `packages/core/src/sajimora/index.ts` | Export new wire protocol API only when integration is ready. | R22; PR6 |
| `packages/analysis/src/index.ts` | Export certified orchestrator and later store/query API; no checker-token constructors. | R22; PR6/PR7 |
| `packages/core/src/sajimora/types/obligation.ts` | Add diagnostic reason `TS_CERTIFIED_FINITE_FRAGMENT`; no semantic flag or gate changes. | R15; PR6 |
| `packages/analysis/src/sajimora/pipelines/PipelineB.ts` | Add explicit discriminated certified request path after frozen obligation validity checks and before legacy discovery. Dispatch the entire request to the new orchestrator. Leave legacy branch unchanged. | R14; PR6 |
| `packages/analysis/src/sajimora/compatibility/AuthorityIntegrationLayer.ts` | Add opt-in certified reconciliation mode that cannot clear scope without checked authorization; retain legacy behavior by default. Reconciliation may demote but never promote beyond the verified input. | R02; PR6 |
| `scripts/sajimora/arguments.ts` | Add explicit valued flags `--proof-mode legacy\|certified-f0`, `--evidence-store`, and `--certified-bundle` with mutually consistent validation. Default remains legacy. | R21; PR6 |
| `scripts/sajimora/command.ts` | Branch certified invocation before normal dependency-store/program assumptions; use sealed inputs and new certified output serializer. Keep old output schema/path unchanged in legacy mode. | R08, R21; PR6 |
| `packages/analysis/src/sajimora/query/WarmIndexedQueryEngine.ts` | Add optional protocol-tagged dispatch at entry. Certified requests delegate to `CertifiedWarmQueryEngine`; no certified proof reconstructed from legacy completeness metadata. | R19; PR7 |
| `packages/analysis/src/sajimora/indexed/IndexedPublicDispatcher.ts` | Extend request as a discriminated protocol union; keep existing V2 request default. Certified branch opens the separate certified store. | R19; PR7 |

Use a separate `CertifiedArtifactStore` and certified artifact serializer. Consequently F0 requires **no changes** to `SemanticIndexDatabase`, `GenerationIndexDatabase`, their schemas, `IndexIdentity`, `IndexedQueryEngineV2`, `IndexedPairDeriver`, `SemanticIngestionWorker`, `PersistentSemanticProvider`, or legacy `artifact.ts`. These are interoperability boundaries and precedents, not semantic authorities for F0. This is the minimal isolation choice permitted by the approved architecture.

No new dependency is planned; do not change `package-lock.json` merely to register scripts. If implementation discovers a necessary dependency, review that as a separate explicit scope change.

### 4.2 Explicitly untouched

- `packages/core/src/sajimora/authority/VerdictAuthority.ts` (R01).
- Frozen identity mapper, consumer identity policies, and deletion proof logic (R04/R05).
- Legacy relation engine, semantic rules, Type IR extraction and usage specialization (R12/R13).
- Legacy `validateProofTree` and `ProofTreeBuilder` implementations (R03/R13).
- Legacy canonical serializer and path normalization (R15/R16).
- Existing seven closures and import pruner (R11).
- Existing Phase 0–4 normative documents, expected verdicts, and campaign goldens (R23/R24).

When an existing frozen input cannot be independently justified for F0, return UNKNOWN instead of changing its semantics.

## 5. Wire schema plan

The records below are implementation schemas, not executable code. `Ref<K>` means a typed artifact reference with `{kind: K, digest: lowercase SHA-256 hex}`. The checker resolves and validates the referenced artifact; a digest is not a proof. All arrays declare whether they are ordered or sets. All records are closed: reject unknown fields and duplicate keys. Numeric counters are bounded nonnegative safe integers. Optional values use explicit `null`, not omitted keys.

### 5.1 Shared records

- `Anchor = {projectId, fileId, utf16Start, utf16End, syntaxKind}`. Spans refer to the exact UTF-8-decoded file; decoding must be strict. Line/column are derived, not identity. Byte digests never use decoded/normalized text.
- `FileId` is a manifest-local logical path identifier; no environment digest in its definition. Certificate references pair it with an environment digest, preventing self-hash cycles.
- `Vertex = {projectId, fileId}`; different project contexts are distinct.
- `FileEntry = {fileId, logicalPath, byteLength, bytesRef, mode, kind, origin, provenanceRefs}`. `kind` includes SOURCE, DECLARATION, CONFIG, PACKAGE_METADATA, TOOLCHAIN, OTHER. `origin` records Git, archive, captured output, or toolchain; unsupported origins cannot be admitted merely because schema-valid.
- `ProjectEntry = {projectId, configFileIds, effectiveOptions, optionsDerivationRef, roots, references, referenceMode}`.
- `PackageEntry = {packageInstanceId, logicalRoot, metadataFileId, originEvidenceRefs, installationMappingRef, workspaceProjectIdOrNull}`.
- `DependencyEdge = {edgeKind, from: Vertex, anchorOrNull, resolutionFactRefOrNull, targetVertices, metadataFileIds}`.
- `ResolutionFact = {request, resolverProfileId, orderedProbes, metadataFileIds, selectedTargetOrNull, outcome}`. Probes contain logical path and EXISTS/MISSING decision, independently replayed against the namespace.
- `AmbientRoot = {vertex, originKind, rootSelectionEvidenceRef}`.
- `AugmentationFact = {sourceAnchor, targetScopeOrModule, resolutionFactRefOrNull, declarationAnchors, groupId}`. F0 records detection but rejects augmented semantic groups.
- `F0Type` is the closed scalar/record type grammar in section 9; aliases are separately traced before canonical expansion.
- `F0Signature = {orderedRequiredParameters, returnTypeOrVoid}`; no hidden receiver, predicate, optional, generic or overload state.
- `FactRef` is discriminated by BYTE, ROOT, BINDING, TYPE, IDENTITY, LIFECYCLE, RELEVANCE, PARENT_VALIDITY, CONSTRAINT, or COVERAGE. Do not replace it with a generic untyped string.

### 5.2 EnvironmentManifest

Required fields:

`{schemaVersion, repositoryId, revision: {commitId, treeId, parentSelection}, environmentBasis, historicalBindingEvidenceRefs, namespace: {pathPolicyId, caseSensitivity, unicodePolicy, files, symlinks, directoryInventory, completenessEvidenceRefs}, compiler: {packageVersion, distributionDigest, parserProfileId, semanticProfileId}, projects, packages, rootSelectionPolicyId, admittedRoots, ambientRoots, generatedArtifacts, boundaryPolicyId, inputEvidenceRefs}`.

Producer: EnvironmentCollector. Verifier: EnvironmentVerifier plus checked resolver/configuration profile. Each byte, namespace/root, metadata, compiler and provenance field has its own replay obligation. Manifest has no self digest and no complete/verified flag. Roots are independently derived, not chosen by the proof producer. A reconstructed repository-defined environment must not be mislabeled as an observed historical build.

### 5.3 DependencyClosureCertificate

Required fields:

`{schemaVersion, environmentRef, rootPolicyId, rootVertices, reachedVertices, dependencyEdgeRefs, resolutionFactRefs, augmentationFactRefs, declarationGroups, traversalCoverage, boundaryDischarges, ruleSetId}`.

`traversalCoverage` binds every reached vertex to its full parse-tree digest and every dependency syntax anchor. Declaration groups contain all members, even when they force rejection. `ClosureCertificate` is an alias for this contract, not a second certificate format. F0 permits no unresolved edge disguised as a boundary discharge.

### 5.4 FragmentAdmissionCertificate

Required fields:

`{schemaVersion, environmentRef, closureRef, profileId, syntaxCoverage, declarationTableRef, bindingProofRefs, typeDerivationRefs, aliasTopologicalOrder, consumerContextAnchors}`.

`syntaxCoverage` maps each syntax node to an admitted production ID or an explicitly allowed administrative/trivia classification. The checker traverses the whole relevant syntax tree and tests totality and uniqueness. Certificate contains no producer-selected semantic slice. Unsupported findings produce a rejected attempt, not a successful partial certificate.

### 5.5 SemanticObligation

Required fields:

`{schemaVersion, parentEnvironmentRef, candidateEnvironmentRef, targetIdentityEvidenceRef, historicalOccurrenceAnchor, lifecycleEvidenceRef, relevanceEvidenceRef, contextKind, historicalEvidenceRefs, candidateEvidenceRefs, parentValidityProofRef, requiredRelations}`.

Each required relation contains `{relationId, kind, sourceTermRefOrNull, targetTermRefOrNull, position, contextFactRefs}`. Kinds are ASSIGNMENT_ACCEPTS, PARAMETER_ACCEPTS_ARGUMENT, RETURN_SATISFIES_CONTEXT, MEMBER_AVAILABLE, FRESH_OBJECT_ACCEPTANCE, and ARITY. Directions and premises are defined in section 11. Relations are not interchangeable merely because both operands are types.

### 5.6 SemanticProof

Required fields:

`{schemaVersion, obligationRef, ruleSetId, nodes, rootNodeIds, claimedConclusion}`.

Each node has `{nodeId, ruleId, premises, conclusion}`. `ruleId` selects a closed premise schema in section 12; `conclusion` is a typed judgment, not arbitrary explanatory text. Parent-child references form an acyclic DAG and cannot reference another obligation/environment accidentally. `claimedConclusion` is COMPATIBLE or INCOMPATIBLE. UNKNOWN is a failure/blocked attempt, not a semantic theorem.

Node IDs are content-derived from the rule, ordered premise references and conclusion, bottom-up; identical subproofs deduplicate. No timestamps, random IDs, traversal-order counters, compiler allocation IDs or claimed work counters enter proof identity.

### 5.7 CoverageCertificate

Required fields:

`{schemaVersion, parentEnvironmentRef, candidateEnvironmentRef, targetIdentityEvidenceRef, fragmentAdmissionRefs, mode: EXACT, historicalSyntaxDomainRef, actualOccurrenceRefs, analysisOccurrenceRefs, dependencyGraphRef, transferRuleSetId, contextDispositionLedger, occurrenceToObligationMap, exactProjectionProofRef, nonemptyActualWitnessRefOrNull, exclusionProofRefs}`.

Every historical semantic context receives one checked disposition: covered by named obligations, unrelated by checked binding/type-dependency facts, or excluded under a verified frozen lifecycle rule. No unclassified contexts are permitted. Actual sites retain their real bindings. Extra downstream constraints attach to their genuine originating occurrence; they do not create fabricated target-bound identifiers. If truthful projection into the legacy occurrence vocabulary is unavailable, reject.

General SOUND_SUPERSET wire profiles are not implemented in F0. If received, reject UNSUPPORTED_COVERAGE_MODE. A sound internal worklist may contain extra constraints, but authoritative projection remains exact.

### 5.8 Phase5EvidenceBundle

Required fields:

`{schemaVersion, claimKind: HISTORICAL_TYPED_CONTRACT_PRESERVATION, repositoryId, parentEnvironmentRef, candidateEnvironmentRef, obligationRequestRef, identityEvidenceRef, dependencyClosureRefs, fragmentAdmissionRefs, semanticObligationRefs, semanticProofRefs, coverageRef, normalizationProfileId, ruleSetId, resourceProfileId}`.

F0 accepts no lineage evidence as an identity upgrade. Omit a lineage capability entirely from its authoritative request schema. Unrelated future artifacts may be stored under separate kinds but cannot enter this bundle.

All successful bundles bind the complete set of relation roots to their obligations. Missing/duplicate/extra proof roots, mismatched profiles, or foreign environment references reject the bundle. No verdict, verified flag, complete flag, or persisted trusted token exists in the bundle.

### 5.9 Lifecycle and invalidation

| Contract | Invalidated by | Producer / verifier |
|---|---|---|
| EnvironmentManifest | Any source/metadata byte, path, namespace, origin, config, roots, toolchain or basis change | Collector / EnvironmentVerifier |
| DependencyClosureCertificate | Manifest, root policy, dependency grammar or resolver rule change | ClosureProducer / ClosureVerifier |
| FragmentAdmissionCertificate | Closure, syntax, binding, profile or grammar change | Admission producer / AdmissionVerifier |
| SemanticObligation | Target identity, occurrence/lifecycle, parent expectations, candidate contract or environment change | ObligationGenerator / ObligationVerifier |
| SemanticProof | Obligation, operand, rule set, context policy or premise change | ProofProducer / ProofChecker |
| CoverageCertificate | Universe, target, occurrence domain, exclusion, obligation mapping or dependency rule change | CoverageProducer / CoverageVerifier |
| Phase5EvidenceBundle | Any member/ref, protocol, identity, normalization or resource profile change | Assembler / top-level verifier |

Schema validity is checked before semantic verification. A schema-valid artifact does not establish any fact. Rejected artifacts may be retained for diagnostics but never published as authoritative inputs.

## 6. Canonical serialization and hash strategy

Connections: R03/R16/R17. Do not change existing canonicalJson or existing artifact hashes.

1. Strict decoder detects duplicate keys before object construction; reject invalid UTF-8, trailing data, forbidden numbers, unpaired Unicode surrogates in protocol strings, and unknown record fields.
2. Protocol strings retain their exact scalar values; do not Unicode-normalize identifiers or raw source. Paths use explicit logical `/` components. Reject ambiguous case-folding collisions and unsupported filesystem name encodings.
3. Encode objects with binary-ordered keys; encode integers as canonical base-10 safe integers. Encode semantic numeric literals in a dedicated normalized representation, not an arbitrary JSON floating-point field. Distinguish source bytes from semantic value normalization.
4. Set arrays sort by canonical member encoding; reject duplicate semantic members unless the schema explicitly allows multiplicity. Ordered arrays such as parameters, probes and operation derivations preserve order.
5. Hash `domain || NUL || schemaVersion || NUL || canonicalPayloadBytes`. Domains distinguish manifests, closures, admissions, obligations, proofs, coverage, bundles, source bytes, publication records and query keys.
6. Do not place an artifact's own digest in its hashed payload. Ref graphs are acyclic at artifact level. Manifest-local IDs avoid manifest/certificate cycles.
7. Compare canonical type structures for equality; a matching digest is only an index/cache lookup. Detect same digest/different stored bytes as corruption, never overwrite.
8. Keep exact raw file bytes and lengths. No CRLF, BOM, path-root, comment or whitespace rewriting before input hashing.
9. Retain raw package/config bytes and the ordered semantics they induce. Sorting a parsed metadata object must not erase export-condition ordering.
10. Require byte-identical canonical re-encoding on publication. Operational telemetry is a separate nonsemantic receipt.

PR1 known-answer vectors use literal expected digests computed independently of the production encoder. Round-trip tests alone are insufficient. Cross-process and input-order tests must agree. Resource policy changes invalidate query/verification keys even when an unchanged semantic proof remains separately addressable.

## 7. Independent checker architecture and trusted computing base

Connections: R01–R04, R09, R12/R13. The producer and checker may share immutable wire types and the admitted grammar specification. They must not share a function whose unchecked answer constitutes the semantic conclusion being verified.

Verification sequence:

1. Strict decode/schema validation and reference resolution under budget.
2. Recheck exact inputs, historical environment basis, namespace and root policy.
3. Replay closure and supported resolution independently.
4. Reparse files; reconstruct lexical/module bindings and F0 terms.
5. Revalidate frozen identity and lifecycle evidence against both exact environments.
6. Recompute fragment membership and parent historical context validity.
7. Reconstruct expected obligations and compare with the proposed complete set.
8. Replay semantic proof DAGs, including negative evidence.
9. Recompute coverage/projection and check all exclusions.
10. Issue an immutable in-process verification object scoped to bundle digest, request, profiles and exact inputs.
11. Normalize, reconcile, verify the normalized result, and only then call existing authority.

The verified object is not serializable as trust. Only the checker creates it, and callers cannot promote a raw DTO with a type assertion or a public factory. The process boundary is the enforcement boundary; TypeScript branding is not a sandbox. Untrusted stored input is always decoded and replayed.

| Component | Trust disposition |
|---|---|
| Producer, TypeScript assignability, cached IR, reported proof success | Untrusted suggestions; cannot discharge F0 premises |
| F0 proof checker, grammar/rule specification, normalizer and normalization checker | Trusted and subject to rule-by-rule soundness review |
| Pinned TypeScript parser and decoding/runtime primitives | Initial TCB; semantic checker answers are not the F0 proof oracle |
| Existing frozen Phase 3 implementation and any compiler binding machinery needed to replay it | Explicit inherited identity TCB; not claimed to be newly verified by F0 |
| Frozen VerdictAuthority | Trusted final algebra, unchanged |
| Manifest and package/dependency metadata | Untrusted until replayed against committed/authenticated roots |
| Git/object transport | Evidence source; check object/tree/request bindings; no lineage guarantee |
| Resolver producer | Untrusted; F0 checker contains a restricted independently replayed resolver |
| Database and file store | Untrusted; immutable references are revalidated |
| OS, runtime, parser distribution and cryptographic primitives | Explicit platform assumptions |

### 7.1 Identity gate: no replay shortcut

`FrozenIdentityGate` must verify that the target, all participating occurrences, and exclusions bind to the same request/environment pair as the proof. It may reuse the existing frozen producer under sealed inputs; it may not infer a more permissive result. A persisted `status: SAME_DECLARATION`, `identityResult: SAME`, or `isComplete` field is not sufficient.

The exact frozen evaluator/profile that produced the mapping is recorded. If offline reproduction requires unavailable Phase 3/compiler input, warm evaluation returns UNKNOWN. F0 does not promise compiler-free warm identity replay. A stronger self-contained identity certificate would be a separate capability.

The live modified-file mapper inspected here does not yield SAME for such matches. The indexed deriver has its own same-file-hash path (R18); do not combine favorable pieces from different identity paths to construct an identity neither path proved. Also do not transform `IDENTITY_UNPROVEN` plus absent `after` into SYMBOL_DELETED. A supported relation proof can exist without being eligible for an authoritative cross-revision verdict.

## 8. Environment and dependency closure implementation

Connections: R06–R11/R15. This section fixes a deliberately narrow initial environment admission boundary; it does not widen F0 semantics.

### 8.1 Initial input and resolver profile

Implement `F0_ENV_GIT_SEALED_V1` first:

- Every semantic source/declaration/config/package-metadata input must have exact historical Git-tree provenance in the admitted repository namespace, including committed vendored declarations. Original bytes under a directory named `node_modules` are neither rejected nor trusted merely due to that name.
- Untracked current installations and matching lockfiles do not qualify. Schema support for VERIFIED_PACKAGE_ARCHIVE and RECORDED_BUILD does not create an acceptance rule. Uncommitted archives/captured builds require an independently specified provenance adapter; they remain UNKNOWN in the first F0 release.
- This is an intentional conservative first evidence profile: it can certify already available committed external declarations, but does not promise recovery for ordinary untracked installed packages. Adding acquisition/provenance adapters later does not change type semantics and requires its own review.
- The original project must have `noLib: true`, `allowJs: false`, strict supported options, and explicit controlled ambient roots. Never rewrite a project to satisfy the profile. Syntax diagnostics are fatal to admission, even if a parser returns a recovery AST.
- Begin with explicit `files` roots and a finite declared project set. Root-policy verification enumerates repository configs and explains every project included/excluded. Unsupported root selection (`include`/glob discovery, custom hosts) returns UNKNOWN; a producer-selected target-only project slice is forbidden.
- Admit a single supported Node10-style resolution profile and ordinary static relative paths; same profile and supported semantic options on both sides. Exact extension/probe order is defined and tested before PR2 merges. No fallback to a different module-resolution mode.
- Bare package entry imports may be admitted only when metadata and installation layout are Git-backed and lookup inventory is complete. Bare package entry imports may resolve package metadata by strictly checking the `types`, `typings`, and `main` fields in that exact order of precedence. The first field present determines the resolution target. If the selected field is malformed or does not resolve within the sealed namespace, verification fails closed; there is no fallback to lower-precedence fields. Reject conditional exports/imports, `typesVersions`, package self-resolution variants, ambiguous field combinations or unsupported subpath rules rather than approximate them.
- Explicit named imports/re-exports and triple-slash path edges are supported. `types`, `lib`, config `extends`, path aliases, project-reference output redirection, and unsupported reference modes are detected and recorded but initially rejected if their replay rule is absent. Empty `types` is not permission to ignore an actual directive.
- In-repository workspace links are accepted only if original link bytes and a finite nonescaping target chain can be reproduced exactly. Escapes, cycles, case aliases, submodules without admitted trees, and unrepresentable logical paths return UNKNOWN.
- Material changes to semantic configuration or compiler profile are unsupported. Nonsemantic options must be explicitly classified by the fixed profile; unknown options are not silently ignored.

The production analyzer's own tsconfig is not required to belong to F0; F0 admission applies to the analyzed repository. Tests construct small explicitly admitted repositories. This plan does not claim the 28-query repositories meet these conditions.

### 8.2 Closure procedure

Graph vertices are `(projectId, fileId)`, not just paths. Build `R0` from all independently admitted consumer-universe roots and ambient roots. Starting only from the changed provider's imports is insufficient because it misses reverse consumers.

For each reached vertex, independently parse and enumerate:

1. static value/type imports, side-effect imports, named/star re-exports;
2. triple-slash path/types/lib references;
3. metadata/config/project-reference dependencies consulted by resolution;
4. ambient declarations, augmentation targets and declaration group participants;
5. required generated-input origin relationships.

Dependency discovery must see unsupported constructs too. Detecting a dynamic import, wildcard export, augmentation or unsupported resolver feature produces a blocker rather than pretending the edge does not exist.

Worklist algorithm:

1. Verify complete namespace and root inventory.
2. Sort initial vertices with protocol binary ordering.
3. Pop an unvisited vertex; validate bytes, parse and enumerate all dependency anchors.
4. For each supported edge, replay ordered resolution probes against sealed namespace. Negative probes are checked facts, not absent cache entries.
5. Add targets and any newly applicable ambient/declaration participants.
6. Repeat until no new vertex, edge or declaration-group membership appears.
7. Compare recomputed graph, syntax anchor coverage and root set with proposed certificate.
8. Reject any unresolved/unsupported/unaccounted boundary. Only then produce a verified closure result.

Module graph cycles terminate via the visited set. Type alias cycles fail fragment admission. Unsupported module semantics are not made safe merely because graph traversal terminates.

Completeness proof: the checker establishes roots `R0 ⊆ C`, exhaustive supported dependency enumeration, and `Dependencies(C) ⊆ C`. Induction gives every fixed-point iteration inside C and thus the least fixed point inside C. The independently verified namespace and root policy prevent a producer from making this theorem vacuous by omitting a project/file. Optional reachability witnesses prove minimality, which is not needed for sound coverage.

### 8.3 Special boundaries

- **Generated declarations:** committed `.d.ts` bytes may serve as the exact declaration input without claiming that source generated them correctly. A source-correspondence claim needs additional verified derivation; absent it, do not substitute declarations for source. Do not run generators.
- **Default libraries:** no filename whitelist; the initial profile requires original `noLib: true`. A future library summary is not part of F0.
- **Merging/augmentation:** complete detection/grouping is mandatory even though semantic admission rejects them. Declaration-merging participants cannot be hidden by an import-only graph.
- **Package roots:** retain package-instance and project context. The same name/version at two install locations is not automatically the same declaration.
- **Missing dependency bytes:** retain a precise ENVIRONMENT_INPUT_MISSING blocker. Do not read current working-tree bytes as a fallback.
- **Unsupported consumers:** JavaScript in the declared consumer universe is unsupported, not absent. A typed-only bounded claim must match the explicitly accepted existing analysis universe and must not silently narrow a repository-wide request.

## 9. F0 semantic implementation boundary

Connections: R12/R13/R15/R24. Implement a checker for a recognized subset, not a second general TypeScript compiler.

### 9.1 Type terms

Supported scalar terms: `never`, `string`, `number`, `boolean`, `null`, `undefined`, supported string/number/boolean literals, and finite scalar unions. Normalize duplicate scalar alternatives; `true | false` is boolean. A primitive absorbs its literal alternatives. Semantic numeric values and literal spelling must have explicitly checked conversion rules, including -0; do not infer values from display strings.

Supported records/interfaces: a nonempty finite set of required readonly, noncomputed, nongeneric properties with scalar types. One interface declaration only; no extension/merge. Empty records are initially unsupported because TypeScript's `{}`/empty-interface behavior is not ordinary record semantics. Nested records and record unions remain unsupported.

Aliases: acyclic, transparent type aliases with binding-origin evidence. Expansion yields canonical terms while retaining the origin graph for coverage. Equal expanded terms do not imply cross-revision declaration identity.

Signatures: a uniquely bound named callable with a single explicit signature, required parameters of supported types, and supported return type or return-position `void`. No implicit `this`, predicates, assertions, constructor signatures, optional/default/rest parameters, overloads or generics. No callable values, callbacks or method bivariance.

### 9.2 Expression/context grammar

Admit literals, checked identifier uses, typed immutable const initialization, contextually typed non-spread object literals, readonly property reads, direct calls, and explicit simple return contexts. Function bodies, when in the universe, must be traversed and belong to the supported straight-line grammar; arbitrary implementations are not skipped.

F0 does not model control flow, runtime effects, recursion through executable calls, or arbitrary inference. Reject loops, branching/narrowing, writes, getters, spread, destructuring, computed names, JSX, decorators, await/yield, class semantics and dynamic calls. Module cycles are allowed only if export/binding resolution has a unique finite result and no unsupported type/call cycle is needed.

Leaf inference must be specified precisely, not delegated to unchecked `getTypeAtLocation`. Distinguish a literal expression's type, a variable's declared type, a widening literal and an object-literal's contextual/freshness status. In the first checker, admit identifier uses only when the supported rules determine their type without unmodeled flow refinement; otherwise return F0_EXPRESSION_TYPING_UNSUPPORTED. In particular, do not assume an annotated union local retains that union at every use or that every const initializer stays a literal type. PR2's semantic-profile review must fix the production/rule table and golden examples before PR4 implementation.

Require explicit historical contexts for produced call values in the first implementation. `const v = provider()` followed by inferred downstream constraints is UNKNOWN unless the complete context is covered by an explicitly admitted rule; do not compare the candidate to an invented stronger historical requirement and call its failure VIOLATED. Straight-line immutable aliases are allowed only where their exact static types and every use are reconstructed.

### 9.3 Unsupported list and policy

Generics, conditional/mapped/indexed-access/template literal types, intersections, recursive types, `any`, unsupported `unknown`, assertions, `satisfies`, non-null assertions, optional members, arrays, tuples, index signatures, callable objects, mutable fields, classes, inheritance, overrides, constructors, overloads, predicate/assertion signatures, JSX, dynamic imports, CommonJS dynamic forms and JavaScript consumers are unsupported.

Do not silently reduce these using the TypeScript checker and call the original syntax F0. Even if the compiler produces a simple output type, admitting that reduction would require a new independently replayed rule and is outside this first fragment.

Fragment admission covers every semantic syntax node in both declared environments, not a selected list of references. No query-specific syntactic exceptions; no package-name exceptions; no unsupported code omitted because no direct reference was found.

## 10. Historical consumer and obligation construction

Connections: R04/R05/R11–R15. Keep declaration identity, within-snapshot binding, lifecycle and semantic relevance separate.

1. Establish exact request target and frozen target mapping. Unknown target identity stops certified authority evaluation.
2. Enumerate all parent syntax contexts in the verified domain. Construct exact lexical/import/re-export/type-dependency graphs.
3. Record every actual target reference and every supported historical relation whose constraint depends on that target through an admitted alias/member/signature chain.
4. Preserve source anchors and project context. Match to existing canonical occurrence IDs by a checked bijection of anchors/roles/bindings, not substring names or unchecked offsets.
5. Replay lifecycle evidence. STABLE_CHANGED_SAME_COMMIT still uses parent expectations. Added consumers are excluded only with verified added lifecycle. Removed/binding-removed cases require the existing admissible exclusion evidence; ambiguous cases block.
6. Reconstruct parent expression/annotation types and prove the historical relation was valid. A pre-existing error cannot be relabeled a newly violated obligation.
7. Extract the candidate provider contract and all its admitted dependencies from the candidate environment. Freeze other historical expectations as required by the approved proposition; do not repair them using candidate consumers.
8. Generate every required directional constraint for each context. Assign stable relation IDs from anchor, role, position and relation kind.
9. Attach downstream constraints to a genuine occurrence with a checked dependency path. A downstream identifier bound to a different local symbol is never forged as directly bound to the changed declaration.
10. Independently regenerate the constraint set in ObligationVerifier. Missing, duplicated, extra or reversed relations invalidate the proposed set.

F0 target-deletion proofs are initially unsupported. It may carry/report existing deletion blockers, but it must not invent a candidate `never` type to obtain a verdict. A future deletion proof adapter needs its own reviewed contract; R05 remains unchanged.

An unchanged source file can have changed contract dependencies; do not infer historical type equality from file equality. Conversely, successful contract comparison does not justify modified-file identity.

## 11. Assignment/call/return/member rule plan

Connections: R12/R13; normalize to R01/R03/R15 only after independent checking. All failed-relation evidence denotes a typed-contract failure, not an assertion that a runtime crash must occur.

| Rule ID | Checked premises | Conclusion / failure witness |
|---|---|---|
| `F0.TYPE.LITERAL` | Exact literal anchor, pinned lexical/value conversion | Canonical scalar expression term |
| `F0.TYPE.ANNOTATION` | Parsed supported annotation and checked binding | Canonical annotated term |
| `F0.TYPE.ALIAS` | Resolved declaration, acyclic expansion derivation | Expanded term with preserved dependency origin |
| `F0.TYPE.RECORD` | Complete required readonly property enumeration, supported scalar members | Record term; unknown flags reject |
| `F0.REL.SCALAR` | Supported scalar normal forms | Every source alternative is included in target; otherwise a symbolic/literal alternative excluded by target |
| `F0.REL.NEVER_SOURCE` | Verified source is never; supported target | Type-level inclusion, not a witness that an inhabited value exists |
| `F0.REL.RECORD` | Target required members, source member set, member subproofs | Readonly structural relation; missing member/type-refutation witness |
| `F0.REL.FRESH_OBJECT` | Real object-literal context, freshness rule, full keys, target record | Required and excess-property constraints; exact offending key witness |
| `F0.OBL.INITIALIZATION` | Historical initializer typing, valid old context, candidate accepted annotation | `historical supplied type <= candidate accepted type` |
| `F0.OBL.ARGUMENT` | Historical argument typing, unique candidate signature and parameter index | `historical argument type <= candidate parameter type` |
| `F0.OBL.ARITY` | Exact historical argument count, explicit required candidate parameters | Accepted required arity; missing required position or prohibited excess arity witness under pinned call rules |
| `F0.OBL.RETURN_CONTEXT` | Actual parent required type from explicit admitted context; candidate return | `candidate provided type <= historical required type` |
| `F0.OBL.DISCARDED_RETURN` | Actual standalone statement-call syntax and complete admitted use | No return-value constraint; still check argument/arity obligations |
| `F0.OBL.MEMBER_READ` | Checked receiver origin, explicit historical read/context, candidate member | Member exists and candidate member type satisfies actual historical requirement |
| `F0.COMPOSE.ALL` | Exact list of all required obligations, each independently proven | Compatible occurrence |
| `F0.COMPOSE.RELEVANT_FAILURE` | Valid historical context, identity/lifecycle, exact relevance and one fully refuted required relation | Incompatible occurrence with concrete proof-backed witness |

Record structural assignment permits supported extra source members for nonfresh values, but fresh-object checks are context-specific. Never turn failure of a sufficient but nonnecessary abstraction into INCOMPATIBLE. If the checker only proves a sufficient relation and cannot establish the exact countercondition, emit UNKNOWN.

For scalar unions, do not use an unsound “each source member fits one target member” shortcut where target members collectively cover a primitive (notably boolean). Normalize the complete admitted scalar algebra first. Refutation of broad string/number against a finite literal union may use a deterministically selected excluded literal under the bounded literal set, checked by the verifier. The proof is a static relation counterexample; actual historical relevance still has a separate proof.

Parameters and returns have opposite contract directions. Writable properties are rejected, so no hidden mutable-record covariance exception exists. Function/callback subtyping is not part of F0. A candidate consumer repair cannot discharge the frozen parent constraint.

Example adversarial direction check: parent `type T = number | string; const x: T = "old";` and candidate T = number yields the literal initializer constraint `"old" <= number`, not `number <= number | string`. An isolated relation proof can reject it. The end-to-end verdict still remains UNKNOWN if the target is Case-B.

## 12. Proof replay and negative/relevance handling

Connections: R03/R04/R13. Store all premises as tagged refs; never as self-reported booleans.

Additional rule families:

- `F0.ENV.BYTES`, `F0.ENV.NAMESPACE`, `F0.ENV.ROOTS`: exact evidence and admitted basis.
- `F0.RESOLVE.RELATIVE`, `F0.RESOLVE.PACKAGE_ENTRY`: exact profile, probes and target.
- `F0.CLOSURE.ENUMERATION`, `F0.CLOSURE.FIXED_POINT`: root and edge totality.
- `F0.BIND.LOCAL`, `F0.BIND.IMPORT`, `F0.BIND.REEXPORT`: scopes, ordered declaration sets, unambiguous bindings.
- `F0.ADMIT.PRODUCTION`: grammar production and every child.
- `F0.RELEVANCE.PATH`: real historical target binding or supported origin/dependency path.
- `F0.COVERAGE.EXACT`: complete syntax/context/disposition ledger and exact projection.
- `F0.NORMALIZE.EQUIVALENT`: existing DTO claims follow from checked proof conclusions.

For each rule, RuleRegistry fixes exact premise kinds/counts, permitted context, deterministic recomputation and conclusion schema. Unknown IDs, extraneous premises, wrong snapshots, circular refs, omitted premises and mismatched conclusions fail.

Negative acceptance requires ALL of:

1. exact historical occurrence and nonexcluded participating lifecycle;
2. accepted frozen target/consumer identity;
3. verified relevance to this obligation, not merely membership in a candidate set;
4. parent relation validity;
5. actual required candidate relation, not a stronger convenience condition;
6. independently replayed refutation and witness;
7. successful verification of the declared F0 admission domain and all proof prerequisites.

F0 requires complete admission for its run before releasing any new negative result. It does not weaken the authority's existential violation semantics: it simply does not claim to have a valid F0 witness when its own prerequisites fail. Valid legacy results in legacy mode are unchanged.

Never forward INCOMPATIBLE when identity is uncertain and merely hope a later identity gate blocks it: R01 checks incompatibility first. Never set EVALUABLE on a speculative match. Never let a forged witness string satisfy semantic replay just because legacy structural validation accepts its shape.

## 13. Coverage and omission-proof strategy

Connections: R02/R11/R15. There are three independently checked domains:

1. **File/project domain:** sealed namespace and root/closure proof.
2. **Syntax/semantic-context domain:** every parsed node classified by F0 grammar; every historical operation assigned a disposition.
3. **Occurrence/obligation domain:** all actual relevant contexts map to exact canonical sites and all required relations.

CoverageVerifier regenerates these domains from raw admitted inputs. It does not compare the producer's consumer list to a second copy of the same list. The certificate must establish:

`all historical supported contexts = covered contexts + proved unrelated contexts + valid excluded contexts`, with disjoint, exhaustive dispositions.

Named re-exports need verified downstream traversal; excluding the exporter cannot drop downstream consumers. Duplicate names resolve by file/project/scope/declaration, never spelling. Two project contexts for one file cannot be deduplicated by filename alone. Empty categories among the seven legacy closures require grammar/closure absence proofs.

Actual target relevance follows from the defined historical typed-dependency proposition, not similarity. A structurally unrelated type with the same shape is not automatically a consumer. If structural influence cannot be represented by the admitted context rules and truthful canonical projection, return UNKNOWN.

Sound overapproximation may be used internally only to schedule additional checks. If all members are safe it supplies a sufficient safety theorem, but F0 still requires exact projection into R15. A speculative incompatible member is never a violation. Pure superset-only certification and new may-bound usage fields are out of scope.

Preserve the empty-closure distinction: require a real nonempty evaluable historical witness for PRESERVED. A conservative set of unrelated sites cannot manufacture one. Verified actual emptiness reaches the existing NOT_APPLICABLE branch.

## 14. Phase 4 normalization and authority integration

Connections: R01–R03/R13–R15/R21. Do not use `TypeScriptCompatibility.evaluatePhase4Site` to recompute the certified result using the old one-expected-type interface.

Normalized flow:

`bundle -> strict validation -> independent replay -> verified internal object -> existing-format CompleteProofEvidence -> reconcileAndIntegrate(certified mode) -> NormalizationVerifier -> VerdictAuthority.evaluateProof`.

### 14.1 Exact DTO translation

- `ProofObligation`: retain original target, mutation provenance and relation. Validate applicability and real-mutation characterization; do not fabricate a trigger solely to get a positive fixture.
- `analysisUniverse`: populate from the verified project/file domain. If a runtime legacy view needs absolute paths, use a deterministic in-memory projection outside canonical artifacts; do not run legacy host-dependent path inference on logical IDs. Canonical output retains logical paths.
- Seven `ClosureEvidence` records: exact genuine occurrences, verified category completeness, and no suppressed failures. Unsupported categories are empty only when admission proves they cannot occur.
- `UsageSite`: bind exact parent occurrence, true declared binding, accepted lifecycle and identity; preserve exclusions. Frozen identity failures cannot be normalized to SAME.
- `CompatibilityResult`: aggregate every checked relation for that occurrence. No omitted return/member/initialization sub-obligation. Failures use a genuine `IncompatibilityWitness` whose evidenceChain refers to the certified derivation.
- `TypeRelationResult`: create a presentation/compatibility tree with supported legacy field values, a distinct certified rule namespace and all checked child derivations. Do not relabel an arity failure as a different semantic relation merely to fit a field; if truthful representation is not possible, return NORMALIZATION_UNREPRESENTABLE until the additive DTO design is reviewed.
- `SpecializedUsageContract`: where the legacy evidence envelope requires one, provide the actual historical contextual summary and retain the full constraint vector in the certified bundle; do not claim this summary alone discharged the obligation.
- `semanticScope`: false only with verified admission and coverage; diagnostic reason `TS_CERTIFIED_FINITE_FRAGMENT`.

Legacy proof trees have their own depth/work limits (R03). Normalization must meet both profiles; exceeding the older validator limit is UNKNOWN. Do not silently truncate a proof or falsify work/depth fields.

### 14.2 Reconciliation constraints

Certified mode in R02 must be explicitly selected by the new orchestrator, not by a producer-controlled payload flag. It retains omission, identity and exclusion demotions, but scope clearance requires checker-issued authorization. NormalizationVerifier compares post-reconciliation evidence with the certified conclusions. Unexpected additions, exclusions, scope promotions or status changes reject the certified run; expected fail-closed demotions remain UNKNOWN.

Existing callbacks such as `evaluateCompatibility` in R14 are not accepted for certified requests. Exported public APIs accept raw requests/artifacts; only verified internal objects reach normalization.

### 14.3 Failure result mapping

Use existing `evaluatePreflight` for certified failures with an existing `AuthorityDecisionReason`; add detailed certified blocker codes in diagnostic data, not new verdict semantics. Examples: identity -> UNCERTAIN_IDENTITY; environment -> DISCOVERY_FAILURE/UNREADABLE_INPUT/PARSE_FAILURE; closure -> INCOMPLETE_CLOSURE; fragment -> UNSUPPORTED_SEMANTIC_SCOPE; invalid/missing semantic proof -> UNDECIDABLE_COMPATIBILITY; resource/runtime -> ENGINE_RUNTIME_FAILURE. Gate may identify `CERTIFIED_*` stage while verdict remains UNKNOWN.

The top-level certified request must not preserve partial incompatible results when returning a failure. A successful fully checked bundle is the only input to evaluateProof. No alternative API assigns a final PRESERVED/VIOLATED value itself.

## 15. Fail-closed and resource matrix

| Condition | Certified behavior |
|---|---|
| Wrong schema, duplicate JSON keys, unknown fields/rule IDs, malformed refs | Reject before semantic processing; UNKNOWN |
| Missing historical bytes, manifest namespace unproven, current-node_modules substitution | UNKNOWN; no live fallback |
| Unsupported origin/capture protocol or project/resolver mode | UNKNOWN; schema recognition is not admission |
| Parse recovery, missing root, config ambiguity, unresolved reference | UNKNOWN |
| Any merging/augmentation/unsupported syntax or unsupported contextual inference | UNKNOWN |
| Case-B/ambiguous identity, foreign target/lifecycle evidence | UNKNOWN; no new identity rule |
| Missing candidate contract | UNKNOWN; never automatic deletion/never |
| Missing parent validity or negative relevance proof | UNKNOWN; no VIOLATED |
| Missing context/occurrence/obligation, failed exclusion proof | UNKNOWN |
| Invalid/cyclic proof, operand tampering, stale profile | UNKNOWN |
| Normalization cannot faithfully represent a checked claim | UNKNOWN; do not weaken or fake DTO fields |
| Cold/warm store corruption or incomplete publication | UNKNOWN / operational diagnostic, no live fallback |
| Checker work/depth/size/timeout/memory exhaustion | Atomic UNKNOWN; discard partial success and negative results |
| Verified nonempty exact domain and all proofs compatible | Existing authority may emit PRESERVED |
| Fully verified relevant failed relation | Existing authority may emit VIOLATED |
| Verified empty evaluable domain | Existing authority emits NOT_APPLICABLE |

Use the approved initial resource defaults: 256 MiB input, 16 MiB/file, 50,000 vertices, 500,000 edges, syntax/type/alias depth 128, 1,000,000 proof nodes, 128 MiB certificate bytes, 10,000,000 deterministic work units, 1 GiB worker memory, 60-second operational deadline. They are proposed limits, not measured performance guarantees. Use the stricter legacy normalization limit when applicable.

The checker counts actual parsed nodes, traversed edges, relation comparisons, recursion and bytes; it never trusts producer counters. Closure and proof DAGs use bounded iterative traversals. Union canonicalization and expansion must charge intermediate allocations before allocation; compact input must not trigger unbounded exponential work. No theorem search is required for F0.

Deterministic work-limit results are reproducible with the same profile. Wall-time/OS-memory aborts are operationally variable UNKNOWNs; record telemetry separately. Do not claim full byte-identical failure telemetry across machines. No interrupted query may publish a VERIFIED bundle or alias an older successful result under a changed query key.

## 16. Storage, publication, and warm queries

`CertifiedArtifactStore` connects to the transaction/content-addressing patterns in R17, but uses a separate database and namespace. Do not migrate or reinterpret R17/R20 completeness booleans as certificates.

Proposed internal tables are `certified_blobs` (digest, domain, byte length, bytes), `certified_generations` (generation ID, protocol/profile, request digest, state, bundle digest), `certified_generation_members` (generation, artifact role, digest), and `certified_publications` (complete request key, generation ID). Store exact source/config/package/Git inventory evidence along with every referenced certificate and proof. Foreign-key/member validation supplements cryptographic and semantic verification; it does not replace either. A conflicting digest with different bytes is a hard integrity failure.

Generation states are BUILDING → VALIDATING → PUBLISHED, or FAILED; corruption of a previously published generation produces QUARANTINED. These are operational states, never semantic verdicts. `CertifiedIngestionWorker` (R20 connection) must:

1. Seal inputs and populate a private immutable generation; reject missing references before verification.
2. Run the full independent checker, identity prerequisites, coverage replay and normalization verifier against those exact stored bytes.
3. In one database transaction, confirm member digests and the unchanged generation content, then publish its complete request key. Do not publish while a worker can still append or replace members.
4. Preserve the previous valid publication on crashes or failed verification. Do not alias it to a new request. Failed builds may retain diagnostics but cannot be queried as evidence.

The request key binds repository identity, full parent/candidate revision IDs, both manifest hashes, exact target anchors and requested mutation/lifecycle kind, frozen identity evidence inputs, options/universe, protocol, grammar, rules, checker and normalization profiles. A compiler/rule/config/package-byte change creates a different key. A branch name, short SHA, symbol display name, timestamp or lockfile hash is insufficient. Deduplication is by artifact content; authorization to answer a query is by the complete bound request.

`CertifiedWarmQueryEngine` connects to R19 through explicit `certified-f0` dispatch. It loads the requested publication, verifies all referenced bytes and reconstructs checked objects through the same verifier as the cold path. Publication status and stored normalized DTOs are not trusted. No persistent `verified: true` flag grants checker privileges. An in-process verified-object cache is allowed only for immutable bytes and the entire verifier/profile identity; it must not survive input replacement or a process restart as an unchecked receipt.

The first implementation should replay verification on every warm request. It may parse sealed bytes and replay the frozen identity machinery; “warm” does not promise zero compiler/parser work. If the required identity replay cannot run from retained inputs, return UNKNOWN. It may not access current workspace files, install dependencies, call the network, or rebuild a missing artifact to complete a warm query. Optimize only after cold/warm equivalence is demonstrated.

`scripts/sajimora/certifiedArtifact.ts` (R21) writes a separate versioned result containing the bound request, bundle digest, checker/profile identity, detailed blockers and the existing authority result. Use atomic publication of the result file. Report producer time separately from verifier time. Do not change the legacy artifact format or hide failed certified attempts behind a legacy answer.

## 17. Test design and exact proposed test files

Tests below are new files. The core prefix is `packages/core/tests/sajimora/certified/`; the analysis prefix is `packages/analysis/tests/sajimora/certified/`. Each file tests its identically named production subsystem from sections 3–4 and the cited existing boundary. Test fixtures are synthetic, ordinary repositories with no production special cases.

| Stage | Exact new test filename under its prefix | Required evidence |
|---|---|---|
| PR1, core | `Contracts.test.ts` | All seven contracts; required/unknown fields, discriminants, nullability, version mismatches, malformed references |
| PR1, core | `CanonicalEncoding.test.ts` | Independently calculated known-answer vectors, permutations of sets versus ordered sequences, raw-byte changes, Unicode, number limits, duplicate JSON keys, domain separation; R16 |
| PR1, core | `ForbiddenPayloads.test.ts` | Reject NaN/infinity/negative-zero where forbidden, unsafe integers, undefined, lone surrogates, ambiguous paths, prototype keys, invalid hashes, oversize payloads and unrecognized rules |
| PR1, core | `ProtocolBoundary.test.ts` | A schema-valid bundle grants no semantic authority; no imports/calls into R01/R02; no exported publicly constructible checked-proof privilege |
| PR2, analysis | `EnvironmentVerifier.test.ts` | Original Git modes and bytes, revision/namespace mismatch, missing roots, historical dependency provenance, no live fallback; R06–R10 |
| PR2, analysis | `RestrictedResolutionVerifier.test.ts` | Exact positive and negative probes; shadow files, package metadata changes, case collisions, escaped symlinks, missing inventory, unsupported resolver options; R09–R11 |
| PR2, analysis | `VerificationBudget.test.ts` | Actual counters, pre-allocation limits, cancellation and atomic failure; R03 limits |
| PR3, analysis | `DependencyClosureVerifier.test.ts` | Independent edge enumeration and fixed point; omitted roots/edges, missing transitive declarations, cycles, unsupported dependency syntax; R11/R15 |
| PR4, analysis | `FragmentAdmissionVerifier.test.ts` | Every grammar production has admitted and rejected near-neighbor examples; unknown AST kinds default to rejection; R12/R15 |
| PR4, analysis | `F0BindingVerifier.test.ts` | Shadowing, duplicate declarations, merged namespaces, reexports, aliases, unique symbol binding and anchor tampering; R04/R11 |
| PR4, analysis | `F0TypeVerifier.test.ts` | Literal/union normalization, annotations, record freshness/readonly rules, no unsupported inference or compiler-normalized admission; R12 |
| PR4, analysis | `FrozenIdentityGate.test.ts` | Replay genuine frozen mappings; Case-B remains UNRESOLVED, missing `after` does not imply deletion, foreign pair/site rejects; R04/R05/R18 |
| PR5, analysis | `HistoricalObligationGenerator.test.ts` | Correct assignment/argument/return/member directions; valid parent context, downstream contexts, candidate cannot repair historical expectation; R12/R13 |
| PR5, analysis | `ProofChecker.test.ts` | Independent positive and negative derivations; wrong operands/rules/premises, cycles, forged conclusions, counterexamples outside exact F0 reject; R03/R13 |
| PR5, analysis | `CoverageVerifier.test.ts` | Omitted occurrence/file/context/obligation, false exclusion, wrong target binding, duplicate disposition, exact empty and nonempty domains; R11/R15 |
| PR6, analysis | `CertifiedEvidenceNormalizer.test.ts` | Truthful DTO projection, incompatible proof prerequisites, scope clearing authorization, no incomplete negative leakage; R01/R02/R14 |
| PR6, analysis | `CertifiedPipeline.test.ts` | Explicit mode, preflight failures, unchanged legacy results, full-chain authority invocation only after verification; R14/R21 |
| PR7, analysis | `CertifiedArtifactStore.test.ts` | Crash/transaction boundaries, races, content replacement, missing references, stale publication, digest conflict, quarantine; R17/R20 |
| PR7, analysis | `CertifiedWarmQueryEngine.test.ts` | Cold/warm equality; no filesystem/network fallback; changed profile/inputs reject; restart rechecks bytes; R18/R19 |
| PR8, analysis | `AdversarialRepositories.test.ts` | Full tamper matrix and hostile repository shapes across the complete chain; R01–R21 |

Add one test-only repository builder at `packages/analysis/tests/sajimora/certified/fixtures/RepositoryFixtureBuilder.ts` in PR2. It creates temporary Git repositories and sealed inputs from explicit test data, never rewrites the actual campaign repositories. Introduce adversarial cases beside the owning test rather than checking in an opaque golden database. No fixture may cause production behavior to depend on its path or name.

### 17.1 Required adversarial scenarios

Exercise at least: untracked shadow modules; historical lockfile matching different installed bytes; changed `package.json` resolution fields; missing negative-probe directory inventories; symlink escape/cycles and Windows case collisions; ambient augmentation; declaration merging; duplicate exports; alias cycles; unresolved imports; unsupported generic/conditional/mapped/indexed-access types; overloads/rest/optional parameters; accessors and mutable structural aliases; freshness-sensitive object literals; flow-sensitive expressions; unsupported contextual inference; a consumer outside the initially reported provider closure; a second obligation at one usage site; a removed historical call; a changed candidate annotation trying to repair the parent context; deleted target with absent candidate cache rows; Case-B modified-file target/consumer; empty reported usage despite real consumers; and resource-exhaustion inputs.

Tamper independently with **every** binding between artifacts: revision, environment hash, target anchor, byte span, source hash, dependency edge, resolution probe order/result, rule/profile ID, premise reference, relation operand, negative witness, occurrence disposition, obligation ID, proof root, coverage root and normalized DTO. Recompute all outer hashes after each semantic tamper. A checker that only rejects stale hashes has not passed these tests. Repeat relevant mutations after publication and process restart.

Relation-level tests may use constructed exact F0 terms. They must be labeled kernel tests, not evidence of end-to-end identity recovery. End-to-end PRESERVED/VIOLATED tests require genuine frozen identity and lifecycle evidence from the actual identity mechanism. Do not inject SAME to obtain a passing integration test. If a non-vacuous supported mutation cannot be established under frozen identity, record that limitation and block claims of end-to-end usefulness; never weaken identity to satisfy the test.

### 17.2 Regression policy

Run the existing relevant Phase 0–4, identity, authority, normalization, CLI and indexed suites using their existing package scripts, plus each new isolated suite. Before implementation, record current pass/fail results against the dirty working tree; distinguish pre-existing failures from regressions. The planning task has not executed those suites or a new campaign. Raw-byte safety anchors supplement behavioral tests, not replace them.

Keep the legacy campaign JSON and golden untouched. New certified campaign output uses a separate path and records input identities, evidence digests, decisive first blocker, any independently verified later blockers, and before/after verdicts. Any new positive or negative verdict requires a replayable proof package, not merely an expected count.

## 18. Expected impact on the existing 28-query campaign

The inspected `scripts/campaign/real_campaign_results.json` reports **0 PRESERVED, 0 VIOLATED, 26 UNKNOWN, 2 NOT_APPLICABLE** across 28 mutations (21 pairs: 16 analyzable, 5 non-analyzable). Its recorded first gates are **20 identity, 5 semantic-scope, 1 closure**. These are stored results, not freshly reproduced observations.

The separate `real_campaign_results.golden.json` reports **5 PRESERVED, 6 VIOLATED, 15 UNKNOWN, 2 NOT_APPLICABLE**. R23's legacy quality checks and that golden therefore do not establish the current 26-UNKNOWN baseline. Resolve the baseline provenance before comparing a certified campaign; do not replace either artifact to make counts agree.

| Stored first gate | Rows | What Phase 5 may change |
|---|---:|---|
| Identity | 20 | No recovery from identity uncertainty. Every confirmed Case-B member stays UNKNOWN. The artifact's gate label alone does not prove all 20 have exactly the Case-B subtype. |
| Scope | 5 | Potentially addressable only after frozen identity, exact historical environment/closure, F0 admission, relevance, historical obligations and coverage all verify. First-gate reporting can conceal later identity blockers. |
| Closure | 1 | Potentially addressable by exact dependency/environment certificates only if the actual missing inputs are available and all other gates pass. |
| Empty closure / NOT_APPLICABLE | 2 | Preserve the existing interpretation; certified mode must independently establish its empty domain before returning NOT_APPLICABLE. |

The following inventory identifies the records without inventing stable query IDs. Commit abbreviations are display labels copied from the stored artifact; actual request keys must use full revisions. “Identity” means the recorded first gate, not a newly audited identity subtype.

| # | Repository / candidate prefix | Target | Stored gate |
|---|---|---|---|
| 1 | zod / `2ec972ec` | `ToZodNormalizeEnum` deletion | Scope |
| 2 | zod / `2ec972ec` | `ToZodNormalize` mutation | Scope |
| 3 | zod / `68a609ac` | `_property` | Identity |
| 4 | zod / `68a609ac` | `_properties` | Identity |
| 5 | zod / `84dd3b0f` | `$ZodEnum` | Identity |
| 6 | zod / `84dd3b0f` | `$ZodLiteral` | Identity |
| 7 | zod / `f83ab511` | `_emoji` | Identity |
| 8 | zod / `a2a019a5` | `ToZodShape` mutation | Scope |
| 9 | zod / `a2a019a5` | `toZod` | Identity |
| 10 | zod / `319f47f4` | `base64url` | Identity |
| 11 | zod / `319f47f4` | `isValidBase64URL` | Identity |
| 12 | zod / `08ba069e` | `isLuhnAlgo` | Identity |
| 13 | zod / `0227e53d` | `GitHubStarPill` | Identity |
| 14 | TypeScript-Website / `5d0a1d07` | `SidebarToggleButton` | Identity |
| 15 | TypeScript-Website / `5d0a1d07` | `Sidebar` | Identity |
| 16 | TypeScript-Website / `673b339a` | `CompilerOptionName` mutation | Scope |
| 17 | TypeScript-Website / `673b339a` | `okToSkip` | Identity |
| 18 | TypeScript-Website / `673b339a` | `compilerOptions` | Identity |
| 19 | TypeScript-Website / `d21b3154` | `createConfigDropdown` | Identity |
| 20 | TypeScript-Website / `9953d5bf` | `getInitialCode` | Identity |
| 21 | turborepo / `06f59004` | `create` | Closure |
| 22 | turborepo / `06f59004` | `packageManager` | Identity |
| 23 | turborepo / `ef467721` | `calculateDepths` deletion | Identity |
| 24 | turborepo / `ef467721` | `calculateDepths` mutation | Identity |
| 25 | turborepo / `4db9ca09` | `FetchDistTags` deletion | Scope |
| 26 | turborepo / `4db9ca09` | `fetchDistTags` mutation | Identity |
| 27 | turborepo / `4db9ca09` | `GET` | NOT_APPLICABLE |
| 28 | express / `90ec6206` | `logerror` | NOT_APPLICABLE |

**Unrecoverable through Phase 5:** all confirmed modified-file Case-B identity UNKNOWNs, including any hidden behind an earlier gate. Phase 5 cannot upgrade any of the 20 recorded identity blocks by adding semantic evidence. Deletion-related identity uncertainty must also remain uncertainty; it is not automatically Case-B or certified absence.

**Potentially recoverable category:** the six records currently stopped first at scope/closure. This is a screening set, not six promised recoveries. Rows 1 and 25 request deletions and are outside the initial F0 deletion-rule boundary. Rows 2, 8 and 16 need actual type/grammar inspection under a verified environment; their names alone prove nothing about admission. Row 21 needs the missing dependency evidence and full remaining checks. Unsupported constructs, noLib/environment requirements, missing historical bytes, or hidden Case-B may leave every record UNKNOWN in certified mode.

Accordingly the expected deliverable is **certified explanations and reproducible evidence**, with **no justified numerical reduction forecast**. Zero recovered UNKNOWNs is an acceptable soundness outcome. Report retained legacy answers separately from certified attempts; do not present a mixed-mode total as certified coverage.

## 19. Implementation phases and acceptance gates

Implementation is sequential at trust boundaries. Producers may be developed alongside their checker, but no production authority path is enabled before PR6 and no published certified query path before PR7.

| Phase / PR | Dependency | Scope | Acceptance gate |
|---|---|---|---|
| PR1 — Contracts and canonical protocol | None | Six core files, four core tests and isolated test script only | Seven strict schemas and independent hash vectors pass; no production integration or verified privilege; frozen source hashes unchanged |
| PR2 — Sealed environment | PR1; resolve blockers below | Environment modules, resolver, budgets and repository fixture builder | Exact historical Git namespace replay; supported configuration fully specified; hostile probes/paths rejected; no live fallback or repository execution |
| PR3 — Dependency fixed point | PR2 | Closure producer and independent verifier | Checker rediscovers every root/edge/probe; omitted/transitive/unsupported dependencies fail closed; input and work bounds enforced |
| PR4 — F0 syntax, binding, types, identity gate | PR3 | Grammar/admission/type/binding modules and frozen identity adapter | Complete positive/negative production matrix; unsupported syntax cannot be hidden in admitted files; Case-B and deletion uncertainty unchanged |
| PR5 — Historical obligations, proofs, coverage | PR4 | Generator, independent rule kernel, relevance/negative proofs, exact coverage | Assignment/call/return/member directions checked; valid-parent premise verified; rehashed semantic tampering and all omission cases rejected |
| PR6 — Phase4 normalization and opt-in CLI | PR5 | Certified orchestrator/normalizer/verifier, explicit pipeline and CLI integration | Truthful existing DTOs; zero partial negative leakage; authority unchanged; legacy mode regression suite unchanged; genuine-identity end-to-end cases or explicit unresolved usefulness blocker |
| PR7 — Certified storage and warm queries | PR6 | Separate store/ingestion, atomic publication, explicit warm dispatch | Crash and race tests; full cold/warm replay equivalence; corrupt/stale/missing certificates fail without fallback; legacy databases unchanged |
| PR8 — Adversarial acceptance and campaign | PR7 | New separate campaign scripts and adversarial test suite | Every changed verdict independently replayed; Case-B unchanged; frozen hashes reviewed; baseline provenance resolved; no query-specific behavior or target reduction quota |

At each gate, review new trusted code and the exact rule/profile version. A failed prerequisite blocks later exposure, even if later components compile. Do not combine contracts, unchecked producers and an enabled authority path into the first PR. A future expansion beyond the stated F0/environment boundary requires separately reviewed admission and checker rules; it cannot be slipped into a resolver fallback.

## 20. Exact first PR scope

**Proposed title:** `Define strict Phase 5 F0 evidence contracts and canonical encoding`.

PR1 defines inert, versioned wire data for the seven artifacts, strict structural validation, blocker/rule/profile identifiers, deterministic canonical bytes and domain-separated hashes. It adds an isolated test command using the existing R22 runner. It does not generate proofs, read repositories, resolve TypeScript, invoke authority, clear semantic scope, publish artifacts, introduce CLI flags or export a production certified execution path. Schema-valid means structurally valid only.

### Files touched by PR1

Create exactly:

1. `packages/core/src/sajimora/certified/contracts.ts`
2. `packages/core/src/sajimora/certified/protocol.ts`
3. `packages/core/src/sajimora/certified/blockers.ts`
4. `packages/core/src/sajimora/certified/canonicalEncoding.ts`
5. `packages/core/src/sajimora/certified/schemas.ts`
6. `packages/core/src/sajimora/certified/index.ts`
7. `packages/core/tests/sajimora/certified/Contracts.test.ts`
8. `packages/core/tests/sajimora/certified/CanonicalEncoding.test.ts`
9. `packages/core/tests/sajimora/certified/ForbiddenPayloads.test.ts`
10. `packages/core/tests/sajimora/certified/ProtocolBoundary.test.ts`

Modify exactly `package.json`: add `test:phase5-certified-contracts` using the existing `scripts/test-runtime/run-tsx.cjs` convention. No new dependency or lockfile change is planned. Keep this planning document as the review reference; updating it for approved design corrections is documentation scope, not a reason to expand production changes.

Connections: contracts/schemas/blockers target R01/R03/R04/R15 without changing them; codec/protocol strengthen the separate R16 representation; the local barrel and test command follow R22. The core and analysis production barrels remain untouched until PR6.

### Tests required for PR1

- Run all four new tests; exercise every variant of all seven schemas, including strict field rejection and malformed references.
- Verify canonical bytes and digests with independently prepared vectors, not solely encode/decode round trips or one implementation hashing its own output.
- Test identical semantic sets in different insertion orders, deliberately different ordered resolution traces, line-ending/raw-byte changes, type-tag/domain collisions and absent versus explicitly nullable fields.
- Test duplicate JSON keys before object construction, noncanonical encodings, invalid UTF-8/Unicode, forbidden numeric values, oversized/deep payloads, path ambiguity and unknown versions/rule IDs.
- Verify a valid-looking proof/bundle cannot construct or acquire an internal checked result and has no path to `VerdictAuthority` or scope clearance.
- Run existing core typecheck/build and relevant authority/proof-tree tests through the repository's actual scripts; record pre-existing failures separately. Confirm the two frozen source hashes from section 1.1 and no unrelated tracked changes in the PR diff.

### Risks/blockers that must be resolved before PR2

1. **Specification provenance:** preserve or provide a reviewable canonical copy of the approved conversation specification with an immutable digest. This plan identifies its source but must not become an accidental replacement specification.
2. **Baseline provenance:** snapshot the relevant dirty working-tree inputs and establish existing test status. Reconcile the current campaign/golden discrepancy before using either as an acceptance oracle; do not discard user work.
3. **Environment profile approval:** confirm the intentionally narrow Git-sealed, explicit-root, noLib initial profile and exact allowed compiler-option values. Historical archive/capture support is not implemented merely because the manifest schema names it. If external acquisition is required for initial usefulness, specify and review its historical authenticity evidence before adding an adapter.
4. **Resolver table:** freeze the full allowed resolution algorithm, candidate order, directory/file nonexistence witnesses, package boundaries, extension substitutions and symlink/case rules. No prose-level “TypeScript-like resolution” is sufficient for implementation. Unsupported package/config modes must have explicit blockers.
5. **Grammar/type table:** settle exact admitted expression productions, contextual object rules, literal widening and declaration inference before wiring environment outputs into later type admission. If a rule cannot be justified exactly, reject that form. Compiler-derived simplification must not expand the surface fragment.
6. **Frozen identity replay:** establish which retained source/config inputs reproduce genuine existing identity and lifecycle evidence offline. Identify at least one prospective non-vacuous end-to-end F0 case without modifying Case-B; inability to do so limits usefulness, not the safety boundary.
7. **Normalization representation:** review whether existing closure/site/proof DTOs can truthfully express all required multi-context constraints and counters. If they cannot, block integration and propose an explicit reviewed representation change without touching authority semantics; never fabricate completeness or binding flags.
8. **TCB and resource accounting:** approve parser/Git/identity dependencies and independent-checker import boundaries, strict decoder behavior, domain separation, and legacy-versus-F0 limit handling. PR2 must enforce actual limits, not defer them to publication.

Proceed from PR1 to PR2 only when the wire protocol is stable and these boundary decisions are recorded. No implementation work is included in this planning deliverable.
