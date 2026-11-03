# Phase 4 Sub-15-Second Query Architecture — Detailed Implementation Plan

**Status:** Proposed implementation plan  
**Scope:** TypeScript Phase-4 analysis in Sajimora v32  
**Primary objective:** Produce authoritative warm commit-pair verdicts in less than 15 seconds at p95 without weakening verdict logic, evidence semantics, consumer completeness, identity mapping, or authority gates.  
**Current measured baseline:** approximately 210 seconds and 3.68 GiB peak RSS for the profiled Zod pair.  
**Non-goal:** Making an arbitrary, previously unseen repository and two cold commits compile and analyze in less than 15 seconds on one local process.

---

## 1. Executive decision

The query path must stop constructing TypeScript programs. The current cost is dominated by parent and candidate program construction, module resolution, semantic diagnostics, and retry reconstruction. Those operations must move into a separate ingestion path that runs once per commit/project and persists compiler-derived, proof-ready semantic data.

The target system has two distinct paths:

1. **Ingestion path:** builds or incrementally updates TypeScript projects, extracts semantic records, validates completeness, and stores immutable versioned artifacts. This path may take minutes for a cold repository.
2. **Query path:** loads already-indexed parent and candidate artifacts, derives the affected obligations, performs cross-version mapping, evaluates Phase 4 using serialized semantic IR, validates proof trees, and returns the authoritative verdict. This path must meet the 15-second p95 SLO.

No optimization may change a normalized verdict/evidence hash relative to the existing live-program implementation for a case that both implementations claim to support.

---

## 2. Required service-level contract

### 2.1 Latency classes

| Request class | Definition | Required behavior | Target |
|---|---|---|---:|
| Warm indexed query | Both commits, projects, dependency identity, and semantic schema are indexed | Return authoritative verdict | p50 < 5s, p95 < 15s |
| Warm query with bounded relation fallback | Index exists, but a small number of relation facts are absent; a matching warm worker is available | Resolve missing facts, persist them, return verdict | p95 < 15s |
| Indexing in progress | One or both commit manifests are being ingested | Return explicit `INDEXING_PENDING`, optionally wait under a caller-provided deadline | < 1s acknowledgement |
| Cold unindexed query | No compatible index exists | Schedule ingestion; do not issue a weakened positive verdict | Outside 15s query SLO |
| Unsupported/incomplete index | Completeness cannot be proven | Return existing fail-closed `UNKNOWN`/insufficient-evidence result with blocker evidence | < 15s after lookup |

### 2.2 Correctness contract

The indexed evaluator must preserve all current authoritative inputs:

- repository/revision identity;
- TypeScript toolchain identity;
- material compiler options and project references;
- dependency-store/lockfile identity;
- project-selection and semantic-closure evidence;
- parent historical consumer expectations;
- candidate declaration contracts;
- cross-version symbol and consumer mapping;
- relation directionality;
- proof-tree premises, discharged obligations, witnesses, and blockers;
- authority-gate reason and source;
- discovery completeness and unsupported-semantic-class behavior.

The query path must never infer that absence from the index means absence from the program. Absence is usable only when a completeness certificate proves the indexed domain is complete for that lookup.

---

## 3. Current architecture and replacement boundaries

### 3.1 Current components retained as the reference implementation

These remain the semantic oracle during migration:

- `TypeScriptProgramBuilder`: project selection, program construction, diagnostics, universe construction.
- `DualTypeScriptProgramBuilder`: parent/candidate universe assembly and configuration comparison.
- `TypeScriptCrossVersionIdentityAnalyzer`: declaration and consumer mapping.
- `TypeScriptTypeIRExtractor`: compiler-object-to-TypeIR conversion.
- `TypeScriptUsageSpecializer`: historical call/reference obligation specialization.
- `TypeScriptCompatibility`: Phase-4 compatibility evaluation.
- `GenericRelationEngine`: structural and generic relation proof construction.
- `ProofTreeBuilder` and `validateProofTree`: proof production and validation.
- `Phase4EvidenceAssembler`: compatibility evidence aggregation.
- `AuthorityIntegrationLayer` and `VerdictAuthority`: final authority decisions.
- `PipelineB`: discovery, compatibility, reconciliation, and authority orchestration.

### 3.2 Components that must be split

`TypeScriptCompatibility` currently mixes live compiler access with proof evaluation. Split it into:

1. **Compiler extraction:** live `ts.Program`/`ts.TypeChecker` objects to serializable semantic facts.
2. **Pure evaluation:** serializable facts to the existing `CompatibilityResult` and Phase-4 proof evidence.

`TypeScriptCrossVersionIdentityAnalyzer` must similarly expose:

1. per-revision identity extraction during ingestion;
2. pure cross-version mapping during query execution.

`PipelineB` must accept either:

- the current live-program provider; or
- an indexed semantic provider implementing the same required fact interface.

The authority layer must not know which provider supplied the evidence.

---

## 4. Target architecture

```text
Git repository and commit events
        |
        v
Ingestion coordinator
        |
        +--> project discovery/config fingerprinting
        +--> dependency identity verification
        +--> disposable TypeScript project worker
                 |
                 +--> incremental Program/LanguageService
                 +--> declaration identity extraction
                 +--> consumer/reverse-edge extraction
                 +--> historical obligation specialization
                 +--> proof-ready type IR extraction
                 +--> diagnostics and completeness certificates
        |
        v
Transactional semantic index
        |
        +--> immutable content-addressed records
        +--> commit/project manifests
        +--> reverse consumer indexes
        +--> completeness certificates
        +--> relation facts and extraction blockers
        |
        v
Phase-4 query engine (no TypeScript compiler dependency)
        |
        +--> validate compatible manifests
        +--> load changed symbols and consumers
        +--> pure cross-version mapping
        +--> pure compatibility/proof evaluation
        +--> proof validation and authority gate
        v
Authoritative result
```

### 4.1 Hard invariant

The warm query process must not import `typescript`, instantiate `ts.Program`, materialize full snapshots, scan every repository file, or call Git once all required manifests are present.

---

## 5. Proposed package and module layout

Create the following structure. Names may be adjusted only through an explicit architecture decision record.

```text
packages/core/src/sajimora/indexed/
  semanticSchema.ts
  semanticManifest.ts
  completenessCertificate.ts
  relationFacts.ts
  indexedErrors.ts

packages/analysis/src/sajimora/indexed/
  IndexedSemanticProvider.ts
  IndexedPhase4Evaluator.ts
  IndexedIdentityMapper.ts
  IndexedConsumerResolver.ts
  IndexedRelationResolver.ts
  NormalizedEvidenceHasher.ts

packages/analysis/src/sajimora/ingestion/
  CommitIngestionCoordinator.ts
  ProjectIngestionPlanner.ts
  TypeScriptProjectWorkerClient.ts
  SemanticArtifactWriter.ts
  CompletenessCertificateBuilder.ts
  IncrementalInvalidationPlanner.ts

packages/analysis/src/sajimora/ingestion/worker/
  workerMain.ts
  TypeScriptProjectSession.ts
  SemanticExtractor.ts
  ConsumerEdgeExtractor.ts
  HistoricalObligationExtractor.ts
  DiagnosticExtractor.ts
  WorkerMemoryGovernor.ts

packages/database/src/semantic-index/
  SemanticIndex.ts
  SemanticIndexTransaction.ts
  SqliteSemanticIndex.ts
  migrations/

scripts/indexing/
  ingest-commit.ts
  ingest-range.ts
  inspect-index.ts
  verify-index.ts
  purge-incompatible-schema.ts

scripts/benchmarks/
  phase4-indexed-benchmark.ts
  phase4-parity-campaign.ts
  phase4-ingestion-benchmark.ts
```

The first implementation should use a local transactional SQLite store in WAL mode, plus content-addressed compressed payload files only if large IR blobs make relational storage inefficient. Introduce a storage interface before the concrete implementation so remote storage can be added later without changing semantic code.

---

## 6. Semantic schema

All persisted records must contain `schemaVersion`, and every hash must be calculated from canonical serialized content rather than in-memory object identity.

### 6.1 Index identity

```ts
interface SemanticIndexIdentity {
  schemaVersion: string;
  extractorVersion: string;
  proofRulesVersion: string;
  repositoryId: string;
  commitSha: string;
  projectId: string;
  toolchain: {
    language: 'typescript';
    compilerName: string;
    compilerVersion: string;
  };
  configFingerprint: string;
  dependencyFingerprint: string;
}
```

The index is compatible with a query only when all identity fields required by the authority model match. A schema or proof-rules mismatch must cause re-ingestion, not best-effort reuse.

### 6.2 Commit manifest

```ts
interface CommitSemanticManifest {
  identity: SemanticIndexIdentity;
  status: 'COMPLETE' | 'PARTIAL' | 'FAILED';
  rootFileIds: string[];
  includedFileIds: string[];
  excludedFiles: Array<{ path: string; reason: string }>;
  projectReferenceIds: string[];
  artifactHashes: string[];
  diagnosticSetHash: string;
  completenessCertificateHash: string;
  createdAt: string;
}
```

`createdAt` is operational metadata and must be excluded from normalized semantic evidence hashes.

### 6.3 File record

```ts
interface SemanticFileRecord {
  repositoryId: string;
  blobSha: string;
  normalizedPath: string;
  languageVariant: 'ts' | 'tsx' | 'mts' | 'cts' | 'd.ts' | 'js' | 'jsx';
  projectContextFingerprint: string;
  declarationIds: string[];
  occurrenceIds: string[];
  outgoingImportEdges: ImportEdge[];
  outgoingExportEdges: ExportEdge[];
  diagnosticIds: string[];
  extractionStatus: 'COMPLETE' | 'PARTIAL' | 'FAILED';
  blockerIds: string[];
}
```

The same Git blob may require distinct semantic records under different project configurations. Therefore `blobSha` alone is not a valid semantic cache key.

### 6.4 Canonical declaration identity

Persist all information currently required by `CanonicalSymbolIdentity`, cross-version mapping, and authority evidence:

```ts
interface IndexedDeclaration {
  declarationId: string;
  persistentSymbolId: string;
  symbolFingerprint: string;
  qualifiedName: string;
  localName: string;
  kind: string;
  ownerDeclarationId: string | null;
  filePath: string;
  start: number;
  end: number;
  line: number;
  exportPath: string[];
  declarationShapeHash: string;
  contractHash: string;
  contract: SerializedContract;
  identityEvidence: unknown[];
}
```

Identity fields must use repository-relative paths and stable offsets/structural hashes. Temporary snapshot roots must never enter persisted identity.

### 6.5 Serialized type IR

Extend the existing `TypeScriptTypeIR` rather than inventing a second incompatible type system. Every variant must be serializable and cycle-safe.

Required type categories:

- primitive and literal types;
- `any`, `unknown`, `never`, and `void`, including provenance;
- unions and intersections with deterministic member ordering rules;
- object properties with required/optional and readonly/write capability;
- call signatures and construct signatures;
- string, number, and symbol index signatures;
- arrays, tuples, readonly arrays, and variadic tuple elements;
- functions with parameter optionality, rest parameters, explicit `this`, return type, predicates, and assertions;
- type parameters, constraints, defaults, and variance-relevant positions;
- instantiated generics and substitution maps;
- conditional, mapped, indexed-access, `keyof`, template-literal, and inference-bearing types;
- class/interface identity and private/protected nominal constraints;
- recursive references represented through stable `typeId` references;
- unresolved or unsupported forms represented by explicit blockers, never silently widened.

Each type node must include:

```ts
interface IndexedTypeNodeBase {
  typeId: string;
  kind: string;
  canonicalHash: string;
  source: 'COMPILER_EXTRACTED' | 'RELATION_FACT' | 'SYNTHETIC_OBLIGATION';
  blockerIds: string[];
}
```

### 6.6 Historical consumer obligation

```ts
interface IndexedHistoricalObligation {
  obligationId: string;
  parentCommitSha: string;
  projectId: string;
  consumerOccurrenceId: string;
  targetPersistentSymbolId: string;
  usageKind: string;
  lifecycleEvidence: unknown;
  selectedSignatureId: string | null;
  receiverRequirementTypeId: string | null;
  argumentRequirementTypeIds: string[];
  returnRequirement: IndexedReturnRequirement;
  genericSubstitutions: Array<{ parameterTypeId: string; argumentTypeId: string }>;
  predicateOrAssertionRequirement: unknown | null;
  downstreamReadObligations: unknown[];
  downstreamWriteObligations: unknown[];
  extractionBlockerIds: string[];
  completenessCertificateHash: string;
}
```

The obligation always records the parent-world historical expectation. Candidate-world repaired usage may be stored as co-evolution evidence but must never discharge the historical obligation.

### 6.7 Relation facts

Relations that cannot be reproduced solely by the pure IR engine must be resolved during ingestion or bounded fallback and persisted directionally:

```ts
interface IndexedRelationFact {
  relationFactId: string;
  sourceTypeHash: string;
  targetTypeHash: string;
  relation: 'ASSIGNABLE_TO' | 'IDENTICAL_TO' | 'CALLABLE_AS' | 'CONSTRUCTABLE_AS';
  compilerOptionsFingerprint: string;
  toolchainVersion: string;
  status: 'PROVEN' | 'DISPROVEN' | 'UNDECIDABLE';
  proofFragment: unknown;
  witness: unknown | null;
  blockerIds: string[];
}
```

Relation direction is part of the key. A fact for `A ASSIGNABLE_TO B` cannot answer `B ASSIGNABLE_TO A`.

### 6.8 Completeness certificate

```ts
interface CompletenessCertificate {
  certificateVersion: string;
  repositoryId: string;
  commitSha: string;
  projectId: string;
  configFingerprint: string;
  dependencyFingerprint: string;
  includedFilesHash: string;
  importGraphHash: string;
  exportGraphHash: string;
  supportedRelationshipClasses: string[];
  unsupportedRelationshipClasses: string[];
  declarationCoverage: 'COMPLETE' | 'PARTIAL';
  consumerCoverage: 'COMPLETE' | 'PARTIAL';
  diagnosticCoverage: 'COMPLETE' | 'PARTIAL';
  blockers: string[];
  certificateHash: string;
}
```

The certificate builder must independently reconcile forward and reverse edges. A certificate is `COMPLETE` only when all configured project inputs were readable, module resolution was closed, project references were resolved, and every supported relationship extractor completed.

---

## 7. Storage model and transactions

### 7.1 Required tables

At minimum:

```text
schema_metadata
repositories
commit_manifests
project_manifests
file_records
declarations
type_nodes
consumer_occurrences
historical_obligations
import_edges
export_edges
consumer_edges
inheritance_edges
implementation_edges
override_edges
relation_facts
diagnostics
completeness_certificates
artifact_blobs
ingestion_jobs
```

### 7.2 Transactional publication

Ingestion writes into an unpublished generation. Publication occurs only after:

1. every required project finishes;
2. artifact hashes verify;
3. referential-integrity checks pass;
4. completeness certificates are built;
5. a deterministic manifest hash is calculated;
6. the commit manifest is atomically marked available.

Queries must never observe a partially published generation.

### 7.3 Content addressing

Large immutable records use SHA-256 of canonical JSON or a canonical binary encoding. Canonicalization rules must specify:

- object keys sorted lexicographically;
- arrays order-preserving unless the schema declares a set;
- set-like collections sorted by stable identity;
- no absolute temporary paths;
- no timestamps or durations in semantic hashes;
- explicit encoding of `null` versus omitted fields;
- stable numeric and string encoding.

### 7.4 Garbage collection

Never delete indexed data from the query path. A maintenance job may delete unreachable artifact blobs after:

- enumerating all published manifests;
- retaining active and rollback schema generations;
- observing a configurable grace period;
- completing a dry-run report;
- executing transactionally.

---

## 8. Ingestion pipeline

### 8.1 Commit ingestion state machine

```text
QUEUED
  -> DISCOVERING_PROJECTS
  -> VERIFYING_DEPENDENCIES
  -> BUILDING_PROJECTS
  -> EXTRACTING_SEMANTICS
  -> BUILDING_REVERSE_INDEXES
  -> CERTIFYING_COMPLETENESS
  -> VALIDATING_ARTIFACTS
  -> PUBLISHED
```

Failure states:

```text
DEPENDENCY_IDENTITY_UNAVAILABLE
PROJECT_DISCOVERY_FAILED
PROGRAM_BUILD_FAILED
EXTRACTION_PARTIAL
CERTIFICATION_FAILED
PUBLICATION_FAILED
WORKER_MEMORY_LIMIT
```

Failure states must persist structured evidence and must not publish a complete manifest.

### 8.2 Project planning

`ProjectIngestionPlanner` must:

1. identify all relevant `tsconfig` files;
2. resolve project references;
3. calculate canonical material compiler options;
4. map source files to owning projects;
5. detect files included by multiple project contexts;
6. calculate dependency and toolchain identity;
7. produce a deterministic project build order;
8. identify a compatible prior commit/project session for incremental update.

The plan must cover the full project universe needed to later prove consumer completeness. Obligation-scoped selection remains useful for queries, but ingestion cannot omit files merely because the current commit pair has not requested them yet.

### 8.3 Incremental invalidation

Given prior commit `P` and new commit `C`, calculate:

- added, removed, renamed, and modified files;
- changed configuration and project references;
- changed package/dependency identity;
- changed import/export edges;
- declarations whose public contract hash changed;
- downstream files whose contextual types or overload selection may change;
- reverse-index entries requiring replacement;
- relation facts invalidated by changed type hashes.

If material compiler options, toolchain identity, or dependency identity change, default to rebuilding the affected project. Do not attempt optimistic reuse without a proof that the old semantic context remains valid.

### 8.4 TypeScript project worker

Each worker process owns one project session at a time:

```ts
interface ProjectWorkerCommand {
  operation: 'OPEN' | 'APPLY_COMMIT' | 'EXTRACT' | 'RESOLVE_RELATIONS' | 'CLOSE';
  projectIdentity: unknown;
  changedFiles?: Array<{ path: string; version: string; contentRef: string }>;
}
```

Worker rules:

- use a language service or incremental builder capable of versioned file updates;
- never share live compiler objects with the coordinator;
- return only serializable records;
- have a configurable RSS hard limit and soft recycle limit;
- checkpoint completed artifacts before recycling;
- terminate after a bounded number of commits even if below the memory limit;
- expose stage timing, heap, RSS, source-file count, and extraction counts;
- treat an out-of-memory/recycle event as retryable ingestion work, not query fallback.

Initial defaults should be measured, not guessed. Start with one worker, a soft recycle threshold below the machine budget, and no concurrent large-project builds.

### 8.5 Extraction order

For each project:

1. capture program universe and diagnostics;
2. extract declarations and canonical identities;
3. extract imports, exports, and re-export chains;
4. extract consumer occurrences and symbol targets;
5. extract inheritance, implementation, and override edges;
6. specialize historical usage obligations;
7. extract all referenced TypeIR nodes;
8. resolve required compiler-only relation facts;
9. produce per-file extraction status;
10. reconcile reverse indexes;
11. produce completeness inputs;
12. emit immutable artifact records.

Every extractor must return `{ records, status, blockers }`; catching an exception and returning an empty collection is forbidden.

---

## 9. Query pipeline

### 9.1 Request

```ts
interface IndexedPhase4Query {
  repositoryId: string;
  parentSha: string;
  candidateSha: string;
  requestedLanguage: 'typescript';
  deadlineMs?: number;
  waitForIndex?: boolean;
}
```

### 9.2 Execution steps and budgets

| Step | Operation | p95 budget |
|---|---|---:|
| 1 | Load and validate manifests | 250ms |
| 2 | Read stored Git diff/change manifest | 500ms |
| 3 | Derive/load changed declaration obligations | 1,000ms |
| 4 | Load parent consumers and completeness certificates | 1,500ms |
| 5 | Cross-version identity mapping | 1,000ms |
| 6 | Evaluate all compatibility obligations | 5,000ms |
| 7 | Proof validation and authority reconciliation | 1,000ms |
| 8 | Normalize, hash, serialize, and persist query audit | 750ms |
| 9 | Contingency for bounded indexed lookup/fallback | 4,000ms |
| **Total** | | **15,000ms** |

Each step must emit telemetry with query ID, manifest hashes, record counts, elapsed time, and memory. Telemetry must not contain compiler objects or entire proof payloads.

### 9.3 Manifest validation

Before evaluation:

- parent and candidate manifests must exist;
- repository IDs must match;
- compiler versions must be compatible with the current proof rules;
- semantic schema and extractor versions must be accepted;
- configuration relation must be computed from stored canonical options;
- dependency fingerprints must be present and auditable;
- required project manifests must be published;
- completeness certificates must validate cryptographically and structurally.

Failure must map to an existing authoritative blocker or an explicitly added index-state blocker. It must never fall through to `PRESERVED`.

### 9.4 Indexed identity mapping

Implement `IndexedIdentityMapper` by porting pure logic out of `TypeScriptCrossVersionIdentityAnalyzer`. It receives indexed declarations, occurrences, and diff evidence. It must produce the existing `CrossVersionIdentityBundle` shape so downstream logic remains unchanged initially.

Parity cases must cover:

- unchanged declarations;
- modifications with stable identity;
- renames/moves;
- overload additions/removals/reordering;
- symbol deletion;
- declaration-kind changes;
- re-export movement;
- ambiguous mapping;
- changed and deleted consumers;
- repaired same-commit consumers whose historical obligation remains authoritative.

### 9.5 Indexed compatibility evaluation

Introduce a provider boundary:

```ts
interface Phase4SemanticProvider {
  getCandidateContract(targetId: string): Promise<SerializedContractResult>;
  getHistoricalObligation(consumerId: string): Promise<IndexedHistoricalObligationResult>;
  getType(typeId: string): Promise<IndexedTypeNodeResult>;
  getRelationFact(request: RelationRequest): Promise<IndexedRelationFactResult>;
  getCompleteness(scope: ObligationScope): Promise<CompletenessCertificateResult>;
}
```

Port proof evaluation into a pure engine that uses this provider. During migration, implement both:

- `LiveProgramSemanticProvider` backed by current programs;
- `IndexedSemanticProvider` backed by the semantic index.

Both providers must feed the same pure evaluator. This avoids maintaining two independent verdict algorithms.

### 9.6 Fallback policy

The preferred warm path has no compiler fallback. If a relation fact is missing:

1. verify that the missing fact is eligible for bounded fallback;
2. check remaining deadline;
3. dispatch to an already warm worker with matching exact project identity;
4. persist and validate the returned fact;
5. resume evaluation;
6. otherwise return `UNDECIDABLE` with a precise blocker.

Never cold-build an entire dual program inside the query request. That recreates the current latency and memory failure mode.

---

## 10. Evidence parity and correctness migration

### 10.1 Normalized result definition

The parity hash must include:

- analyzability status and reason;
- derived obligation identity and mutation classification;
- target and consumer mappings;
- lifecycle classifications;
- compatibility status for every consumer;
- proof trees, premises, discharged obligations, blockers, and witnesses;
- completeness and universe evidence;
- authority gate, reason, source, and final verdict.

Exclude only:

- wall-clock durations;
- RSS/heap metrics;
- run IDs;
- timestamps;
- absolute temporary snapshot roots;
- nondeterministic but semantically irrelevant ordering after converting declared sets to sorted arrays.

Hash with SHA-256 over canonical encoding.

### 10.2 Dual execution modes

Add feature flags:

```text
phase4Engine=live
phase4Engine=shadow-indexed
phase4Engine=indexed
phase4Engine=indexed-with-live-fallback   # migration only, never masks mismatches
```

`shadow-indexed` behavior:

1. live result remains authoritative;
2. indexed evaluation runs independently;
3. normalized hashes are compared;
4. mismatch records are persisted with the first structural difference;
5. no indexed result is served;
6. ingestion/query performance is measured separately.

### 10.3 Fail-fast parity rule

Any mismatch stops promotion of the affected schema/engine build. Do not average mismatch rates or accept “mostly equivalent” output. Classify mismatches as:

- extraction defect;
- completeness defect;
- identity-mapping defect;
- TypeIR loss;
- relation-direction defect;
- proof serialization defect;
- nondeterminism/normalization defect;
- existing live-engine nondeterminism.

Fix and add a regression test before continuing rollout.

---

## 11. Memory architecture

### 11.1 Query process

The indexed query process should target less than 512 MiB RSS under normal load. It may cache only:

- bounded manifest metadata;
- bounded decoded TypeIR nodes;
- prepared database statements;
- small proof-rule lookup tables.

It must not cache entire repository manifests or unbounded proof results.

### 11.2 Ingestion workers

Workers may use multiple GiB while TypeScript programs are live, but memory must be isolated and recoverable:

- coordinator RSS is monitored separately;
- one large worker at a time by default;
- configurable global RSS admission controller;
- worker soft limit triggers recycle after the current atomic extraction unit;
- worker hard limit terminates and retries with a safer plan;
- results are streamed/chunked to avoid holding the entire index payload alongside the program;
- raw `ts.Diagnostic`, `ts.Node`, `ts.Symbol`, `ts.Type`, `ts.Signature`, checker, host, and program objects never cross process boundaries;
- worker termination is the final memory reclamation mechanism.

### 11.3 Retention tests

Add tests that ingest a sequence of at least ten commits and assert:

- coordinator RSS does not grow monotonically beyond a bounded allowance;
- worker recycling returns OS-visible memory;
- artifact counts match published manifests;
- no serialization payload contains TypeScript compiler object markers or absolute snapshot roots;
- no query process imports the `typescript` package.

---

## 12. Detailed delivery phases

### Phase 0 — Freeze, observability, and benchmark corpus

**Deliverables**

- Preserve the current engine as the reference oracle.
- Finish the controlled memory profiler without changing production semantics.
- Define the canonical evidence normalizer in a reusable module.
- Establish a fixed benchmark corpus: small fixtures, hostile/adversarial suites, multiproject fixtures, and real Zod/Express/Turborepo/TypeScript-Website pairs.
- Record cold ingestion, live query latency, peak RSS, post-GC heap/RSS, and normalized hashes.

**Exit criteria**

- Three repeatable baseline runs per case.
- Less than 5% timing variance for local benchmark acceptance, or documented environmental cause.
- Baseline artifacts committed or stored reproducibly without temporary paths.
- No unresolved nondeterministic evidence ordering.

### Phase 1 — Provider boundary and canonical hashing

**Deliverables**

- Add `Phase4SemanticProvider`.
- Wrap the current live programs with `LiveProgramSemanticProvider`.
- Move canonical normalization and SHA-256 hashing into `NormalizedEvidenceHasher`.
- Keep all current verdict behavior unchanged.

**Exit criteria**

- All current tests pass.
- Live provider hashes equal pre-refactor hashes for the benchmark corpus.
- No performance regression greater than 5% in the live path.

### Phase 2 — Serializable proof-ready IR

**Deliverables**

- Extend `TypeScriptTypeIR` to cover every live evaluator input.
- Add cycle-safe canonical type IDs.
- Serialize historical usage obligations.
- Add explicit blockers for every unsupported extraction condition.
- Refactor compatibility evaluation to consume only provider-returned serializable data.

**Exit criteria**

- Pure evaluator has no import from `typescript`.
- Unit tests cover every TypeIR variant and round-trip serialization.
- Live-provider evaluation retains exact normalized hash parity.
- Hostile `any`, generic, overload, receiver, predicate/assertion, readonly-write, and callable-intersection cases pass.

### Phase 3 — Semantic index storage

**Deliverables**

- Implement schema migrations and transactional storage.
- Implement content-addressed artifacts and canonical hashes.
- Implement unpublished generations and atomic manifest publication.
- Implement index inspection and integrity verification commands.

**Exit criteria**

- Crash at every publication step cannot expose a partial complete manifest.
- Corrupted artifact hashes are detected before query evaluation.
- Schema mismatch produces re-index requirement.
- Storage round trip preserves exact semantic hashes.

### Phase 4 — Full cold ingestion

**Deliverables**

- Implement project discovery and full project ingestion in disposable workers.
- Extract declarations, occurrences, consumer edges, TypeIR, diagnostics, and relation facts.
- Produce completeness certificates.
- Publish commit/project manifests.

**Exit criteria**

- Indexed artifacts reproduce live-provider normalized results for all fixture cases.
- No TypeScript compiler objects appear in serialized output.
- Worker can be terminated after publication without affecting queries.
- Index integrity verifier passes on every benchmark repository.

### Phase 5 — Indexed query engine

**Deliverables**

- Implement manifest validation.
- Implement indexed identity mapping.
- Implement indexed consumer resolution.
- Implement indexed relation resolution.
- Connect pure evaluator, proof validation, evidence assembly, and authority gate.
- Add explicit index-state blockers.

**Exit criteria**

- Query process does not import TypeScript.
- Exact evidence parity on fixtures.
- Warm p95 below 15 seconds on the benchmark machine.
- Query RSS below the agreed budget.

### Phase 6 — Incremental ingestion

**Deliverables**

- Implement prior-commit selection and invalidation planning.
- Implement versioned file updates in project workers.
- Reuse unchanged content-addressed semantic artifacts.
- Recompute downstream contextual obligations when required.
- Add configuration/dependency/toolchain invalidation gates.

**Exit criteria**

- Incremental and full cold ingestion produce identical manifest hashes.
- Randomized commit sequences show no stale consumer edges.
- Deleted/renamed files and re-export changes invalidate correctly.
- Ingestion latency improves without increasing query risk.

### Phase 7 — Shadow campaign and hardening

**Deliverables**

- Run `shadow-indexed` across the full real campaign.
- Persist mismatch diagnostics.
- Add regression cases for every mismatch.
- Run fault injection: worker crash, database lock, disk full, corrupted artifact, schema upgrade, deadline expiry.
- Run memory soak tests.

**Exit criteria**

- Zero normalized hash mismatches across the approved campaign.
- Zero unsafe positives.
- No monotonic coordinator/query RSS growth.
- p95 and p99 latency targets satisfied for seven consecutive benchmark runs or an agreed CI window.

### Phase 8 — Controlled rollout

**Deliverables**

- Enable indexed reads for internal benchmark traffic.
- Progressively enable by repository allowlist.
- Keep live engine as an explicit rollback path, not an invisible mismatch fallback.
- Add operational dashboards and alerts.

**Exit criteria**

- No parity regressions.
- Index availability meets target.
- Rollback tested successfully.
- Live engine retirement decision documented separately.

---

## 13. Test plan

### 13.1 Unit tests

- canonical serialization and stable hashes;
- every TypeIR node round trip;
- recursive types and shared references;
- relation-fact directionality;
- completeness-certificate validation;
- manifest compatibility gates;
- incremental invalidation rules;
- proof-tree parity and validation;
- first-difference reporting for mismatches.

### 13.2 Existing suites that remain mandatory

- adversarial matrix;
- hostile `any` semantic rules;
- Phase-4 hostile audit gaps and regressions;
- multiproject workspace tests;
- program isolation tests;
- project selection matrix;
- release blocker positive and negative suites;
- forced-limit tests;
- Phase-3 identity matrices;
- campaign quality verification.

### 13.3 New parity matrices

For every test case, run:

```text
live extraction + live provider + pure evaluator
live extraction + serialized round trip + pure evaluator
cold indexed extraction + indexed provider + pure evaluator
incremental indexed extraction + indexed provider + pure evaluator
```

All four must produce the same normalized hash.

### 13.4 Property and mutation testing

Generate controlled changes for:

- parameter widening/narrowing;
- optionality changes;
- rest/tuple changes;
- return widening/narrowing with downstream reads and writes;
- readonly changes;
- overload reordering/removal/addition;
- generic constraint/default changes;
- conditional/mapped type changes;
- predicate/assertion removal;
- explicit `this` addition/removal;
- class private/protected identity changes;
- interface/type alias structural changes;
- symbol rename/move/delete;
- re-export chains;
- project-reference and compiler-option changes;
- dependency declaration changes.

Each mutation must assert both the final verdict and the complete normalized evidence hash.

### 13.5 Performance tests

Measure separately:

- cold repository ingestion;
- incremental commit ingestion;
- warm single-obligation query;
- warm multi-obligation query;
- indexed fallback relation lookup;
- query under concurrent read load;
- worker recycle cost;
- index database size and read amplification.

Report median, p95, p99, standard deviation/coefficient of variation, peak RSS, post-operation RSS, heap used, external memory, and artifact counts.

---

## 14. Observability

### 14.1 Ingestion metrics

- queue wait;
- project discovery/config parsing duration;
- program build and diagnostic duration;
- extraction duration by extractor;
- files/declarations/occurrences/types/relations processed;
- reused versus recomputed artifacts;
- worker peak RSS and recycle reason;
- publication and certificate-validation duration;
- ingestion failure/blocker counts.

### 14.2 Query metrics

- manifest lookup latency;
- records loaded and bytes decoded;
- obligations and consumers evaluated;
- relation cache hit/miss;
- identity mapping duration;
- compatibility/proof duration;
- authority duration;
- normalized serialization duration;
- total latency;
- query RSS/heap;
- indexed status and fallback reason.

### 14.3 Required trace identifiers

Every log/metric must carry:

```text
queryId or ingestionJobId
repositoryId
parentSha/candidateSha where applicable
projectId
schemaVersion
extractorVersion
proofRulesVersion
manifestHash
```

Do not log source text, absolute user paths, or full proof payloads by default.

---

## 15. Failure handling and recovery

| Failure | Required response |
|---|---|
| Missing manifest | Schedule ingestion; return indexing state |
| Partial manifest | Fail closed with structured completeness blocker |
| Schema mismatch | Require re-ingestion; never reinterpret old payload |
| Artifact hash mismatch | Quarantine generation and alert |
| Worker OOM/crash | Retry ingestion in a fresh worker; do not affect published generation |
| Missing relation fact | Bounded warm fallback or `UNDECIDABLE` |
| Database unavailable | Return infrastructure failure, never cached positive without validated evidence |
| Deadline exhausted | Cancel remaining work and return explicit timeout/incomplete state |
| Parity mismatch | Stop rollout for that engine/schema build and preserve both results |

Retries must be idempotent. Ingestion job keys should include repository, commit, project, schema, toolchain, configuration, and dependency identity.

---

## 16. Rollout and rollback

### 16.1 Rollout stages

1. Developer-only local index.
2. CI shadow evaluation.
3. Real campaign shadow evaluation.
4. Internal indexed reads for allowlisted repositories.
5. Percentage rollout with automatic parity monitoring.
6. Default indexed engine with live engine available by explicit switch.

### 16.2 Automatic rollback triggers

- any unsafe positive;
- any normalized evidence mismatch in a previously passing case;
- completeness certificate validation failure;
- p95 query latency above 15 seconds for three consecutive windows;
- query RSS above the agreed hard budget;
- index corruption or cross-repository contamination;
- unexplained rise in `UNKNOWN`/insufficient-evidence rate.

Rollback switches authority back to the live engine. It does not delete index data; preserve the failed generation for investigation.

---

## 17. Security and isolation requirements

- Repository ID is part of every primary lookup key.
- Content-addressed reuse across repositories is allowed only for immutable payloads that contain no repository-specific identity or absolute paths.
- Dependency roots remain read-only.
- Worker filesystem access is restricted to its snapshot/dependency/toolchain inputs.
- No candidate-only module may satisfy parent resolution.
- Parent historical obligations and candidate contracts remain distinct records.
- Database queries must never omit repository/project/schema predicates.
- Integrity hashes are verified before evidence becomes authoritative.

---

## 18. Implementation work breakdown

### Workstream A — Pure semantic contract

- Inventory every live compiler access in `TypeScriptCompatibility`, `TypeScriptUsageSpecializer`, identity analysis, and Pipeline B.
- Define provider methods for each access.
- Add serializable return types and explicit blockers.
- Refactor one semantic category at a time while retaining live parity.
- Remove the TypeScript dependency from the final evaluator package.

### Workstream B — Extraction

- Stabilize canonical declaration IDs.
- Extract proof-ready types and historical obligations.
- Extract reverse consumer edges.
- Extract diagnostics as plain records immediately.
- Add per-extractor completeness results.
- Add deterministic record ordering and hashes.

### Workstream C — Storage

- Implement migrations and repository APIs.
- Implement generation publication.
- Implement content-addressed deduplication.
- Implement integrity checks and inspection CLI.
- Implement schema lifecycle and safe GC.

### Workstream D — Workers and incremental updates

- Implement child-process protocol.
- Add language-service/incremental session.
- Implement invalidation planner.
- Add RSS governor and worker recycling.
- Add coordinator admission control and retry policy.

### Workstream E — Indexed query

- Validate manifests and certificates.
- Implement indexed identity and consumer lookup.
- Implement relation resolution.
- Connect pure evaluator and authority gate.
- Enforce deadlines and indexed-state responses.

### Workstream F — Verification and operations

- Build parity campaign.
- Add performance and memory dashboards.
- Add fault injection and soak tests.
- Implement rollout flags and rollback tooling.
- Document index repair and operator procedures.

---

## 19. Pull-request sequencing

Keep each PR reviewable and guarded by parity tests:

1. Canonical evidence hasher and baseline artifacts.
2. `Phase4SemanticProvider` interfaces plus live provider.
3. Pure identity mapping extraction.
4. Serializable historical obligation model.
5. TypeIR schema extensions and round-trip tests.
6. Pure compatibility evaluator for calls.
7. Pure evaluator for references, returns, generics, and structural types.
8. Storage interface and SQLite schema.
9. Cold ingestion worker and declaration/file manifests.
10. Consumer/reverse-edge ingestion.
11. Completeness certificates.
12. Indexed provider and query engine.
13. Incremental invalidation and commit updates.
14. Shadow parity campaign tooling.
15. Memory governor and worker recycling.
16. Operational rollout and rollback controls.

No PR may simultaneously change verdict rules and storage/execution architecture. Semantic rule changes require their own specification, tests, and baseline update.

---

## 20. Definition of done

The project is complete only when all of the following are true:

- warm query p95 is below 15 seconds on the declared benchmark machine and corpus;
- query execution does not create TypeScript programs or materialize snapshots;
- exact normalized evidence hash parity holds across all approved fixtures and real campaign cases;
- all hostile, adversarial, multiproject, isolation, and authority suites pass;
- zero unsafe positives are observed;
- incremental and cold ingestion produce identical published manifest hashes;
- query RSS stays within the agreed budget and shows no monotonic growth;
- worker RSS is bounded and recoverable through recycling;
- completeness certificates prevent absence-based false conclusions;
- schema upgrades, corruption, worker failure, and rollback have tested procedures;
- dashboards expose latency, memory, index status, blockers, and parity mismatches;
- the cold/unindexed behavior is explicit to callers and never presented as a warm authoritative verdict.

---

## 21. First implementation sprint

The first sprint must not attempt database ingestion yet. Its purpose is to prove that the verdict engine can be detached from live TypeScript objects.

1. Add `NormalizedEvidenceHasher` and freeze baseline hashes for the existing test/campaign corpus.
2. Inventory every `ts.*` object read performed after program construction.
3. Define `Phase4SemanticProvider` with no `any` and no `ts.*` types in its public API.
4. Implement `LiveProgramSemanticProvider` as an adapter over current programs.
5. Move one complete path—ordinary non-generic function calls with explicit arguments and return requirement—onto the provider-backed pure evaluator.
6. Run old and provider-backed paths side by side and require exact hash parity.
7. Add explicit blockers for any fact the provider cannot yet represent.
8. Measure evaluator-only latency and memory separately from extraction.
9. Document missing semantic facts discovered during the migration.
10. Do not proceed to persistence until the provider-backed live path passes the full call-site parity matrix.

Successful completion of this sprint validates the central architectural assumption: compiler work can occur before the query while authoritative Phase-4 evaluation can operate on complete serialized facts.

