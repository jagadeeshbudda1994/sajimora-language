# Sajimora V1 Assurance Statement — Java Track

Status: **proposed**. Drafted 2026-10-17 against HEAD `072edaa557daa79296448ce1446f428685ddb4a4`.
This document does not authorize a release. It states what the Java track can be honestly said to do, and what must
not be said about it. Every clause cites the verification it rests on; nothing here is a marketing draft.

Scope: the Java language track only (`scripts/sajimora/analyzeJava.ts` and the packages it loads). The TypeScript
certified F0/PR0–PR5 pipeline is a separate track, untouched by this statement, and is not evaluated here.

---

## 1. The four claims, kept separate

Sajimora's Java output currently mixes four tiers of confidence into one report. They must be described separately,
and no number may be moved between them.

| Tier | Claim | Evidence |
|---|---|---|
| **T1 Advisory analysis** | Sajimora parses real Java source, classifies import/binding forms, qualifies a repository, and produces an advisory impact verdict with reasons | Ran to completion on 30 real Liferay cases, 0 errors, ~1 s total |
| **T2 Consumer discovery** | Sajimora reports Java files that reference the changed symbol, with call-site evidence where resolvable | 28 references observed across 23/30 cases |
| **T3 Certified verdicts** | A `COMPATIBLE` / `INCOMPATIBLE` conclusion backed by an independently re-checked proof | **Not available. See §3.** |
| **T4 Unsupported / unresolved** | Constructs the engine deliberately refuses to decide | 5 typed out-of-scope reasons observed on 5/30 cases |

**T1 and T2 are the product. T3 is not in the product. T4 is a feature of the product, not a defect.**

---

## 2. What V1 may be said to offer

**May be said, with the qualification shown:**

1. *Deterministic, offline, evidence-led advisory impact analysis for Java.* No network calls, no LLM in the
   analysis path; the same inputs reproduce the same verdict fields. Qualification: the JSON report embeds a
   wall-clock `timestamp` (`JavaTwoPanelReport.ts:236`), so the *serialization* is not byte-reproducible even where
   the verdict fields are — see §5.
2. *Consumer discovery with call-site evidence.* Qualification: reported as observations, never as recall. This
   evaluation has no gold-consumer inventory, so no miss rate exists (`EvalCase`, `run_liferay_eval.ts:74-86`).
3. *Explicit repository qualification*: `QUALIFIED_FOR_CERTIFIED_F0` vs `RETAINED_IN_ADVISORY`, with blocker codes.
4. *Fail-closed abstention as the default outcome.* On 7/7 cases authored as compatible, the advisory layer returned
   `INCONCLUSIVE` rather than `LIKELY_VIOLATED` — it did not alert where nothing broke.
5. *A specific reason for every attempted certification.* Each F0-qualified case reports either "no proof object" or
   a named proof-blocker code; each advisory-retained case reports its qualification blockers.
6. *A hostile-tampering-resistant proof checker.* Six attack vectors are each rejected with a distinct blocker code
   (`JavaCertificationJ7.test.ts:437-561`). Qualification: this measures *specificity of rejection*, and is **not**
   evidence of certification capability.

**May not be said about V1, in any form:**

* that Sajimora certifies, or can be made to certify, a Java compatibility verdict;
* any certified-coverage, precision, recall, accuracy, or "ground-truth correctness" percentage for Java;
* that "0% certified" or "0 false certifications" measures quality — both are consequences of the pathway being
  closed, not measurements;
* that consumer discovery results are certified, or could have been;
* that a `javac` run, a compile, or an absence of errors demonstrates compatibility.

---

## 3. Certified Java verdicts: the exact status

**No Java input, repository, or mutation can currently produce a certified `COMPATIBLE` or `INCOMPATIBLE` verdict
through the production entry point.** Three unconditional fail-closed returns make it structurally impossible:

1. `JavaProofChecker.verify` contains no `valid: true` return; a proof passing all thirteen stages is still rejected
   as `SOURCE_EVIDENCE_UNVERIFIED`
   ([JavaProofChecker.ts:311-316](file:///E:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaProofChecker.ts#L311)).
2. `certifyAll` ends with an unconditional `.map()` forcing every certificate to `UNCERTIFIED`, including the nine
   sites that build a real `sourceProof`
   ([JavaPerConsumerCertification.ts:293-300](file:///E:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaPerConsumerCertification.ts#L293)).
3. The CLI's proof selector only accepts a certificate whose `verifiedConclusion` is already `COMPATIBLE`/
   `INCOMPATIBLE`, so it always resolves to none
   ([analyzeJava.ts:207-217](file:///E:/sajimora-v32/scripts/sajimora/analyzeJava.ts#L207)).

Each site carries an in-code comment stating the refusal is deliberate ("V1 source-evidence quarantine"; "A future
source-bound profile must use a new version and checker"). The reason is substantive: a proof DAG whose leaves are
producer-supplied strings cannot be independently re-derived from source, so accepting it would convert an
assumption into an assurance. The quarantine is the correct behavior for the evidence model that exists today.

**This is the current state of the code, not a permanent product decision.** A source-bound profile with a checker
that can accept is specified in
[`java-certification-readiness.md`](file:///E:/sajimora-v32/java-certification-readiness.md), and a working
acceptance *pattern* already exists in the unwired `JavaPrimitiveInterface*` family. Whether Java certification is
ever shipped is decision **D1/D2**, still open with the product owner. Nothing in this statement should be read as
foreclosing it, and equally nothing should be read as promising it.

## 4. What is genuinely unresolved rather than merely uncertified

The engine declares these out of scope, and no future certification profile should silently absorb them:
method-body call-site discovery beyond the current heuristics, generic type-argument and bound compatibility,
annotation-processor-generated code, reflection and dynamic proxies (`J-X1..J-X3`), Spring/Jakarta DI consumers,
and cross-language Java→TypeScript certified verdicts. In the Liferay run these surfaced as
`UNSUPPORTED_IMPORT_OR_EXPORT_PATTERN`, `DYNAMIC_DISPATCH_OR_RUNTIME_BEHAVIOR`, `UNRESOLVED_MODULE_BOUNDARY`,
`DELETION_OR_REFACTOR_AMBIGUITY`, `UNSUPPORTED_TYPE_RELATION`.

The correct product framing: **an abstention is not a negative result.** `INCONCLUSIVE` does not mean "compatible"
and `LIKELY_VIOLATED` does not mean "broken". Any UI, report or customer communication that collapses these into a
binary is inaccurate.

## 5. Known defects in the current output contract

These are release-blocking for *honesty*, not for *function*:

| # | Defect | Effect | Remediation |
|---|---|---|---|
| 1 | The Java JSON report (`SAJIMORA_JAVA_ANALYSIS_V1`) has no assurance/status field | A machine consumer cannot distinguish advisory-only from certified except by inferring from `verifiedConclusion: 'UNCERTIFIED'` | §6 recommendation |
| 2 | `FINAL RELEASE GATE VERDICT: <effectiveVerdict>` prints for every case, including `UNCERTIFIED`-derived ones | Reads as a release authority the value does not carry; text form adds `(ADVISORY)`, JSON does not | Wording, once authorized |
| 3 | Two J9 tests titled "Valid COMPATIBLE/INCOMPATIBLE Proof Certified Correctly" fabricate `valid: true` and never call a checker | A green suite reads as certification coverage | Titles/descriptions, once authorized — see the test-intent audit |
| 4 | `reportJson.timestamp = new Date().toISOString()` | Report bytes are not reproducible across runs; any "hash the report" determinism claim is false | Needs a decision: separate provenance from the verdict payload |
| 5 | Evaluation artifacts recorded a hardcoded commit SHA and `workingTreeStatus: 'clean'` while the tree was dirty | Evaluation provenance was declared, not measured | Measured `sajimora.measured` block now also recorded; static fields should stop being quoted |
| 6 | **`npm run test:java` fails today** — `JavaAdversarialJ6.test.ts` reports 9/10, exit 1 (`ADV-05`), and the abort skips four green suites | No honest "all Java tests pass" statement can be made for this tree; the architecture doc's "10/10 passing" is inaccurate | **[runtime]** — decision D15; not a documentation fix |

Row 6 is release-blocking in a way rows 1–5 are not: it is a behavioral defect, not a wording one.

## 6. Recommended release wording

> **Java in Sajimora V1 is an advisory analysis track.** It discovers consumers, classifies bindings, qualifies the
> repository, and returns an advisory verdict with reasons — deterministically and offline. It does not issue
> certified Java compatibility verdicts, and it never did: the certification pathway is closed by design in this
> version because its evidence is not yet bound to source in a way a checker can independently re-derive. Every Java
> result should be read as "here is the impact we can see, and here is what we could not decide", never as a
> guarantee. Certified verdicts are available in the separate TypeScript track only. A future Java certification
> profile is planned and specified; it is not part of this release and is not promised by any date.

Six checks before that text ships: no percentage on the certified axis anywhere; `UNCERTIFIED` rendered as a named
state, not blank; abstentions not collapsed into pass/fail; consumer discovery never adjacent to the word
"certified"; no Java accuracy figure quoted from the Liferay run; and the J9 titles in defect #3 either reworded or
explicitly annotated as formatting-contract tests.

---

## 7. Basis

`java-v1-certification-boundary.md` (facts V1–V14, documented intent, contradictions C1–C4) ·
`java-test-intent-audit.md` (per-test classification of J7 and J9) ·
`eval/liferay-unseen/metric-reconciliation.md` (recomputed figures, baseline preserved 30/30) ·
`java-certification-readiness.md` (what acceptance would require) ·
`java-certification-acceptance-matrix.md` (what a certified verdict would have to prove).
