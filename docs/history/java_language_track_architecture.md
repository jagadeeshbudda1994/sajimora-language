# Java Language Track — Architecture Report
## Sajimora v32.9 · Read-Only Audit · 2026-09-21

---

## 0. Status Correction Notice (added 2026-10-17)

This report was written as a **pre-implementation audit** on 2026-09-21. Section 11
records progress notes that were appended as phases landed, and the notes freeze at
Phase J-7 (last committed `2d6ee68`, 2026-10-02). The working tree at `072edaa`
contains Java phases J-8 through J-12 that this document does not describe. Treat
Section 11 as a historical log, not as the current capability inventory.

One claim in that log was inaccurate and is corrected in place below rather than
rewritten, so the original wording remains auditable:

> **Phase J-7 — Certification evaluation and Java F0 profile `[COMPLETED]`**

Phase J-7 delivered the *artifacts* it lists. It did **not** deliver a working Java
certification pathway, and under the current design it cannot. No input, repository
or mutation can produce a certified Java verdict (`COMPATIBLE` / `INCOMPATIBLE`)
through `scripts/sajimora/analyzeJava.ts`. Three unconditional fail-closed returns
make the outcome structurally impossible; each carries a comment stating that it is
deliberate. See [`java-v1-certification-boundary.md`](file:///e:/sajimora-v32/java-v1-certification-boundary.md)
for the evidence and [`java-certification-readiness.md`](file:///e:/sajimora-v32/java-certification-readiness.md)
for what would have to be built.

The correction is limited to status wording and benchmark provenance. Implementation
behavior, schemas and test names are unchanged.

---

## 1. Executive Summary

Sajimora already contains Java-aware scaffolding in the `impact-analysis` package.
The certified F0/PR0–PR5 pipeline is entirely TypeScript-specific and **must not be touched**.
A Java track can be introduced safely as a new `LanguageAnalysisAdapter` alongside the existing
`typescript-v1` adapter, feeding only the advisory path while the reconciliation policy
(`casebgoal.md §Phase 7`) ensures the certified tier is never polluted.

---

## 2. Existing Reusable Components

### 2.1 Already present in the codebase

| Component | Location | Relevance to Java |
|---|---|---|
| `LanguageAdapter<TTypeIR, TPolicy, TSnapshot, TASTNode>` interface | [`packages/core/src/sajimora/adapters/types.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/adapters/types.ts) | **Primary extension point** — Java adapter must implement this |
| `LanguageAdapterRegistry` | [`packages/core/src/sajimora/adapters/LanguageAdapterRegistry.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/adapters/LanguageAdapterRegistry.ts) | Needs `'java'` added to the `select()` discriminant |
| `JavaBindingKind` union (`J-1` through `J-12`) | [`packages/core/src/sajimora/types/binding.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/binding.ts#L24-L36) | All 12 Java binding forms are already classified |
| `ExplicitlyUndecidableReason` (`J-X1..J-X3`) | [`binding.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/binding.ts#L67-L69) | REFLECTION, DYNAMIC_PROXY, BYTECODE_MANIPULATION already enumerated |
| `SemanticScopeReason` (`JAVA_ALL_EXPLICIT`) | [`packages/core/src/sajimora/types/obligation.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/obligation.ts#L6) | Java's key semantic advantage over TS is already modelled |
| `JavaRoleExtractor` (regex-based structural parser) | [`packages/impact-analysis/src/extractors/javaRoleExtractor.ts`](file:///e:/sajimora-v32/packages/impact-analysis/src/extractors/javaRoleExtractor.ts) | Extracts package, imports, class/interface/enum/record decls, methods, annotations |
| `JavaDecl`, `JavaMethodDecl`, `JavaImport`, `JavaParseDetails` interfaces | same file | Starting point for Java IR; must be promoted into `@sajimora/core` |
| `parseJava()` in `OfflineDependencyGraph` | [`packages/impact-analysis/src/OfflineDependencyGraph.ts`](file:///e:/sajimora-v32/packages/impact-analysis/src/OfflineDependencyGraph.ts#L359-L410) | Single/wildcard import resolution, same-package refs, inheritance edges — STATIC_AST evidence |
| FQCN index (`javaClassMap`, `javaPackageMap`, `javaShortClassMap`) | `OfflineDependencyGraph` | Already built at graph construction time |
| `CanonicalReferenceOccurrence` / `UsageSite` | [`packages/core/src/sajimora/types/usage.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/usage.ts) | Language-neutral consumer reference model — reusable as-is |
| `SymbolRef` / `SymbolKind` | [`packages/core/src/sajimora/types/symbol.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/symbol.ts) | `FIELD` already exists alongside CLASS/METHOD/etc. |
| `RepositoryAnalysisUniverse` | [`packages/core/src/sajimora/types/closure.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/closure.ts#L26-L38) | Language-neutral file-discovery model — reusable for Java |
| `AdvisoryVerdict` + `AdvisoryImpactResult` | [`packages/analysis/src/sajimora/advisory/TypeScriptImpactAnalyzer.ts`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/advisory/TypeScriptImpactAnalyzer.ts#L8-L21) | Verdict/result schema shared with Java advisory path |
| `SnapshotFilesystem` (sealed Git materialization) | [`packages/analysis/src/sajimora/snapshots/SnapshotFilesystem.ts`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/snapshots/SnapshotFilesystem.ts) | OS-independent, reusable for Java source files |
| `DependencyEdge`, `EvidenceKind` | [`packages/impact-analysis/src/types.ts`](file:///e:/sajimora-v32/packages/impact-analysis/src/types.ts) | Already supports `STATIC_AST / DYNAMIC_AST / HEURISTIC` tiers |
| `normalizePath` / `normalizeModuleIdentity` | `packages/core/src/sajimora/types/closure.ts` | Cross-platform path helpers — reusable |
| `VerdictAuthority` reconciliation gates | [`packages/core/src/sajimora/authority/VerdictAuthority.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/authority/VerdictAuthority.ts) | Advisory findings never bypass Gates 1–10 |
| `canonicalJson` / `binaryCompare` | [`packages/core/src/sajimora/types/relation.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/relation.ts#L208-L231) | Deterministic hashing infrastructure |

### 2.2 What the existing Java code does NOT cover

- **No type-level IR for Java** — `JavaRoleExtractor` captures structural shapes (names, visibility, return type as raw string) but not a typed IR suitable for compatibility checking.
- **No field extraction** — fields are absent from `JavaMethodDecl` / `JavaDecl`.
- **No parameter extraction** — method parameter types and names are not parsed.
- **No method-body call-site extraction** — calls inside method bodies are absent.
- **No override resolution** — `@Override` annotation is captured but not matched to a super-type method.
- **No sealed-repository Java compiler host** — the existing work reads from the live filesystem.

---

## 3. Proposed Java Adapter Boundary

```
packages/
  core/
    src/sajimora/
      adapters/types.ts           ← add 'java' to LanguageAdapterRegistry.select()
      types/
        binding.ts                ← J-1..J-12 already present (no change)
        symbol.ts                 ← FIELD already present (no change)
        obligation.ts             ← JAVA_ALL_EXPLICIT already present (no change)
  analysis/
    src/sajimora/
      languages/
        typescript/               ← DO NOT TOUCH
        java/                     ← [NEW] Java language package
          JavaLanguageAdapter.ts  ← implements LanguageAdapter<JavaTypeIR, JavaPolicy, JavaSnapshotContext, JavaASTNode>
          ir/
            JavaTypeIR.ts         ← [NEW] Java-specific IR
            JavaTypeIRExtractor.ts← [NEW] extracts JavaTypeIR from parsed AST
          compatibility/
            JavaSemanticRules.ts  ← [NEW] implements LanguageSemanticRuleSet
          programs/
            JavaSealedCompilerHost.ts ← [NEW] sealed filesystem Java "compiler"
          identity/
            JavaIdentityGate.ts   ← [NEW] FQCN-based identity resolution
          advisory/
            JavaImpactAnalyzer.ts ← [NEW] advisory-only counterpart of TypeScriptImpactAnalyzer
  impact-analysis/
    src/
      extractors/
        javaRoleExtractor.ts      ← PROMOTE to richer AST; add fields, params, calls
```

The boundary rule: **Java adapter code only reads from the sealed `SnapshotFilesystem`
and outputs `CanonicalReferenceOccurrence` / `UsageSite` / `JavaTypeIR`**.
No Java compiler object ever crosses a snapshot boundary (mirrors the `DualProgramContext` invariant for TypeScript).

---

## 4. Java Declaration / Consumer Extraction Design

### 4.1 Declarations to extract

| Java construct | Mapped `SymbolKind` | Notes |
|---|---|---|
| `class Foo` | `CLASS` | Includes abstract, final, inner classes |
| `interface Foo` | `INTERFACE` | |
| `enum Foo` | `ENUM` | Enum constants are members |
| `record Foo` | `CLASS` (subkind `RECORD`) | Java 14+; components → fields |
| `void foo(...)` / `T foo(...)` | `METHOD` | Includes constructors as `METHOD` with name `<init>` |
| `T field` | `FIELD` | Instance and static |
| `@interface Foo` | `TYPE_ALIAS` (subkind `ANNOTATION`) | Annotation type |

### 4.2 Consumer relationship discovery

| Relationship | `UsageRole` | `JavaBindingKind` | Extraction mechanism |
|---|---|---|---|
| Single-type import | `VALUE_ASSIGNMENT` / `TYPE_ANNOTATION` | `J-1` | Already in `JavaRoleExtractor` |
| Wildcard import | varies | `J-2` | Already in `OfflineDependencyGraph.parseJava()` |
| Static single import | `CALL_SITE` | `J-3` | Regex + FQCN index |
| Static wildcard import | `CALL_SITE` | `J-4` | Package index + symbol presence |
| Qualified access (`com.acme.Foo.bar`) | `VALUE_ASSIGNMENT` | `J-5` | Regex on `codeOnly` |
| Same-package local decl reference | varies | `J-6` | Already in `OfflineDependencyGraph` |
| `extends ClassName` | `INHERITANCE` | `J-7` | Already extracted; needs `UsageRole` promotion |
| `implements InterfaceName` | `INTERFACE_IMPLEMENTATION` | `J-8` | Already extracted |
| `interface A extends B` | `INHERITANCE` | `J-9` | Needs addition |
| `ClassName::method` (method ref) | `METHOD_REFERENCE` | `J-10` | Needs addition |
| `ClassName::new` (constructor ref) | `CONSTRUCTOR_REFERENCE` | `J-11` | Needs addition |
| `new ClassName() { }` (anonymous class) | `INHERITANCE` | `J-12` | Needs addition |
| `@AnnotationName` usage | `TYPE_ANNOTATION` | `J-1` or `J-3` | Annotation index |
| Method call in body | `CALL_SITE` | `J-6` / `J-5` | Requires enhanced body parser |
| Parameter type reference | `TYPE_ANNOTATION` | `J-1` | Needs parameter extraction |
| Return type reference | `TYPE_ANNOTATION` | `J-1` | Needs return-type extraction |
| `throws ExceptionType` | `TYPE_ANNOTATION` | `J-1` | Advisory only |

### 4.3 Extraction modes

| Mode | Technology | Determinism | Suitable for |
|---|---|---|---|
| **Regex / line scanner** (existing) | `JavaRoleExtractor` | ✓ Deterministic | Structural shape, package/import/class |
| **Enhanced regex + FQCN index** | Extend existing | ✓ Deterministic | Field, param-type, return-type raw strings |
| **JavaParser (pure-Java open-source)** | [`javaparser.org`](https://javaparser.org/) — invoked via JVM subprocess or pre-compiled JSON | ✓ Deterministic when pinned | Full AST: method body calls, generics, lambda |
| **Eclipse JDT** | JVM subprocess | ✓ when version-pinned | Semantic type resolution (future certified path) |

> **Recommendation for this phase**: Use **enhanced regex** to extend `JavaRoleExtractor`
> for all declaration/consumer shapes. Add **JavaParser** as a subprocess option for body-level
> call extraction, consuming its JSON AST output in Node. Do NOT introduce JDT in this pass;
> it is a future certified-profile dependency only.

---

## 5. Java Type IR Design (`JavaTypeIR`)

The TypeScript `TypeScriptTypeIR` uses structural typing; Java uses **nominal typing**.
This fundamental difference means Java IR cannot reuse `TypeScriptTypeIR` but must
follow the same `BaseTypeIR` contract.

```
JavaTypeIR =
  | JavaPrimitiveTypeIR     // int, long, boolean, byte, char, short, float, double, void
  | JavaReferenceTypeIR     // FQCN + type arguments
  | JavaArrayTypeIR         // element type + dimensions
  | JavaWildcardTypeIR      // ? | ? extends T | ? super T
  | JavaTypeParameterIR     // <T extends Comparable<T>>
  | JavaUnionTypeIR         // not in Java source; only from multi-catch: catch (E1|E2 e)
  | JavaIntersectionTypeIR  // <T extends A & B>
  | JavaAnnotationTypeIR    // @interface shape
  | UnsupportedJavaTypeIR   // blockers: reflection, bytecode, etc.
```

### 5.1 `JavaReferenceTypeIR`

```typescript
interface JavaReferenceTypeIR extends BaseTypeIR {
  kind: 'JAVA_REFERENCE';
  fqcn: string;                           // e.g. "java.util.List"
  simpleNames: string[];                  // e.g. ["List"] for resolution trace
  typeArguments?: ReadonlyArray<JavaTypeIR>;
  isArray: false;
  resolutionStatus: 'RESOLVED' | 'UNRESOLVED' | 'AMBIGUOUS';
}
```

Key difference from TypeScript `TypeReferenceIR`: Java resolution is **explicit**
(every public member reference requires a visible declaration or qualified access).
`JAVA_ALL_EXPLICIT` in `SemanticScopeReason` captures this.

### 5.2 `JavaMethodSignatureIR`

```typescript
interface JavaParameterIR {
  name: string;
  type: JavaTypeIR;
  isVararg: boolean;
  isFinal: boolean;
  annotations: string[];
}

interface JavaMethodSignatureIR {
  name: string;
  returnType: JavaTypeIR;
  parameters: ReadonlyArray<JavaParameterIR>;
  typeParameters?: ReadonlyArray<JavaTypeParameterIR>;
  thrownExceptions?: ReadonlyArray<JavaReferenceTypeIR>;
  visibility: 'PUBLIC' | 'PROTECTED' | 'PACKAGE' | 'PRIVATE';
  modifiers: ReadonlyArray<'STATIC' | 'FINAL' | 'ABSTRACT' | 'SYNCHRONIZED' | 'NATIVE'>;
  annotations: string[];
  isConstructor: boolean;
  declarationOrdinal: number;
}
```

### 5.3 `JavaClassTypeIR` (callable via `ObjectTypeIR` analogy)

```typescript
interface JavaClassTypeIR extends BaseTypeIR {
  kind: 'JAVA_CLASS';
  fqcn: string;
  classKind: 'CLASS' | 'INTERFACE' | 'ENUM' | 'RECORD' | 'ANNOTATION';
  superClass?: JavaReferenceTypeIR;
  interfaces: ReadonlyArray<JavaReferenceTypeIR>;
  fields: ReadonlyArray<JavaFieldIR>;
  methods: ReadonlyArray<JavaMethodSignatureIR>;
  typeParameters?: ReadonlyArray<JavaTypeParameterIR>;
  visibility: 'PUBLIC' | 'PROTECTED' | 'PACKAGE' | 'PRIVATE';
  modifiers: ReadonlyArray<'ABSTRACT' | 'FINAL' | 'STATIC'>;
  annotations: string[];
}
```

---

## 6. Canonical IR Additions Required

The following additions to `@sajimora/core` are needed. **All are additive — no existing type changes.**

| File | Addition | Nature |
|---|---|---|
| [`types/binding.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/binding.ts) | None — J-1..J-12 complete | ✓ Already done |
| [`types/obligation.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/obligation.ts) | None — `JAVA_ALL_EXPLICIT` exists | ✓ Already done |
| [`types/symbol.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/symbol.ts) | `'RECORD'` as subkind (or reuse CLASS) | Minor additive |
| [`adapters/types.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/adapters/types.ts) | `LanguageContractIR.declarationKind` needs `'FIELD'` | Additive union member |
| [`adapters/LanguageAdapterRegistry.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/adapters/LanguageAdapterRegistry.ts) | Add `'java'` to `select()` discriminant | Minor extension |
| `types/relation.ts` | `LanguageContractIR.declarationKind` → add `'FIELD'`, `'CONSTRUCTOR'` | Additive |
| `types/usage.ts` | `ReferenceExpressionContext` → add `'JAVA_INSTANCEOF'`, `'JAVA_CAST'` | Additive |
| New: `types/java.ts` | Export all `JavaTypeIR` variants | New file |

> **Critical invariant**: `LanguageContractIR.schemaVersion` stays `'SAJIMORA_LANGUAGE_CONTRACT_V1'`.
> Java fills the same `contractType` slot with `JavaTypeIR` via the generic parameter `TTypeIR`.

---

## 7. Java → TypeScript Cross-Language Integration Boundaries

### 7.1 What is safe to state today

| Boundary | Status | Rationale |
|---|---|---|
| File-level dependency edge (`.java` → `.java`) | ✓ Static, deterministic | `OfflineDependencyGraph.parseJava()` already produces STATIC_AST edges |
| Package declaration extraction | ✓ | `JavaRoleExtractor.parseStructure()` |
| Import declaration extraction | ✓ | Already done |
| Class/interface/enum/record name + kind | ✓ | Already done |
| Inheritance / implements edges | ✓ | Already done |
| Annotation name detection | ✓ | Already done |

### 7.2 What must **never** be assumed

| Assumption | Why forbidden |
|---|---|
| Java method signature ≅ TypeScript function signature | Types are nominally typed in Java, structurally typed in TS; a `String` parameter is not semantically equivalent to a TS `string` |
| Java `null` ≅ TypeScript `undefined \| null` | Java nullability is unannotated by default; strictNullChecks has no Java equivalent without JSR-305/Kotlin-null annotations |
| Certified PRESERVED in Java implies PRESERVED in TypeScript consumers | Cross-language certified certification is explicitly deferred per the design constraint |
| Java advisory verdict upgrades a TS UNKNOWN | The reconciliation policy (`casebgoal.md §Phase 7`) forbids this |

### 7.3 Cross-language integration surface (future advisory only)

When a TypeScript file imports types from a Java-generated type definition (`.d.ts`
from `tsc --declaration` or a hand-authored bridge), the advisory path may trace:

```
Java class change
  → .d.ts declaration change (separate TS analysis run)
    → TypeScript consumer impact (advisory)
```

This requires two independent sealed analyses and a manual bridge linkage.
It is **advisory only** in any near-term profile.

---

## 8. Certification Eligibility Assessment

> **Current state (2026-10-17)**: the tables below describe *what could* be certified
> after a future source-bound evidence profile is built. As of `072edaa` the count of
> capabilities Sajimora can certify for Java is **zero** — not because each row below
> fails its prerequisites, but because the V1 checker has no acceptance path at all. The
> nearest thing to a delivered source-bound verifier is the `JavaPrimitiveInterface*`
> family (a source-fact leaf reader plus two checkers that do return
> `VERIFIED_SOURCE_PROPOSITION`). It is tested, exported, and **not wired into any
> production entry point**. Its outputs are narrow declaration propositions, not
> `COMPATIBLE` / `INCOMPATIBLE` verdicts, and its own source comments say so: "A
> source-fact leaf checker, NOT a Java compatibility/certification checker" and "still
> require a soundness/correspondence proof before these facts can support a registered F0
> proof checker".

### 8.1 Certifiable (eventual future profile)

| Capability | Certification prerequisites |
|---|---|
| Java public API declaration extraction (class name, method names, parameter type names, return type names, visibility modifiers) | Sealed sealed repository; pinned JavaParser version; deterministic ordinal assignment; adversarial test suite |
| Java inheritance / implements graph | As above + FQCN index completeness proof |
| Java import binding classification (J-1 through J-9) | As above + wildcard resolution proof |
| Java semantic scope `JAVA_ALL_EXPLICIT` for value-level consumers | Already encoded in obligation model |

### 8.2 Advisory-only (cannot be certified in this architecture cycle)

| Capability | Reason |
|---|---|
| Method body call-site discovery | Requires JavaParser or JDT; currently regex-only |
| Generic type argument compatibility | Erasure + wildcard capture require JDT resolution |
| Annotation-processor-generated code | Cannot be seen in sealed source trees |
| Reflection / dynamic proxies | `J-X1..J-X3` explicitly undecidable |
| Cross-language (Java→TypeScript) certified verdict | Semantic equivalence not established |
| Spring/Jakarta dependency injection consumers | Runtime framework — cannot be statically resolved |

---

## 9. Dependencies and Tooling

### 9.1 No new runtime npm dependencies required for Phase 1 (regex extractor)

The enhanced `JavaRoleExtractor` can cover all declaration-level extraction using the existing Node.js runtime.

### 9.2 Future dependency for body-level call extraction

| Option | Mechanism | Pros | Cons |
|---|---|---|---|
| **JavaParser** (recommended) | JVM subprocess, outputs JSON AST | True AST; pinnable; deterministic | Requires JVM on analysis host |
| **tree-sitter-java** (npm) | Native Node binding; no JVM | Fast; no JVM | Less precise symbol resolution |
| **Eclipse JDT** | JVM subprocess + classpath | Full semantic resolution | Heavy; requires compiled `.class` files |

> For sealed-repository analysis, **tree-sitter-java** is the minimum viable
> parser for Phase 2 (no JVM required, deterministic, license: MIT).
> JavaParser is preferred for Phase 3+ where parameter type precision matters.

### 9.3 Version pinning requirements

| Tool | Pinning requirement |
|---|---|
| tree-sitter-java | Exact version in `package.json`; checked hash |
| JavaParser | Exact Maven artifact hash in a `tools/` directory |
| JDT (future) | Exact Eclipse release; reproducible build |

---

## 10. Risks

| Risk | Severity | Mitigation |
|---|---|---|
| **Regex false positives** in `parseJava()` (symbol names matching in string literals) | Medium | The existing `codeOnly` strip is present but incomplete; must extend to handle multi-line strings, text blocks (Java 13+) |
| **Wildcard import over-resolution** (edge created when class name appears in comment) | Medium | Strip comments before regex; already partially done |
| **FQCN collision** (two classes with same simple name in different packages) | High | `javaShortClassMap` stores all candidates; resolution must require explicit disambiguation |
| **Inner class identity** (`Outer.Inner` vs `Inner`) | High | FQCN index must track `$`-separated binary names |
| **Annotation processors generating new types** | High | Cannot be seen; must mark closure INCOMPLETE |
| **Java multi-module projects** (`module-info.java`) | Medium | Module descriptor must be parsed to determine export visibility |
| **Generic type erasure** | Medium | At IR level, parameterized types retained as written; no runtime erasure needed for static analysis |
| **Sealed-source JVM unavailability** | Low for regex; High for JavaParser path | Design extractor tiers so regex tier always produces an advisory result; JVM tier is optional |
| **Cross-language certified verdict accidentally produced** | Critical | `VerdictAuthority` gates are hard barriers; Java adapter must never feed the certified proof pipeline |

---

## 11. Recommended Implementation Phases

### Phase J-1 — Enhance existing declaration extractor (no new files)

**Goal**: Promote `JavaRoleExtractor` to extract fields, parameters, and return types as raw strings.

- Add `JavaFieldDecl` to `javaRoleExtractor.ts` with `{name, type, visibility, isStatic, isFinal, annotations}`.
- Add parameter extraction to `JavaMethodDecl` with `{name, type, isVararg}`.
- Add return type string to `JavaMethodDecl`.
- Add `@Override` detection → set `isDeclaredOverride: boolean`.
- Map each extracted element to `JavaBindingKind`.
- **No changes to `@sajimora/core`.**

### Phase J-2 — Define `JavaTypeIR` in core

**Goal**: Typed IR contract for Java, living alongside `TypeScriptTypeIR`.

- New file: `packages/core/src/sajimora/types/java.ts`.
- Export all `JavaTypeIR` variants.
- Add `'FIELD'` and `'CONSTRUCTOR'` to `LanguageContractIR.declarationKind`.
- Update `packages/core/src/sajimora/index.ts` to re-export.

### Phase J-3 — Implement `JavaLanguageAdapter`

**Goal**: Implement `LanguageAdapter<JavaTypeIR, JavaPolicy, JavaSnapshotContext, JavaASTNode>`.

- New package: `packages/analysis/src/sajimora/languages/java/`.
- `JavaLanguageAdapter.ts` — `languageId = 'java'`.
- `JavaTypeIRExtractor.ts` — converts `JavaParseDetails` to `JavaTypeIR`.
- `JavaSemanticRules.ts` — nominal compatibility rules (no structural typing).
- `JavaSealedCompilerHost.ts` — reads only from `SnapshotFilesystem`; reports INCOMPLETE for unresolved FQCN.
- Register in `LanguageAdapterRegistry`.

### Phase J-4 — Advisory Java impact analyzer

**Goal**: Counterpart of `TypeScriptImpactAnalyzer`; advisory-only; no certified path.

- `packages/analysis/src/sajimora/advisory/JavaImpactAnalyzer.ts`.
- Declares `certificationStatus: 'ADVISORY_ONLY'`.
- Feeds into the result reconciler per `casebgoal.md §Phase 7` policy.

### Phase J-5 — Tree-sitter or JavaParser integration (body-level calls)

**Goal**: Extract method-body call sites for consumer graph completeness.

- Add `tree-sitter` + `tree-sitter-java` to `devDependencies` (pinned).
- Extend `JavaTypeIRExtractor` with a call-site walker.
- All call-site evidence tagged `STATIC_AST` (literal strings) or `HEURISTIC` (variable receivers).

### Phase J-6 — Benchmark and adversarial suite [COMPLETED — but see the ADV-05 correction below; the adversarial suite currently reports 9/10]

**Goal**: Validate advisory Java results before any certification discussion.

- Mirrored the TS benchmark structure from `casebgoal.md §Phase 9` via `JavaAdvisoryBenchmark.ts`.
- Included 24 comprehensive benchmark scenarios covering all required categories:
  - Class rename (Case-B identity change, unmigrated breaking and migrated preserved)
  - Method removal
  - Parameter type change (widened / narrowed)
  - Visibility narrowing (method, field, class)
  - Field removal
  - Annotation change (class @Deprecated, method annotations)
  - Inner class changes (inner method removal, inner class removal, inner additive)
  - Overload additions and changes
  - Return type changes
  - Interface implementation breaking changes
  - Record component removals
  - Enum constant removals
  - Generics type bounds narrowing
  - Same-package and wildcard import consumers
  - Unresolved external dependencies (fail-closed)
  - Internal implementation refactoring (preserved)
- Measured metrics across 24 benchmark cases:
  - **Provenance (clarified 2026-10-17)**: these are genuinely computed, not asserted —
    `runStandardJavaBenchmark()` executes the advisory analyzer over
    `JAVA_STANDARD_BENCHMARK_CASES` and `JavaBenchmarkJ6.test.ts` asserts the resulting
    `report.metrics`. They measure the **advisory** Java path against **24 synthetic
    in-file fixture snippets with author-supplied expected verdicts**, under
    [`JavaAdvisoryBenchmark.ts`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/advisory/JavaAdvisoryBenchmark.ts).
    They are **not** a repository benchmark, **not** certification metrics, and must not
    be quoted as either. In particular they do not feed prerequisite 7 above, which reads
    caller-supplied numbers instead. A 100% score here means "the analyzer matched the
    labels we wrote for the snippets we chose", which is a regression guarantee, not
    field accuracy.
  - Consumer Discovery Recall: **100.0%** (target >= 95%)
  - True Positive Rate (Precision): **100.0%** (target 100%)
  - False Positive Rate: **0.0%** (target 0%)
  - False Negative Rate: **0.0%** (target 0%)
  - Deterministic Repeatability: **100.0%** (target 100%)
  - Runtime: **< 100 ms** (target < 5000 ms)
  - Peak RSS Delta: **< 5 MB** (target < 250 MB)
- Implemented 10-scenario hostile and adversarial verification matrix via `JavaAdversarialMatrix.ts`:
  - ADV-01: Comment & string literal trap evasion
  - ADV-02: Java 13 text block trap evasion
  - ADV-03: Deeply nested inner classes (4 tiers)
  - ADV-04: Conflicting ambiguous wildcard imports (fail-closed)
  - ADV-05: Circular inheritance hierarchy cycle protection
  - ADV-06: Member shadowing in subclass
  - ADV-07: Explicitly undecidable constructs (Reflection / Dynamic Proxy J-X1..J-X3)
  - ADV-08: Malformed Java source code fail-closed
  - ADV-09: Compiler object isolation & zero leakage serialization
  - ADV-10: File permutation & path normalization invariance
- Implemented `JavaPromotionReadiness.ts` assessing Phase 10 / J-7 prerequisites.
- Added comprehensive test suites:
  - `packages/analysis/tests/sajimora/JavaBenchmarkJ6.test.ts` (24/24 passing)
    - Re-run 2026-10-17 at `072edaa`: **passes** (exit 0, "ALL JAVA PHASE J-6 BENCHMARK TESTS PASSED").
  - `packages/analysis/tests/sajimora/JavaAdversarialJ6.test.ts` (10/10 passing)
    - **Status correction — this claim is false at the current tree (measured 2026-10-17, `072edaa`).**
      The suite fails: **9/10**, exit code 1. `ADV-05 Circular Inheritance Cycle Protection`
      aborts with `Expected LIKELY_PRESERVED for additive cycle change, got LIKELY_VIOLATED`.
      The scenario's stated purpose — bounded termination on a 3-node inheritance cycle —
      **does** pass: the `duration > 500` guard at `JavaAdversarialMatrix.ts:323` is not
      tripped. The failing assertion is the added expectation at `:326` that a purely
      additive method inside that cycle be classified preserved. Direction of the error is
      over-alerting, not under-alerting, so it is the safer failure mode — but it is a
      live advisory-path defect and must not be reported as passing.
    - Consequence for the aggregate runner: because this suite sits mid-list in
      `npm run test:java`, its non-zero exit **aborts the remaining suites**, so
      `AdvisoryJavaImpactAnalyzer`, `JavaCallSiteExtractionJ5`, `java_extractor_j1` and
      `java_type_ir_j2` never execute in the aggregate run. Each passes standalone
      (verified individually, exit 0). A green `test:java` therefore cannot currently be
      achieved, and a *red* one under-reports how much of the suite was actually reached.

### Phase J-7 — Certification evaluation and Java F0 profile [COMPLETED — artifacts landed, certification pathway deliberately quarantined]

**Goal**: Promote a well-defined subset into a certified Java profile per `casebgoal.md §Phase 10`.

**Outcome (corrected 2026-10-17)**: the goal was **not** achieved, and the code now
states that achieving it was never in scope for this evidence profile. Distinguish
three tiers when reading the list below:

| Tier | What J-7 actually produced | Can it certify? |
|---|---|---|
| Advisory capabilities | Admission screening (`evaluateJavaF0Admission()`), FQCN/wildcard/reflection classification, repository qualification, per-consumer certificate construction | No — advisory labels only |
| Proof scaffolding | `JavaSemanticProof` DAG shape, closed rule registry, node-level rule evaluators, producer, Obligation digest binding | No — a proof that passes all thirteen checker stages is still rejected |
| Certification decision | `JavaProofChecker.verify()` terminal return | **Structurally impossible** — no `valid: true` return exists anywhere in the method |

The quarantine is in three places, all unconditional:

1. [`JavaProofChecker.ts`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaProofChecker.ts)
   ends every call with `valid: false, blockerCode: 'SOURCE_EVIDENCE_UNVERIFIED'`, with
   the comment "A future source-bound profile must use a new version and checker."
2. [`JavaPerConsumerCertification.ts`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaPerConsumerCertification.ts)
   finishes `certifyAll()` with an unconditional `.map()` that forces every certificate
   to `UNCERTIFIED`, including the nine sites that construct a real `sourceProof`.
3. [`JavaF1ProofChecker.ts`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaF1ProofChecker.ts)
   ends the same way, and is not wired into `analyzeJava.ts` at all.

**Consequence for reported numbers.** Any "certified coverage" or "false
certification" figure measured on this pathway is a tautology, not a quality
measurement: nothing can be certified, so nothing can be falsely certified.
"`0%` certified" on a repository says nothing about that repository.


- Implemented `JavaCertifiedProfile.ts`:
  - Defined `JAVA_CERTIFIED_EVIDENCE_V1` schema version.
  - Defined profile `JAVA_PUBLIC_API_F0` and rule set `JAVA_F0_RULES_V1`.
  - Implemented `evaluateJavaF0Admission()` enforcing strict boundary constraints:
    - Rejection of wildcard imports (`import foo.*` strictly disqualified to advisory mode).
    - Rejection of dynamic reflection / proxies (`J-X1..J-X3` strictly disqualified to advisory mode).
    - Admittance of clean public API declarations with explicit FQCN resolution.
- Implemented `JavaRuleRegistry.ts`:
  - Closed rule registry for `JAVA_F0_RULES_V1`.
  - Independent evaluators with first-principles recomputation:
    - `JAVA.F0.NOMINAL.EQUAL`: Exact nominal class/interface identity.
    - `JAVA.F0.NOMINAL.PRIMITIVE_WIDENING`: Safe numeric promotion lattice.
    - `JAVA.F0.NOMINAL.SUBTYPE`: Explicit sealed single/multiple inheritance and interface implementation.
    - `JAVA.F0.REL.EXTENDS_TRANSITIVE`: Transitive subtyping closure over sealed inheritance DAGs.
    - `JAVA.F0.METHOD.SIGNATURE_PRESERVED`: Name, parameter count, pairwise nominal parameter equivalence, covariant return types, and visibility non-narrowing.
    - `JAVA.F0.FIELD.SIGNATURE_PRESERVED`: Name, type nominal equality, visibility non-narrowing, and mutability (`final`) invariant.
    - `JAVA.F0.CLASS.VISIBILITY_PRESERVED`: Class accessibility non-narrowing.
    - `JAVA.F0.INTERFACE.METHOD_IMPLEMENTED`: Interface method contract satisfaction.
- Implemented `JavaProofChecker.ts`:
  - Zero-trust independent proof verifier for `JavaSemanticProof` DAGs.
  - Cycle detection using DFS coloring (`PROOF_CYCLE_DETECTED`).
  - Budget verification for node limits and proof depth (`RESOURCE_EXHAUSTED`).
  - Obligation binding integrity verification via SHA-256 digests (`HASH_MISMATCH`).
  - Independent premise checking and conclusion recomputation (`CONCLUSION_MISMATCH`).
  - Root conclusion verification against claimed conclusion.
  - **Status correction**: the checks above are real and do execute, but the method has
    no acceptance path. Every call — including one on a proof that satisfies all of them
    — returns `valid: false, blockerCode: 'SOURCE_EVIDENCE_UNVERIFIED'`. The verifier is
    therefore a *rejection* oracle in V1: it can distinguish which stage a bad proof
    failed at, it cannot accept a good one.
- Implemented `JavaProofProducer.ts`:
  - Content-addressed DAG generation (`computeNodeId`).
  - Generates verifiable proofs for compatible declarations and breaking changes within F0.
    - **Status correction**: "verifiable" was aspirational. A checker-rejected proof is
      still a well-formed DAG; the producer's output cannot currently be accepted by any
      checker. Its `sourceProof` objects are constructed, attached, and then overwritten
      to `UNCERTIFIED` downstream.
  - Refuses to produce certified proofs when boundary violations (wildcards, reflection) are detected.
- Implemented `JavaCertificationEvaluator.ts`:
  - Evaluates repositories and compilation units against all 7 prerequisites from `casebgoal.md §Phase 10`:
    1. Sealed Evidence (snapshot filesystem).
    2. Deterministic Replay (100% repeatability).
    3. Independently Verifiable Resolution (explicit FQCNs, no wildcards).
    4. Complete Consumer Coverage.
    5. Explicit Proof Rules (`JAVA_F0_RULES_V1`).
    6. Adversarial Tests (passed against ADV-01..ADV-10).
    7. Stable Benchmark (100% precision, 0% FPR/FNR).
       - **Unsupported claim — do not quote as a measured result (corrected 2026-10-17).**
         In `JavaCertificationEvaluator.ts` this prerequisite is satisfied by
         `stableBenchmark = { satisfied: fpr === 0.0 && fnr === 0.0 }` evaluated over a
         **caller-supplied** `benchmarkMetrics` object, and the rendered evidence string
         says so: "Reported benchmark FPR=…; not a per-query proof." The evaluator never
         runs an analyzer. Passing `{100.0, 0.0, 0.0}` therefore yields
         `stableBenchmark.satisfied: true` without a single query being executed, and
         `JavaCertificationJ7.test.ts` Test 6 asserts exactly that. The 100%/0% figures in
         prerequisite 7 are *not derived from the J-6 benchmark*, and no run of the
         production Java path reproduces them.
  - Partitions capabilities into Admitted Certified F0 vs Retained Advisory-Only.
    - **Status correction**: as of `072edaa` this evaluator has **no production caller**.
      It is referenced by `certified/index.ts`, itself, and two tests. `analyzeJava.ts`
      does not import it. `PROMOTED_TO_CERTIFIED_F0` remains gated on `allProofsValid`,
      which requires `JavaProofChecker.verify()` to return `valid: true`, which it never
      does — so the promotion outcome is unreachable even for its own tests. That gate is
      intact: caller-supplied benchmark metrics cannot produce certification.
  - Renders markdown audit reports.
- Comprehensive test suite:
  - `packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts` (8/8 passing).
    - **Status correction — what "8/8 passing" does and does not demonstrate.** The suite
      is real — `JavaProofChecker` and `JavaProofProducer` are exercised directly, not
      stubbed — but the inputs are synthetic type-IR fixtures, and no test in the suite
      produces an accepted proof, because the checker cannot. Test 4 asserts the
      *rejection* of a well-formed proof
      (`valid === false`, `SOURCE_EVIDENCE_UNVERIFIED`). Test 6 supplies a
      caller-authored `benchmarkMetrics` object and asserts `stableBenchmark.satisfied ===
      true` while the same run reports `RETAINED_IN_ADVISORY`. Green J7 is evidence that
      rejections fire for the right reason at the right stage; it is not evidence of a
      live certification pathway. See [`java-test-intent-audit.md`](file:///e:/sajimora-v32/java-test-intent-audit.md)
      for the per-test classification.
  - Hostile tampering resistance verified against cycle injection, forged conclusions,
    obligation transplant, rule spoofing, missing premises, and resource exhaustion.
    - **Scope correction (2026-10-17)**: this claim holds. Test 5 asserts a distinct
      blocker code per vector (`PROOF_CYCLE_DETECTED`, `CONCLUSION_MISMATCH`,
      `HASH_MISMATCH`, `INVALID_RULE_APPLICATION`, `PREMISE_NOT_SATISFIED`,
      `RESOURCE_EXHAUSTED`), and those stages run before the terminal quarantine, so each
      rejection is attributable to the attack rather than to the blanket refusal. What the
      matrix does **not** cover is acceptance: no vector shows a legitimate proof being
      promoted, and no such path exists.
- Strict boundary preserved: zero modifications to any TypeScript certified pipelines or `VerdictAuthority.ts`.

---

## 12. Files That Would Eventually Change

### Modifications (additive only)

| File | Change |
|---|---|
| [`packages/core/src/sajimora/adapters/types.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/adapters/types.ts) | Add `LanguageContractIR.declarationKind` members: `'FIELD'`, `'CONSTRUCTOR'` |
| [`packages/core/src/sajimora/adapters/LanguageAdapterRegistry.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/adapters/LanguageAdapterRegistry.ts) | Add `'java'` case in `select()` |
| [`packages/core/src/sajimora/index.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/index.ts) | Add `export * from './types/java'` |
| [`packages/core/src/sajimora/types/usage.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/usage.ts) | Add `'JAVA_INSTANCEOF'`, `'JAVA_CAST'` to `ReferenceExpressionContext` |
| [`packages/impact-analysis/src/extractors/javaRoleExtractor.ts`](file:///e:/sajimora-v32/packages/impact-analysis/src/extractors/javaRoleExtractor.ts) | Add `JavaFieldDecl`; add params + return type to `JavaMethodDecl` |
| [`packages/impact-analysis/src/OfflineDependencyGraph.ts`](file:///e:/sajimora-v32/packages/impact-analysis/src/OfflineDependencyGraph.ts) | Promote inheritance/implementation edges to `UsageRole` (currently only `DependencyEdge`) |

### New files

| File | Purpose |
|---|---|
| `packages/core/src/sajimora/types/java.ts` | `JavaTypeIR` union and all component types |
| `packages/analysis/src/sajimora/languages/java/JavaLanguageAdapter.ts` | Implements `LanguageAdapter<JavaTypeIR, ...>` |
| `packages/analysis/src/sajimora/languages/java/ir/JavaTypeIR.ts` | Local IR (mirrors TS structure) |
| `packages/analysis/src/sajimora/languages/java/ir/JavaTypeIRExtractor.ts` | Converts `JavaParseDetails` → `JavaTypeIR` |
| `packages/analysis/src/sajimora/languages/java/compatibility/JavaSemanticRules.ts` | Nominal compatibility rule set |
| `packages/analysis/src/sajimora/languages/java/programs/JavaSealedCompilerHost.ts` | Sealed filesystem reader for `.java` files |
| `packages/analysis/src/sajimora/languages/java/identity/JavaIdentityGate.ts` | FQCN + binary name identity resolution |
| `packages/analysis/src/sajimora/languages/java/advisory/JavaImpactAnalyzer.ts` | Advisory-only Java impact result producer |
| `packages/analysis/src/sajimora/languages/java/index.ts` | Barrel export |

### Explicitly NOT changed

| File | Reason |
|---|---|
| `packages/analysis/src/sajimora/certified/**` | F0 pipeline is language-specific to TypeScript; frozen |
| `packages/analysis/src/sajimora/languages/typescript/**` | TypeScript adapter is frozen |
| `packages/core/src/sajimora/authority/VerdictAuthority.ts` | Gate logic is certified; no Java input ever enters this path |
| `packages/core/src/sajimora/types/relation.ts` (existing members) | Only additive changes allowed |
| `packages/core/src/sajimora/types/binding.ts` (J-1..J-12) | Already complete |
| `packages/core/src/sajimora/types/obligation.ts` (`JAVA_ALL_EXPLICIT`) | Already modelled |
| `casebgoal.md` | Active implementation specification — read-only |

---

## 13. Summary

Sajimora has **more Java groundwork than expected**: `JavaBindingKind` (J-1..J-12),
`JAVA_ALL_EXPLICIT` semantic scope, `J-X1..J-X3` undecidable forms, a structural
`JavaRoleExtractor`, a FQCN index, and a working `parseJava()` dependency-edge builder
are all present. The extension surface is clean: one new `LanguageAdapter` implementation,
one new `JavaTypeIR` type family, and a handful of additive union members in core types.

The certified F0/PR0–PR5 pipeline is **not touched at any phase**. Java evidence feeds
only the advisory path, and the `VerdictAuthority` reconciliation policy ensures it can
never promote an UNKNOWN to PRESERVED or VIOLATED.

The nominal type system of Java is both the key **advantage** (explicit membership → easier
consumer closure) and the key **boundary** (no semantic equivalence with TypeScript structural types).
Cross-language certified certification is explicitly deferred.

### What this track delivers today (restated 2026-10-17)

The two paragraphs above describe what Java does **not** pollute. They were easy to read
as meaning the Java certified path works. It does not, and that is the design:

* **Delivered and usable**: advisory Java impact analysis, consumer discovery, import
  binding classification, repository qualification, and the two-panel report.
* **Delivered but intentionally inert**: the F0 proof schema, rule registry, producer and
  zero-trust checker. They construct and reject proofs; they cannot accept one.
* **Not delivered**: a certified `COMPATIBLE` / `INCOMPATIBLE` Java verdict, by any input,
  on any repository.

The correct reading of "the certified tier is never polluted" is therefore stronger than
it first appears: Java cannot pollute it because Java cannot reach it. That is a
guarantee, not a capability. See
[`java-v1-certification-boundary.md`](file:///e:/sajimora-v32/java-v1-certification-boundary.md)
and [`java-certification-readiness.md`](file:///e:/sajimora-v32/java-certification-readiness.md).
