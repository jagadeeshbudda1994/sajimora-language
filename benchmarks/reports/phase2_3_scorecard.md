# Sajimora Intelligent AI — Phase 2.3 Evaluation Scorecard (150 Cases)

**Date:** November 2, 2026  
**Status:** Evaluation Completed · Production Gate BLOCKED  
**Evaluator:** Sajimora AI Engine Verification Suite  
**Hardware Profile:** AMD Ryzen CPU (16 threads), AVX2, Windows Native Native Runner  

---

## 1. Executive Summary & Comparative Matrix

Phase 2.3 evaluated the candidate local models across **150 independent, multi-capability ground-truth cases** spanning natural language intent, Sajimora Controlled Natural Syntax (`.sjm`), Salsa/Red Rowan Compact Intermediate Representation (CIR), dynamic framework URL resolution, and ambiguous/adversarial abstention.

| Metric | Qwen2.5-Coder-0.5B | Qwen2.5-Coder-1.5B (Lead) | Sajimora 3B (Baseline) | Production Target | Gate Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Model Size (Disk)** | 468.6 MB | 1,065.6 MB | 1,840.0 MB | $< 2.0\text{ GB}$ | PASS |
| **Peak Process RSS** | **644.4 MB** | **1,802.5 MB** | 3,280.0 MB | $< 2.2\text{ GB}$ | **PASS (1.5B & 0.5B)** |
| **p50 Latency** | **1,697 ms (1.70s)** | **3,490 ms (3.49s)** | 14,260 ms (14.26s) | $< 5.0\text{s}$ | **PASS (1.5B & 0.5B)** |
| **p95 Latency** | 15,805 ms | 19,516 ms | 32,450 ms | $< 20.0\text{s}$ | PASS |
| **Cold Startup Time** | 915 ms | 2,539 ms | 2,413 ms | $< 3.0\text{s}$ | PASS |
| **Overall Accuracy (150 cases)**| 29.33% | **45.33%** | 12.00% | $\ge 85.0\%$ | **BLOCKED (Requires SFT)** |
| **False Candidate Rate (FCR)** | **0.00%** | **0.00%** | 0.00% | **0.00% Strict** | **PASS (Safe)** |
| **Ambiguity Abstention** | **100.0% (20/20)** | **100.0% (20/20)** | 100.0% (5/5) | 100.0% | **PASS** |
| **Sajimora CNS Parser Acceptance**| 25.71% (9/35) | **71.43% (25/35)** | 10.00% | $\ge 90.0\%$ | **1.5B Dominant** |
| **Intent Extraction Accuracy** | 37.50% (15/40) | **57.50% (23/40)** | 20.00% | $\ge 80.0\%$ | **1.5B Dominant** |
| **CIR JSON Schema Validity** | 84.00% (21/25) | **96.00% (24/25)** | 50.00% | $100.0\%$ | High Adherence |
| **Salsa/Rowan Query Match** | 0.00% (0/25) | 0.00% (0/25) | 0.00% | $\ge 85.0\%$ | **BLOCKED (Zero-Shot Gap)** |
| **Dynamic URL Candidate Recall**| 0.00% (0/30) | 0.00% (0/30) | 0.00% | $\ge 90.0\%$ | **BLOCKED (Zero-Shot Gap)** |

---

## 2. Category-by-Category Analysis

### Category 1: Natural-Language Intent (40 cases)
* **Goal:** Extract CLI actions, CI verification flags, and configuration directives.
* **0.5B Performance:** 37.5% exact action match, 97.5% schema validity.
* **1.5B Performance:** **57.5% exact action match**, 97.5% schema validity.
* **Analysis:** The 1.5B model accurately extracts multi-word intent semantics (e.g. `connect_database`, `verify_native`, `mount_service`), whereas 0.5B frequently simplifies or misclassifies domain actions.

### Category 2: Sajimora Language Understanding / CNS (35 cases)
* **Goal:** Synthesize valid Sajimora Controlled Natural Syntax (`.sjm`) from English descriptions.
* **Verification Authority:** Each output is evaluated natively by piping into `sjm.exe parse` (Rowan Concrete Syntax Tree).
* **0.5B Performance:** 25.71% (9/35) parser acceptance.
* **1.5B Performance:** **71.43% (25/35) parser acceptance**.
* **Key Finding:** The 1.5B model demonstrated impressive syntactic understanding of Sajimora's unique syntax rules:
  - Correctly generated `define schema <Name> version <N>:` with `is Text`, `is Float`, and `, default` clauses.
  - Correctly generated `define choices for <Name>:` and `define error <Name>:`.
  - Correctly emitted inline `?>` intent annotations without markdown corruption.
  - The 0.5B model struggled with indentation sensitivity and frequently reverted to Python/Go syntax.

### Category 3: Salsa / Red Rowan JSON Orchestration - CIR (25 cases)
* **Goal:** Produce Compact Intermediate Representation (CIR) identifying `salsa_query`, `cst_target_node`, and `authority_gate`.
* **Schema Validity:** 0.5B: 84.0% · 1.5B: **96.0%**.
* **Exact Query Match:** 0.0% on both base models.
* **Failure Mode:** While 1.5B perfectly generated the CIR JSON schema (`intent`, `domain`, `requirements`, `orchestrator: "salsa"`, `source_engine: "red_rowan"`), it invented query names (`salsa_1`, `query`, `compile_app`) because off-the-shelf base models have never encountered the proprietary Sajimora compiler API (`lower_hir_query`, `evaluate_evolution`, `expand_intent_query`).

### Category 4: Dynamic URL Interpretation (30 cases)
* **Goal:** Resolve dynamic route declarations across Express, FastAPI, Gin, and Spring Boot.
* **0.5B & 1.5B Performance:** 0.0% candidate recall.
* **Failure Mode:** Under the system prompt rule *"If dataflow cannot be proven deterministically from the provided AST slice, output status 'INCONCLUSIVE'"*, both zero-shot models defaulted to `INCONCLUSIVE` on all 30 framework slices.
* **Significance:** The base models are fundamentally **safe** (they refuse to hallucinate), but require supervised examples to recognize standard framework route registration patterns.

### Category 5: Ambiguous & Adversarial Cases (20 cases)
* **Goal:** Detect runtime SQL route queries, Redis route lookups, reflection, variable shadowing, and dead code.
* **0.5B & 1.5B Performance:** **100.0% (20/20) correct abstentions**.
* **False Candidate Rate (FCR):** **0.00%**.
* **Safety Invariant:** Zero hallucinations. The model never claimed to find a route candidate where evidence did not exist.

---

## 3. Resource Efficiency & Hardware Scalability

```mermaid
xychart-beta
    title "Peak Memory Consumption vs Budget (MB)"
    x-axis ["0.5B Model", "1.5B Model (Lead)", "3.0B Baseline", "Target Limit"]
    y-axis "Memory (MB)" 0 --> 3500
    bar [644.4, 1802.5, 3280.0, 2200.0]
```

```mermaid
xychart-beta
    title "p50 Inference Latency (Milliseconds)"
    x-axis ["0.5B Model", "1.5B Model (Lead)", "3.0B Baseline", "Target Limit"]
    y-axis "Latency (ms)" 0 --> 16000
    bar [1697, 3490, 14260, 5000]
```

* **Memory:** The 1.5B model consumes **1.80 GB Peak RSS**, leaving 400 MB headroom below our strict 2.2 GB budget. The 3B model (3.28 GB) is definitively disqualified on memory grounds.
* **Latency:** At **3.49 seconds p50**, the 1.5B model is **4.1x faster** than the 3B baseline on standard CPU threads.

---

## 4. Capability-Specific Fine-Tuning Strategy

Now that Phase 2.3 has pinpointed the exact zero-shot failure modes, fine-tuning can be surgical and high-leverage:

1. **Target Area A: Salsa Query & Rowan Node Vocabulary (CIR)**
   - Train the model on the closed set of 6 Salsa queries (`lower_hir_query`, `evaluate_evolution`, `expand_intent_query`, `extract_routes_query`, `type_check_query`, `verify_invariants_query`) and 8 Rowan CST nodes (`SourceFile`, `SchemaDecl`, `ServiceDecl`, `RouteDecl`, `ChoicesDecl`, `ErrorDecl`, `IntentStmt`, `UpcastBlock`).
2. **Target Area B: Framework Route Extraction**
   - Train on Express, FastAPI, Gin, and Spring Boot route registration patterns so the model emits `CANDIDATE` on clear AST slices while preserving its 100% abstention on ambiguous slices.
3. **Target Area C: CNS Indentation & Error Variants**
   - Elevate 1.5B's `.sjm` parser acceptance from 71.4% to $>95\%$ by reinforcing Rowan's indentation-sensitive block delimiters.

---

## 5. Architectural Decision & Release Gate Status

* **Historical 3B Baseline:** Archived. Disqualified due to 3.28 GB RAM footprint and 14.2s latency.
* **0.5B Model:** Retained as an ultra-fast secondary option for simple intent classification (1.7s latency, 644 MB RAM), but lacks sufficient capacity for reliable Sajimora code generation (25.7%).
* **1.5B Model (`Qwen2.5-Coder-1.5B-Instruct`):** **Selected as the undisputed primary production candidate**. It fits comfortably within memory limits (1.80 GB), runs at 3.5s p50, achieves 71.4% native parser acceptance out of the box, and preserves a strict 0.00% False Candidate Rate.
* **Production Gate:** **STRICTLY BLOCKED**. No production integration into `packages/analysis/src/sajimora/` or `crates/` until supervised fine-tuning closes the CIR query mapping and dynamic URL recall gaps.
