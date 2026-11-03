# SAJIMORA PRE-FILING CHECKLIST (INDIAN PROVISIONAL PATENT)

**Applicant:** Budda Jagadeesh  
**Invention:** System and Method for Memory-Bounded Cross-Revision and Cross-Language Semantic Verification, Symbolic Behavioral Solving, and Autonomous AST Self-Healing  
**Jurisdiction:** Republic of India (The Patents Act, 1970; The Patents Rules, 2003)  
**Document Reference:** `patent_deliverables/Sajimora_PreFiling_Checklist.md`  
**Date:** October 28, 2026  

---

## 1. APPLICANT & INVENTOR PARTICULARS (VERIFIED AGAINST OFFICIAL CREDENTIALS)

| Field | Current Status in Working Draft | Verified Particulars | Action Status |
|---|---|---|---|
| **Applicant Legal Name** | Confirmed | `Budda Jagadeesh` | **COMPLETE** |
| **Father's Name** | Confirmed | `Lakshmaiah Budda` | **COMPLETE** |
| **Date of Birth** | Confirmed | `16/07/1995` | **COMPLETE** |
| **Applicant Nationality** | Confirmed | `Indian` | **COMPLETE** |
| **Residential Address** | Confirmed | `D.No. 5-17, 6th Ward, Nanduru, Ponnur (VTC), Guntur District, Andhra Pradesh - 522315, India` | **COMPLETE** (Populated in Form 1 & Form 2) |
| **Official Email** | Confirmed | `jagadeeshbudda@outlook.com` | **COMPLETE** |
| **Mobile Number** | Confirmed | `+91 9032527546` | **COMPLETE** |
| **Inventorship Identity** | Confirmed | Budda Jagadeesh (Sole Inventor) | **COMPLETE** |
| **Applicant Category** | Confirmed | Natural Person (Eligible for base statutory fee: **₹1,600**) | **COMPLETE** |

---

## 2. STATUTORY FORMALITIES & OFFICIAL FORMS CHECKLIST

| Form | Statutory Purpose | Mandatory Timing | Action Status |
|---|---|---|---|
| **Form 1** | Application for Grant of Patent | **Mandatory at initial filing** | **READY FOR SUBMISSION:** Applicant particulars, address, email, and mobile fully verified and populated. |
| **Form 2** | Provisional Specification | **Mandatory at initial filing** | **READY FOR SUBMISSION:** Specification text, applicant details, and illustrative concepts prepared in `Sajimora_Form_2_Provisional_Specification_Final_Draft.pdf` and `.docx`. |
| **Form 3** | Statement & Undertaking under Section 8 | Mandatory (Initial or within 6 months) | Recommended to file concurrently with Form 1 undertaking to notify the Controller of corresponding foreign filings within 6 months. |
| **Form 5** | Declaration as to Inventorship | Optional at Provisional (Mandatory with Complete) | Can be filed now or deferred until filing the Complete Specification within 12 months (Rule 13(6)). |
| **Form 26** | Power of Attorney (Authorization of Agent) | Conditional | Required only if an Indian Registered Patent Agent (IN/PA) is appointed to execute filings on your behalf. |
| **Official Fee** | Statutory Filing Fee (First Schedule) | Due upon submission on portal | ₹1,600 for Natural Person / Startup / MSME (₹8,000 for Large Entity). Online payment via `ipindia.gov.in`. |

---

## 3. TECHNICAL EVIDENCE & CODEBASE ARCHIVAL CHECKLIST

Before submitting the application, verify that all supporting evidence cited in the specification is safely preserved in an immutable, offline archive:

- [x] **Database Schema:** `rust/crates/source-index/schema-v1.sql` (Verifies SQLite tables: `builds`, `declarations`, `references_ir`, `resolutions`, `obligations`).
- [x] **Memory Pragma Configuration:** `PRAGMA cache_size = -32768;`, `mmap_size = 0;`, `journal_mode = WAL;`.
- [x] **Obligation Conservation Implementation:** `packages/core/src/sajimora/verification/ConservationGate.ts` and `contracts.ts` (Enforcing `PRESERVED`, `VIOLATED`, `UNKNOWN`, `NOT_APPLICABLE` and aborting on missing obligations).
- [x] **Execution-Local Witness Replay:** `packages/core/src/sajimora/verification/AcceptedEvidence.ts` (Utilizing `WeakMap`, `v8.serialize`, and snapshot binding).
- [x] **Cross-Language Wire Extraction:** `rust/crates/source-index/src/java_routes.rs` (Bounded superclass traversal $\le 8$ levels, cycle detection, Spring Data `Page<T>` pagination canonicalization).
- [x] **Fail-Closed Test Synthesis:** `rust/crates/contract-core/src/synthesis.rs` (Explicit `// ABSTAIN:` emission on unresolved `WireType::Unknown`).
- [x] **Benchmark A Raw Data:** `patent_deliverables/evidence/phase5-patent-evidence.json` (Zod commits: conventional 234s GC heap exhaustion vs. Sajimora 126.9–128.0 MB RSS and 5.02–15.38 ms queries).
- [x] **Benchmark B Raw Data:** `patent_deliverables/evidence/phase6-production-evidence.json` (911 queries, 2,673 obligations accounted, zero silent drops, 61.5% pass rate with 359 fail-closed UNKNOWN abstentions, 3.15x speedup).
- [x] **Benchmark C Fullstack Suite:** `grocery_fullstack_enhanced` repository (86 endpoints, 54 property tests passing in Maven and Vitest).
- [x] **Benchmark D Raw Data (Native Rust & ThingsBoard):** `patent_deliverables/evidence/phase7-native-thingsboard-evidence.json` (13,866 files, 1,461 endpoints: 3.79s extraction, 44.53 MB Peak RSS, 0 ms GC pause latency).
- [x] **Tier 1 Bounded SMT Solver:** `rust/crates/verifier/src/solver.rs` (Linear inequalities, interval propagation, BTreeMap deterministic replay, 50ms budget).
- [x] **Autonomous AST Test Call-Site Self-Healing:** `rust/crates/sajimora-cli/src/heal.rs` (Non-destructive Tree-sitter argument injection, atomic MoveFileExW replacement, verbatim comment preservation).
- [x] **Differential Behavioral Bisimulation Gate:** `rust/crates/verifier/src/bisim.rs` (Sound proof of equivalence vs. SHA-256 Incompatibility Witness emission).
- [x] **Native Model Context Protocol (MCP) Server:** `rust/crates/sajimora-mcp/src/server.rs` (Tokio async MCP server for AI coding agents).
- [x] **Telemetry & OTel Ingestion Core:** `rust/crates/telemetry-core/src/otel.rs` & `jacoco.rs` (OpenTelemetry trace replay and solver parameter domain grounding).
- [x] **Strategic Master Roadmap (2026-2027):** `docs/SAJIMORA_STRATEGIC_MASTER_ROADMAP_2026_2027.md` (4-Layer verification mesh, CrossSync companion PRs, and K8s admission gates).

---

## 4. CONFIDENTIALITY & NOVELTY PRESERVATION CHECKLIST

- [ ] **Private Repository Verification:** Verify that the GitHub repository and all related branches (`fix/public-beta-remediation`, etc.) are set to **Private**.
- [ ] **Zero Public Disclosures:** Confirm that no blog posts, conference presentations, YouTube demonstrations, or npm package releases describing this architecture have been published publicly.
- [ ] **NDA Enforcement:** Ensure that any external engineering review, contractor engagement, or investor discussion occurs under a written Non-Disclosure Agreement (NDA) until the IPO portal issues an official Application Number and filing receipt.

---

## 5. POST-FILING STATUTORY CALENDAR (12-MONTH TIMELINE)

```
[Day 0: Provisional Filing Date] 
  │  Form 1 and Form 2 officially submitted on ipindia.gov.in
  │  Official Application Number & Priority Date locked
  ▼
[Month 6: Form 3 Window]
  │  If any PCT or foreign patent applications are filed, submit updated Form 3 details
  ▼
[Month 9: Complete Specification Preparation]
  │  Convert informal figures into formal Rule 15 B&W line drawings with numbered reference callouts
  │  Engage Patent Agent to conduct formal InPASS/USPTO clearance search
  │  Convert Illustrative Concepts into formal independent and dependent claims
  ▼
[Month 11: Final Review & Quality Gate]
  │  Execute Form 5 (Declaration of Inventorship)
  │  Review complete specification draft with Patent Agent
  ▼
[Month 12: STRICT STATUTORY DEADLINE - SECTION 9(1)]
     File Complete Specification with Form 2. 
     CRITICAL: This deadline is non-extendable; failure to file causes automatic abandonment.
```
