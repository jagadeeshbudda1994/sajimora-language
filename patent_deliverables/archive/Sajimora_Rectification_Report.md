# SAJIMORA PATENT SPECIFICATION & AUDIT MEMORANDUM RECTIFICATION REPORT

**Document Reference:** `patent_deliverables/Sajimora_Rectification_Report.md`  
**Governing Statutory Framework:** The Patents Act, 1970; The Patents Rules, 2003; Indian Patent Office CRI Guidelines (2017 & 2025)  
**Applicant:** Budda Jagadeesh  
**Audit & Rectification Date:** October 20, 2026  
**Subject Files Rectified:**
1. `Sajimora_Form_2_Provisional_Specification_Final_Draft.pdf` (and editable `.docx`)
2. `Sajimora_Patent_Audit_Memorandum_Final.pdf`

---

## 1. PURPOSE OF THIS RECTIFICATION REPORT

This report provides an itemized changelog and justification record for all corrections, refinements, and evidentiary alignments performed across the Sajimora Architecture 5 patent deliverables. Each modification was executed to ensure technical precision, internal consistency, alignment with the verified codebase, and strict adherence to Indian patent law requirements.

---

## 2. ITEMIZED SUBSTANTIVE CORRECTIONS & CHANGELOG

### 2.1 Applicant & Legal Formality Particulars
- **Previous State:** The Form 2 document contained generic placeholders: `[APPLICANT LEGAL ENTITY / FOUNDER NAME — PENDING INVENTOR CONFIRMATION]` and residential address placeholders.
- **Rectification:**
  - Verified and inserted applicant full legal name: **`Budda Jagadeesh`**.
  - Father's name: **`Lakshmaiah Budda`**.
  - Verified and inserted official residential address from Aadhaar credential: **`D.No. 5-17, 6th Ward, Nanduru, Ponnur (VTC), Guntur District, Andhra Pradesh - 522315, India`**.
  - Verified official contact particulars: **`Email: jagadeeshbudda@outlook.com`** | **`Mobile: +91 9032527546`**.
  - Verified Applicant Category: **Natural Person** (Eligible for baseline individual statutory filing fee of ₹1,600).
  - Confirmed Budda Jagadeesh as Sole True and First Inventor.
  - Removed all fabricated corporate entity names, co-applicants, co-inventors, and fictitious patent agent details.
  - Corrected the execution section: Removed raw HTML formatting artifacts (such as `<br><br>`), eliminated fabricated signatures, and structured a clean execution block for applicant or agent execution upon filing.

### 2.2 Memory Management: RSS vs. JavaScript Managed Heap
- **Previous State:** Earlier descriptions loosely interchanged "heap exhaustion" and "resident set size", implying that the application directly frees physical OS memory.
- **Rectification:**
  - Introduced an explicit technical subsection (**Section 10.2: Memory Management: Unlinking vs. Physical Reclamation**).
  - Clarified that in managed execution engines (Node.js/V8 or JVM), the application unlinks object references (severing AST node pointers, clearing parser context handles), rendering the objects unreachable.
  - Documented that native C++ parser buffers (Tree-sitter native handles) are freed upon completing extraction.
  - Documented that disabling SQLite memory-mapped I/O (`mmap_size = 0`) and strictly capping the cache (`cache_size = -32768`) prevents the OS page cache from bloating the process Resident Set Size (RSS).
  - Clarified that physical memory reclamation occurs via the engine's garbage collection cycles and OS page deallocation once references are unlinked.

### 2.3 Condition-Qualifying Memory Bounds & Workload Limits
- **Previous State:** The text used absolute phrasing: *"strictly bounded at 126.9 MB to 128.0 MB RSS"*, which could be misinterpreted as a process-wide, kernel-enforced universal ceiling.
- **Rectification:**
  - Removed all unqualified universal bounds claims.
  - Condition-qualified memory statements across the entire specification: Explicitly documented that the observed 126.9 MB – 128.1 MB RSS is an empirical workload observation measured under the tested Zod multi-revision benchmark workload.
  - Clarified that this stability results from unlinking managed AST references and constraining SQLite cache (`cache_size = -32768`, `mmap_size = 0`), rather than a kernel/cgroup-enforced process-wide physical RSS ceiling.

### 2.4 Cryptographic Hashes: Data Integrity vs. Semantic Correctness
- **Previous State:** Earlier text ambiguously suggested that SHA-256 digests proved semantic backward compatibility.
- **Rectification:**
  - Clarified in Section 10.3 that SHA-256 cryptographic digests in this architecture serve as **structural integrity and tamper-detection seals** over serialized contract envelopes (`SAJIMORA_CONTRACT_ARTIFACT_V2`) and repository snapshot bindings.
  - Explicitly stated that cryptographic hashes guarantee data integrity and provenance, but do not by themselves constitute a mathematical proof of runtime semantic equivalence.

### 2.5 Fail-Closed Test Synthesis & Honest Abstention
- **Previous State:** Draft implied that property tests could be generated for all arbitrary endpoints.
- **Rectification:**
  - Audited `rust/crates/contract-core/src/synthesis.rs` and aligned the disclosure with reality: If an endpoint response body contains an unresolved `WireType::Unknown`, the synthesis engine strictly enforces **fail-closed abstention** by emitting an explicit comment (`// ABSTAIN: Endpoint contains unresolved WireType::Unknown`) and refuses to fabricate artificial mock schemas.

### 2.6 Evidentiary Reconciliation of Benchmark B (911 Queries)
- **Previous State:** Previous marketing/draft text highlighted "100% Mathematical Conservation" in a way that could be confused with a 100% test pass rate across the 911 queries, or loosely labeled non-matching queries as correct abstentions without ground-truth alignment.
- **Rectification:**
  - Reconciled directly against raw evidence (`patent_deliverables/evidence/phase6-production-evidence.json`):
    - **Total Queries Evaluated:** 911.
    - **Obligation Accounting Conservation:** 100% (2,673 obligations generated, 2,673 accounted for; 0 silent drops).
    - **Exact Matches Against Ground Truth:** 560 out of 911 (61.5%).
    - **Non-Exact Matches Against Ground Truth:** 351 out of 911 (38.5%).
    - **Actual Terminal Verdict Distribution:** 422 `VIOLATED`, 359 `UNKNOWN`, 130 `NOT_APPLICABLE`, 0 `PRESERVED` (0 runtime exceptions).
    - **Ground Truth Expected Distribution:** 459 `VIOLATED`, 25 `UNKNOWN`, 130 `NOT_APPLICABLE`, 297 `PRESERVED`.
  - **No Conflation:** The 351 non-matches are explicitly designated as non-exact matches rather than assumed correct abstentions or correct failures. The 359 UNKNOWN verdicts reflect fail-closed abstentions where static type evidence was insufficient, rather than claiming semantic equivalence.

### 2.7 Repair of Mathematical Layout, Tables, and PDF Rendering Artifacts
- **Previous State:** In the Audit Memorandum PDF, Table 1 split across pages caused ReportLab layout crashes due to unescaped pipe symbols in column text. Raw LaTeX delimiters (`$$...$$`, `$...$`) were leaking as raw text into both PDFs.
- **Rectification:**
  - Replaced all raw LaTeX blocks with clean Unicode math and monospace expressions.
  - Fixed markdown table delimiters in row 9 of the memo (`[Accounted == Discovered]`), enabling clean multi-page flow with `repeatRows=1` and explicit column widths.
  - Performed page-by-page visual and text-extraction verification across all 9 pages of the Form 2 PDF and all 5 pages of the Audit Memorandum PDF to confirm zero clipping, zero unrendered tags, and zero layout overflow.

### 2.8 Statutory Section 3(k) Qualification & Disclaimers
- **Previous State:** Occasional wording could imply that framing the invention around memory efficiency automatically guarantees patent eligibility or grant in India.
- **Rectification:**
  - Preserved strict statutory realism across both documents.
  - Explicitly highlighted that while the application establishes concrete technical effects (solving memory exhaustion via compiler decoupling, bounded SQLite caching, and deterministic multi-language contract mapping), Section 3(k) objections remain a significant statutory consideration during examination before the Indian Patent Office.
  - Stated unambiguously that no guarantee of novelty, inventive step, or patent grant is made or implied.

### 2.7 Subordination of Features for Unity of Invention (Section 10(5))
- **Previous State:** Early versions listed six co-equal systems, creating severe exposure to a Section 10(5) objection for lack of unity of invention.
- **Rectification:**
  - Re-anchored the specification around a single central inventive concept: **Decoupling compiler execution from downstream semantic compatibility verification through persistent, query-sufficient semantic-contract externalization**.
  - Subordinated cross-language DTO extraction, dual test synthesis, witness replay, and obligation conservation as dependent technical embodiments supporting this central memory-bounded architecture.

### 2.8 Audit Memorandum Status & Inconsistency Correction
- **Previous State:** In `Sajimora_Patent_Audit_and_Counsel_Memorandum.pdf`, the Form 2 specification was marked as "READY", which directly contradicted the unresolved applicant and signature placeholders. The header also erroneously used "ATTORNEY WORK PRODUCT".
- **Rectification:**
  - Corrected Form 2 status to:  
    `TECHNICAL DRAFT REVIEWED — FINAL FILING READINESS SUBJECT TO COMPLETION OF PARTICULARS, EVIDENCE VERIFICATION, AND FORMALITY CHECKS.`
  - Removed "ATTORNEY WORK PRODUCT" and any text implying a lawyer-client relationship. Clearly designated the memorandum as a *technical disclosure and patent-eligibility audit prepared for applicant and agent review*.
  - Removed all inaccessible local system paths (such as `file:///e:/...`).
  - Corrected statutory descriptions: Clarified that Form 3 (Section 8 undertaking) may be filed within 6 months, Form 5 (Declaration of Inventorship) may be deferred to the Complete Specification under Rule 13(6), and Form 26 is only needed if appointing an agent.

---

## 3. SUMMARY OF VERIFIED EVIDENCE ARTIFACTS

Every metric and technical capability in the rectified documents is directly grounded in verified codebase artifacts:

| Technical Feature | Grounding File / Codebase Artifact |
|---|---|
| Persistent Storage Schema | `rust/crates/source-index/schema-v1.sql` |
| Memory Management PRAGMAs | `rust/crates/source-index/src/lib.rs` (`WAL`, `cache_size=-32768`, `mmap=0`) |
| Obligation Conservation Gate | `packages/core/src/sajimora/verification/ConservationGate.ts` |
| Witness Replay in WeakMap | `packages/core/src/sajimora/verification/AcceptedEvidence.ts` |
| Java AST & DTO Normalization | `rust/crates/source-index/src/java_routes.rs` (Depth $\le 8$, cycle detection) |
| Test Synthesis Abstention | `rust/crates/contract-core/src/synthesis.rs` (`// ABSTAIN:`) |
| Benchmark A (Zod OOM vs 128 MB) | `patent_deliverables/evidence/phase5-patent-evidence.json` |
| Benchmark B (911 queries, 2673 obligations) | `patent_deliverables/evidence/phase6-production-evidence.json` |
| Benchmark C (86 REST endpoints, 54 tests) | `grocery_fullstack_enhanced` codebase and test execution logs |

---

## 4. CONCLUSION

With these substantive rectifications, the provisional specification and accompanying audit memorandum provide a technically accurate, legally defensible, and evidence-grounded package for final review by Budda Jagadeesh and an Indian Registered Patent Agent.
