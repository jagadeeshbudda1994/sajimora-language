# Java Certification Readiness Plan

Status: **staged proposal, nothing scheduled or enabled.** Prerequisite documents:
[java-v1-certification-boundary.md](file:///E:/sajimora-v32/java-v1-certification-boundary.md) (verified facts V1–V14, decisions D1–D5) and
[java-certification-acceptance-matrix.md](file:///E:/sajimora-v32/java-certification-acceptance-matrix.md) (rules R1–R9, gates G1–G8).

This plan describes the minimum work to establish a **legitimate** successful certification path. It does not
authorize it. Decisions D1 and D2 in the boundary document gate whether any of it should be built at all.

## 1. Where the work actually stands

The obstacle is not a missing wire-up. Two verifiers are individually incapable of returning success, and the
component that claims to be a compiler is not one:

| Component | What it claims | What inspection shows |
|---|---|---|
| `JavaProofChecker` | Zero-trust independent verifier | No `valid: true` path; rejects even a fully passing proof (V1) |
| `JavaF1ProofChecker` | F1 certification with compiler evidence | Same terminal rejection; self-describes its inputs as "**not sealed compiler executions**" |
| `JavaHeadlessCompiler` | "Pinned headless compiler worker", `COMPILER_VERSION = 'javac-pinned-21.0.2-sealed'` | Contains **no** compiler invocation, subprocess or JDT binding — a hardcoded `java.lang` / `java.io` / `java.util` member and subtype table starting at line 57 |
| `JavaPrimitiveInterfaceSourceFacts` | Source-bound facts | Genuine source-bound leaf, but **primitive-typed parameters only** (`parameters: readonly Primitive[]`), one public interface per file, no overloads/generics/arrays/annotations/bodies/non-ASCII; the 2026-09-30 handoff calls it "only one source leaf" |
| `JavaPrimitiveInterfaceMethodProof` | One declaration proposition | **Does return an acceptance**: `check()` rereads both snapshots, re-verifies binding, and yields `VERIFIED_SOURCE_PROPOSITION` / `DECLARATION_PRESERVED`-`CHANGED`. Not a `COMPATIBLE` verdict and not wired to any entry point |
| `JavaPrimitiveInterfaceMethodSetProof` | Finite declared-method-set inclusion | Same acceptance shape. Its own comment: "New abstract interface methods may break implementers, and unchanged declarations do not prove behavior" |
| `JavaPerConsumerCertification` | Per-consumer certification | Builds real `sourceProof`s at nine sites, then overwrites every verdict to `UNCERTIFIED` |
| `JavaRuleRegistry` | F0 rule evaluation | Node-level rules do return `valid: true` — which is why the suite is green while no proof has ever verified |

The gap is therefore **the evidence model, not the plumbing**: a DAG whose leaves are producer-supplied strings
can never be independently verified, so both checkers correctly refuse it. Any plan that starts by editing the
checkers to return `valid: true` would reactivate the exact false-preservation risk the quarantine was added for.

**Amendment (2026-10-17, re-verification of the working tree at `072edaa`)**: the sentence above was written as
though no acceptance-capable verifier existed. One does, and it is the pattern this plan needs.
`JavaPrimitiveInterfaceSourceFacts` + `…MethodProof` + `…MethodSetProof` together demonstrate the required shape —
a checker that **re-reads the sealed source and recomputes the root** instead of trusting a producer-supplied
string, with a `propose()`/`check()` split where only `check()` issues a receipt ("A producer may construct this
proposal. Only check() issues a receipt."), exact-key structural binding, snapshot-identity binding, and three
passing test files that attack leaf tampering, stale bytes, duplicate inventory entries, path escaping, and
obligation transplant. All three tests print their own limit: *"No F0 verdict issued."*

Two consequences for this plan:
1. WS-A and WS-B are **narrowing and generalization work, not greenfield**. The cost estimate in §4 should be
   revised down accordingly.
2. The honest near-term product question is no longer "can Java certify?" but "**is a verified declaration
   proposition, on interfaces whose members take only primitives, worth shipping as a named tier**" — which is a
   materially smaller claim than `COMPATIBLE`, and must not be reported as one.

## 2. Workstreams

### WS-A — Proof contract and evidence model
**Objective:** define what a *source-bound leaf* is, such that a checker can re-derive it without trusting the producer.
**Scope:** obligation identity and exact root-member binding; proposition types; leaf provenance (sealed snapshot
path + content hash + extraction method); a stated admission subset; the disposition vocabulary (matrix §1);
and explicit treatment of the boundaries §8.2 already marks undecidable — method-body call sites, generics,
annotation-processor output, reflection, DI.
**Exit:** the matrix's "required evidence" column is checkable from the contract alone, and a leaf forgery is a
defined, detectable condition (vector C10.9).
**Depends on:** D1, D2. **Blocks:** everything.
**Starting point (was greenfield; it is not):** the `propose()` / `check()` receipt split, exact-key binding and
snapshot-identity binding already exist in `JavaPrimitiveInterfaceMethodProof`. WS-A becomes: state *which* Java
questions can be expressed in that shape, and what the admission subset is allowed to claim.
**Caution:** the admission subset may turn out to be small enough that certification is not worth its cost. That
answer is a legitimate outcome of WS-A and must be reported as such rather than pushed through.

### WS-B — Proof checker implementation
**Objective:** a checker that can return success — **as a new profile, new schema version and new file**, per the
standing instruction at [JavaProofChecker.ts:306-310](file:///E:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaProofChecker.ts#L306).
V1 and F1 stay quarantined and unchanged; their rejection tests stay in force.
**Scope:** verify leaves against sealed source rather than accepting producer assertions; re-derive the rule chain;
enforce budgets; emit a specific blocker on every rejection.
**Starting point:** `JavaPrimitiveInterfaceSourceFacts.verify()` already rereads source and recomputes — it is the
only code in the tree that satisfies this scope statement. The open work is the DAG: composing verified leaves
under registered rules with budgets and per-rejection blocker codes, which the primitive family deliberately
avoids by keeping each proof to a single root proposition.
**Exit:** matrix C10 vectors all rejected with named codes; C1/C2 produce first-ever `valid: true` (G2).
**Depends on:** WS-A. **Blocks:** WS-C, WS-E.

### WS-C — Certification authority and verdict propagation
**Objective:** decide who may promote a verified proof to a product verdict, and make that unforgeable.
**Scope:** a Java-side authority mirroring the role `VerdictAuthority` plays for TypeScript, wired to the new
profile; removal or re-scoping of the `UNCERTIFIED` overwrite at
[JavaPerConsumerCertification.ts:293](file:///E:/sajimora-v32/packages/analysis/src/sajimora/languages/java/certified/JavaPerConsumerCertification.ts#L293)
so it applies only to legacy profiles and not to the new one; the `else if` selector at
[analyzeJava.ts:207-217](file:///E:/sajimora-v32/scripts/sajimora/analyzeJava.ts#L207) so consumer-bearing cases
can reach a verifier at all; and preservation of every fail-closed default.
**Exit:** R5 and R8 hold; a certified verdict cannot be produced by any path that did not verify.
**Depends on:** WS-B. **Blocks:** WS-D (certified surface), WS-E.
**Note:** this is the workstream where an implementation mistake becomes a customer-facing false assurance. It
should be reviewed by someone other than its author.

### WS-D — CLI and reporting integration
**Objective:** the report tells the truth before, during, and after certification exists.
**Split — D0 is independent of every other workstream and is the only part that can ship now:**
- **D0 (documentation/reporting, no engine change):** adopt boundary §6; report certified coverage as
  `UNAVAILABLE_QUARANTINED` instead of 0%; retire contradictions C1–C4; resolve the J9 test naming (C2, D4).
- **D1 (output change, needs its own authorization):** add `assurance` to `SAJIMORA_JAVA_ANALYSIS_V1` (V9),
  emit a blocker when no proof object exists (V7), and re-word
  `FINAL RELEASE GATE VERDICT` (V8) so an advisory line is not readable as a release gate.
- **D2 (after WS-C):** surface the new profile's certified verdicts and their evidence references.
**Depends on:** D0 nothing; D1 nothing (but is a runtime change); D2 WS-C.

### WS-E — Real end-to-end tests
**Objective:** matrix C1–C10 as real-git fixtures through the public analysis surface.
**Scope:** real sealed repository roots replacing `root: 'e:/mock-repo'` (V14, R7); compiler-derived ground truth
(R4); determinism replay (R6); no fabricated verification results (R1); assertion through `runJavaAnalysis`/CLI (R2).
**Dependency worth flagging:** R4 requires actually invoking `javac`/`javap`. Given that `JavaHeadlessCompiler`
does not invoke a compiler, ground truth and the evidence model may need the same JVM subprocess dependency —
the architecture document already names version-pinned Eclipse JDT as the future certified-path dependency
([java_language_track_architecture.md:135](file:///E:/sajimora-v32/java_language_track_architecture.md#L135)) and
:139 explicitly defers it. This is an environment/infrastructure dependency, not a code detail: it changes
reproducibility, install footprint, and offline story.
**Depends on:** WS-B (to assert success), WS-C. Can begin **now** for the abstention and adversarial cases.

### WS-F — Independent soundness evaluation
**Objective:** measure the certified pathway on code nobody wrote tests for.
**Scope:** unseen repository, compiler/`javap` ground truth, certified-vs-actual confusion matrix, and the
classifier discipline that made this diagnosis possible — exact matching only, unknown labels surfaced rather
than absorbed (already implemented in `eval/liferay-unseen/verdictClassification.ts` + its test).
**Exit:** G6. Zero false certified `COMPATIBLE`. Honest abstention rate with blocker histogram.
**Depends on:** WS-C, WS-E. **Cannot be satisfied by the current evaluation**, which measures a path with no
success condition.

## 3. Dependency graph

```
D1,D2 (product decisions)
   └─▶ WS-A  ──▶ WS-B  ──▶ WS-C ──┬─▶ WS-D2 ─▶ WS-F
        │                          │
        ├────────────▶ WS-D0 ◀─────┘ (D0 is independent, ships now)
        ├────────────▶ WS-D1 (runtime output change; independent, needs authorization)
        └────────────▶ WS-E (abstention + adversarial cases now; success cases after WS-B)
```

Critical path: **A → B → C → E → F.** D0 and D1 are off the critical path and remain valuable if A concludes
certification is not worth building — which is a real possibility and the cheapest answer available.

## 4. Sequencing recommendation

1. **Take decision D1/D2.** One conversation. If Java is permanently advisory, WS-A–F are cancelled and only D0
   ships. Everything downstream depends on this, and it costs nothing but a decision.
2. **Ship D0.** Documentation-only: boundary statement, coverage reported as unavailable, retire the J-7
   "[COMPLETED]" claim, relabel J9 tests 8/9. This removes the over-claim risk that exists *today*.
3. **Authorize D1** as a small, separate runtime change: assurance field + always emit a blocker. These close
   presentation gaps that are independent of certification and would otherwise persist after it ships.
4. **Only then** open WS-A as a written contract proposal, reviewed before any code. Fund it as research with an
   explicit option to conclude "not worth it".
5. **Start WS-E's abstention/adversarial fixtures in parallel** — they assert rejections, so they are valid
   against today's engine and become regression protection for WS-B.
6. **Do not** touch `JavaProofChecker`, `JavaF1ProofChecker`, `JavaPerConsumerCertification`,
   `JavaRuleRegistry`, `VerdictAuthority`, or the TypeScript F0/PR0–PR5 pipeline in any step before WS-A lands.

## 5. Risks

| Risk | Consequence | Mitigation |
|---|---|---|
| Re-opening the checkers without a source-bound leaf model | Reactivates false preservation — the reason for quarantine | WS-A exit is a precondition for WS-B; C10.9 stays a required failure |
| Removing the `UNCERTIFIED` overwrite globally | Legacy DAGs would certify | Scope any change to the new profile only; keep legacy tests asserting rejection |
| Treating a clean `javac` build as proof | Type-level identity ≠ behavioral compatibility | R3 forbids it as an obligation input |
| Adding a JVM compiler/JDT dependency silently | Breaks the offline, deterministic, zero-dependency product story | Name it as an infrastructure decision in WS-A, not an implementation detail |
| Certifying on incomplete consumer discovery | Silent false `COMPATIBLE` in C5/C8 | Completeness evidence is part of "required evidence"; absence forces `ABSTAIN` |
| Reporting a percentage before G2 passes | 0% read as improvable coverage, as happened in the Liferay run | Matrix §1 prohibited transition; boundary §6.3 |
| Optimizing against individual eval cases | Overfit certification to 30 hand-authored cases | WS-F on an unseen repository with compiler-derived truth |

## 6. Explicitly out of scope for this plan

Enabling Java certification, editing any verifier, changing `cert.valid` semantics, admitting Java evidence to
`VerdictAuthority` or the TypeScript F0 pipeline, and cross-language Java→TypeScript certified verdicts
(deferred per §8.2 of the architecture document). No file in this task was staged or committed.
