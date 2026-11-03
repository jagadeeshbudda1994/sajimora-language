# Sajimora V32.8 — Invariant Miner + Honest Verdict Engine
## Semantic Scope + Canonical Reference Identity Pass

**Status:** V32.8 — Complete, self-contained. Every section written inline.
**Supersedes:** All prior versions (V32.1 through V32.7)
**Scores:** V32.1 ~5/10 → V32.2 ~7/10 → V32.3 ~8.2/10 → V32.4 ~8.8/10 → V32.5 ~8.9/10 → V32.6 ~9.1/10 → V32.7 ~9.2/10 → V32.8 (freeze target)

**Three mandatory release blockers this revision closes:**
> 1. Make `unsupportedSemanticClassPossible` obligation/symbol-specific, not repository-wide
> 2. Define a canonical `ReferenceOccurrenceNode` so "exactly one UsageSite" is mathematically implementable
> 3. Make `TYPE_REFERENCE_CLOSURE` use the same exhaustive reference-first model as `VALUE_REFERENCE_CLOSURE`, and define compatibility for every `UsageSite` role or force `UNKNOWN`

**Central Invariant (immutable):**
> NO AUTHORITATIVE VERDICT UNLESS THE ENGINE CAN SHOW EXACTLY WHAT PROPOSITION IT PROVED, WHAT COMPLETE EVIDENCE SET IT USED, WHY THAT EVIDENCE WAS COMPLETE, WHICH CONSUMERS WERE EXHAUSTIVELY COVERED, AND WHICH DETERMINISTIC RULE PRODUCED THE RESULT.

---

## §0. Absolute Epistemic Equation (Immutable)

> Historical Regularity + Structural Edge =/= Causal Obligation

---

## §1. Canonical Verdict Algebra

### §1.1 Normative Verdict Definitions

```
VIOLATED =
  ∃ usage u such that:
    u is relevant  (in UsageClosure of a completed ProofObligation)
    AND u.evaluationStatus = EVALUABLE
    AND Compatibility(u, OldContract@R-1, NewContract@R) = INCOMPATIBLE

PRESERVED =
  ConsumerEnumerationCompleteness.enumerationStatus = DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE
  AND ObligationSemanticScope.unsupportedRelationshipPossible = false   ← per-obligation (see §6.2)
  AND no EVALUABLE usage u has identityResult = IDENTITY_UNCERTAIN
  AND ∀ EVALUABLE usage u:
       Compatibility(u, OldContract@R-1, NewContract@R) = COMPATIBLE

UNKNOWN =
  VIOLATED condition is NOT met
  AND at least one of:
    — enumerationStatus ≠ DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE
    — ObligationSemanticScope.unsupportedRelationshipPossible = true
    — ∃ EVALUABLE usage with identityResult = IDENTITY_UNCERTAIN
    — ∃ EVALUABLE usage with CompatibilityResult.status = UNDECIDABLE

INSUFFICIENT_EVIDENCE =
  Required files in EvidenceClosure unavailable or unparseable.
  Pipeline terminates at parse gate. No compatibility evaluation executed.

NOT_APPLICABLE =
  internal: NO_STRUCTURAL_TRIGGER  (B1 gate: no mutation detected)
  OR internal: STRUCTURAL_TRIGGER_NO_CONSUMERS  (B9/B5: empty closure, DISCOVERY_COMPLETE)
  External verdict identical; internal ProofResult.reason distinguishes for ledger.
```

### §1.2 Evaluability Rule

`REMOVED_SAME_COMMIT_VIA_BINDING` is the **only** reason a usage site is excluded from the universal domain. All other usage sites (UNCHANGED and CHANGED_SAME_COMMIT) are evaluated against NewContract(R).

| Usage State | Action | Provenance |
|-------------|--------|-----------|
| Consumer **unchanged** at R | Evaluate against NewContract(R) | `UNCHANGED` |
| Consumer **changed** same commit | Evaluate against NewContract(R) | `CHANGED_SAME_COMMIT` |
| Consumer **binding removed** same commit | **Excluded** from domain | `REMOVED_SAME_COMMIT_VIA_BINDING` |

### §1.3 IDENTITY_UNCERTAIN Rule

- Does NOT produce VIOLATED or SYMBOL_DELETED evidence
- Does NOT get evaluated for compatibility
- **Blocks PRESERVED**; contributes to UNKNOWN

### §1.4 RE_EXPORTER Downstream Completeness

When a usage site with `usageRole = RE_EXPORTER` is excluded, the proof record MUST establish that all consumers reachable through that re-exporter were included in the downstream closure. If unverifiable → completeness degrades to at most RESOLUTION_COMPLETE (blocking PRESERVED).

### §1.5 Coexistence Table

| enumerationStatus | ObligationSemanticScope.unsupportedRelationshipPossible | IDENTITY_UNCERTAIN? | Proven INCOMPATIBLE? | Verdict |
|-------------------|---------------------------------------------------------|--------------------|--------------------|---------|
| Any | Any | Any | YES | **VIOLATED** |
| DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE | false | NO | NO, all COMPATIBLE | **PRESERVED** |
| DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE | false | NO | ConsumerClosure = {} | **NOT_APPLICABLE** |
| DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE | true | Any | NO | **UNKNOWN** |
| DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE | false | YES | NO | **UNKNOWN** |
| RESOLUTION_COMPLETE | Any | Any | NO | **UNKNOWN** |
| INCOMPLETE / UNDECIDABLE | Any | Any | NO | **UNKNOWN** |
| Any | Any | Any | INSUFFICIENT_EVIDENCE at B3 | **INSUFFICIENT_EVIDENCE** |

### §1.6 PRESERVED Participation Invariant — Explicit Formal Statement (Resolves P0-1)

> **This invariant is NOT inferred from the compatibility table. It is a hard algebraic precondition on the PRESERVED verdict. Any implementation that emits PRESERVED without satisfying ALL four conjuncts is non-conformant.**

```
PRESERVED PARTICIPATION INVARIANT (normative, mathematical):

∀ ProofObligation O:
  verdict(O) = PRESERVED
  ⟺
  (
    (1) ConsumerEnumerationCompleteness.enumerationStatus
          = DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE
    ∧
    (2) ObligationSemanticScope.unsupportedRelationshipPossible = false
    ∧
    (3) ∀ u ∈ UsageClosure(O):
           u.evaluationStatus = EVALUABLE
           → CompatibilityResult(u).status = COMPATIBLE
    ∧
    (4) ∄ u ∈ UsageClosure(O):
           u.evaluationStatus = EVALUABLE
           ∧ identityResult(u) = IDENTITY_UNCERTAIN
  )

COROLLARY A (explicit — not inferred):
  If any EVALUABLE UsageSite u has:
    CompatibilityResult(u).status = UNDECIDABLE
  Then verdict(O) = UNKNOWN.
  PRESERVED MUST NOT be emitted.

COROLLARY B (explicit — not inferred):
  If any EVALUABLE UsageSite u has:
    CompatibilityResult(u) = null
    (evaluation was not computed, for any reason)
  Then verdict(O) = UNKNOWN.
  An unevaluated EVALUABLE site is treated identically to UNDECIDABLE.

COROLLARY C (explicit — not inferred):
  Conjunct (3) is a UNIVERSAL quantifier over ALL EVALUABLE UsageSites,
  regardless of their referenceContext or usageRole.
  There is no role or context that exempts a UsageSite from conjunct (3).
  Any role without a deterministic COMPATIBLE result must return UNDECIDABLE,
  which triggers COROLLARY A.
```

**Why this is needed:** The compatibility table (§11.2) correctly routes many contexts to UNDECIDABLE. But COROLLARY C is the formal bridge: it is not enough for the table to say "→ UNDECIDABLE"; the invariant states that any UNDECIDABLE result, regardless of source, prevents PRESERVED. The invariant is the specification; the table is the implementation contract.

---

## §2. ConstraintPredicate — Explicit Proposition with Universe Scope

All predicates use positive-invariant form. The proposition for CONSUMER_PROOF_V1 exposes `analysisUniverse` and `obligationSemanticScope`.

```typescript
export type ConstraintPredicate =
  | {
      type: 'SYMBOL_CONTRACT_PRESERVED';
      providerModule: string;
      symbolRef: SymbolRef;
      analysisUniverse: RepositoryAnalysisUniverse; // explicit scope of coverage
      obligationSemanticScope: ObligationSemanticScope; // per-obligation semantic completeness
      invariantStatement: string;
      // Claim: "Provider exports symbolRef with contract preserved for all consumers
      //  within RepositoryAnalysisUniverse(R-1) AND within the semantic scope defined
      //  by ObligationSemanticScope"
    }
  | {
      type: 'BOUNDARY_INTEGRITY_MAINTAINED';
      fromScope: string;
      toScope: string;
      boundaryAuthoritySource: string;
      invariantStatement: string;
    }
  | {
      type: 'CO_EVOLUTION_MAINTAINED';
      providerModule: string;
      consumerModule: string;
      symbolRef: SymbolRef;
      analysisUniverse: RepositoryAnalysisUniverse;
      obligationSemanticScope: ObligationSemanticScope;
      invariantStatement: string;
    };
```

---

## §3. ProofObligation

```typescript
export interface ProofObligation {
  invariantId: string;
  relation: 'STRUCTURAL_BOUNDARY' | 'INTERFACE_PRESERVATION' | 'STRUCTURAL_CO_EVOLUTION';
  constraintPredicate: ConstraintPredicate;
  subject: EntityRef;
  target: EntityRef | null;
  mutatedSymbol: SymbolRef | null; // null iff STRUCTURAL_BOUNDARY
  evidenceClosure: EvidenceClosure;
  compatibilitySemantics: CompatibilitySemantics;
  authorityRequirement: AuthorityRequirement;
  decisionProcedure: DecisionProcedureRef;
}

export interface DecisionProcedureRef {
  algorithmId: 'BOUNDARY_PROOF_V1' | 'CONSUMER_PROOF_V1';
  algorithmVersion: string; // must match ALGORITHM_REGISTRY allowed versions
}
```

---

## §4. Dual Pipeline Architecture

### §4.1 PIPELINE A — BOUNDARY_PROOF_V1

```
[A1] Applicability Gate
     New import edge crossing declared boundary in diff(R)?
     No → NOT_APPLICABLE (internal: NO_STRUCTURAL_TRIGGER)

[A2] EvidenceClosure Hydration
     Collect: authority file + import-introducing file + imported file
     Unreachable/corrupt → INSUFFICIENT_EVIDENCE

[A3] Parse Gate
     Parse all EvidenceClosure files; failure → INSUFFICIENT_EVIDENCE

[A4] Authority Gate
     Boundary = DECLARED_RULE? (§13.1)
     INFERRED_REGULARITY → UNKNOWN(TOPOLOGICAL_ANOMALY)

[A5] Boundary Contradiction Check
     Cross-boundary import edge in parsed AST?
     YES → VIOLATED; NO → PRESERVED
```

Constraint: A1–A5 MUST NOT touch symbol identity resolution or compatibility evaluation.

---

### §4.2 PIPELINE B — CONSUMER_PROOF_V1

```
[B1] Applicability Gate
     diff(R) includes structural mutation of mutatedSymbol in subject?
     (PUBLIC_SYMBOL_EXPORTED, EXPORTED_SIGNATURE_MUTATED, TYPE_DEF_MUTATED, SYMBOL_DELETED)
     NO → NOT_APPLICABLE (internal: NO_STRUCTURAL_TRIGGER; stop)

[B2] EvidenceClosure Hydration
     providerFiles: changed file(s) + type declarations
     consumerFiles: initially empty; populated after B5
     Unreachable/corrupt → INSUFFICIENT_EVIDENCE

[B3] Parse Gate
     Parse all EvidenceClosure files; failure → INSUFFICIENT_EVIDENCE

[B4] Authority Gate
     STRUCTURAL_CO_EVOLUTION: E1 gate (N_opp >= 3, conditional opportunity model)
     INTERFACE_PRESERVATION: always proceeds

[B5] Consumer Enumeration (see §10 for full closure algorithms)
     Compute ObligationSemanticScope(mutatedSymbol, language) per §6.2
     Execute all six reference form closures on RepositoryAnalysisUniverse(R-1) per §10
     Produce: UsageClosure with ConsumerEnumerationCompleteness

     If ConsumerClosure = {} AND DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE:
       → verdictReason = STRUCTURAL_TRIGGER_NO_CONSUMERS
       → verdict = NOT_APPLICABLE (stop; ledger records reason)

[B6] Per-UsageSite SymbolBinding Resolution (Resolves P1-15 deletion ambiguity)

     IMPORTANT: Before filtering, establish historical binding:
       For each file F that contained a SymbolBinding to S at R-1
         (from ledger or prior B5 computation):
         Record: historicalBindingExists(F, S) = true
     
     For each UsageSite u:
       currentBinding = resolve SymbolBinding(u.consumerFile, S) at R
       If currentBinding absent:
         If historicalBindingExists(u.consumerFile, S) = true:
           → binding was present at R-1, absent at R → potential SYMBOL_DELETED consumer
           → do NOT skip; mark u with bindingState = WAS_BOUND_NOW_ABSENT
           → proceed to B7 for lifecycle determination
         Else:
           → was never bound to S; skip (not a consumer of this symbol)
       Alias chain unreachable → INSUFFICIENT_EVIDENCE

[B7] Per-UsageSite Lifecycle Gate
     For each bound UsageSite u (including WAS_BOUND_NOW_ABSENT):
       Compute: mutationStatus, usageRole, bindingPresenceAtCandidate
       Derive evaluationStatus (§5.3):
         usageRole = RE_EXPORTER → EXCLUDED_RE_EXPORTER
           (verify downstream completeness per §1.4)
         mutationStatus = REMOVED → EXCLUDED_REMOVED_VIA_BINDING
         bindingState = WAS_BOUND_NOW_ABSENT AND usageRole ≠ RE_EXPORTER:
           → evaluationStatus = EVALUABLE (this is a SYMBOL_DELETED candidate)
         Otherwise → EVALUABLE (UNCHANGED and CHANGED_SAME_COMMIT both EVALUABLE)
     NOTE: CHANGED_SAME_COMMIT usages are EVALUABLE — not skipped.

[B8] Per-UsageSite Compatibility Evaluation
     For each EVALUABLE UsageSite u:
       1. IdentityResolution(u.symbol, R-1, R) per §8
          IDENTITY_UNCERTAIN → record; do NOT evaluate; blocks PRESERVED
       2. CompatibilityResult(u) = evaluate(u.usage, OldContract@R-1, NewContract@R)
          per compatibility table in §11 (every role must have a defined rule or → UNKNOWN)
          CompatibilityResult carries: usageSiteScope = u.usageSiteId

[B9] Verdict Rollup
     Apply §1.5 coexistence table
     Priority:
     1. HasIncompatible → VIOLATED (existential; completeness irrelevant)
     2. [empty closure handled at B5]
     3. DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE
        AND ObligationSemanticScope.unsupportedRelationshipPossible = false
        AND NOT HasUncertain AND AllCompatible → PRESERVED
     4. Otherwise → UNKNOWN (record reasons: enumerationStatus, semantic scope, uncertain, undecidable)
```

---

## §5. UsageSite — Canonical Reference Identity Model

### §5.1 ReferenceOccurrenceNode — Canonical Definition (Resolves P0-2)

**Invariant:** Exactly one `ReferenceOccurrenceNode` exists per semantic symbol-reference occurrence. Parent/child AST nodes that form part of the same reference do NOT independently become UsageSites.

**Canonical node selection rules:**

| Reference Form | Canonical AST Node | Non-canonical nodes (excluded) |
|---------------|-------------------|-----------------------------|
| `foo()` | `CallExpression` (the whole call) | `Identifier(foo)` child |
| `ns.foo()` | `CallExpression` containing `PropertyAccessExpression(ns.foo)` | `Identifier(ns)`, `Identifier(foo)` |
| `ns.foo` (not called) | `PropertyAccessExpression(ns.foo)` | `Identifier(ns)`, `Identifier(foo)` |
| `foo` (bare identifier) | `Identifier(foo)` | — |
| `new Foo()` | `NewExpression` | `Identifier(Foo)` |
| `foo?.()` | `OptionalCallExpression` | `Identifier(foo)` |
| `typeof foo` | `TypeOfExpression` | `Identifier(foo)` |
| `[foo]` (array) | `Identifier(foo)` at element position | parent `ArrayLiteral` |
| `{ k: foo }` (object) | `Identifier(foo)` as value expression | parent `ObjectLiteral` |
| `...foo` | `SpreadElement(foo)` | `Identifier(foo)` child |
| `A::foo` (Java method ref) | `MethodReference` node | — |
| `A::new` (Java constructor ref) | `ConstructorReference` node | — |
| `foo\`` (tagged template) | `TaggedTemplateExpression` | `Identifier(foo)` |
| `class B extends Foo {}` (value) | `ExtendsClause` | `Identifier(Foo)` |
| `: Foo` (type annotation) | `TypeAnnotation` node | `TypeIdentifier(Foo)` |
| `Array<Foo>` | `GenericTypeArgument(Foo)` | parent `GenericType` |

**Exclusion rule:** If AST node N is a syntactic sub-component of a canonical reference node P (i.e., N is a descendant of P that does not itself introduce an independent symbol reference), N MUST NOT become a separate UsageSite. The canonical ancestor P is the single UsageSite.

**Count invariant:** `UsageSite count = semantic reference occurrence count`. Two implementations MUST produce identical UsageSite counts for the same source and symbol.

### §5.2 UsageSite Type Definition

```typescript
export interface UsageSite {
  usageSiteId: string;
  consumerFile: string;
  location: { line: number; column: number };

  usageRole:
    | 'CALL_SITE'
    | 'VALUE_ASSIGNMENT'          // const x = S; x = S
    | 'RETURN_VALUE'              // return S
    | 'TYPE_ANNOTATION'           // : Foo (type position)
    | 'GENERIC_ARGUMENT'          // Array<Foo>
    | 'INTERFACE_IMPLEMENTATION'  // explicit implements S
    | 'METHOD_OVERRIDE'           // language-specific override
    | 'INHERITANCE'               // extends S (class/interface)
    | 'RE_EXPORTER'               // pass-through export
    | 'METHOD_REFERENCE'          // A::foo / bound method
    | 'CONSTRUCTOR_REFERENCE'     // A::new / new S
    | 'REFERENCE_OCCURRENCE';     // all other expression contexts (see §5.4)

  referenceContext: ReferenceExpressionContext | null; // non-null when usageRole = REFERENCE_OCCURRENCE

  existenceAtParent: 'PRESENT' | 'ABSENT';
  mutationStatus: 'UNCHANGED' | 'CHANGED' | 'REMOVED';
  bindingPresenceAtCandidate: 'PRESENT' | 'ABSENT';
  bindingState: 'BOUND' | 'WAS_BOUND_NOW_ABSENT' | 'NEVER_BOUND'; // established in B6

  evaluationStatus:
    | 'EVALUABLE'
    | 'EXCLUDED_REMOVED_VIA_BINDING'
    | 'EXCLUDED_RE_EXPORTER'
    | 'UNCERTAIN_IDENTITY'
    | 'ENUMERATION_INCONSISTENCY';

  identityResult: IdentityResolution | null;
  enumerationInconsistencyCause: EnumerationInconsistencyCause | null;
  provenance: 'UNCHANGED' | 'CHANGED_SAME_COMMIT' | 'REMOVED_SAME_COMMIT_VIA_BINDING' | 'RE_EXPORTED';

  usage: ConsumerUsage;
}
```

### §5.3 EvaluationStatus Derivation

```
If usageRole = RE_EXPORTER → EXCLUDED_RE_EXPORTER
Else if mutationStatus = REMOVED AND bindingState = WAS_BOUND_NOW_ABSENT → EXCLUDED_REMOVED_VIA_BINDING
Else if identityResult = IDENTITY_UNCERTAIN → UNCERTAIN_IDENTITY
Else if usageRole = REFERENCE_OCCURRENCE AND referenceContext = OTHER_EXPRESSION → ENUMERATION_INCONSISTENCY
Else → EVALUABLE
```

### §5.4 ReferenceExpressionContext — Full Taxonomy

```typescript
export type ReferenceExpressionContext =
  | 'ARGUMENT'           // foo(S, ...)
  | 'RETURN'             // return S
  | 'ARRAY_ELEMENT'      // [S]
  | 'OBJECT_PROPERTY'    // { k: S }
  | 'CONDITIONAL'        // cond ? S : other
  | 'DESTRUCTURING'      // const { x } = S  OR  const [S] = arr
  | 'DEFAULT_PARAMETER'  // function f(x = S)
  | 'CALLBACK'           // arr.map(S)
  | 'TYPEOF'             // typeof S
  | 'VOID'               // void S
  | 'SPREAD'             // ...S
  | 'JSX_EXPRESSION'     // <S /> or {S} in JSX
  | 'TAGGED_TEMPLATE'    // S`...`
  | 'OPTIONAL_CALL'      // S?.()
  | 'HIGHER_ORDER'       // f(S) where f type expects a function
  | 'OTHER_EXPRESSION';  // triggers ENUMERATION_INCONSISTENCY
```

---

## §6. ConsumerEnumerationCompleteness and ObligationSemanticScope

### §6.1 ConsumerEnumerationCompleteness

```typescript
export interface ConsumerEnumerationCompleteness {
  enumerationStatus:
    | 'DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE'
    | 'RESOLUTION_COMPLETE'
    | 'INCOMPLETE'
    | 'UNDECIDABLE';

  closures: {
    VALUE_REFERENCE_CLOSURE:   ReferenceFormResult;
    TYPE_REFERENCE_CLOSURE:    ReferenceFormResult;
    INHERITANCE_CLOSURE:       ReferenceFormResult;
    INTERFACE_IMPL_CLOSURE:    ReferenceFormResult;
    OVERRIDE_CLOSURE:          ReferenceFormResult;
    RE_EXPORT_CLOSURE:         ReferenceFormResult;
  };

  unscannedFiles: string[];
  unsupportedReferenceFormsObserved: string[];
  enumerationInconsistencies: { file: string; cause: EnumerationInconsistencyCause }[];
}

export interface ReferenceFormResult {
  closureType: string;
  repositoryFilesScanned: number;
  totalRepositoryFiles: number;
  usageSitesFound: number;
  unsupportedPatternsObserved: string[];
  reExporterDownstreamVerified: boolean;
}
```

**DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE** requires ALL of:
1. `repositoryFilesScanned = totalRepositoryFiles` across all closures
2. All 6 closure types executed without error
3. `unsupportedReferenceFormsObserved.length = 0`
4. `unscannedFiles.length = 0`
5. All discovered references resolved to a SymbolBinding
6. All RE_EXPORTER exclusions have `reExporterDownstreamVerified = true`

---

### §6.2 ObligationSemanticScope — Per-Obligation (Resolves P0-1)

This replaces the V32.7 repository-wide `unsupportedSemanticClassPossible` flag.

**The PRESERVED gate now checks per-obligation semantic scope, not a repository-wide flag.**

```typescript
export interface ObligationSemanticScope {
  /**
   * Is it possible that unsupported semantic relationships (e.g. TS structural
   * assignability) could create consumer relationships for THIS specific
   * mutatedSymbol that the supported static analysis cannot discover?
   *
   * Computed per-obligation based on:
   *   - language of the repository/module
   *   - kind of the mutatedSymbol
   *   - nature of the mutation
   */
  unsupportedRelationshipPossible: boolean;
  reason: SemanticScopeReason;
}

export type SemanticScopeReason =
  | 'JAVA_ALL_EXPLICIT'                  // Java: all relationships require explicit declaration
  | 'TS_VALUE_LEVEL_NO_IMPLICIT'         // TS function/class-method: no structural assignability
  | 'TS_INTERFACE_STRUCTURAL_POSSIBLE'   // TS interface: structural assignability can create hidden consumers
  | 'TS_TYPE_ALIAS_STRUCTURAL_POSSIBLE'  // TS type alias: same issue
  | 'TS_CLASS_VALUE_LEVEL';              // TS class (as value): constructors are nominal; methods nominal
```

**Computation rules (normative):**

| Language | mutatedSymbol.kind | unsupportedRelationshipPossible |
|----------|-------------------|---------------------------------|
| Java | Any | **false** — `JAVA_ALL_EXPLICIT` |
| TypeScript | `FUNCTION` | **false** — `TS_VALUE_LEVEL_NO_IMPLICIT` |
| TypeScript | `METHOD` (on a class) | **false** — `TS_VALUE_LEVEL_NO_IMPLICIT` |
| TypeScript | `CLASS` | **false** — `TS_CLASS_VALUE_LEVEL` (nominal construction) |
| TypeScript | `INTERFACE` | **true** — `TS_INTERFACE_STRUCTURAL_POSSIBLE` |
| TypeScript | `TYPE_ALIAS` | **true** — `TS_TYPE_ALIAS_STRUCTURAL_POSSIBLE` |
| TypeScript | `ENUM` | **false** — enums are nominal in TS |
| TypeScript | `FIELD` (on interface) | **true** — inherited from interface structural assignability |

**This restores valid TS PRESERVED verdicts for function/method/class mutations while being honest about interface/type-alias structural completeness limits.**

**Example:** ADV-3 (TS: `B.bar(x)`, optional param added) → mutatedSymbol.kind = METHOD → `unsupportedRelationshipPossible = false` → PRESERVED is achievable. ✓

---

## §7. SymbolRef, SymbolBinding, and SymbolFingerprint

### §7.1 SymbolFingerprint vs PersistentSymbolId

| Concept | Stability |
|---------|----------|
| `SymbolFingerprint` | Content hash — changes on rename/mutation |
| `PersistentSymbolId` | UUID assigned at first appearance; ledger key; stable by design |

```typescript
export interface SymbolFingerprint {
  value: string;
  components: {
    globallyQualifiedOwner: string; // full repo-relative module path + "::" + owner chain
    symbolLocalName: string;
    kind: SymbolKind;
    parameterTypeFingerprint: string;
  };
}

export type PersistentSymbolId = string;

export interface SymbolRef {
  persistentSymbolId: PersistentSymbolId;
  fingerprint: SymbolFingerprint;
  qualifiedName: string;  // locator only; NOT the identity key
  kind: 'FUNCTION' | 'CLASS' | 'INTERFACE' | 'TYPE_ALIAS' | 'ENUM' | 'METHOD' | 'FIELD';
  ownerId: string | null;
  declarationLocation: { filePath: string; line: number };
}
```

### §7.2 SymbolBinding — Extended Kinds

```typescript
export interface SymbolBinding {
  sourceModule: string;
  exportedSymbolName: string;
  localAlias: string;
  resolvedSymbol: SymbolRef;
  bindingKind:
    | 'NAMED_IMPORT'
    | 'DEFAULT_IMPORT'
    | 'NAMESPACE_IMPORT'
    | 'RE_EXPORT'
    | 'RE_EXPORT_ALIAS'           // export { foo as bar } from './A'
    | 'INHERITANCE'               // extends clause
    | 'LOCAL_DECLARATION'         // symbol declared in same file
    | 'TYPE_ONLY_IMPORT'          // import type { T } from '...'
    | 'QUALIFIED_MEMBER_ACCESS'   // A.B.foo (resolved namespace chain)
    | 'STATIC_IMPORT'             // Java static import
    | 'METHOD_REFERENCE'          // Java A::foo or TS bound method
    | 'CONSTRUCTOR_REFERENCE';    // Java A::new
}
```

All binding kinds MUST be handled. Unhandled forms → `ENUMERATION_INCONSISTENCY(UNSUPPORTED_AST_FORM)`.

### §7.3 Exhaustive Binding Form Grammar — Finite Implementation Contract (Resolves P0-2)

The requirement that "all binding/reference relationships must be handled" is only implementable against a **finite, exhaustive list**. This section provides that list for each supported language. Any binding form not in this list that is syntactically observable → `ENUMERATION_INCONSISTENCY(UNSUPPORTED_AST_FORM)`. Anything not syntactically observable at all is out of scope (and handled by `ObligationSemanticScope`).

#### TypeScript / JavaScript — Complete Binding Form Grammar

| # | Binding Form | Syntax | bindingKind |
|---|-------------|--------|-------------|
| TS-1 | Named import | `import { foo } from './A'` | `NAMED_IMPORT` |
| TS-2 | Default import | `import foo from './A'` | `DEFAULT_IMPORT` |
| TS-3 | Namespace import | `import * as NS from './A'` | `NAMESPACE_IMPORT` |
| TS-4 | Type-only named import | `import type { Foo } from './A'` | `TYPE_ONLY_IMPORT` |
| TS-5 | Type-only default import | `import type Foo from './A'` | `TYPE_ONLY_IMPORT` |
| TS-6 | Named re-export | `export { foo } from './A'` | `RE_EXPORT` |
| TS-7 | Aliased re-export | `export { foo as bar } from './A'` | `RE_EXPORT_ALIAS` |
| TS-8 | Star re-export | `export * from './A'` | `RE_EXPORT` |
| TS-9 | Star re-export with alias | `export * as NS from './A'` | `RE_EXPORT_ALIAS` |
| TS-10 | CommonJS require | `const foo = require('./A')` | `NAMED_IMPORT` (resolved) |
| TS-11 | CommonJS destructure | `const { foo } = require('./A')` | `NAMED_IMPORT` (resolved) |
| TS-12 | Local declaration (same file) | `function foo() {}` / `const foo = ...` | `LOCAL_DECLARATION` |
| TS-13 | Qualified namespace member | `NS.foo` where NS is NAMESPACE_IMPORT | `QUALIFIED_MEMBER_ACCESS` |
| TS-14 | String-literal computed member | `NS['foo']` where 'foo' is StringLiteral | `QUALIFIED_MEMBER_ACCESS` |
| TS-15 | Class inheritance | `class B extends A` | `INHERITANCE` |
| TS-16 | Interface inheritance | `interface B extends A` | `INHERITANCE` |
| TS-17 | Explicit implements | `class B implements A` | `INHERITANCE` |
| TS-18 | Destructured named import | `import { foo: bar } from './A'` | `NAMED_IMPORT` (localAlias=bar) |

**Out of scope (→ UNDECIDABLE, not ENUMERATION_INCONSISTENCY):**
- TS-X1: Dynamic `import()` with non-literal path
- TS-X2: Non-literal computed member access (`NS[variable]`, `NS[f()]`)
- TS-X3: `eval()` or `Function()` string evaluation
- TS-X4: Implicit structural relationships (no binding to S)

**Syntactically observable but unhandled (→ ENUMERATION_INCONSISTENCY):**
- Any `import` or `require` form not in TS-1 through TS-18

---

#### Java — Complete Binding Form Grammar

| # | Binding Form | Syntax | bindingKind |
|---|-------------|--------|-------------|
| J-1 | Single-type import | `import com.example.Foo;` | `NAMED_IMPORT` |
| J-2 | Wildcard import | `import com.example.*;` | `NAMED_IMPORT` (resolved at usage) |
| J-3 | Static single import | `import static com.example.Foo.bar;` | `STATIC_IMPORT` |
| J-4 | Static wildcard import | `import static com.example.Foo.*;` | `STATIC_IMPORT` (resolved at usage) |
| J-5 | Qualified type access | `com.example.Foo.bar()` (no import) | `QUALIFIED_MEMBER_ACCESS` |
| J-6 | Local declaration (same class/file) | `void foo() {}` in same compilation unit | `LOCAL_DECLARATION` |
| J-7 | Class inheritance | `class B extends A` | `INHERITANCE` |
| J-8 | Interface implementation | `class B implements A` | `INHERITANCE` |
| J-9 | Interface inheritance | `interface B extends A` | `INHERITANCE` |
| J-10 | Method reference | `A::foo` | `METHOD_REFERENCE` |
| J-11 | Constructor reference | `A::new` | `CONSTRUCTOR_REFERENCE` |
| J-12 | Anonymous class instantiation | `new Foo() { ... }` | `NAMED_IMPORT` + `LOCAL_DECLARATION` combo |

**Out of scope (→ UNDECIDABLE, not ENUMERATION_INCONSISTENCY):**
- J-X1: Reflection (`Class.forName()`, `Method.invoke()`)
- J-X2: Dynamic proxy (`Proxy.newProxyInstance()`)
- J-X3: Bytecode manipulation

**Wildcard resolution rule:** For J-2 and J-4 (wildcard imports), the binding is resolved at the usage site AST node. If the wildcard package/class is parseable and the symbol is found in it → `NAMED_IMPORT` / `STATIC_IMPORT` with `resolvedSymbol` set. If the wildcard source is not parseable → `ENUMERATION_INCONSISTENCY(ALIAS_RESOLUTION_FAILURE)`.

---

**Implementation contract (final):** An implementation is conformant if and only if it handles every form in the TS-1 through TS-18 and J-1 through J-12 tables, produces `ENUMERATION_INCONSISTENCY(UNSUPPORTED_AST_FORM)` for any syntactically observable form not in the table, and produces `UNDECIDABLE` for the explicitly out-of-scope forms above. The phrase "all binding/reference relationships must be handled" means exactly this finite set.

---

## §8. IdentityResolution

```typescript
export type IdentityResolution =
  | 'SAME'
  | 'RENAMED'
  | 'MUTATED'
  | 'NEW'
  | 'DELETED'
  | 'IDENTITY_UNCERTAIN';
```

**Decision table:**

| Condition | Resolution |
|-----------|-----------|
| fingerprint identical at R-1 and R | SAME |
| Git -M >= 0.50; symbolLocalName + kind + paramTypeFingerprint identical; globallyQualifiedOwner differs only in module path | RENAMED |
| PersistentSymbolId in ledger; parameterTypeFingerprint changed | MUTATED |
| Not in ledger | NEW |
| In ledger at R-1; absent at R; no new matching symbol | DELETED |
| Multiple prior match; signals conflict; split/merge | IDENTITY_UNCERTAIN |

**HARD RULE:** `IDENTITY_UNCERTAIN` MUST NOT = `SYMBOL_DELETED` evidence. Blocks PRESERVED only; contributes UNKNOWN.

**Ledger bootstrap:**

| Situation | Resolution |
|-----------|-----------|
| Cold start | All symbols at first revision → NEW |
| Cache stale | Re-process from last good anchor; no ledger entry → NEW |
| Single match | SAME or MUTATED |
| No prior + Git -M | Apply decision table |
| Multi-match | IDENTITY_UNCERTAIN |
| One old → multiple new | IDENTITY_UNCERTAIN for all |
| History predates ledger | NEW at first ledger appearance |

---

## §9. RepositoryAnalysisUniverse

```typescript
export interface RepositoryAnalysisUniverse {
  revision: string;
  totalSourceFiles: number;
  excludedCategories: FileCategory[];
  excludedPaths: string[];
  resolvedFileList: string[];
}
```

**Inclusion:** Git-tracked files at R with `FileCategory = SOURCE_CODE`.
**Default exclusions:** BINARY, GENERATED_MARKED, DOCUMENTATION, `node_modules/`, submodule roots.
**Explicit scope:** PRESERVED claims apply only within this declared universe. The proposition exposes the universe definition and exclusions.

---

## §10. Six Reference Form Closures — Exhaustive Reference-First Model

### §10.0 Canonical Reference-First Normative Primitive (Applies to ALL Closures)

> **For every file F in RepositoryAnalysisUniverse(R):**
> 1. Resolve all binding/reference relationships in F to canonical `SymbolBinding` objects
> 2. For each resolved binding where `resolvedSymbol.persistentSymbolId == S.persistentSymbolId`:
>    a. Identify the canonical `ReferenceOccurrenceNode` per §5.1
>    b. Record exactly one `UsageSite` at that node's location
>    c. Classify the node into the appropriate `usageRole` and `referenceContext`
> 3. Do NOT pre-filter candidate files before full binding resolution.
>    Candidate-file pruning is permitted as a **performance optimization only**,
>    whose correctness MUST be independently verified against the full traversal.

This primitive is unified across VALUE and TYPE closures. The distinction between closures is which **reference forms** each closure is responsible for discovering.

---

### §10.1 VALUE_REFERENCE_CLOSURE (Resolves P0-3 circularity)

Responsible for: value-position references (calls, assignments, callbacks, array/object elements, etc.)

```
VALUE_REFERENCE_CLOSURE(symbol S, revision R):

  Normative algorithm (performance optimization allowed if verified):
  ┌────────────────────────────────────────────────────────────┐
  │ For EVERY file F in RepositoryAnalysisUniverse(R):         │
  │   Resolve all import/require/export statements in F        │
  │   For each resolved SymbolBinding B in F:                  │
  │     If B.resolvedSymbol.persistentSymbolId == S.id:        │
  │       Find all canonical ReferenceOccurrenceNodes in F     │
  │       where the node's resolved binding is B               │
  │       AND the node is in a VALUE position (not type pos.)  │
  │       Record UsageSite per §5.1 canonical node rules       │
  └────────────────────────────────────────────────────────────┘

  Classification after discovery:
    CallExpression → CALL_SITE
    Assignment/variable init → VALUE_ASSIGNMENT
    Return statement → RETURN_VALUE
    Array element → REFERENCE_OCCURRENCE(ARRAY_ELEMENT)
    Object property value → REFERENCE_OCCURRENCE(OBJECT_PROPERTY)
    Callback arg (function type context) → REFERENCE_OCCURRENCE(CALLBACK)
    Default parameter → REFERENCE_OCCURRENCE(DEFAULT_PARAMETER)
    Conditional branch → REFERENCE_OCCURRENCE(CONDITIONAL)
    Destructuring source → REFERENCE_OCCURRENCE(DESTRUCTURING)
    new S() → CONSTRUCTOR_REFERENCE
    typeof S → REFERENCE_OCCURRENCE(TYPEOF)
    void S → REFERENCE_OCCURRENCE(VOID)
    Spread element → REFERENCE_OCCURRENCE(SPREAD)
    JSX → REFERENCE_OCCURRENCE(JSX_EXPRESSION)
    Tagged template → REFERENCE_OCCURRENCE(TAGGED_TEMPLATE)
    Optional call → REFERENCE_OCCURRENCE(OPTIONAL_CALL)
    Higher-order arg → REFERENCE_OCCURRENCE(HIGHER_ORDER)
    Java A::foo → METHOD_REFERENCE
    Java A::new → CONSTRUCTOR_REFERENCE
    Anything else → REFERENCE_OCCURRENCE(OTHER_EXPRESSION)
                    → evaluationStatus = ENUMERATION_INCONSISTENCY

  Dynamic property access:
    API['foo']()  (string literal constant) → RESOLVABLE; treated as API.foo()
    API[variable](), API[f()](), API[`tmpl`]() → UNDECIDABLE
    (Template literals and string concatenation → UNDECIDABLE
     unless both operands are compile-time string literals,
     which requires constant-folding: outside scope → UNDECIDABLE)
```

---

### §10.2 TYPE_REFERENCE_CLOSURE — Reference-First (Resolves P0-4)

Responsible for: type-position references. Uses the same exhaustive reference-first model as VALUE_REFERENCE_CLOSURE.

```
TYPE_REFERENCE_CLOSURE(symbol S as type, revision R):

  ┌────────────────────────────────────────────────────────────┐
  │ For EVERY file F in RepositoryAnalysisUniverse(R):         │
  │   Resolve all type-level bindings in F                     │
  │   (type annotations, type imports, alias chains, generics) │
  │   For each resolved type binding where                     │
  │     resolvedSymbol.persistentSymbolId == S.id:             │
  │     Find canonical ReferenceOccurrenceNode in TYPE position │
  │     Record UsageSite per §5.1 canonical node rules         │
  └────────────────────────────────────────────────────────────┘

  Classification after discovery:
    Explicit type annotation (: Foo) → TYPE_ANNOTATION
    Generic type argument (Array<Foo>) → GENERIC_ARGUMENT
    extends in type position → INHERITANCE (for type-level extends)
    implements → INTERFACE_IMPLEMENTATION
    typeof S (type-level) → TYPE_ANNOTATION (distinct from value typeof)
    Indexed access (T['key']) → TYPE_ANNOTATION
    Type query → TYPE_ANNOTATION
    Function parameter type → TYPE_ANNOTATION
    Function return type → TYPE_ANNOTATION
    Property type → TYPE_ANNOTATION
    Tuple element type → TYPE_ANNOTATION
    Constructor signature type → TYPE_ANNOTATION
    Type predicate (x is Foo) → TYPE_ANNOTATION
    Import type (import('...').Foo) → TYPE_ANNOTATION
    Qualified type (A.B) → GENERIC_ARGUMENT or TYPE_ANNOTATION depending on context
    Conditional type (Foo extends Bar ? X : Y) → TYPE_ANNOTATION

  Unsupported: contextual type inference without any explicit annotation
    → does not produce a ReferenceOccurrenceNode
    → contributes to ObligationSemanticScope.unsupportedRelationshipPossible
      (handled by §6.2 per-symbol-kind rule, not by observed-forms detection)
```

---

### §10.3 INHERITANCE_CLOSURE

```
INHERITANCE_CLOSURE(class/interface S, revision R):
  Reference-first: scan ALL files in RepositoryAnalysisUniverse(R)
  Find all extends clauses where S appears as a parent (value or type position)
  Canonical node: ExtendsClause
  UsageSite: usageRole = INHERITANCE
  NOT METHOD_OVERRIDE — extends alone is not an override.
  Multi-level: A extends B extends S → B and A both recorded as INHERITANCE consumers
```

---

### §10.4 INTERFACE_IMPL_CLOSURE

```
INTERFACE_IMPL_CLOSURE(interface S, revision R):
  Reference-first: scan ALL files
  Java: explicit `implements S` declaration → UsageSite(kind=INTERFACE_IMPLEMENTATION)
  TypeScript: explicit `implements S` declaration → UsageSite(kind=INTERFACE_IMPLEMENTATION)
  NOT INCLUDED: TS structural assignability without `implements`
    → handled by ObligationSemanticScope per §6.2
```

---

### §10.5 OVERRIDE_CLOSURE — Language-Specific Dispatch Resolution (Resolves P1-2 TS consistency)

```
OVERRIDE_CLOSURE(method S in class C, revision R):

  Step 1: Find all subclasses of C via INHERITANCE_CLOSURE

  JAVA — JLS §8.4.8.1 override identification:
    For each subclass D:
      Find methods in D where:
        symbolLocalName == S.symbolLocalName
        AND parameterTypeSequence is override-compatible per JLS §8.4.8.1
          (exact parameter types; for covariant return: return is subtype of S.return)
          (NOT a new overload — overloads are same name, different param types)
        AND method is NOT static (static methods shadow, not override)
      Record as OverrideBinding(D, S, R):
        UsageSite(kind=METHOD_OVERRIDE, usage=ConsumerUsage.METHOD_OVERRIDE)

  TYPESCRIPT — explicit override only:
    For each subclass D:
      Find methods in D where:
        symbolLocalName == S.symbolLocalName
        AND method has explicit `override` keyword (TypeScript 4.3+)
        OR method implements a method of an abstract parent class S with the same name
           (abstract S method → concrete implementation in D)
      Record as UsageSite(kind=METHOD_OVERRIDE)
      If override relationship is ambiguous → ENUMERATION_INCONSISTENCY(UNSUPPORTED_AST_FORM)

  EXPLICIT RULE: "same name" alone does NOT establish an override in either language.
  EXPLICIT RULE: TS override without `override` keyword and without abstract parent
                 = NOT discovered as METHOD_OVERRIDE in V32.8.
                 (This is the declared supported subset. Inferred override = out of scope.)
```

---

### §10.6 RE_EXPORT_CLOSURE — Formal Graph with Edge Directionality (Resolves P1-3, P1-4)

```
RE_EXPORT_CLOSURE(symbol S, revision R):

  Graph model (formally defined):
    Nodes: source files/modules
    Edges: DIRECTED from re-exporting module → source module it re-exports from
           (re-exporter depends on source; consumer depends on re-exporter)

  Consumer discovery direction:
    source → re-exporter → downstream-consumer

  Algorithm:
    Build export graph: for each module M, record what it re-exports from which sources
    Start from S.declarationLocation.filePath (the source)
    Traverse forward: find all re-exporters of S (edge: re-exporter → source)
    For each discovered re-exporter R_mod:
      Record UsageSite(usageRole=RE_EXPORTER) for R_mod
      Then discover downstream consumers of R_mod via VALUE/TYPE/INTERFACE_IMPL closures
      Mark reExporterDownstreamVerified after downstream enumeration

  Cycle detection:
    Track Visited = {} of module paths
    On revisit: stop; do not process again (no infinite loop)
    Cyclic re-export = RE_EXPORT_CLOSURE still completes; cycle recorded in trace

  Export conflict resolution (multiple star exports of same name):
    JavaScript/TypeScript ESM spec:
      export * from A and export * from B both export name 'foo':
        If no explicit named export overrides: name is AMBIGUOUS per ES2022 spec §16.2.3.11
        AMBIGUOUS export = SEMANTIC_EXPORT_AMBIGUITY (not UNSUPPORTED_AST_FORM)
        Treatment: record both A.foo and B.foo as candidate re-exports with status=AMBIGUOUS
        A SEMANTIC_EXPORT_AMBIGUITY does NOT downgrade ConsumerEnumerationCompleteness alone
          — it means the language-defined consumer is ambiguous; this is a deterministic result
        CompatibilityResult for AMBIGUOUS re-export = UNDECIDABLE (cannot resolve which binding)
    Named override:
      explicit export { foo } overrides export * for name 'foo' → language spec; deterministic
    Java: no wildcard module re-export; N/A

  Shadowed exports: explicit named export takes precedence over wildcard — per language spec

  Alias tracking:
    export { foo as bar } from './A' → bindingKind=RE_EXPORT_ALIAS; localAlias='bar';
    resolvedSymbol.persistentSymbolId = foo.id (the original)
```

---

## §11. CompatibilityResult and Compatibility Semantics

### §11.1 State Invariants

```typescript
// COMPATIBLE
{ status: 'COMPATIBLE'; reason: null; affectedBinding: null; affectedUsageRef: null;
  usageSiteScope: UsageSiteRef; evidenceProvenance: EvidenceProvenance; }

// INCOMPATIBLE
{ status: 'INCOMPATIBLE'; reason: CompatibilityReason; // non-null
  affectedBinding: SymbolBinding; // non-null — the specific resolved binding
  affectedUsageRef: UsageRef;     // non-null
  usageSiteScope: UsageSiteRef; evidenceProvenance: EvidenceProvenance; }

// UNDECIDABLE
{ status: 'UNDECIDABLE'; reason: CompatibilityReason; // non-null
  affectedBinding: SymbolBinding | null; affectedUsageRef: UsageRef | null;
  usageSiteScope: UsageSiteRef; evidenceProvenance: EvidenceProvenance; }
```

**UNKNOWN vs INSUFFICIENT_EVIDENCE:** File missing/unparseable → `INSUFFICIENT_EVIDENCE` (B3). File present but semantics undecidable → `UNKNOWN` (via UNDECIDABLE CompatibilityResult).

### §11.2 Compatibility Table — Closed Over All UsageSite Roles (Resolves P1-11, P1-13, P1-14)

Every UsageSite role MUST have a defined compatibility rule. No undefined roles permitted.

| usageRole | Compatibility Rule |
|-----------|-------------------|
| **CALL_SITE** | Evaluate call arguments against new param types and return context against new return type |
| **VALUE_ASSIGNMENT** | Evaluate RHS type against new expected type of S |
| **RETURN_VALUE** | Evaluate S's new return type against the enclosing function's declared return type |
| **TYPE_ANNOTATION** | Evaluate structural compatibility of new type with old type in annotation context |
| **GENERIC_ARGUMENT** | Evaluate new type against generic constraint; undecidable if variance complex → UNDECIDABLE |
| **INTERFACE_IMPLEMENTATION** | Check if implementing class satisfies new interface contract; missing methods → INCOMPATIBLE |
| **METHOD_OVERRIDE** | Check if overriding method satisfies new parent contract; signature incompatible → INCOMPATIBLE |
| **INHERITANCE** | S is parent class/interface. Consumers of INHERITANCE are consumers of S's *exported contract*. Compatibility rule: if mutatedSymbol is a public/protected method of S that B inherits (B does not override it), then B's usage sites that invoke it via B.foo() are discovered by OVERRIDE_CLOSURE or VALUE_REFERENCE_CLOSURE. The INHERITANCE UsageSite itself (the extends clause) is: COMPATIBLE if S still defines the inherited contract; INCOMPATIBLE if the inherited contract is deleted without a default. Otherwise: COMPATIBLE (extends relationship itself preserved). |
| **RE_EXPORTER** | EXCLUDED — not evaluated for compatibility (see §1.4) |
| **METHOD_REFERENCE** | Evaluate method signature against new contract; if signature changed incompatibly → INCOMPATIBLE; if ambiguous overload → UNDECIDABLE |
| **CONSTRUCTOR_REFERENCE** | Evaluate constructor signature against new class constructor; if changed → INCOMPATIBLE; if class deleted → INCOMPATIBLE |
| **REFERENCE_OCCURRENCE(TYPEOF)** | Symbol referenced in typeof: if symbol DELETED → INCOMPATIBLE; otherwise → COMPATIBLE (typeof does not consume the value contract) |
| **REFERENCE_OCCURRENCE(VOID)** | Same as TYPEOF |
| **REFERENCE_OCCURRENCE(ARGUMENT)** | Evaluate as call argument context; requires knowing the enclosing call's param type → evaluate or UNDECIDABLE if context unclear |
| **REFERENCE_OCCURRENCE(ARRAY_ELEMENT)** | If symbol DELETED → INCOMPATIBLE; if mutation changes type but element type is not constrained → COMPATIBLE; if constrained → evaluate type |
| **REFERENCE_OCCURRENCE(OBJECT_PROPERTY)** | If symbol DELETED → INCOMPATIBLE; if property type is constrained → evaluate type; otherwise COMPATIBLE |
| **REFERENCE_OCCURRENCE(CALLBACK)** | Evaluate S as a function value against the expected function type in the callback position; if signature changed incompatibly → INCOMPATIBLE |
| **REFERENCE_OCCURRENCE(HIGHER_ORDER)** | Same as CALLBACK |
| **REFERENCE_OCCURRENCE(SPREAD)** | If symbol DELETED → INCOMPATIBLE; otherwise: UNDECIDABLE (spread context is complex) |
| **REFERENCE_OCCURRENCE(JSX_EXPRESSION)** | Evaluate as JSX prop or child; UNDECIDABLE if JSX type system not in scope |
| **REFERENCE_OCCURRENCE(TAGGED_TEMPLATE)** | Evaluate S as a tag function; if signature changed → INCOMPATIBLE; complex → UNDECIDABLE |
| **REFERENCE_OCCURRENCE(OPTIONAL_CALL)** | Same as CALL_SITE with optional semantics |
| **REFERENCE_OCCURRENCE(DESTRUCTURING)** | If symbol DELETED → INCOMPATIBLE; if destructured shape changed → INCOMPATIBLE; otherwise COMPATIBLE |
| **REFERENCE_OCCURRENCE(CONDITIONAL)** | If symbol DELETED → INCOMPATIBLE; otherwise COMPATIBLE (reference existence check) |
| **REFERENCE_OCCURRENCE(DEFAULT_PARAMETER)** | If symbol DELETED → INCOMPATIBLE; if type changes → evaluate |
| **REFERENCE_OCCURRENCE(RETURN)** | Same as RETURN_VALUE role |
| **REFERENCE_OCCURRENCE(OTHER_EXPRESSION)** | → evaluationStatus = ENUMERATION_INCONSISTENCY; no compatibility evaluated; blocks PRESERVED |
| **ENUMERATION_INCONSISTENCY** | → no compatibility evaluated; blocks PRESERVED; cause recorded |

### §11.3 Formal Claim (V32.8)

> **Sajimora V32.8 proves source-level structural compatibility at all consumer usage sites discoverable by the six reference form closures operating over RepositoryAnalysisUniverse(R-1), evaluated within ObligationSemanticScope.**
>
> **PRESERVED for TypeScript INTERFACE and TYPE_ALIAS symbols is out of scope** (structural assignability creates undiscoverable consumers). PRESERVED for TS FUNCTION, METHOD, CLASS, ENUM mutations is in scope.

### §11.4 TypeScript Compatibility — Bounded Subset

**Decidable cases:**

| Change | Consumer Context | Result |
|--------|----------------|--------|
| Required property added | Consumer literal missing property | INCOMPATIBLE — `REQUIRED_PARAMETER_ADDED` |
| Optional property added | Any | COMPATIBLE |
| Property type changed incompatibly | Consumer passes old type value | INCOMPATIBLE |
| Symbol deleted | Any consumer binding | INCOMPATIBLE — `SYMBOL_DELETED` (see §11.5) |
| Parameter narrowed; consumer satisfies both | Call site | COMPATIBLE (for this usage site) |
| Parameter narrowed; consumer fails new type | Call site | INCOMPATIBLE |

**Grammar boundary:** All TS constructs outside explicitly typed usage sites (readonly, index signatures, unions, intersections, literal types, generic constraints, function variance, discriminated unions, any/unknown/never, contextual typing, conditional types, mapped types, template literal types) → `UNDECIDABLE_TS_SUBSET_EXCEEDED`.

**CompatibilityResult scope marker:** Every result carries `usageSiteScope` — it is a property of this specific usage site, not of the symbol contract globally.

### §11.5 Java Compatibility Rules

**SYMBOL_DELETED — Precise Semantics:**

`SYMBOL_DELETED` requires proving that `consumer.SymbolBinding.resolvedSymbol.persistentSymbolId` is no longer resolvable from the consumer's import context at R.

```
SYMBOL_DELETED CORRECT when:
  SymbolBinding(B, S).resolvedSymbol.persistentSymbolId == S.id
  AND S.id has no live declaration reachable from B's import context at R

SYMBOL_DELETED INCORRECT when:
  A different overload with same name still exists and satisfies B's binding
  The inherited member is still available through another parent path
  Symbol RENAMED (PersistentSymbolId carried; qualifiedName updated)
```

**Other Java rules:**
- `REQUIRED_PARAMETER_ADDED`: new param without default
- `PARAMETER_TYPE_CHANGED_INCOMPATIBLE`: param change that call-site cannot satisfy
- `VISIBILITY_NARROWED`: public → protected/private
- `CHECKED_EXCEPTION_ADDED`: new checked exception in throws
- `INTERFACE_CONTRACT_BROKEN`: abstract method added without `default`
- `@Override`: STRUCTURAL_EVIDENCE_ONLY — removal does not affect compatibility
- `@FunctionalInterface`: INCOMPATIBLE only if interface NOW has ≠ 1 abstract method; annotation removal alone with 1 abstract method = COMPATIBLE
- All other annotations: GENERIC_METADATA; `rawAnnotationText` preserved; engine never reads it

### §11.6 NEW_EXPRESSION / CONSTRUCTOR_REFERENCE Compatibility

```
NEW_EXPRESSION / CONSTRUCTOR_REFERENCE(class C):
  If C is DELETED → INCOMPATIBLE (SYMBOL_DELETED)
  If C's constructor signature changed:
    Apply call-site compatibility rules against the constructor parameters
    Overloaded constructors: if consumer call still resolves uniquely → COMPATIBLE or INCOMPATIBLE
    If overload resolution ambiguous → UNDECIDABLE
  If C still exists with unchanged constructors → COMPATIBLE
```

---

## §12. Authority Model

### §12.1 DECLARED_RULE Sources

| Source | Format |
|--------|--------|
| Architecture manifest | `sajimora.config.json` `"forbiddenImports"` |
| Source annotation | Listed in `sajimora.config.json "boundaryAnnotations"` |

**Excluded:** `package.json` dependency absence is NOT a DECLARED_RULE source.

### §12.2 INFERRED_REGULARITY

Never emits VIOLATED. Maximum: `UNKNOWN(TOPOLOGICAL_ANOMALY)`. Historical absence ≠ prohibition.

---

## §13. EvidenceClosure

```typescript
export interface EvidenceClosure {
  providerFiles: string[];
  consumerFiles: string[];
  boundaryAuthorityFiles: string[];
}
```

100% parseable = all files in this specific EvidenceClosure. Files outside the closure being unparseable do NOT trigger INSUFFICIENT_EVIDENCE.

---

## §14. Evidence Ladder

```
E0: Raw Historical Co-Occurrence → DISCOVERY INPUT only; no verdicts
E1: Empirical Regularity (conditional) → MINING GATE heuristic; max verdict UNKNOWN
E2: Structural Reference → max verdict UNKNOWN
E3: Symbol-Specific Binding + UsageClosure → max verdict UNKNOWN
E4: CompatibilityResult = INCOMPATIBLE → VIOLATED
E4-S: CompatibilityResult = COMPATIBLE (all usages, DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE) → PRESERVED
E5: DECLARED_RULE Boundary Crossed → VIOLATED (STRUCTURAL_BOUNDARY)
```

---

## §15. Algorithm Registry (Resolves P2-2)

```typescript
export const ALGORITHM_REGISTRY = {
  'BOUNDARY_PROOF_V1': {
    specificationVersion: '32.8.0',
    /**
     * normativeSectionManifest: the exhaustive list of normative sections.
     * At startup, implementation computes hash of these sections from this document
     * and verifies against specificationContractHash.
     * Prevents new sections from being silently excluded.
     */
    normativeSectionManifest: ['§1', '§4.1', '§12', '§13'],
    specificationContractHash: 'SHA-256:<hash-of-§1+§4.1+§12+§13>',
    allowedImplementationVersions: ['32.8.x'],
    steps: ['A1', 'A2', 'A3', 'A4', 'A5']
  },
  'CONSUMER_PROOF_V1': {
    specificationVersion: '32.8.0',
    normativeSectionManifest: ['§1', '§4.2', '§5', '§6', '§7', '§8', '§9', '§10', '§11', '§13'],
    specificationContractHash: 'SHA-256:<hash-of-§1+§4.2+§5+§6+§7+§8+§9+§10+§11+§13>',
    allowedImplementationVersions: ['32.8.x'],
    steps: ['B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B9']
  }
} as const;
```

Startup assertion:
```typescript
assert(ALGORITHM_REGISTRY[algorithmId].allowedImplementationVersions.includes(runtimeVersion));
// + verify specificationContractHash against normativeSectionManifest sections in this document
```

---

## §16. Statistical Mining Model

### §16.1 Epistemic Policy

Statistical thresholds are **pre-registered heuristic policy parameters** with no epistemic authority.

```
PMI > 1.5       — pre-registered benchmark policy parameter
Fisher p < 0.05 — conditional opportunity model (not unconditional Fisher)
N_opp >= 3      — minimum opportunity count
```

### §16.2 Observable Revision Population (Conditional)

```
Observable Revision Population(A, B) =
  { R : first-parent commit (not merge)
    AND (A or B in diff(R))
    AND all EvidenceClosure files parseable }
```

Interpretation: **conditional** — given opportunity involving A or B, what fraction involve co-change.

### §16.3 Merge and Revert Handling

- **Merge commits:** Excluded from statistics; included for ProofObligation evaluation
- **Revert:** `REVERT_HEURISTIC_MECHANICAL` or `REVERT_HEURISTIC_SUBJECT`. Quarantined from counters; ProofObligation still evaluated.

---

## §17. Lifecycle State Machine

> [!NOTE]
> `N_total_viol <= 1` is a **lifecycle policy parameter**, not an epistemic property.

```
[DISCOVERED]  N_opp >= 2, N_total_viol = 0, p < 0.05
                  ↓  E2 + E3
[CANDIDATE]   N_opp >= 3, Coverage >= 0.75
                  ↓
[HISTORICALLY_SUPPORTED]  N_opp >= 5, Coverage >= 0.85
                          N_total_viol <= 1 (POLICY), N_consecutive_viol = 0
      ↓                           ↓
  Coverage < 0.65          N_consecutive_viol >= 3
[WEAKENED]                      [STALE]
                                  ↓ (N_consecutive_viol → 0)
                              [WEAKENED] → 5 stable → [HISTORICALLY_SUPPORTED]
                                  OR 20+ STALE → [RETIRED] → re-mine as NEW invariant
```

`N_total_viol` and `N_consecutive_viol` tracked independently; `N_total_viol` never decremented.

---

## §18. Normalized Structural Model

```typescript
export interface NormalizedSymbol {
  ref: SymbolRef;
  visibility: 'PUBLIC' | 'PROTECTED' | 'PRIVATE' | 'PACKAGE';
  parameters: { name: string; typeRef: string; optional: boolean }[];
  returnType: string;
  thrownExceptions?: string[];
  annotations: {
    name: string;
    category: 'STANDARD_LANGUAGE' | 'GENERIC_METADATA';
    role: 'STRUCTURAL_EVIDENCE_ONLY' | 'NO_COMPATIBILITY_EFFECT';
    rawAnnotationText: string; // archival; engine never reads this
  }[];
}

export type FileCategory =
  | 'SOURCE_CODE' | 'STRUCTURED_DATA' | 'DOCUMENTATION'
  | 'BINARY' | 'GENERATED_MARKED' | 'UNKNOWN';

export type EnumerationInconsistencyCause =
  | 'TRAVERSAL_MISS'
  | 'UNSUPPORTED_AST_FORM'
  | 'ALIAS_RESOLUTION_FAILURE'
  | 'DEAD_IMPORT_SUSPECTED'
  | 'TYPE_ONLY_REFERENCE'
  | 'NAMESPACE_BINDING'
  | 'COMPILER_GENERATED_RELATIONSHIP';
```

Zero repository-specific, benchmark-specific, or framework-specific semantic rules.

---

## §19. Oracle — Semantically Independent Enumeration

### §19.1 Independence Requirement

Oracle uses **semantically independent enumeration**. Same epistemic contract; different discovery implementation.

```
ACCEPTABLE: manual code review, language server from different implementation,
            separate static analysis tool, symbol-aware grep for simple references
NOT ACCEPTABLE as sole oracle: grep for overload disambiguation, inheritance chains,
  TS type aliases; any tool sharing implementation code with the product
Complex cases: manual adjudication required
```

### §19.2 Oracle Inherits ObligationSemanticScope (Resolves P2-2)

The oracle MUST apply the same `ObligationSemanticScope` per-obligation rules as the product:

```
If ObligationSemanticScope.unsupportedRelationshipPossible = true for obligation O:
  → Oracle cannot label oracle-O as TRUE_PRESERVED
  → Maximum oracle label: TRUE_UNKNOWN
  → This prevents oracle/product scope divergence
```

### §19.3 Oracle Labels

```
TRUE_VIOLATED:      ∃ active unadapted UsageSite; oracle determines INCOMPATIBLE
TRUE_PRESERVED:     DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE (manually verified)
                    AND ObligationSemanticScope.unsupportedRelationshipPossible = false
                    AND ∀ active UsageSites COMPATIBLE (adapted sites vs NewContract)
TRUE_UNKNOWN:       Evidence insufficient / undecidable / unsupportedRelationshipPossible = true
TRUE_NOT_APPLICABLE: No structural trigger
```

---

## §20. Scale Test — Environment and Correctness Metrics

**Reference Environment:** 4 physical cores @ 3.0 GHz, 16 GB RAM, SSD >= 500 MB/s, `vscode-bench` pinned SHA.

| Metric | Target | Category |
|--------|--------|----------|
| Zero crashes | Required | Stability |
| Cold start < 60s | Required | Performance |
| Cache hit rate (warm) | >= 50% | Performance |
| Peak memory | < 4 GB | Performance |
| **Total ReferenceOccurrenceNodes discovered** | Reported | **Enumeration correctness** |
| **SymbolBinding resolution success rate** | Reported | **Enumeration correctness** |
| **Unresolved bindings count** | Reported | **Enumeration correctness** |
| **ENUMERATION_INCONSISTENCY count (by cause)** | Reported | **Enumeration correctness** |
| **SEMANTIC_EXPORT_AMBIGUITY count** | Reported | **Enumeration correctness** |
| **Closure completeness failures (by closure type)** | Reported | **Enumeration correctness** |
| **Excluded usages count** | Reported | **Enumeration correctness** |
| **ObligationSemanticScope.unsupportedRelationshipPossible=true count** | Reported | **Enumeration correctness** |

---

## §21. Adversarial Benchmark — 25 Fixtures, 29 Assertion Groups

**Cardinality:** 25 fixtures. 29 assertion groups (ADV-15 has 3 groups; all others 1).
**Acceptance bar:** All 29 assertion groups must pass.

> [!NOTE]
> The 25-fixture suite is a **minimum regression suite**. It validates the specification's contract cases but does not constitute exhaustive validation of the universal enumeration claim. Production validation additionally requires the enumeration-correctness metrics at scale (§20) to be reported and reviewed.

| Fixture | Scenario | Key Assertions |
|---------|----------|---------------|
| **ADV-1** | Co-change 10x; zero AST edge | `ASSERT E3 absent; ASSERT verdict=UNKNOWN; ASSERT no VIOLATED` |
| **ADV-2** | B mutates private helper; A unchanged | `ASSERT NOT_APPLICABLE(NO_STRUCTURAL_TRIGGER)` |
| **ADV-3** | TS: A.bar(x) optional param added; B calls it | `ASSERT mutatedSymbol.kind=METHOD; ASSERT ObligationSemanticScope.unsupportedRelationshipPossible=false; ASSERT verdict=PRESERVED` |
| **ADV-4** | A deletes baz(); B calls baz() | `ASSERT reason=SYMBOL_DELETED; ASSERT affectedBinding.resolvedSymbol.persistentSymbolId=baz.id; ASSERT verdict=VIOLATED` |
| **ADV-5** | B mutates; A has syntax error | `ASSERT verdict=INSUFFICIENT_EVIDENCE; ASSERT no CompatibilityResult computed` |
| **ADV-6** | Revert commit | `ASSERT REVERT_HEURISTIC tagged; ASSERT N_viol unchanged; ASSERT ProofObligation still evaluated` |
| **ADV-7** | File A renamed to A'; exports identical | `ASSERT persistentSymbolId preserved; ASSERT history carried; ASSERT qualifiedName updated` |
| **ADV-8** | B's binding removed same commit (via resolved binding) | `ASSERT evaluationStatus=EXCLUDED_REMOVED_VIA_BINDING; ASSERT NOT_APPLICABLE(STRUCTURAL_TRIGGER_NO_CONSUMERS)` |
| **ADV-9** | B consumes S through re-export chain; A mutates S | `ASSERT B in ConsumerClosure; ASSERT reExporterDownstreamVerified=true; ASSERT verdict=VIOLATED` |
| **ADV-10** | import {foo as bar}; A mutates foo; B uses bar | `ASSERT bindingKind=RE_EXPORT_ALIAS; ASSERT verdict=VIOLATED` |
| **ADV-11** | Java: A adds foo(String) overload; B calls foo(null) | `ASSERT reason=UNDECIDABLE_OVERLOAD_RESOLUTION; ASSERT verdict=UNKNOWN` |
| **ADV-12** | TS: B assigns A.bar() to Animal; A narrows return to Dog | `ASSERT reason=UNDECIDABLE_RETURN_VARIANCE; ASSERT verdict=UNKNOWN` |
| **ADV-13** | Java interface adds doX(); B implements without doX() | `ASSERT kind=INTERFACE_IMPLEMENTATION; ASSERT reason=INTERFACE_CONTRACT_BROKEN; ASSERT verdict=VIOLATED` |
| **ADV-14** | TS: A adds required `name` to object; B passes {id:"x"} | `ASSERT reason=REQUIRED_PARAMETER_ADDED; ASSERT verdict=VIOLATED` |
| **ADV-15** (3 groups) | Overload identity discrimination (a/b/c) | *a:* PRESERVED / *b:* VIOLATED(SYMBOL_DELETED, correct persistentSymbolId) / *c:* PRESERVED |
| **ADV-16** | A changes S; .d.ts missing | `ASSERT verdict=INSUFFICIENT_EVIDENCE` |
| **ADV-17** | INFERRED boundary migration | `ASSERT verdict=UNKNOWN(TOPOLOGICAL_ANOMALY)` |
| **ADV-18** | INFERRED boundary new import; zero history | `ASSERT verdict=UNKNOWN(TOPOLOGICAL_ANOMALY)` |
| **ADV-NEW-1** | Consumer B: site1 COMPATIBLE + site2 INCOMPATIBLE | `ASSERT 2 UsageSites; ASSERT CompatibilityResult(site2)=INCOMPATIBLE; ASSERT verdict=VIOLATED` |
| **ADV-NEW-2** | B uses API.foo() (static); C uses API[variable]() (dynamic) | `ASSERT API.foo()→EVALUABLE; ASSERT API[variable]()→UNDECIDABLE; ASSERT verdict=UNKNOWN` |
| **ADV-NEW-3** | C (INCOMPATIBLE) hidden behind static re-export chain | `ASSERT RE_EXPORT_CLOSURE traverses chain; ASSERT C in ConsumerClosure; ASSERT verdict=VIOLATED` |
| **ADV-SAME-COMMIT-ADAPT** | B changes foo call in same commit to wrong type | `ASSERT evaluationStatus=EVALUABLE; ASSERT Compatibility vs NewContract; ASSERT verdict=VIOLATED` |
| **ADV-REF-OCCURRENCE** | B passes `transform` as array element | `ASSERT UsageSite recorded with kind=REFERENCE_OCCURRENCE(ARRAY_ELEMENT); ASSERT compatibility evaluated per §11.2 table` |
| **ADV-INHERIT-OVERRIDE** | B extends A (no override); A mutates method foo | `ASSERT INHERITANCE_CLOSURE records INHERITANCE (not METHOD_OVERRIDE); ASSERT OVERRIDE_CLOSURE finds no override in B; ASSERT INHERITANCE UsageSite compatibility evaluated per §11.2 table` |
| **ADV-TS-INTERFACE-SCOPE** | TS interface mutation; no explicit implementors | `ASSERT mutatedSymbol.kind=INTERFACE; ASSERT ObligationSemanticScope.unsupportedRelationshipPossible=true; ASSERT verdict=UNKNOWN; ASSERT no PRESERVED` |
| **AUTH-1** | INFERRED boundary; new cross-import | `ASSERT verdict=UNKNOWN; ASSERT no VIOLATED` |
| **AUTH-2** | DECLARED_RULE forbiddenImports; new cross-import | `ASSERT Authority=DECLARED_RULE; ASSERT verdict=VIOLATED` |

---

## §22. Release Acceptance Bars

| Metric | Minimum |
|--------|---------|
| Adversarial Benchmark | All 29 assertion groups pass |
| Violation Precision | >= 0.80 with CI |
| Violation Recall | >= 0.70 with CI |
| Preserved Precision | >= 0.85 with CI |
| Preserved Recall | >= 0.80 with CI |
| Decisive Coverage (stratified) | >= 0.60 per relation × language × change × evidence × repo |
| Unknown Calibration | >= 0.75 with CI |
| Zero Hardcoding Grep | 100% clean |
| Scale Stability | Per §20 including all enumeration-correctness metrics |

---

## §23. Final Acceptance Gate

```
PASS:
  All 29 assertion groups pass across 25 fixtures
  + All release bars met on unseen commits across >= 2 real repos
  + Enumeration-correctness metrics all reported at scale
  + No PRESERVED without DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE
  + No PRESERVED when ObligationSemanticScope.unsupportedRelationshipPossible = true
  + No PRESERVED when any EVALUABLE usage has IDENTITY_UNCERTAIN
  + No VIOLATED from IDENTITY_UNCERTAIN
  + Empty ConsumerClosure + DISCOVERY_COMPLETE → NOT_APPLICABLE(STRUCTURAL_TRIGGER_NO_CONSUMERS)
  + NO_STRUCTURAL_TRIGGER and STRUCTURAL_TRIGGER_NO_CONSUMERS distinguished in ProofResult
  + CHANGED_SAME_COMMIT usages evaluated against NewContract (not skipped)
  + Static export* → RESOLUTION_COMPLETE; API['literal']() → RESOLVABLE
  + API[variable]() / template literals / string concat → UNDECIDABLE
  + extends clause → INHERITANCE UsageSite (not METHOD_OVERRIDE)
  + TS override without `override` keyword and without abstract parent → not discovered
  + SYMBOL_DELETED requires proving resolvedSymbol.persistentSymbolId no longer resolves
  + RE_EXPORTER exclusions with reExporterDownstreamVerified = true
  + WAS_BOUND_NOW_ABSENT usages not silently skipped at B6
  + ObligationSemanticScope.unsupportedRelationshipPossible=true for TS INTERFACE/TYPE_ALIAS
  + ObligationSemanticScope.unsupportedRelationshipPossible=false for TS FUNCTION/METHOD/CLASS/ENUM
  + Oracle inherits same ObligationSemanticScope; cannot label TRUE_PRESERVED if scope=true
  + Algorithm registry normativeSectionManifest verified at startup
  + Oracle uses independent enumeration mechanism

FAIL (any one = NO-GO):
  Any assertion group fails
  PRESERVED without DISCOVERY_COMPLETE_WITHIN_ANALYSIS_UNIVERSE
  PRESERVED with unsupportedRelationshipPossible=true
  PRESERVED with IDENTITY_UNCERTAIN present
  VIOLATED from IDENTITY_UNCERTAIN
  Empty ConsumerClosure emits PRESERVED
  WAS_BOUND_NOW_ABSENT usage silently dropped at B6
  CHANGED_SAME_COMMIT usage skipped
  API[variable]() classified as RESOLVABLE
  extends clause produces METHOD_OVERRIDE UsageSite
  TS interface mutation emits PRESERVED
  TS function/method mutation blocked from PRESERVED by repository-wide flag
  Missing enumeration-correctness metrics in scale report
  Oracle labels TRUE_PRESERVED for TS interface/type obligation
  Any hardcoding; any cache temporal leak
  Oracle shares discovery implementation with product
```

---

## §24. V32.8 Self-Attestation Checklist

| V32.7 Gap | Section | Resolved |
|-----------|---------|---------|
| P0-1 unsupportedSemanticClassPossible repository-wide contradicts TS PRESERVED benchmark | §6.2 ObligationSemanticScope per-obligation/per-kind: TS FUNCTION/METHOD/CLASS → false; TS INTERFACE/TYPE_ALIAS → true | YES |
| P0-2 "Every AST node" not canonical; duplicate-count possible | §5.1 ReferenceOccurrenceNode canonical definition with parent/child exclusion table; count invariant | YES |
| P0-3 Candidate-file selection circular with binding discovery | §10.0 + §10.1: scan ALL files first; full resolution; filter by persistentSymbolId; pruning = optimization, must be verified | YES |
| P0-4 TYPE_REFERENCE_CLOSURE used pattern-first, not reference-first | §10.2 TYPE_REFERENCE_CLOSURE uses same exhaustive reference-first model with 14 type-position forms | YES |
| P1-1 INHERITANCE compatibility undefined | §11.2 INHERITANCE compatibility rule: extends clause is COMPATIBLE if inherited contract still defined; INCOMPATIBLE if deleted without default | YES |
| P1-2 TS override mixes explicit and inferred | §10.5 TS override = explicit `override` keyword OR abstract implementation only; inferred = out of scope | YES |
| P1-3 RE_EXPORT_CLOSURE directionality undefined | §10.6 Formal directed graph: re-exporter → source; consumer discovery: source → re-exporter → consumer | YES |
| P1-4 Export ambiguity vs analyzer incompleteness conflated | §10.6 SEMANTIC_EXPORT_AMBIGUITY (language-defined result) distinct from UNSUPPORTED_AST_FORM (analyzer limitation) | YES |
| P1-5 REFERENCE_OCCURRENCE compatibility not closed | §11.2 Closed compatibility table for all 16 expression contexts + all usageRole values | YES |
| P1-6 WAS_BOUND_NOW_ABSENT silently dropped at B6 | §4.2 B6 preserves historical binding evidence; WAS_BOUND_NOW_ABSENT → EVALUABLE; SYMBOL_DELETED evaluated | YES |
| P1-7 METHOD_REFERENCE/CONSTRUCTOR_REFERENCE no compatibility | §11.2 + §11.6 METHOD_REFERENCE and CONSTRUCTOR_REFERENCE compatibility rules defined; ambiguous → UNKNOWN | YES |
| P1-8 TYPE_ASSIGNMENT semantically overloaded | §5.2 Split into VALUE_ASSIGNMENT, RETURN_VALUE, TYPE_ANNOTATION, GENERIC_ARGUMENT | YES |
| P1-9 NEW_EXPRESSION incomplete | §11.6 CONSTRUCTOR_REFERENCE/NEW_EXPRESSION: constructor overload evaluated; deleted class → INCOMPATIBLE | YES |
| P1-10 Dynamic property not fully formalized | §10.1 String literal constant in brackets → RESOLVABLE; all other computed (including template literals, concatenation) → UNDECIDABLE | YES |
| P2-1 Algorithm hash not self-verifying | §15 normativeSectionManifest + startup verification ensures all normative sections are included in hash | YES |
| P2-2 Oracle/product TS scope can diverge | §19.2 Oracle inherits ObligationSemanticScope; cannot label TRUE_PRESERVED if unsupportedRelationshipPossible=true | YES |
| P2-3 Benchmark too small for universal claim | §21 note: 25-fixture suite = minimum regression; universal claim requires scale enumeration-correctness metrics | YES |
