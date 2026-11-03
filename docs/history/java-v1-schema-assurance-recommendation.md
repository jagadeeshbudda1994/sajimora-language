# Should `SAJIMORA_JAVA_ANALYSIS_V1` Carry an Explicit Assurance Field?

Question posed by the V1 release reconciliation: does the Java report schema need a field that states, in machine-
readable form, what authority the verdict carries — and would adding one require a schema version change?

**No schema was modified in this task.** This is a recommendation with its evidence, not an implementation.

## 1. Verified current state

| Fact | Evidence |
|---|---|
| The report interface has no assurance/status/authority field. Grepping `JavaTwoPanelReport.ts` for `assurance` or `certificationStatus` returns **0 matches** | [JavaTwoPanelReport.ts:34-62](file:///E:/sajimora-v32/packages/analysis/src/sajimora/advisory/JavaTwoPanelReport.ts#L34) |
| `schemaVersion` is a fixed literal `'SAJIMORA_JAVA_ANALYSIS_V1'`, emitted unconditionally | `:35` (type), `:235` (value) |
| The certified/advisory distinction is *derivable* but not *declared*: `certifiedPanel.verifiedConclusion` is `'UNCERTIFIED'` when no proof validated (`:221`), and `effectiveVerdict` is then the advisory token (`:224-227`) | `:221-227` |
| There is **no runtime validator** for this schema — no zod, no `.parse()`, no strict-excess-key check anywhere in the file | grep: 0 matches |
| The only assertion on the version string is one test | [JavaCliIntegrationJ9.test.ts:125](file:///E:/sajimora-v32/packages/analysis/tests/sajimora/JavaCliIntegrationJ9.test.ts#L125) — `strictEqual(json.schemaVersion, 'SAJIMORA_JAVA_ANALYSIS_V1')` |
| Five known consumers read a narrow fixed subset: `reportJson.certifiedPanel.verifiedConclusion` (`run_java_campaign.ts:118`, `run_real_git_campaign.ts:576`, `run_real_java_audit.ts:105`, `run_wild_taxonomy_profiler.ts:108`) and `effectiveVerdict` (`analyzeJava.ts:298`). **None switches on `schemaVersion`** | cited lines |
| The schema already contains two open escape hatches: `qualification.blockers: readonly any[]` (`:43`) and `consumerCertificates?: readonly any[]` (`:60`) — it is not a closed contract today | `:43`, `:60` |
| Text and markdown renderings carry the distinction *verbally*: `effectiveVerdict` prints as `INCONCLUSIVE (ADVISORY)` in text, while the JSON emits bare `INCONCLUSIVE`. The `(ADVISORY)` marker exists in one serialization and not the other | `formatText` / `toJSON` divergence |

The distinct proof-layer schema `JAVA_CERTIFIED_EVIDENCE_V1` (`JavaCertifiedProfile.ts:16-17`) *is* enforced at
runtime — `JavaProofChecker` rejects any other value — and `JavaSchemaVersion` is currently a single-member type, so
a second version is a real type change, not a string addition. That is the proof schema, not the report schema; the
recommendation below is about the report.

## 2. Does it need the field? — Yes

The gap is not cosmetic. Three concrete consumers cannot answer the question today:

1. **A downstream automation** holding `{"effectiveVerdict": "INCONCLUSIVE"}` cannot tell whether the engine (a)
   lacked a proof, (b) refused one, or (c) declined to attempt certification because the repository was disqualified.
   It can only reconstruct that by reading `certifiedPanel.verifiedConclusion === 'UNCERTIFIED'` *and* `qualification
   .status` *and* the blockers array — i.e. by re-implementing the reporter's own logic, incorrectly or correctly.
2. **The Liferay evaluation** needed exactly this distinction and could not get it from the schema: the harness had to
   scrape a human-readable `Proof Blocker:` line out of formatted text to classify 30 cases. An instrumented test
   pipeline should not depend on prose formatting.
3. **A release claim** ("this verdict is advisory") is currently carried only by the *absence* of a value. Absence is
   a weak carrier: it fails silently the moment a future profile makes `UNCERTIFIED` reachable for a different reason.

The project's whole identity is that it never promotes an UNKNOWN into an assurance. A report format that requires
the reader to *infer* the assurance level is the one place that promise is not machine-enforced.

## 3. Does it require a version change? — It depends on requiredness, and requiredness is the actual decision

| Option | Version | Consumer impact | Assessment |
|---|---|---|---|
| **A. Optional field on V1** `assurance?: 'ADVISORY_ONLY' \| 'CERTIFIED'` | stays `SAJIMORA_JAVA_ANALYSIS_V1` | None. All 5 consumers read a fixed subset; no validator rejects unknown or missing keys | **Lowest risk, weakest guarantee.** A reader that sees V1 *without* `assurance` still cannot tell whether the producer predates the field or genuinely has nothing to declare — which is the ambiguity being fixed. Also permanently freezes the meaning of "V1 with no assurance field" against a hypothetical pre-V1 artifact set |
| **B. Required field on V1** | stays `SAJIMORA_JAVA_ANALYSIS_V1` | None for the listed consumers, but silently changes a documented contract: any external artifact or fixture asserting V1 semantics now under-specifies the producer | **Not recommended.** Changing requiredness under a fixed version string is how contract drift starts, and this project audits artifacts by version tag |
| **C. Required field, new version** `SAJIMORA_JAVA_ANALYSIS_V2` | bump | Every producer site (`:235`), the interface (`:35`), J9 Test 3 (`:125`), and any stored V1 artifact needs a decision about coexistence | **Recommended if the field is meant to be relied upon.** A consumer can then treat presence as guaranteed and branch on version rather than on key existence |
| **D. No field; publish a derived-status convention** (document that `verifiedConclusion === 'UNCERTIFIED'` means advisory-only) | stays V1 | Zero | **Insufficient.** It restates today's inference burden and does not distinguish "not attempted" from "attempted and refused" — the exact split that took a custom harness to discover (19 vs 5 cases) |

**Recommendation: C**, with the field shaped as a three-state rather than a boolean:

```
assurance: 'ADVISORY_ONLY' | 'CERTIFIED' | 'NOT_ATTEMPTED'
```

Rationale for three states over two: the measured Liferay population splits 19 `NO_PROOF_OBJECT` / 5 `EXTRACTED` /
6 `NOT_ATTEMPTED`, and the third group is a *qualification decision*, not an evidence outcome. A boolean would fold
"the repository was disqualified" into "the proof failed", which is the same category error the advisory/certified
panels already risk. If only two states are wanted, `ADVISORY_ONLY` should cover `NOT_ATTEMPTED` and the
qualification blockers remain the place the distinction lives.

A field that would be **wrong** to add: anything named like `certificationAvailable: false`. It would hard-code
today's quarantine into the wire format, and would read as a product commitment about future versions that the
product owner has not made (decision D1/D2 is open).

## 4. Sequencing and constraints

1. The version bump and the field are **one atomic change** to `JavaTwoPanelReport.ts` plus `J9 Test 3`; splitting
   them produces a window where V1 JSON has a field whose presence means nothing.
2. It is a **runtime change** and therefore outside the current task, which authorizes documentation only
   (`java-certification-readiness.md` WS-D1 anticipates exactly this).
3. Every consumer that today infers assurance from `UNCERTIFIED` should be enumerated before the bump, since the
   point of the field is that those inferences stop being load-bearing.
4. If the version bump happens, fix the timestamp defect in the same pass rather than after it
   (`JavaTwoPanelReport.ts:236`, `new Date().toISOString()`): V2 is the natural place to separate the reproducible
   verdict payload from run provenance, and doing it later costs a third version.
5. The proof-layer schema (`JAVA_CERTIFIED_EVIDENCE_V1`) is **not** part of this recommendation and must not be
   relaxed alongside it. Its quarantine is load-bearing and its own in-code instruction is that a new evidence
   profile arrives with a new version and a new checker.

## 5. Answer in one line

Yes — an explicit `assurance` field is warranted, and because it should be *required* to be useful, it warrants
`SAJIMORA_JAVA_ANALYSIS_V2`; an optional field on V1 is technically non-breaking but leaves the ambiguity unresolved,
which is the only thing that makes it acceptable as an interim measure.
