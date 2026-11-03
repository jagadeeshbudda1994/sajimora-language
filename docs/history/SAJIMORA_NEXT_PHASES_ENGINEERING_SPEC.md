# Sajimora Next Phases — Evidence-First Multi-Language Compatibility Engineering Specification

**Document status:** PROPOSED IMPLEMENTATION CONTRACT  
**Intended successor line:** V33.x, only after explicit approval  
**Current production baseline:** V32.9-TS  
**Frozen specification:** `SAJIMORA_V32_9_SPECIFICATION.md`  
**Primary implementation packages:** `packages/core/src/sajimora`, `packages/analysis/src/sajimora`  
**Last updated:** 2026-09-12

---

## 0. Purpose and authority

This document defines the engineering work required to evolve Sajimora from a conservative, candidate-oriented TypeScript change analyzer into an evidence-first, dual-snapshot compatibility verifier with a language-neutral core. TypeScript is the first production language adapter. The architecture MUST permit later Java and other language adapters without moving language-specific semantics into the shared authority layer.

The intended product claim is:

> For a real Git parent-to-candidate mutation in a supported language, Sajimora identifies the exact changed declaration, exhaustively discovers relevant consumers within a declared analysis universe, evaluates each stable consumer against the parent and candidate contracts through that language's declared capabilities, and emits either a proof of preservation, a concrete incompatibility witness, or a precise explanation of why the relation is undecidable.

This document does **not** modify the frozen V32.9-TS specification. It is a prospective implementation contract. No V32.9 semantic rule, verdict rule, label, benchmark result, or historical artifact becomes changed merely because this file exists.

Implementation may begin only after this document is accepted as the next-version plan. Any intentional change to authoritative verdict semantics must be introduced in a separately versioned normative specification and must preserve the fail-closed guarantees stated below.

### 0.1 Normative language

The terms **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** are requirements keywords.

- **MUST/MUST NOT**: required for conformance.
- **SHOULD/SHOULD NOT**: expected unless a documented exception is approved.
- **MAY**: optional and non-authoritative.

### 0.2 Relationship to V32.9-TS

V32.9 remains the safety floor:

- `VIOLATED` requires at least one proven incompatible relevant consumer.
- `PRESERVED` requires complete discovery, certain identity, supported semantic scope, and compatible results for every evaluable consumer.
- Missing evidence, uncertain identity, unsupported semantics, or undecidable compatibility MUST block `PRESERVED`.
- `UNKNOWN` MUST NOT be reduced by assumption, heuristic confidence, naming convention, regex import matching, or repository-specific logic.

The next-version implementation may add richer evidence and decide cases that V32.9 could not decide, but only through new deterministic proof rules.

---

## 1. Product objective

### 1.1 Target capability

Given:

```text
repository
+ parent commit
+ candidate commit
+ real changed declaration
```

Sajimora will construct:

```text
parent language-program world
        +
candidate language-program world
        +
stable cross-version symbol identities
        +
stable cross-version consumer identities
        +
consumer-specific instantiated contracts
        ↓
proof / incompatibility witness / precise undecidable blocker
```

### 1.2 Differentiating product behavior

Sajimora is not intended to be another source-diff viewer, compiler wrapper, test runner, or probabilistic risk scorer. Its differentiator is a reviewable proof chain:

```text
real mutation
→ exact symbol
→ exact consumers
→ complete closure claim
→ cross-version identity
→ type relation per consumer
→ authority decision
```

Every final verdict MUST be reproducible without an LLM. Explanations MAY be rendered in natural language, but the underlying decision MUST come from deterministic evidence and rules.

### 1.3 Explicit non-goals

The following are outside the initial next-version scope:

- proving arbitrary runtime behavioral equivalence;
- deciding every construct expressible in the TypeScript type system;
- treating passing repository tests as universal compatibility proof;
- analyzing JavaScript-only repositories as if they were typed TypeScript;
- guessing contracts from names, comments, documentation prose, or import text;
- assigning semantic truth from the retired legacy 39-case dataset;
- repository-specific exceptions for Zod, NestJS, or any other project;
- converting `UNKNOWN` to a positive verdict merely to improve a metric.

### 1.4 Repository-agnostic invariant

All production analysis behavior MUST be repository-agnostic.

```text
For equivalent TypeScript program structures and equivalent mutations,
Sajimora MUST produce equivalent semantic evidence regardless of:

- repository owner or name;
- package name;
- directory naming convention;
- framework or library brand;
- target symbol spelling;
- test filename or test description;
- commit message wording;
- presence in the development benchmark.
```

Production code MUST NOT contain repository identities, known commit SHAs, benchmark case IDs, special symbol names, framework names, or path fragments used to select a semantic rule. Repository-specific data is permitted only in external fixtures and benchmark metadata.

Every new compatibility rule MUST be expressed over normalized language constructs and usage roles. Examples include “union source assignable to union target,” “callback return covariance,” and “finite mapped type expansion.” A rule named or conditioned around a specific project API is non-conformant.

No single repository may serve as the acceptance gate for a semantic feature. Each feature requires synthetic language-level unit fixtures plus cross-repository validation containing unrelated codebases and naming structures.

### 1.5 Language-neutral-core invariant

The shared Sajimora core MUST NOT encode TypeScript, Java, framework, package-manager, or build-tool semantics.

The core may know only language-neutral concepts:

- immutable revisions and snapshots;
- declarations and stable identities;
- mutations and before/after contract envelopes;
- consumers and versioned generic usage categories;
- evidence completeness and uncertainty;
- proof trees and incompatibility witnesses;
- adapter capabilities and unsupported-capability evidence;
- authoritative verdict algebra.

Language-specific concepts belong to adapters. Examples include TypeScript conditional types, Java checked exceptions, TypeScript declaration merging, Java erasure, npm exports, Maven modules, and Gradle source sets.

Adding a language MUST NOT require a new verdict authority, new completeness algebra, or repository-specific logic. It MAY require a language-specific program builder, project model, usage roles, contract payload, specialization engine, compatibility rules, and blocker vocabulary registered through versioned extension points.

---

## 2. Evidence model and trust boundaries

### 2.1 Required evidence layers

Each analyzed obligation MUST preserve these independently inspectable layers:

1. **Git evidence** — repository identity, parent SHA, candidate SHA, merge-parent policy, and actual diff.
2. **Mutation evidence** — exact before/after declaration, kind, location, and extracted contract.
3. **Program evidence** — selected language adapter, effective language/build configuration, toolchain version, source universe, parse diagnostics, and project/module relationships.
4. **Identity evidence** — parent target, candidate target, parent consumer, candidate consumer, and mapping confidence.
5. **Discovery evidence** — every closure, included occurrence, excluded occurrence, failure, ambiguity, and completeness status.
6. **Instantiation evidence** — selected overload, inferred generic environment, actual argument types, instantiated parameter types, and contextual return requirements.
7. **Relation evidence** — a deterministic compatibility proof tree, incompatibility witness, or named undecidable blocker.
8. **Authority evidence** — exact gate, exact rule, input evidence identifiers, and final verdict.

No later layer may silently repair or reinterpret an earlier incomplete layer.

### 2.2 Trusted inputs

Trusted factual inputs are limited to:

- Git object data for the requested commits;
- repository files present at those commits;
- effective language and build-model configuration derived from those files;
- deterministic output from a versioned language adapter and pinned supported toolchain;
- Sajimora's versioned deterministic algorithms;
- explicitly admitted external oracle artifacts used only for benchmark validation.

### 2.3 Untrusted inputs

The following MUST be treated as untrusted:

- repository documentation and comments;
- commit messages;
- test names;
- generated prose;
- campaign labels;
- cached previous verdicts;
- absolute local paths;
- execution order;
- temporary directory names;
- LLM interpretations.

These may be retained as context but MUST NOT independently determine compatibility.

---

## 3. Target architecture

### 3.1 Component flow

```text
GitRevisionProvider
  ├─ ParentSnapshot
  └─ CandidateSnapshot
          ↓
LanguageAdapterRegistry
          ↓
Selected LanguageAnalysisAdapter
  ├─ Parent language program/model
  └─ Candidate language program/model
          ↓
CrossVersionIdentityMapper
  ├─ TargetMapping
  └─ ConsumerMappings
          ↓
ConsumerDiscovery
  ├─ Existing V32.9 closures
  └─ Cross-version consumer lifecycle classification
          ↓
Language-specific UsageSpecializer
          ↓
LanguageContractIR extractor and canonicalizer
          ↓
Language-specific CompatibilityRelationEngine
          ↓
VerdictAuthority
          ↓
CanonicalEvidenceArtifact
```

### 3.2 Package ownership

The intended ownership boundaries are:

```text
packages/core/src/sajimora/
  types/                 Language-neutral evidence envelopes and contracts
  adapters/              Adapter interfaces and capability declarations
  compatibility/         Language-neutral proof/result contracts
  authority/             Sole owner of authoritative verdicts

packages/analysis/src/sajimora/
  snapshots/             Git snapshot and virtual filesystem adapters
  orchestration/         Adapter selection and language-neutral evidence flow
  identity/              Shared cross-version mapping utilities only
  pipelines/             Evidence flow only; no verdict invention
  universe/              Language-neutral dual-snapshot universe envelope
  languages/typescript/
    programs/            TypeScript Program and TypeChecker construction
    identity/            TypeScript symbol and consumer identity
    extractor/           Compiler-to-TypeScriptTypeIR extraction
    specialization/      TypeScript call/reference specialization
    compatibility/       TypeScript relation rules
    universe/            tsconfig/project discovery

packages/analysis/src/sajimora/languages/java/   Future; not current scope
  projects/              Maven/Gradle/source-set discovery
  programs/              Java compiler/source model
  identity/              Java declaration and usage identity
  extractor/             JavaContractIR extraction
  specialization/        Java call/override/generic specialization
  compatibility/         Java source/binary compatibility rules

scripts/sajimora/
  analyze.ts              User-facing CLI orchestration
  verify-artifact.ts      Canonical artifact/schema verification

tests/sajimora/ or package-local tests/
  fixtures/               Small deterministic repositories and commits
  real-commits/           Metadata only; no hidden truth from Sajimora
```

Final locations may follow existing package conventions, but ownership invariants MUST remain unchanged.

### 3.3 Authority separation

`VerdictAuthority` remains the only component allowed to emit an authoritative verdict.

- Extractors emit facts.
- Mappers emit identity results.
- Closures emit occurrence and completeness evidence.
- Specializers emit instantiated usage contracts.
- Relation rules emit `COMPATIBLE`, `INCOMPATIBLE`, or `UNDECIDABLE` evidence.
- Pipelines assemble evidence.
- Authority applies the versioned verdict algebra.

No helper, adapter, CLI, campaign runner, or test harness may translate uncertainty into `PRESERVED`.

### 3.4 Language adapter boundary

Every supported language MUST implement a versioned adapter contract. The orchestrator selects an adapter using repository evidence plus explicit command/configuration input. Filename extension alone MUST NOT silently resolve conflicting adapters.

```typescript
export interface LanguageAnalysisAdapter<
  TProgram,
  TContractPayload,
  TUsagePayload
> {
  readonly descriptor: LanguageAdapterDescriptor;

  detectProjects(input: SnapshotInput): ProjectDetectionResult;
  buildProgram(input: ProgramBuildInput): ProgramBuildResult<TProgram>;
  buildUniverse(program: TProgram): SnapshotAnalysisUniverse;

  deriveMutations(input: MutationDerivationInput<TProgram>): MutationDerivationResult;
  mapTarget(input: CrossVersionTargetInput<TProgram>): CrossVersionSymbolMapping;
  discoverConsumers(input: ConsumerDiscoveryInput<TProgram>): ConsumerDiscoveryResult;
  mapConsumers(input: CrossVersionConsumerInput<TProgram>): CrossVersionConsumerMapping[];

  extractContract(input: ContractExtractionInput<TProgram>): LanguageContractIR<TContractPayload>;
  specializeUsage(input: UsageSpecializationInput<TProgram>): SpecializedUsageContract<TUsagePayload>;
  evaluateRelation(input: RelationEvaluationInput<TContractPayload, TUsagePayload>): TypeRelationResult;
  validateEvidence(input: AdapterEvidenceBundle): AdapterEvidenceValidation;
}

export interface LanguageAdapterDescriptor {
  adapterId: string;
  adapterVersion: string;
  languages: string[];
  toolchainSupport: ToolchainSupportRange[];
  capabilities: LanguageCapability[];
  contractSchemaVersion: string;
  blockerNamespace: string;
}
```

Adapters declare capabilities positively:

```typescript
export type LanguageCapability =
  | 'DECLARATION_DIFF'
  | 'VALUE_REFERENCE_DISCOVERY'
  | 'TYPE_REFERENCE_DISCOVERY'
  | 'RE_EXPORT_DISCOVERY'
  | 'INHERITANCE_DISCOVERY'
  | 'OVERRIDE_DISCOVERY'
  | 'IMPLEMENTATION_DISCOVERY'
  | 'CALL_SPECIALIZATION'
  | 'GENERIC_SPECIALIZATION'
  | 'SOURCE_COMPATIBILITY'
  | 'BINARY_COMPATIBILITY'
  | 'RUNTIME_ORACLE_INTEGRATION';
```

Before evaluating an obligation, orchestration MUST compare its required capabilities with the adapter's declaration. A missing relevant capability produces a precise blocker and prevents `PRESERVED`.

### 3.5 Language-neutral contract envelope

The shared core owns only the envelope:

```typescript
export interface LanguageContractIR<TPayload = unknown> {
  schemaVersion: 'SAJIMORA_CONTRACT_IR_V1';
  languageId: string;
  adapterId: string;
  adapterVersion: string;
  payloadSchemaVersion: string;
  declarationKind: string;
  display: string;
  origin: LanguageNeutralOrigin;
  payload: TPayload;
}
```

Adapters own their payloads:

```text
TypeScript adapter → TypeScriptTypeIR
Java adapter       → JavaContractIR
```

`VerdictAuthority` may inspect status, completeness, capability coverage, proof validity, and blockers. It MUST NOT interpret language-specific payload fields or dispatch rules based on `languageId`.

---

## 4. Canonical next-version data contracts

The following interfaces describe the target contract. Exact filenames and generic parameter names may change during implementation review, but semantic fields MUST not be removed without updating this document.

### 4.1 Revision identity

```typescript
export interface RevisionIdentity {
  repositoryId: string;          // stable configured ID, never an absolute path
  commitSha: string;             // full resolved SHA
  parentSelection?: {
    strategy: 'EXPLICIT_PARENT' | 'FIRST_PARENT';
    selectedParentSha: string;
  };
}
```

Merge commits MUST require an explicit parent or a documented first-parent policy. Sajimora MUST NOT silently choose a merge parent.

### 4.2 Dual analysis universe

```typescript
export interface DualAnalysisUniverse {
  parent: SnapshotAnalysisUniverse;
  candidate: SnapshotAnalysisUniverse;
  configurationRelation: ConfigurationRelation;
}

export interface SnapshotAnalysisUniverse {
  revision: RevisionIdentity;
  languageId: string;
  adapterId: string;
  adapterVersion: string;
  toolchain: ToolchainIdentity;
  projects: ProjectIdentity[];
  includedFiles: RepositoryRelativePath[];
  excludedFiles: ExcludedFileEvidence[];
  parseFailures: ParseFailureEvidence[];
  unreadableFiles: RepositoryRelativePath[];
  discoveryStatus: 'DISCOVERY_COMPLETE' | 'DISCOVERY_INCOMPLETE';
}

export interface ConfigurationRelation {
  status: 'EQUIVALENT' | 'CHANGED_SUPPORTED' | 'CHANGED_UNSUPPORTED' | 'UNRESOLVED';
  changes: ConfigurationChange[];
}
```

Configuration differences affecting module resolution, strictness, JSX, project references, path aliases, module kind, or library declarations MUST be explicit evidence.

`ToolchainIdentity` is language-neutral. The TypeScript adapter records its compiler version and project model. A future Java adapter records the JDK/compiler model plus relevant Maven or Gradle model versions. Configuration-change details are adapter-owned payloads inside a shared status envelope.

### 4.3 Cross-version symbol identity

```typescript
export interface CrossVersionSymbolMapping {
  parent?: CanonicalSymbolIdentity;
  candidate?: CanonicalSymbolIdentity;
  status:
    | 'SAME_DECLARATION'
    | 'MOVED_DECLARATION'
    | 'RENAMED_DECLARATION'
    | 'ADDED_DECLARATION'
    | 'REMOVED_DECLARATION'
    | 'AMBIGUOUS'
    | 'UNRESOLVED';
  evidence: IdentityEvidence[];
}
```

Identity MUST use AST and compiler symbol evidence. File path and name equality alone are insufficient when multiple declarations or overloads are possible.

### 4.4 Consumer lifecycle

```typescript
export type ConsumerLifecycle =
  | 'STABLE_UNCHANGED'
  | 'STABLE_CHANGED_SAME_COMMIT'
  | 'ADDED_IN_CANDIDATE'
  | 'REMOVED_IN_CANDIDATE'
  | 'BINDING_REMOVED_IN_CANDIDATE'
  | 'AMBIGUOUS_ACROSS_VERSIONS';

export interface CrossVersionConsumerMapping {
  lifecycle: ConsumerLifecycle;
  parentOccurrence?: CanonicalUsageOccurrence;
  candidateOccurrence?: CanonicalUsageOccurrence;
  targetIdentity: 'SAME' | 'DIFFERENT' | 'UNCERTAIN';
  mappingEvidence: IdentityEvidence[];
}
```

Candidate-added tests MAY serve as external behavioral evidence, but MUST NOT be counted as stable parent consumers for backward-compatibility proof.

### 4.5 TypeScript adapter normalized Type IR

This is a TypeScript adapter payload, not a shared-core type system. It MUST be wrapped in `LanguageContractIR<TypeScriptTypeIR>` before entering shared orchestration or authority evidence.

```typescript
export type TypeScriptTypeIR =
  | PrimitiveTypeIR
  | LiteralTypeIR
  | UnionTypeIR
  | IntersectionTypeIR
  | ObjectTypeIR
  | ArrayTypeIR
  | TupleTypeIR
  | CallableTypeIR
  | TypeParameterIR
  | TypeReferenceIR
  | ConditionalTypeIR
  | MappedTypeIR
  | IndexedAccessTypeIR
  | TemplateLiteralTypeIR
  | UnsupportedTypeIR;

export interface TypeIRBase {
  schemaVersion: 'SAJIMORA_TYPE_IR_V1';
  display: string;
  origin: TypeOrigin;
  qualifiers: {
    nullable: boolean;
    optional: boolean;
    readonly: boolean;
  };
}

export interface TypeOrigin {
  snapshot: 'PARENT' | 'CANDIDATE';
  projectId: string;
  file: RepositoryRelativePath;
  span: SourceSpan;
  symbol?: CanonicalSymbolIdentity;
}

export interface UnsupportedTypeIR extends TypeIRBase {
  kind: 'UNSUPPORTED';
  blocker: TypeIRBlocker;
}
```

TypeScript Type IR MUST be compiler-ID independent, canonical, finite, cycle-safe, and serializable. Recursive types MUST use stable local references rather than recursively expanding without bound.

### 4.6 Generic environment and specialized usage

```typescript
export interface GenericBinding {
  parameter: CanonicalTypeParameterIdentity;
  inferredType: TypeScriptTypeIR;
  constraint?: TypeScriptTypeIR;
  inferenceSource: 'EXPLICIT_ARGUMENT' | 'CALL_INFERENCE' | 'CONTEXTUAL_INFERENCE' | 'DEFAULT';
}

export interface SpecializedUsageContract<TLanguagePayload = unknown> {
  languageId: string;
  adapterId: string;
  adapterVersion: string;
  usageSiteId: string;
  snapshot: 'PARENT' | 'CANDIDATE';
  usageKind: 'CALL' | 'CONSTRUCT' | 'REFERENCE' | 'PROPERTY_ACCESS' | 'TYPE_REFERENCE';
  selectedSignature?: SignatureIdentity;
  genericEnvironment: GenericBinding[];
  actualArguments: SpecializedArgument[];
  instantiatedParameters: SpecializedParameter[];
  instantiatedReturnType?: TypeScriptTypeIR;
  contextualRequirement?: TypeScriptTypeIR;
  diagnostics: CompilerDiagnosticEvidence[];
  status: 'SPECIALIZED' | 'PARTIALLY_SPECIALIZED' | 'UNDECIDABLE';
  blockers: SpecializationBlocker[];
  languagePayload: TLanguagePayload;
}
```

### 4.7 Relation result and proof tree

```typescript
export type RelationStatus = 'COMPATIBLE' | 'INCOMPATIBLE' | 'UNDECIDABLE';

export interface TypeRelationResult {
  status: RelationStatus;
  relation: RelationKind;
  rule: RelationRuleId;
  left: LanguageContractIR;
  right: LanguageContractIR;
  children: TypeRelationResult[];
  witness?: IncompatibilityWitness;
  blockers: RelationBlocker[];
}

export type RelationKind =
  | 'ASSIGNABLE_TO'
  | 'PARAMETER_ACCEPTS_ARGUMENT'
  | 'RETURN_SATISFIES_CONTEXT'
  | 'CALLBACK_PARAMETER_SAFE'
  | 'CALLBACK_RETURN_SAFE'
  | 'PROPERTY_READ_SAFE'
  | 'PROPERTY_WRITE_SAFE'
  | 'TYPE_ARGUMENT_SATISFIES_CONSTRAINT';
```

`INCOMPATIBLE` MUST include a concrete witness path. `UNDECIDABLE` MUST include at least one named blocker. An empty explanation is non-conformant.

Every proof node MUST carry the adapter ID, adapter version, language rule namespace, and rule ID. The shared core validates proof shape and verdict preconditions; it does not reimplement the adapter's language semantics.

---

## 5. Phase 0 — Baseline preservation and implementation readiness

### 5.1 Objective

Protect the known-correct V32.9 behavior before adding dual-snapshot semantics.

### 5.2 Work items

1. Record the current implementation SHA and dirty-worktree inventory.
2. Identify scoped Sajimora tests independently from unrelated repository-wide failures.
3. Add golden tests for all current `VerdictAuthority` gates.
4. Preserve the current real-diff CLI behavior as a baseline artifact schema.
5. Mark the retired 39-case dataset as non-authoritative in test configuration.
6. Create a clean fixture protocol for new synthetic unit fixtures and real historical validation cases.
7. Record the two Zod observations as diagnostic examples, not labels:
   - recursive inference type-alias mutation stops at semantic scope;
   - `prefault` reaches compatibility and stops at `UNDECIDABLE_COMPATIBILITY`.

### 5.3 Required tests

- Every authority gate returns the expected verdict and reason.
- Any `UNDECIDABLE` evaluable consumer blocks `PRESERVED`.
- Any certain incompatible consumer can establish `VIOLATED` according to the frozen precedence rule.
- Missing universe, incomplete closure, uncertain identity, and runtime failures remain fail-closed.
- Audit tracing remains observational and cannot influence verdict evaluation.

### 5.4 Exit criteria

```text
CURRENT_BEHAVIOR_GOLDENS: PASS
AUTHORITY_GATE_TESTS: PASS
LEGACY_39_USED_AS_TRUTH: NO
BASELINE_SHA_RECORDED: YES
```

---

## 6. Phase 1 — Production-grade real-repository command and canonical artifact

### 6.1 Objective

Make the existing real-diff command safe, portable, deterministic, and suitable as the outer shell for all later phases.

### 6.2 CLI contract

Target command:

```text
npm run sajimora:analyze -- \
  --repo <path> \
  --parent <sha> \
  --candidate <sha> \
  --language <auto|typescript|future-adapter-id> \
  --output <artifact.json>
```

The command MUST:

- resolve both revisions to full SHAs;
- require an explicit merge-parent choice when necessary;
- avoid modifying the user's working tree;
- avoid requiring the repository to be manually checked out at the candidate;
- use isolated read-only snapshots or virtual Git reads;
- emit repository-relative paths only;
- support deterministic JSON to stdout and optionally to an explicit output path;
- emit execution timing outside the canonical payload;
- distinguish analysis failure from an authoritative semantic verdict;
- record the selected adapter, version, capabilities, and selection evidence;
- fail on ambiguous language/project detection unless the caller selects an adapter explicitly;
- return documented process exit codes.

### 6.3 Process exit codes

```text
0  analysis completed; inspect verdicts
2  invalid arguments
3  Git/revision/repository failure
4  snapshot/program construction failure
5  canonical artifact validation failure
6  internal runtime failure
```

An authoritative `UNKNOWN` is a successful analysis and therefore exits `0`.

### 6.4 Canonicalization requirements

The canonical payload MUST contain:

- fixed schema version;
- fixed field ordering;
- stable case/target/consumer ordering;
- normalized `/` path separators;
- full commit SHAs;
- no absolute paths;
- no timestamps;
- no process IDs;
- no temporary paths;
- no object identity or compiler-internal numeric IDs;
- stable union/intersection/property ordering rules.

### 6.5 Exit criteria

- Two clean executions over identical inputs produce byte-identical artifacts.
- The command does not change target repository `git status`.
- The command works for an ordinary TypeScript repository without a custom Node require hook.
- The p-retry JavaScript limitation is reported as an explicit supported-language boundary.

---

## 7. Phase 2 — Dual-snapshot TypeScript program analysis

### 7.1 Objective

Construct accurate parent and candidate compiler worlds without contaminating one with files or configuration from the other.

### 7.2 Snapshot strategy

Preferred order:

1. Git object-backed virtual filesystem.
2. Isolated temporary worktrees with validated paths and guaranteed cleanup.
3. Explicit read-only caller-provided snapshot directories.

The implementation MUST NOT check out revisions into the user's active worktree.

Checkpoint and cache files MUST NOT become semantic inputs. Cache keys MUST include repository identity, full commit SHA, compiler version, effective configuration fingerprint, and relevant source-content hashes.

### 7.3 Program construction

For each snapshot:

1. Discover `tsconfig.json` files using deterministic project-boundary rules.
2. Resolve project references.
3. Apply the repository's effective compiler options.
4. Build one or more TypeScript `Program` instances.
5. Record included/excluded files and diagnostics.
6. Detect generated or missing declaration inputs.
7. Produce a `SnapshotAnalysisUniverse`.

### 7.4 Configuration changes

Configuration changes MUST be compared before semantic compatibility:

- `strict` family options;
- `module` and `moduleResolution`;
- `baseUrl` and `paths`;
- `rootDirs`;
- `types` and `typeRoots`;
- `lib` and `target`;
- `jsx`;
- `allowJs`/`checkJs`;
- project references;
- package `exports` relevant to resolution.

Unsupported material configuration changes block `PRESERVED` and are reported explicitly.

### 7.5 Program isolation invariants

- Parent source MUST never be resolved from the candidate filesystem by accident.
- Candidate source MUST never be resolved from the parent filesystem by accident.
- Dependency resolution must record whether a dependency came from repository source, lockfile-backed installation, bundled declarations, or ambient environment.
- Environment-provided type declarations not pinned by the repository MUST be declared as an evidence limitation.

Implemented dependency policy: analysis never installs or copies dependencies. A caller may provide an existing checkout with `--dependency-root`; Sajimora exposes only that checkout's `node_modules` to both isolated snapshots and accepts it only when the checkout lockfile is byte-identical to the lockfile in each analyzed revision. The artifact records the repository-relative lockfile, its SHA-256 hash, and `LOCKFILE_MATCHED_READ_ONLY`. A missing store, missing input, or lockfile mismatch remains explicit incomplete/fail-closed evidence.

### 7.6 Exit criteria

```text
PARENT_PROGRAM_BUILT: YES
CANDIDATE_PROGRAM_BUILT: YES
CROSS_SNAPSHOT_FILE_LEAKAGE_TESTS: PASS
CONFIGURATION_RELATION_RECORDED: YES
ACTIVE_WORKTREE_MODIFIED: NO
```

---

## 8. Phase 3 — Cross-version target and consumer identity

### 8.1 Objective

Prove which parent declaration corresponds to which candidate declaration, and which consumers persist across the change.

### 8.2 Target mapping evidence hierarchy

Use the following evidence in deterministic order:

1. Git diff hunk correspondence and AST declaration containment.
2. Canonical compiler symbol identity within each snapshot.
3. Declaration kind and owner chain.
4. Export path and re-export provenance.
5. Parameter/overload shape anchors.
6. Structural AST fingerprints excluding non-semantic trivia.

Name-only or line-only matching is insufficient.

### 8.3 Moves and renames

Moves/renames MAY be mapped when the diff and AST evidence identify exactly one counterpart. If multiple candidates remain plausible, status MUST be `AMBIGUOUS`.

No heuristic similarity threshold may silently convert ambiguity into identity.

### 8.4 Consumer mapping

Consumers are mapped using:

- file diff correspondence;
- enclosing declaration identity;
- syntax role;
- target binding identity;
- stable AST neighborhood anchor;
- argument and contextual-use position.

Each consumer receives one lifecycle classification from §4.4.

### 8.5 Compatibility participation policy

- `STABLE_UNCHANGED`: evaluate candidate compatibility using the stable consumer contract.
- `STABLE_CHANGED_SAME_COMMIT`: evaluate and preserve co-evolution evidence; changed consumer code does not automatically prove provider preservation.
- `ADDED_IN_CANDIDATE`: retain as candidate behavior evidence; exclude from backward-preservation universal quantification unless a new-version specification explicitly defines another proposition.
- `REMOVED_IN_CANDIDATE`: report removal; do not claim it remains compatible.
- `BINDING_REMOVED_IN_CANDIDATE`: apply the existing frozen exclusion rules and prove downstream completeness.
- `AMBIGUOUS_ACROSS_VERSIONS`: block `PRESERVED`.

### 8.6 Exit criteria

- Every evaluable consumer has a deterministic lifecycle.
- Added tests are never mislabeled as stable old consumers.
- Rename, move, overload, and same-name-negative-control fixtures pass.
- Ambiguity remains fail-closed.

---

## 9. Phase 4 — TypeScript compatibility engine

### 9.1 Objective

For every stable evaluable consumer, determine whether the candidate provider remains compatible with that consumer's actual typed use.

The engine is consumer-specific. It does not need to prove compatibility for every theoretical instantiation of a generic API when the authoritative proposition is limited to actual discovered consumers.

### 9.2 Compatibility questions by usage role

#### Function and method call

For each actual argument `A_i` and instantiated candidate parameter `P_i`:

```text
A_i ASSIGNABLE_TO P_i
```

For contextual use of the result, candidate return `R_new` must satisfy consumer requirement `C`:

```text
R_new ASSIGNABLE_TO C
```

#### Constructor call

Apply function-call rules to the selected construct signature and verify the resulting instance type against its contextual requirement.

#### Value reference without call

Compare the candidate value's callable/object type against the contextual type at the reference site. Bare references MUST NOT be treated as calls.

#### Property read

The candidate property type must remain assignable to the consumer's contextual requirement.

#### Property write

The written value type must remain assignable to the candidate property type. Readonly changes are evaluated as write incompatibilities when a stable write exists.

#### Type reference

The instantiated candidate type must satisfy the consumer's actual type-position constraints. Unsupported type-level relations return a named blocker.

### 9.3 Type IR extraction

The extractor MUST:

- use the snapshot's `TypeChecker`;
- preserve alias identity and optionally expanded form;
- canonicalize unions and intersections;
- retain optionality separately from `undefined` union membership;
- retain property read/write and readonly information;
- retain call/construct signatures and overload identity;
- retain generic constraints and defaults;
- use stable recursion references;
- impose deterministic depth/node budgets;
- emit `UNSUPPORTED` nodes instead of truncating silently.

### 9.4 Generic call-site specialization

For each call:

1. Resolve the exact target symbol.
2. Obtain the selected overload in each applicable snapshot.
3. derive explicit or inferred generic bindings;
4. capture actual argument types at the call expression;
5. capture instantiated parameter types after substitution;
6. capture instantiated return type;
7. capture contextual return requirement;
8. record compiler diagnostics relevant to the call;
9. compare parent and candidate evidence without sharing compiler objects across programs.

The TypeScript compiler adapter may use carefully isolated version-specific logic where public APIs do not expose required inference details. Such logic MUST be covered by compiler-version tests and MUST emit an explicit unsupported-version blocker when it cannot operate safely.

### 9.5 Relation engine properties

The relation engine MUST be:

- pure over Type IR inputs;
- deterministic;
- directional;
- cycle-safe;
- memoized by canonical relation key;
- proof-producing;
- incapable of returning `COMPATIBLE` without a successful rule;
- incapable of returning `INCOMPATIBLE` without a witness;
- incapable of returning `UNDECIDABLE` without a blocker.

### 9.6 Initial rule order

Rules MUST be applied in documented deterministic order. Initial precedence:

1. exact canonical equality;
2. `never`, `unknown`, and `any` policy;
3. primitive and literal relations;
4. null/undefined/optionality relations;
5. union source and union target relations;
6. intersection relations;
7. tuple and array relations;
8. object property relations;
9. index signatures;
10. callable signatures;
11. generic references with resolved arguments;
12. utility-type reductions;
13. reducible indexed-access/mapped/conditional types;
14. named unsupported blocker.

### 9.7 `any`, `unknown`, and `never`

These types require explicit policy:

- `never` is assignable to all types as a source but does not prove reachability.
- all types are assignable to `unknown` as a target.
- `unknown` is not assignable to a narrower target without narrowing evidence.
- `any` MUST NOT automatically establish a strong preservation proof. It introduces an escape-hatch evidence marker. Whether it blocks `PRESERVED` must be defined in the next normative specification before implementation authority changes.

### 9.8 Union rules

For source union `S1 | ... | Sn` assignable to target `T`, every source member must be assignable to `T`.

For source `S` assignable to target union `T1 | ... | Tn`, at least one target member must accept `S`.

An undecidable required branch keeps the enclosing proof undecidable unless another sound rule proves the proposition.

### 9.9 Object rules

Object compatibility MUST account for:

- required versus optional properties;
- explicit `undefined` versus optional absence;
- readonly and write usage;
- string/number/symbol index signatures;
- exact property names including computed literals;
- getter/setter direction;
- call and construct signatures;
- excess-property behavior only when relevant to a fresh object literal call site.

Property order is not semantic but proof output order MUST be canonical.

### 9.10 Function and callback variance

For an actual call, arguments are checked against instantiated candidate parameters.

For assigning one function value to another:

- parameter positions are contravariant under the applicable strict-function policy;
- return positions are covariant;
- optional/rest parameter arity rules are explicit;
- method bivariance, if honored by TypeScript in the specific context, must be recorded as a compiler-policy rule rather than generalized silently;
- async return relations normalize through `PromiseLike` only when the compiler configuration supports that relation.

### 9.11 Overloads

The engine MUST preserve:

- ordered overload set;
- implementation signature distinction;
- selected parent overload;
- selected candidate overload;
- ambiguity or failure to select;
- generic bindings for the selected overload.

A changed overload set is not automatically incompatible. The real stable call is incompatible only when no candidate overload soundly accepts it or the resulting type violates its consumer context.

### 9.12 Utility types

Initial deterministic reductions SHOULD cover:

```text
Partial<T>
Required<T>
Readonly<T>
Pick<T, K>
Omit<T, K>
Record<K, V>
Exclude<T, U>
Extract<T, U>
NonNullable<T>
Parameters<T>
ReturnType<T>
Awaited<T>
```

Reduction occurs only when input arguments are sufficiently known. Otherwise the engine emits `UTILITY_TYPE_NOT_REDUCIBLE`.

### 9.13 Conditional, mapped, and indexed-access types

These types are supported only when reducible using concrete call-site bindings and deterministic rules.

Examples:

- `T extends string ? A : B` with concrete `T = string` may reduce to `A`.
- `T[K]` may reduce when both `T` and `K` are concretely known.
- mapped properties may expand when key space is finite and within budget.

Unresolved distributivity, `infer` capture, open key spaces, circular reduction, or budget exhaustion MUST return specific blockers.

### 9.14 Initial blocker vocabulary

```text
GENERIC_BINDING_UNAVAILABLE
OVERLOAD_SELECTION_UNAVAILABLE
CONTEXTUAL_TYPE_UNAVAILABLE
TYPE_IR_EXTRACTION_UNSUPPORTED
UTILITY_TYPE_NOT_REDUCIBLE
CONDITIONAL_TYPE_NOT_REDUCIBLE
MAPPED_TYPE_OPEN_KEY_SPACE
INDEXED_ACCESS_KEY_UNKNOWN
RECURSIVE_TYPE_BUDGET_EXCEEDED
COMPILER_VERSION_UNSUPPORTED
ANY_ESCAPE_HATCH_POLICY_REQUIRED
CALLBACK_VARIANCE_UNSUPPORTED
CROSS_PROJECT_DECLARATION_UNAVAILABLE
```

Every blocker MUST contain the usage site, source type display, rule attempted, and snapshot.

### 9.15 External diagnostic cases, not tuning targets

Real evidence pair:

```text
repository:  colinhacks/zod
parent:      0c483c58849fdb6445aea4f54b1bac6b57ab3d22
candidate:   9446b5cc14c5bf137790f1f66abf602044871223
target:      packages/zod/src/v4/mini/schemas.ts::prefault
mutation:    EXPORTED_SIGNATURE_MUTATED
```

The existing Zod diagnostic reached `COMPATIBILITY / UNDECIDABLE_COMPATIBILITY` after resolving direct calls and a re-export. It is one external observation of a general generic-call limitation. It MUST NOT determine rule shape, rule precedence, hard-coded handling, or release success by itself.

After general language-level rules are implemented, the diagnostic SHOULD improve from a generic gate reason to either:

- a complete consumer-specific proof;
- a concrete incompatibility witness; or
- an exact irreducible relation blocker showing the inferred environment and failed rule.

The diagnostic MUST NOT demand `PRESERVED` in advance. It MUST remain `UNKNOWN` if the repository-agnostic rules cannot prove the relation.

The actual Phase 4 milestone is repository-independent:

```text
1. Generic specialization passes language-level fixtures whose symbols and paths are randomly renamed.
2. The same rule produces the same proof for equivalent structures in at least three unrelated repositories or independently constructed fixture families.
3. Removing all repository names and commit metadata from the input does not change the semantic result.
4. No production branch condition references a benchmark case, repository, framework, package, path convention, or known symbol name.
5. The Zod case is run only after the rule set is frozen for that validation round.
```

### 9.16 Phase 4 test matrix

Each rule requires at least:

- compatible positive case;
- incompatible negative case;
- undecidable case;
- nested composition case;
- deterministic proof serialization case;
- comparison with TypeScript compiler diagnostics where applicable.

Required fixture families:

```text
functions/basic-parameters
functions/optional-rest
functions/return-context
functions/callback-variance
functions/overloads
objects/required-optional
objects/readonly-read-write
objects/index-signatures
unions/source-target
intersections
generics/explicit
generics/inferred
generics/constrained
utilities/common
conditional/reducible
conditional/undecidable
mapped/finite
recursive/budget
```

For every semantic fixture family, add metamorphic variants that change only irrelevant surface information:

- repository name;
- package name;
- file and directory names;
- declaration and parameter names;
- formatting and comments;
- import alias spelling;
- declaration location where module semantics remain equivalent.

The result status and proof-rule structure MUST remain equivalent across these variants.

### 9.17 Phase 4 exit criteria

```text
TYPE_IR_SCHEMA_VERSIONED: YES
TYPE_IR_BYTE_DETERMINISTIC: YES
RELATION_RULES_HAVE_PROOF_TREES: YES
INCOMPATIBLE_RESULTS_HAVE_WITNESSES: YES
UNDECIDABLE_RESULTS_HAVE_BLOCKERS: YES
GENERIC_CALL_SPECIALIZATION_FIXTURES: PASS
OVERLOAD_FIXTURES: PASS
CALLBACK_VARIANCE_FIXTURES: PASS
ZOD_PREFAULT_EXACT_BLOCKER_OR_PROOF: YES
REPOSITORY_NAME_INDEPENDENCE_TESTS: PASS
SYMBOL_RENAME_METAMORPHIC_TESTS: PASS
CROSS_REPOSITORY_RULE_VALIDATION: PASS
PRODUCTION_REPOSITORY_HEURISTICS: ZERO
UNKNOWN_CONVERTED_WITHOUT_PROOF: NO
```

---

## 10. Phase 5 — Proof-carrying verdicts and explanation artifacts

### 10.1 Objective

Turn internal relation evidence into a stable artifact another engineer can audit without rerunning Sajimora.

### 10.2 Proof artifact structure

Each obligation record MUST include:

```text
obligation identity
parent/candidate revisions
target mapping
before/after contracts
consumer enumeration
consumer lifecycle mappings
closure completeness
generic specialization per usage
relation proof per usage
authority decision
verdict
```

### 10.3 `PRESERVED` explanation

For every evaluable stable consumer, show:

- exact consumer location;
- actual argument and contextual types;
- selected candidate signature;
- successful relation rule tree;
- proof that discovery and identity prerequisites were satisfied.

### 10.4 `VIOLATED` explanation

Show at least one minimal witness:

```text
consumer location
argument/property/return path
old accepted relation
new rejected relation
first incompatible nested path
```

Example:

```text
src/client.ts:42 argument 1
actual: { id: number }
candidate parameter requires: { id: string }
witness path: .id
reason: number is not assignable to string
```

### 10.5 `UNKNOWN` explanation

Show the first authority-blocking condition and all underlying blockers needed to reproduce it. A user must not need to inspect source code to understand whether the issue is discovery, identity, configuration, semantic scope, specialization, or type relation.

### 10.6 Artifact schemas

Schemas MUST be versioned separately:

```text
SAJIMORA_ANALYSIS_ARTIFACT_V2
SAJIMORA_CONTRACT_IR_V1
SAJIMORA_TYPE_IR_V1
SAJIMORA_PROOF_TREE_V1
```

Schema evolution MUST be additive within a version or explicitly version-bumped.

### 10.7 Exit criteria

- A reviewer can trace every verdict to source evidence and a rule.
- Machine paths and nondeterministic data are absent.
- Artifact schema validation passes.
- Two runs are byte-identical.
- Human-readable rendering is generated from the canonical artifact, not the reverse.

---

## 11. Phase 6 — Independent real-change benchmark

### 11.1 Objective

Measure correctness using real repository changes whose expected property can be established without Sajimora.

### 11.2 Case admission requirements

Every benchmark case MUST have:

```text
repository and immutable URL
parent full SHA
candidate full SHA
actual Git diff
unique target
before contract
after contract
stable consumer mapping where compatibility is claimed
independent oracle
oracle reproduction command or immutable source
expected proposition
reason the oracle is independent of Sajimora
```

### 11.3 Acceptable independent oracles

- compiler diagnostic introduced or removed by the mutation;
- focused regression test that demonstrably exercises the changed behavior;
- independently reproducible runtime observation;
- documented breaking-change report tied to the exact declaration;
- upstream bug report plus reproducer tied to the exact commit.

“Tests pass” without affected-behavior coverage is insufficient.

### 11.4 Dataset partitions

- development fixtures: synthetic, small, exhaustive rule testing;
- public calibration cases: real commits with visible labels;
- held-out validation cases: real commits not used to tune rules;
- diagnostic cases: useful failures without authoritative labels.

No repository may dominate a benchmark partition. Accepted validation sets SHOULD span different repository shapes, such as application monorepos, framework projects, utility libraries, schema/type-heavy libraries, and ordinary service code. A rule is not considered externally validated when all supporting cases come from one project family.

The retired legacy 39 cases remain excluded from accuracy scoring.

### 11.5 Metrics

Report separately:

```text
supported-case correctness
false PRESERVED count
false VIOLATED count
UNKNOWN by blocker category
discovery completeness rate
identity certainty rate
specialization success rate
relation-decision rate
artifact determinism
runtime and peak memory
```

Reducing `UNKNOWN` is never an independent success criterion. It is successful only when replaced by a correct proof or witness.

### 11.6 Release gates

- Zero known false `PRESERVED` in admitted validation cases.
- Zero known false `VIOLATED` in admitted validation cases.
- Every definite verdict has a valid proof artifact.
- Every `UNKNOWN` has a precise category and blocker.
- Benchmark discovery and execution are deterministic.
- Labels and expected outcomes are versioned and never silently edited.

---

## 12. Phase 7 — Future language-adapter onboarding

### 12.1 Objective

Add a new language without changing shared verdict meaning, completeness algebra, proof validation, Git evidence rules, or repository-agnostic invariants.

Phase 7 is an onboarding protocol, not authorization to implement Java during the TypeScript milestone.

### 12.2 Adapter admission sequence

Every new language follows this order:

1. Define the language proposition: source compatibility, binary compatibility, or another precisely scoped claim.
2. Publish an adapter capability matrix and explicit unsupported boundaries.
3. Define a versioned language-contract payload schema.
4. Implement project/build-model discovery without executing repository code.
5. Implement dual-snapshot language program/model construction.
6. Implement declaration, target, consumer, and cross-version identity.
7. Implement language-specific usage specialization.
8. Implement proof-producing language relation rules.
9. Pass the shared adapter conformance suite.
10. Pass language-level synthetic and metamorphic fixtures.
11. Validate against multiple unrelated real repositories with independent oracles.
12. Register the adapter only after deterministic artifacts and fail-closed behavior are proven.

### 12.3 Shared adapter conformance suite

All adapters MUST pass the same language-neutral tests:

- descriptor and schema version validation;
- positive capability declaration;
- unsupported-capability fail-closed behavior;
- parent/candidate snapshot isolation;
- repository-relative evidence paths;
- cross-version identity ambiguity handling;
- closure completeness reporting;
- proof-tree schema validation;
- incompatibility-witness requirement;
- undecidable-blocker requirement;
- deterministic artifact serialization;
- authority separation;
- repository/symbol/path rename metamorphic checks.

### 12.4 Future Java adapter shape

A Java adapter is expected to own:

```text
Project discovery:
  Maven modules, Gradle projects, source sets, generated-source declarations,
  JDK/toolchain level, module-info.java, annotation-processing boundary

Declaration model:
  package, class, interface, record, enum, annotation, constructor,
  method, field, type parameter, nested declaration

Consumer graph:
  method/constructor calls, field reads/writes, inheritance, implementation,
  override, annotation use, generic type reference, module/package access

Compatibility rules:
  overload resolution, generic bounds, wildcards, variance through use-site
  bounds, covariant returns, checked exceptions, access changes, static/instance
  changes, final/abstract changes, record components, erasure, bridge methods

Optional binary-compatibility capability:
  JVM descriptors, linkage-visible members, erasure collisions, binary names,
  interface/class evolution, constant inlining boundary
```

Java source compatibility and Java binary compatibility MUST be separate capabilities and separate propositions. An adapter MUST NOT claim one based on proof of the other.

### 12.5 Java-specific safety boundaries

- Annotation processors and build plugins MUST NOT execute by default.
- Generated sources unavailable without execution MUST be reported as incomplete evidence.
- Reflection, dependency injection, service loaders, serialization frameworks, and configuration-driven symbol use require explicit capabilities; otherwise they remain unsupported semantic possibilities.
- Lombok or compiler plugins require a declared adapter/plugin model or an explicit limitation.
- Maven/Gradle dependency resolution must be deterministic and must not silently use machine-global caches as semantic truth.
- JDK version and preview-feature state are part of the evidence identity.

### 12.6 Java adapter exit criteria

```text
SHARED_CORE_CHANGED_FOR_JAVA_SEMANTICS: NO
LANGUAGE_ADAPTER_CONFORMANCE: PASS
JAVA_CONTRACT_SCHEMA_VERSIONED: YES
JAVA_SOURCE_COMPATIBILITY_CAPABILITY: PROVEN / NOT_CLAIMED
JAVA_BINARY_COMPATIBILITY_CAPABILITY: PROVEN / NOT_CLAIMED
MAVEN_FIXTURES: PASS
GRADLE_FIXTURES: PASS
MULTI_MODULE_FIXTURES: PASS
GENERIC_AND_OVERLOAD_FIXTURES: PASS
CHECKED_EXCEPTION_FIXTURES: PASS
REAL_REPOSITORY_ORACLES: PRESENT
DETERMINISTIC: YES
```

---

## 13. Cross-cutting requirements

### 13.1 Determinism

All semantic artifacts MUST be independent of:

- execution order;
- CPU count;
- filesystem enumeration order;
- map insertion order;
- temporary locations;
- process identity;
- timestamps;
- operating-system path separators.

Parallel work is allowed only when final sorting and canonicalization eliminate scheduling effects.

### 13.2 Performance

Performance optimizations MAY include:

- immutable per-snapshot program reuse within one run;
- memoized adapter Contract IR extraction by snapshot and stable native-contract key;
- memoized relation checks by canonical relation tuple;
- repository/project-level parallelism;
- lazy proof expansion for human rendering.

Optimizations MUST NOT cache classifications as truth or reuse artifacts across mismatched commit/configuration/compiler keys.

Initial performance budgets are observational until measured. No correctness rule may be weakened to meet a time budget.

### 13.3 Resource bounds

Recursive and expansive types require explicit bounds:

- maximum adapter Contract IR nodes per root;
- maximum recursive expansion depth;
- maximum union/intersection members;
- maximum mapped finite key expansion;
- maximum proof-tree nodes;
- maximum analysis wall time per obligation.

Exceeding a bound yields a named `UNDECIDABLE` blocker, never silent truncation or compatibility.

### 13.4 Security

- Repository paths must be canonicalized and contained.
- Git arguments must be passed as argument arrays, not shell-concatenated commands.
- Repository code must never be executed for static analysis.
- `tsconfig` plugins and arbitrary build scripts must not run during program construction.
- Dependency installation is outside the default static-analysis path.
- Symlinks escaping the repository/snapshot root must be rejected or explicitly excluded.
- Artifact content must not expose secrets from unrelated files.

### 13.5 Language toolchain-version policy

The artifact MUST record for every selected adapter:

- Sajimora language-adapter ID and version;
- compiler/language-model/build-model versions used;
- repository-declared toolchain version when discoverable;
- mismatch policy.

The TypeScript adapter records TypeScript compiler versions. A future Java adapter records JDK/compiler, Maven/Gradle model, and plugin-model versions as applicable. Unsupported toolchain versions return explicit evidence. Version-specific adapter behavior requires contract tests.

### 13.6 Error taxonomy

Keep these categories separate:

```text
ANALYSIS_INPUT_FAILURE
GIT_SNAPSHOT_FAILURE
PROGRAM_CONSTRUCTION_FAILURE
REPOSITORY_CONFIGURATION_LIMITATION
DISCOVERY_INCOMPLETENESS
IDENTITY_UNCERTAINTY
SPECIALIZATION_UNDECIDABLE
TYPE_RELATION_UNDECIDABLE
ENGINE_RUNTIME_FAILURE
PRE_EXISTING_REPOSITORY_TEST_FAILURE
```

Do not mix execution failures with semantic verdicts.

---

## 14. Implementation sequence and dependency graph

```text
Phase 0 baseline
  ↓
Language-neutral adapter contract and conformance harness
  ↓
Phase 1 canonical CLI/artifact
  ↓
Phase 2 dual programs
  ↓
Phase 3 cross-version identity
  ↓
Phase 4A Type IR
  ↓
Phase 4B basic relation rules
  ↓
Phase 4C usage specialization
  ↓
Phase 4D generics/overloads/callbacks
  ↓
Phase 5 proof-carrying authority artifacts
  ↓
Phase 6 independent benchmark and release decision
  ↓
Phase 7 future language onboarding protocol
```

The TypeScript Type IR design may begin during Phase 2, but authoritative cross-version verdict integration MUST wait for reliable dual programs and identity mapping. Future languages enter only through Phase 7 after the shared adapter boundary is stable.

---

## 15. Proposed implementation slices

Each slice should be independently reviewable and should avoid mixing infrastructure, semantic rules, and benchmark labels in one commit.

### Slice 0 — Language-neutral adapter foundation

- Add `LanguageAnalysisAdapter`, descriptor, capabilities, contract envelope, and adapter registry contracts.
- Add shared conformance tests using a minimal fake adapter.
- Prove that authority does not inspect language payloads or dispatch by language ID.
- Register TypeScript as the first adapter without changing V32.9 verdict behavior.

### Slice 1 — Baseline tests and schemas

- Add authority gate goldens.
- Add artifact schema tests.
- Record legacy benchmark retirement in test configuration.

### Slice 2 — Read-only Git snapshots

- Add revision resolver and snapshot filesystem.
- Prove active working tree remains unchanged.

### Slice 3 — Dual program builder

- Build parent/candidate programs.
- Emit configuration and universe evidence.

### Slice 4 — Cross-version identity

- Map targets and consumers.
- Add lifecycle classifications and ambiguity tests.

### Slice 5 — Type IR V1

- Implement primitives, literals, unions, arrays, tuples, basic objects, functions, recursion references, and unsupported nodes.
- Add deterministic serialization tests.

### Slice 6 — Basic relation engine

- Implement equality, primitives, nullability, unions, basic objects, and direct calls.
- Add proof trees and witnesses.

### Slice 7 — Contextual usage

- Implement argument, return-context, property read/write, and callback direction.

### Slice 8 — Generic specialization

- Capture selected signatures and inferred bindings.
- Add explicit/inferred/constrained generic fixtures.
- Add symbol/path/package rename metamorphic variants.

### Slice 9 — Overloads and utility types

- Add overload mapping and initial utility reductions.

### Slice 10 — Conditional/mapped/indexed reductions

- Implement bounded concrete reductions and blocker taxonomy.

### Slice 11 — Authority integration

- Introduce the versioned next-generation compatibility evidence.
- Update authority only through an approved normative specification change.

### Slice 12 — Real benchmark

- Admit independently evidenced cases.
- Require unrelated repository families for any cross-repository capability claim.
- Run clean deterministic validation twice.

---

## 16. Review checklist before coding

The following decisions require explicit agreement before semantic implementation:

1. Is the authoritative proposition limited to actual repository consumers, or does it claim public API compatibility for unknown external consumers?
2. How does `any` affect proof strength and `PRESERVED` eligibility?
3. How are consumers changed in the same commit treated in provider compatibility versus co-evolution claims?
4. Which TypeScript compiler versions are supported initially?
5. Are candidate-added regression tests evidence only, or part of a separately named candidate-validity proposition?
6. What merge-parent policy is acceptable?
7. What resource bounds are acceptable for recursive/mapped types?
8. Which module-resolution and project-reference configurations are initially supported?
9. What minimum repository diversity is required before advertising a compatibility rule as externally validated?
10. Which language-neutral usage roles belong in the core, and which roles remain adapter extensions?
11. What compatibility propositions may adapters register beyond source compatibility?
12. What minimum conformance suite must every future adapter pass before registration?

Until these decisions are versioned, implementations MUST retain `UNKNOWN` at the affected boundary.

---

## 17. Definition of done for the next major milestone

The first meaningful next-version milestone is complete when:

```text
1. A real repository can be analyzed without changing its checkout.
2. Parent and candidate TypeScript programs are independently constructed.
3. One changed exported function is uniquely mapped across versions.
4. Stable parent consumers are uniquely mapped to candidate consumers.
5. Each call has an instantiated candidate signature and contextual contract.
6. Basic and generic relation results contain proof trees, witnesses, or blockers.
7. VerdictAuthority remains the only source of verdicts.
8. No UNKNOWN becomes PRESERVED without a complete proof.
9. The canonical artifact is byte-identical across two clean runs.
10. Admitted real cases from multiple unrelated repository families have independent oracles.
11. Repository-name, path-name, package-name, and symbol-name metamorphic tests preserve equivalent results.
12. The Zod prefault diagnostic emits an exact relation blocker or proof only after the general rule set is frozen for the validation round.
13. No production semantic rule contains repository-specific conditions.
14. The legacy 39-case dataset is not used for correctness claims.
15. TypeScript is selected through the same versioned adapter interface available to future languages.
16. Shared authority and completeness code contain no TypeScript-specific payload interpretation.
17. A fake second adapter passes language-neutral orchestration and artifact conformance without adding semantic branches to authority.
```

---

## 18. Completion report template for each phase

Every phase implementation report must end with:

```text
PHASE:
<phase identifier>

IMPLEMENTED_REQUIREMENTS:
<list>

DEFERRED_REQUIREMENTS:
<list or NONE>

SCOPED_TESTS:
PASS / FAIL

PRE_EXISTING_REPOSITORY_FAILURES:
NONE / PRESENT

NEW_FAILURES:
NONE / PRESENT

CANONICAL_ARTIFACT_DETERMINISTIC:
YES / NO / NOT_APPLICABLE

AUTHORITY_SEPARATION_PRESERVED:
YES / NO

UNKNOWN_CONVERTED_WITHOUT_PROOF:
NO / YES

PRODUCTION_SEMANTICS_CHANGED:
NO / YES — <approved specification reference>

COMMIT_SHA:
<sha or NONE>

VERDICT:
PHASE_COMPLETE / PHASE_INCOMPLETE / PHASE_BLOCKED
```

---

## 19. Recommended starting point

Begin with Phase 0 and the language-adapter contract, then proceed to Phase 2 design. The first coding objective should define the language-neutral adapter descriptor, capability model, contract envelope, registry, and conformance tests. Register the existing TypeScript implementation through this boundary without changing its verdicts.

The next spike should be a TypeScript `DualProgramBuilder` over a minimal repository-neutral fixture. It must load parent and candidate snapshots without modifying the fixture checkout, record both universes, and resolve the same changed declaration in both programs.

After the spike passes generic fixtures and rename metamorphic variants, validate it against multiple unrelated real repositories. Zod `prefault` may be one diagnostic case in that set, but it must not be the first or only acceptance target.

Do not begin by adding generic compatibility rules directly to `TypeScriptCompatibility.ts`. Without dual-program isolation and cross-version identity, those rules would operate on incomplete evidence and could produce convincing but invalid results.

The first spike is successful even if its semantic verdict remains `UNKNOWN`. Its purpose is to establish the trustworthy substrate on which Phase 4 proofs will depend.
