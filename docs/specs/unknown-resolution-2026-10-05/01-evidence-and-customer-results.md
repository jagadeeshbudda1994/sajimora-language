# Spec 01 — Scoped evidence and useful customer results

Status: proposed. Owners: artifact schemas, comparison engine, report/CLI. Depends on stable call identity in 04.

Implementation update (2026-10-05): the scoped reporting layer now includes
revision-bound typed evidence records, explicit body-use classification,
independent query/header/path/status/media change obligations, grouped evidence
requests with affected endpoints and consumers, and atomic SQLite generations
with separate evidence, obligations, proofs and job progress. `checkContract`
accepts `--format customer` and optional `--evidence-db <path>`; its default
versioned JSON and legacy verdict remain intact. SQLite requires a supporting
Node runtime; it is not loaded for ordinary reporting on older supported runtimes.

Qualification: 11 focused spec-01 tests pass, including a real customer CLI and
persisted database run. The last full cross-language run passed standalone suites
and 228 Vitest tests before the additional CLI test; TypeScript checking passed.
The supported proof fragment remains the existing declared response/endpoint
fragment. Unimplemented request/transport semantics become specific evidence
requests rather than compatibility claims. Scheduler integration belongs to 11;
schema/observation origins become active in 09/10. No whole-program or release
completion claim is made by this reporting layer.

## Problem and intended behavior

`FourWayCompatibilityEngine` computes a broad complete/inconclusive result. Local confirmed findings must survive unrelated gaps. Customers should see “field `$.id` removed; these consumers still read it” with a witness, or “no breaking change in these checked obligations,” followed by precise unassessed scope. Replacing UNKNOWN with a pleasant label without new evidence is not a solution.

## Data and logic

Create `EvidenceRecord {revision, sourceHash, location, origin, assumptions, proofScope, dependencies}`. Origins: source declaration, encoder summary, usage obligation, explicit schema, observed payload. They are separate kinds, not an ordinal confidence score. A TypeScript annotation is a consumer expectation, not proof of producer behavior.

Use `Assessment {changeId, endpointId, obligationId, status, witness, evidenceIds, missingEvidence, checkedScope}`. Status is one of `BREAK_PROVED`, `COMPATIBILITY_PROVED_IN_SCOPE`, `OBSERVED_FAILURE`, `CHECK_PENDING`, `EVIDENCE_REQUIRED`, `SOURCE_CONTRACT_INVALID`, `NOT_APPLICABLE_TO_OBLIGATION`. Preserve the old machine verdict through an explicit versioned adapter until consumers migrate; never reinterpret old INCONCLUSIVE as compatible.

1. Partition a diff into endpoint existence, request acceptance, response paths, serialization, transport and consumer obligations.
2. Ask only for evidence needed for each obligation. A resolved removed route with a surviving uniquely linked caller can produce a break independent of an unresolved unrelated DTO property.
3. Prove incompatibility with a directional counterexample or required path violation. Prove compatibility only if every possibility admitted by the producer satisfies the supported target contract under the declared scope.
4. Unknown property X blocks claims depending on X, not unrelated property Y. If X may alter serialization of Y, mark that dependency explicitly.
5. Group missing evidence by root cause and dependency identity. Report one “exact library declarations required” action instead of hundreds of duplicate messages. Show affected APIs and impact radius.

Response usage needs separate `BODY_UNUSED`, `BODY_CONSTRAINED`, `BODY_ESCAPES`. BODY_UNUSED discharges only a body-use obligation after complete use traversal; status, headers, side effects and transport remain checked. It does not assert the server returns void.

## Integration and execution

Version `ContractArtifactEnvelope`, `CanonicalContractIR`, `FourWayCompatibilityEngine` and report adapters. Persist obligations and proofs separately in SQLite; a proof key includes both revision profiles and dependency fingerprints. Do not persist a single all-repository green bit. Pending jobs have visible progress and cancellation; evidence-required items name the exact next input.

## Tests and acceptance

Remove a consumed field while another endpoint has missing typings: break must appear. An unused body with changed status must still be assessed for status. A stale schema must not discharge a new revision. Duplicate reasons collapse without losing impacted locations. A partial proof must never turn into global preserved. Validate customer-visible text on seeded workflows.

## Research basis

Angular documents that generic response arguments are assertions, not runtime validation. That supports separating expectations from actual producer evidence: [Angular requests](https://angular.dev/guide/http/making-requests). The scoped proof model above is a proposed Sajimora design, not an Angular guarantee.
