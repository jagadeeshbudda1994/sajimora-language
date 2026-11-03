# Unresolved Decisions Blocking an Honest Java V1 Release

Every item here is a decision the repository **cannot** answer from code. D1–D5 are carried forward from
[`java-v1-certification-boundary.md`](file:///E:/sajimora-v32/java-v1-certification-boundary.md) §8; D6–D14 are new,
surfaced while reconciling documentation, tests and evaluation figures on 2026-10-17 at HEAD
`072edaa557daa79296448ce1446f428685ddb4a4`.

Nothing below was implemented. Items marked **[doc]** are within the current task's authority and merely await a
yes/no to proceed; items marked **[runtime]** need a separately authorized implementation task.

## A. Scope of the product — the two that gate everything else

| # | Question | What is known | Cost of not deciding |
|---|---|---|---|
| **D1** | Does "Java is Advisory-Only in V1" become a **product commitment** shipped to customers, or stay an internal engineering state? | Existing statements are code comments and engineering handoffs (`F0_REFACTOR_HANDOFF_2026-09-30.md:46`, `JAVA_TYPESCRIPT_REMEDIATION_2026-10-03.md:32`). None is a product or pricing document. | Release wording cannot be finalized; the assurance statement stays a draft |
| **D2** | Is a certified Java verdict in the licensed product's scope at all, or is certification sold only on TypeScript with Java permanently advisory? | Determines whether `java-certification-readiness.md` WS-A…WS-F is funded or shelved. WS-A's own caution is that the admission subset may be too small to be worth its cost — that is a legitimate answer. | Every downstream workstream is blocked; documentation stays provisional |

**D1 and D2 are one conversation, and it is the cheapest available resolution** — cheaper than any of the work below.

## B. Newly surfaced by this reconciliation

| # | Question | Evidence | Type |
|---|---|---|---|
| **D6** | Is the `JavaPrimitiveInterface*` family worth shipping as a **named, narrow tier** — "verified source proposition" on primitive-typed interface declarations — explicitly *not* a compatibility verdict? | `JavaPrimitiveInterfaceSourceFacts` + `…MethodProof` + `…MethodSetProof` exist, pass, and are the only code in the tree that returns an acceptance (`VERIFIED_SOURCE_PROPOSITION`) after independently rereading sealed source. Not called from `analyzeJava.ts` or any script. Their own comments disclaim certification ("A source-fact leaf checker, NOT a Java compatibility/certification checker"; "unchanged declarations do not prove behavior") | **[runtime]** if wired; **[doc]** if documented as research |
| **D7** | Wire `JavaCertificationEvaluator` into the production path, or retire it? | It evaluates 7 prerequisites but has **no production caller**; `analyzeJava.ts` does not import it. Its `stableBenchmark.satisfied` derives from **caller-supplied** metrics (`JavaCertificationEvaluator.ts:226-229`), which is where the "100% precision, 0% FPR/FNR" figure in the architecture doc came from. `PROMOTED_TO_CERTIFIED_F0` stays correctly gated on the real checker, so there is **no bypass** | **[runtime]** to wire; **[doc]** to retire/annotate |
| **D8** | Approve `SAJIMORA_JAVA_ANALYSIS_V2` with a **required** `assurance` field, or accept an interim optional field on V1? | Report schema has no assurance field; no runtime validator; 5 consumers read a fixed subset and none switches on `schemaVersion`. See [`java-v1-schema-assurance-recommendation.md`](file:///E:/sajimora-v32/java-v1-schema-assurance-recommendation.md) §3 | **[runtime]** |
| **D9** | Should the report JSON stop embedding a wall-clock `timestamp`? | `JavaTwoPanelReport.ts:236` emits `new Date().toISOString()` inside `SAJIMORA_JAVA_ANALYSIS_V1`, so report bytes are not reproducible across runs. This is in tension with the project's determinism promise and with any "hash the report" verification | **[runtime]**; best taken together with D8 |
| **D10** | Rename or annotate the five misleading test titles? | J9 Test 8 `:266` / Test 9 `:306` fabricate `certifiedProofResult: { valid: true, verifiedConclusion: 'COMPATIBLE' } as any` (`:279-284`, `:319`) and never invoke a checker. J9 Test 4 `:139` "Auto-Selection (F0 vs Advisory Fallback)" — the F0 branch is unreachable. J7 Test 4 `:387` "Zero-Trust Verification" asserts rejection only. J7 Test 6 `:569` "End-to-End" runs nothing end to end. Proposed wording is in the test-intent audit §3. **Do not delete 8/9** — they are the only coverage of the certified-rendering branch | **[doc]** (comments) or **[runtime]** (renames change test identity) |
| **D11** | Should every abstention carry a reason code? | 4 of 6 `RETAINED_IN_ADVISORY` cases (A-01, A-02, A-07, A-10) report `unknownReason: null`. An unexplained abstention is unfalsifiable to a reader even when it is correct | **[runtime]** if engine-side; **[doc]** if derivable from `qualification.blockers` |
| **D12** | How to handle the **published** Liferay summary's false claims — correct in place, or supersede with a new artifact and leave the original? | The original asserts `compatibleCasesWhereLikelyViolated: 3` and "overshoots on compatible cases (3 LIKELY_VIOLATED when expected COMPATIBLE)". The ledger shows **0**; the real over-alerts were 2 `UNKNOWN`-expected cases. Also off-by-one on three other counts and a wrong denominator (19 vs 18). `groundTruthAccuracyPercent: 16.7` measures case labelling, not correctness. Full detail in [`metric-reconciliation.md`](file:///E:/sajimora-v32/eval/liferay-unseen/metric-reconciliation.md) §3.1 | **[doc]**, but touches a preserved baseline — needs a decision on whether baseline artifacts are immutable |
| **D13** | Delete the hardcoded provenance constants, or keep both and label the static ones? | `run_liferay_eval.ts:26` pins `SAJIMORA_COMMIT_SHA = '2d6ee681…'` and `:1558` states `workingTreeStatus: 'clean (evaluation only – no modifications made)'`; measured HEAD was `072edaa` with 25 dirty paths. Measured values now recorded alongside under `sajimora.measured` | **[doc/harness]** |
| **D14** | Add the three `JavaPrimitiveInterface*` test files to the `test:java` aggregate? | They pass standalone but are absent from [package.json:67](file:///E:/sajimora-v32/package.json#L67), so `npm run test:java` does not cover the only acceptance-capable Java code in the tree | **[harness]** |
| **D15** | **`JavaAdversarialJ6.test.ts` fails today (9/10, exit 1).** Fix the analyzer, or change the ADV-05 expectation? | `ADV-05 Circular Inheritance Cycle Protection` expects `LIKELY_PRESERVED` for a method added to class `C` inside the cycle `A→B→C→A`; the advisory path returns `LIKELY_VIOLATED`. The scenario's declared purpose — bounded termination — passes (`JavaAdversarialMatrix.ts:318-325`, no timeout). Which is wrong depends on whether a change inside an unresolvable inheritance cycle should be preserved or conservatively flagged; the architecture doc's "(10/10 passing)" is currently false either way | **[runtime]** — engine or test expectation, not documentation |
| **D16** | Should `JavaRealGitCommitQueries.test.ts` enforce the latency gate it prints? | Its own table marks `Runtime Latency p50/p95 = 1032 ms / 1301 ms` against `p50 < 200 ms, p95 < 1000 ms` as **❌ FAIL**, then prints "All Real Git Commit Query Invariants Passed" and exits 0. Either the row is a gate and must fail the run, or it is informational and must not be labelled FAIL | **[harness]** |
| **D17** | Should the aggregate runner keep aborting mid-list on the first failure? | Because `JavaAdversarialJ6` sits 11th of 15, `AdvisoryJavaImpactAnalyzer` (13 tests), `JavaCallSiteExtractionJ5` (6), `java_extractor_j1` (41) and `java_type_ir_j2` (86) never run under `npm run test:java` — all four are green standalone. A single red test currently hides 146 passing tests | **[harness]** |

## C. Explicitly **not** decisions — settled by evidence, recorded so they are not relitigated

* **Do not weaken any quarantine to produce non-zero certification numbers.** `JavaProofChecker`, `JavaF1ProofChecker`
  and the `certifyAll` overwrite stay as they are. Turning a known limitation into a false assurance is the one
  outcome the project's fail-closed identity cannot absorb.
* **There is no certification bypass today.** `PROMOTED_TO_CERTIFIED_F0` requires `allProofsValid`, which requires
  `JavaProofChecker.verify` to return `valid: true` (`:128`, `:155`, `:168`). Caller-supplied benchmark metrics cannot
  reach it. This was checked specifically because J7 Test 6 supplies favorable metrics and still ends
  `RETAINED_IN_ADVISORY`.
* **J7 Test 5's tampering matrix is genuine**, not vacuous: six vectors, six distinct blocker codes, each stage
  running before the terminal refusal. Its limitation is scope (it cannot test acceptance), not soundness.
* **A 0% certified rate is not a measurement**, and "0 false certifications" is vacuous on the certified axis — it
  means only that advisory labels were not promoted, which is separately true.
* **Consumer discovery is not certification**, and this evaluation has no gold-consumer inventory, so no recall or
  miss-rate figure may be published from it.

## D. Adjacent finding, outside this task's Java scope

`scripts/campaign/campaign_50_results.json` carries `"deterministicArtifactDigest": ""` in **all 50 of its 50
records** — an empty digest in a field named for determinism, on the **TypeScript** track. Not investigated here and
not part of any claim in this reconciliation. It is similar in kind to the defects this campaign found for Java, so a
separate audit of the TypeScript track's assurance wording and digest fields is likely to be worth the time. It is
recorded here so the omission is deliberate rather than unnoticed.

## E. Suggested order

1. **D1 + D2** in one conversation. Everything else depends on the answer.
2. If Java stays advisory: **D12, D13, D10 (as comments), D14** — all documentation/harness, no runtime behavior,
   ship-ready immediately.
3. **D6** — decide whether a verified-declaration-proposition tier has customer value. This is the only path to a
   real certified-flavored claim in V1, and it is a *smaller claim than the one currently implied*.
4. **D8 + D9** together, as one atomic `SAJIMORA_JAVA_ANALYSIS_V2` change, in an authorized implementation task.
5. **D7** — retire or wire the orphaned evaluator, before its benchmark wording propagates again.
6. **D11** last; it only matters once the report is expected to explain itself.
