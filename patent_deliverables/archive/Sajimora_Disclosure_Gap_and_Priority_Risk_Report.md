# SAJIMORA DISCLOSURE GAP & PRIORITY RISK REPORT

**Document Identifier:** `patent_deliverables/Sajimora_Disclosure_Gap_and_Priority_Risk_Report.md`  
**Governing Statutory Framework:**  
• Indian Patents Act, 1970 (§10, §11, §10(5), §3(k))  
• United States Code, Title 35 (35 U.S.C. §101, §102, §103, §112, §119, §121)  
• Indian Patent Office Computer-Related Inventions (CRI) Guidelines  
• USPTO Manual of Patent Examining Procedure (MPEP §2106, §2163, §2164)  
**Date:** October 29, 2026  
**Auditor:** Patent-Technical-Documentation Engineer & Strategic IP Auditor  

---

## 1. EXECUTIVE SUMMARY

This report identifies the substantive legal risks, disclosure gaps, and priority entitlement vulnerabilities across the comprehensive patent specification for Sajimora. 

The central legal finding is:  
**A provisional patent application establishes priority for a later patent claim if and only if the provisional disclosure satisfies the legal requirements of *Written Description* and *Enablement* for that specific claim on the provisional filing date.**

Merely listing a future feature name, stating a desirable operational outcome (e.g., *"the system traces data flow into JSX to eliminate white screens"*), or reciting a conceptual ambition does **not** legally secure an early priority date against a competitor who independently discloses an enabled mechanism.

---

## 2. LINE-ITEM PRIORITY RISK AUDIT ACROSS TECHNICAL AREAS

### 2.1 Areas with Robust, Defensible Priority (Class A & Implemented Class B)
The following candidate inventions possess working implementation code, concrete data structures, and empirical test or benchmark evidence in the repository. Disclosures covering these areas provide **strong, defensible priority support**:

1. **Persistent Compiler-State Externalization & Decoupled Indexing:**
   * *Enablement Level:* High. Fully detailed relational schema, SQLite PRAGMA configuration, `assertNoCompilerObjects` guard, and reference-severing disposal methods exist in active code.
   * *Priority Robustness:* **Secure.** A subsequent US or Indian non-provisional claim reciting this decoupled architecture can fully rely on the October 2026 priority date.
2. **Hardware-Cooperative CPU Cache-Line Pre-Filtering:**
   * *Enablement Level:* High. The byte-level ASCII token scanning algorithm, Tree-sitter bypass criteria, and Rayon parallel thread pool are fully implemented in `rust/crates/source-index`.
   * *Priority Robustness:* **Secure.** Supported by ThingsBoard reproducible benchmark logs (13,866 files in 3.79s, 44.53 MB RSS).
3. **Cross-Language Nominal-to-Structural Wire Reconciliation:**
   * *Enablement Level:* High. Java AST class traversal, generic type parameter substitution (`Page<T>`), normalization to canonical wire schemas, and test synthesis are fully implemented in `rust/crates/contract-core`.
   * *Priority Robustness:* **Secure.** Supported by `grocery_fullstack_enhanced` benchmark (86 REST endpoints, 54 synthesized property test suites).
4. **Autonomous AST Test Call-Site Self-Healing (`sajimora heal`):**
   * *Enablement Level:* High. Tree-sitter syntax node rewrite rules, default parameter expression injection, token preservation, and `MoveFileExW` / `rename` atomic file replacement primitives are fully implemented in `rust/crates/sajimora-cli/src/heal.rs` (919 lines).
   * *Priority Robustness:* **Secure.** Concrete algorithms and safety abstention rules are fully disclosed.
5. **In-Tree Bounded SMT Interval Solver & Bisimulation Gate:**
   * *Enablement Level:* Moderate-to-High. The finite-domain interval solver (`solver.rs` - 631 lines) and CFG behavioral path comparison gate (`bisim.rs` - 549 lines) exist in Rust with passing unit tests.
   * *Priority Robustness:* **Secure for Bounded Linear Arithmetic.** Claims reciting bounded interval constraint propagation and path-condition negation have solid priority support. Claims reciting general non-linear SMT solving would lack enablement.
6. **Ed25519 Cryptographic Contract Admission Policy:**
   * *Enablement Level:* High. `contract-core/src/admission.rs` (1,140 lines) implements exact Ed25519 signature verification, SPKI public key hex parsing, and environment/expiry validation.
   * *Priority Robustness:* **Secure.**

---

### 2.2 Areas with Material Disclosure Gaps & Vulnerable Priority (Class C)

The following areas represent architectural designs or contemplated embodiments that **lack full operational implementation in the codebase**. While legally permissible to describe as preferred embodiments, they carry **material priority risks**:

#### Risk Area 1: Frontend Component AST & DOM Reachability (Layer 3)
* **The Disclosure in Earlier Drafts:** Stated that the system traverses React JSX/TSX and Angular templates, traces data flow from API responses into Redux/Zustand state stores, and detects unhandled nullability dereferences on conditional DOM elements.
* **The Reality in Code:** Route scanners identify JSX syntax and test suites check props additions, but **no interprocedural taint/data-flow propagation engine connecting API DTOs through Redux selectors down to DOM rendering conditions exists in the codebase**.
* **Priority Vulnerability:** Under 35 U.S.C. §112(a) and Indian Section 10(4), if a competitor in early 2027 files an application disclosing a specific interprocedural taint graph algorithm for JSX state dereferencing, Sajimora cannot claim priority over them based on a high-level two-paragraph description.
* **Rectification Required in Provisional:** Present Layer 3 explicitly as a *contemplated architectural embodiment*. Disclose the concrete proposed data structures (e.g., component state binding graph, nullability propagation rules) rather than merely stating the desired outcome.

#### Risk Area 2: Closed-Loop OpenTelemetry Solver Calibration (Layer 4)
* **The Disclosure in Earlier Drafts:** Stated that OpenTelemetry traces constrain symbolic variable interval bounds of the SMT solver to empirical parameter distributions observed in live production.
* **The Reality in Code:** The OpenTelemetry span reducer (`rust/crates/telemetry-core/src/otel.rs`) is implemented and extracts route observation counts. However, **the dynamic constraint bridge feeding these counts into `verifier/src/solver.rs` does not exist**.
* **Priority Vulnerability:** A patent examiner will reject claims reciting dynamic SMT bound calibration if the provisional does not explain *how* trace histograms map mathematically to interval constraints $[L, U]$.
* **Rectification Required in Provisional:** Honestly disclose that the span reducer is implemented, and specify the mathematical transformation formula used to map percentile distributions to symbolic solver intervals as a proposed algorithm.

#### Risk Area 3: Live Kubernetes Admission Controller Webhook
* **The Reality in Code:** The cryptographic verification library (`admission.rs`) is production-ready. The actual running Kubernetes admission webhook daemon intercepting Kubernetes API server `AdmissionReview` requests is a deployment architecture.
* **Priority Vulnerability:** Low, provided claims focus on *cryptographic artifact admission enforcement* rather than claiming a generic Kubernetes cluster controller as the primary invention.
* **Rectification Required in Provisional:** Frame the invention around the *cryptographic verification of semantic contract artifacts*, and cite the Kubernetes admission webhook as one illustrative container orchestration deployment target.

#### Risk Area 4: Cross-Repository Companion PRs (CrossSync™)
* **The Reality in Code:** `sajimora heal` performs local AST rewriting. The distributed multi-repo orchestrator managing remote Git branches and PR approval workflows is an architectural design.
* **Priority Vulnerability:** Moderate if claimed as an automated multi-repo service.
* **Rectification Required in Provisional:** Disclose CrossSync as an integrated multi-repo workflow embodiment driven by the underlying AST healing and contract verification engines.

---

## 3. UNITY OF INVENTION & DIVISIONAL STRATEGY (SECTION 10(5) / 35 U.S.C. §121)

Under Section 10(5) of the Indian Patents Act and 35 U.S.C. §121 (US Restriction Practice), a patent application must relate to a **single invention or to a group of inventions linked so as to form a single general inventive concept**.

### Analysis of Sajimora Subsystems:
Sajimora comprises several highly novel subsystems. During substantive examination, patent offices (especially USPTO) are likely to issue a **Restriction Requirement**, finding that the application contains multiple distinct inventions:

```mermaid
graph TD
    ROOT["Sajimora Unified Platform Specification"] --> G1["Group I: Core Memory & Persistence Architecture<br/>(Decoupled compiler externalization, SQLite WAL, warm indexed queries)"]
    ROOT --> G2["Group II: Hardware-Cooperative Pre-Filtering<br/>(Cache-line byte-level ASCII token scanning & parallel Rayon parser)"]
    ROOT --> G3["Group III: Cross-Language Semantic Reconciliation<br/>(Java nominal DTOs ⟷ TypeScript structural wire contracts & test synthesis)"]
    ROOT --> G4["Group IV: Behavioral Equivalence & Symbolic Verification<br/>(In-tree SMT interval solver, path condition negation, bisimulation gate)"]
    ROOT --> G5["Group V: Autonomous AST Test Call-Site Self-Healing<br/>(Tree-sitter non-destructive rewriting & atomic file replacement)"]
```

### Strategic Advantage of a Comprehensive Provisional:
* **Filing Option A (Comprehensive) is NOT a defect; it is standard patent thicket strategy!**
* By disclosing all five groups in one comprehensive provisional application, you lock in the **October 2026 priority date for the entire portfolio** under a single statutory fee (₹1,600 in India, $60 in US).
* When filing the Complete Specification / US Utility Applications, you can file an omnibus parent application. If the USPTO issues a Restriction Requirement, you elect Group I and spin off Groups II, III, IV, and V into **Divisional Applications** (Indian Section 16) or **US Divisionals / Continuations** (35 U.S.C. §120/121).
* **Crucial Rule:** Every divisional application legally inherits the original **October 28, 2026 priority date**, provided the subject matter was adequately enabled in the provisional!

---

## 4. SECTION 3(k) & 35 U.S.C. §101 STATUTORY ELIGIBILITY

### Indian Section 3(k) Assessment:
* *Risk:* The Indian Patent Office routinely issues Section 3(k) objections against software tools citing "computer programme per se or algorithms".
* *Mitigation in Revision:* The revised specification anchors every claim around **tangible technical effects that improve computer hardware operation**:
  1. Preventing fatal virtual-machine heap exhaustion (>4 GB down to <130 MB RSS).
  2. Bypassing CPU cache misses via L1/L2/L3 cache-line token pre-filtering.
  3. Ensuring non-corruptible physical storage writes via OS atomic filesystem replacement primitives (`MoveFileExW` / `MOVEFILE_REPLACE_EXISTING`).
  4. Bounded time budgets preventing thread starvation and deterministic CPU jitter.
* *Precedents:* Aligns directly with Delhi High Court CRI rulings (*Ferid Allani v. Union of India*, *Microsoft Technology Licensing v. Assistant Controller of Patents (2023)*).

### US 35 U.S.C. §101 / Alice Assessment:
* *Precedent:* Under *Enfish, LLC v. Microsoft Corp.* and *Berkheimer v. HP Inc.*, software that improves computer efficiency, caching, and memory management is patent-eligible subject matter under Step 2A (Prong Two).
* *Status:* Sajimora's concrete data structures (relational contract indices, Tree-sitter byte-level pre-filtering, and interval solver propagation) represent an improvement to the functioning of the computer system itself, solidly clearing the *Alice* hurdle.

---

## 5. PRIOR-ART CLEARANCE RECOMMENDATIONS

Before prosecuting the Complete Specification or US Non-Provisional applications, formal prior-art clearance searches should focus on:

1. **Incremental Compilation & Caching:**
   * Microsoft Roslyn (US 9,218,168 B2) — Distinguish in-memory syntax subtrees from persistent externalization with AST severing.
   * Rust-Analyzer Salsa — Distinguish in-memory query memoization from disk-backed relational contract point queries.
2. **Static Analysis Databases:**
   * GitHub / Semmle CodeQL (US 8,429,598 B2) — Distinguish massive multi-gigabyte AST relational databases for taint analysis from lightweight (<50 MB RSS) interface-only contract persistence.
3. **Symbolic Execution:**
   * Microsoft Pex / IntelliTest (US 7,844,955 B2) — Distinguish heavyweight dynamic symbolic execution using external Z3 solvers from in-tree bounded linear interval propagation with fail-closed timeout semantics.
4. **Automated Program Repair:**
   * Meta / Facebook Getafix / SapFix — Distinguish machine-learning-based patch synthesis from deterministic Tree-sitter AST call-site parameter injection with atomic file replacement.
