# SAJIMORA INTELLECTUAL PROPERTY & INDIAN PROVISIONAL PATENT AUDIT MEMORANDUM

**Document Reference:** `patent_deliverables/Sajimora_Patent_Audit_Memorandum_Final.md`  
**Governing Statutory Framework:** The Patents Act, 1970; The Patents Rules, 2003; CGPDTM Guidelines for Examination of Computer Related Inventions (CRI, 2017 & 2025 Practice Directions)  
**Nature of Document:** Technical disclosure and patent-eligibility audit prepared for review by the Applicant and Registered Patent Agent (Not a formal legal opinion or attorney-client communication)  
**Applicant & Inventor:** Budda Jagadeesh (Nationality: Indian)  
**Registered Residential Address:** D.No. 5-17, 6th Ward, Nanduru, Ponnur (VTC), Guntur District, Andhra Pradesh - 522315, India  
**Official Contact:** Email: jagadeeshbudda@outlook.com | Mobile: +91 9032527546  
**Proposed Title:** System and Method for Memory-Bounded Cross-Revision and Cross-Language Semantic Verification, Symbolic Behavioral Solving, and Autonomous AST Self-Healing  
**Core Operating Principle:** *LLM Proposes. Sajimora Verifies.*  
**Date of Audit:** October 28, 2026  

---

## 1. EXECUTIVE SUMMARY & AUDIT PURPOSE

This audit memorandum provides a rigorous, evidence-grounded review of the provisional patent specification for the Sajimora Architecture 5 verification system. The system addresses memory retention overhead, compiler reconstruction costs, and silent drops during cross-revision and cross-language semantic verification.

The primary objective of this document is to evaluate:
1. Technical completeness, consistency, and alignment with the actual implementation;
2. Statutory patent-eligibility under Section 3(k) of the Indian Patents Act, 1970;
3. Distinction between the core inventive concept, supporting embodiments, and conventional software techniques; and
4. Procedural readiness for filing an Indian Provisional Patent Application.

---

## 2. TECHNICAL DISCLOSURE GAP AUDIT (23 CORE AREAS)

Each technical area has been audited against the codebase and classified according to standard disclosure criteria:
- **DISCLOSURE GAP:** Missing implementation details necessary for enablement.
- **EVIDENCE GAP:** Unsubstantiated claims requiring empirical validation.
- **PATENTABILITY RISK:** Vulnerability regarding novelty, inventive step, or statutory eligibility.
- **FORMALITY GAP:** Missing statutory filing particulars.
- **IMPLEMENTATION MISMATCH:** Discrepancy between the description and actual code.

| Area | Audit Finding & Classification | Codebase Evidence & Rectification in Final Draft |
|---|---|---|
| **1. Title & Technical Field** | `PATENTABILITY RISK` (Mitigated) | The title has been anchored firmly to the central inventive mechanism: *"System and Method for Memory-Bounded Cross-Revision and Cross-Language Semantic Verification via Persistent Compiler-State Externalization"*, avoiding diffuse classification. |
| **2. Background & Technical Problem** | `EVIDENCE GAP` (Substantiated) | Verified against benchmark logs (`phase5-patent-evidence.json`): Conventional dual-compiler reconstruction crashed due to V8 garbage collection heap exhaustion after 234,458 ms. |
| **3. Limitations of Prior Art** | `PATENTABILITY RISK` (Mitigated) | Contrasted against persistent compiler daemons (such as Roslyn, Bazel worker daemons) that maintain mutable ASTs in heap memory, causing OOM bloat under multi-revision batch workloads. |
| **4. Summary of Invention** | `PATENTABILITY RISK (Unity)` (Mitigated) | Subordinated cross-language reconciliation, property test synthesis, and witness replay as dependent technical embodiments of the core memory-bounded externalization architecture, preempting Section 10(5) lack-of-unity objections. |
| **5. Persistent Database Storage** | `DISCLOSURE GAP` (Resolved) | Fully disclosed the embedded SQLite configuration from `rust/crates/source-index/schema-v1.sql`: `PRAGMA journal_mode = WAL;`, `temp_store = FILE;`, `cache_size = -32768;`, and `mmap_size = 0;` (disabling memory mapping to bound RSS). |
| **6. Operational Data Flow** | `DISCLOSURE GAP` (Resolved) | Documented data dependencies between `ResolutionFact`, `CrossVersionIdentity`, and `VerificationObligation` in Section 10 and 11. |
| **7. Compiler-State Release** | `DISCLOSURE GAP` (Resolved) | Clarified that native Tree-sitter parser buffers and application-held AST node pointers are unlinked at the extraction boundary, allowing subsequent runtime garbage collection and OS paging to reclaim memory. |
| **8. Revision-Keyed Contracts** | `DISCLOSURE GAP` (Resolved) | Specified SHA-256 canonical hashing over normalized wire schemas (`SAJIMORA_CONTRACT_ARTIFACT_V2`). Cryptographic digests are qualified as structural integrity checks, not proofs of semantic equivalence. |
| **9. Obligation Conservation** | `PATENTABILITY RISK` (Mitigated) | Framed the conservation equation [Accounted == Discovered] as an internal computational state gate in `ConservationGate.ts` that detects and aborts on dropped consumer references, rather than an abstract mathematical algorithm. |
| **10. Cross-Language Reconciliation** | `DISCLOSURE GAP` (Resolved) | Disclosed bounded superclass traversal (depth <= 8), cycle detection (`visited.insert(fqcn)`), and Spring Data `Page<T>` record canonicalization from `java_routes.rs`. |
| **11. Test Synthesis & Abstention** | `IMPLEMENTATION MISMATCH` (Corrected) | Replaced claims of universal test synthesis with actual fail-closed abstention in `synthesis.rs`: if a payload contains `WireType::Unknown`, the engine emits an explicit `// ABSTAIN:` comment rather than fabricating ungrounded mock schemas. |
| **12. Witness Replay Verification** | `DISCLOSURE GAP` (Resolved) | Disclosed that `AcceptedEvidence.ts` utilizes process-local `WeakMap` storage and `v8.serialize` fingerprinting (preserving `-0`, `NaN`, and `undefined`) to independently validate counterexamples without executing arbitrary repository code. |
| **13. Failure Handling & Taxonomy** | `DISCLOSURE GAP` (Resolved) | Documented explicit taxonomy codes (`DYNAMIC_PROPERTY_INDEX`) and `ConservationAbortError` triggers. |
| **14. Experimental Observations** | `EVIDENCE GAP` (Substantiated) | Condition-qualified benchmark findings: In Benchmark B (911 queries), 2,673 obligations were accounted for with zero silent drops. The exact match rate against ground truth was 61.5% (560 queries). The remaining 351 queries did not match expected ground truth, with 334 demoted to UNKNOWN; raw benchmark evidence records these strictly as non-matching evaluations rather than confirmed correct outcomes. |
| **15. Illustrative Concepts** | `PATENTABILITY RISK` (Mitigated) | Added generalized language-neutral concepts (nominal backend vs. structural frontend) to prevent competitors from evading claims via Go, Rust, or Python. |
| **16. Applicant & Formality Particulars** | `FORMALITY GAP` (Resolved) | Applicant and Inventor verified against official Aadhaar credential: Budda Jagadeesh, S/O Lakshmaiah, D.No. 5-17, 6th Ward, Nanduru, Ponnur, Guntur, AP - 522315; Email: jagadeeshbudda@outlook.com; Mobile: +91 9032527546. |
| **17. Tier 1 Bounded SMT Solver** | `DISCLOSURE GAP` (Resolved) | Fully disclosed interval constraint propagation, float zero equality, and fail-closed wall-clock budget (default 50ms) with deterministic `BTreeMap` replay in `rust/crates/verifier/src/solver.rs`. |
| **18. Autonomous AST Self-Healing** | `DISCLOSURE GAP` (Resolved) | Fully disclosed comment/whitespace-preserving Tree-sitter call-site argument injection with OS-level atomic file replacement (`MoveFileExW`) and idempotency in `rust/crates/sajimora-cli/src/heal.rs`. |
| **19. Differential Bisimulation** | `DISCLOSURE GAP` (Resolved) | Disclosed path condition negation, counterexample generation, and SHA-256 Incompatibility Witness emission along CFG paths in `rust/crates/verifier/src/bisim.rs`. |
| **20. Client Component AST Binding** | `DISCLOSURE GAP` (Resolved) | Disclosed data-flow tracing from API responses into JSX/Angular templates and Redux/NgRx stores to statically eliminate runtime `TypeError: Cannot read properties of undefined` crashes (Layer 3). |
| **21. Telemetry Ingestion & Grounding** | `DISCLOSURE GAP` (Resolved) | Disclosed OpenTelemetry trace span and JaCoCo coverage ingestion in `telemetry-core/src/otel.rs` to constrain SMT solver interval bounds to empirical production parameter distributions (Layer 4). |
| **22. CrossSync™ Companion PRs** | `PATENTABILITY RISK` (Mitigated) | Framed multi-repo synchronization as an automated, non-destructive draft companion pull request engine with an explicit `Zero Silent Modification` guarantee requiring authorized human approval. |
| **23. Kubernetes Admission Webhook** | `DISCLOSURE GAP` (Resolved) | Disclosed container orchestration admission controller webhook verifying cryptographic Ed25519 contract signatures to abort rolling pod deployments upon client contract violations. |

---

## 3. STATUTORY ELIGIBILITY & SECTION 3(k) ANALYSIS

### 3.1 The Legal Test under Section 3(k) of The Patents Act, 1970
Section 3(k) excludes:
> *"a mathematical or business method or a computer programme per se or algorithms"*

Under the **2017 CRI Guidelines** and the **2025 CRI Examination Practice Directions**, the requirement to demonstrate "novel hardware" is no longer the governing standard. Instead, the examination focuses on whether:
1. The claimed method or system produces a **Technical Effect**;
2. The invention provides a **Technical Solution to a Technical Problem**; and
3. The invention enhances the internal functioning of a computer or solves a technical failure in data processing.

*(Important Legal Qualification: The presence of a technical effect or adherence to CRI guidelines provides the legal framework for rebutting Section 3(k) objections, but does not guarantee patent eligibility or grant. Patentability remains subject to substantive examination by the Indian Patent Office, novelty over prior art, and inventive step determinations).*

### 3.2 Binding Judicial Authorities (Delhi High Court)

1. ***Ferid Allani v. Union of India & Ors. (2019) 78 PTC 358 (Del):***
   The Delhi High Court established that the statutory exclusion applies strictly to computer programmes *per se* (in the abstract). Where an invention provides a technical contribution or technical effect, patent protection cannot be denied under Section 3(k).

2. ***Microsoft Technology Licensing, LLC v. Assistant Controller of Patents (2023) SCC OnLine Del 2772:***
   The High Court confirmed that techniques improving internal data handling, processing speed, or computer memory management satisfy the requirement of technical character.

3. ***Raytheon Company v. Controller of Patents (2023):***
   The Court reinforced that computer-implemented methods tied to tangible engineering systems that produce measurable performance advancements are eligible subject matter.

### 3.3 Concrete Technical Problem vs. Technical Solution Mapping

| Dimension | Conventional Static Analysis | Sajimora Disclosed Invention | Statutory Relevance under Section 3(k) |
|---|---|---|---|
| **Technical Problem** | V8 / JVM garbage collection heap exhaustion and fatal Out-Of-Memory (OOM) aborts during multi-revision analysis. | Memory retention is bounded by unlinking compiler ASTs and externalizing state. | Solves an internal machine resource failure (physical RAM/heap collapse). |
| **Technical Mechanism** | Retains in-memory ASTs, type-checkers, and cyclic object graphs across queries. | Decouples compiler extraction from query evaluation via an indexed SQLite store (`mmap_size=0`, `cache_size=-32768`). | Concrete architectural data-flow and memory-allocation transformation. |
| **Demonstrated Technical Effect** | Crashed after 234,458 ms due to heap exhaustion (Benchmark A). | Warm queries executed in 5.02 - 15.38 ms; RSS was observed between 126.9 - 128.1 MB across queries in the Zod benchmark (under enforced SQLite cache limits); 3.15x speedup. | Measurable technical advancement in processing efficiency and memory management. |
| **Operational Safety** | Silent dropping of unmodeled generic types or dynamic boundaries. | Fail-closed `ConservationGate` halts on unaccounted obligations; witness replay in `WeakMap`. | Operational safety and data integrity enforcement. |

---

## 4. PRIOR-ART COMPARISON MATRIX

| Prior Art / System | Disclosed Technology | Key Similarities | Critical Technical Distinctions in Sajimora |
|---|---|---|---|
| **Microsoft Roslyn Incremental Compiler** (US 9,218,168 B2) | Incremental syntax trees; re-uses unchanged subtrees in memory across edits. | Analyzes source code across modifications. | Roslyn maintains ASTs in managed memory, causing memory bloat during multi-revision analysis. Sajimora externalizes query-sufficient contracts to an indexed database and severs in-memory AST pointers. |
| **Salsa Incremental Framework (Rust Analyzer)** | Demand-driven memoized query engine based on Adapton algorithm. | Computes and caches dependency facts across revisions. | Caches intermediate values in volatile RAM. Lacks closed-loop obligation conservation, cross-language contract synthesis, and witness replay. |
| **Bazel / Buck Persistent Worker Daemons** | Persistent worker daemons holding compiler instances in warm RAM to bypass boot latency. | Retains warm execution context across builds. | Bazel workers retain mutable compiler heap state (the primary cause of OOM crashes). Sajimora releases compiler state and evaluates downstream queries via persistent relational artifacts. |
| **Facebook Infer / Bi-abduction** (US 10,248,401 B2) | Compositional program analysis computing pre/post conditions via separation logic. | Extracts semantic contracts from source code. | Targets intra-language bugs (null dereferences) within a single revision. Lacks multi-revision obligation conservation and backend-to-frontend cross-language DTO reconciliation. |
| **Pact / OpenAPI Contract Testing** | Consumer-Driven Contract testing using JSON schemas and mock HTTP interactions. | Validates compatibility between service providers and consumers. | Requires engineers to manually author mock DSLs or execute live HTTP requests. Sajimora statically and deterministically extracts contracts directly from compiler ASTs with zero test fabrication. |

---

## 5. STATUTORY FORMALITIES AND FILING READINESS CHECKLIST

The following table reflects the current procedural status of the application components under the Patents Act, 1970 and Patents Rules, 2003:

| Statutory Document | Regulatory Authority | Current Status | Statutory Timing & Filing Action Required |
|---|---|---|---|
| **Form 1 (Application for Grant)** | Section 7, Rule 8 | **READY FOR EXECUTION** | Mandatory at initial filing. Applicant and Inventor particulars (Budda Jagadeesh, D.No. 5-17, 6th Ward, Nanduru, Ponnur, Guntur, AP - 522315; Email: jagadeeshbudda@outlook.com; Mobile: +91 9032527546) fully verified and populated. |
| **Form 2 (Provisional Specification)** | Section 9, Section 10, Rule 13 | **TECHNICAL DRAFT COMPLETED — READINESS SUBJECT TO APPLICANT SIGNATURE & AGENT REVIEW** | Mandatory at initial filing. Specification text, applicant details, and illustrative concepts prepared in `Sajimora_Form_2_Provisional_Specification_Final_Draft.pdf` and `.docx`. |
| **Form 3 (Statement & Undertaking)** | Section 8, Rule 12 | **Mandatory / Post-Filing Option** | Mandatory undertaking regarding foreign patent filings. Can be filed concurrently with Form 1 or within six months from the date of application. Statutory fee: ₹0. |
| **Form 5 (Declaration of Inventorship)** | Rule 13(6) | **READY FOR EXECUTION / Deferred Option** | Declares Budda Jagadeesh as true and first inventor. May be filed with the Provisional Specification or deferred until filing the Complete Specification. Statutory fee: ₹0. |
| **Form 26 (Power of Attorney)** | Rule 135 | **Conditional** | Required only if an Indian Registered Patent Agent is authorized to file on behalf of the applicant. Stamped under State Stamp Act; no separate IPO fee. |
| **Statutory Fees (First Schedule)** | Patent Rules (First Schedule, Entry 1) | **Fee Determination Ready** | For Natural Person e-filing (Budda Jagadeesh): **₹1,600** for specification up to 30 pages/sheets (plus ₹160 per additional page exceeding 30). For physical filing: ₹1,750. (Large entity e-filing fee: ₹8,000 up to 30 pages plus ₹800 per additional page). Claims fee not applicable for provisional specification. |
| **12-Month Complete Specification Deadline** | Section 9(1) | **Statutory Clock Initiates upon Filing** | The Complete Specification must be filed strictly within 12 months from the provisional filing date. This deadline is non-extendable by law. |

---

## 6. PRIORITIZED RECOMMENDATIONS FOR THE APPLICANT

### Phase 1: Actions Required Before Submitting to the Patent Office
1. **Preserve Absolute Novelty:** Maintain strict confidentiality. Do not make the repository, npm packages, or documentation public until Form 1 and Form 2 are officially acknowledged by the IPO portal.
2. **Review Final Specification:** Review `Sajimora_Form_2_Provisional_Specification_Final_Draft.pdf` and sign Form 1 and Form 2.
3. **Appoint a Registered Patent Agent (or Self-File):** An Indian Registered Patent Agent can submit via the e-filing portal (or the applicant can file directly using digital signature / Aadhaar e-Sign on `ipindia.gov.in`).

### Phase 2: Actions Required During the 12-Month Provisional Window
1. **Formal Patent Drawings (Rule 15):** Prepare professional black-and-white line drawings with numbered reference numerals (e.g., 100, 102, 104) to replace the informal architectural diagrams.
2. **Official Prior-Art Clearance Search:** Conduct a comprehensive search on the Indian InPASS database, USPTO, and Espacenet.
3. **Draft Complete Specification Claims:** Expand the illustrative inventive concepts into formal independent and dependent claims prior to the 12-month statutory deadline.
