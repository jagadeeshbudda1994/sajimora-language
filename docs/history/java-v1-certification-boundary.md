# Java V1 Certification Boundary

Status: **proposed documentation-only change**. No runtime behavior in this task.
Commit at authoring: `072edaa557daa79296448ce1446f428685ddb4a4` (`main`, dirty working tree — user changes uncommitted and preserved).
Evidence base: current source, current tests (J7 + J9 re-run and passing), the 30-case Liferay run in `eval/liferay-unseen/`.

## 1. Decision this document records

**Java V1 is Advisory-Only.** Every Java conclusion produced through the production entry point
`scripts/sajimora/analyzeJava.ts` (npm script `sajimora:analyze:java`) is advisory. A certified Java
verdict is not available in V1 and is not withheld for any particular repository — the pathway that would
issue one is deliberately quarantined.

The corresponding reporting rule: the Java certified-coverage metric is **unavailable**, not **0%**.
A 0% rate asserts that certification was attempted and failed, which invites the inference that a future
run or a different repository will score higher. Neither is true while the quarantine stands.

## 2. Verified facts (read from current source, re-run where stated)

These are observations, not interpretations.

| # | Fact | Locus |
|---|---|---|
| V1 | `JavaProofChecker.verify` has 14 return sites; **every one is `valid: false`**. The final return executes only when all thirteen prior checks pass, and rejects anyway. No `valid: true` exists in the file. | [JavaProofChecker.ts:311-316](file:///E:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaProofChecker.ts#L311) |
| V2 | `JavaF1ProofChecker.verifyF1Proof` terminates identically: `valid: false`, `SOURCE_EVIDENCE_UNVERIFIED`. F1 cannot certify either. | [JavaF1ProofChecker.ts:257-267](file:///E:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaF1ProofChecker.ts#L257) |
| V3 | `analyzeJava.ts` contains no reference to F1 (`grep F1` → zero matches). The only verifier reachable from the production Java entry point is V1's. | [analyzeJava.ts](file:///E:/sajimora-v32/scripts/sajimora/analyzeJava.ts) |
| V4 | `certifyAll` ends with an **unconditional** `.map()` overwriting `verifiedConclusion`, `sourceVerifiedConclusion`, `binaryVerifiedConclusion` to `'UNCERTIFIED'` on every certificate — including the nine sites that construct a real `sourceProof`. | [JavaPerConsumerCertification.ts:293-300](file:///E:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaPerConsumerCertification.ts#L293) |
| V5 | The proof selector accepts a certificate only if its `verifiedConclusion` is `'INCOMPATIBLE'` or `'COMPATIBLE'`. Given V4 both lookups are always `undefined`, so `certifiedProofResult` is never assigned when consumers exist. The `else if` chain also makes the provider-direct branch unreachable in that case. | [analyzeJava.ts:207-217](file:///E:/sajimora-v32/scripts/sajimora/analyzeJava.ts#L207) |
| V6 | `effectiveVerdict` is derived from `cert.valid`; a falsified `cert` always yields the advisory label. | [JavaTwoPanelReport.ts:77](file:///E:/sajimora-v32/packages/analysis/src/sajimora/advisory/JavaTwoPanelReport.ts#L77) |
| V7 | The `Proof Blocker:` line is gated on a proof object existing. When no proof was built, the engine emits **no explanation at all**. | [JavaTwoPanelReport.ts:100](file:///E:/sajimora-v32/packages/analysis/src/sajimora/advisory/JavaTwoPanelReport.ts#L100) |
| V8 | `FINAL RELEASE GATE VERDICT:` is printed unconditionally, including for `INCONCLUSIVE` / `LIKELY_VIOLATED (ADVISORY)` / `NOT_EVALUATED`. | [JavaTwoPanelReport.ts:151](file:///E:/sajimora-v32/packages/analysis/src/sajimora/advisory/JavaTwoPanelReport.ts#L151) |
| V9 | `JavaAnalysisJsonV1` has **no** `assurance` or `certificationStatus` field. The machine-readable Java report does not self-declare its assurance tier, unlike the cross-language contract which carries `"assurance": "ADVISORY_ONLY"`. | [JavaTwoPanelReport.ts:34-62](file:///E:/sajimora-v32/packages/analysis/src/sajimora/advisory/JavaTwoPanelReport.ts#L34) |
| V10 | `JavaImpactAnalyzer` (a separate component, not the CLI path) declares `certificationStatus: 'ADVISORY_ONLY'` at the type level. | [JavaImpactAnalyzer.ts:231](file:///E:/sajimora-v32/packages/analysis/src/sajimora/advisory/JavaImpactAnalyzer.ts#L231) |
| V11 | J7 Test 4 calls the **real** checker and asserts `valid === false` with blocker `SOURCE_EVIDENCE_UNVERIFIED`; its comment reads "Legacy DAGs lack source-bound facts". Both J7 and J9 suites were re-run for this document and pass. | [JavaCertificationJ7.test.ts:414-416](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCertificationJ7.test.ts#L414) |
| V12 | J9 Tests 8 and 9 pass by constructing `certifiedProofResult: { valid: true, verifiedConclusion: 'COMPATIBLE' } as any` and feeding it to the formatter. Neither invokes a checker. | [JavaCliIntegrationJ9.test.ts:264-297](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L264) |
| V13 | 30-case Liferay run: 0 certified; 24 F0-qualified split into 19 with no proof object (every one has ≥1 consumer) and 5 rejected `SOURCE_EVIDENCE_UNVERIFIED` (every one has 0 consumers); 6 not attempted. Consumer presence perfectly predicts failure mode. | `eval/liferay-unseen/proof_blocker_histogram.json` |
| V14 | Analysis snapshots are built with a hardcoded synthetic root `e:/mock-repo`; files are supplied as in-memory string maps. Per-case file content is real Liferay source, but the sealed-snapshot root is not. | [analyzeJava.ts:64](file:///E:/sajimora-v32/scripts/sajimora/analyzeJava.ts#L64), `:70`, `:110` |

## 3. Documented intent — the reason this is a decision, not a bug report

Intent is established from repository statements, **not** inferred from behavior. Six documents, spanning
2026-09-29 to 2026-10-03, say the same thing, and one passing test enforces it (V11):

- [F0_REFACTOR_HANDOFF_2026-09-29.md:18](file:///E:/sajimora-v32/F0_REFACTOR_HANDOFF_2026-09-29.md#L18) — "These are **quarantines, not a completed replacement Java proof system**."
- [F0_PRODUCTION_REFACTOR_ASSESSMENT_2026-09-30.md:21](file:///E:/sajimora-v32/F0_PRODUCTION_REFACTOR_ASSESSMENT_2026-09-30.md#L21) — Java V1/F1 "Quarantined; computed compatibility remains advisory".
- [F0_REFACTOR_HANDOFF_2026-09-30.md:46](file:///E:/sajimora-v32/F0_REFACTOR_HANDOFF_2026-09-30.md#L46) — build a new source-bound profile; "Legacy V1 and F1 remain quarantined."
- [JAVA_TYPESCRIPT_CODE_REVIEW_2026-10-02.md:171](file:///E:/sajimora-v32/JAVA_TYPESCRIPT_CODE_REVIEW_2026-10-02.md#L171) — "Keep the system advisory-only. Fix compatibility and completeness before switching the CLI to V2."
- [JAVA_TYPESCRIPT_REMEDIATION_2026-10-03.md:32](file:///E:/sajimora-v32/JAVA_TYPESCRIPT_REMEDIATION_2026-10-03.md#L32) — "JAVA_F0_RULES_V1 is **deliberately** rejected with SOURCE_EVIDENCE_UNVERIFIED"; and campaign reports "no longer count abstentions as proven negatives".
- [java_language_track_architecture.md:530](file:///E:/sajimora-v32/java_language_track_architecture.md#L530) — "no Java input ever enters this path" (`VerdictAuthority`).

**Conclusion: the implementation does not contradict its documented intent.** The quarantine is the
design. What contradicts the intent are two *derivative artifacts* — see §5.

## 4. Inferences (supported, but not directly stated)

- I1. The quarantine is expected to be lifted by a **new** profile, version and checker rather than by
  editing these two checkers. Basis: the in-code instruction "A future source-bound profile must use a new
  version and checker" ([JavaProofChecker.ts:306-310](file:///E:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaProofChecker.ts#L306)) plus the 2026-09-30 handoff's plan.
- I2. Real certification will require genuine type resolution, not regex extraction. Basis:
  [java_language_track_architecture.md:135](file:///E:/sajimora-v32/java_language_track_architecture.md#L135) names version-pinned Eclipse JDT as "a future certified-profile dependency only", and §8.2 marks method-body call-site discovery and generics advisory-only "in this architecture cycle".
- I3. Today's consumer certificates are informative even though uncertifiable, because the UNCERTIFIED
  overwrite happens *after* evidence aggregation. Basis: V4's map preserves `obligations`, `sourceProof`,
  `sourceCompatibility` and `binaryCompatibility` on the object it returns.

## 5. Contradictions to resolve (documentation and test hygiene, not engine changes)

| # | Problem | Why it matters | Proposed resolution (docs/tests only) |
|---|---|---|---|
| C1 | [java_language_track_architecture.md:446](file:///E:/sajimora-v32/java_language_track_architecture.md#L446) marks "Phase J-7 — Certification evaluation and Java F0 profile **[COMPLETED]**" and its `JavaCertificationEvaluator` prerequisite 7 claims a "Stable Benchmark (100% precision, 0% FPR/FNR)". No such benchmark can exist while V1 holds. | The only Java-track architecture document in the tree asserts a completed certified Java profile. Anyone reading it will over-claim to customers. | Amend the heading to `[COMPLETED — QUARANTINED, NOT CERTIFIABLE IN V1]` and mark prerequisite 7 unsatisfiable pending a source-bound profile. Do not delete the phase record. |
| C2 | J9 Tests 8/9 (V12) name a fabricated object "Valid COMPATIBLE Proof Certified Correctly". They test formatter branching, and their titles imply an end-to-end certified path. | A green suite appears to demonstrate certification. This is how the 0% Liferay rate was read as a repository finding rather than a tautology. | Retitle to "Formatter accepts a certified-shaped result" and add a comment stating the input is synthetic and no checker is involved. Do **not** make them assert a certified outcome that cannot occur. |
| C3 | The Liferay evaluation reported "0 False Certifications: Soundness preserved" and "certified coverage 0.0%" on a path with no success condition. | A vacuous guarantee presented as evidence, and a rate that implies improvable coverage. | Report certified coverage as `UNAVAILABLE_QUARANTINED` with the blocker histogram now captured (`eval/liferay-unseen/diagnosis-proof-blockers.md`). Keep advisory metrics as the measurable ones. |
| C4 | The prior evaluation summary asserted commit `2d6ee68` and "working tree clean"; measured HEAD was `072edaa` with 25 dirty paths. | Provenance of an evaluation artifact was declared, not measured. | Now partly remediated: `sajimora.measured` is recorded by the harness. Remaining: stop treating the constant as the provenance field. |

## 6. The boundary statement (to be adopted)

1. **Advisory by default, always.** Java results are advisory unless the real certification pipeline —
   a source-bound profile with a working verifier — produces an authorized certified verdict for that case.
   No configuration, qualification status, or `QUALIFIED_FOR_CERTIFIED_F0` admission constitutes certification.
2. **Advisory findings are never presented as certified conclusions.** The advisory vocabulary
   (`LIKELY_VIOLATED`, `INCONCLUSIVE`, `NOT_EVALUATED`) must not be renamed, prefixed, or rendered as
   `COMPATIBLE`/`INCOMPATIBLE`, and must not be counted as certified in any metric, report, deck or license document.
3. **A quarantined pathway is never reported as a 0% success rate.** Where certification is structurally
   unavailable, coverage is reported as `UNAVAILABLE` with the blocker reason. An abstention is not a negative result.
4. **Advisory measurement remains legitimate and is the headline.** Java consumer discovery and advisory
   directional accuracy are real, measurable, and reportable. Recomputed from the current case ledger —
   30/30 terminal completion, 0 crashes, ≥1 consumer discovered in 23 of 30 cases, advisory direction correct
   for 13 of 18 expected-incompatible cases, and 7 of 7 expected-compatible cases resolved `INCONCLUSIVE`
   (zero false "likely broken" claims on compatible changes). These must be labeled advisory, never averaged
   with certification, and **recomputed from the ledger rather than copied from the summary**: the preserved
   baseline summary reports 19/11 compatible-incompatible splits, ≥1 consumer in 26 of 30, and "3 LIKELY_VIOLATED
   when expected COMPATIBLE", none of which reconcile with its own 30 ledger rows (18 / 7 / 5 by expected outcome).
5. **Certified coverage is unavailable until the acceptance matrix passes.** See
   [java-certification-acceptance-matrix.md](file:///E:/sajimora-v32/java-certification-acceptance-matrix.md); readiness and sequencing in
   [java-certification-readiness.md](file:///E:/sajimora-v32/java-certification-readiness.md).
6. **No fail-closed property is weakened by adopting this boundary.** Every change proposed in §5 narrows
   claims, never broadens them. The checker rejections at V1/V2 and the overwrite at V4 stay exactly as they are.

## 7. What is deliberately **not** changed here

- `JavaProofChecker.ts`, `JavaF1ProofChecker.ts`, `JavaRuleRegistry.ts`, `JavaPerConsumerCertification.ts`,
  `analyzeJava.ts`, `JavaTwoPanelReport.ts` — untouched. The quarantine, the `cert.valid` requirement, and
  the VerdictAuthority boundary are preserved.
- `VerdictAuthority.ts` and the TypeScript F0/PR0–PR5 pipeline — untouched, per the standing rule that no
  Java input enters that path.
- Runtime behavior — unchanged. Items V8 and V9 (the `FINAL RELEASE GATE VERDICT` line without an
  assurance field) are honest gaps in presentation, but closing them means changing output, which requires a
  separate, explicitly authorized implementation task.
- No files staged, no commits, no push.

## 8. Open items requiring an explicit product-owner decision

| # | Question | Why the repository cannot answer it |
|---|---|---|
| D1 | Does "Advisory-Only V1" become a **product commitment** shipped to customers, or an internal engineering state that stays out of the docs? | The existing statements are engineering handoffs and code comments. None is a product or pricing document. |
| D2 | Is a certified Java verdict in the licensed product's scope at all, or is Java permanently advisory with certification sold only on TypeScript? | Determines whether the whole readiness plan is funded or shelved. |
| D3 | Should the two-panel report become the certified surface, or be superseded by the V2 CLI that `JAVA_TYPESCRIPT_CODE_REVIEW_2026-10-02.md:171` refers to? | Changes where the assurance field and gate wording land. |
| D4 | Delete or relabel J9 Tests 8/9? | Relabeling is defensible (the formatter invariant is worth testing); deletion loses coverage. Judgment call. |
| D5 | Is a passing `javac`/`javap` build admissible as *ground truth* for evaluations, or only as a cross-check? | The current Liferay ground truth is author-asserted from JLS rules and self-declares "not validated by compiler or javap". |

## 9. Consistency obligations created by this document

Adopting §6 requires, in a later authorized task, that no artifact in the tree contradict it. Known
contradictions to retire at that point: C1, C2, C3, C4 above; plus the absence of `assurance` in
`SAJIMORA_JAVA_ANALYSIS_V1` (V9), which means a JSON consumer cannot programmatically tell that Java
output is advisory-only — the field the cross-language contract already emits.
