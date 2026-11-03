# Implementation progress

## Ordered execution update — 2026-10-06

Optimization is paused. The twelve specifications have been read and the
remaining integration work is tracked in [EXECUTION.md](EXECUTION.md), in numeric
order. They are not all accepted or release-ready.

Current validation: the full cross-language command passed standalone suites and
325 Vitest tests across 30 files; the workspace TypeScript check passed. The log
is `scratch/ordered-specs-regression.log`. Tests cover seeded failing consumer
operations, actual JSON request acceptance, a newly required omitted query
parameter, ambiguous routes, stale evidence and negative controls. A bare field
read or a response annotation alone does not establish a runtime break.

A targeted check of frozen ThingsBoard revision
`0439df09f31b0e8101b9f0a6be556c087d86818d` resolved body/JSON decoder options for
all 11 HTTP calls in `asset-profile.service.ts` through the captured helper chain.
The result and source hashes are in `scratch/captured-http-helper-result.json`.
This is option evidence, not eleven complete compatibility assessments: custom
parameter constructors, header/parameter acceptance and active interceptors
remain separate. No new full ThingsBoard or cold-start benchmark was run.

The explicit local schema/observation CLI is tested end to end. It rejects stale
contract graphs, retains shape-only observation results and never promotes finite
observations into universal compatibility. SQLite reads validate the independent
proof inventory as well as the generation manifest. Release metrics do not count
stale or invalid proof manifests as correct findings.

## Earlier integrated milestone update

The bounded first integration now includes source-hashed call spans, conservative
HTTP helper evaluation, registered interceptor passthrough and guarded response
projections, demand-loaded exact offline dependency declarations, service/RxJS
response-path tracing, direct template witnesses, and separate scoped change
assessments with affected consumers and evidence requests. Angular response type
assertions do not establish runtime compatibility.

Final regression validation passed standalone suites and all 218 Vitest tests;
workspace TypeScript checking passed. Seeded breaks cover consumed field removal,
array changes and supported interceptor renaming, with unchanged-field controls
and opaque effects remaining pending.

The initial frozen ThingsBoard rerun retained 761 calls, resolved 89 previous
consumer call-identity gaps and recorded 1,429 response-path reads. It took about
36.7 seconds. Fresh-process benchmark artifacts and final results are under
`rust/audit/thingsboard-pilot/integrated-2026-10-05/`.

Full milestone acceptance remains open. Complex interceptor retries/body mutation
and provider activation, full Angular template semantics, broader RxJS operators,
framework builders, project standard libraries/configuration, and history-first
publication latency remain unqualified. ThingsBoard's registered interceptors
remain pending. Full exports exceed the existing 20 MiB CLI artifact admission
limit; export diagnostics are not a successful full ThingsBoard comparison.
No complete compatibility or 5–10-second target claim is made.

The earlier increment below records the previous implementation state.

## First HTTP option increment

Implemented a bounded, non-executing expression evaluator in
`packages/analysis/src/sajimora/cross-language/HttpOptionSummary.ts` and integrated
it into Angular option extraction. It supports source-visible lexical and named
imported pure functions, nested calls, default parameters, helper-local const
bindings, literal conditionals, object fields, shorthand properties and ordered
spreads. Evaluation is bounded to 256 expression visits and depth 24 per call.

Unknown spreads invalidate earlier fields; later explicit writes restore only
those fields. Unknown decoder/envelope options now produce an unknown response
instead of retaining the generic JSON expectation. Headers and params retain
independent qualification blockers after helper expansion. Unknown operations,
mutations, async/generator functions and reassigned helper declarations retain
blockers. No application code is executed and no generic is runtime validation.

This is a restricted first increment of specification 05, not completion of the
coordinated program. Class methods, external constants, branch joins, immutable
framework builders, custom subclasses, interceptor registration and effects,
provenance-rich obligation summaries, scoped results and the other specifications
remain to be implemented. Existing blockers still use the current report model.
The ThingsBoard baseline has not been rerun; no reduction of the 696 occurrences
or newly qualified calls is claimed.

Validation: `node scripts/test-runtime/run-cross-language.cjs` passed its
standalone suites and 202 Vitest tests. Six helper-focused tests cover nested and
imported functions, defaults, ordered unknown overwrites, unresolved decoders,
header/parameter obligations, effects, recursion and reassignment. The focused
suite was rerun after the final reassignment guard and passed.
