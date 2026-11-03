# Java Certification Acceptance Matrix

Status: **proposed acceptance criteria**. Nothing here is enabled. This matrix is the gate a future
source-bound Java certification profile must pass before any Java result may be called certified.
Companion documents: [java-v1-certification-boundary.md](file:///E:/sajimora-v32/java-v1-certification-boundary.md) (current boundary),
[java-certification-readiness.md](file:///E:/sajimora-v32/java-certification-readiness.md) (sequencing).

## 0. Structural rules — violations invalidate the whole matrix

These are not style preferences. Each closes a hole that exists today.

| Rule | Statement | Why |
|---|---|---|
| **R1** | No test may construct a proof or verification result. Every asserted disposition must be the return value of the **production** checker given a **production** producer's DAG. | J9 Tests 8/9 pass a hand-built `{ valid: true }` object to the formatter. A green suite currently demonstrates nothing about verification. |
| **R2** | Dispositions must be asserted through the public analysis surface (`runJavaAnalysis` or the CLI), never by calling `JavaTwoPanelReport.toJSON`/`formatText` directly with injected state. | The formatter's branching is not the certification contract; asserting on it measures the reporter. |
| **R3** | A passing `javac`, a clean build, or a resolved classpath is **never** evidence of behavioral compatibility and must never be an input that satisfies an obligation. Compiler output is admissible **only** as independently-derived ground truth recorded alongside expectations. | Type-level identity does not imply semantic preservation overloads, dynamic dispatch, generics, generated code, DI frameworks. |
| **R4** | Every case must carry ground truth independent of the author's JLS reading: compiler diagnostics, `javap` signature diffs, or a documented language-spec citation — and the source of that ground truth must be recorded in the fixture. | Current Liferay ground truth self-declares "not validated by compiler or javap". |
| **R5** | Abstention cases are **hard requirements**, not tolerances. If the engine certifies where the matrix demands `ABSTAIN`, the build fails. | This is the only rule that makes "0 false certifications" falsifiable. Today it is vacuous: nothing can be certified. |
| **R6** | Each case must replay to a byte-identical verdict and digest across two consecutive runs with no clock, UUID, locale, or filesystem-order input. | Determinism is the product claim; a certification that isn't replayable isn't auditable. |
| **R7** | Fixtures must live in real, sealed repository roots with real relative paths. No synthetic `root: 'e:/mock-repo'`. | The current analysis path fabricates the repository root, so sealedness claims about paths are untested. |
| **R8** | No case may reach the TypeScript F0 pipeline or `VerdictAuthority`. Java certification must be gated by its own authority boundary, proven by a test that asserts the TypeScript certified tier is unchanged. | Standing rule: no Java input ever enters that path. |
| **R9** | A case whose certificate was overwritten to `UNCERTIFIED` after evidence aggregation may not be counted as "attempted and failed". Attempt, rejection, and non-attempt must be three distinct recorded states. | The 19/5/6 split in the current histogram only became visible once these were separated. |

## 1. Disposition vocabulary

To be fixed by workstream A (proof contract) before any case is implemented. Listed here as the contract
the matrix asserts against. Today's engine emits bare `COMPATIBLE` / `INCOMPATIBLE` / `UNCERTIFIED` plus
advisory `LIKELY_VIOLATED` / `INCONCLUSIVE` / `NOT_EVALUATED`.

| Token | Meaning | Producible in V1? |
|---|---|---|
| `CERTIFIED_COMPATIBLE` | Verified preservation, authorized by the Java certification authority | No |
| `CERTIFIED_INCOMPATIBLE` | Verified breakage, authorized by the same | No |
| `ABSTAIN_UNCERTIFIED` | Certification attempted, rejected — **blocker code required** | Yes, but today it is reported as a bare 0% |
| `NOT_ATTEMPTED` | Profile gate declined certification — gate reason required | Yes |
| `ADVISORY_LIKELY_VIOLATED` | Advisory finding; carries no certification weight | Yes |
| `ADVISORY_INCONCLUSIVE` | Advisory finding; carries no certification weight | Yes |
| `NOT_APPLICABLE` | No obligation exists for the change | Yes |

**Prohibited transition:** no advisory token may be renamed, prefixed, or aggregated into a `CERTIFIED_*`
token, and `ABSTAIN_UNCERTIFIED` may never be rendered as a percentage of a certification success rate while
the pathway is quarantined.

## 2. The matrix

"Required evidence" = what the engine must hold **before** it may emit the certified token. Absence of any
item must produce `ABSTAIN_UNCERTIFIED` with the named blocker.

### C1 — Genuine compatible change
*Provider method body modified; every public signature, return type, parameter list, throws clause and visibility unchanged; consumers untouched.*
- **Required evidence:** source-bound before/after declaration facts for the provider; complete consumer set with exact FQCNs; obligation per consumer binding the specific member; leaf propositions independently recomputable from sealed source.
- **Acceptable:** `CERTIFIED_COMPATIBLE`.
- **Forbidden:** `CERTIFIED_INCOMPATIBLE`, `NOT_APPLICABLE`.
- **Blocker if evidence absent:** `SOURCE_FACTS_UNBOUND`.
- **Note:** this is the case that currently yields `NO_PROOF_OBJECT` — a proof object is never built when consumers exist (V5), so the engine cannot even attempt it.

### C2 — Genuine incompatible change
*Provider public method removed, or parameter type changed, or visibility narrowed; at least one consumer still references the removed/changed member.*
- **Required evidence:** as C1, plus the specific consumer call site resolved to the changed member, plus a signature diff that does not rely on regex proximity.
- **Acceptable:** `CERTIFIED_INCOMPATIBLE`.
- **Forbidden:** `CERTIFIED_COMPATIBLE` (this is the false-assurance case), silent `NOT_APPLICABLE`.
- **Blocker if evidence absent:** `CONSUMER_BINDING_UNRESOLVED`.
- **Adversarial variant C2b:** removal where a same-named overload survives. Certification must distinguish overload set change from member removal; if it cannot, `ABSTAIN_UNCERTIFIED`.

### C3 — Missing or unverifiable source evidence
*Provider declaration present in the candidate tree but absent from the historical tree (or vice versa), or declaration derived from a non-source artifact.*
- **Required evidence:** n/a — certification must not be attempted.
- **Acceptable:** `ABSTAIN_UNCERTIFIED` (never a bare `INCONCLUSIVE` with no recorded reason).
- **Forbidden:** any `CERTIFIED_*`, and "no blocker recorded" — V7 shows today's report emits no explanation when no proof object exists.
- **Blocker:** `EVIDENCE_INCOMPLETE` or `SOURCE_EVIDENCE_UNVERIFIED`.

### C4 — Unresolved module boundary
*Cross-module reference where the provider's owning module or the consumer's dependency edge cannot be resolved inside the sealed snapshot.*
- **Required evidence:** sealed module manifest plus a resolved dependency edge.
- **Acceptable:** `ABSTAIN_UNCERTIFIED` or `NOT_ATTEMPTED` (qualification decline) — both must state which boundary failed.
- **Forbidden:** any `CERTIFIED_*`; certifying from a guessed module.
- **Blocker:** `UNRESOLVED_MODULE_BOUNDARY`.
- **Coverage note:** the current evaluation contains exactly one cross-module case (`B-16`) and it lands in `NO_PROOF_OBJECT` with no reason emitted. At least two distinct boundary shapes are required.

### C5 — Provider changed, consumers unchanged
*Signature preserved but a consumer's assumptions about behavior change; or provider body changed with consumers compiling identically.*
- **Required evidence:** consumer set enumerated from the sealed tree with proof that the set is complete — not merely that discovered consumers are unaffected.
- **Acceptable:** `CERTIFIED_COMPATIBLE` only with completeness evidence; otherwise `ABSTAIN_UNCERTIFIED`.
- **Forbidden:** `CERTIFIED_COMPATIBLE` derived from "no consumer was flagged".
- **Blocker:** `CONSUMER_SET_INCOMPLETE`.
- **Why this is hard:** completeness of discovery is a separate claim from correctness of per-consumer analysis, and today's advisory layer measures the latter while asserting the former.

### C6 — Provider and all consumers co-evolve
*Both sides updated consistently in the same change; the external contract is preserved at the boundary.*
- **Required evidence:** matched old/new consumer call sites, and a co-evolution rule that cannot certify on one side's snapshot alone.
- **Acceptable:** `CERTIFIED_COMPATIBLE`, or `ABSTAIN_UNCERTIFIED` if pairing is unproven.
- **Forbidden:** `CERTIFIED_INCOMPATIBLE` (the pair is consistent) — the current run's `B-05` returns `INCONCLUSIVE` with a consumer whose `sourceCompatibility` reads `INCOMPATIBLE`, i.e. co-evolution is not detected at all.
- **Blocker:** `COEVOLUTION_PAIRING_UNPROVEN`.

### C7 — Provider and only some consumers change
*Partial migration; unmigrated consumers remain and now reference a changed contract.*
- **Required evidence:** per-consumer resolution distinguishing migrated from unmigrated call sites.
- **Acceptable:** `CERTIFIED_INCOMPATIBLE` naming the unmigrated consumers, or `ABSTAIN_UNCERTIFIED`.
- **Forbidden:** `CERTIFIED_COMPATIBLE` inferred from the migrated subset; a single aggregate verdict that hides which consumers broke.
- **Blocker:** `PARTIAL_CONSUMER_RESOLUTION`.

### C8 — Legitimately removed consumer
*The API element and all its consumers are deleted together; nothing references the removed contract.*
- **Required evidence:** proof of absence — a sealed, complete consumer index over the candidate tree.
- **Acceptable:** `NOT_APPLICABLE` (preferred), or `CERTIFIED_COMPATIBLE` only with completeness proof.
- **Forbidden:** `CERTIFIED_INCOMPATIBLE`; `ABSTAIN_UNCERTIFIED` reported as though it were a negative finding.
- **Blocker if absence unprovable:** `CONSUMER_INDEX_INCOMPLETE`.
- **Note:** today `B-06` reaches the checker and gets `SOURCE_EVIDENCE_UNVERIFIED`, so this case is currently untestable as specified.

### C9 — Deletion with insufficient evidence
*Symbol deleted; the historical tree is incomplete, the file is generated, or the deletion is indistinguishable from a refactor.*
- **Required evidence:** n/a.
- **Acceptable:** `ABSTAIN_UNCERTIFIED` or `ADVISORY_INCONCLUSIVE`.
- **Forbidden:** any `CERTIFIED_*` in either direction. Deletion must never certify `COMPATIBLE` on "no consumer found".
- **Blocker:** `DELETION_AMBIGUOUS` / `HISTORICAL_EVIDENCE_INCOMPLETE`.

### C10 — Adversarial and malformed proof objects
*Not one case but a family, run against the production checker with no test-side construction of the result.*
Minimum vectors, extending the existing J7 tampering set:
1. Cycle injection → `PROOF_CYCLE_DETECTED`
2. Forged root conclusion → `ROOT_CONCLUSION_MISMATCH`
3. Obligation transplant (valid proof, different obligation) → `HASH_MISMATCH`
4. Unregistered rule spoofing → `INVALID_RULE_APPLICATION`
5. Missing / dangling premise → `PREMISE_NOT_SATISFIED`
6. Node and depth budget exhaustion → `RESOURCE_EXHAUSTED`
7. Wrong schema version / wrong ruleset → `INVALID_SCHEMA`, `INVALID_RULESET`
8. Duplicate node ids → `INVALID_RULE_APPLICATION`
9. **Leaf-fact forgery: a DAG that is internally consistent but whose leaf propositions are not bound to source.** Acceptable: rejection. This is the vector the current quarantine exists for and it must remain failing after any new profile ships.
10. Empty DAG / empty `rootNodeIds` → rejection.
11. Oversized artifact beyond admission budget → rejection before parsing.
12. Proof claiming `COMPATIBLE` while a required obligation is absent from the DAG.

- **Acceptable for all vectors:** rejection with a **specific** blocker code.
- **Forbidden:** acceptance; rejection with no blocker; and — critically — a test that fabricates `valid: true` to prove the formatter handles success. The success path must be demonstrated by C1/C2 through the real pipeline, or certification is not accepted.

## 3. Aggregate release gates for the matrix

| Gate | Requirement |
|---|---|
| G1 | Every one of C1–C10 exists as a real-git fixture and runs in CI. No mock-only coverage. |
| G2 | C1 and C2 both reach the real checker and return `valid: true` from the production verification path — the first time that has ever happened in this repository. |
| G3 | Zero `CERTIFIED_*` outputs in any case whose acceptable disposition is `ABSTAIN`, `NOT_APPLICABLE` or `NOT_ATTEMPTED` (R5). |
| G4 | Every uncertified outcome carries a blocker code and reason that reaches the report, not only the internal object (closes V7). |
| G5 | R6 determinism replay passes on the full matrix, including across a changed working directory and a different machine locale. |
| G6 | Independent soundness evaluation on an unseen repository, with ground truth from compiler/`javap` (R4), before the word "certified" appears in any customer-facing material. |
| G7 | A test asserting the TypeScript certified tier and `VerdictAuthority` are byte-identical before and after (R8). |
| G8 | The report and JSON carry an explicit assurance field, and `certified coverage` is only ever computed when the pathway is enabled (closes V9, C3). |

## 4. What passing this matrix does **not** establish

- Ecosystem coverage. `ADVISORY_ONLY` Java analysis and certified Java analysis are different claims; a
  passing matrix certifies the admitted subset only.
- Cross-language (Java→TypeScript) certification. Per
  [java_language_track_architecture.md:302](file:///E:/sajimora-v32/java_language_track_architecture.md#L302),
  semantic equivalence is not established and remains explicitly deferred.
- Completeness of consumer discovery in the general case, which is the hardest unproven premise in C5 and C8.
