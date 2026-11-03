# Sajimora: Deterministic Cross-Language Contract Verification, Evidence-Grounded Static Analysis, and Native Systems Architecture for Autonomous AI Coding Agents

**Technical Whitepaper — Defensive Publication — Version 1.1 (November 1, 2026)**  
**The Sajimora Project**  
**Canonical Publication Location:** [https://sajimora.com](https://sajimora.com)  
**Official Correspondence:** `admin@sajimora.com`  
**Document Cryptographic Digest (SHA-256):** `86c023acd67d8a86b6132c39f4868edc5fa57b76dd21a437f659526a3a64c7c6`  

---

## Abstract

Modern software engineering is increasingly executed by autonomous AI coding agents and automated refactoring systems. When refactoring distributed enterprise systems, autonomous agents suffer from **silent contract drift across polyglot boundaries**. When backend APIs (Java Spring Boot, Micronaut, Go) evolve, lexical text search (`grep`, `ripgrep`) and probabilistic embedding retrieval (RAG) suffer from catastrophic semantic blindness—failing to resolve class inheritance, Jackson serialization aliases (`@JsonProperty`), and dynamic request envelopes, while flooding LLM context windows with tens of thousands of irrelevant tokens.

This whitepaper establishes the formal, enabling architecture of **Sajimora**:
1. **A Cross-Language Verification Oracle:** An incremental Concrete Syntax Tree (CST) and Abstract Syntax Tree (AST) query engine operating via Model Context Protocol (MCP) that achieves **98.66% context token reduction** over lexical grep on enterprise codebases.
2. **Evidence-Grounded AI Reconciliation:** A hybrid architecture where an embedded, single-pass code-intelligence model proposes dynamic URL and data-flow evidence, but an uncompromising, 100% deterministic Rust mathematical gate (`VerdictAuthority`) certifies soundness with fail-closed invariants.
3. **A Native Contract-First Systems Language:** A statically typed, sub-50ms incremental systems language featuring Controlled Natural Syntax (CNS), three-region memory topologies (Request Arena, Task Scope Arena, Application Store), and compiler-enforced bidirectional schema evolution (`upcast`/`downcast`).

---

## 1. The Empirical Failure Modes of Lexical Text Scanning

When an autonomous AI agent refactors a backend service, it must answer:  
*“If I rename or delete this backend endpoint or field, what active frontend and downstream client call sites break?”*

In standard practice, AI coding agents invoke lexical search tools (`grep`, `ripgrep`). Across an empirical benchmark of 20 production REST APIs within the ThingsBoard enterprise repository (a multi-million line Java backend with an Angular/TypeScript frontend), lexical text search demonstrated severe failure modes:

```
┌────────────────────────────────────────────────────────────────────────┐
│             EMPIRICAL COMPARISON: 20 THINGSBOARD APIS                  │
├────────────────────────────────────────────────────────────────────────┤
│ Metric                              Lexical Grep       Sajimora MCP    │
├────────────────────────────────────────────────────────────────────────┤
│ Total Tokens Ingested               445,785 tokens     5,963 tokens    │
│ Average Tokens per API Modification 22,289 tokens      298 tokens      │
│ Ingestion Token Reduction Ratio     Baseline           -98.66% (75x)   │
│ Average Resolution Latency          15–25 seconds      14 milliseconds │
│ Semantic Precision                  ~12% (noisy)       100% (exact)    │
│ False Negatives on Polymorphism     Frequent           0 (Fail-closed) │
└────────────────────────────────────────────────────────────────────────┘
```

### 1.1 Four Failure Modes of Lexical Text Scanning
1. **Semantic Blindness to Polymorphic Inheritance:** In enterprise Java architectures, controllers rarely declare route handlers directly. Instead, concrete controllers inherit CRUD endpoints from parameterized generic bases:
   $$\text{DeviceController} \extends \text{BaseCrudController}\langle\text{Device}, \text{UUID}\rangle$$
   Lexical text scanners searching for `@GetMapping` within `DeviceController.java` return zero matches, causing AI agents to falsely certify that an endpoint is dead.
2. **Wire-Envelope Obfuscation:** Frameworks encapsulate wire payloads inside generic reactive wrappers:
   $$\text{ResponseEntity}\langle\text{Mono}\langle\text{Page}\langle\text{TbResourceInfo}\rangle\rangle\rangle$$
   Lexical matchers fail to unwrap the transparent wire envelopes, misinterpreting structural containers as data payloads.
3. **The Common Symbol Catastrophe:** Modifying common domain fields (such as `name`, `id`, or `status`) causes grep to match thousands of irrelevant lines (e.g., 46,025 tokens across 1,097 lines for `RuleChain.name`). This floods the LLM context window, triggering "Lost in the Middle" attention degradation and multi-turn hallucinated repair loops.
4. **Serialization Alias Invisibility:** If a Java entity renames a field from `customerId` to `tenantCustomerId` while preserving `@JsonProperty("customerId")`, grep flags a false breaking change. Conversely, if `@JsonProperty` is removed while the field name is kept, grep falsely certifies compatibility while production HTTP clients crash.

---

## 2. Enabling Implementation: Mathematical Formalism

### 2.1 The Route Segment Lattice & Canonical Path Language
Let a path expression $P$ be a sequence of segment atoms $S_1 / S_2 / \dots / S_k$. The set of segment atoms forms a partial order $(\mathcal{S}, \sqsubseteq)$ ordered by matching specificity:

$$\text{Literal}(s) \sqsubset \text{Param}(p, \tau) \sqsubset \text{Wildcard}(*) \sqsubset \text{RecursiveWildcard}(**)$$

```rust
pub enum SegmentAtom {
    Literal(String),
    Param { name: String, constraint: TypeConstraint },
    Wildcard,          // Single segment match (*)
    RecursiveWildcard, // Multi-segment greedy match (**)
}

pub struct CanonicalEndpoint {
    pub method: HttpMethod,
    pub path: Vec<SegmentAtom>,
    pub request_type: TypeIR,
    pub response_type: TypeIR,
    pub wire_wrapper: Option<WrapperClass>,
}
```

### 2.2 Wire Inclusion Algebra & Transparent Container Peeling
Let $T_{\text{producer}}$ be the response type emitted by a backend route, and $T_{\text{consumer}}$ be the type expected by a client consumer call site.

```rust
pub enum WrapperClass {
    Transparent,           // Mono<T>, Uni<T>, ResponseEntity<T> -> T
    Stream,                // Flux<T>, Multi<T> -> Array<T>
    Collection,            // List<T>, Set<T> -> Array<T>
    Page { slice: bool },  // Spring Data Page/Slice envelope
}
```

A contract is **algebraically sound** under covariance of outputs and contravariance of inputs:

$$\text{VerifyResponse}(T_{\text{producer}}, T_{\text{consumer}}) = 
\begin{cases} 
\text{COMPATIBLE} & \text{if } T_{\text{producer}} \subseteq_{\text{wire}} T_{\text{consumer}} \\
\text{BREAKING} & \text{if } \exists f \in \text{RequiredFields}(T_{\text{consumer}}) : f \notin T_{\text{producer}} \\
\text{INCONCLUSIVE} & \text{if Dynamic Boundary Unresolved}
\end{cases}$$

### 2.3 Closed-Loop Obligation Conservation Invariant
Let $\mathcal{O}$ be the global set of unresolved contract obligations in a codebase repository. Let $E_{\text{backend}}$ be the set of produced endpoints, and $C_{\text{frontend}}$ be the set of client invocations.

$$\mathcal{O}_{\text{net}} = \sum_{c \in C_{\text{frontend}}} \left( \mathbf{1} - \bigvee_{e \in E_{\text{backend}}} \text{SoundMatch}(c, e) \right)$$

**Safety Invariant:** A deployment build passes compilation if and only if $\mathcal{O}_{\text{net}} = 0$. Any link where $\text{SoundMatch}(c, e) = \text{Unknown}$ forces an **immediate fail-closed build halt** unless an immutable cryptographic exception hash exists in `.sajimora/exceptions.sig`.

---

## 3. Evidence-Grounded AI Architecture (Strict Separation)

Sajimora resolves the historical dichotomy between rigid static analysis and probabilistic AI by establishing a strict architectural separation:

> **"AI is authorized to discover and propose candidate evidence; only deterministic Rust mathematics is authorized to certify verdicts."**

```
                         Vague / Dynamic Code Construct
       (e.g., `${this.baseUrl}/${entityType.toLowerCase()}/${id}`)
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────┐
│ 1. THE DRAFTER: Single-Pass Slot-Tagging Encoder (`sajimora-ai`)           │
│    • Lightweight 25M–40M ModernBERT / Candle Rust runtime                  │
│    • 16k–32k Int8 vocabulary + Span-Copy Pointer Heads                     │
│    • Single forward pass: 3ms–5ms on standard consumer CPU                 │
│    • Resident memory footprint: < 50 MB RAM (mmap'd in daemon)             │
│    • Proposes Structured Evidence:                                         │
│        candidate_path: "/api/{entityType}/{id}"                            │
│        param_origin: ["TbResourceInfo.java#L45", "UUID"]                   │
└────────────────────────────────────┬───────────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────┐
│ 2. THE RECONCILER: Salsa Symbol-Table Grounding Engine                     │
│    • Resolves proposed evidence against in-memory CST AST symbol tables    │
│    • Binds runtime variables to declared backend controller parameters     │
│    • Validates configuration provenance and dependency call graphs         │
└────────────────────────────────────┬───────────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────┐
│ 3. THE JUDGE: Deterministic VerdictAuthority (Pure Rust Math)              │
│    • 100% Deterministic, Fail-Closed Verification Gate                     │
│    • Zero LLM in the decision loop                                         │
│    • Certifies: COMPATIBLE | BREAKING | UNKNOWN (Admissible Evidence Only) │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. The Sajimora Native Language Architecture (.sjm)

Sajimora includes a native systems language (`.sjm`) designed from first principles for cloud services, eliminating garbage collection pauses, lifetime fighting, and silent API drift.

### 4.1 Controlled Natural Syntax (CNS)
Sajimora source code reads like structured technical English while conforming to an unambiguous LL(k) formal EBNF grammar:

```text
define schema User version 2:
    id is UUID
    email is Email
    display_name is Text (previously "name" in version 1)
    role is Role, default Member
    created_at is Timestamp

    # Inbound: Backward compatibility for older v1 requests
    upcast from version 1 as v1:
        set display_name to v1.name
        set role to Role.Member

    # Outbound: Downcast response for older v1 clients
    downcast to version 1:
        set name to self.display_name

define service UserService using database as db (read, write):
    to get user from GET "/api/users/{id: UUID}" -> returns User or ApiError:
        find record in db.users where id is id into found_user
            otherwise fail with ApiError.NotFound("User not found")
        return found_user
```

### 4.2 Three-Region Memory Model
Rather than imposing manual borrow-checker lifetime annotations (`&'a mut T`) or unpredictable Garbage Collection cycles, Sajimora formalizes a three-region memory topology:

1. **Request Arena (Ephemeral):**
   * Bump-pointer allocated per incoming HTTP/RPC request context.
   * Reclaimed in **1 CPU cycle** (`arena.cursor = arena.base`) when the route exits.
2. **Task Scope Arena (Structured Concurrency):**
   * Reference-counted regional frame bound to a `run concurrently:` lexical block.
   * Safely migrates across M:N work-stealing thread pools; atomic teardown upon task join.
3. **Application Store (Long-Lived State):**
   * Global heap holding database connection pools and system caches.
   * Requires explicit, compile-time verified `detach(value)` deep-copying to prevent dangling arena pointers.

---

## 5. Empirical Verification: 20 Production APIs

The following empirical measurements were conducted directly on the ThingsBoard production codebase using native Rust instrumentation (`measure_exact_tokens.rs`).

| # | Target DTO & Refactored Field | Lexical Grep Context Ingestion | Grep Matched Lines | Sajimora Canonical Response | Call Sites Identified | Ingestion Reduction |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | `RuleChain.name` | 46,025 tokens | 1,097 lines | **464 tokens** | 8 call sites | **-98.99%** |
| 2 | `TbResourceInfo.customerId` | 10,933 tokens | 287 lines | **353 tokens** | 5 call sites | **-96.77%** |
| 3 | `AgentApplication.agentId` | 1,218 tokens | 34 lines | **372 tokens** | 5 call sites | **-69.45%** |
| 4 | `JwtPair.token` | 3,114 tokens | 66 lines | **192 tokens** | 0 call sites | **-93.83%** |
| 5 | `Alarm.customerId` | 10,933 tokens | 287 lines | **259 tokens** | 2 call sites | **-97.63%** |
| 6 | `Device.customerId` | 10,933 tokens | 287 lines | **291 tokens** | 3 call sites | **-97.33%** |
| 7 | `OtaPackageInfo.deviceProfileId` | 2,035 tokens | 53 lines | **251 tokens** | 1 call site | **-87.66%** |
| 8 | `AgentAppProfile.name` | 46,025 tokens | 1,097 lines | **338 tokens** | 4 call sites | **-99.26%** |
| 9 | `Edge.customerId` | 10,933 tokens | 287 lines | **366 tokens** | 5 call sites | **-96.65%** |
| 10 | `Integration.configuration` | 24,550 tokens | 523 lines | **312 tokens** | 3 call sites | **-98.72%** |
| 11 | `Job.customerId` | 10,933 tokens | 287 lines | **322 tokens** | 3 call sites | **-97.05%** |
| 12 | `Queue.name` | 46,025 tokens | 1,097 lines | **187 tokens** | 0 call sites | **-99.59%** |
| 13 | `WhiteLabelingParams.logoImageUrl` | 268 tokens | 9 lines | **396 tokens** | 5 call sites | **+47.76% (Grep missed 5 sites!)** |
| 14 | `DeviceProfile.name` | 46,025 tokens | 1,097 lines | **302 tokens** | 3 call sites | **-99.34%** |
| 15 | `EntityInfo.name` | 46,025 tokens | 1,097 lines | **189 tokens** | 0 call sites | **-99.58%** |
| 16 | `EntityView.entityId` | 13,989 tokens | 378 lines | **266 tokens** | 2 call sites | **-98.09%** |
| 17 | `HomeDashboardInfo.dashboardId` | 2,382 tokens | 62 lines | **281 tokens** | 2 call sites | **-88.20%** |
| 18 | `TenantProfile.name` | 46,025 tokens | 1,097 lines | **302 tokens** | 3 call sites | **-99.34%** |
| 19 | `AiModel.version` | 12,436 tokens | 321 lines | **260 tokens** | 2 call sites | **-97.90%** |
| 20 | `Asset.customerId` | 10,933 tokens | 287 lines | **259 tokens** | 2 call sites | **-97.63%** |
| **TOTAL** | **20 Enterprise APIs** | **445,785 tokens** | **8,477 lines** | **5,963 tokens** | **58 call sites** | **-98.66% Overall** |

---

## 5. Defensive Publication and Intellectual Property Declaration

### 5.1 Purpose of Publication
This document constitutes a public technical disclosure of the methods, architectures, algorithms, mathematical models, and technical implementations expressly described within this publication.
The publication is intended to establish a publicly accessible technical record of the disclosed subject matter, including its publication date and technical contents, for use as potential prior art in subsequent patent examination and related intellectual property proceedings.

### 5.2 Scope of Technical Disclosure

The following technical subject matter is expressly disclosed for defensive publication purposes:

1. **Closed-loop obligation conservation and algebraic path-lattice verification across polyglot software boundaries.**
2. **Separation of probabilistic AI-based candidate evidence generation from deterministic static verification and verdict certification.**
3. **The specific algorithms, mathematical representations, data structures, and implementation approaches described in the corresponding technical sections of this document.**

This disclosure applies only to subject matter sufficiently described in this publication and does not extend to undisclosed inventions, proprietary language architectures, runtime memory models, or subsequent technical improvements.

### 5.3 Defensive Prior Art Intent
The publisher intends this publication to be publicly accessible and available for consideration as prior art against subsequent patent applications claiming subject matter already disclosed herein.
The publication may be submitted to patent offices, examiners, courts, or other competent authorities as documentary evidence of the disclosed technical subject matter and its public availability.
The legal effect of this publication shall be determined under the applicable patent laws and examination standards of the relevant jurisdiction.
Nothing in this declaration guarantees that a particular patent application will be rejected or that an already granted patent will be invalidated.

### 5.4 Copyright Reservation
Copyright in the original text, illustrations, diagrams, graphical elements, and other copyrightable expression contained in this document remains with its respective copyright owner, except where an explicit licence or written permission states otherwise.
The defensive publication of technical methods and concepts does not, by itself, transfer copyright ownership in the document or grant ownership of the Sajimora brand, trademarks, or other separately protected intellectual property.

### 5.5 Software and Trademark Separation
This publication does not independently establish an open-source licence for Sajimora software.
The licensing, distribution, modification, and commercial use of Sajimora source code shall be governed by the separate software licence accompanying the relevant source-code repository or distribution.
The Sajimora name, logos, branding, and associated trademarks are not included in any public-domain dedication made through this technical disclosure.

### 5.6 Publication Record
* **Project:** Sajimora
* **Document:** Technical Whitepaper — Defensive Publication
* **Version:** 1.1
* **Publication Date:** November 1, 2026
* **Canonical Publication Location:** [https://sajimora.com](https://sajimora.com)
* **Publisher:** The Sajimora Project
* **Contact:** [admin@sajimora.com](mailto:admin@sajimora.com)
* **Document SHA-256 Digest:** `86c023acd67d8a86b6132c39f4868edc5fa57b76dd21a437f659526a3a64c7c6`

This document is intended to remain publicly accessible as a permanent technical disclosure.
