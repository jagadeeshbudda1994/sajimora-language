# SAJIMORA V33 — PHASE 4: SEMANTIC COMPATIBILITY & PROOF

**Document status:** STANDALONE IMPLEMENTATION-GRADE SPECIFICATION  
**Revision:** R4 — addresses Astra blockers 3 (§6.4.9 call-site argument directionality), 5 (§6.5.4 downstream return obligation), and 10 (§16.2 callable intersection normalization)  
**Intended production baseline:** V33.0  
**Frozen prerequisites:** Phase 0 (Authority), Phase 1 (Git Snapshots), Phase 2 (Dual Programs), Phase 3 (Cross-Version Identity)  
**Primary specification authority:** `SAJIMORA_NEXT_PHASES_ENGINEERING_SPEC.md` §9  
**Frozen verdict algebra:** `SAJIMORA_V32_9_SPECIFICATION.md` §1  
**Last updated:** 2026-09-13

---

## 1. Phase 4 Objective

### 1.1 Problem Statement

Phase 4 is the first Sajimora phase permitted to evaluate **semantic compatibility** between a changed declaration and its historically existing consumers.

Phases 0–3 establish:

- **Phase 0:** `VerdictAuthority` as the sole authoritative verdict decider (fail-closed).
- **Phase 1:** Deterministic isolated parent/candidate Git snapshots.
- **Phase 2:** Independent parent and candidate `ts.Program` instances with no cross-snapshot leakage.
- **Phase 3:** Cross-version target declaration mapping, consumer discovery, consumer lifecycle classification, canonical identity evidence, and ambiguity/unresolved blockers.

Phase 4 consumes all Phase 3 evidence and answers:

> Given a changed declaration D, a historically existing consumer C, the parent `ts.Program` P_parent, the candidate `ts.Program` P_candidate, and verified Phase 3 identity evidence, is C still semantically compatible with D in the candidate?

### 1.2 Phase 4 Output

For every evaluable historical consumer, Phase 4 emits exactly one of:

| Status | Meaning |
|--------|---------|
| `COMPATIBLE` | Positive proof that the consumer's historical typed relationship remains valid against the candidate declaration |
| `INCOMPATIBLE` | Proof that a specific semantic relation fails, with a concrete witness |
| `UNDECIDABLE` | Explicit identification of why compatibility cannot be proven or disproven |

### 1.3 Architectural Position

```text
Phase 2 (dual programs)
  → Phase 3 (identity evidence)
    → Phase 4 (compatibility evidence)   ← THIS SPECIFICATION
      → VerdictAuthority (authoritative verdict)
        → Canonical artifact
```

Phase 4 is an **evidence producer**. It does not emit verdicts. `VerdictAuthority` remains the sole authoritative verdict decider.

### 1.4 Existing Architecture Gap

The current `TypeScriptCompatibility` evaluator ([TypeScriptCompatibility.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/compatibility/TypeScriptCompatibility.ts)) is a conservative primitive-only evaluator. It supports:

- Exact primitive matching (R4–R9)
- `any`/`unknown` fast paths (R1–R3)
- Literal-to-primitive subtyping (R10–R12)
- Primitive mismatch incompatibility (R13)
- Arity checking for `CALL_SITE` usage role

Everything else returns `UNDECIDABLE`. Phase 4 replaces this with a complete Type IR–based relation engine that can prove compatibility for unions, intersections, objects, functions, generics, overloads, and all supported TypeScript constructs.

### 1.5 Critical Gap: Single-Program Evaluation

The current `TypeScriptCompatibility` evaluates consumers against only the **candidate** program's `TypeChecker`. Phase 4 MUST evaluate consumers against **both** the parent and candidate programs to:

1. Extract the consumer's **historical expectation** from the parent program.
2. Extract the **candidate declaration contract** from the candidate program.
3. Prove that the candidate contract satisfies the historical expectation.

This dual-program evaluation is the core innovation of Phase 4.

### 1.6 Central Preservation Proposition (R2)

> **Historical preservation** asks whether the historical consumer's typed expectations — as they existed in the parent snapshot — remain satisfied by the candidate declaration's contract. A repaired consumer in the candidate does not discharge this obligation. The question is always "does the historical use survive?", never "does the candidate compile?".

---

## 2. Explicit Non-Goals

Phase 4 MUST NOT:

1. **Build a new identity engine.** Phase 3 identity evidence is consumed, not rebuilt.
2. **Introduce repository-specific heuristics.** No rules conditioned on repository name, package name, framework, or known symbol spelling.
3. **Make probabilistic compatibility decisions.** No similarity thresholds, confidence scores, or heuristic compatibility claims.
4. **Silently convert uncertainty into compatibility.** `UNDECIDABLE` is never reduced to `COMPATIBLE` without new deterministic proof.
5. **Bypass `VerdictAuthority`.** Phase 4 emits evidence; it does not emit verdicts.
6. **Mutate the working tree.** All analysis operates on Phase 2 isolated snapshots.
7. **Present unsupported TypeScript semantics as proven.** Constructs outside the supported set emit `UNDECIDABLE` with a named blocker.
8. **Execute repository code.** No `eval`, `require`, or dynamic import during analysis.
9. **Duplicate Phase 3 discovery or identity logic.** Consumer enumeration and lifecycle classification are Phase 3 outputs.
10. **Assume `isAssignableTo()` alone constitutes proof.** Compiler assignability checks are inputs to the proof tree, not standalone verdicts.
11. **Treat "no detected problem" as `COMPATIBLE`.** Positive compatibility requires an explicit matching rule.
12. **Compare TypeScript compiler objects or internal symbol IDs across snapshots.** All cross-snapshot comparison uses canonical Type IR.
13. **Treat candidate-added consumers as historical consumers.** Only `STABLE_UNCHANGED` and `STABLE_CHANGED_SAME_COMMIT` lifecycle consumers participate in backward-preservation quantification.
14. **Substitute candidate correctness for historical preservation (R2).** A consumer that was repaired in the candidate to work with a changed declaration does NOT prove that the historical use was compatible. Candidate-only evaluation never discharges the historical obligation.
15. **Treat `any`-dependent proofs as complete preservation evidence (R2).** `any` bypasses the type system; a proof relying on `any` is not a preservation proof.
16. **Assume unchanged consumer syntax implies unchanged consumer types (R2).** A consumer's type may change when other declarations it depends on change, even if its own source code is identical.

---

## 3. Input Contract

### 3.1 From Phase 2: Dual Programs

Phase 4 consumes from Phase 2:

| Input | Source Type | Description |
|-------|-----------|-------------|
| Parent `ts.Program` | `TypeScriptProgramBuildResult` | Independently constructed parent compiler world |
| Candidate `ts.Program` | `TypeScriptProgramBuildResult` | Independently constructed candidate compiler world |
| Parent `TypeChecker` | `ts.TypeChecker` | Type checker from parent program |
| Candidate `TypeChecker` | `ts.TypeChecker` | Type checker from candidate program |
| `DualAnalysisUniverse` | `DualAnalysisUniverse` | Both snapshot universes and configuration relation |
| `ConfigurationRelation` | `ConfigurationRelation` | Configuration differences between parent and candidate |

**Invariant:** Parent and candidate programs are fully isolated. No source file, compiler host, or type checker crosses snapshot boundaries.

### 3.2 From Phase 3: Identity Evidence

| Input | Source Type | Description |
|-------|-----------|-------------|
| Target mappings | `CrossVersionSymbolMapping[]` | Maps parent declarations to candidate declarations |
| Consumer mappings | `CrossVersionConsumerMapping[]` | Maps parent consumer occurrences to candidate consumer occurrences |
| Consumer lifecycle | `ConsumerLifecycle` | Per-consumer lifecycle classification |
| Identity status | `CrossVersionIdentityBundle.status` | `COMPLETE` or `INCOMPLETE` |
| Identity blockers | `string[]` | Named blockers preventing complete identity |
| Phase outcome | `{ verdict: 'UNKNOWN', reason: 'RELATION_ENGINE_NOT_IMPLEMENTED' }` | Current Phase 3 terminal state; Phase 4 attaches its outcome **separately** (see §10.5) |

### 3.3 Lifecycle Participation Policy (R2-corrected)

Phase 4 evaluates compatibility only for consumers whose lifecycle permits backward-compatibility analysis. **The historical preservation obligation is always evaluated against the parent snapshot's consumer expectations, regardless of whether the consumer was modified in the candidate.**

| Lifecycle | Phase 4 Action | Rationale |
|-----------|---------------|-----------|
| `STABLE_UNCHANGED` | **EVALUATE (historical preservation)** — extract consumer expectations from parent program; compare against candidate declaration contract | Core backward-compatibility consumer |
| `STABLE_CHANGED_SAME_COMMIT` | **EVALUATE (historical preservation)** — extract consumer expectations from parent program; compare against candidate declaration contract. **Additionally** record candidate-world evidence as informational co-evolution context, but the candidate result does NOT discharge the historical obligation (see §7.3) | Co-evolving consumer: historical obligation is independent of repair |
| `ADDED_IN_CANDIDATE` | **EXCLUDE** from backward-preservation quantification | Not a historical consumer |
| `REMOVED_IN_CANDIDATE` | **EXCLUDE** — report removal; do not claim compatibility | Consumer no longer exists |
| `BINDING_REMOVED_IN_CANDIDATE` | **EXCLUDE** — apply frozen exclusion rules | Binding no longer resolves |
| `AMBIGUOUS_ACROSS_VERSIONS` | **BLOCK `PRESERVED`** — emit `UNDECIDABLE` with `CONSUMER_IDENTITY_AMBIGUOUS` blocker | Cannot determine which consumer this is |

> [!IMPORTANT]
> **Correction from R1:** The previous spec evaluated `STABLE_CHANGED_SAME_COMMIT` consumers using only candidate-world types. This is unsound: `f(number)` changed to `f(string)` with a repaired consumer `f("1")` would appear COMPATIBLE in the candidate world while the historical obligation `f(1) → f(string)` is INCOMPATIBLE. Phase 4 R2 always evaluates the **historical** preservation question first. If the parent consumer expectations cannot be reconstructed (e.g., the consumer's AST node no longer exists in the parent), the result is `UNDECIDABLE` with `HISTORICAL_EXPECTATION_UNRECOVERABLE`.

### 3.4 Precondition Gates

Before Phase 4 evaluates any consumer, the following preconditions MUST hold:

1. **Phase 3 identity is complete** (`bundle.status === 'COMPLETE'`) OR Phase 4 emits `UNDECIDABLE` for all consumers affected by incomplete identity.
2. **Target mapping status** is `SAME_DECLARATION`, `MOVED_DECLARATION`, or `RENAMED_DECLARATION`. `AMBIGUOUS` or `UNRESOLVED` target mappings block all consumers of that target.
3. **Configuration relation** is `EQUIVALENT` or `CHANGED_SUPPORTED`. `CHANGED_UNSUPPORTED` configuration changes emit `UNDECIDABLE` with `CONFIGURATION_CHANGE_UNSUPPORTED` blocker for all affected consumers.
4. **Both programs built successfully** (`parentStatus === 'BUILT'` and `candidateStatus === 'BUILT'`). `PARTIAL` or `FAILED` programs block `PRESERVED`.

### 3.5 Existing Authority State

Phase 4 does NOT read or modify `VerdictAuthority` state. It produces evidence that `VerdictAuthority` later consumes. The authority gates defined in [VerdictAuthority.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/authority/VerdictAuthority.ts) remain unchanged:

1. `VIOLATED_CHECK` — any evaluable `INCOMPATIBLE` → `VIOLATED`
2. `UNIVERSE_DISCOVERY` — incomplete discovery → `UNKNOWN`
3. `UNIVERSE_PARSE` — parse failures → `UNKNOWN`
4. `CLOSURE_COMPLETENESS` — incomplete closures → `UNKNOWN`
5. `SEMANTIC_SCOPE` — unsupported scope → `UNKNOWN`
6. `IDENTITY` — uncertain identity → `UNKNOWN`
7. `COMPATIBILITY` — any `UNDECIDABLE` or missing result → `UNKNOWN`
8. `PRESERVED_CHECK` — all evaluable compatible → `PRESERVED`

---

## 4. Semantic Compatibility Model

### 4.1 Definition: `COMPATIBLE`

A consumer C is `COMPATIBLE` with the candidate declaration D_candidate **if and only if**:

1. The consumer's usage site has been successfully specialized (§5) to extract the consumer's **historical** typed expectations from the **parent** snapshot.
2. The candidate declaration contract has been extracted from the **candidate** snapshot.
3. For every semantic relation required by the consumer's usage role (§5.2), the Phase 4 relation engine has produced a positive proof node.
4. The proof tree is rooted in a `COMPATIBLE` node with no `UNDECIDABLE` or `INCOMPATIBLE` children.
5. All Type IR nodes in the proof tree are fully resolved — no `UnsupportedTypeIR` leaves exist anywhere in the proof tree. Structural identity of two `UnsupportedTypeIR` nodes does NOT establish compatibility (see §6.3 R0).
6. No `ANY_DEPENDENCY` marker exists anywhere in the proof tree. Any proof node encountering `any` yields `UNDECIDABLE` (see §6.8.1). R0 explicitly excludes `any` from canonical equality.

**Required evidence for `COMPATIBLE`:**

```typescript
interface CompatibleEvidence {
  status: 'COMPATIBLE';
  consumerMappingId: string;           // Phase 3 consumer mapping ID
  parentOccurrenceId: string;          // Phase 3 parent occurrence ID
  candidateOccurrenceId?: string;      // Phase 3 candidate occurrence ID (if mapped)
  targetMappingId: string;             // Phase 3 target mapping ID
  usageRole: UsageRole;                // Specialized usage role
  specialization: SpecializedUsageContract<TypeScriptUsagePayload>;
  proofTree: TypeRelationResult;       // Complete proof tree with all children COMPATIBLE
  parentContractIR: LanguageContractIR<TypeScriptTypeIR>;   // Declaration contract from parent
  candidateContractIR: LanguageContractIR<TypeScriptTypeIR>; // Declaration contract from candidate
}
```

**"Nothing failed" is NOT a compatibility proof.** A `COMPATIBLE` result requires that every required relation was positively proven by a named rule.

### 4.2 Definition: `INCOMPATIBLE`

A consumer C is `INCOMPATIBLE` with the candidate declaration D_candidate **if and only if**:

1. The consumer's usage site has been successfully specialized.
2. At least one semantic relation required by the consumer's usage role has been proven to fail.
3. The failing relation is identified by a concrete witness (§8).

**Required evidence for `INCOMPATIBLE`:**

```typescript
interface IncompatibleEvidence {
  status: 'INCOMPATIBLE';
  consumerMappingId: string;
  parentOccurrenceId: string;
  candidateOccurrenceId?: string;
  targetMappingId: string;
  usageRole: UsageRole;
  specialization: SpecializedUsageContract<TypeScriptUsagePayload>;
  proofTree: TypeRelationResult;       // Proof tree with at least one INCOMPATIBLE leaf
  witness: IncompatibilityWitness;     // Deterministic witness (§8)
  parentContractIR: LanguageContractIR<TypeScriptTypeIR>;
  candidateContractIR: LanguageContractIR<TypeScriptTypeIR>;
}
```

### 4.3 Definition: `UNDECIDABLE`

A consumer C is `UNDECIDABLE` **if and only if**:

1. Compatibility cannot be positively proven (no complete `COMPATIBLE` proof tree), AND
2. Incompatibility cannot be proven (no concrete witness), AND
3. At least one named blocker explains why the relation cannot be decided.

Alternatively, `UNDECIDABLE` is returned immediately when a precondition gate (§3.4) fails.

**Required evidence for `UNDECIDABLE`:**

```typescript
interface UndecidableEvidence {
  status: 'UNDECIDABLE';
  consumerMappingId: string;
  parentOccurrenceId: string;
  candidateOccurrenceId?: string;
  targetMappingId: string;
  usageRole: UsageRole;
  specialization?: SpecializedUsageContract<TypeScriptUsagePayload>;  // May be absent if specialization itself failed
  partialProofTree?: TypeRelationResult;  // Partial proof tree showing where undecidability occurs
  blockers: RelationBlocker[];            // At least one named blocker (§9)
  parentContractIR?: LanguageContractIR<TypeScriptTypeIR>;
  candidateContractIR?: LanguageContractIR<TypeScriptTypeIR>;
}
```

### 4.4 Propagation to VerdictAuthority

Phase 4 evidence propagates to `VerdictAuthority` through the existing `CompleteProofEvidence.compatibilityResults` map:

| Phase 4 Status | Authority Gate | Verdict Effect |
|----------------|---------------|----------------|
| `COMPATIBLE` (all evaluable) | `PRESERVED_CHECK` | Permits `PRESERVED` (all other gates must also pass) |
| `INCOMPATIBLE` (any evaluable) | `VIOLATED_CHECK` | Produces `VIOLATED` |
| `UNDECIDABLE` (any evaluable) | `COMPATIBILITY` | Produces `UNKNOWN` (blocks `PRESERVED`) |
| Missing result (any evaluable) | `COMPATIBILITY` | Treated as `UNDECIDABLE` → `UNKNOWN` |

The existing `CompatibilityResult` type from [compatibility.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/types/compatibility.ts) MUST be extended to carry Phase 4's richer evidence while remaining backward-compatible with the existing `VerdictAuthority.evaluateProof()` signature.

---

## 5. Consumer Specialization

### 5.1 Overview

Consumer specialization reconstructs a historical consumer's typed relationship with the target declaration. This is the bridge between Phase 3's syntactic consumer discovery and Phase 4's semantic compatibility evaluation.

For each evaluable consumer mapping from Phase 3, specialization:

1. Locates the consumer's AST node in the **parent** snapshot program using Phase 3's source span.
2. Extracts the consumer's **historical** typed expectations using the **parent** `TypeChecker`.
3. Extracts the target declaration's contract using the **candidate** `TypeChecker`.
4. Packages both as canonical `TypeScriptTypeIR` values for the relation engine.

> [!IMPORTANT]
> **Correction from R1 (Finding 5):** Consumer expectations are ALWAYS extracted from the parent program, including for `STABLE_UNCHANGED` consumers. The assumption that "unchanged consumer syntax means parent types still apply" is FALSE: a consumer's type may change when other declarations it depends on change, even if the consumer's own source code is identical. Phase 4 extracts types from the parent `TypeChecker` where the consumer's historical type environment is accurately reflected.

### 5.2 Usage Role Specialization

#### 5.2.1 Call Expressions (`CALL_SITE`)

**Semantic question:** Does the consumer's historical argument tuple remain assignable to the candidate declaration's parameter tuple? Does the candidate return type satisfy the consumer's historical contextual requirement?

**Specialization steps:**

1. **Locate the call AST node** in the parent snapshot using Phase 3's source span.
2. **In the parent program:**
   a. Resolve the selected overload using `checker.getResolvedSignature()`.
   b. Extract actual argument types at the call expression: `checker.getTypeAtLocation(arg_i)`.
   c. Extract the instantiated parameter types after generic substitution.
   d. Extract the instantiated return type.
   e. Extract the **full return-value obligation** (see §5.2.1.1).
   f. Record generic bindings (explicit arguments and inferred bindings).
3. **In the candidate program:**
   a. Resolve the candidate target declaration.
   b. Extract the candidate declaration's call signatures.
   c. Determine the candidate-selected overload for the consumer's historical arguments (§6.6).
   d. Recompute candidate-world generic inference under the consumer's actual argument types (§6.7.4).
   e. Extract the candidate's instantiated parameter types and return type.
4. **Emit `SpecializedUsageContract`** with both parent and candidate evidence.

**Relations to check:**
```text
∀ i ∈ [0, max(argCount, candidateRequiredParamCount)):
  historicalArgType_i  ASSIGNABLE_TO  candidateParamType_i    (PARAMETER_ACCEPTS_ARGUMENT)
candidateReturn  ASSIGNABLE_TO  historicalReturnRequirement    (RETURN_SATISFIES_CONTEXT)
```

##### 5.2.1.1 Return-Value Obligation (R3-corrected)

> [!IMPORTANT]
> **Correction from R2 (Finding 5):** The R2 spec stated that covariant return narrowing (`candidateReturn ASSIGNABLE_TO parentReturn`) is a "sufficient condition regardless of downstream uses." This is UNSOUND. If a call result is bound to an inferred variable (`const result = f()`), narrowing the return type from `{ x: string | number }` to `{ x: string }` causes `result` to be typed as `{ x: string }` in the candidate. If downstream consumer code mutates `result.x = 1`, the consumer fails at compile time because `x` no longer accepts `number`. In TypeScript, object properties are mutable by default, imposing contravariant write obligations.
>
> Phase 4 MUST determine the return-value obligation as follows:

1. **Result discarded (statement-level call, void context):** Return obligation is vacuously satisfied (`COMPATIBLE`). Phase 4 MUST verify that the result is strictly discarded — not stored in a variable, not passed as an argument, not returned, and not accessed.
2. **Result consumed by an explicit type annotation or explicit contextual type:**
   - E.g., `const result: ExpectedType = f()` or `takeExpected(f())`.
   - The contextual type / annotation type `ExpectedType` from the parent program is the return obligation.
   - Proof required: `candidateReturn ASSIGNABLE_TO ExpectedType`. Downstream uses are typed against `ExpectedType`, so candidate return narrowing within `ExpectedType` is safe.
3. **Result assigned to an inferred binding (`const result = f()`) with downstream uses:**
   - **Case 3a — Exact Identity:** If `candidateReturn` is `IDENTICAL_TO` `parentReturn` (via R0, excluding `any`), return compatibility is proven `COMPATIBLE`. The downstream type environment is unchanged.
   - **Case 3b — Narrowing with Downstream Uses:** If `candidateReturn` is a proper subtype of `parentReturn` (or differs structurally):
     Because inferred bindings propagate the new type to downstream statements, downstream property writes (`result.prop = val`), method invocations, or invariant usages can be invalidated.
     Phase 4 MUST NOT treat covariant narrowing as unconditionally safe.
     Phase 4 MUST emit `UNDECIDABLE` with `RETURN_OBLIGATION_REQUIRES_DOWNSTREAM_ANALYSIS` unless Phase 4 can deterministically prove that ALL downstream uses of `result` in the consumer are strictly covariant read-only operations on deeply immutable types.
4. **Cannot determine return obligation:** → `UNDECIDABLE` with `RETURN_OBLIGATION_UNDETERMINED`.

#### 5.2.2 Constructor Calls (`CONSTRUCTOR_REFERENCE`)

Apply call expression rules (§5.2.1) to the construct signature. Additionally verify that the resulting instance type satisfies the consumer's contextual type requirement.

#### 5.2.3 Function/Method References without Call (`METHOD_REFERENCE`, `VALUE_ASSIGNMENT`, `RETURN_VALUE`)

**Semantic question:** Does the candidate declaration's callable/object type remain assignable to the consumer's historical contextual type at the reference site?

**Specialization steps:**

1. Extract the candidate declaration's type as a whole.
2. Extract the consumer's historical contextual type requirement from the parent program.
3. Compare the candidate's full type against the consumer's historical contextual requirement.

**Relations to check:**
```text
candidateDeclarationType  ASSIGNABLE_TO  consumerHistoricalContextualType
```

Bare references MUST NOT be treated as calls. A reference `f` passed to `Array.prototype.map` requires full function-type assignability, not just parameter-level checking.

> [!IMPORTANT]
> **Correction from R1 (Finding 8):** When the consumer's contextual type at the reference site is a generic/polymorphic function type (e.g., `<T>(x: T) => T`), checking a single concrete instantiation does NOT establish the universally quantified relationship. Phase 4 MUST either:
> - Prove the full polymorphic function-type assignability (which requires type-parameter-level comparison), OR
> - Emit `UNDECIDABLE` with `POLYMORPHIC_FUNCTION_REFERENCE_UNSUPPORTED`.
>
> Checking concrete instantiation is sufficient only when the consumer's contextual type is monomorphic.

#### 5.2.4 Property Accesses (`REFERENCE_OCCURRENCE` with property access context)

**Property read:**
```text
candidatePropertyType  ASSIGNABLE_TO  consumerHistoricalReadExpectation  (PROPERTY_READ_SAFE)
```

**Property write:**
```text
consumerHistoricalWrittenValueType  ASSIGNABLE_TO  candidatePropertyType  (PROPERTY_WRITE_SAFE)
```

Readonly changes are evaluated as write incompatibilities when a stable write consumer exists in the parent.

#### 5.2.5 Type References (`TYPE_ANNOTATION`, `GENERIC_ARGUMENT`)

**Semantic question:** Does the instantiated candidate type satisfy the consumer's actual type-position constraints?

**Specialization steps:**

1. Extract the consumer's type reference context (type annotation position, generic argument position, extends clause, etc.).
2. Extract the candidate type at the same reference.
3. Determine the variance of the type position.
4. Apply the appropriate relation based on variance.

**Relations to check (variance-dependent):**
```text
Covariant position:     candidateType  ASSIGNABLE_TO  consumerExpectedType
Contravariant position: consumerExpectedType  ASSIGNABLE_TO  candidateType
Invariant position:     candidateType  IDENTICAL_TO  consumerExpectedType
```

Unsupported type-level relations return `UNDECIDABLE` with `TYPE_POSITION_VARIANCE_UNDECIDABLE` blocker.

#### 5.2.6 Inheritance (`INHERITANCE`)

**Semantic question:** Does the candidate base class/interface remain compatible with the consumer's extends/implements usage?

**Relations to check:**
- All inherited members remain structurally compatible.
- No new required abstract members are introduced that the consumer doesn't implement.
- Constructor signature changes satisfy the consumer's `super()` call.

#### 5.2.7 Interface Implementation (`INTERFACE_IMPLEMENTATION`)

Verify that the candidate interface's structural changes do not introduce:
- New required properties the implementing class doesn't provide.
- Type incompatibilities in existing properties.
- New required method signatures the implementing class doesn't implement.

#### 5.2.8 Method Overrides (`METHOD_OVERRIDE`)

**Relations to check:**
```text
candidateOverriddenMethod parameters  CONTRAVARIANT_WITH  overridingMethod parameters
overridingMethod returnType  COVARIANT_WITH  candidateOverriddenMethod returnType
```

#### 5.2.9 Re-exports (`RE_EXPORTER`)

Re-exporters are **excluded** from compatibility evaluation per the existing frozen authority rules. Phase 4 does not evaluate them. However, Phase 4 MUST verify that the re-exported type identity is preserved — i.e., the re-export still refers to the same declaration. This verification uses Phase 3 identity evidence exclusively.

#### 5.2.10 Ambient References

Where the consumer references the target declaration through ambient/global scope:
1. Extract the ambient type in the parent.
2. Extract the ambient type in the candidate.
3. Apply structural compatibility per the consumer's usage context.

Emit `UNDECIDABLE` with `AMBIENT_TYPE_RELATION_UNSUPPORTED` if ambient resolution cannot be deterministically verified.

### 5.3 Specialization Failure Modes

| Failure | Phase 4 Result |
|---------|---------------|
| Cannot locate consumer AST node in parent | `UNDECIDABLE` — `CONSUMER_AST_UNRESOLVABLE` |
| Cannot resolve overload in parent | `UNDECIDABLE` — `OVERLOAD_SELECTION_UNAVAILABLE` |
| Parent `TypeChecker` throws | `UNDECIDABLE` — `CHECKER_RUNTIME_FAILURE` |
| Generic bindings unavailable in parent | `UNDECIDABLE` — `GENERIC_BINDING_UNAVAILABLE` |
| Contextual type unavailable in parent | `UNDECIDABLE` — `CONTEXTUAL_TYPE_UNAVAILABLE` |
| Type extraction produces `UnsupportedTypeIR` node | `UNDECIDABLE` — `TYPE_IR_EXTRACTION_UNSUPPORTED` |
| Cross-project declaration unavailable | `UNDECIDABLE` — `CROSS_PROJECT_DECLARATION_UNAVAILABLE` |
| Historical expectation cannot be recovered for changed consumer | `UNDECIDABLE` — `HISTORICAL_EXPECTATION_UNRECOVERABLE` |
| Return value has downstream uses but candidate return is NOT a subtype of parent return | `UNDECIDABLE` — `RETURN_OBLIGATION_REQUIRES_DOWNSTREAM_ANALYSIS` |

---

## 6. TypeScript Compatibility Rules

### 6.1 Type IR — The Canonical Type Representation

Phase 4 operates on `TypeScriptTypeIR`, a canonical, compiler-ID-independent, finite, cycle-safe, serializable type representation.

The Type IR extractor MUST:

1. Use each snapshot's own `TypeChecker` — never cross snapshot boundaries.
2. Preserve alias identity and optionally expanded form.
3. Canonicalize unions (commutative; sorted by `irContentHash`). For intersections: sort constituents by `irContentHash` ONLY for pure non-callable structural/primitive intersections. For callable intersections and mixed intersections with callable constituents, PRESERVE the syntactic declaration order of constituents, because TypeScript resolves callable overloads by first-match order (§6.10.1).
4. Retain optionality separately from `undefined` union membership.
5. Retain property read/write direction, `readonly` modifier, and accessor information.
6. Retain call/construct signatures as ordered sequences (overload order is semantic).
7. Retain generic constraints and defaults.
8. Use stable backreference identifiers for **demonstrated cycles only** (see §12.3).
9. Impose deterministic depth and node budgets (see §12).
10. Emit `UnsupportedTypeIR` nodes instead of truncating silently.
11. Retain private/protected member origin information (declaration source module) for class compatibility.
12. Track and retain object literal freshness markers deterministically from call-site AST expressions (`ts.isObjectLiteralExpression(arg)`) and compiler `TypeFlags.FreshLiteral`. Fresh object literals are subject to TypeScript excess property checks (§6.12.3). If freshness cannot be deterministically verified for an argument with properties not declared in the target, emit `FRESHNESS_STATUS_UNVERIFIABLE`.

**Type IR kinds:**

```typescript
type TypeScriptTypeIR =
  | PrimitiveTypeIR          // string, number, boolean, symbol, bigint, undefined, null, void
  | LiteralTypeIR            // "hello", 42, true, 1n
  | UnionTypeIR              // T | U
  | IntersectionTypeIR       // T & U
  | ObjectTypeIR             // { x: number, y: string }  — includes properties, call signatures, index signatures, member origins
  | ArrayTypeIR              // T[]
  | TupleTypeIR              // [T, U, ...V[]]
  | CallableTypeIR           // (x: T) => U, including ordered overloads
  | TypeParameterIR          // T extends Constraint = Default
  | TypeReferenceIR          // Named reference with arguments
  | ConditionalTypeIR        // T extends U ? A : B
  | MappedTypeIR             // { [K in Keys]: V }
  | IndexedAccessTypeIR      // T[K]
  | TemplateLiteralTypeIR    // `hello${string}`
  | UnsupportedTypeIR;       // Explicit unsupported node with blocker — NEVER proves COMPATIBLE
```

Every `TypeScriptTypeIR` node MUST carry:
- `schemaVersion: 'SAJIMORA_TYPE_IR_V1'`
- `display: string` — human-readable representation
- `origin: TypeOrigin` — snapshot, file, span (repository-relative)
- `qualifiers: { nullable, optional, readonly }`
- `irContentHash: string` — SHA-256 of the canonical IR content (excluding display and origin)

### 6.2 Relation Engine Architecture

The relation engine is a pure function:

```typescript
function evaluateRelation(
  source: TypeScriptTypeIR,
  target: TypeScriptTypeIR,
  relation: RelationKind,
  context: RelationContext
): TypeRelationResult
```

Where `RelationContext` includes:

```typescript
interface RelationContext {
  effectiveStrictFunctionTypes: boolean;
  effectiveStrictNullChecks: boolean;
  visitedPairs: Set<string>;       // Cycle detection: canonical pair IDs currently on the stack
  workBudget: WorkBudgetCounter;   // Deterministic node count budget (not wall-clock)
  depth: number;                   // Current recursion depth
  varianceStack: VarianceFrame[];  // Explicit variance tracking through nesting levels
}
```

Properties:
- **Pure over Type IR inputs** — no compiler objects, no snapshot access.
- **Deterministic** — same inputs produce same outputs.
- **Directional** — `A assignable to B` ≠ `B assignable to A`.
- **Cycle-safe** — explicit visited-pair tracking terminates recursion.
- **Memoized** — by canonical `(source.irContentHash, target.irContentHash, relation, effectivePolicy)` tuple.
- **Proof-producing** — every result has a complete proof tree.
- **Incapable of returning `COMPATIBLE` without a successful rule** — positive proof required.
- **Incapable of returning `INCOMPATIBLE` without a witness** — concrete failure path required.
- **Incapable of returning `UNDECIDABLE` without a blocker** — named blocker required.

### 6.3 Rule Precedence (Deterministic Order) (R2-corrected)

Rules MUST be applied in this documented deterministic order. The first matching rule produces the result.

> [!IMPORTANT]
> **Correction from R1 (Finding 11):** R0 (canonical equality) MUST NOT fire when either operand contains an `UnsupportedTypeIR` node at any depth. Structural identity of unsupported nodes does not establish their semantic equivalence. R0 requires both operands to be fully resolved (all leaves are supported type kinds).

| Priority | Rule | Precondition | Description |
|----------|------|-------------|-------------|
| R0 | Canonical equality | Both operands fully resolved (no `UnsupportedTypeIR` at any depth) AND neither operand contains `any` / `AnyTypeIR` at any depth | Source and target Type IR are structurally identical (excluding `any`) |
| R1 | `never` source | Source is `never` | `never` is assignable to all types |
| R2 | `unknown` target | Target is `unknown` | All types are assignable to `unknown` |
| R3 | `any` dependency | Source or target is or contains `any` | `UNDECIDABLE` — `any`-dependent proof is not preservation evidence (no exceptions) |
| R4 | Primitive identity | Both are same primitive kind | `COMPATIBLE` |
| R5 | Literal-to-primitive | Source is literal, target is base primitive | `COMPATIBLE` |
| R6 | Null/undefined/optionality | See strictNullChecks policy | Null/undefined assignability |
| R7 | Union source | Source is union | REQUIRES ALL: every member of source union must be assignable to target |
| R8 | Union target | Target is union | REQUIRES ONE: source must be assignable to at least one member of target union |
| R9 | Intersection source | Source is intersection | See §6.10 |
| R10 | Intersection target | Target is intersection | REQUIRES ALL: source must be assignable to every member of target intersection |
| R11 | Tuple/array | Both are tuple or array | Element-wise compatibility with length constraints |
| R12 | Object structural | Target is object type | **Complete obligation decomposition** (see §6.12) — ALL of: required properties, present optional properties, excess property checks on fresh literals (§6.12.3), call signatures, construct signatures, index signatures, member origins |
| R13 | Callable signatures | Target has call/construct signatures not covered by R12 | Function/method signature compatibility |
| R14 | Generic references | Both are instantiated generic references | Instantiated generic type compatibility |
| R15 | Verified definition reduction | See §6.15.5 | Reduce verified type-alias definitions (NOT by name) |
| R16 | Conditional type reduction | Reducible conditional types with concrete bindings | See §6.15.1 |
| R17 | Mapped type expansion | Finite key space mapped type expansion | See §6.15.2 |
| R18 | Indexed access resolution | `T[K]` resolution with concrete T and K | See §6.15.3 |
| R19 | Template literal | Template literal type compatibility | See §6.15.4 |
| R99 | Unsupported fallback | No prior rule matched | Named `UNDECIDABLE` blocker — `UNSUPPORTED_TYPE_RELATION` |

> [!IMPORTANT]
> **Correction from R1 (Finding 10):** R12 (object structural) does NOT terminate early after checking properties. When the target has properties AND call/construct signatures AND index signatures, R12 MUST check ALL obligation categories as children of a single obligation decomposition node. A successful property sub-proof does not discharge a callable sub-obligation. See §6.12 for the complete decomposition.

### 6.4 Function Parameters

#### 6.4.1 Required Parameters

A parameter is required if it has no initializer, no `?` modifier, and is not a rest parameter.

**Addition of required parameter:**
```text
If candidateRequiredCount > historicalArgCount
→ INCOMPATIBLE (witness: REQUIRED_PARAMETER_ADDED)
```

**Removal of required parameter:**
```text
If candidateRequiredCount < parentRequiredCount
AND consumer provides arguments matching parentRequiredCount
→ Check excess arguments against candidateRestParameter or optional parameters
→ COMPATIBLE if candidate accepts them; INCOMPATIBLE otherwise
```

#### 6.4.2 Optional Parameters

Optional parameters (`param?: T` or `param: T = defaultValue`) do not count toward required arity. A consumer MAY omit them.

**Converting required to optional:** `COMPATIBLE` if the parameter type is unchanged or compatible.

**Converting optional to required:** `INCOMPATIBLE` for consumers that omit the argument.

#### 6.4.3 Default Parameters

Default parameters (`param: T = expr`) behave as optional at call sites. The default value expression is not analyzed semantically; only the parameter type matters.

#### 6.4.4 Rest Parameters

Rest parameters (`...args: T[]`) accept zero or more trailing arguments.

**Addition of rest parameter:** `COMPATIBLE` — consumer's existing arguments are unaffected by the addition.

**Removal of rest parameter:** `INCOMPATIBLE` if consumer passes more arguments than the candidate's non-rest parameter count.

**Rest parameter type change:** Each consumer's excess argument type must be assignable to the new rest element type.

#### 6.4.5 Parameter Types

For each argument position i where the consumer historically provides an argument:

```text
Consumer's historicalArgType_i  ASSIGNABLE_TO  candidateParamType_i
```

This is the `PARAMETER_ACCEPTS_ARGUMENT` relation. The source is always the **historical** argument type from the parent program. The target is always the **candidate** parameter type.

#### 6.4.6 Parameter Variance

For function types used as values (not direct calls):
- Under `strictFunctionTypes: true`: parameter positions are **contravariant**.
- Under `strictFunctionTypes: false` (or method declarations): parameter positions are **bivariant**.

Phase 4 MUST use Phase 2's `ConfigurationRelation` to determine which strictness policy applies.

#### 6.4.7 Function-Valued Properties

When a declaration's property type is a function type:
- Read access: the property's function type must remain assignable to the consumer's historical expected function type (covariant).
- Write access: the consumer's historical function type must remain assignable to the property's function type (contravariant).

#### 6.4.8 Methods — Locality of Method Bivariance

Under TypeScript's type system, methods declared with method syntax (`method(x: T): U`) have bivariant parameter checking at the method's direct parameter slot.

> [!CAUTION]
> **Locality Invariant (R3-corrected):** Method parameter bivariance is strictly **local** to the immediate parameter boundary of that method declaration (`level = 0` of the method parameter). It does NOT distribute, propagate, or absorb across nesting boundaries. In particular, it does NOT make nested function or callback parameters bivariant!

Phase 4 records this local policy in the proof tree:

```text
Rule: METHOD_BIVARIANCE_POLICY
Precondition: declaration uses method syntax (not property-with-function-type syntax)
Scope: strictly local to method direct parameter slot (depth 0)
Evidence: TypeScript method declaration syntax
```

#### 6.4.9 Callbacks & Actual Call-Site Arguments (R4-corrected)

> [!IMPORTANT]
> **Correction from R3 (Astra Blocker 3):** Phase 4 strictly separates **actual call-site argument checking** from **declaration-level function-type subtyping**.
>
> When evaluating a consumer call site where an actual callback argument value is supplied to a parameter, the check is **fundamentally directional**:
> ```text
> historicalArgType  ASSIGNABLE_TO  candidateParamType    (PARAMETER_ACCEPTS_ARGUMENT)
> ```
> A method's syntactic bivariance MUST NOT reverse this check for an actual callback value supplied to it. Reversing the check (`candidateParamType ASSIGNABLE_TO historicalArgType`) would erroneously accept an actual callback that crashes when invoked with candidate arguments.

**Normative Call-Site Argument Rule (R4):**

1. **Strict Directionality of Actual Arguments:**
   At an actual call expression (`USAGE_ROLE: CALL_SITE`), the historical argument value provided by the consumer (`historicalArgType`) must be assignable to the candidate parameter contract (`candidateParamType`):
   $\text{historicalArgType} \;\text{ASSIGNABLE\_TO}\; \text{candidateParamType}$
   Evaluating the reversed relation ($\text{candidateParamType} \;\text{ASSIGNABLE\_TO}\; \text{historicalArgType}$) is **strictly prohibited** for actual call-site arguments, regardless of whether the target was declared with method syntax.
2. **Internal Signature Decomposition:**
   When `candidateParamType` is a callback function type and `historicalArgType` is an actual callback function supplied by the consumer:
   - Consumer callback: `(h_1: H_1, ..., h_n: H_n) => H_ret`
   - Candidate parameter: `(c_1: C_1, ..., c_m: C_m) => C_ret`
   Under `strictFunctionTypes: true`:
   - **Parameter Contravariance:** The candidate passes values into the callback. Therefore, for each parameter position $i$:
     $c_i \;\text{ASSIGNABLE\_TO}\; h_i$
     (Candidate argument must be acceptable to the consumer's callback parameter). Outer method declaration syntax does NOT relax this requirement.
   - **Return Covariance:** The consumer's callback produces values consumed by the candidate. Therefore:
     $H_{\text{ret}} \;\text{ASSIGNABLE\_TO}\; C_{\text{ret}}$
3. **Variance Composition Algebra:**
   Variance compositions through nesting levels:

| Outer Position | Inner Position | Composed Variance |
|----------------|----------------|-------------------|
| Covariant (+) | Covariant (+) | Covariant (+) |
| Covariant (+) | Contravariant (−) | Contravariant (−) |
| Contravariant (−) | Covariant (+) | Contravariant (−) |
| Contravariant (−) | Contravariant (−) | Covariant (+) |
| Invariant (0) | Any | Invariant (0) |
| Any | Invariant (0) | Invariant (0) |

4. **Scope of Method Bivariance:**
   Method bivariance in TypeScript applies strictly to declaration-level subtyping between object/interface method members (`USAGE_ROLE: TYPE_REFERENCE`, `STRUCTURAL_SUBTYPING`), never to concrete call-site argument evaluation. It never distributes into nested function signatures and never reverses call-site argument assignability.

**Concrete Example — Callback Parameter Change under strictFunctionTypes:**

Provider changes from `f(cb: (x: Dog) => void)` to `f(cb: (x: Animal) => void)`.

- Consumer provides callback argument: `(dog: Dog) => void`.
- Target parameter expects callback type: `(x: Animal) => void`.
- Call-site evaluation requires: `(dog: Dog) => void ASSIGNABLE_TO (x: Animal) => void`.
- Parameter contravariance check: `Animal ASSIGNABLE_TO Dog`.
- `Animal` is NOT assignable to `Dog` (the callback cannot handle arbitrary animals such as cats).
- Result: **INCOMPATIBLE** (witness: parameter type mismatch).
- A reverse check (`Animal => void ASSIGNABLE_TO Dog => void`) is PROHIBITED.

Phase 4 MUST record the complete variance frame:

```typescript
interface VarianceFrame {
  level: number;                         // Nesting depth (0 = outermost)
  position: 'PARAMETER' | 'RETURN' | 'PROPERTY_READ' | 'PROPERTY_WRITE' | 'TYPE_ARGUMENT';
  localVariance: 'COVARIANT' | 'CONTRAVARIANT' | 'INVARIANT';
  composedVariance: 'COVARIANT' | 'CONTRAVARIANT' | 'INVARIANT';
  declarationSyntax: 'METHOD' | 'PROPERTY_FUNCTION' | 'ARROW' | 'FUNCTION_TYPE';
  isActualCallSiteArgument: boolean;     // True for concrete call-site argument values; enforces strict directional check
}
```

### 6.5 Return Types

#### 6.5.1 Return Covariance

Return types are **covariant**: a more specific candidate return type is compatible with a wider historical return expectation.

```text
candidateReturnType  ASSIGNABLE_TO  historicalReturnRequirement   (RETURN_SATISFIES_CONTEXT)
```

This is the directional proof. The source is the candidate return; the target is the historical requirement. There is no mutation-direction shortcut.

#### 6.5.2 Inferred Returns

When the return type is inferred (no explicit return type annotation), Phase 4 extracts the inferred type from each snapshot's TypeChecker independently.

#### 6.5.3 Explicit Returns

Explicit return type annotations are extracted directly from the declaration.

#### 6.5.4 Return-Value Observation & Downstream Obligation Proving (R4-corrected)

> [!IMPORTANT]
> **Correction from R3 (Astra Blocker 5):** The blanket claim that covariant return narrowing (`candidateReturn ASSIGNABLE_TO parentReturn`) is a "safe fast-path regardless of observation status" is UNSOUND and is STRICTLY REMOVED.
>
> In TypeScript, return narrowing is NOT universally safe. If a function's return type is narrowed from `{ x: string | number }` to `{ x: string }`, an inferred consumer `const result = f()` binds `result` to the narrowed type `{ x: string }`. A subsequent downstream assignment `result.x = 1` then fails at compile time because property writes are contravariant. Downstream uses can also invoke methods with parameter expectations, pass the result into invariant positions, or perform type assertions that fail under the narrowed type.

**Normative Rule for Return Narrowing (R4):**

Covariant return narrowing (`candidateReturn ASSIGNABLE_TO parentReturn`) establishes compatibility **ONLY when**:

1. **Downstream Uses Proven Irrelevant (Discarded Return):**
   The return value is completely discarded at the call site (statement-level call expression, `void` contextual type). Phase 4 MUST deterministically prove that the result is never stored in a variable, passed as an argument, returned from the enclosing function, or accessed in any expression. Under verified non-observation, the return obligation is vacuously satisfied (`COMPATIBLE`).
2. **Complete Downstream Obligation Proven:**
   - **Case 2a — Explicit Contextual Type / Annotation:** The return value is consumed by an explicit type annotation on the binding (`const result: T = f()`) or an explicit contextual type (`g(f())` where `g` takes `T`). The complete downstream obligation is `T`. Phase 4 proves:
     $\text{candidateReturn} \;\text{ASSIGNABLE\_TO}\; T$
     Because downstream code is typed against `T` (not against the candidate return type), candidate return variation within `T` is fully satisfied.
   - **Case 2b — Exact Semantic Identity:** The candidate return type is proven `IDENTICAL_TO` the parent return type (under Rule R0, excluding `any`). Downstream type inference is identical between parent and candidate snapshots.
   - **Case 2c — Verified Covariant-Only Downstream Operations:** The binding is inferred, but Phase 4 performs complete downstream usage analysis and proves that ALL downstream operations on the binding are strictly read-only property accesses on deeply immutable/readonly types (no property writes, no method calls with parameters, no passing to external invariant positions).
3. **Otherwise `UNDECIDABLE`:**
   If the return value is bound to an inferred binding with downstream uses, and neither Case 2a, Case 2b, nor Case 2c is proven:
   Phase 4 MUST emit `UNDECIDABLE` with blocker `RETURN_OBLIGATION_REQUIRES_DOWNSTREAM_ANALYSIS`.
   Phase 4 MUST NOT assume covariant return narrowing is safe without proving the complete downstream obligation.

#### 6.5.5 `never` Returns

`never` as a return type indicates the function never returns (throws or infinite loop). `never` is assignable to all types in source position, but as a return type it may indicate unreachability. Phase 4 does not analyze control flow; it treats `never` returns per the standard assignability rule.

#### 6.5.6 Unions/Intersections in Return Position

Return type unions and intersections follow the standard union (§6.9) and intersection (§6.10) rules applied through the directional proof. There are no mutation-direction shortcuts.

### 6.6 Overloads (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 6):** The R1 spec allowed searching for ANY accepting overload as a fallback. Phase 4 R2 requires the **actually selected** candidate overload for all evaluation, including additions and reorders. An unselected overload cannot prove the actual call safe.

#### 6.6.1 Overload Identity

Overload identity is established through:
1. Declaration ordinal within the source file (from Phase 3 `CanonicalSymbolIdentity.declarationOrdinal`).
2. Parameter shape (`parameterShape` fingerprint).
3. AST structural fingerprint.

**Position alone does NOT establish semantic correspondence.** Two overloads at the same ordinal in parent and candidate may have different signatures.

#### 6.6.2 Overload Evaluation — All Cases

For **every** evaluable consumer call, regardless of whether overloads were added, removed, or reordered:

1. **Determine the parent-selected signature** using the parent `TypeChecker.getResolvedSignature()`.
2. **Determine the candidate-selected signature** using the candidate `TypeChecker.getResolvedSignature()` with the consumer's historical arguments. If the consumer's code is unchanged (`STABLE_UNCHANGED`), reconstruct the call in the candidate program to determine the candidate's actual selection.
3. **If the candidate checker cannot resolve a signature** → `UNDECIDABLE` with `OVERLOAD_SELECTION_UNAVAILABLE`.
4. **Evaluate the candidate-selected signature** — verify that the consumer's historical arguments are accepted AND the return type satisfies the historical return obligation.
5. **Record overload transition evidence** — which parent overload was selected, which candidate overload is selected, and whether the transition changes the semantic contract.

A fallback search for "any accepting overload" is **forbidden**. The candidate's TypeChecker selection is authoritative for what the consumer would actually receive.

#### 6.6.3 Overload Addition

Adding a new overload can change the candidate's overload selection for existing consumers, even if the previously-selected overload is unchanged. Phase 4 MUST determine the candidate-selected overload per §6.6.2 and evaluate against it.

#### 6.6.4 Implementation Signatures

Implementation signatures (the final, non-overloaded signature in a function declaration with overloads) are not directly callable. Phase 4 distinguishes implementation signatures from callable overloads.

#### 6.6.5 Ambiguity Between Overloads

If the candidate `TypeChecker.getResolvedSignature()` returns a different result than what Phase 4 would expect based on structural analysis, the TypeChecker result is authoritative. If the TypeChecker cannot select → `UNDECIDABLE` with `OVERLOAD_SELECTION_UNAVAILABLE`.

### 6.7 Generics (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 7):** The R1 spec replayed parent-inferred type arguments into the candidate signature. This is unsound: candidate inference can choose different bindings after constraints, defaults, or contextual relationships change. Phase 4 R2 preserves explicit type arguments and recomputes candidate inference.

#### 6.7.1 Type Parameters

For a generic declaration `function f<T>(x: T): T`, Phase 4 must track:
- Type parameter name (non-authoritative, used for display only).
- Type parameter constraint (`extends C`).
- Type parameter default (`= D`).
- Type parameter position (ordinal).

#### 6.7.2 Constraints

**Constraint widening** (less restrictive): `COMPATIBLE` if the consumer's actual type argument still satisfies the wider constraint (it necessarily does, since the original constraint was stricter).

**Constraint narrowing** (more restrictive): `INCOMPATIBLE` if any consumer's actual type argument no longer satisfies the narrower constraint.

**Constraint removal:** Treat as widening to unconstrained (`unknown` effective constraint).

**Constraint addition:** Treat as narrowing from unconstrained.

```text
consumerHistoricalActualTypeArg  ASSIGNABLE_TO  candidateConstraint   (TYPE_ARGUMENT_SATISFIES_CONSTRAINT)
```

#### 6.7.3 Defaults (R2-corrected)

**Default change for consumers with explicit type arguments:** Does NOT affect these consumers. Evaluate using their explicit arguments.

**Default change for consumers relying on the default:** The consumer's call must be re-evaluated using the candidate's default. Recompute candidate inference with the new default and evaluate the resulting instantiation.

**Default addition:** NOT unconditionally COMPATIBLE. Adding a default can change the inferred result of a generic call where previously the type parameter was inferred from arguments. Phase 4 MUST recompute candidate inference (§6.7.4) and verify the resulting instantiation. If inference produces the same binding → `COMPATIBLE`. If different → evaluate the new binding.

**Default removal:** `INCOMPATIBLE` for consumers that relied on the default (insufficient type arguments) unless the candidate can infer the type parameter from arguments alone.

#### 6.7.4 Generic Call-Site Inference (R2-corrected)

For each actual call to a generic function:

1. **Explicit type arguments:** Preserve from the consumer's call expression. These are invariant across snapshots (they are syntactic, not inferred).
2. **Inferred type arguments:** MUST be recomputed in the candidate world. The parent's inferred bindings are NOT replayed into the candidate signature.
   - Determine candidate inference by resolving the candidate signature with the consumer's historical argument types.
   - Use `candidateChecker.getResolvedSignature()` to obtain the candidate's inferred bindings.
   - If inference fails → `UNDECIDABLE` with `GENERIC_BINDING_UNAVAILABLE`.
3. **Record inference evidence:** For each type parameter, record the inference source (`EXPLICIT_ARGUMENT` or `CANDIDATE_INFERENCE`) and the binding value.
4. **Instantiate the candidate signature** with the candidate's actual inferred bindings (not the parent's).
5. Compare instantiated parameter types and return type against historical expectations.

#### 6.7.5 Instantiated vs. Generic Relationships (R2-corrected)

Phase 4 evaluates compatibility at the **instantiated** level for call sites. The authoritative proposition is limited to actual discovered consumers, not all theoretical instantiations.

For example, `Array<string>` vs. `Array<number>` is compared as concrete `string[]` vs. `number[]`, not as `Array<T>` vs. `Array<U>`.

> [!IMPORTANT]
> **Exception (Finding 8):** When a consumer holds a reference to a generic function or generic type (not a concrete call), the consumer's obligation may be polymorphic. See §5.2.3 for the polymorphic function reference rule.

#### 6.7.6 Variance Implications (R2-corrected)

Generic types have variance per type parameter position:
- **Covariant** (`out T` or read-only usage): `T_candidate ASSIGNABLE_TO T_parent` required.
- **Contravariant** (`in T` or write-only usage): `T_parent ASSIGNABLE_TO T_candidate` required.
- **Invariant** (`in out T` or read-write usage): both directions required (IDENTICAL_TO).
- **Independent** (unused): no constraint.

> [!IMPORTANT]
> **Correction from R1 (Finding 8):** TypeScript introduced explicit optional variance annotations for type parameters in **TypeScript 4.7** (the `in`/`out` modifiers). When the supported compiler version is ≥ 4.7, Phase 4 MUST:
> 1. Check for explicit `in`/`out` annotations on type parameters.
> 2. When present, use the declared variance directly instead of computing it from usage patterns.
> 3. When absent, compute variance from usage patterns in the generic type's definition body.
> 4. Record variance source (`EXPLICIT_ANNOTATION` or `USAGE_COMPUTED`) in the proof tree.

#### 6.7.7 Type Parameter Identity (R2)

Distinct type parameters at different nesting levels MUST NOT be conflated. Each type parameter has a scoped binder identity consisting of:
- The declaring generic signature's canonical identity.
- The type parameter's ordinal position within that signature.
- The nesting depth of the generic signature.

Two type parameters with the same name at different nesting depths are distinct binders. The relation engine MUST track binder identity, not name.

### 6.8 `any`, `unknown`, `never` (R2-corrected)

#### 6.8.1 `any` — Normative Policy (R3-corrected)

> [!IMPORTANT]
> **Correction from R2 (Finding 4):** The R2 spec retained an exception for `any`-to-`any` identity (`ANY_IDENTITY_PRESERVED`). This is UNSOUND. `any` bypasses TypeScript's type checker entirely. Code typed with `any` contains no compiler-verified semantic contract; Phase 4 cannot claim to have proven semantic preservation for untyped interactions.
>
> **Phase 4 R3 normative policy:** A proof that depends on `any` at any position is `UNDECIDABLE`, not `COMPATIBLE`. There are **NO exceptions** for `any`-to-`any` identity. The rule `ANY_IDENTITY_PRESERVED` is revoked and prohibited.

**Phase 4 normative rules for `any`:**

1. **`any` as the historical argument type (source) against a non-`any` target:** → `UNDECIDABLE` with `ANY_DEPENDENCY_SOURCE`. The consumer's actual type is unverified; Phase 4 cannot prove the historical value satisfies the candidate parameter.
2. **`any` as the candidate parameter type (target):** → `UNDECIDABLE` with `ANY_DEPENDENCY_TARGET`. The candidate accepts anything; this is compiler permissiveness, not preservation proof.
3. **`any` as the candidate return type against a specific historical requirement:** → `UNDECIDABLE` with `ANY_DEPENDENCY_RETURN`. The candidate could return anything; preservation of the consumer's downstream obligations is unproven.
4. **Both `any`:** → `UNDECIDABLE` with `ANY_DEPENDENCY_BOTH`.
5. **No `any` identity exception:** `any`-to-`any` at the same position produces `UNDECIDABLE` with `ANY_DEPENDENCY_BOTH`. Untyped code cannot furnish semantic preservation evidence.
6. **R0 exclusion:** R0 (canonical equality) MUST NOT fire if either operand is or contains `any` / `AnyTypeIR` at any depth.

**`any` vs `never`:** `any` is NOT compatible with `never` as target. `never` accepts no values except `never` itself. This takes precedence over the `any` rule. The rule precedence is: R1 (`never` source → COMPATIBLE) fires before R3, but when target is `never` and source is `any`, neither R1 nor R2 applies, and R3 produces `UNDECIDABLE`.

#### 6.8.2 `unknown`

- All types are assignable TO `unknown` (R2).
- `unknown` is NOT assignable to narrower targets without narrowing evidence.
- `unknown` as source against a non-`unknown`, non-`any` target → `INCOMPATIBLE` (no narrowing proof in static analysis).

#### 6.8.3 `never`

- `never` as source → `COMPATIBLE` with all types (bottom type; R1).
- `never` as target → `INCOMPATIBLE` for all types except `never` itself (no value inhabits `never`).
- `never` does not prove reachability; Phase 4 does not analyze control flow.

### 6.9 Union Rules (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 2):** The R1 spec contained mutation-direction shortcuts ("union widening in covariant position → COMPATIBLE") that were unsound. Phase 4 R2 removes ALL mutation-direction shortcuts. Every union relation is evaluated as a directional proof between a specific source type and a specific target type. The direction (assignability) is determined by the proof obligation, not by whether the union was widened or narrowed.

#### 6.9.1 Source Union → Target

For source `S1 | S2 | ... | Sn` assignable to target `T`:

```text
∀ i ∈ [1,n]: S_i ASSIGNABLE_TO T
```

Every member of the source union must be assignable to the target. If any member fails → `INCOMPATIBLE` with witness identifying the failing member. If any member is `UNDECIDABLE` → the entire relation is `UNDECIDABLE`.

#### 6.9.2 Source → Target Union

For source `S` assignable to target `T1 | T2 | ... | Tm`:

```text
∃ j ∈ [1,m]: S ASSIGNABLE_TO T_j
```

At least one target member must accept the source. If all fail → `INCOMPATIBLE`. The first successful member establishes compatibility.

#### 6.9.3 No Mutation-Direction Shortcuts

Phase 4 does NOT have rules for "union widening" or "union narrowing" as categorical operations. Instead:

- **Parameter position:** The proof obligation is `historicalArgType ASSIGNABLE_TO candidateParamType`. If the candidate parameter is `string | number` and the historical argument is `number`, the relation succeeds via §6.9.2 (`number ASSIGNABLE_TO string | number` because `number ASSIGNABLE_TO number`).
- **Return position:** The proof obligation is `candidateReturnType ASSIGNABLE_TO historicalReturnRequirement`. If the candidate returns `string | number` but the historical requirement is `string`, the relation FAILS via §6.9.1 (`number` member fails `ASSIGNABLE_TO string`).

This is the standard directional assignability check. No shortcut is needed or permitted.

### 6.10 Intersection Rules (R3-corrected)

#### 6.10.1 Callable Intersection Order Preservation (R3-corrected)

> [!IMPORTANT]
> **Correction from R2 (Finding 10):** In TypeScript, an intersection of callable types (`((x: string) => string) & ((x: number) => number)`) defines an **ordered overload sequence**. Overload resolution in TypeScript is **first-match**. Sorting intersection constituents by `irContentHash` destroys this semantic order and can invert overload resolution.
>
> **Normative Requirements:**
> 1. Callable intersections and mixed intersections with callable constituents MUST retain the exact declaration ordinal / syntactic appearance order of their members.
> 2. Type IR canonicalization / normalization MUST NOT sort callable intersection members by content hash.
> 3. Only pure non-callable intersections (objects with properties only, primitives) are commutative and may be sorted by `irContentHash`.

#### 6.10.2 Intersection Assignability Evaluation

For source `S` assignable to target `T1 & T2 & ... & Tn`:

```text
∀ j ∈ [1,n]: S ASSIGNABLE_TO T_j
```

Source must satisfy every member of the target intersection.

For source `S1 & S2 & ... & Sn` assignable to target `T`:

1. **Object-like intersections:** Expand the intersection into a unified structural form (merge all properties, call signatures, index signatures). Then evaluate the merged structure against the target using §6.12.
2. **Callable intersections:** The intersection of callable types produces an overloaded callable. The overloads are the ordered sequence of call signatures from all members in their original syntactic order. Do NOT reorder constituents. Do NOT flatten into property-only structure. Evaluate as overloaded callable via §6.6.
3. **Mixed intersections (objects and callables):** Produce a unified object type that has both the merged properties AND the ordered call signatures from all callable members in their original syntactic sequence. Evaluate as a complete object via §6.12.
4. **Unsupported intersection forms:** → `UNDECIDABLE` with `INTERSECTION_EXPANSION_UNSUPPORTED`.

### 6.11 Literal Types

#### 6.11.1 Literal Widening

- Numeric literal `42` is assignable to `number` (R5).
- String literal `"hello"` is assignable to `string` (R5).
- Boolean literal `true`/`false` is assignable to `boolean` (R5).
- BigInt literal `1n` is assignable to `bigint`.

#### 6.11.2 Literal Narrowing

- `number` is NOT assignable to `42` — `INCOMPATIBLE`.
- `string` is NOT assignable to `"hello"` — `INCOMPATIBLE`.
- A literal is assignable to its own literal type — `COMPATIBLE`.

#### 6.11.3 Template Literal Types

Template literal types (`` `hello${string}` ``) are supported only when reducible to a concrete literal check. Open template patterns → `UNDECIDABLE` with `TEMPLATE_LITERAL_OPEN_PATTERN`.

### 6.12 Structural Typing (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 9):** The R1 spec's "sufficient conditions for structural assignability" omitted optional property type checks, freshness/exactness, and private/protected member origin requirements. These omissions permit false COMPATIBLE results.

TypeScript uses structural typing. Phase 4's structural compatibility check is a **complete obligation decomposition**: when R12 fires, ALL of the following sub-obligations become children of a single proof node:

#### 6.12.1 Required Properties

For every **required** property `p` in the target:
1. The source MUST have a property named `p`.
2. If absent → `INCOMPATIBLE` with witness `REQUIRED_PROPERTY_MISSING`.
3. If present → the source property type MUST be assignable to the target property type (covariant for reads).

#### 6.12.2 Optional Properties

For every **optional** property `p` in the target, if the source also has a property named `p`:
1. The source property type MUST be assignable to the target property type.
2. If the source property is `undefined`-inclusive, it MUST be compatible with the target's optionality.

For optional properties in the target that the source does NOT have: no obligation (the property is optional).

#### 6.12.3 Fresh Object Literals & Excess Property Checking (R3-corrected)

> [!IMPORTANT]
> **Correction from R2 (Finding 9):** In TypeScript, object literals passed directly at call sites are "fresh" and subject to **Excess Property Checking**. If a fresh object literal `{ x: 1, y: 2 }` is passed to a parameter expecting `{ x: number }`, TypeScript REJECTS it at compile time because `y` is an excess property, even though `{ x: number, y: number }` is structurally assignable to `{ x: number }`.
>
> Phase 4 MUST enforce excess property checks on all fresh object literal arguments:
>
> 1. **Detection:** An argument is a fresh object literal if its AST node in the parent program is an `ObjectLiteralExpression` (or carries `TypeFlags.FreshLiteral`).
> 2. **Excess Property Verification:** For every property `p` present in the source fresh object literal:
>    - Target MUST declare property `p` (either as required or optional), OR
>    - Target MUST declare a matching string/number index signature.
> 3. **Failure:** If any property `p` in the source fresh literal is absent from the target and no index signature matches:
>    → `INCOMPATIBLE` with witness `EXCESS_PROPERTY_REJECTED`.
> 4. **Freshness Verification Gate:** If the source argument type contains properties not declared in the target (and target lacks an index signature), Phase 4 MUST verify whether the argument was a fresh literal. If the AST/checker evidence cannot deterministically establish whether the argument was a fresh literal:
>    → `UNDECIDABLE` with `FRESHNESS_STATUS_UNVERIFIABLE`. Phase 4 MUST NOT assume non-freshness.

#### 6.12.4 Present Source Properties vs Target Optional

When the **source** has a property that the target declares as optional, the source property type MUST be assignable to the target property type. This check is NOT omitted merely because the target property is optional.

#### 6.12.5 Readonly Properties

- Target property is `readonly` and source property is mutable: `COMPATIBLE` for read access.
- Target property is mutable and source property is `readonly`: `INCOMPATIBLE` for write access if the consumer writes.
- Phase 4 tracks consumer read/write access from the parent program to determine which direction to check.

#### 6.12.6 Private and Protected Members

> [!IMPORTANT]
> **Correction from R1 (Finding 9):** TypeScript gives `private` and `protected` members declaration-origin constraints. Two unrelated classes with identical public shapes are NOT structurally assignable if either has private or protected members.

When the target or source has `private` or `protected` members:
1. The source MUST originate from the same class declaration as the target for those members. "Same declaration" is determined by Phase 3 identity, not by structural shape.
2. If origin cannot be verified → `UNDECIDABLE` with `NOMINAL_MEMBER_ORIGIN_UNVERIFIABLE`.
3. If origins differ → `INCOMPATIBLE` with witness `PRIVATE_MEMBER_ORIGIN_MISMATCH`.

Phase 4's Type IR records member visibility and declaration origin module for class types (see §6.1 requirement 11).

#### 6.12.7 Accessor Properties

Properties with `get`/`set` accessors have directional type constraints:
- `get` accessor type is the read type (covariant).
- `set` accessor type is the write type (contravariant).
- When both exist, the property is invariant.

#### 6.12.8 Call and Construct Signatures

When the target has call signatures and/or construct signatures, the source MUST have compatible call/construct signatures. This is evaluated as part of the R12 obligation decomposition, not as a separate rule:

1. For each target call signature, at least one source call signature must be compatible.
2. For each target construct signature, at least one source construct signature must be compatible.
3. Callable overload order is semantic: the source's overloads must cover the target's overloads in a compatible order.

#### 6.12.9 Index Signatures

Index signature compatibility is evaluated as part of the R12 obligation decomposition:

1. If the target has a string index signature, every source property type and the source's string index type (if any) MUST be assignable to the target's string index type.
2. If the target has a number index signature, the source's number index type (if any) MUST be assignable to the target's number index type. The number index type MUST also be assignable to the string index type (if present).

#### 6.12.10 Complete Obligation Decomposition (R3-corrected)

The R12 proof node MUST have children for ALL of:
- Each target required property → `STRUCTURAL_PROPERTY_COMPATIBLE` child
- Each target optional property present in source → `STRUCTURAL_PROPERTY_COMPATIBLE` child
- Excess property check on fresh object literal sources → `EXCESS_PROPERTY_CHECK_PASSED` child (or `INCOMPATIBLE` with witness `EXCESS_PROPERTY_REJECTED`)
- Each target call signature → `CALLABLE_SIGNATURE_COMPATIBLE` child
- Each target construct signature → `CONSTRUCT_SIGNATURE_COMPATIBLE` child
- Target string index signature (if present) → `INDEX_SIGNATURE_COMPATIBLE` child
- Target number index signature (if present) → `INDEX_SIGNATURE_COMPATIBLE` child
- Private/protected origin checks (if applicable) → `MEMBER_ORIGIN_VERIFIED` child

The R12 node is `COMPATIBLE` only when ALL children are `COMPATIBLE`. An incomplete decomposition (missing any target obligation) makes the proof invalid.

### 6.13 Aliases and Re-exports

Phase 4 uses Phase 3 identity evidence to resolve aliases and re-exports. It does NOT duplicate identity resolution. When evaluating a consumer that accesses the target through an alias or re-export chain:

1. Phase 3 provides the binding provenance.
2. Phase 4 extracts the underlying type at the resolution endpoint.
3. Compatibility is evaluated on the resolved types.

### 6.14 Contextual Typing

TypeScript's contextual typing (where the expected type of an expression is determined by its usage context) participates in Phase 4's proof as follows:

1. Contextual types are extracted from each snapshot's TypeChecker independently.
2. When a consumer's argument has a contextual type (e.g., a callback passed to a higher-order function), Phase 4 extracts both:
   - The consumer's actual argument type (from the parent program).
   - The consumer's contextual type requirement (from the parent program).
3. If contextual typing affects type inference (e.g., inferring generic parameters from context), this is captured in the generic binding evidence and recomputed for the candidate (§6.7.4).

Contextual typing is an **input** to the proof, not a separate proof obligation. Phase 4 does not re-derive contextual types; it uses the TypeChecker's resolved types.

### 6.15 Conditional, Mapped, Indexed Access, Template, and Utility Types

#### 6.15.1 Conditional Types

`T extends U ? A : B` is supported only when reducible:

- **Concrete `T`:** If the consumer's actual type argument for `T` is concrete, evaluate `T extends U` deterministically.
  - If true → reduce to `A` and continue evaluation.
  - If false → reduce to `B` and continue evaluation.
- **Distributive conditional types:** When `T` is a naked type parameter and the instantiation is a union, distribute over each member independently.
- **Unreducible:** → `UNDECIDABLE` with `CONDITIONAL_TYPE_NOT_REDUCIBLE`.

#### 6.15.2 Mapped Types (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 11):** The R1 spec gave open mapped types (`Keys` is `string` or `number`) an index signature evaluation path, while §9.1 mandated `UNDECIDABLE`. This is a contradiction. Phase 4 R2 resolves it:

`{ [K in Keys]: V }` is supported when:

- **Finite key space:** `Keys` is a finite union of literal types. Expand to an object type and evaluate property-by-property.
- **Within budget:** The expanded key count is within the configured bound (§12.3).
- **Open key space (`string` or `number`):** → `UNDECIDABLE` with `MAPPED_TYPE_OPEN_KEY_SPACE`. Open mapped types are NOT reduced to index signatures because the mapped type may include modifier changes (`readonly`, `?`) that index signatures cannot represent.

#### 6.15.3 Indexed Access Types

`T[K]` is supported when both `T` and `K` are concretely known:

- If `T` is a concrete object type and `K` is a literal key → resolve to the property type.
- If `T` is an array and `K` is `number` → resolve to the element type.
- Otherwise → `UNDECIDABLE` with `INDEXED_ACCESS_KEY_UNKNOWN`.

#### 6.15.4 Template Literal Types

`` `prefix${T}suffix` `` is supported when `T` is a concrete string literal or finite union of string literals. Otherwise → `UNDECIDABLE` with `TEMPLATE_LITERAL_OPEN_PATTERN`.

#### 6.15.5 Utility Type Reduction (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 17):** The R1 spec included "Utility type reduction" by name (`Partial<T>`, `Required<T>`, etc.). Reducing a user-defined `Partial<T>` by its familiar spelling changes its meaning if the user's definition differs from TypeScript's built-in. Phase 4 R2 corrects this:

Phase 4 MUST NOT reduce type aliases by name. Instead:

1. **Verified definition reduction:** The relation engine may reduce a type reference to its definition body ONLY when:
   a. The type reference resolves to a specific declaration in the analysis universe.
   b. The declaration body is extracted from the appropriate snapshot's TypeChecker.
   c. The reduction is recorded in the proof tree as `VERIFIED_DEFINITION_REDUCTION` with the declaration's canonical identity.
2. **Built-in TypeScript utility types** (those declared in `lib.d.ts`) may be reduced because their definitions are part of the compiler's known semantics. The proof tree records `BUILTIN_UTILITY_REDUCTION` with the specific lib file identity.
3. **User-defined types with the same name** as built-in utilities are NEVER reduced by the built-in rule. They follow rule 1.

### 6.16 `strictFunctionTypes` and Compiler Configuration

Phase 4's behavior MUST respect the Phase 2 configuration evidence:

| Configuration | Phase 4 Effect |
|--------------|----------------|
| `strictFunctionTypes: true` | Function parameters are contravariant (except method declarations) |
| `strictFunctionTypes: false` | Function parameters are bivariant |
| `strictNullChecks: true` | `null` and `undefined` are distinct types |
| `strictNullChecks: false` | `null` and `undefined` are assignable to all types |
| `strict: true` | Enables all strict flags |

**Configuration mismatch between parent and candidate:**

If `ConfigurationRelation.status === 'CHANGED_UNSUPPORTED'`, Phase 4 MUST emit `UNDECIDABLE` with `CONFIGURATION_CHANGE_UNSUPPORTED` for all consumers. Phase 4 MUST NOT invent assumptions about the effect of configuration changes.

If `ConfigurationRelation.status === 'CHANGED_SUPPORTED'`, Phase 4 uses the candidate's configuration for all relation evaluation and records the configuration change in the evidence.

---

## 7. Parent-Versus-Candidate Evaluation (R2-corrected)

### 7.1 The Central Evaluation Question

For every evaluable consumer, the question is:

> **Do the consumer's historical typed expectations (extracted from the parent program) remain satisfied by the candidate declaration's contract (extracted from the candidate program)?**

This is a single directional question. It is NOT "does the candidate compile?" or "is the candidate consumer correct?".

### 7.2 Evaluation Strategy for `STABLE_UNCHANGED` Consumers

For consumers that are syntactically identical in both snapshots:

1. **Extract consumer expectations from the parent program:**
   - Actual argument types at the call site (from parent `TypeChecker`).
   - Historical return requirement (from parent `TypeChecker`, per §5.2.1.1).
   - Property access expectations.
   - Type reference position constraints.
   - Generic type argument bindings (explicit or parent-inferred).

2. **Extract candidate declaration contract from the candidate program:**
   - Candidate parameter types.
   - Candidate return type.
   - Candidate property types.
   - Recompute generic inference for the candidate with the consumer's historical arguments (§6.7.4).

3. **Evaluate:** Do the consumer's historical expectations remain satisfied by the candidate contract?

> [!WARNING]
> **Correction from R1 (Finding 5):** Even though the consumer's source code is unchanged, the consumer's **types** may have changed if the consumer depends on other declarations that were modified. Phase 4 extracts types from the parent `TypeChecker` to get the historical type environment. It does NOT assume that types extracted from the candidate `TypeChecker` for the unchanged consumer code would be the same.

### 7.3 Evaluation Strategy for `STABLE_CHANGED_SAME_COMMIT` Consumers (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 1):** The R1 spec evaluated changed consumers using ONLY candidate-world types, which erases the historical preservation obligation. This is the most critical correction in R2.

For consumers modified in the same commit as the declaration:

**Step 1: Historical Preservation Evaluation (MANDATORY)**

1. **Extract the consumer's historical expectations from the parent program** using the parent snapshot's AST and TypeChecker. The consumer's code in the parent snapshot IS the historical consumer.
2. **Extract the candidate declaration contract from the candidate program.**
3. **Evaluate:** Do the historical expectations remain satisfied by the candidate contract?
4. **This evaluation produces the authoritative Phase 4 compatibility result.**

If the consumer's AST cannot be located in the parent snapshot → `UNDECIDABLE` with `HISTORICAL_EXPECTATION_UNRECOVERABLE`.

**Step 2: Candidate Correctness Evidence (INFORMATIONAL ONLY)**

1. **Extract the candidate consumer's expectations from the candidate program.**
2. **Extract the candidate declaration contract from the candidate program.**
3. **Evaluate:** Does the candidate consumer work with the candidate declaration?
4. **This evaluation is recorded as `coEvolutionEvidence` — it is informational context, NOT the authoritative result.**

The co-evolution evidence shows whether the developer repaired the consumer. But a repaired consumer does NOT discharge the historical obligation. The authoritative result comes from Step 1.

**Why this matters — concrete example:**
```text
Parent:    export function f(x: number): void    |  Consumer: f(42)
Candidate: export function f(x: string): void    |  Consumer: f("42")

Step 1 (authoritative): f(42) → f(x: string)
  historicalArg = number, candidateParam = string
  number ASSIGNABLE_TO string? NO → INCOMPATIBLE

Step 2 (informational): f("42") → f(x: string)
  candidateArg = string, candidateParam = string → COMPATIBLE

Authoritative result: INCOMPATIBLE (the historical relationship broke)
Co-evolution evidence: candidate was repaired
```

### 7.4 Snapshot Isolation During Evaluation

**Critical invariant:** Phase 4 MUST NOT:

- Use a parent `ts.Symbol` to index into a candidate `TypeChecker`.
- Use a candidate source file with a parent `TypeChecker`.
- Compare `ts.Type` objects from different programs by reference.
- Use compiler-internal symbol IDs (`symbol.id`) across programs.

All cross-snapshot comparison operates through canonical `TypeScriptTypeIR`. The flow is:

```text
Parent TypeChecker → extract → TypeScriptTypeIR_parent
Candidate TypeChecker → extract → TypeScriptTypeIR_candidate
                                      ↓
                           Relation Engine (pure over IR)
                                      ↓
                              TypeRelationResult
```

---

## 8. Compatibility Witnesses and Proof Trees (R2-corrected)

### 8.1 Incompatibility Witness Schema

Every `INCOMPATIBLE` result MUST include a deterministic, reviewable witness:

```typescript
interface IncompatibilityWitness {
  witnessId: string;                    // Deterministic hash of witness content
  consumerLocation: WitnessLocation;    // Consumer source file, line, column
  targetDeclaration: WitnessLocation;   // Target declaration source file, line, column
  semanticRelation: RelationKind;       // The relation that failed
  position: WitnessPosition;            // Where in the signature the failure occurred
  parentType: TypeDisplay;              // What the parent type was
  candidateType: TypeDisplay;           // What the candidate type is
  failedRelation: string;               // Human-readable description of the exact failure
  evidenceChain: string[];              // Deterministic evidence IDs from proof tree
}
```

### 8.2 Witness Determinism (R2-corrected)

Witness IDs MUST be deterministic: computed from the SHA-256 hash of the **complete canonical proposition**, including:
- Consumer occurrence ID (from Phase 3).
- Target declaration identity ID (from Phase 3).
- Failed relation kind.
- Position descriptor.
- Source Type IR content hash (`irContentHash`).
- Target Type IR content hash (`irContentHash`).
- Effective policy (strictFunctionTypes, strictNullChecks).

Display strings are NOT included in the hash (they are for human readability). Two clean runs on the same inputs MUST produce byte-identical witness IDs.

### 8.3 Proof Tree Schema (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 15):** The R1 spec did not specify rule premises, obligation coverage, or supported relation kinds completely. Phase 4 R2 specifies that every proof tree node MUST include the rule's preconditions and the obligations it discharges.

```typescript
interface TypeRelationResult {
  status: RelationStatus;               // COMPATIBLE | INCOMPATIBLE | UNDECIDABLE
  relation: RelationKind;               // The semantic relation checked
  rule: RelationRuleId;                 // The rule that produced this result
  rulePremises: RulePremise[];          // Preconditions that were verified for this rule to fire
  dischargedObligations: string[];      // Obligation IDs this node discharges
  adapterId: string;                    // 'typescript-v1'
  adapterVersion: string;               // Adapter version
  ruleNamespace: string;                // 'typescript-compatibility-v1'
  source: TypeScriptTypeIR;             // Left operand (canonical IR)
  target: TypeScriptTypeIR;             // Right operand (canonical IR)
  effectivePolicy: EffectivePolicy;     // strictFunctionTypes, strictNullChecks values
  children: TypeRelationResult[];       // Sub-proofs for structural/recursive types
  varianceStack?: VarianceFrame[];      // Variance context when relevant
  witness?: IncompatibilityWitness;     // Present iff status === INCOMPATIBLE
  blockers: RelationBlocker[];          // Present iff status === UNDECIDABLE
  anyDependency: boolean;               // True if this node or any child depends on `any`
}

interface RulePremise {
  premiseId: string;
  description: string;
  verified: boolean;
}

interface EffectivePolicy {
  strictFunctionTypes: boolean;
  strictNullChecks: boolean;
}
```

### 8.4 Relation Kinds (R2-corrected)

```typescript
type RelationKind =
  | 'ASSIGNABLE_TO'
  | 'IDENTICAL_TO'                     // Required for invariant positions (§5.2.5)
  | 'PARAMETER_ACCEPTS_ARGUMENT'
  | 'RETURN_SATISFIES_CONTEXT'
  | 'CALLBACK_PARAMETER_SAFE'
  | 'CALLBACK_RETURN_SAFE'
  | 'PROPERTY_READ_SAFE'
  | 'PROPERTY_WRITE_SAFE'
  | 'TYPE_ARGUMENT_SATISFIES_CONSTRAINT'
  | 'ARITY_SATISFIED'
  | 'OVERLOAD_SELECTION_VALID'
  | 'STRUCTURAL_PROPERTY_COMPATIBLE'
  | 'INDEX_SIGNATURE_COMPATIBLE'
  | 'CALLABLE_SIGNATURE_COMPATIBLE'
  | 'CONSTRUCT_SIGNATURE_COMPATIBLE'
  | 'MEMBER_ORIGIN_VERIFIED'
  | 'POLYMORPHIC_FUNCTION_ASSIGNABLE';  // For generic value references
```

### 8.5 Compatibility Evidence Schema

Every `COMPATIBLE` result MUST include positive proof evidence:

```typescript
interface CompatibilityProofEvidence {
  evidenceId: string;                   // SHA-256 of complete canonical proposition (see §8.6)
  consumerMappingId: string;            // Phase 3 consumer mapping
  parentOccurrenceId: string;           // Phase 3 parent occurrence ID
  targetMappingId: string;              // Phase 3 target mapping
  proofTree: TypeRelationResult;        // Complete proof tree (all leaves COMPATIBLE, all UnsupportedTypeIR absent)
  ruleChain: RelationRuleId[];          // Ordered list of rules that fired
  anyDependencyCount: number;           // MUST be 0 for COMPATIBLE (R2 policy)
  specialization: SpecializedUsageContract<TypeScriptUsagePayload>;
  effectivePolicy: EffectivePolicy;
}
```

### 8.6 Evidence ID Computation (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 16):** The R1 spec computed proof IDs from mapping IDs and rule chains, omitting operand types and configuration. Phase 4 R2 includes the complete canonical proposition:

```text
evidenceId = SHA256(
  consumerMappingId |
  parentOccurrenceId |
  targetMappingId |
  source.irContentHash |
  target.irContentHash |
  relation |
  effectivePolicy.strictFunctionTypes |
  effectivePolicy.strictNullChecks |
  ruleChain.join(',')
)
```

### 8.7 Proof Validity Gate (R2)

In Phase 4 mode, `phase4Evidence` is **mandatory**, not optional. A `CompatibilityResult` with `status: 'COMPATIBLE'` and absent `phase4Evidence` MUST be treated as `UNDECIDABLE` by the authority integration layer. Legacy status-only results from the existing `TypeScriptCompatibility` evaluator retain their existing behavior (they already return `UNDECIDABLE` for unsupported cases); Phase 4 replaces, not supplements, the existing evaluator for obligations it handles.

---

## 9. Proof Boundaries — Mandatory `UNDECIDABLE` Cases

Phase 4 MUST return `UNDECIDABLE` (never `COMPATIBLE`) in the following cases. This section is **normative**. Implementations that suppress `UNDECIDABLE` for any of these cases are non-conformant.

### 9.1 Unsupported TypeScript Constructs (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 11):** Canonical equality (R0) MUST NOT bypass these blockers. If either operand contains an `UnsupportedTypeIR` node, R0 does not fire (see §6.3 precondition). The following table is the definitive list of constructs that produce `UNDECIDABLE`:

| Construct | Blocker ID |
|-----------|-----------|
| Conditional types with non-concrete check type | `CONDITIONAL_TYPE_NOT_REDUCIBLE` |
| Mapped types with open/unbounded key space | `MAPPED_TYPE_OPEN_KEY_SPACE` |
| Indexed access with unknown key | `INDEXED_ACCESS_KEY_UNKNOWN` |
| Template literal with open interpolation pattern | `TEMPLATE_LITERAL_OPEN_PATTERN` |
| Type IR node budget exceeded | `TYPE_IR_BUDGET_EXCEEDED` |
| `infer` capture in conditional types | `INFER_CAPTURE_NOT_SUPPORTED` |
| Distributive conditional over non-union | `CONDITIONAL_DISTRIBUTIVITY_UNDECIDABLE` |
| Namespace merging with value/type overlap | `NAMESPACE_MERGE_UNDECIDABLE` |
| Declaration merging with conflicting shapes | `DECLARATION_MERGE_UNDECIDABLE` |
| `UnsupportedTypeIR` node in either operand | `TYPE_IR_EXTRACTION_UNSUPPORTED` |
| Intersection expansion not structurally representable | `INTERSECTION_EXPANSION_UNSUPPORTED` |

### 9.2 Incomplete Compiler Information

| Condition | Blocker ID |
|-----------|-----------|
| `TypeChecker.getTypeAtLocation()` returns error type | `CHECKER_TYPE_ERROR` |
| `TypeChecker.getResolvedSignature()` returns undefined | `OVERLOAD_SELECTION_UNAVAILABLE` |
| Generic inference fails in candidate world | `GENERIC_BINDING_UNAVAILABLE` |
| Contextual type unavailable | `CONTEXTUAL_TYPE_UNAVAILABLE` |
| Source file not found in program | `SOURCE_FILE_MISSING` |
| Compiler diagnostic at consumer site | `CONSUMER_HAS_COMPILE_ERROR` |

### 9.3 Unresolved Symbols

| Condition | Blocker ID |
|-----------|-----------|
| Consumer's referenced symbol is unresolved | `CONSUMER_SYMBOL_UNRESOLVED` |
| Declaration symbol has no type information | `DECLARATION_TYPE_UNAVAILABLE` |
| Imported symbol cannot be resolved | `IMPORT_RESOLUTION_FAILED` |
| Cross-project reference unavailable | `CROSS_PROJECT_DECLARATION_UNAVAILABLE` |

### 9.4 Missing Declarations

| Condition | Blocker ID |
|-----------|-----------|
| Target declaration removed from candidate | `TARGET_DECLARATION_REMOVED` |
| Consumer's binding target removed | `CONSUMER_BINDING_REMOVED` |

### 9.5 `any` Dependency (R2)

| Condition | Blocker ID |
|-----------|-----------|
| `any` in source position (consumer historical arg) | `ANY_DEPENDENCY_SOURCE` |
| `any` in target position (candidate parameter/return) | `ANY_DEPENDENCY_TARGET` |
| `any` in return position (candidate return) | `ANY_DEPENDENCY_RETURN` |
| `any` in both positions | `ANY_DEPENDENCY_BOTH` |

No exceptions: `any`-to-`any` produces `UNDECIDABLE` with `ANY_DEPENDENCY_BOTH`.

### 9.6 Historical Reconstruction Failures (R3-corrected)

| Condition | Blocker ID |
|-----------|-----------|
| Changed consumer's parent AST unlocatable | `HISTORICAL_EXPECTATION_UNRECOVERABLE` |
| Return value has downstream uses, candidate return not subtype of parent | `RETURN_OBLIGATION_REQUIRES_DOWNSTREAM_ANALYSIS` |
| Return obligation cannot be determined | `RETURN_OBLIGATION_UNDETERMINED` |
| Polymorphic function reference requires quantified proof | `POLYMORPHIC_FUNCTION_REFERENCE_UNSUPPORTED` |
| Omitted historical consumer in canonicalOccurrences | `OMITTED_HISTORICAL_CONSUMER` |
| Excluded-site identity verification uncertain or failed | `EXCLUDED_SITE_IDENTITY_UNVERIFIED` |

### 9.7 Structural Typing Limitations (R2)

| Condition | Blocker ID |
|-----------|-----------|
| Private/protected member origin unverifiable | `NOMINAL_MEMBER_ORIGIN_UNVERIFIABLE` |
| Freshness status unverifiable for argument with excess properties | `FRESHNESS_STATUS_UNVERIFIABLE` |
| Unguarded recursive cycle (guard depth = 0) | `UNGUARDED_RECURSIVE_CYCLE` |
| Vacuous recursive cycle with no base members | `VACUOUS_RECURSIVE_CYCLE` |

### 9.8 Configuration and Compiler

| Condition | Blocker ID |
|-----------|-----------|
| Material configuration change | `CONFIGURATION_CHANGE_UNSUPPORTED` |
| Compiler version mismatch affecting type system | `COMPILER_VERSION_UNSUPPORTED` |

### 9.9 Other

| Condition | Blocker ID |
|-----------|-----------|
| Consumer AST node cannot be located | `CONSUMER_AST_UNRESOLVABLE` |
| TypeChecker runtime exception | `CHECKER_RUNTIME_FAILURE` |
| Consumer identity ambiguous across versions | `CONSUMER_IDENTITY_AMBIGUOUS` |
| Ambient type relation unsupported | `AMBIENT_TYPE_RELATION_UNSUPPORTED` |
| Work budget exceeded | `WORK_BUDGET_EXCEEDED` |
| Cycle depth exceeded without demonstrated cycle | `DEPTH_BUDGET_EXCEEDED` |
| Type position variance undecidable | `TYPE_POSITION_VARIANCE_UNDECIDABLE` |
| Overload selection unavailable | `OVERLOAD_SELECTION_UNAVAILABLE` |
| Callback variance context unavailable | `CALLBACK_VARIANCE_UNSUPPORTED` |
| Inference chain depth exceeded | `INFERENCE_CHAIN_DEPTH_EXCEEDED` |

### 9.10 Blocker Schema

```typescript
interface RelationBlocker {
  blockerId: string;                    // From the enumerated blocker vocabulary
  consumerLocation?: WitnessLocation;   // Where the blocker was encountered
  ruleAttempted?: RelationRuleId;       // Which rule was being evaluated
  sourceIRContentHash?: string;         // IR content hash at the point of failure
  targetIRContentHash?: string;         // IR content hash at the point of failure
  snapshot: 'PARENT' | 'CANDIDATE';     // Which snapshot the blocker relates to
  detail: string;                       // Human-readable explanation
}
```

---

## 10. Authority Integration (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 14):** The R1 spec did not fully define the lifecycle-to-authority projection, occurrence-key selection, or coverage checks. Phase 4 R2 defines the complete mapping.

### 10.1 Evidence Flow

```text
Phase 2 (DualTypeScriptProgramBuilder)
  → parent TypeScriptProgramBuildResult
  → candidate TypeScriptProgramBuildResult
  → DualAnalysisUniverse

Phase 3 (TypeScriptCrossVersionIdentityAnalyzer)
  → CrossVersionIdentityBundle (FROZEN — Phase 4 does NOT modify)
    → targetMappings: CrossVersionSymbolMapping[]
    → consumerMappings: CrossVersionConsumerMapping[]

Phase 4 (SemanticCompatibilityEngine)  ← THIS SPECIFICATION
  → Phase4CompatibilityBundle (SEPARATE from Phase 3 evidence)
    → consumerResults: Map<string, Phase4ConsumerResult>
    → proofTrees: Map<string, TypeRelationResult>
    → witnesses: IncompatibilityWitness[]
    → blockerSummary: RelationBlocker[]

Pipeline orchestrator maps Phase 4 evidence → compatibilityResults for VerdictAuthority

VerdictAuthority.evaluateProof(evidence)
  → ProofResult { verdict, auditTrace }
```

### 10.2 Lifecycle-to-Authority Projection

The authority's `CompleteProofEvidence.canonicalOccurrences` contains `UsageSite[]` entries, keyed by `usageSiteId`. Phase 3's consumer mappings use `parentOccurrenceId` and `candidateOccurrenceId`. The integration layer MUST map between these:

**Key selection:** The `compatibilityResults` map key is the `usageSiteId` from the `UsageSite` in `canonicalOccurrences`. The integration layer MUST match each Phase 3 `CrossVersionConsumerMapping` to its corresponding `UsageSite` entry.

**Matching rule:** A `CrossVersionConsumerMapping` with `parentOccurrenceId = X` maps to the `UsageSite` whose `usageSiteId` corresponds to occurrence `X` in the authority's `canonicalOccurrences` array. The pipeline orchestrator that constructs `canonicalOccurrences` (currently [PipelineB.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/pipelines/PipelineB.ts)) MUST ensure this correspondence is deterministic.

### 10.3 Historical Coverage Reconciliation & Authority-Consumed Blocking Paths (R3-corrected)

> [!IMPORTANT]
> **Correction from R2 (Finding 14):** `VerdictAuthority` is frozen. It only inspects `canonicalOccurrences`, `closures`, `semanticScope`, and `compatibilityResults`. If an omitted historical consumer is not in `canonicalOccurrences`, or if an excluded site with failed identity verification is skipped via `continue` (lines 151–154), `VerdictAuthority` can unsoundly return `PRESERVED`.
>
> Phase 4 R3 defines **mandatory bidirectional coverage reconciliation** and the exact **authority-consumed blocking paths** for every failure mode:

#### 10.3.1 Bidirectional Coverage Reconciliation

The integration layer MUST reconcile historical consumers across three sets:
- $H_{\text{discovered}}$: All historical consumers discovered in the parent program (from Phase 3 consumer discovery).
- $O_{\text{canonical}}$: The `UsageSite[]` array in `CompleteProofEvidence.canonicalOccurrences`.
- $R_{\text{phase4}}$: The entries in `Phase4CompatibilityBundle.consumerResults`.

#### 10.3.2 Omitted Historical Obligations (Blocking Path)

If any historical consumer $h \in H_{\text{discovered}}$ exists in the parent snapshot but is **missing from $O_{\text{canonical}}$** (e.g. upstream pipeline omission, filtering bug, or occurrence ID mismatch):
The integration layer MUST prevent `VerdictAuthority` from reaching `PRESERVED`. It executes BOTH of the following fail-closed protections:
1. **Canonical Occurrence Injection:** Inject a synthetic `UsageSite` for $h$ into `canonicalOccurrences` with:
   - `usageSiteId = h.occurrenceId`
   - `evaluationStatus = 'EVALUABLE'`
   - `identityResult = 'IDENTITY_UNCERTAIN'`
   - Add to `compatibilityResults`: `compatibilityResults.set(h.occurrenceId, { status: 'UNDECIDABLE', reason: 'OMITTED_HISTORICAL_CONSUMER', phase4Evidence: ... })`
   This forces `VerdictAuthority` to stop at gate `IDENTITY` (`UNCERTAIN_IDENTITY` → `UNKNOWN`) and gate `COMPATIBILITY` (`UNDECIDABLE_COMPATIBILITY` → `UNKNOWN`).
2. **Semantic Scope Tripwire:** Set `evidence.semanticScope.unsupportedRelationshipPossible = true`. This forces `VerdictAuthority` to fail-closed at gate `SEMANTIC_SCOPE` (`UNSUPPORTED_SEMANTIC_SCOPE` → `UNKNOWN`), ensuring even if canonical occurrences were bypassed, the verdict remains `UNKNOWN`.

#### 10.3.3 Failed Excluded-Site Identity Verification (Blocking Path)

`VerdictAuthority` (lines 151–154) explicitly skips occurrences marked `EXCLUDED_RE_EXPORTER` or `EXCLUDED_REMOVED_VIA_BINDING`:
```typescript
if (site.evaluationStatus === 'EXCLUDED_RE_EXPORTER' || site.evaluationStatus === 'EXCLUDED_REMOVED_VIA_BINDING') {
  continue; // Skips compatibility check!
}
```
Therefore, an occurrence MUST NEVER be given an `EXCLUDED_*` status unless its exclusion identity and downstream re-export safety have been proven with 100% certainty in Phase 3.
If an excluded re-exporter or removed binding has **failed, ambiguous, or unverifiable identity** (or if its candidate target cannot be resolved):
1. The integration layer MUST NOT set `evaluationStatus = 'EXCLUDED_RE_EXPORTER'`.
2. It MUST set `evaluationStatus = 'EVALUABLE'` with `identityResult = 'IDENTITY_UNCERTAIN'`.
3. It MUST set `compatibilityResults.set(site.usageSiteId, { status: 'UNDECIDABLE', reason: 'EXCLUDED_SITE_IDENTITY_UNVERIFIED', phase4Evidence: ... })`.
4. This ensures `VerdictAuthority` does NOT skip the site via `continue`, but halts fail-closed at gate `IDENTITY` (`UNCERTAIN_IDENTITY` → `UNKNOWN`).

#### 10.3.4 Global Blockers & Universe Mismatches (Blocking Path)

If Phase 4 encounters a global blocker that cannot be tied to an individual evaluable usage site (e.g. cross-project reference failure, candidate declaration missing, cycle budget failure, or unlocatable parent AST):
The integration layer MUST:
1. Set `evidence.semanticScope.unsupportedRelationshipPossible = true`.
2. Record the failure in `evidence.closures.valueReference` (or the relevant closure) so that `isClosureComplete()` returns `false`.
This guarantees `VerdictAuthority` fails-closed at gate `CLOSURE_COMPLETENESS` or `SEMANTIC_SCOPE`.

#### 10.3.5 Evaluable Coverage Verification

For all sites remaining in `canonicalOccurrences` with `evaluationStatus === 'EVALUABLE'`:
1. Every site MUST have a matching result in `compatibilityResults`. If missing → inject `{ status: 'UNDECIDABLE', reason: 'PHASE4_COVERAGE_GAP', phase4Evidence: ... }`.
2. No orphan results: `compatibilityResults` keys must match `canonicalOccurrences` sites.

### 10.4 Extended `CompatibilityResult` (R2-corrected)

```typescript
type CompatibilityResult =
  | { status: 'COMPATIBLE'; reason: null; phase4Evidence: CompatibilityProofEvidence }
  | { status: 'INCOMPATIBLE'; reason: CompatibilityReason; phase4Evidence: IncompatibleEvidence }
  | { status: 'UNDECIDABLE'; reason: CompatibilityReason | null; phase4Evidence: UndecidableEvidence };
```

> [!IMPORTANT]
> **Correction from R1 (Finding 15):** `phase4Evidence` is NOT optional in Phase 4 mode. When Phase 4 is active, every `CompatibilityResult` MUST include `phase4Evidence`. The authority gates check `status` alone (they are frozen), but the Phase 4 integration layer MUST NOT produce a `COMPATIBLE` status without a valid proof tree. A result with `status: 'COMPATIBLE'` and invalid or absent `phase4Evidence` MUST be converted to `UNDECIDABLE` before being placed in `compatibilityResults`.

### 10.5 Phase 3 Evidence Preservation (R2)

> [!IMPORTANT]
> **Correction from R1 (Finding 17):** The R1 spec instructed the pipeline orchestrator to rewrite the frozen Phase 3 `phaseOutcome` field. Phase 4 R2 corrects this:

Phase 4 MUST NOT modify the `CrossVersionIdentityBundle` or its `phaseOutcome` field. Phase 3's `phaseOutcome: { verdict: 'UNKNOWN', reason: 'RELATION_ENGINE_NOT_IMPLEMENTED' }` accurately reflects Phase 3's own output.

Phase 4's outcome is recorded **separately** in the artifact:
- In the `Phase4ArtifactExtension.semanticCompatibility` field (§11.1).
- In the `compatibilityResults` map provided to `VerdictAuthority`.

The artifact schema records both Phase 3's outcome (unchanged) and Phase 4's outcome (new field). The `VerdictAuthority` produces the final verdict from the `compatibilityResults` map.

---

## 11. Canonical Artifact Extension

### 11.1 Phase 4 Artifact Fields

The existing `Phase1Artifact` from [artifact.ts](file:///e:/sajimora-v32/scripts/sajimora/artifact.ts) is extended with Phase 4 evidence:

```typescript
interface Phase4ArtifactExtension {
  semanticCompatibility?: {
    schemaVersion: 'SAJIMORA_COMPATIBILITY_EVIDENCE_V1';
    engineVersion: string;
    evaluatedConsumers: Phase4ConsumerArtifact[];
    witnesses: SerializedWitness[];
    blockerSummary: SerializedBlocker[];
    typeIRStats: {
      totalNodesExtracted: number;
      unsupportedNodes: number;
      cycleBackreferencesUsed: number;
      maxDepthReached: number;
    };
    proofStats: {
      compatibleCount: number;
      incompatibleCount: number;
      undecidableCount: number;
      anyDependencyUndecidableCount: number;
    };
    phase4Outcome: {
      allConsumersEvaluated: boolean;
      coverageGaps: string[];
    };
  };
}
```

### 11.2 Artifact Determinism Requirements

Phase 4 artifact data MUST be:

1. **Language-neutral envelope** — all TypeScript-specific IR is wrapped in `LanguageContractIR` envelopes within the `packages/analysis` module, NOT in `packages/core` (see §19.1).
2. **Deterministic** — two clean runs on the same commits produce byte-identical output.
3. **Repository-relative** — all file paths relative to the repository root.
4. **Stable across clean repeated runs** — no execution-order dependencies.
5. **Free from absolute snapshot paths** — canonicalized before serialization.
6. **Free from timestamps** — no `Date.now()` or similar in evidence.
7. **Free from compiler object IDs** — no `ts.Symbol.id`, `ts.Type.id`, or `ts.Node.id`.
8. **Free from temporary paths** — no `/tmp/`, `AppData/Local/Temp/`, etc.

### 11.3 Stable Evidence IDs (R2-corrected)

See §8.6 for evidence ID computation. All IDs include operand IR content hashes and effective policy.

### 11.4 Deterministic Array Ordering (R2-corrected)

All arrays in Phase 4 artifacts MUST be sorted by their natural deterministic key. **Sort keys MUST be semantically unambiguous** — display-based sorts are supplemented with content hashes to break ties:

| Array | Primary Sort Key | Tie-Breaker |
|-------|-----------------|-------------|
| `evaluatedConsumers` | `consumerMappingId` | N/A (IDs are unique) |
| `witnesses` | `witnessId` | N/A |
| `blockerSummary` | `blockerId` | N/A |
| `proofTree.children` | `(relation, source.irContentHash, target.irContentHash)` | N/A |
| Union members in Type IR | `irContentHash` | N/A |
| Pure non-callable intersection members | `irContentHash` | N/A |
| Callable/mixed intersection members | Declaration ordinal / syntax order | MUST NOT be sorted by hash |
| Object properties in Type IR | `propertyName` | Property type `irContentHash` |
| Overloads in CallableTypeIR | Declaration ordinal | N/A (ordinals are unique per declaration) |

---

## 12. Performance and Resource Constraints (R2-corrected)

### 12.1 Design Principles

Phase 4 MUST NOT re-analyze the entire repository for every consumer. The architecture enables:

1. **Scoped evaluation** — only evaluable consumers (per §3.3) are processed.
2. **Type IR caching** — extracted Type IR is cached per snapshot and canonical extraction key.
3. **Relation memoization** — relation results are cached per complete key (see §12.2).
4. **Lazy proof expansion** — human-readable rendering is generated on demand, not during analysis.

### 12.2 Snapshot-Local Caches (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 13):** The R1 spec's cache keys omitted instantiation arguments and policy state. Phase 4 R2 corrects this:

| Cache | Key | Scope | Notes |
|-------|-----|-------|-------|
| Type IR extraction | `(snapshot, symbolIdentityId, declarationOrdinal, instantiationArgHashes[])` | Per-snapshot | Distinct instantiations (`Box<string>` vs `Box<number>`) produce distinct cache entries |
| Signature extraction | `(snapshot, signatureAnchor, instantiationArgHashes[])` | Per-snapshot | Same |
| Relation result | `(source.irContentHash, target.irContentHash, relation, effectivePolicy)` | Cross-snapshot (IR is canonical) | Policy includes strictFunctionTypes and strictNullChecks |
| Overload resolution | `(snapshot, callSiteOccurrenceId)` | Per-snapshot | One resolution per call site per snapshot |

Caches MUST NOT persist across analysis runs. Cache keys MUST NOT include compiler object IDs.

### 12.3 Resource Bounds (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 12):** The R1 spec treated depth limits as recursion detection, allowing depth exhaustion to create backreference tokens. This is unsound: two finite types can differ at depth 51, and replacing their tails with matching tokens hides that difference. Phase 4 R2 corrects this:

| Resource | Bound | Exceeded Action |
|----------|-------|----------------|
| Type IR nodes per root extraction | 10,000 | `UNDECIDABLE` — `TYPE_IR_BUDGET_EXCEEDED` |
| Relation engine depth | 100 | `UNDECIDABLE` — `DEPTH_BUDGET_EXCEEDED` (NOT a backreference) |
| Deterministic work units per consumer | 500,000 | `UNDECIDABLE` — `WORK_BUDGET_EXCEEDED` |
| Union/intersection members | 1,000 | `UNDECIDABLE` — `UNION_SIZE_EXCEEDED` |
| Mapped type finite key expansion | 500 | `UNDECIDABLE` — `MAPPED_TYPE_OPEN_KEY_SPACE` |
| Proof tree nodes per consumer | 50,000 | `UNDECIDABLE` — `PROOF_COMPLEXITY_EXCEEDED` |

**Cycle Detection & Coinductive Proof (R3-corrected):**

> [!IMPORTANT]
> **Correction from R2 (Finding 12):** Re-encountering a type pair does not automatically establish proof. A coinductive assumption is valid if and only if:
> 1. The full obligation state matches identically (types, relation kind, variance, policy).
> 2. There is strictly guarded structural progress between the stack entry and the revisit (contractiveness).
> 3. All non-cyclic obligations in the unfolding are proven compatible.

A backreference/cycle assumption is permitted ONLY under all of the following conditions:

1. **Exact State Key Match:** The current obligation matches an ancestor frame on `context.evaluationStack` across the full 5-tuple:
   `cycleKey = (source.irContentHash, target.irContentHash, relationKind, policyContentHash, varianceDirection)`
   Re-encountering the same types under a different relation kind (e.g. `ASSIGNABLE_TO` vs `IDENTICAL_TO`), a different variance direction, or different strictness flags does NOT match and MUST be evaluated independently.

2. **Guarded Structural Progress Requirement (Contractiveness):**
   Between the ancestor stack frame and the current frame, at least one structural type constructor MUST have been unwrapped (`structuralGuardDepth >= 1`, e.g. property access, array element, or function parameter/return).
   If `structuralGuardDepth === 0` (e.g. looping through transparent type aliases without peeling a constructor): this is an **unguarded loop**, not a productive coinductive proof. Phase 4 MUST emit `UNDECIDABLE` with `UNGUARDED_RECURSIVE_CYCLE`.

3. **Coinductive Hypothesis & Proof Discharge:**
   - When a valid guarded cycle is detected, the leaf node is recorded as `rule: 'COINDUCTIVE_CYCLE_ASSUMPTION'` referencing the ancestor `frameId`.
   - This assumption is a conditional hypothesis: it discharges to `COMPATIBLE` at the ancestor root if and only if **all non-cyclic child obligations** of that recursive type constructor are proven `COMPATIBLE`.
   - If any non-cyclic child is `INCOMPATIBLE`, the coinductive assumption fails and the entire relation is `INCOMPATIBLE`.
   - If any non-cyclic child is `UNDECIDABLE`, the relation is `UNDECIDABLE`.
   - If a recursive type has NO base/non-cyclic members (e.g. empty or purely self-referential without data constructors), it cannot prove preservation and emits `UNDECIDABLE` with `VACUOUS_RECURSIVE_CYCLE`.

Depth exhaustion WITHOUT a demonstrated cycle produces `UNDECIDABLE` (`DEPTH_BUDGET_EXCEEDED`), never a backreference.

**Wall-Clock Timeout:**

> [!IMPORTANT]
> **Correction from R1 (Finding 16):** Wall-clock timeouts are non-deterministic. Phase 4 R2 uses deterministic work budgets (counted operations) instead. Wall-clock timeouts are permitted only as an **execution safety net** — they abort the analysis run entirely (not per-consumer) and report `INCOMPLETE_EXECUTION`, not a semantic result. A wall-clock abort does NOT produce `UNDECIDABLE` evidence; it produces an infrastructure failure.

### 12.4 Correctness Over Performance

No correctness rule MAY be weakened to meet a performance target. If performance bounds are exceeded, the result is `UNDECIDABLE` with a named blocker — never `COMPATIBLE` or `INCOMPATIBLE`.

---

## 13. Test Strategy

### 13.1 Implementation-Grade Test Matrix

Each test case specifies:
- Input: parent declaration, candidate declaration, consumer code.
- Expected Phase 4 result: `COMPATIBLE`, `INCOMPATIBLE`, or `UNDECIDABLE`.
- Expected proof structure (for `COMPATIBLE` and `INCOMPATIBLE`).
- Expected blocker (for `UNDECIDABLE`).

### 13.2 Required Test Cases (R2-corrected)

> [!IMPORTANT]
> **Corrections from R1 (Findings 2, 3):** Test cases 11, 12, 13, and 22 were corrected. Cases for changed-consumer dual evaluation, any-dependency, and structural completeness were added.

| # | Category | Test Case | Expected Result |
|---|----------|-----------|----------------|
| 1 | Parameters | Unchanged compatible parameter | `COMPATIBLE` |
| 2 | Parameters | Parameter type narrowing (string → "hello") | `INCOMPATIBLE` (consumer passes general string) |
| 3 | Parameters | Parameter type widening (number → number \| string) | `COMPATIBLE` (historical `number` arg accepted by `number \| string`) |
| 4 | Returns | Candidate return subtype of parent return | `COMPATIBLE` when typed binding or discarded; see Case 35 for inferred binding |
| 5 | Returns | Candidate return widens parent return (number → number \| string) | `INCOMPATIBLE` when historical requirement is `number` |
| 6 | Optional | Required → optional | `COMPATIBLE` |
| 7 | Optional | Optional → required | `INCOMPATIBLE` (consumer omits argument) |
| 8 | Required | New required parameter added | `INCOMPATIBLE` (arity check fails) |
| 9 | Required | Required parameter removed | `COMPATIBLE` (if consumer's args still accepted) |
| 10 | Rest | Rest parameter type change | Depends on consumer's trailing argument types |
| 11 | Callbacks | Callback parameter widening (Dog→Animal) under strict | `INCOMPATIBLE` (consumer's callback `(Dog)=>void` not assignable to `(Animal)=>void` under contravariance) |
| 12 | Callbacks | Callback parameter narrowing (Animal→Dog) under strict | `COMPATIBLE` (consumer's callback `(Animal)=>void` assignable to `(Dog)=>void` under contravariance) |
| 13 | Callbacks | Callback argument supplied to method | Directional check: actual callback value must satisfy parameter contract (no reverse check); parameter evaluated under strictFunctionTypes contravariance |
| 14 | Overloads | Overload added — candidate selection unchanged | `COMPATIBLE` |
| 15 | Overloads | Overload added — candidate selection changes | Depends on new selection's compatibility |
| 16 | Overloads | Selected overload removed, no candidate overload accepts | `INCOMPATIBLE` |
| 17 | Overloads | Overload reorder changes selection | Depends on candidate-selected overload's return type |
| 18 | Generics | Generic constraint widening | `COMPATIBLE` |
| 19 | Generics | Generic constraint narrowing | `INCOMPATIBLE` (consumer's type arg rejected) |
| 20 | Generics | Generic default change — recomputed inference differs | Depends on recomputed instantiation |
| 21 | Generics | Generic default addition changes inference | Recompute and evaluate |
| 22 | Unions | Parameter union narrowing (string\|number → string) | `INCOMPATIBLE` (consumer's historical `number` arg rejected) |
| 23 | Unions | Parameter union widening (string → string\|number) | `COMPATIBLE` (historical `string` arg accepted) |
| 24 | Intersections | Intersection member added (parameter position) | `INCOMPATIBLE` (consumer must provide more) |
| 25 | Intersections | Intersection member added (return position) | `COMPATIBLE` (return provides more) |
| 26 | Literals | Literal type narrowed from string to "specific" | `INCOMPATIBLE` (consumer passes general string) |
| 27 | Literals | Literal type widened from "specific" to string | `COMPATIBLE` (consumer passes "specific") |
| 28 | `any` | Parameter changed to `any` | `UNDECIDABLE` — `ANY_DEPENDENCY_TARGET` |
| 29 | `any` | Parent any, candidate any (same position) | `UNDECIDABLE` — `ANY_DEPENDENCY_BOTH` (no any identity exception) |
| 30 | `unknown` | Parameter changed to `unknown` | `COMPATIBLE` |
| 31 | `unknown` | Return changed to `unknown` | `INCOMPATIBLE` (consumer expects specific) |
| 32 | `never` | Return changed to `never` | `COMPATIBLE` (bottom type) |
| 33 | Changed consumer | f(number)→f(string) with repaired consumer | `INCOMPATIBLE` (historical obligation: number→string fails) |
| 34 | Changed consumer | Historical AST unlocatable | `UNDECIDABLE` — `HISTORICAL_EXPECTATION_UNRECOVERABLE` |
| 35 | Return obs. | Inferred return with downstream mutation/use | `UNDECIDABLE` with `RETURN_OBLIGATION_REQUIRES_DOWNSTREAM_ANALYSIS` unless candidate return IDENTICAL_TO parent |
| 36 | Return obs. | Return value discarded (statement call) | `COMPATIBLE` (return obligation vacuously satisfied) |
| 37 | Structural | Object with required property present | `COMPATIBLE` |
| 38 | Structural | Object missing required property | `INCOMPATIBLE` |
| 39 | Structural | Object with private member from different origin | `INCOMPATIBLE` — `PRIVATE_MEMBER_ORIGIN_MISMATCH` |
| 40 | Structural | Fresh object literal with excess property | `INCOMPATIBLE` — `EXCESS_PROPERTY_REJECTED` |
| 41 | Structural | Object with call signature and properties — all compatible | `COMPATIBLE` (complete decomposition) |
| 42 | Structural | Object with call signature — properties compatible, call signature incompatible | `INCOMPATIBLE` |
| 43 | Readonly | Property changed to readonly; consumer writes | `INCOMPATIBLE` |
| 44 | Unsupported | R0 on two identical UnsupportedTypeIR nodes | `UNDECIDABLE` — R0 does not fire |
| 45 | Cycle | Demonstrated guarded recursive type cycle | `COMPATIBLE` (coinductive guarded progress) |
| 46 | Depth | Non-cyclic type exceeds depth budget | `UNDECIDABLE` — `DEPTH_BUDGET_EXCEEDED` |
| 47 | Coverage | Historical consumer omitted from canonicalOccurrences | `UNDECIDABLE` via injected site + unsupportedRelationshipPossible tripwire |
| 48 | Excluded | Excluded re-exporter with uncertain identity | `UNDECIDABLE` via EVALUABLE + IDENTITY_UNCERTAIN |

### 13.3 False-Positive Adversarial Fixtures (R2-corrected)

| # | Fixture | Why Naive Impl Fails | Expected Result |
|---|---------|---------------------|----------------|
| FP1 | Overload addition changes selection | Assumes addition is safe without checking actual selection | `INCOMPATIBLE` |
| FP2 | Callback parameter widening under strict | Ignores composed variance (contra × contra = co, but the assignability check at the call site is what matters) | `INCOMPATIBLE` |
| FP3 | Return widening passes "no problem detected" | Skips downstream use analysis | `UNDECIDABLE` or `INCOMPATIBLE` |
| FP4 | `any` masks type change | `any` bypasses type checking | `UNDECIDABLE` |
| FP5 | Repaired consumer hides historical break | Candidate-only evaluation claims compatible | `INCOMPATIBLE` |
| FP6 | Parent-inferred generic bindings replayed into candidate | Candidate inference differs | `INCOMPATIBLE` or `UNDECIDABLE` |
| FP7 | Identical UnsupportedTypeIR nodes match via R0 | R0 fires on unsupported nodes | `UNDECIDABLE` |
| FP8 | Two classes with same public shape but different private origins | Structural check ignores private member origins | `INCOMPATIBLE` |
| FP9 | Fresh object literal passes structural width check | Ignores TypeScript excess property rejection | `INCOMPATIBLE` |

### 13.4 False-Negative Adversarial Fixtures

| # | Fixture | Why Naive Impl Fails | Expected Result |
|---|---------|---------------------|----------------|
| FN1 | Union widening in parameter position | Naive checks both directions | `COMPATIBLE` |
| FN2 | Callback parameter narrowing under strict | Confusion about variance composition | `COMPATIBLE` |
| FN3 | Generic constraint widening | Naive compares constraints directly | `COMPATIBLE` |
| FN4 | Optional parameter addition | Naive arity check is too strict | `COMPATIBLE` |
| FN5 | Literal narrowing in return position | Covariant returns mean narrower is compatible | `COMPATIBLE` |

---

## 14. Metamorphic Tests

### 14.1 Required Transformations

The following transformations MUST NOT change Phase 4's semantic classification when program semantics remain equivalent:

| # | Transformation | Invariant |
|---|---------------|-----------|
| M1 | Repository name change | Same classification |
| M2 | Package name change (package.json `name`) | Same classification |
| M3 | Source file rename (with import updates) | Same classification |
| M4 | Symbol rename (with all reference updates) | Same classification |
| M5 | Directory move (with import path updates) | Same classification |
| M6 | Formatting changes (whitespace, semicolons) | Same classification |
| M7 | Comment addition/removal/modification | Same classification |
| M8 | Irrelevant neighboring declaration changes | Same classification (for target's consumers) |
| M9 | Import alias spelling change | Same classification |
| M10 | Declaration location within module (reorder) | Same classification |

---

## 15. Real-Repository Validation

### 15.1 Validation Protocol

Phase 4 MUST be validated against real repositories with real historical commits.

**Requirements:**

1. At least **three unrelated repositories** with different coding styles and frameworks.
2. Each validation case has an **independent oracle** (compiler diagnostic, test failure, breaking-change report) not derived from Sajimora.
3. No single repository serves as the acceptance gate for any semantic rule.
4. Validation cases span: application monorepos, framework projects, utility libraries, schema-heavy libraries.

### 15.2 Anti-Tuning Rule

Rules MUST NOT be tuned to a single benchmark repository. Phase 4 rules are frozen before validation runs.

---

## 16. Determinism Requirements (R2-corrected)

### 16.1 Byte-Identical Artifacts

Two clean runs on the same commits MUST produce byte-identical canonical artifacts.

### 16.2 Normalization Requirements (R4-corrected)

> [!IMPORTANT]
> **Correction from R3 (Astra Blocker 10):** Sorting callable intersection members by `irContentHash` reorders overload signatures and destroys TypeScript's first-match overload resolution semantics. Canonicalization MUST preserve the semantic overload order of callable constituents while remaining deterministic.

| Data | Normalization |
|------|--------------|
| File paths | Repository-relative, forward slashes, no drive letter capitalization variation |
| Union members in Type IR | Sorted by `irContentHash` (commutative) |
| Pure non-callable intersection members in Type IR | Sorted by `irContentHash` (commutative) |
| Callable and mixed intersection members in Type IR | PRESERVED in declaration ordinal / syntactic appearance order (MUST NOT be reordered or sorted by hash; overload order is semantic) |
| Object properties in Type IR | Sorted by property name, tie-broken by property type `irContentHash` |
| Proof tree children | Sorted by `(relation, source.irContentHash, target.irContentHash)` |
| Evidence arrays | Sorted by evidence ID |
| Witness arrays | Sorted by witness ID |
| Blocker arrays | Sorted by blocker ID |
| Consumer results | Sorted by consumer mapping ID |

**Callable Intersection Order Invariant (R4):**
Canonicalization and serialization MUST preserve the exact declaration ordinal / syntactic order of callable intersection members and mixed intersection members with callable constituents. Sorting callable intersection members by content hash or any other permutation is strictly prohibited because TypeScript resolves overloads by first-match order. Determinism is achieved by preserving the fixed declaration ordinal from the AST.

### 16.3 Forbidden Sources of Nondeterminism

- `Map` insertion order (must sort entries before serialization).
- `Set` iteration order (must convert to sorted array).
- Filesystem enumeration order (Phase 2 handles this).
- `Object.keys()` order (must sort keys).
- `Date.now()` or `performance.now()` in evidence.
- `Math.random()` anywhere in semantic path.
- `process.pid` or `os.hostname()` in evidence.
- TypeScript compiler internal symbol/type IDs.
- `WeakMap`/`WeakSet` content in artifacts.
- **Wall-clock time** in any semantic result (work budgets are deterministic).

---

## 17. Forbidden Implementation Shortcuts

| # | Shortcut | Why Prohibited |
|---|----------|---------------|
| S1 | "Compiler says assignable, therefore PRESERVED" | `isAssignableTo()` alone is not a proof |
| S2 | Similarity threshold as compatibility proof | Similarity is not identity or compatibility |
| S3 | Declaration name as identity | Names collide; Phase 3 identity uses AST evidence |
| S4 | First matching overload | TypeScript overload resolution considers all overloads in order |
| S5 | Nearest AST node | Source spans from Phase 3 must be used precisely |
| S6 | Suppressing `UNDECIDABLE` to increase coverage | Coverage is not a goal; correctness is |
| S7 | Treating missing evidence as compatibility | Missing evidence = `UNDECIDABLE`, not `COMPATIBLE` |
| S8 | Treating candidate-added tests as historical consumers | Candidate tests are not backward-preservation consumers |
| S9 | Cross-snapshot compiler symbol identity | `ts.Symbol.id` is program-local |
| S10 | Repository-specific rules | No rule may be conditioned on repository name |
| S11 | Caching verdicts across runs | Cached verdicts are untrusted inputs |
| S12 | String comparison of type displays as proof | Display strings are lossy |
| S13 | Treating `any`-dependent proof as COMPATIBLE | `any` bypasses type checking (R2 policy) |
| S14 | Treating passing tests as compatibility proof | Tests are not exhaustive |
| S15 | Candidate-only evaluation for changed consumers | Does not discharge historical obligation (R2) |
| S16 | Utility type reduction by name | User-defined types with standard names may differ (R2) |
| S17 | Depth limit as recursion evidence | Depth exhaustion ≠ cycle detection (R2) |
| S18 | Searching for "any accepting overload" | Must use candidate-selected overload (R2) |
| S19 | Replaying parent-inferred generic bindings | Candidate inference may differ (R2) |
| S20 | Absence of contextual type as proof return is unobserved | Downstream uses may exist (R2) |

---

## 18. Dependency Graph

### 18.1 Phase 4 Internal Components

```mermaid
graph TD
    A["TypeScriptTypeIRExtractor"] --> B["RelationEngine"]
    C["UsageSpecializer"] --> B
    C --> A
    D["OverloadResolver"] --> C
    E["GenericSpecializer"] --> C
    F["Phase3ConsumerEvidence"] --> C
    G["Phase2DualPrograms"] --> A
    G --> C
    G --> D
    G --> E
    B --> H["WitnessGenerator"]
    B --> I["ProofTreeBuilder"]
    H --> J["Phase4EvidenceAssembler"]
    I --> J
    C --> J
    J --> K["AuthorityIntegrationLayer"]
    K --> L["ArtifactSerializer"]
```

### 18.2 External Dependencies

| Component | Depends On |
|-----------|-----------|
| TypeScriptTypeIRExtractor | Phase 2: `ts.Program`, `ts.TypeChecker` |
| UsageSpecializer | Phase 3: `CrossVersionConsumerMapping`, `CrossVersionSymbolMapping` |
| OverloadResolver | Phase 2: `ts.Program`, `ts.TypeChecker` |
| GenericSpecializer | Phase 2: `ts.Program`, `ts.TypeChecker` |
| AuthorityIntegrationLayer | Phase 0: `VerdictAuthority`, `CompleteProofEvidence` |
| ArtifactSerializer | Phase 1: `Phase1Artifact`, `serializePhase1Artifact` |

---

## 19. Implementation Boundaries (R2-corrected)

### 19.1 New Files/Components (R2-corrected)

> [!IMPORTANT]
> **Correction from R1 (Finding 17):** TypeScript-specific IR types are placed in `packages/analysis`, NOT in `packages/core`. The core package provides language-neutral envelopes (`LanguageContractIR`); the TypeScript-specific IR is an adapter detail.

```text
packages/analysis/src/sajimora/languages/typescript/
  ir/
    TypeScriptTypeIR.ts            [NEW] TypeScriptTypeIR type definitions
    TypeScriptTypeIRExtractor.ts   [NEW] Compiler type → TypeScriptTypeIR extraction
  specialization/
    UsageSpecializer.ts            [NEW] Consumer specialization per usage role
    OverloadResolver.ts            [NEW] Cross-version overload resolution
    GenericSpecializer.ts          [NEW] Generic call-site specialization with candidate-world recomputation
  compatibility/
    RelationEngine.ts              [NEW] Pure Type IR relation engine
    RelationRules.ts               [NEW] Individual rule implementations
    VarianceComposer.ts            [NEW] Mechanical variance composition algebra
    WitnessGenerator.ts            [NEW] Incompatibility witness construction
    ProofTreeBuilder.ts            [NEW] Proof tree construction and serialization

packages/core/src/sajimora/types/
  relation.ts                      [NEW] Language-neutral RelationKind, RelationStatus enums
  witness.ts                       [NEW] Language-neutral witness and blocker interfaces
  proofTree.ts                     [NEW] Language-neutral proof tree interfaces

packages/analysis/src/sajimora/compatibility/
  TypeScriptCompatibility.ts       [MODIFY] Delegate to new RelationEngine for Phase 4 evaluation
  Phase4EvidenceAssembler.ts       [NEW] Assembles Phase 4 evidence bundle
  AuthorityIntegrationLayer.ts     [NEW] Maps Phase 4 evidence to authority-compatible format

packages/analysis/src/sajimora/pipelines/
  PipelineB.ts                     [MODIFY] Integrate Phase 4 evidence into CompleteProofEvidence

scripts/sajimora/
  artifact.ts                      [MODIFY] Add Phase 4 artifact extension schema (preserving Phase 3 phaseOutcome)
```

### 19.2 Existing Files NOT Modified

| File | Reason |
|------|--------|
| [VerdictAuthority.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/authority/VerdictAuthority.ts) | Authority is frozen |
| [TypeScriptCrossVersionIdentity.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/identity/TypeScriptCrossVersionIdentity.ts) | Phase 3 is frozen |
| [DualTypeScriptProgramBuilder.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/programs/DualTypeScriptProgramBuilder.ts) | Phase 2 is frozen |
| [SemanticScopeCalculator.ts](file:///e:/sajimora-v32/packages/core/src/sajimora/compatibility/SemanticScopeCalculator.ts) | Frozen |
| `CrossVersionIdentityBundle.phaseOutcome` | Phase 3 evidence is preserved, not overwritten |

### 19.3 Architectural Conflicts

> [!WARNING]
> **Conflict 1: Single-Program AnalysisContext**
>
> The current [AnalysisContext.ts](file:///e:/sajimora-v32/packages/analysis/src/sajimora/context/AnalysisContext.ts) wraps a single `ts.Program`. Phase 4 requires access to **both** parent and candidate programs simultaneously. Resolution: Phase 4's `UsageSpecializer` receives both `TypeScriptProgramBuildResult` instances directly, bypassing `AnalysisContext` for cross-version work.

> [!WARNING]
> **Conflict 2: SemanticScopeCalculator blocks INTERFACE and TYPE_ALIAS**
>
> The existing `SemanticScopeCalculator` sets `unsupportedRelationshipPossible = true` for `INTERFACE` and `TYPE_ALIAS` targets, blocking `PRESERVED`. Phase 4 does not modify this gate. Phase 4 still evaluates these consumers and produces evidence, but the authority gate blocks `PRESERVED`. A future normative specification change MAY relax this gate.

---

## 20. Phase 4 Completion Gate

### 20.1 Objective Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|-------------|
| 1 | Every `COMPATIBLE` has complete proof tree with no `UnsupportedTypeIR` leaves and `anyDependencyCount === 0` | Automated |
| 2 | Every `INCOMPATIBLE` has concrete witness | Automated |
| 3 | Every `UNDECIDABLE` has named blocker | Automated |
| 4 | Changed consumers evaluated against HISTORICAL expectations (§7.3) | Automated: FP5 fixture |
| 5 | Callback variance uses mechanical composition (§6.4.9) | Automated: FP2 fixture |
| 6 | `any`-dependent proofs are `UNDECIDABLE` | Automated: case 28 |
| 7 | R0 does not fire on `UnsupportedTypeIR` | Automated: case 44 |
| 8 | Depth exhaustion produces `UNDECIDABLE`, not backreference | Automated: case 46 |
| 9 | Candidate-selected overload used (not fallback search) | Automated: FP1, cases 14-17 |
| 10 | Candidate inference recomputed (not replayed) | Automated: FP6, cases 20-21 |
| 11 | Return obligation includes downstream analysis or safe fast-path | Automated: cases 35-36 |
| 12 | Structural decomposition is complete (R12 discharges all sub-obligations) | Automated: cases 41-42 |
| 13 | Private member origin checked | Automated: case 39 |
| 14 | Phase 3 evidence unmodified | Automated: assert Phase 3 bundle unchanged |
| 15 | TypeScript IR in `packages/analysis`, not `packages/core` | Code review |
| 16 | Deterministic work budgets (no wall-clock in semantic results) | Code review |
| 17 | Cache keys include instantiation and policy | Code review |
| 18 | No repository-specific heuristics | Code review |
| 19 | Phase 0–3 regression suites pass | Automated |
| 20 | Metamorphic tests pass | Automated |
| 21 | Real-repository validation (≥3 repositories) passes | Automated |
| 22 | Byte-identical artifacts on dual run | Automated |

---

## Appendix A: Blocker Vocabulary (Complete, R2)

```typescript
type Phase4BlockerId =
  // Type IR extraction
  | 'TYPE_IR_EXTRACTION_UNSUPPORTED'
  | 'TYPE_IR_BUDGET_EXCEEDED'
  | 'UNION_SIZE_EXCEEDED'

  // Specialization
  | 'CONSUMER_AST_UNRESOLVABLE'
  | 'OVERLOAD_SELECTION_UNAVAILABLE'
  | 'GENERIC_BINDING_UNAVAILABLE'
  | 'CONTEXTUAL_TYPE_UNAVAILABLE'
  | 'CHECKER_RUNTIME_FAILURE'
  | 'CHECKER_TYPE_ERROR'
  | 'SOURCE_FILE_MISSING'
  | 'CONSUMER_HAS_COMPILE_ERROR'
  | 'CONSUMER_SYMBOL_UNRESOLVED'
  | 'DECLARATION_TYPE_UNAVAILABLE'
  | 'IMPORT_RESOLUTION_FAILED'
  | 'CROSS_PROJECT_DECLARATION_UNAVAILABLE'

  // Any dependency (R2)
  | 'ANY_DEPENDENCY_SOURCE'
  | 'ANY_DEPENDENCY_TARGET'
  | 'ANY_DEPENDENCY_RETURN'
  | 'ANY_DEPENDENCY_BOTH'

  // Historical reconstruction (R2)
  | 'HISTORICAL_EXPECTATION_UNRECOVERABLE'
  | 'RETURN_OBLIGATION_REQUIRES_DOWNSTREAM_ANALYSIS'
  | 'RETURN_OBLIGATION_UNDETERMINED'
  | 'POLYMORPHIC_FUNCTION_REFERENCE_UNSUPPORTED'

  // Relation engine
  | 'CONDITIONAL_TYPE_NOT_REDUCIBLE'
  | 'MAPPED_TYPE_OPEN_KEY_SPACE'
  | 'INDEXED_ACCESS_KEY_UNKNOWN'
  | 'TEMPLATE_LITERAL_OPEN_PATTERN'
  | 'INFER_CAPTURE_NOT_SUPPORTED'
  | 'CONDITIONAL_DISTRIBUTIVITY_UNDECIDABLE'
  | 'NAMESPACE_MERGE_UNDECIDABLE'
  | 'DECLARATION_MERGE_UNDECIDABLE'
  | 'INTERSECTION_EXPANSION_UNSUPPORTED'
  | 'PROOF_COMPLEXITY_EXCEEDED'
  | 'WORK_BUDGET_EXCEEDED'
  | 'DEPTH_BUDGET_EXCEEDED'
  | 'UNSUPPORTED_TYPE_RELATION'

  // Overloads
  | 'OVERLOAD_AMBIGUITY'

  // Variance
  | 'CALLBACK_VARIANCE_UNSUPPORTED'
  | 'INFERENCE_CHAIN_DEPTH_EXCEEDED'
  | 'TYPE_POSITION_VARIANCE_UNDECIDABLE'

  // Structural (R2)
  | 'NOMINAL_MEMBER_ORIGIN_UNVERIFIABLE'

  // Configuration
  | 'CONFIGURATION_CHANGE_UNSUPPORTED'
  | 'COMPILER_VERSION_UNSUPPORTED'

  // Identity
  | 'CONSUMER_IDENTITY_AMBIGUOUS'
  | 'TARGET_DECLARATION_REMOVED'
  | 'CONSUMER_BINDING_REMOVED'

  // Coverage (R2/R3)
  | 'PHASE4_COVERAGE_GAP'
  | 'OMITTED_HISTORICAL_CONSUMER'
  | 'EXCLUDED_SITE_IDENTITY_UNVERIFIED'

  // Ambient
  | 'AMBIENT_TYPE_RELATION_UNSUPPORTED';
```

---

## Appendix B: Relation Rule IDs (Complete, R2)

```typescript
type RelationRuleId =
  // Structural
  | 'CANONICAL_EQUALITY'               // R0 — requires fully resolved operands
  | 'NEVER_SOURCE_UNIVERSAL'           // R1
  | 'UNKNOWN_TARGET_UNIVERSAL'         // R2
  | 'ANY_DEPENDENCY_UNDECIDABLE'       // R3 — R2 policy: any → UNDECIDABLE
  | 'PRIMITIVE_IDENTITY'               // R4
  | 'LITERAL_TO_PRIMITIVE'             // R5
  | 'NULL_UNDEFINED_POLICY'            // R6

  // Composite
  | 'UNION_SOURCE_ALL_ASSIGNABLE'      // R7
  | 'UNION_TARGET_ONE_ASSIGNABLE'      // R8
  | 'INTERSECTION_SOURCE_EXPANDED'     // R9 — expanded structural form
  | 'INTERSECTION_TARGET_ALL_ASSIGNABLE' // R10

  // Collections
  | 'TUPLE_ELEMENT_WISE'              // R11
  | 'ARRAY_ELEMENT_COVARIANT'         // R11

  // Objects — complete decomposition
  | 'OBJECT_COMPLETE_DECOMPOSITION'    // R12 parent node
  | 'OBJECT_REQUIRED_PROPERTY_PRESENT'
  | 'OBJECT_OPTIONAL_PROPERTY_COMPATIBLE'
  | 'OBJECT_PROPERTY_TYPE_COMPATIBLE'
  | 'INDEX_SIGNATURE_COMPATIBLE'
  | 'READONLY_PROPERTY_READ_SAFE'
  | 'READONLY_PROPERTY_WRITE_INCOMPATIBLE'
  | 'PRIVATE_MEMBER_ORIGIN_VERIFIED'
  | 'PRIVATE_MEMBER_ORIGIN_MISMATCH'
  | 'CALLABLE_SIGNATURE_COMPATIBLE'
  | 'CONSTRUCT_SIGNATURE_COMPATIBLE'

  // Functions
  | 'CALLABLE_PARAMETER_CONTRAVARIANT'
  | 'CALLABLE_PARAMETER_BIVARIANT'
  | 'CALLABLE_RETURN_COVARIANT'
  | 'CALLABLE_ARITY_SATISFIED'
  | 'METHOD_BIVARIANCE_POLICY'

  // Generics
  | 'GENERIC_INSTANTIATION_COMPATIBLE'
  | 'TYPE_ARGUMENT_SATISFIES_CONSTRAINT'

  // Reductions
  | 'VERIFIED_DEFINITION_REDUCTION'    // R15 — verified declaration body, not by name
  | 'BUILTIN_UTILITY_REDUCTION'        // R15 — lib.d.ts utilities only
  | 'CONDITIONAL_TYPE_REDUCTION'       // R16
  | 'MAPPED_TYPE_EXPANSION'            // R17
  | 'INDEXED_ACCESS_RESOLUTION'        // R18

  // Cycle
  | 'COINDUCTIVE_CYCLE_ASSUMPTION'     // Demonstrated cycle — coinductive proof

  // Fallback
  | 'UNSUPPORTED_TYPE_RELATION';       // R99
```

---

## Appendix C: R1 → R2 Change Summary

| Finding # | Severity | Section(s) | Change |
|-----------|----------|-----------|--------|
| 1 | CRITICAL | §3.3, §7.3 | Changed consumers: historical preservation obligation is mandatory, candidate-only evaluation is informational |
| 2 | CRITICAL | §6.9.3, §13.2 | Removed union mutation-direction shortcuts; use directional proof only |
| 3 | CRITICAL | §6.4.9, §13.2 | Mechanical variance composition algebra at each nesting level |
| 4 | CRITICAL | §6.8.1, §9.5 | `any`-dependent proofs are `UNDECIDABLE`, not `COMPATIBLE`; resolved normative policy |
| 5 | CRITICAL | §5.2.1.1, §7.2 | Return-value obligation must prove discard; downstream uses require subtype proof or `UNDECIDABLE` |
| 6 | HIGH | §6.6 | Require candidate-selected overload for all cases; no fallback search |
| 7 | HIGH | §6.7.3, §6.7.4 | Recompute candidate inference; preserve only explicit arguments; default addition not unconditionally compatible |
| 8 | HIGH | §5.2.3, §6.7.6 | Polymorphic function references require quantified proof or `UNDECIDABLE`; TS 4.7 variance annotations supported |
| 9 | HIGH | §6.12 | Complete structural obligation decomposition: optional property types, freshness, private/protected origins |
| 10 | HIGH | §6.3, §6.10, §6.12 | R12 discharges ALL sub-obligations (properties + call + index); intersection expansion preserves callable order |
| 11 | HIGH | §6.3, §6.15.2, §9.1 | R0 requires fully resolved operands; open mapped types are `UNDECIDABLE` (no index signature fallback) |
| 12 | HIGH | §12.3 | Demonstrated cycle detection with coinductive proof; depth exhaustion → `UNDECIDABLE`, not backreference |
| 13 | HIGH | §12.2 | Cache keys include instantiation arguments and effective policy |
| 14 | CRITICAL | §10.2, §10.3 | Complete lifecycle-to-authority projection with coverage checks |
| 15 | HIGH | §8.3, §8.4, §8.7, §10.4 | Rule premises in proof trees; `IDENTICAL_TO` relation; `phase4Evidence` mandatory; validity gate |
| 16 | HIGH | §8.2, §8.6, §11.4, §12.3 | Evidence IDs include IR content hashes and policy; sort by content hashes not displays; deterministic work budgets |
| 17 | HIGH | §6.15.5, §10.5, §19.1 | Verified definition reduction (not by name); TypeScript IR in analysis package; Phase 3 evidence preserved separately |


## Appendix D: R2 → R3 Change Summary

| Finding # | Severity | Section(s) | Change |
|-----------|----------|-----------|--------|
| 3 | CRITICAL | §6.4.8, §6.4.9, §13.2 | Method bivariance is non-absorbing and strictly local to depth 0; nested callbacks evaluated under strictFunctionTypes contravariance |
| 4 | CRITICAL | §4.1, §6.3, §6.8.1, §9.5, §13.2 | Revoked ANY_IDENTITY_PRESERVED exception; R0 excludes any; any-to-any strictly UNDECIDABLE |
| 5 | CRITICAL | §5.2.1.1, §7.2, §13.2 | Inferred bindings with downstream uses: covariant return narrowing is not sufficient (downstream mutations break); requires IDENTICAL_TO or proof of non-mutating covariant reads |
| 9 | HIGH | §6.1, §6.12.3, §6.12.10, §9.7, §13.2 | Fresh object literal excess property checks enforced; unverified freshness emits FRESHNESS_STATUS_UNVERIFIABLE |
| 10 | HIGH | §6.1, §6.10.1, §11.4 | Callable and mixed intersections preserve syntactic declaration order (no hash sorting); hash sorting restricted to pure non-callable intersections |
| 12 | HIGH | §12.3, §9.7, §13.2 | Coinductive cycle proof requires full 5-tuple match and guarded structural progress (depth >= 1); unguarded cycles emit UNGUARDED_RECURSIVE_CYCLE |
| 14 | CRITICAL | §10.2, §10.3, §9.6, §13.2 | Bidirectional coverage reconciliation; authority-consumed blocking paths for omitted historical consumers and failed excluded-site identity via tripwires and synthetic injection |


## Appendix E: R3 → R4 Change Summary

| Finding # | Severity | Section(s) | Change |
|-----------|----------|-----------|--------|
| 3 | CRITICAL | §6.4.9, §13.2 | Separated actual call-site argument checking from type-level function variance; method bivariance strictly prohibited from reversing directional check (`arg ASSIGNABLE_TO param`) for actual callback arguments |
| 5 | CRITICAL | §6.5.4, §13.2 | Removed blanket claim that covariant return narrowing is safe regardless of observation; requires complete downstream obligation proof or verified discarded return; otherwise strictly `UNDECIDABLE` |
| 10 | HIGH | §16.2 | Removed normalization that reorders callable intersection members; canonicalization preserves declaration ordinal / semantic overload order while remaining deterministic |
