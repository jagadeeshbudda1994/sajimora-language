# SAJIMORA — Java Commercial Coverage & Phased Engineering Master Plan

> **Author:** Sajimora Architecture & Verification Team  
> **Date:** September 26, 2026  
> **Target:** Production-Grade Enterprise Commercialization (Paid Enterprise Java / Monorepo CI Verification Engine)  
> **Repository Root:** `e:\sajimora-v32`  
> **Architecture Invariant:** `VerdictAuthority.ts` remains byte-for-byte **FROZEN** (`7bc9af6915eab2f1c4ad7ebf5e1e8181007021ad0c4328cdb30679dc0a0576bc`).

---

## 1. Executive Summary & Working Tree Calibration

In enterprise computing, Java powers mission-critical backends across banking, healthcare, retail, and telecommunications. When enterprise backend teams modify shared microservices, libraries, or DTO contracts, runtime ABI mismatches (`NoSuchMethodError`, `IncompatibleClassChangeError`, `NullPointerException`) cost millions in outages and developer downtime.

Sajimora’s mission is to mathematically verify contract preservation across Git revisions ($R-1 \to R$), issuing deterministic, authoritative verdicts:
* **`PRESERVED`**: Proven that 100% of evaluable Java callers across all modules remain source- and binary-compatible, generating an authoritative cryptographic proof receipt that supports a policy-controlled deferral or reduction of redundant downstream integration suites.
* **`VIOLATED`**: Proven that at least one caller is broken, accompanied by an exact SHA-256 Incompatibility Witness pinpointing the offending file, line number, column, and broken nominal method/field contract.
* **`UNKNOWN`**: Strict fail-closed guard emitted whenever code exhibits unresolvable runtime reflection, dynamic proxies, or uncertified classpath boundaries.

### Current Working Tree Calibration (Java Track)
The repository contains an established Java language track ([`packages/analysis/src/sajimora/languages/java`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/java)) and test suites ([`JavaCertificationJ7.test.ts`](file:///e:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts), [`JavaMultiModuleJ8.test.ts`](file:///e:/sajimora-v32/packages/analysis/tests/sajimora/JavaMultiModuleJ8.test.ts), [`JavaCampaignJ10B.test.ts`](file:///e:/sajimora-v32/packages/analysis/tests/sajimora/JavaCampaignJ10B.test.ts)):

1. **Active Verified Capabilities in Current Worktree:**
   * **Binding Classification (`J-1` to `J-12`):** Fully classified in [`packages/core/src/sajimora/types/binding.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/binding.ts#L24-L36) covering single imports, wildcards, static imports, qualified FQCN access, same-package references, inheritance (`extends`), interface implementation (`implements`), method references (`Class::method`), and constructor references (`Class::new`).
   * **Nominal Java Type IR (`JavaTypeIR`):** Distinct from TypeScript structural IR, implementing nominal FQCN representation for primitives, reference types, arrays, class definitions, and method signatures in [`packages/analysis/src/sajimora/languages/java/ir/JavaTypeIR.ts`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/java/ir/JavaTypeIR.ts).
   * **Explicit Scope Guarantee (`JAVA_ALL_EXPLICIT`):** Formally recognized in [`packages/core/src/sajimora/types/obligation.ts`](file:///e:/sajimora-v32/packages/core/src/sajimora/types/obligation.ts#L6); Java requires explicit visibility and package qualification, eliminating structural duck-typing ambiguity.
   * **Java Proof Producer & Checker:** Active in [`JavaCertificationJ7.test.ts`](file:///e:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts) enforcing zero-trust DAG verification, rule spoofing rejection, and bit-for-bit replay stability.
   * **Multi-Module & Offline Impact Scaffolding:** [`OfflineDependencyGraph.ts`](file:///e:/sajimora-v32/packages/impact-analysis/src/OfflineDependencyGraph.ts) parses package statements, wildcard imports, and Spring Boot annotations (`@RestController`, `@Service`, `@Entity`).

2. **Confirmed Gaps & Boundaries:**
   * **JLS §15.12 Overload Selection:** Complex compile-time overload selection (most-specific method selection across primitive widening, boxing, and varargs) is not fully certified.
   * **Generics with Wildcards:** Bounded wildcards (`? extends T`, `? super T`) and bridge method syntheses are conservatively gated.
   * **Maven / Gradle Sealed Multi-Module Topologies:** Ingestion of multi-module `pom.xml` and `build.gradle` graphs without disk checkout operations needs formal sealed certification.
   * **Runtime Reflection Boundaries:** `java.lang.reflect.*`, dynamic bytecode generation (CGLIB/ByteBuddy), and dynamic proxies (`Proxy.newProxyInstance`) must remain explicit fail-closed boundaries (`J-X1` to `J-X3`).

---

## 2. Combinations Analysis: The Java Commercial Readiness Matrix

For paying enterprise customers, Sajimora must systematically handle the Cartesian product of:
$$\text{Java Provider Declaration} \times \text{Java Consumer Site} \times \text{Classpath / Build Topology} \times \text{Nominal Type Surface} \times \text{Code Mutation}$$

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                             JAVA SCENARIO COMBINATIONS                                 │
├──────────────────────────┬─────────────────────────────┬───────────────────────────────┤
│ Combination Category     │ Implemented In Code         │ Needs To Be Implemented       │
├──────────────────────────┼─────────────────────────────┼───────────────────────────────┤
│ 1. Provider Forms        │ • Classes (public/pkg)      │ • Sealed classes / permits    │
│                          │ • Interfaces (standard)     │ • Records (compact constructors)│
│                          │ • Enums & enum constants    │ • Default & static iface meth │
│                          │ • Methods & constructors    │ • Annotation definitions (@iface)│
│                          │ • Fields (static/instance)  │ • Inner, nested & local classes│
├──────────────────────────┼─────────────────────────────┼───────────────────────────────┤
│ 2. Consumer Sites        │ • Direct method calls       │ • Method refs (Class::method) │
│                          │ • Constructor invocation    │ • Constructor refs (Class::new│
│                          │ • Field reads & writes      │ • Anonymous inner class inst  │
│                          │ • Class extends             │ • Super method calls (super.m)│
│                          │ • Interface implements      │ • Annotation usages on members│
├──────────────────────────┼─────────────────────────────┼───────────────────────────────┤
│ 3. Build & Resolution    │ • Single-type import (J-1)  │ • Maven pom.xml multi-module  │
│                          │ • Package wildcard (J-2)    │ • Gradle subprojects graph    │
│                          │ • Static single import (J-3)│ • JPMS (module-info.java)     │
│                          │ • Qualified FQCN (J-5)      │ • Transitive dependency shade │
│                          │ • Same-package ref (J-6)    │ • External binary JAR ABI check│
├──────────────────────────┼─────────────────────────────┼───────────────────────────────┤
│ 4. Nominal Type System   │ • 8 Primitives & void       │ • Generics & bounded wildcards│
│                          │ • FQCN reference types      │ • Primitive boxing / unboxing │
│                          │ • Single inheritance rules  │ • Intersection types (T & A)  │
│                          │ • Array types (T[])         │ • Checked exception hierarchy │
│                          │ • Nominal subtyping checks  │ • Type erasure bridge methods │
├──────────────────────────┼─────────────────────────────┼───────────────────────────────┤
│ 5. Mutation Scenarios    │ • Method param addition     │ • Visibility narrowing (pub→priv│
│                          │ • Symbol deletion (proven)  │ • Return type covariance      │
│                          │ • Parameter count mismatch  │ • Adding checked exception    │
│                          │ • Field deletion            │ • Adding abstract method to iface│
│                          │ • Basic body no-op identity │ • Overload ambiguity hijacking│
└──────────────────────────┴─────────────────────────────┴───────────────────────────────┘
```

---

## 3. Structural Comparison: Java Nominal Typing vs. TypeScript Structural Typing

Sajimora's architecture separates Java from TypeScript because their type systems operate on fundamentally distinct mathematical principles:

| Verification Dimension | TypeScript (Structural / Duck Typing) | Java (Nominal / JVM Typing) | Impact on Sajimora Engine |
| :--- | :--- | :--- | :--- |
| **Type Equality** | Evaluated by deep shape crawl; identical fields match. | Evaluated by FQCN (`com.acme.User`). Different names never match. | Java identity checking is orders of magnitude faster (hash lookup). |
| **Subtyping** | Contravariant parameters, covariant returns, excess property checks. | Explicit inheritance tree (`extends`, `implements`) defined at declaration. | Java subtyping is a deterministic DAG traversal over declared ancestors. |
| **Method Overloading** | Syntactic signatures collapsed to single implementation. | Distinct compiled method signatures: `(Ljava/lang/String;)V` vs `(I)V`. | Java call sites bind to exact JVM descriptor; no signature collapse. |
| **Resolution** | Arbitrary path aliases (`@core/*`), barrel files, `export *`. | Strict package directory convention (`com/acme/Service.java`) or FQCN. | Java module resolution is deterministic and immune to re-export loops. |
| **Dynamic Execution** | `eval()`, dynamic object indexing (`obj[key]()`). | Reflection (`Method.invoke`), dynamic proxies, bytecode generation. | Java reflection is explicitly cataloged as `J-X1..J-X3` boundaries. |

---

## 4. Master Phased Engineering Plan for Java Commercial Readiness

Execution is structured into **7 sequential phases**, mirroring the rigorous promotion rules established for TypeScript:

```
                  ┌────────────────────────────────────────────────────────┐
                  │          PHASE J1: FQCN DIRECT BINDING BASELINE        │
                  │   Exact FQCN imports, method calls, nominal arity       │
                  └───────────────────────────┬────────────────────────────┘
                                              │
                                              ▼
                  ┌────────────────────────────────────────────────────────┐
                  │       PHASE J2: SEALED MULTI-MODULE BUILD TOPOLOGY     │
                  │   Maven pom.xml & Gradle project graphs without leaks  │
                  └───────────────────────────┬────────────────────────────┘
                                              │
                                              ▼
                  ┌────────────────────────────────────────────────────────┐
                  │       PHASE J3: JLS §15.12 METHOD OVERLOAD SELECTION   │
                  │   Most specific method, boxing/unboxing, and varargs   │
                  └───────────────────────────┬────────────────────────────┘
                                              │
                                              ▼
                  ┌────────────────────────────────────────────────────────┐
                  │       PHASE J4: INHERITANCE & DEFAULT METHOD CONTRACTS │
                  │   Abstract methods, interface defaults, binary compat   │
                  └───────────────────────────┬────────────────────────────┘
                                              │
                                              ▼
                  ┌────────────────────────────────────────────────────────┐
                  │          PHASE J5: GENERICS, WILDCARDS & ERASURE       │
                  │   ? extends T, ? super T, type parameters, bridges     │
                  └───────────────────────────┬────────────────────────────┘
                                              │
                                              ▼
                  ┌────────────────────────────────────────────────────────┐
                  │      PHASE J6: SPRING BOOT & REST CONTRACT BRIDGING    │
                  │   @RestController, DTO fields, HTTP route invariance   │
                  └───────────────────────────┬────────────────────────────┘
                                              │
                                              ▼
                  ┌────────────────────────────────────────────────────────┐
                  │        PHASE J7: OPERATIONAL BEHAVIORAL PROFILES       │
                  │   Checked exceptions, terminal throw, bytecode delta   │
                  └────────────────────────────────────────────────────────┘
```

---

### Phase J1 — FQCN Direct Binding Baseline & Nominal Signature Verification

* **Objective:** Establish the certified baseline for direct Java method calls, constructor invocations, and field accesses across identical revisions.
* **Scope & Combinations:**
  - Direct class method invocations (`service.process(x)`).
  - Constructor instantiation (`new CustomerService(repo)`).
  - Field reads and writes (`order.status = Status.PAID`).
  - Nominal arity checks (calling with fewer/more arguments than declared).
* **Engineering Implementation:**
  - In [`JavaLanguageAdapter.ts`](file:///e:/sajimora-v32/packages/analysis/src/sajimora/languages/java/JavaLanguageAdapter.ts):
    - Connect sealed Git file reader to extract Java AST via pinned Java parser.
    - Extract FQCN declaration signatures and caller invocation descriptors.
  - In `JavaSemanticRules.ts`:
    - Implement `JR1NominalEqualityRule`: Exact FQCN and primitive match $\to$ `COMPATIBLE`.
    - Implement `JR2PrimitiveWideningRule`: JLS §5.1.2 widening conversions (e.g. `int` $\to$ `long`, `float` $\to$ `double`) $\to$ `COMPATIBLE`.
    - Implement `JR3ArityMismatchRule`: Parameter count mismatch $\to$ `INCOMPATIBLE` with consumer line number.
* **Measurable Promotion Gates:**
  - 0 oracle mismatches against `javac` ground truth on direct call fixtures.
  - 0 false `PRESERVED` verdicts when method arguments narrow unsafely.
  - Deterministic replay stability on 100+ synthetic method mutation fixtures.

---

### Phase J2 — Sealed Multi-Module Build Topology (Maven & Gradle)

* **Objective:** Enable sealed dependency resolution across multi-module Java enterprise repositories without relying on live host filesystem builds.
* **Scope & Combinations:**
  - Multi-module Maven projects (`<modules><module>core</module><module>api</module></modules>`).
  - Multi-project Gradle builds (`include 'core', 'service', 'app'`).
  - Inter-module compile dependencies (`implementation project(':core')`).
  - Package wildcard imports (`import com.acme.service.*`).
* **Engineering Implementation:**
  - In `JavaProjectGraphBuilder.ts`:
    - Parse root `pom.xml` and `settings.gradle` directly from Git object trees.
    - Build an in-memory directed project graph mapping module coordinates (`groupId:artifactId`) to subdirectories.
  - In `JavaSealedCompilerHost.ts`:
    - Resolve cross-module imports by querying internal project graph symbols before external library dependencies.
    - Emit immutable **sealed resolution receipts** with full provenance traces for every resolved class.
    - Flag unresolvable external Maven dependencies with explicit, fail-closed `UNKNOWN` receipts.
* **Measurable Promotion Gates:**
  - All reached inter-module resolution edges produce sealed receipts.
  - Clean Case-B oracle alignment across real multi-module Java repositories (e.g. Spring PetClinic, Jackson Core).
  - 0 false `PRESERVED` on missing sibling module dependencies.

---

### Phase J3 — JLS §15.12 Method Overload Resolution & Selection

* **Objective:** Implement complete compile-time method overload resolution matching the Java Language Specification (JLS §15.12).
* **Scope & Combinations:**
  - Overload selection without boxing/varargs (Phase 1: subtyping alone).
  - Overload selection with boxing/unboxing (Phase 2: JLS §5.1.7 / §5.1.8).
  - Overload selection with variable arity / varargs (Phase 3: `T... args`).
  - Most specific method selection and ambiguous method calls (JLS §15.12.2.5).
* **Engineering Implementation:**
  - In `JavaMethodOverloadResolver.ts`:
    - When a caller invokes an overloaded method, evaluate candidate signatures in three strict JLS phases:
      1. Applicable methods without boxing or varargs.
      2. Applicable methods using autoboxing/unboxing.
      3. Applicable methods using varargs.
    - Identify the *most specific method* chosen at revision $R-1$.
    - Verify whether revision $R$ preserves that selection.
    - If a new overload hijacks the call site or introduces compile-time ambiguity (`reference to m is ambiguous`) $\to$ **`VIOLATED`** with the offending caller line number.
* **Measurable Promotion Gates:**
  - 0 oracle mismatches against `javac` on overloaded method suites (primitive widening vs boxing precedence).
  - Exact `VIOLATED` witnesses emitted when newly added overloads cause ambiguous dispatch.

---

### Phase J4 — Inheritance, Interface Default Methods & Abstract Contracts

* **Objective:** Verify nominal class inheritance, interface implementation obligations, and Java 8+ `default` / `static` interface method additions.
* **Scope & Combinations:**
  - Single class inheritance (`class Dog extends Animal`).
  - Multiple interface implementation (`class Service implements InitializingBean, DisposableBean`).
  - Adding an abstract method to an interface (breaks non-abstract implementers $\to$ `VIOLATED`).
  - Adding a `default` method to an interface (preserves existing implementers $\to$ `PRESERVED`).
  - Narrowing method visibility in subclasses (e.g. `public` in superclass $\to$ `protected` in subclass $\to$ `VIOLATED`).
* **Engineering Implementation:**
  - In `JavaInheritanceClosure.ts`:
    - Traverse transitive nominal ancestry trees across all workspace modules.
  - In `JavaCompatibilityEngine.ts`:
    - **Abstract Method Rule:** If candidate interface adds an abstract method without a `default` implementation, find all concrete implementing classes. If any implementer lacks the method $\to$ **`VIOLATED`** (`INCOMPATIBLE_IMPLEMENTATION`).
    - **Default Method Rule:** If candidate interface adds a `default` method, verify that no conflicting default methods exist in sibling interfaces (diamond inheritance check). If conflict-free $\to$ **`PRESERVED`**.
    - **Visibility Invariance:** Ensure subclass method visibility is greater than or equal to superclass method visibility.
* **Measurable Promotion Gates:**
  - Clean verification of interface evolution fixtures (breaking abstract methods vs non-breaking default methods).
  - 0 false `PRESERVED` verdicts when concrete classes fail to implement new interface obligations.

---

### Phase J5 — Generics, Bounded Wildcards & Type Erasure

* **Objective:** Verify generic classes, type parameters, invariant/covariant/contravariant wildcards, and JVM bridge method obligations.
* **Scope & Combinations:**
  - Invariant type arguments (`List<Dog>` is not assignable to `List<Animal>`).
  - Covariant wildcards (`List<? extends Animal>` accepts `List<Dog>`).
  - Contravariant wildcards (`Consumer<? super Dog>` accepts `Consumer<Animal>`).
  - Type parameter bounds (`<T extends Comparable<T>>`).
  - Raw type usages (`List raw = new ArrayList()`).
* **Engineering Implementation:**
  - In `JavaGenericRelationEngine.ts`:
    - Implement formal wildcard subtyping rules adhering to JLS §4.5.1:
      - `? extends T` subtyping evaluates covariance ($\le$).
      - `? super T` subtyping evaluates contravariance ($\ge$).
      - Unbounded `?` matches any reference type.
    - Check type parameter bound constraints: if candidate narrows a generic bound (`<T>` $\to$ `<T extends Number>`) and existing caller passes a non-matching type $\to$ **`VIOLATED`**.
* **Measurable Promotion Gates:**
  - 0 oracle mismatches against `javac` generic type checking.
  - Wildcard assignment verification matching JLS formal subtyping.

---

### Phase J6 — Spring Boot & REST Contract Bridging (Enterprise DTOs)

* **Objective:** Bridge Java backend Spring Boot controllers and DTOs with frontend/downstream consumers, verifying API payload invariance.
* **Scope & Combinations:**
  - Controller endpoints (`@RestController`, `@GetMapping`, `@PostMapping`, `@PatchMapping`).
  - JSON serialization properties (`@JsonProperty("custom_name")`, `@JsonIgnore`).
  - Bean validation constraints (`@NotNull`, `@NotBlank`, `@Size`).
  - DTO field renames, additions, and deletions.
* **Engineering Implementation:**
  - In `JavaSpringRouteExtractor.ts`:
    - Extract REST endpoint path templates and request/response DTO schemas from Spring annotations.
  - In `JavaDtoContractVerifier.ts`:
    - If a Java backend engineer renames a DTO field (`userId` $\to$ `accountId`):
      - Query downstream API consumers (including frontend TypeScript API clients in polyglot repos).
      - Emit **`VIOLATED`** pinpointing the exact consumer line number expecting the old JSON field name.
    - If a new `@NotNull` constraint is added to a previously optional request parameter $\to$ **`VIOLATED`** for existing callers omitting the field.
* **Measurable Promotion Gates:**
  - End-to-end verification of Spring Boot REST controllers and DTO refactorings.
  - Polyglot bridge test passing between Java Spring DTOs and TypeScript Axios/Fetch callers.

---

### Phase J7 — Operational Behavioral Profiles & Checked Exceptions

* **Objective:** Verify execution outcomes beyond signatures, detecting introduced exceptions, deleted throws, and behavioral divergences.
* **Scope & Combinations:**
  - Checked Exception Alterations: Adding a checked exception (`throws IOException`) breaks unhandled callers $\to$ `VIOLATED`.
  - Terminal Throws: Replacing working logic with `throw new UnsupportedOperationException()` $\to$ `VIOLATED` with operational witness.
  - Pure Logic Refactorings: Variable renames, internal loop rewrites preserving return contracts $\to$ `PRESERVED`.
* **Engineering Implementation:**
  - In `JavaOperationalAnalyzer.ts`:
    - **Checked Exception Rule:** Check caller try-catch and throws clauses against candidate method signatures. If candidate introduces a new checked exception not caught by caller $\to$ **`VIOLATED`** (`UNHANDLED_CHECKED_EXCEPTION`).
    - **Terminal Throw Detection:** Detect unconditional exception instantiations introduced in candidate method bodies.
    - **Binding-Preserving Alpha-Normalization:** Normalize local variable names and bytecode instructions over a restricted AST subset to prove behavioral preservation on safe refactorings.
* **Measurable Promotion Gates:**
  - Dedicated end-to-end Java F0 assertions registered in the test suite.
  - Operational witnesses verifying introduced exceptions and terminal throws.

---

## 5. Master Phase Execution Ledger & Measurable Promotion Gates

Instead of unverified percentage projections, promotion into certified status is governed strictly by empirical verification gates:

| Phase | Core Deliverable | Target Component | Measurable Promotion Gates | Hypothesis / Target Scope |
| :--- | :--- | :--- | :--- | :--- |
| **Current Baseline** | Nominal Type IR, J1–J12 Bindings, Proof Checker | `JavaLanguageAdapter.ts` | `JavaCertificationJ7.test.ts` passes; FQCN and primitive checks pass. | Nominal primitive & reference equality. |
| **Phase J1** | FQCN Direct Binding Baseline | `JavaLanguageAdapter.ts` | 0 `javac` oracle mismatches on direct method/constructor/field call fixtures. | Direct single-class method calls and field access. |
| **Phase J2** | Multi-Module Build Topology | `JavaProjectGraphBuilder.ts` | All reached inter-module edges produce sealed receipts; unreached stay `UNKNOWN`. | Multi-module Maven (`pom.xml`) & Gradle subprojects. |
| **Phase J3** | Overload Resolution (JLS §15.12) | `JavaMethodOverloadResolver.ts` | 0 false-`PRESERVED` on overload dispatch hijacking fixtures; boxing verified. | Overloaded methods, boxing/unboxing, varargs. |
| **Phase J4** | Inheritance & Default Methods | `JavaInheritanceClosure.ts` | 0 false-`PRESERVED` when implementers fail new abstract interface methods. | Class inheritance, interface defaults, abstract classes. |
| **Phase J5** | Generics, Wildcards & Erasure | `JavaGenericRelationEngine.ts` | 0 `javac` mismatches on bounded wildcard subtyping (`? extends`, `? super`). | Generic collections, bounds, and type arguments. |
| **Phase J6** | Spring Boot & REST Bridging | `JavaDtoContractVerifier.ts` | Exact `VIOLATED` witnesses for broken DTO fields across downstream consumers. | Enterprise Spring Boot REST microservices. |
| **Phase J7** | Operational Behavioral Profiles | `JavaOperationalAnalyzer.ts` | Registered end-to-end Java F0 assertions; terminal throw counterexamples proven. | Checked exceptions and runtime behavioral divergence. |

---

## 6. Commercial Rule of Certification for Paid Enterprise Java

To charge enterprise customers for Sajimora Java Verification:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        COMMERCIAL ENTERPRISE JAVA STANDARDS                            │
├─────────────────────────┬──────────────────────────────────────────────────────────────┤
│ 1. Zero Silent Drops    │ Every Java reference discovered in revision R-1 must be      │
│                         │ accounted for in the audit trace without exception.          │
├─────────────────────────┼──────────────────────────────────────────────────────────────┤
│ 2. Scoped Compatibility │ PRESERVED proves source and binary compatibility within the  │
│    Receipts             │ certified fragment, enabling policy-controlled test deferral.│
├─────────────────────────┼──────────────────────────────────────────────────────────────┤
│ 3. Exact Incompatibility│ VIOLATED must pinpoint the consumer file path, line number,  │
│    Witnesses            │ column, and broken nominal method/field descriptor.          │
├─────────────────────────┼──────────────────────────────────────────────────────────────┤
│ 4. Honest & Contained   │ If code uses dynamic reflection (Method.invoke) or bytecode  │
│    UNKNOWN              │ manipulation, UNKNOWN must be localized to that specific     │
│                         │ site with remediation, never failing closed on unrelated code│
└─────────────────────────┴──────────────────────────────────────────────────────────────┘
```
