# Java Certification-Adjacent Test Intent Audit

Scope: `JavaCertificationJ7.test.ts` (8 tests, 703 lines) and `JavaCliIntegrationJ9.test.ts` (10 tests, 369 lines),
plus the three `JavaPrimitiveInterface*` test files. Verified against the working tree at HEAD
`072edaa557daa79296448ce1446f428685ddb4a4` on 2026-10-17. Both suites were executed and pass.

No test was renamed, removed, or edited in this task. Proposed descriptions below are proposals only.

## 1. Classification taxonomy

| Class | What it proves | Certification value |
|---|---|---|
| **A. Node-level rule validation** | An individual F0 rule computes the right conclusion from given premises | None. Node results are inputs to a proof, never a verdict |
| **B. Proof-level rejection (discriminating)** | A bad proof is rejected *for its specific defect*, identified by blocker code | Negative assurance only |
| **C. Proof-level rejection (blanket)** | Every proof is rejected regardless of quality | Documents the quarantine; proves nothing about proof quality |
| **D. Proof-level acceptance (genuine)** | A real checker returns `valid: true` on a real proof | The missing class. **Zero instances exist** |
| **E. CLI / reporter rendering** | The two-panel report formats a given input correctly | Contract test on presentation only |
| **F. Advisory / admission screening** | A construct is routed to advisory rather than certified | Correct-by-design, no verdict power |
| **G. Determinism / boundary isolation** | Same input replays identically; Java never reaches the TypeScript certified tier | Supporting guarantee |

## 2. `JavaCertificationJ7.test.ts`

| # | Title as written | Line | Actual class | Assessment |
|---|---|---|---|---|
| 1 | Certified Profile F0 Admission & Boundary Enforcement | [:151](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L151) | **F** | Accurate. Wildcard/reflection disqualification routing only |
| 2 | Closed JavaRuleRegistry Rule Evaluators | [:194](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L194) | **A** | Accurate as written. Its `valid: true` results are *node-level* (`:209`, `:225`, `:263`, `:281`) and must never be read as proof acceptance |
| 3 | JavaProofProducer Generation & Boundary Refusal | [:317](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L317) | **F** + construction | Accurate. Producer emits DAGs; refusal here is *declining to emit*, not verifying |
| 4 | JavaProofChecker Zero-Trust Verification | [:387](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L387) | **C** | **Title overstates.** "Verification" implies acceptance capability. It asserts `valid === false` and `SOURCE_EVIDENCE_UNVERIFIED` twice (`:415-416`, `:428-429`). Its `:417` assertion `validatedNodeCount > 0` is the valuable part — it proves all DAG stages *did* run before the terminal refusal |
| 5 | Hostile Tampering & Adversarial Attack Resistance on ProofChecker | [:437](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L437) | **B** | **Strongest test in the file, and genuinely so.** Six vectors each assert a *distinct* blocker code: `PROOF_CYCLE_DETECTED` `:473`, `CONCLUSION_MISMATCH` `:498`, `HASH_MISMATCH` `:512`, `INVALID_RULE_APPLICATION` `:532`, `PREMISE_NOT_SATISFIED` `:556`, `RESOURCE_EXHAUSTED` `:561`. Because each stage fires before the terminal quarantine, rejection is attributable to the attack, not to the blanket refusal. Limitation: with a checker that rejects everything, "no false acceptance is possible" cannot be falsified — the matrix proves *specificity of rejection*, never *sufficiency of acceptance* |
| 6 | End-to-End JavaCertificationEvaluator Across 7 Prerequisites | [:569](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L569) | **E**-analog of prerequisite reporting | **Weakest claim in the suite.** Supplies a literal `benchmarkMetrics` object (`…, 100.0, 0.0, 0.0, 100.0`) plus `adversarialSuitePassed: true`, then asserts `stableBenchmark.satisfied === true` and `adversarialTests.satisfied === true`. `JavaCertificationEvaluator.ts:226-229` computes that from caller input without executing an analyzer. Outcome is correctly `RETAINED_IN_ADVISORY`, and `sealedEvidence` / `completeConsumerCoverage` / `explicitProofRules` are asserted `false` — so the test is honest about the verdict while laundering the *prerequisites*. "End-to-End" is not accurate: nothing runs end to end, and this evaluator has no production caller |
| 7 | Deterministic Replay & Order-Invariance | [:654](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L654) | **G** | Accurate |
| 8 | Strict Isolation Verification / Language Boundary | [:688](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L688) | **G** | Accurate. Confirms the standing rule that no Java input enters the TypeScript certified path |

**Fixture inventory for J7**: inputs are built by in-file helpers `mkRef`, `mkPrimitive`, `mkMethod`, `mkClass` —
synthetic type-IR objects, not parsed source. Single `as any` at `:44` (`primitiveKind: kind as any`), unrelated to
certification. No mock of `JavaProofChecker` or `JavaProofProducer`: both are called for real. J7's problem is not
mocking; it is that its inputs can never reach source.

## 3. `JavaCliIntegrationJ9.test.ts`

| # | Title as written | Line | Actual class | Assessment |
|---|---|---|---|---|
| 1 | Two-Panel Text Report Generation | [:22](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L22) | **E** via real `runJavaAnalysis` `:60` | Accurate — genuine CLI coverage |
| 2 | Two-Panel Markdown Formatting | [:79](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L79) | **E** (`:88`) | Accurate |
| 3 | Machine-Readable JSON Schema Emission | [:108](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L108) | **E** (`:117`) | Accurate |
| 4 | Auto-Selection (F0 vs Advisory Fallback) | [:139](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L139) | **E** (`:145`, `:156`) | **Title overstates.** Only the fallback branch is reachable; the selector at `analyzeJava.ts:207-217` requires `verifiedConclusion ∈ {COMPATIBLE, INCOMPATIBLE}`, which the quarantine guarantees never occurs. "Auto-Selection F0" is untested and untestable today |
| 5 | Safety Invariant Verification | [:170](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L170) | **E** / fail-closed (`:177`) | Accurate and load-bearing — asserts advisory labels are not promoted |
| 6 | Absent Proof Never Produces Certified COMPATIBLE | [:192](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L192) | **E** on synthetic input | Formatter-only. `reportInput` hand-built, `certifiedProofResult: undefined` (`:205`); no checker invoked. Title is accurate as a *reporter* rule |
| 7 | Invalid Proof Never Produces Certified COMPATIBLE | [:227](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L227) | **E** on synthetic input | Formatter-only. Injects `{ valid: false, blockerCode: 'INVALID_RULE_APPLICATION' } as any` (`:240-244`). Proves rendering, not detection — no proof was ever checked to produce that code |
| 8 | Valid COMPATIBLE Proof Certified Correctly | [:266](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L266) | **E** on **fabricated** input | **The file's most misleading title.** `:279-284` constructs `{ valid: true, verifiedConclusion: 'COMPATIBLE' } as any` and feeds it straight to `JavaTwoPanelReport.toJSON/formatText/formatMarkdown` (`:288`, `:292`, `:296`). No verifier is invoked; the value asserted to be "Certified" is authored two lines earlier. Class **D is absent**, not represented |
| 9 | Valid INCOMPATIBLE Proof Certified Correctly | [:306](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L306) | **E** on **fabricated** input | Same construction at `:319`. Same conclusion |
| 10 | CLI End-to-End: Qualified Repo with No Derivable Proof | [:346](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L346) | **E** via real `runJavaAnalysis` `:354` | Accurate, and the honest counterpart to Tests 6-9: it uses the real path and can only observe `UNCERTIFIED` |

### On Tests 8 and 9 — do not delete them

They are the **only** coverage of the certified-rendering branch in `JavaTwoPanelReport` (`cert.valid &&
cert.verifiedConclusion` at `:77`, promotion of `effectiveVerdict`, the `FINAL RELEASE GATE VERDICT` line at `:151`).
If a future source-bound profile is built, that branch must already render correctly, and nothing else tests it.
Removing them would destroy real forward-looking coverage to fix a naming problem.

The defect is *epistemic status*, not *utility*: a reader — or a marketing page — who sees
"Valid COMPATIBLE Proof Certified Correctly ✓" reasonably concludes the product certifies COMPATIBLE. It does not.

**Proposed descriptions (awaiting authorization to rename):**

| Now | Proposed |
|---|---|
| Test 8: Valid COMPATIBLE Proof Certified Correctly | Test 8: Report Renders an Injected Valid-COMPATIBLE Proof (formatting contract; no verifier invoked) |
| Test 9: Valid INCOMPATIBLE Proof Certified Correctly | Test 9: Report Renders an Injected Valid-INCOMPATIBLE Proof (formatting contract; no verifier invoked) |
| Test 4: Auto-Selection (F0 vs Advisory Fallback) | Test 4: Advisory Fallback Selection (F0 promotion branch unreachable in V1) |
| J7 Test 4: JavaProofChecker Zero-Trust Verification | J7 Test 4: JavaProofChecker Terminal Quarantine — all DAG stages validated, every proof refused |
| J7 Test 6: End-to-End JavaCertificationEvaluator Across 7 Prerequisites | J7 Test 6: JavaCertificationEvaluator Prerequisite Reporting (benchmark/adversarial flags are caller-supplied; no analyzer executed) |

Lower-cost alternative if renaming is declined: add a one-line comment above each of `:266`, `:306`, `:139`, J7 `:387`
and J7 `:569` stating the class from the table above. Comments do not change runtime behavior or test identity.

## 4. Tests outside both suites that change the picture

Three source-bound test files exist and pass, and **none is in the `test:java` aggregate script**
([package.json:67](file:///E:/sajimora-v32/package.json#L67)):

| File | Output on run | Class |
|---|---|---|
| `JavaPrimitiveInterfaceSourceFacts.test.ts` | "…PASSED (27 grammar attacks, source binding and fact tampering). No F0 verdict issued." | **B** (leaf-level), and it *re-reads source* |
| `JavaPrimitiveInterfaceMethodProof.test.ts` | "…PASSED; no Java F0 compatibility verdict issued." | First code in the tree to return an **acceptance** — `VERIFIED_SOURCE_PROPOSITION` |
| `JavaPrimitiveInterfaceMethodSetProof.test.ts` | "…PASSED; consumer and implementer certification remains separate." | Finite method-set inclusion, same shape |

These are not certification tests and must not be presented as such — their verdicts are declaration propositions on
interfaces whose members take primitive parameters only, and nothing calls them from `analyzeJava.ts` or any script.
They are recorded here because they are the counterexample to "no acceptance path exists anywhere": the acceptance
*pattern* (producer proposes, checker independently rereads sealed source and recomputes the root) is already
implemented, tested, and unwired.

## 5. Live state of the suites at HEAD (measured 2026-10-17, `072edaa`, `packages/` clean)

`npm run test:java` **fails, exit code 1.** This is not a documentation problem.

| Suite | Aggregate run | Standalone | Note |
|---|---|---|---|
| `JavaAdversarialJ6.test.ts` | — | **FAIL, exit 1 — 9/10** | `ADV-05 Circular Inheritance Cycle Protection`: `Expected LIKELY_PRESERVED for additive cycle change, got LIKELY_VIOLATED`. The cycle's bounded-termination guard (`JavaAdversarialMatrix.ts:323`, >500 ms) is *not* tripped — the scenario's stated purpose passes. The failing assertion is the added verdict expectation at `:326`. Error direction is over-alerting, i.e. the safe side, but it is a live advisory defect |
| `AdvisoryJavaImpactAnalyzer` (13), `JavaCallSiteExtractionJ5` (6), `java_extractor_j1` (41), `java_type_ir_j2` (86) | **never executed** | PASS, exit 0 each | The aggregate runner aborts at the J6 failure, so four suites that sit after it in the list are silently skipped. A red `test:java` under-reports how much ran; a green one cannot currently be produced |
| `JavaCertificationJ7.test.ts` (8) | PASS | — | As classified in §2 |
| `JavaCliIntegrationJ9.test.ts` (10) | PASS | — | As classified in §3, including the two fabricated-`valid: true` tests |
| `JavaBenchmarkJ6.test.ts` (24 cases) | PASS | — | Metrics genuinely computed; see the provenance note now in the architecture doc |
| `JavaWildBaselineJ12.test.ts` (200 pairs) | PASS | — | **Independently confirms the boundary**: its confusion matrix reports Ground-Truth-Compatible 115 → certified 0, abstained 115; Ground-Truth-Breaking 85 → certified 0, abstained 85. "Actual Abstentions: 200". Its `✅ PASS (Strict 0 FP)` line is the same tautology as the Liferay run, on 200 pairs |
| `JavaRealGitCommitQueries.test.ts` | PASS | — | Prints `Runtime Latency p50/p95 1032 ms / 1301 ms` against its own gate column `p50 < 200 ms, p95 < 1000 ms` marked **❌ FAIL**, then prints "All Real Git Commit Query Invariants Passed" and exits 0. The latency acceptance gate is **reported but not enforced** |
| `JavaF1CompilerJ11.test.ts` (6) | PASS | — | Test 5 "Legacy F1 Helper Evidence Remains Uncertified" and Test 6 tamper resistance corroborate the quarantine from the F1 side |

Two reporting-integrity items follow directly from the above and belong with the D-list in
[`java-v1-unresolved-decisions.md`](file:///E:/sajimora-v32/java-v1-unresolved-decisions.md):
a suite whose table can display `❌ FAIL` and still declare all-invariants-passed, and an aggregate runner whose
mid-list failure hides four green suites.

## 6. Summary of the audit

- Class **D (genuine proof-level certification) has zero instances** across 18 certification-adjacent tests.
- Class **B is real and specific** (J7 Test 5, six distinct blocker codes) — the fail-closed machinery works.
- Two titles assert certification that the tests do not exercise: **J9 Tests 8 and 9**.
- Two titles overstate reach: **J9 Test 4** ("Auto-Selection") and **J7 Test 6** ("End-to-End").
- **J7 Test 6** additionally propagates caller-supplied benchmark numbers into a `satisfied: true` flag; this is the
  origin of the "100% precision, 0% FPR/FNR" figure that appeared in the architecture document.
- Nothing here indicates a bypass or a soundness failure. Every defect found in the *classification* sense is one of
  **description**, not of **behavior** — which is why the remedy is wording and documentation, not relaxation of any
  gate.
- **One defect is behavioral, not descriptive**: `ADV-05` fails today (9/10), so the architecture document's
  "10/10 passing" is inaccurate, and the aggregate `test:java` run cannot be green. Unlike the items above, this one
  needs an engine or expectation change, and it is outside the authority of a documentation task.
