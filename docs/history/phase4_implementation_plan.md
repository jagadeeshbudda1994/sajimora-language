# Implementation Plan — Sajimora V33 Phase 4: Semantic Compatibility & Proof (Polyglot & Repo-Agnostic)

Implement the complete **Sajimora V33 Phase 4** semantic compatibility engine from the frozen [`SAJIMORA_V33_PHASE4_SPEC.md`](file:///e:/sajimora-v32/SAJIMORA_V33_PHASE4_SPEC.md) (Revision R4). Phase 4 is the first phase permitted to determine semantic compatibility between a changed declaration and its historical consumers, extracting expectations from the parent program and contracts from the candidate program, constructing deterministic proof trees and witnesses, and projecting evidence into the frozen `VerdictAuthority`.

## User Review Required

> [!IMPORTANT]
> **Polyglot & Repo-Agnostic Core Invariant:**
> - Core contracts, proof tree structures, witnesses, blockers, cycle algorithms, and `VerdictAuthority` integration are **strictly language-agnostic and repository-agnostic**.
> - Future addition of new languages (e.g., Python, Go, Java, Rust) MUST NOT require rewriting the core proof engine, cycle detection, budget accounting, or authority integration. Language-specific details (Type IR definitions, AST extraction, language-specific subtyping rules) are encapsulated behind modular adapter contracts (`LanguageAdapter<TTypeIR, TPolicy>`).
> - Zero repository-specific heuristics, naming conventions, or framework checks. All analysis operates on isolated snapshot filesystems, canonical AST-independent Type IR, and SHA-256 content hashes.

> [!IMPORTANT]
> **Frozen Contract Preservation:**
> - `VerdictAuthority` is frozen and remains the sole authoritative verdict decider; Phase 4 is strictly an evidence producer.
> - Phase 3 `CrossVersionIdentityBundle.phaseOutcome: { verdict: 'UNKNOWN', reason: 'RELATION_ENGINE_NOT_IMPLEMENTED' }` is strictly preserved and unmodified.
> - All 17 freeze review findings and R4 Astra blockers (3: Call-site argument directionality; 5: Complete downstream return obligation proof; 10: Callable intersection declaration order preservation) are treated as frozen normative requirements.

---

## Architectural Separation (Language-Agnostic Core vs. Language Adapters)

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                           @sajimora/core (Language-Agnostic)                 │
│  - RelationKind, RelationStatus, LanguageContractIR<T>, SpecializedContract │
│  - ProofTree (TypeRelationResult, RulePremise, DischargedObligation)         │
│  - IncompatibilityWitness, RelationBlocker, Authority Gates                  │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
┌──────────────────────────────────────▼──────────────────────────────────────┐
│                    @sajimora/analysis/compatibility (Language-Agnostic Core) │
│  - GenericRelationEngine<TTypeIR, TPolicy>:                                 │
│      * 5-tuple state key cycle detection (source, target, rel, policy, var) │
│      * Guarded structural progress tracking (contractiveness)                │
│      * Coinductive hypothesis management & discharge                        │
│      * Deterministic work & depth budget accounting                         │
│      * LanguageSemanticRuleSet<TTypeIR, TPolicy> dispatch                   │
│      * Status aggregation algebra (Universal Conjunction vs Disjunction)    │
│      * Branch-local vs root fail-closed exception containment               │
│  - AuthorityIntegrationLayer (Language-neutral coverage reconciliation)     │
│      * ADDED_IN_CANDIDATE lifecycle filtering                               │
│      * Bidirectional historical coverage reconciliation                     │
│      * Proof tree validity verification                                     │
│  - Phase4EvidenceAssembler (Language-neutral bundle assembly)               │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ Pluggable Language Adapters
          ┌────────────────────────────┴────────────────────────────┐
          ▼                                                         ▼
┌─────────────────────────────────────┐   ┌───────────────────────────────────┐
│ languages/typescript/               │   │ Future: languages/python/, java/  │
│  - TypeScriptTypeIR                 │   │  - PythonTypeIR / JavaTypeIR      │
│  - TypeScriptTypeIRExtractor        │   │  - LanguageTypeIRExtractor        │
│  - TypeScriptSemanticRules (R0-R19) │   │  - LanguageSemanticRules          │
│  - TypeScriptUsageSpecializer       │   │  - LanguageUsageSpecializer       │
│  - TypeScriptVarianceComposer       │   │  (Zero changes to core engines)   │
└─────────────────────────────────────┘   └───────────────────────────────────┘
```

---

## Phase 4 Implementation Invariants & Frozen Polyglot Contracts

The following 13 contracts are formally frozen to eliminate ambiguity across implementations and future languages:

### 1. The `LanguageAdapter` Contract

The `GenericRelationEngine` and core pipelines communicate with language implementations exclusively through the `LanguageAdapter` contract. The generic core knows ZERO compiler types (`ts.Type`, `ts.TypeChecker`, etc.):

```typescript
export interface LanguageAdapter<TTypeIR, TPolicy, TSnapshot, TASTNode> {
  readonly languageId: string;
  readonly schemaVersion: string;

  // Type IR Extraction (snapshot-isolated)
  extractTypeIR(node: TASTNode, snapshot: TSnapshot, options?: ExtractionOptions): ExtractionResult<TTypeIR>;
  extractContract(declarationNode: TASTNode, snapshot: TSnapshot): LanguageContractIR<TTypeIR>;
  extractUsageContract(usageNode: TASTNode, snapshot: TSnapshot): SpecializedUsageContract<TTypeIR>;

  // Semantic Rules & Dispatch
  readonly semanticRules: LanguageSemanticRuleSet<TTypeIR, TPolicy>;

  // Specialization (preserves generic and per-argument evidence)
  specializeUsage(
    historicalUsage: SpecializedUsageContract<TTypeIR>,
    candidateDeclaration: LanguageContractIR<TTypeIR>,
    policy: TPolicy
  ): SpecializationResult<TTypeIR>;

  // Canonicalization & Hashing
  hashTypeIR(typeIR: TTypeIR): string;
  hashPolicy(policy: TPolicy): string;
}

export interface LanguageSemanticRuleSet<TTypeIR, TPolicy> {
  readonly rules: ReadonlyArray<LanguageSemanticRule<TTypeIR, TPolicy>>;
  selectRule(
    source: TTypeIR,
    target: TTypeIR,
    relation: RelationKind,
    policy: TPolicy
  ): LanguageSemanticRule<TTypeIR, TPolicy> | null;
}

export interface LanguageSemanticRule<TTypeIR, TPolicy> {
  readonly id: string;               // Unique rule ID (e.g. 'TS_R0_CANONICAL_EQUALITY')
  readonly name: string;
  readonly priority: number;         // Deterministic integer order (0, 1, 2, ...)
  matches(source: TTypeIR, target: TTypeIR, relation: RelationKind, policy: TPolicy): boolean;
  evaluate(
    source: TTypeIR,
    target: TTypeIR,
    relation: RelationKind,
    policy: TPolicy,
    driver: RelationEngineDriver<TTypeIR, TPolicy>
  ): RuleExecutionResult<TTypeIR>;
}

export interface RelationEngineDriver<TTypeIR, TPolicy> {
  evaluateSubRelation(
    source: TTypeIR,
    target: TTypeIR,
    relation: RelationKind,
    policy: TPolicy,
    context: RelationContext
  ): TypeRelationResult;
  consumeWorkBudget(units: number): void;
}
```

---

### 2. Canonical `LanguageContractIR` & `SpecializedUsageContract` Schemas

Language-neutral envelopes carrying declaration contracts and consumer expectations. All maps are canonically represented as sorted entry arrays `ReadonlyArray<[string, T]>` sorted by `[0]` in **locale-independent binary code unit order** (`binaryCompare`) to guarantee lossless JSON serialization and cross-platform determinism:

```typescript
export interface LanguageContractIR<TTypeIR> {
  readonly schemaVersion: 'SAJIMORA_LANGUAGE_CONTRACT_V1';
  readonly languageId: string;
  readonly symbolId: string;
  readonly qualifiedName: string;
  readonly declarationKind: 'FUNCTION' | 'METHOD' | 'CLASS' | 'INTERFACE' | 'VARIABLE' | 'TYPE_ALIAS' | 'ENUM' | 'MODULE';
  readonly contractType: TTypeIR;
  // Canonical entry array: [memberName, contract] sorted by memberName in binary order:
  readonly memberContracts?: ReadonlyArray<[string, LanguageContractIR<TTypeIR>]>;
  readonly contractHash: string;
}

export interface ArgumentSpecializationContext<TTypeIR> {
  readonly position: number;
  readonly type: TTypeIR;
  readonly isFreshLiteral: boolean;
  readonly argumentName?: string;
}

export interface GenericTypeArgumentContext<TTypeIR> {
  readonly position: number;
  readonly type: TTypeIR;
  readonly provenance: 'EXPLICIT' | 'INFERRED' | 'DEFAULT';
  readonly typeParameterName?: string;
}

export interface SpecializedUsageContract<TTypeIR> {
  readonly schemaVersion: 'SAJIMORA_USAGE_CONTRACT_V1';
  readonly languageId: string;
  readonly usageRole: UsageRole;
  readonly expectedType: TTypeIR;
  // Independent per-argument context:
  readonly arguments?: ReadonlyArray<ArgumentSpecializationContext<TTypeIR>>;
  // Explicit vs inferred generic type argument provenance:
  readonly genericTypeArguments?: ReadonlyArray<GenericTypeArgumentContext<TTypeIR>>;
  readonly isDiscardedReturn: boolean;
  // Specialization completeness indicator; if false, specializeUsage() MUST block:
  readonly hasCompleteSpecializationEvidence: boolean;
  readonly usageHash: string;
}
```

---

### 3. Cross-Language Canonicalization & Type IR Hashing Contract (No Circular Dependency & Locale-Independent)

To ensure 100% byte-identical determinism across runs, platforms, and languages:

$$\text{hash} = \text{SHA256}(\text{domain} + \texttt{"\0"} + \text{schemaVersion} + \texttt{"\0"} + \text{canonicalJson(canonicalNode)})$$

#### 3.1 Constants & Domain Separation
```typescript
export const HASH_SCHEMA_VERSION = 'V1';

export type CanonicalHashDomain =
  | 'TYPE_IR'
  | 'CONTRACT_IR'
  | 'USAGE_CONTRACT'
  | 'POLICY'
  | 'PROOF_NODE'
  | 'CYCLE_KEY';
```

#### 3.2 Canonical JSON Serializer & Locale-Independent Binary Ordering (`canonicalJson` & `binaryCompare`)
```typescript
export function binaryCompare(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

export function canonicalJson(value: unknown): string {
  if (value === null) return 'null';
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) throw new Error('Non-finite number in canonicalJson');
    return Object.is(value, -0) ? '0' : value.toString();
  }
  if (typeof value === 'string') return JSON.stringify(value);
  if (Array.isArray(value)) {
    return '[' + value.map(canonicalJson).join(',') + ']';
  }
  if (typeof value === 'object') {
    // Strictly Unicode code-point binary order (never localeCompare):
    const keys = Object.keys(value as object).sort(binaryCompare);
    const entries: string[] = [];
    for (const k of keys) {
      const v = (value as Record<string, unknown>)[k];
      if (v !== undefined) {
        entries.push(JSON.stringify(k) + ':' + canonicalJson(v));
      }
    }
    return '{' + entries.join(',') + '}';
  }
  throw new Error(`Unsupported value type in canonicalJson: ${typeof value}`);
}
```

#### 3.3 Acyclic Recursion & Instantiation Cycle Detection (Resolves Circular Dependency)
- Hashing a recursive type (e.g. `interface Node { next: Node }`) MUST NOT require the unfinished content hash of the target node.
- **Complete Instantiated State Key:** During AST extraction, cycles are detected via an ancestor lexical scope stack that tracks the declaration binding alongside the exact canonical hashes of all instantiated type arguments:
  ```typescript
  interface ExtractionScopeFrame {
    readonly symbolId: string;
    readonly scopeBindingId: string; // e.g. "decl:src/file.ts#Box"
    readonly instantiatedTypeArgumentHashes: ReadonlyArray<string>;
    readonly depth: number;
  }
  ```
- **Cycle Identification Criteria:**
  A type reference matches an ancestor frame at index `idx` if and only if:
  $$\text{targetBindingId} === \text{frame.scopeBindingId} \land \text{currentTargetArgumentHashes} == \text{frame.instantiatedTypeArgumentHashes}$$
  (element-by-element equality of canonical hashes).
- **Emitting Acyclic Backreference:**
  When both declaration and instantiated arguments match:
  - Compute relative de Bruijn depth: `ancestorDepth = (currentScopeStack.length - 1) - idx + 1`.
  - Emit an acyclic leaf:
    ```typescript
    {
      "ancestorDepth": ancestorDepth,
      "instantiatedTypeArgumentHashes": frame.instantiatedTypeArgumentHashes,
      "kind": "RECURSION_BACKREFERENCE",
      "scopeBindingId": frame.scopeBindingId
    }
    ```
  - Because this leaf is fully determined before computing any hashes, the parent recursive type constructor computes its SHA-256 hash in a single bottom-up post-order pass with zero circular dependencies.
- **Polymorphic / Non-Uniform Recursion:**
  - If `scopeBindingId` matches an ancestor, but `instantiatedTypeArgumentHashes` differ (e.g. `Box<string>` referencing `Box<number>` or `Tree<T>` referencing `Tree<T[]>`):
  - This is NOT a backreference cycle. Extraction MUST continue for the new instantiation.
  - To prevent unbounded expansion of non-convergent polymorphic recursion, extraction enforces `maxExtractionDepth = 50` and `maxNodesPerType = 5,000`.
  - If budgets are exceeded before convergence, extraction halts immediately and returns `status: 'UNDECIDABLE'` with blocker `TYPE_IR_BUDGET_EXCEEDED` and `unsupportedRelationshipPossible = true`, never emitting an unsound placeholder or false backreference.

#### 3.4 Canonical Node Encodings by Type IR Kind (Adapter-Owned Type IR)

> [!NOTE]
> In accordance with §19.1 adapter boundary and the core polyglot invariant, concrete Type IR structures (such as `TupleElementIR`, `TypeScriptTypeParameterIR`, `TypeScriptTypeIR`) are defined **exclusively within language adapters** (e.g., `@sajimora/analysis/languages/typescript/`). The core package `@sajimora/core` manipulates Type IR solely as the generic parameter `<TTypeIR>`. The encodings below define the canonical serialized JSON representations that language adapters must produce when computing SHA-256 node hashes and proof trees.

- **`PRIMITIVE`**: `{"kind":"PRIMITIVE","primitiveKind":"string"|"number"|...}`
- **`LITERAL`**: `{"kind":"LITERAL","literalKind":"string"|"number"|"boolean"|"bigint","value":"..."}`
- **`UNION`**: `{"kind":"UNION","members":[h1,h2,...]}` where `members` is sorted strictly in binary code unit order (`binaryCompare`).
- **`INTERSECTION`**:
  - Pure non-callable: `{"isCallable":false,"kind":"INTERSECTION","members":[h1,h2,...]}` where `members` is sorted in binary code unit order.
  - Callable / mixed: `{"isCallable":true,"kind":"INTERSECTION","members":[h1,h2,...]}` where `members` strictly preserves declaration ordinal order.
- **`OBJECT`**:
  `{"callSignatures":[...],"constructSignatures":[...],"indexSignatures":[...],"kind":"OBJECT","nominalOrigins":[...],"properties":[[p1,desc1],[p2,desc2],...]}`
  where `properties` is sorted strictly by property name in **locale-independent binary code unit order** (`binaryCompare(p1, p2)`, never `localeCompare`).
- **`ARRAY`**: `{"elementTypeHash":h,"isReadonly":boolean,"kind":"ARRAY"}`
- **`TUPLE`**:
  `{"elements":[{"cardinality":"REQUIRED"|"OPTIONAL"|"REST","elementHash":"...","label":"..."|null},...],"hasRest":boolean,"isReadonly":boolean,"kind":"TUPLE","minLength":number}`
  Preserves exact element cardinality (`REQUIRED`, `OPTIONAL`, `REST`), `minLength` (count of required elements), and rest element existence, guaranteeing that `[number]` (minLength: 1) and `[number?]` (minLength: 0) never collide under any compiler options.
- **`CALLABLE`**: `{"kind":"CALLABLE","signatures":[sig1,sig2,...]}` preserving declaration ordinal order.
- **`TYPE_PARAMETER`**:
  `{"binderIndex":number,"binderScopeId":"...","constraintHash":h|null,"defaultHash":h|null,"kind":"TYPE_PARAMETER","name":"T","variance":"IN"|"OUT"|"INOUT"|"UNSPECIFIED"}`
  Distinguishes generic binders by scoped binder identity (`binderScopeId`, e.g. `"decl:src/file.ts#Container#T"` vs `"decl:src/file.ts#Container.method#T"`) and parameter ordinal (`binderIndex`), preventing shadowing inner binders from colliding with outer binders.
- **`TYPE_REFERENCE`**:
  `{"kind":"TYPE_REFERENCE","targetDefinitionHash":"...","targetSymbolPath":"...","typeArgumentHashes":[h1,h2,...]}`
  Binds reference hashing and equality directly to the resolved snapshot-specific definition content (`targetDefinitionHash`). If `src/api.ts#Result` changes its definition from parent to candidate, the references produce distinct hashes and evaluate against the concrete definition change; symbol path equality alone never establishes semantic compatibility.
- **`UNSUPPORTED`**: `{"blockerId":"...","kind":"UNSUPPORTED","rawSyntaxSnippet":"..."}`

---

### 4. Candidate Declaration ↔ Historical Declaration Mapping Contract

Phase 4 consumes the frozen Phase 3 `CrossVersionIdentityBundle` without mutating it. The required interface consumed from Phase 3:

```typescript
export interface IdentityMappingPair {
  readonly parentSymbolId: string;
  readonly candidateSymbolId: string | null;
  readonly confidence: 'EXACT' | 'RENAMED' | 'STRUCTURAL_EQUIVALENT' | 'AMBIGUOUS';
  readonly parentDeclarationPath: string;
  readonly candidateDeclarationPath: string | null;
}
```

- If `candidateSymbolId` is `null` or candidate declaration AST cannot be located in the candidate snapshot:
  - Evaluation of the declaration contract fails immediately.
  - Phase 4 produces root status `UNDECIDABLE` with blocker `CANDIDATE_DECLARATION_MISSING`.
  - `AuthorityIntegrationLayer` sets `evidence.semanticScope.unsupportedRelationshipPossible = true` to halt authority fail-closed.
- If `confidence` is `'AMBIGUOUS'`:
  - Mapping cannot be resolved with certainty.
  - Phase 4 produces `UNDECIDABLE` with blocker `IDENTITY_UNCERTAIN` for all dependent consumers.

---

### 5. Historical Consumer Discovery Boundary & Lifecycle Filtering Contract

Phase 4 reconciles historical consumers across three distinct sets:
- $H_{\text{discovered}}$: Historical consumers discovered in the parent snapshot (from Phase 3 consumer discovery).
- $O_{\text{canonical}}$: The `UsageSite[]` array in authority's `CompleteProofEvidence.canonicalOccurrences`.
- $R_{\text{phase4}}$: The evaluated entries in `Phase4CompatibilityBundle.consumerResults`.

#### 5.1 Candidate-Added Consumer Filtering (Mandatory)
- **Lifecycle Invariant:** Consumers introduced newly in the candidate program (`ADDED_IN_CANDIDATE`, having a `candidateOccurrenceId` but no corresponding parent occurrence) did not exist historically.
- In `AuthorityIntegrationLayer` and `PipelineB`, all confirmed `ADDED_IN_CANDIDATE` consumers **MUST be explicitly filtered out** from the historical authority input prior to coverage reconciliation.
- Failing to filter candidate-added consumers would leave them with no historical Phase 4 evaluation result, triggering false `UNDECIDABLE` injection under §10.3.5 and corrupting historical preservation.

#### 5.2 Ambiguous Lifecycle Preservation
- Consumers whose lifecycle classification is `AMBIGUOUS_ACROSS_VERSIONS` (cannot be definitively classified as historical vs candidate-added) are **retained** in `canonicalOccurrences`.
- They receive `evaluationStatus = 'EVALUABLE'` with `identityResult = 'IDENTITY_UNCERTAIN'` and `status: 'UNDECIDABLE'`, ensuring authority safely halts at gate `IDENTITY` (`UNKNOWN`).

#### 5.3 Omitted Historical Consumer Protection
- If any historical consumer $h \in H_{\text{discovered}}$ exists in parent but is missing from $O_{\text{canonical}}$:
  1. Inject synthetic `UsageSite` for $h$ with `evaluationStatus = 'EVALUABLE'`, `identityResult = 'IDENTITY_UNCERTAIN'`, and `compatibilityResults.set(h.occurrenceId, { status: 'UNDECIDABLE', reason: 'OMITTED_HISTORICAL_CONSUMER', phase4Evidence: ... })`.
  2. Set `evidence.semanticScope.unsupportedRelationshipPossible = true`.

#### 5.4 Excluded-Site Identity Verification
- Any excluded re-exporter or removed binding with failed or ambiguous identity is converted to `evaluationStatus = 'EVALUABLE'` + `identityResult = 'IDENTITY_UNCERTAIN'` + `UNDECIDABLE` result, preventing `continue` bypass in `VerdictAuthority`.

---

### 6. Typed, Injective Policy Hashing Contract

```typescript
export interface RelationPolicy {
  readonly languageId: string;
  // Strictly typed entries [flagName, typeTag, value] sorted by flagName in binary order:
  readonly flags: ReadonlyArray<[string, 'boolean' | 'string' | 'number', boolean | string | number]>;
}
```

$$\text{policyHash} = \text{SHA256}(\texttt{"SAJIMORA\_POLICY\_V1"} + \texttt{"\0"} + \text{policy.languageId} + \texttt{"\0"} + \text{canonicalJson(sortedTypedFlags)})$$

Where `sortedTypedFlags` is sorted by `[0]` (flag name) in binary code unit order (`binaryCompare`). Because every entry contains an explicit type tag (`'boolean'`, `'string'`, `'number'`) and standard JSON serialization, the encoding is strictly **injective** (no delimiter collisions or boolean/string ambiguities).

---

### 7. Relation Rule Dispatch Precedence Protocol

1. `GenericRelationEngine` queries `adapter.semanticRules.selectRule(source, target, relation, policy)`.
2. The selector iterates rules in strictly ascending `priority` (0, 1, 2, ...).
3. The first rule whose `matches()` evaluates to `true` is selected.
4. If no rule matches, the engine invokes universal fallback rule R99 (`UNSUPPORTED_TYPE_RELATION`), which constructs a leaf node with `status: 'UNDECIDABLE'` and blocker `UNSUPPORTED_TYPE_RELATION`.
5. Rule execution is non-preemptive; once selected, a rule executes to completion or produces child sub-relations.

---

### 8. Relation-Status Aggregation Algebra

Explicit, frozen composition semantics for compound relations:

- **Universal Conjunction (AND / $\forall$, e.g., object required properties, parameter lists, target intersections):**
  1. If $\exists c \in \text{children}: c.\text{status} = \text{INCOMPATIBLE} \implies \text{INCOMPATIBLE}$ (first failing witness preserved).
  2. Else if $\exists c \in \text{children}: c.\text{status} = \text{UNDECIDABLE} \implies \text{UNDECIDABLE}$ (first blocker preserved).
  3. Else if $\forall c \in \text{children}: c.\text{status} = \text{COMPATIBLE} \implies \text{COMPATIBLE}$.
- **Existential Disjunction (OR / $\exists$, e.g., union target $S \to T_1 \mid T_2$):**
  1. If $\exists c \in \text{children}: c.\text{status} = \text{COMPATIBLE} \implies \text{COMPATIBLE}$ (first successful proof preserved).
  2. Else if $\exists c \in \text{children}: c.\text{status} = \text{UNDECIDABLE} \implies \text{UNDECIDABLE}$ (blocker preserved).
  3. Else if $\forall c \in \text{children}: c.\text{status} = \text{INCOMPATIBLE} \implies \text{INCOMPATIBLE}$ (all witnesses recorded).
- **Universal Source Union Distribution ($\forall S_i \in S$):**
  - Every constituent of $S$ must be assignable to target $T$. Evaluated under Universal Conjunction rules.

---

### 9. Proof-Tree Validity & Verification Contract

Before any compatibility result is accepted by `AuthorityIntegrationLayer` or projected to `VerdictAuthority`, the proof tree MUST be deterministically verified by `validateProofTree()`:

```typescript
export interface ProofTreeValidationResult {
  readonly isValid: boolean;
  readonly failureReason?: string;
}

export function validateProofTree(result: TypeRelationResult): ProofTreeValidationResult;
```

#### 9.1 Verification Rules by Relation Status
- **For `status === 'COMPATIBLE'`:**
  1. **Completeness:** The tree must be closed; there are zero unproven leaves or unresolved hypotheses.
  2. **Hypothesis Discharge:** Any coinductive cycle backreference node must have its `hypothesisDischarged === true` with a valid matching ancestor in its evaluation stack that provided guarded structural progress (`structuralGuardDepth >= 1`).
  3. **Aggregation Conformance:** Every internal node's status MUST match the Status Aggregation Algebra (§8) applied to its children.
  4. **Premise Satisfaction:** Rule premises recorded in `premises` must contain valid, proven child relation results.
  5. **Resource Integrity:** `workConsumed` and `depth` must not exceed the respective budgets.
- **For `status === 'INCOMPATIBLE'`:**
  1. At least one non-null `IncompatibilityWitness` must be present in the tree.
  2. The witness must specify a concrete property path or parameter index, the expected type IR, actual type IR, and failing rule ID.
- **For `status === 'UNDECIDABLE'`:**
  1. At least one non-null `RelationBlocker` must be present with a recognized `Phase4BlockerId`.
  2. The blocker must specify a normalized `detail` message and diagnostic code.

#### 9.2 Invalidation Demotion
If any result has `status === 'COMPATIBLE'` but fails proof-tree validation:
- It is **immediately downgraded** to `status: 'UNDECIDABLE'` with blocker `INVALID_PROOF_TREE`.
- It MUST NEVER be projected to `VerdictAuthority` as `COMPATIBLE`.

---

### 10. Fail-Closed Error Containment (Branch-Local vs Global Scope)

- **Branch-Local Error Boundary:**
  - All adapter extraction and rule execution calls are enclosed in `try / catch` boundaries.
  - If a sub-relation evaluation throws (e.g. compiler crash on branch $T_1$ of union target $T_1 \mid T_2$), the error is caught and translated to a local `UNDECIDABLE` child node with blocker `'COMPILER_API_FAILURE'`.
  - The parent existential relation aggregates this local child: if an alternative branch $T_2$ proves `COMPATIBLE`, the existential relation successfully proves `COMPATIBLE`. Local branch failures do not poison global scope.
- **Root-Level Fail-Closed Tripwire:**
  - If an unhandled failure occurs at the root consumer evaluation level (or if an omitted historical consumer is detected, or parent AST is unlocatable):
  - Result is `UNDECIDABLE`.
  - `AuthorityIntegrationLayer` sets `evidence.semanticScope.unsupportedRelationshipPossible = true`, guaranteeing `VerdictAuthority` halts fail-closed at gate `SEMANTIC_SCOPE` $\implies$ `UNKNOWN`.
- **Diagnostic Normalization (No Raw Stacks in Canonical Artifacts):**
  - Blocker `detail` fields MUST NOT contain raw stack traces or absolute temporary directory paths.
  - Diagnostics are normalized: error name, stable error code, and repository-relative source paths (`src/file.ts`).
  - Raw stacks are written strictly to ephemeral local debug logs (`debugTrace`), preserving byte-identical artifact determinism.

---

### 11. Proof Evidence ↔ Artifact Round-Trip & Determinism Contract

- In-memory `TypeRelationResult`, `IncompatibilityWitness`, and `RelationBlocker` structures map 1:1 to the `Phase4ArtifactExtension` Zod schema.
- All Map structures are serialized as entry arrays `Array<[string, T]>` sorted by `[0]` in binary code unit order (`binaryCompare`).
- Arrays are deterministically ordered in binary code unit order:
  - `evaluatedConsumers`: sorted by `consumerMappingId`
  - `witnesses`: sorted by `witnessId`
  - `blockerSummary`: sorted by `blockerId`
  - `proofTree.children`: sorted by `(relation, source.irContentHash, target.irContentHash)`
- Round-trip validation invariant:
  $$\text{Phase4ArtifactExtension.parse}(\text{JSON.parse}(\text{JSON.stringify}(\text{bundle}))) \equiv \text{bundle}$$
- Re-running on identical snapshot commits produces byte-identical artifact files.

---

### 12. Deterministic Resource Budget Accounting

- Each consumer proof starts with a fixed `workBudget = 500,000` units.
- Every rule selection consumes 1 unit; every structural child decomposition consumes 1 unit per child.
- Budget is monotonically consumed across all recursive sub-relation calls.
- If `workBudget <= 0`: engine halts immediately and returns `UNDECIDABLE` with blocker `WORK_BUDGET_EXCEEDED`.
- Recursion depth is tracked on the evaluation stack (`maxDepth = 100`). Exceeding depth yields `UNDECIDABLE` with blocker `DEPTH_BUDGET_EXCEEDED`.

---

### 13. Explicit Phase 4 Execution Mode (Zero Legacy Fallback)

- Phase 4 is an explicit, opt-in execution mode in the pipeline.
- When Phase 4 mode is active:
  - If dual programs or Phase 3 identity are unavailable, the evaluator MUST produce `UNDECIDABLE` with blocker `PHASE4_PREREQUISITES_UNAVAILABLE`.
  - Under NO circumstances may the engine fall back to legacy single-program assignability or produce status-only results without proof evidence.
  - Every `CompatibilityResult` placed into `compatibilityResults` for `VerdictAuthority` MUST contain valid `phase4Evidence`.

---

## Proposed Changes & Workstreams

### Workstream 1: Language-Neutral Core Types (`@sajimora/core`)

#### [NEW] [relation.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/types/relation.ts)
- Language-neutral core contracts: `RelationKind`, `RelationStatus`, `LanguageContractIR<TTypeIR>`, `SpecializedUsageContract<TTypeIR>`.
- Core specialization envelopes: `ArgumentSpecializationContext<TTypeIR>`, `GenericTypeArgumentContext<TTypeIR>`.
- Language-agnostic rule identifiers, adapter contracts (`LanguageAdapter`, `LanguageSemanticRuleSet`, `LanguageSemanticRule`, `RelationEngineDriver`), and `RelationPolicy`.
- Deterministic string utility: `binaryCompare(a: string, b: string): number`.
- *Polyglot Boundary Invariant:* Strictly language-neutral. Contains ZERO language-specific Type IR definitions (`TupleElementIR`, `TypeScriptTypeParameterIR`, etc. are defined exclusively inside language adapters).

#### [NEW] [witness.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/types/witness.ts)
- `IncompatibilityWitness`, `RelationBlocker`, `Phase4BlockerId`.

#### [NEW] [proofTree.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/types/proofTree.ts)
- `TypeRelationResult`, `RulePremise`, `DischargedObligation`.
- `CompatibilityProofEvidence`, `IncompatibleEvidence`, `UndecidableEvidence`.
- Export `validateProofTree()`.

#### [MODIFY] [compatibility.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/types/compatibility.ts)
- Extend `CompatibilityResult` with mandatory `phase4Evidence` in Phase 4 mode.

#### [MODIFY] [index.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/index.ts)
- Re-export all new types and proof-tree validation utilities.

---

### Workstream 2: Generic Relation Engine & Proof Infrastructure (`@sajimora/analysis`)

#### [NEW] [GenericRelationEngine.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/compatibility/GenericRelationEngine.ts)
- Language-agnostic proof search driver parameterized over `<TTypeIR, TPolicy>`.
- 5-tuple cycle detection (`sourceHash`, `targetHash`, `relation`, `policyHash`, `variance`), guarded progress (`structuralGuardDepth >= 1`), coinductive hypothesis discharge.
- Work budget counter (`500,000` units) and depth limiter (`100`).
- Status aggregation algebra (universal conjunction vs existential disjunction).
- Branch-local try/catch error boundary; diagnostic normalization.

#### [NEW] [ProofTreeBuilder.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/compatibility/ProofTreeBuilder.ts)
- Language-agnostic proof tree constructor.
- Validates rule premises, discharged obligations, and completeness before emission.

#### [NEW] [WitnessGenerator.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/compatibility/WitnessGenerator.ts)
- Language-agnostic witness generator.

---

### Workstream 3: TypeScript Language Adapter — Type IR & Extraction (`@sajimora/analysis/languages/typescript`)

#### [NEW] [TypeScriptTypeIR.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/ir/TypeScriptTypeIR.ts)
- Discriminator union for TypeScript Type IR (`TypeScriptTypeIR`).
- Adapter-internal semantic IR types: `TupleElementCardinality` (`'REQUIRED' | 'OPTIONAL' | 'REST'`), `TupleElementIR`, `TypeScriptTypeParameterIR` (with `binderScopeId` and `binderIndex`).
- De Bruijn recursion backreference format (`ancestorDepth`) with full instantiated type argument hashes (`instantiatedTypeArgumentHashes`).
- Bounded polymorphic recursion handling.
- Deterministic `TupleElementIR` with cardinality (`REQUIRED`, `OPTIONAL`, `REST`), `minLength`, and `hasRest`.
- Scoped `TypeScriptTypeParameterIR` with `binderScopeId` and `binderIndex`.
- Definition-anchored `TYPE_REFERENCE` with `targetDefinitionHash` and `targetSymbolPath`.

#### [NEW] [TypeScriptTypeIRExtractor.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/ir/TypeScriptTypeIRExtractor.ts)
- Snapshot-isolated extraction from `ts.TypeChecker`.
- SHA-256 canonical hashing with domain separation, `canonicalJson`, and locale-independent binary sorting (`binaryCompare`).
- Complete instantiated extraction state key in `ExtractionScopeFrame` (`instantiatedTypeArgumentHashes`).
- Target definition content hashing for `TYPE_REFERENCE` to prevent path-based false compatibility.
- Bounded polymorphic recursion (`maxExtractionDepth = 50`, `maxNodesPerType = 5,000`).
- **R4 Blocker 10:** Preserves declaration ordinal for callable/mixed intersections.
- **R4 Blocker 9:** Deterministic fresh literal extraction per argument.

---

### Workstream 4: TypeScript Semantic Rules & Specialization (`@sajimora/analysis/languages/typescript`)

#### [NEW] [TypeScriptVarianceComposer.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/compatibility/TypeScriptVarianceComposer.ts)
- **R4 Blocker 3:** Strictly unidirectional call-site argument evaluation; method bivariance prohibited from reversing argument check.

#### [NEW] [TypeScriptSemanticRules.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/compatibility/TypeScriptSemanticRules.ts)
- Implements `LanguageSemanticRuleSet<TypeScriptTypeIR, TypeScriptPolicy>`.
- **R4 Blocker 4:** R0 excludes `any`; R3 strictly `UNDECIDABLE` for any `any` dependency.
- Rules R0–R19 and R99.
- Tuple subtyping enforcing cardinality (`REQUIRED`, `OPTIONAL`, `REST`) and `minLength`.
- Type parameter alpha-equivalence respecting `binderScopeId` and `binderIndex`.
- `TYPE_REFERENCE` relation evaluation unfolding definition content via `targetDefinitionHash`, never relying on path equality.

#### [NEW] [OverloadResolver.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/specialization/OverloadResolver.ts)
- Resolves candidate-selected overload per §6.6.

#### [NEW] [GenericSpecializer.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/specialization/GenericSpecializer.ts)
- Preserves explicit generic type arguments; recomputes candidate inference per §6.7.

#### [NEW] [TypeScriptUsageSpecializer.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/specialization/TypeScriptUsageSpecializer.ts)
- Consumer usage specialization across dual programs.
- **R4 Blocker 5:** Downstream return obligation verification; inferred bindings require `IDENTICAL_TO` or proven covariant read-only uses; otherwise `UNDECIDABLE`.
- Blocks specialization if historical generic/argument evidence is incomplete (`HISTORICAL_USAGE_SPECIALIZATION_INCOMPLETE`).

#### [NEW] [TypeScriptLanguageAdapter.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/TypeScriptLanguageAdapter.ts)
- Bundles the above into `LanguageAdapter<TypeScriptTypeIR, TypeScriptPolicy, TypeScriptSnapshot, ts.Node>`.

---

### Workstream 5: Language-Agnostic Authority Integration & Pipeline Orchestration (`@sajimora/analysis`)

#### [NEW] [AuthorityIntegrationLayer.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/compatibility/AuthorityIntegrationLayer.ts)
- Language-neutral.
- **Added Consumer Filtering:** Explicitly filters out Phase 3 confirmed `ADDED_IN_CANDIDATE` consumers from historical preservation authority input before coverage reconciliation. Retains `AMBIGUOUS_ACROSS_VERSIONS` as `EVALUABLE` + `IDENTITY_UNCERTAIN`.
- **R4 Blocker 14:** Bidirectional coverage reconciliation; synthetic usage site injection and `unsupportedRelationshipPossible = true` for omitted historical obligations; prevents skipping uncertain excluded sites.
- **Mandatory Proof Tree Validation:** Converts any `COMPATIBLE` result missing valid proof evidence to `UNDECIDABLE` with `INVALID_PROOF_TREE`.

#### [NEW] [Phase4EvidenceAssembler.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/compatibility/Phase4EvidenceAssembler.ts)
- Assembles `Phase4CompatibilityBundle`.

#### [MODIFY] [TypeScriptCompatibility.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/compatibility/TypeScriptCompatibility.ts)
- In Phase 4 mode, missing dual programs or Phase 3 identity produces `UNDECIDABLE` with `PHASE4_PREREQUISITES_UNAVAILABLE` (legacy fallback is strictly prohibited).

#### [MODIFY] [PipelineB.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/pipelines/PipelineB.ts)
- Passes complete compatibility results and coverage checks into `VerdictAuthority`.

---

### Workstream 6: Canonical Artifact Schema & Serialization (`scripts/sajimora/`)

#### [MODIFY] [artifact.ts](file:///e:/sajimora-v32/scripts/sajimora/artifact.ts)
- Add `Phase4ArtifactExtension` Zod schema (§11.1).
- Canonical sorted entry array serialization for all maps using locale-independent binary ordering (`binaryCompare`).
- Enforce normalization in serialization (§16.2).

---

### Workstream 7: Comprehensive Test Suite & Adversarial Matrix

#### [NEW] [packages/analysis/tests/sajimora/Phase4TestMatrix.test.ts](file:///e:/sajimora-v32/packages/analysis/tests/sajimora/Phase4TestMatrix.test.ts)
- All 48 required test cases from §13.2.
- Adversarial fixtures FP1–FP9 and FN1–FN5.

#### [NEW] [scripts/sajimora/phase4.test.ts](file:///e:/sajimora-v32/scripts/sajimora/phase4.test.ts)
- Dual-program end-to-end integration test with real Git snapshots.
- Verifies deterministic byte-identical artifacts across dual runs.

#### [MODIFY] [package.json](file:///e:/sajimora-v32/package.json)
- Add `"test:phase4"` script and include in root test suite.

---

## Verification Plan

### Automated Tests
1. `npm run test:core`: Verify Phase 0 `VerdictAuthority` and core gate goldens remain 100% untouched and passing.
2. `npm run test:analysis`: Verify existing P0 audit, adversarial matrix, multiproject, and blockers tests pass with 0 regressions.
3. `npm run test:phase1`, `test:phase2`, `test:phase3`: Verify all previous phase test suites pass with 0 regressions.
4. `npm run test:phase4`: Run the new Phase 4 test suite (48 cases, FP1-FP9, FN1-FN5, determinism, coverage reconciliation).
5. `npm test`: Run full repository regression suite.
6. Determinism verification: Run Phase 4 analysis twice on sample git commits and assert byte-identical artifact output.
7. Git diff check: `git diff --check` to ensure no whitespace, formatting, or merge artifacts.

### Manual Verification
- Verify that `CrossVersionIdentityBundle.phaseOutcome` is unmodified.
- Verify that `VerdictAuthority` is never bypassed.
- Verify that `GenericRelationEngine` has zero TypeScript compiler imports or language-specific constructs.
- Verify that adding a new language in the future only requires implementing `LanguageAdapter` without touching `GenericRelationEngine`, `AuthorityIntegrationLayer`, or core proof tree models.
