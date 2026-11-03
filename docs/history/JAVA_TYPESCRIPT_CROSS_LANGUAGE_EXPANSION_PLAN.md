# Java → TypeScript Cross-Language Impact Analysis: Full Advisory Expansion Plan (V2)

## 1. Executive Summary & Objective

The V1 foundation (Phases 1–5) established the immutable snapshotting, Spring MVC route parsing, Jackson wire modeling, static `fetch` extraction, route linking, and the advisory-only JSON reporting pipeline (`LIKELY_VIOLATED`, `LIKELY_PRESERVED`, `INCONCLUSIVE`).

This expansion plan broadens the advisory analysis to eliminate current blocker gates and cover real-world enterprise codebases. **This is not an F0 blocking PR gate; it remains an agent-facing advisory system (`ADVISORY_ONLY`)** that computes whether an API contract change between Java and TypeScript is `LIKELY_VIOLATED` or `LIKELY_PRESERVED` across:
- **All standard Java annotations** (Lombok `@Data`, `@Getter`, `@Value`, `@Builder`, Jackson `@JsonNaming`, `@JsonUnwrapped`, `@JsonValue`).
- **All Spring MVC container wrappers** (`ResponseEntity<T>`, `Optional<T>`, `List<T>`, reactive `Mono<T>` / `Flux<T>`).
- **Both directions** (Response payloads and Request `@RequestBody` payloads).
- **Full TypeScript AST type parsing** (interfaces, type aliases, inline shapes, Zod schemas, optionality, nullability).
- **Coordinated repair recognition** (verifying whether TS types were repaired in tandem with Java changes).
- **Major HTTP client libraries** (Axios, TanStack Query / React Query, SWR, Angular `HttpClient`, OpenAPI SDKs).

```mermaid
flowchart TD
    subgraph Java_Side ["Java Backend Extraction"]
        J1["Spring MVC Controllers<br/>@GetMapping, @PostMapping, @RequestBody"] --> J2["Container Unwrapper<br/>ResponseEntity, Optional, List, Mono"]
        J2 --> J3["Jackson Wire & Annotation Engine<br/>POJOs, Records, Lombok @Data/@Getter/@Builder<br/>@JsonNaming, @JsonUnwrapped, @JsonProperty"]
        J3 --> JW["Java Wire Shape: Request & Response"]
    end

    subgraph TS_Side ["TypeScript Client & Consumer Extraction"]
        T1["Client Adapters<br/>Fetch, Axios, TanStack Query, SWR, Angular"] --> T2["Route Normalizer & URL Resolver<br/>Constants, Template Literals, Regex Matches"]
        T2 --> T3["TypeScript Type AST & Zod Decoder<br/>Interface, Type, Field Optionality, Nullability"]
        T3 --> TW["TS Contract Shape: Request & Response"]
        TW --> T4["AST Consumer Impact Graph<br/>Member Expressions, Destructuring, JSX Usages"]
    end

    subgraph Link_Compare ["Cross-Language Interlock Engine"]
        JW --> L["Endpoint Linker & Service Matcher"]
        TW --> L
        L --> C["Bidirectional Structural Compatibility Engine"]
        C --> D{"Contract Check"}
        D -- Incompatible --> V["LIKELY_VIOLATED<br/>+ Counterexample Payload<br/>+ Exact TS Consumer Sites<br/>+ Targeted Repair Hints"]
        D -- "Compatible & Complete" --> P["LIKELY_PRESERVED<br/>Coordinated repairs recognized"]
        D -- "Unresolvable Dynamic Code" --> I["INCONCLUSIVE<br/>+ Targeted Blocker Code"]
    end
```

---

## 2. Milestone Architecture & Deliverables

### Milestone 1: Java Annotation & Container Synthesis (Lombok + Spring Wrappers)
**Goal:** Eliminate `UNSUPPORTED_LOMBOK_ACCESSOR`, unwrap container types, and support full Spring route parameters without failing closed.

1. **Lombok Accessor & Builder Synthesizer**:
   - Parse `@Data`, `@Getter`, `@Value`, `@Builder`, `@NoArgsConstructor`, `@AllArgsConstructor`, and `@FieldDefaults`.
   - Recognize `@Accessors(fluent = true)` (method name = field name) and `@Accessors(chain = true)`.
   - Synthesize virtual JavaBean getters/setters directly into the Java IR so Jackson serialization models private fields without requiring an active annotation processor.
2. **Spring Container Unwrapping**:
   - Unwrap `ResponseEntity<T>`, `HttpEntity<T>`, `Optional<T>`, `CompletableFuture<T>`, `Callable<T>`.
   - Unwrap reactive containers: `Mono<T>` and `Flux<T>` (where `Flux<T>` is treated as array of `T`).
   - Recursively resolve generics (e.g. `ResponseEntity<List<UserDto>>` $\rightarrow$ array of `UserDto`).
3. **Advanced Jackson Serialization Features**:
   - **Global & Class Naming Strategies**: Support `@JsonNaming` with `PropertyNamingStrategies.SnakeCaseStrategy`, `KebabCaseStrategy`, `UpperCamelCaseStrategy`, and `LowerDotCaseStrategy`.
   - **Object Flattening & Inlining**: Support `@JsonUnwrapped` (inlining child properties into parent wire shape).
   - **Custom Serializer Value Extraction**: Support `@JsonValue` (designates a single method/field as the entire serialized value).
   - **Explicit Property Aliasing**: Support `@JsonAlias` for multi-name compatibility.
4. **Constrained & Wildcard Route Normalization**:
   - Normalize Spring regex parameters: `@GetMapping("/users/{id:[0-9]+}")` $\rightarrow$ positional segment `{0}` with a numeric constraint annotation, matching unconstrained TS parameter `{0}` positionally with an advisory constraint note instead of failing with `UNRESOLVED_ROUTE`.
   - Support Spring wildcards (`*` and `**`) in paths.

---

### Milestone 2: Deep TypeScript Contract & AST Type Parser
**Goal:** Parse TS interface/type declarations, recognize optionality/nullability, and enable **coordinated repair detection**.

1. **TypeScript Type AST Extractor**:
   - Inspect TS `interface`, `type` alias, `class`, and inline object literal definitions.
   - Extract property names, property types, and markers:
     - Optionality: `displayName?: string` vs required `displayName: string`.
     - Nullability: `string | null` vs `string`.
     - Union types, enums, primitive types, array types (`T[]` / `Array<T>`), and nested interfaces.
2. **Coordinated Repair Verification (Fixing V1 Test 2 Limitation)**:
   - When Java renames `displayName` $\rightarrow$ `name`, and TS client interface also updates `displayName` $\rightarrow$ `name`:
     - Compare Java candidate wire shape with TS candidate contract shape.
     - Because both candidate Java and candidate TS agree on `name`, report **`LIKELY_PRESERVED`**.
     - If TS still defines `displayName: string`, report **`LIKELY_VIOLATED`**.
3. **Advanced Zod Schema Decoder Parsing**:
   - Parse `z.object({...})` schema definitions:
     - Extract field names, `.optional()`, `.nullable()`, `.array()`, `.transform()`.
     - Detect strict vs passthrough modes: `z.object(...).strict()` flags extra Java fields as `LIKELY_VIOLATED`.

---

### Milestone 3: Bidirectional Request Analysis (`@RequestBody` $\leftrightarrow$ TS Payloads)
**Goal:** Validate POST/PUT/PATCH request payloads sent by TypeScript consumers against Java deserialization rules.

1. **Java Request Handler Extraction**:
   - Extract parameters annotated with `@RequestBody`, `@RequestParam`, `@PathVariable`, `@RequestHeader`.
   - Inspect Java deserialization rules:
     - Jackson `@JsonCreator` constructors and factory methods.
     - Setter methods / `@Setter` / builder deserialization.
     - Spring Validation annotations: `@NotNull`, `@NotBlank`, `@NotEmpty`, `@Size`, `@Min`, `@Max`.
2. **TypeScript Request Body Extraction**:
   - Detect request payloads in `fetch(url, { method: 'POST', body: JSON.stringify(payload) })` and `axios.post(url, payload)`.
   - Trace the type of `payload` to its declared interface/type.
3. **Request Direction Compatibility Rules**:
   - **Required Field Completeness**: If Java `@NotNull` / required setter is missing in TS payload $\rightarrow$ `LIKELY_VIOLATED`.
   - **Type Mismatch**: If TS passes `string` where Java expects numeric `Long` $\rightarrow$ `LIKELY_VIOLATED`.
   - **Optional Java Fields**: Additional optional fields in Java do not break existing TS clients $\rightarrow$ `LIKELY_PRESERVED`.

---

### Milestone 4: Modern Client Ecosystem Adapters & URL Resolution
**Goal:** Support Axios, TanStack Query, SWR, Angular `HttpClient`, and resolved URL constants.

1. **Native Client Adapters**:
   - **Axios**:
     - `axios.get<T>(url)`, `axios.post<T>(url, data)`, `axios.put`, `axios.delete`, `axios.patch`.
     - Custom Axios instances: `apiClient.get<T>(url)` where `apiClient = axios.create(...)`.
   - **TanStack Query / React Query**:
     - `useQuery({ queryKey: [...], queryFn: () => fetcher(...) })` / `useQuery(['key'], fetcher)`.
     - Follow the query function to its underlying HTTP client call.
   - **SWR**:
     - `useSWR(url, fetcher)` $\rightarrow$ link URL to fetcher's response type.
   - **Angular `HttpClient`**:
     - `this.http.get<T>(url)`, `this.http.post<T>(url, body)`.
2. **Constant & Path Resolver**:
   - Follow imported constants used as route paths:
     ```typescript
     import { USERS_API } from './constants';
     fetch(`${USERS_API}/${id}`);
     ```
   - Resolve base URL constants and exported path dictionaries.

---

### Milestone 5: Advanced Consumer AST Graph & Counterexample Engine
**Goal:** Pinpoint exact consumer breakages across monorepo packages with high-fidelity counterexample payloads.

1. **AST-Level Consumer Site Tracking**:
   - Trace beyond simple property mentions to actual AST consumption:
     - **Destructuring**: `const { displayName, email } = await fetchUser(id);`
     - **Member access**: `user.displayName`
     - **JSX bindings**: `<h1>{user.displayName}</h1>`
     - **Re-exports / Barrel files**: `export * from './userDto';`
2. **Realistic Counterexample JSON Generator**:
   - Generate schema-valid JSON counterexamples illustrating the exact mismatch:
     - For removed field: Payload with new field present, old field absent.
     - For type mismatch: String where number is expected, or null where non-null is expected.
     - For request mismatch: Incomplete JSON body missing the `@NotNull` field.
3. **Advisory Output Enhancements**:
   - Include exact diff paths and targeted human-actionable repair hints:
     ```json
     {
       "repairHint": "Java endpoint '/api/users/{id}' renamed wire property 'displayName' -> 'name'. Update TS interface 'UserDto' in frontend/src/types/user.ts:14 and consumers in UserProfile.tsx:42."
     }
     ```

---

## 3. Implementation Phasing & Target Files

| Phase | Milestone Name | Key Files Modified / Created |
| :--- | :--- | :--- |
| **Phase 6** | Lombok & Spring Container Synthesis | `packages/analysis/src/sajimora/cross-language/LombokAccessorSynthesizer.ts`<br>`packages/analysis/src/sajimora/cross-language/SpringContainerUnwrapper.ts`<br>`packages/analysis/src/sajimora/cross-language/JacksonWireShapeExtractor.ts` |
| **Phase 7** | TypeScript Interface AST Parser & Coordinated Repair | `packages/analysis/src/sajimora/cross-language/TypeScriptTypeParser.ts`<br>`packages/analysis/src/sajimora/cross-language/WireCompatibility.ts`<br>`packages/analysis/src/sajimora/cross-language/CrossLanguageImpactAnalyzer.ts` |
| **Phase 8** | Bidirectional Request Payload Verification | `packages/analysis/src/sajimora/cross-language/JavaRequestExtractor.ts`<br>`packages/analysis/src/sajimora/cross-language/TypeScriptRequestExtractor.ts`<br>`packages/analysis/src/sajimora/cross-language/WireCompatibility.ts` |
| **Phase 9** | Axios, TanStack Query & Client Ecosystem | `packages/analysis/src/sajimora/cross-language/adapters/AxiosClientAdapter.ts`<br>`packages/analysis/src/sajimora/cross-language/adapters/TanStackQueryAdapter.ts`<br>`packages/analysis/src/sajimora/cross-language/adapters/UrlConstantResolver.ts` |
| **Phase 10** | AST Consumer Graph & Real-Repo Benchmark | `packages/analysis/src/sajimora/cross-language/TypeScriptConsumerGraph.ts`<br>`packages/analysis/src/sajimora/cross-language/CounterexampleGenerator.ts`<br>`packages/analysis/tests/sajimora/cross-language/RealRepoBenchmark.test.ts` |

---

## 4. Acceptance Criteria & Quality Gates

1. **Advisory Invariance**:
   - `assurance` remains strictly `"ADVISORY_ONLY"`.
   - Never calls or registers with production gates (`ProductionVerificationCore`, `AcceptedEvidence`, `VerdictAuthorityBridge`).
2. **Coordinated Repair Invariance**:
   - When both Java backend and TypeScript frontend are updated in the candidate snapshot to match new contracts, verdict **must** be `LIKELY_PRESERVED`.
3. **Lombok Support**:
   - Standard `@Data`, `@Getter`, `@Value`, and `@Builder` classes serialize correctly into synthetic wire shapes without throwing `UNSUPPORTED_LOMBOK_ACCESSOR`.
4. **Performance & Memory Boundaries**:
   - AST-based scanning without running full `ts.Program` across entire monorepos ensures heap usage remains bounded ($< 500\text{ MB}$ RSS on large monorepos).
   - Execution finishes in $< 10\text{s}$ for average repositories.
