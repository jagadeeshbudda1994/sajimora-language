# Unified Forensic Code Audit & Gap Analysis: Java → TypeScript Cross-Language Impact Engine

**Evaluation Date:** October 2, 2026  
**Audited Baseline:** Sajimora V32/V33 (`packages/analysis/src/sajimora/cross-language`, `scripts/sajimora`, and associated test suites)  
**Reference Plans:**
- [JAVA_TYPESCRIPT_AGENT_IMPACT_IMPLEMENTATION_PLAN.md](/E:/sajimora-v32/JAVA_TYPESCRIPT_AGENT_IMPACT_IMPLEMENTATION_PLAN.md) (V1 Baseline)
- [JAVA_TYPESCRIPT_CROSS_LANGUAGE_EXPANSION_PLAN.md](/E:/sajimora-v32/JAVA_TYPESCRIPT_CROSS_LANGUAGE_EXPANSION_PLAN.md) (V2 Expansion)

---

## 1. Executive Summary & Verdict

> [!WARNING]
> **Implementation Status: PARTIAL / V2 PIPELINE NOT INTEGRATED INTO THE ADVISORY CLI**  
> The workspace typecheck and isolated V2 tests pass, but the CLI does not invoke the canonical V2 extraction and comparison pipeline. It uses V1 extractors and `CrossLanguageImpactAnalyzer`. That analyzer already invokes `TypeScriptContractParser` and `ConsumerImpactGraph` for limited coordinated-rename checks, so the V2 modules are not all isolated from runtime. The expansion phases are partially implemented, and multiple paths return preservation despite unexamined or incompatible contracts.

| Metric / Dimension | Status | Evidence / Note |
| :--- | :---: | :--- |
| **TypeScript Typecheck (`tsc --noEmit`)** | **PASS** | 0 errors across entire workspace. |
| **Unit Test Matrix (`CrossLanguageV2Expansion.test.ts`)** | **PASS** | 12/12 isolated unit tests pass, plus 81 existing suite tests. |
| **CLI & Pipeline Integration** | **PARTIAL** | CLI does not call the canonical Java engine, native adapters, or four-way engine; shared parser/consumer modules are used indirectly. |
| **Milestone 1: Lombok & Containers** | **PARTIAL** | Unwraps containers, but misses DTO inheritance and CLI ignores config. |
| **Milestone 2: TypeScript AST & Repair** | **CRITICAL BUGS** | Type resolution selects unrelated declarations; Coordinated repair fails in CLI. |
| **Milestone 3: Bidirectional Requests** | **CRITICAL BUGS** | Adapters drop bodies; comparison checks presence only; array/nested changes ignored. |
| **Milestone 4: Modern Client Adapters** | **PARTIAL** | Axios extraction is partial; TanStack query-function propagation is missing; Angular calls can be misclassified as Axios. |
| **Milestone 5: Consumer AST Graph** | **SEVERE RISK** | Unscoped property matching causes massive false-positives and false-negatives. |
| **Infrastructure: Working-Tree Capture** | **PARTIAL** | Fails to handle untracked files, unstaged deletions, and symlinks correctly. |

---

## 2. The #1 Critical Blocker: The "Island Architecture" Disconnect

Two pipelines coexist, with parser and consumer-graph helpers shared by the active analyzer:

```mermaid
flowchart TD
    subgraph World_1 ["Advisory CLI & Active Runtime (V1)"]
        CLI["scripts/sajimora/analyzeCrossLanguage.ts"] --> JExt1["JavaHttpEndpointExtractor.ts - V1 Spring Route Scanner"]
        CLI --> WExt1["JacksonWireShapeExtractor.ts - V1 Mapper - Empty Config & No Lombok"]
        CLI --> TExt1["TypeScriptHttpClientExtractor.ts - Raw Regex Line Scanner"]
        CLI --> Core1["CrossLanguageImpactAnalyzer.ts - V1 Linker & Shape Diff"]
        Core1 --> Rep1["Agent Impact JSON Report - Client Hardcoded to STATIC_FETCH_V1"]
    end

    subgraph World_2 ["V2 Expansion Modules & Shared Helpers"]
        T2["CrossLanguageV2Expansion.test.ts"] --> JWire["JavaWireModelEngine.ts"]
        T2 --> Lmbk["LombokSynthesizer.ts"]
        T2 --> Unwr["SpringContainerUnwrapper.ts"]
        T2 --> TPars["TypeScriptContractParser.ts"]
        T2 --> HAdap["HttpClientAdapters.ts"]
        T2 --> URes["UrlConstantResolver.ts"]
        T2 --> CGrph["ConsumerImpactGraph.ts"]
        T2 --> Eng4["FourWayCompatibilityEngine.ts"]
        Core1 --> TPars
        Core1 --> CGrph
    end
```

### Forensic Proof:
1. **[P1] Canonical V2 pipeline is disconnected from the shipped CLI:** `scripts/sajimora/analyzeCrossLanguage.ts:183–258` constructs V1 extractors. It does not call `JavaWireModelEngine`, native adapters, or `FourWayCompatibilityEngine`. The active analyzer does call `TypeScriptContractParser` and `ConsumerImpactGraph` when candidate TS files are supplied. Request shapes and parent TS files are not passed.
2. **[P1] CLI ignores real Jackson configuration:** `scripts/sajimora/analyzeCrossLanguage.ts:183` passes an empty map (`extractJacksonConfig(new Map())`). Captured application configuration (`application.properties`/`application.yml`) never reach extraction, meaning snake_case vs camelCase config is entirely ignored.
3. **Lombok is disabled in the CLI:** `analyzeCrossLanguage.ts` calls `parentWireExtractor.extractWireShape(...)` **without** `{ synthesizeLombok: true }`.
4. **Hardcoded Metadata:** In `CrossLanguageImpactAnalyzer.ts:L288-L295`, `scope.client` is hardcoded to `'STATIC_FETCH_V1'`.

---

## 3. Milestone-by-Milestone Technical Audit

### Milestone 1: Java Annotation & Container Synthesis

* **Spring Container Unwrapping:** [`SpringContainerUnwrapper.ts`](/E:/sajimora-v32/packages/analysis/src/sajimora/cross-language/SpringContainerUnwrapper.ts) cleanly unwraps `ResponseEntity<T>`, `Optional<T>`, etc.
* **Lombok Synthesis:** [`LombokSynthesizer.ts`](/E:/sajimora-v32/packages/analysis/src/sajimora/cross-language/LombokSynthesizer.ts) synthesizes virtual JavaBean getters/setters.
* **Gaps & Defects Identified:**
  > [!CAUTION]
  > **1. Absence of DTO Class Inheritance:**  
  > `JavaWireModelEngine.ts:L209-L314` only iterates over `cls.methods` and `cls.fields`. It **never traverses `cls.superclassName`**. Inherited properties are omitted from the wire shape.
  
  > [!WARNING]
  > **2. Jackson Naming Regex Fragility:**  
  > `@JsonNaming` only matches `PropertyNamingStrategies.*`. It fails to parse legacy `PropertyNamingStrategy.SnakeCaseStrategy.class`.
  
  > [!WARNING]
  > **3. Overzealous Custom Serializer Blocker:**  
  > Checking `sourceText.includes('@JsonSerialize')` across the raw file emits a `CUSTOM_JACKSON_SERIALIZER` analysis blocker even if the annotation is in a comment or unrelated inner class. A comment-only case was reproduced.

---

### Milestone 2: TypeScript Contract & AST Type Parser

* **Gaps & Defects Identified:**
  > [!CAUTION]
  > **1. [P1] Type resolution chooses unrelated declarations:**  
  > `TypeScriptContractParser.ts:71–94` searches every source file for a matching name rather than following imports, aliases, barrel exports, or package ownership. Resolves unrelated types (e.g. `User { wrong: number }` in another file) with no blocker. An imported alias `User as ApiUser` returns `UNKNOWN`.
  
  > [!CAUTION]
  > **2. [P2] Coordinated type repairs still fail in the actual CLI:**  
  > `WireCompatibility.ts:65` compares Java parent/candidate type spellings rather than candidate Java wire values against candidate TS expectations. Replacing property types (e.g., `int -> String` and `number -> string`) incorrectly returns `LIKELY_VIOLATED`.
  
  > [!NOTE]
  > **3. [P1] Basic Zod fields silently become `any`:**  
  > Reproduced `z.object({ name: z.string() })`: `name` becomes primitive `any`, with no blocker. At `TypeScriptContractParser.ts:376`, the unwrapping loop strips the base call before primitive dispatch can inspect it. Fix base-call parsing before expanding coverage. `z.enum()`, `z.union()`, `z.record()`, `z.intersection()`, and string/number validations are also unsupported and must produce explicit uncertainty rather than silent acceptance.

---

### Milestone 3: Bidirectional Request Analysis & Endpoint Linking

* **Gaps & Defects Identified:**
  > [!CAUTION]
  > **1. [P1] Expansion engine silently accepts array, nested, and scalar response changes:**  
  > `FourWayCompatibilityEngine.ts:305` returns a complete empty comparison whenever the candidate response is not an object. At `:424`, comparison only examines outer kind or primitive scalar. Array element type changes and nested property changes return `LIKELY_PRESERVED`.
  
  > [!CAUTION]
  > **2. [P1] Request compatibility checks presence only:**  
  > `FourWayCompatibilityEngine.ts:490–528` never compares supplied field types, TS optionality/nullability, or validation constraints. Ordinary Java fields are generally marked `optional: false`, making them mandatory without establishing effective deserialization requirements. Neither primitive types nor absence of `Optional<T>` establishes mandatory JSON presence; requiredness must follow creator/property configuration and active validation semantics.
  
  > [!CAUTION]
  > **3. [P1] Critical Adapter Bug: Request Payloads Dropped:**  
  > In `HttpClientAdapters.ts`, `FetchAdapter` parses `bodyExpr` but never populates `requestBodyType` into the extracted request (dead code). `AxiosAdapter` never inspects `node.arguments[1]` for `axios.post`.
  
  > [!WARNING]
  > **4. [P1] Unresolved request obligations are counted as complete:**  
  > `FourWayCompatibilityEngine.ts:204–219` skips non-object Java requests, absent TS bodies, and endpoints with no matching TS request without adding unresolved evidence.
  
  > [!WARNING]
  > **5. [P2] Multiple consumers of one endpoint are incorrectly treated as ambiguity:**  
  > `EndpointLinker.ts:92–111` requires exactly one TS client per Java endpoint. Two valid clients making the same request produce an ambiguity blocker. Service identity is also omitted in V2 route keys, causing collisions.
  
  > [!WARNING]
  > **6. Method-line annotation fallback can mix parameter identities:**  
  > Multiline `@RequestBody` was successfully extracted in the probe because `JavaWireModelEngine.ts:413` also checks `param.annotations`; a blanket multiline-failure claim is unsupported. However, `:412–420` checks the same method line for every parameter, risking attribution of one parameter’s annotations to another. Use parameter-specific AST annotations/source spans and add a mixed-parameter regression case. This fallback risk is a code-inspection finding.

---

### Milestone 4: Modern Client Adapters & URL Resolution

* **Gaps & Defects Identified:**
  > [!CAUTION]
  > **1. Angular lacks a dedicated adapter and can be misclassified as Axios:**  
  > Reproduced `this.http.get<User>("/users")`: `MultiClientAdapter` emits `clientKind: AXIOS`. The Axios heuristic admits receivers containing `http`, `api`, or `client` without verifying import/instance identity. Add an Angular-specific adapter and verify Axios identity.

  > [!WARNING]
  > **2. TanStack object-form query identity and response propagation are missing:**  
  > The hook-specific branch does not inspect `useQuery({ queryKey, queryFn })`. Nested traversal still extracts inline fetch/Axios calls: the probe returned a FETCH request for `queryFn: () => fetch("/users")`. Missing capabilities include following referenced/imported query functions and propagating query response expectations. Query keys must not be assumed to be HTTP routes.

  > [!NOTE]
  > **3. Protocol Truncation Bug in URL Resolver:**  
  > `UrlConstantResolver.ts:L90` collapses `https://` into `https:/`.

---

### Milestone 5: Consumer AST Graph & Counterexample Engine

* **Gaps & Defects Identified:**
  > [!CAUTION]
  > **1. [P1] Consumer graph has false positives and false negatives that affect verdicts:**  
  > `ConsumerImpactGraph.ts:68` labels matching property spellings as consumers without resolving receivers or dependency paths. Unrelated `.name` or `.id` accesses outside the skipped client file can be reported as broken consumers. It also excludes the client source file itself and misses stale accesses there. Both error directions were reproduced.

---

### Infrastructure: Working-Tree Snapshot Capture

* **Gaps & Defects Identified:**
  > [!WARNING]
  > **1. [P1] Working-tree capture does not cover the planned IDE snapshot contract:**  
  > `CrossLanguageSnapshotPair.ts:250` inventories only tracked files (no explicit untracked-file selector). Unstaged deletions are reported as file-read errors. File reads follow filesystem symlinks without containment checks.

---

## 4. Prioritized Engineering Remediation Roadmap

Keep the system advisory-only. Fix compatibility and completeness before switching the CLI to V2; connecting the current engine first would expose its false-preservation paths to CLI users.

### Phase 1: Correctness & Completeness (P1 — Immediate)
1. **Fix Request/Response Compatibility:**
   - Implement recursive directional compatibility in `FourWayCompatibilityEngine.ts` (handle arrays, nested types).
   - Compare all possible encoded TS values against Java acceptance rules (type, optionality, validation constraints).
   - Derive required fields from effective Jackson creator/property settings and active validation semantics; primitive types or annotations alone do not establish the complete rule.
   - Gate preservation on every completeness dimension; unresolved clients/bodies and unsupported kinds must contribute unresolved evidence.
   - Fix Zod base-call parsing and produce blockers for unsupported schemas.
   - Recognize coordinated repairs by comparing candidate contracts, retaining parent facts for explanations.
2. **Fix Type Resolution & Consumer Tracing:**
   - Resolve source/module identity, following imports and aliases in `TypeScriptContractParser.ts`.
   - In `ConsumerImpactGraph.ts`, verify receiver/value and import identity to eliminate `.id`/`.name` false positives.
3. **Handle Missing Links:** Conserve every changed request obligation and handle multiple consumers without throwing ambiguity blockers.
4. **Implement DTO Inheritance:** Traversal of `cls.superclassName` in `JavaWireModelEngine.ts`.
5. **Fix Request Body Extraction:** Extract payload bodies in `HttpClientAdapters.ts` (`fetch` arg 1, `axios` arg 1).

### Phase 2: Pipeline & CLI Integration (P1)

1. After correctness regressions pass, connect canonical Java extraction, native adapters, parser, consumer graph, and compatibility engine to the CLI.
2. Extract effective Jackson configuration independently from both sealed snapshots, including application configuration and relevant mapper sources. Propagate blockers, real source hashes, and configuration/toolchain fingerprints.
3. Enable only qualified Lombok profiles. `JavaWireModelEngine` already invokes synthesis; `{ synthesizeLombok: true }` is a V1 extractor option, not a substitute for canonical profile qualification.
4. Preserve service identity in linking and report actual adapter/profile metadata.

### Phase 3: Framework Ecosystem Completion (P2)
1. **Implement Angular `HttpClient`:** Add a dedicated adapter and replace Axios receiver-substring admission with verified function/instance identity.
2. **Support TanStack Query object form:** Follow `queryFn` references and propagate response contracts while retaining inline HTTP extraction.
3. **Expand Jackson Naming & Repair Protocol Resolver:** Support snake_case strategy and preserve `https://`.
4. **Scope Annotation Checks:** Parse declaration-specific annotations rather than raw-file comments; qualify legacy Jackson naming support.

### Phase 4: Snapshot Hardening & Qualification (P1/P2)
1. **Harden Working-Tree Capture:** Add untracked admission, deletion handling, and reject unsupported symlinks in `CrossLanguageSnapshotPair.ts`.
2. **Capture Stability:** Verify the whole capture after reading; snapshot correctness is a P1 prerequisite for trustworthy IDE reports.
3. **Acceptance Tests:** Include all cross-language suites in the package acceptance command, including CLI and expansion regressions.
4. **Qualification:** Bind source/configuration evidence end to end and measure latency/peak RSS on pinned real repositories before claiming performance targets.

---

## 5. Verification Evidence & Limits

- Initial review: 93 tests passed (snapshot 22, Java extraction 23, TS extraction 26, V1 analyzer 10, V2 expansion 12), plus five CLI cases. These tests do not establish the missing acceptance criteria.
- Follow-up: `npm run build` (`tsc --noEmit --project tsconfig.json`) exited 0 with no diagnostics.
- [Initial probes](/E:/sajimora-v32/scratch/cross-language-review-repros.ts) reproduce engine/parser failures and actual CLI configuration/repair failures.
- [Follow-up probes](/E:/sajimora-v32/scratch/cross-language-review-additions.ts) reproduce dropped bodies, Angular-as-Axios classification, URL corruption, basic Zod fields becoming `any`, omitted inherited fields, serializer-comment blockers, and ignored legacy naming. They also show inline fetch extraction inside TanStack object form and successful multiline `@RequestBody` extraction.
- Run either with `node scripts/test-runtime/run-tsx-command.cjs <script-path>`. These print observed behavior; they are diagnostic harnesses, not passing regression suites.
- Symlink/stability gaps and mixed-parameter fallback risks are code-inspection findings. No runtime Java server/browser validation, full production F0 regression run, or real-repository performance qualification was performed.
- Findings describe the reviewed working-tree baseline. Advisory output does not confer F0 certification or permission to skip tests.
