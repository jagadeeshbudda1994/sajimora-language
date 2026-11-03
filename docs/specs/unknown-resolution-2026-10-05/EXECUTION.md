# Ordered specification execution

Execute the twelve numbered specifications in numeric order at the user's request.
Optimization and additional full ThingsBoard benchmarks are paused. Existing code
is partial implementation, not completion of any specification.

| Order | Specification | State |
| --- | --- | --- |
| 01 | Evidence and customer results | Reporting layer qualified; semantic and scheduler integrations remain tracked in later specs |
| 02 | Pinned dependency context | Resolver/context layer qualified; normalization and scheduling integrations remain tracked in 07/11 |
| 03 | Recursive wire graphs | Positive-fragment graph layer qualified (15 tests); semantic/encoder and Java extraction integrations remain in 07/08/09 |
| 04 | Consumer flow and templates | Bounded flow implemented; exact Angular templates and recursive function SCC summaries remain unresolved |
| 05 | HTTP options and interceptors | Bounded lexical/imported helpers, defaults, writes, branches, switches, spreads and plain-object operations integrated; immutable framework builders, custom constructors and scoped provider ordering remain |
| 06 | Dynamic routes and service ownership | Bounded route alternatives, encoded segments and same-owner alternative linking integrated; omitted newly required query parameters are assessed with qualified request effects; mixed-owner branch reachability and broader query/header acceptance remain |
| 07 | Semantic type fidelity | Exact-context checker normalization and bounded parser fallback implemented; full graph artifact integration and additional type fragments remain |
| 08 | Request and serialization contracts | Actual JSON value graphs and scoped request-change proofs integrated; unknown encoders, mutation/escape effects and additional serialization profiles remain |
| 09 | Java dynamic JSON and schemas | Revision-bound schema ingestion and positive Jackson tree-builder summaries implemented; ordinary Java export integration and conditional construction remain |
| 10 | Observed contract evidence | Explicit local CLI validates one revision-bound observation and retains shape-only results; customer report/store integration remains |
| 11 | History-first bounded execution | Calendar-window discovery, verified historical blobs and resumable sequential evidence jobs implemented; semantic-worker integration and enforced process-tree admission remain; optimization paused |
| 12 | Qualification and release gates | Witness/consumer accuracy, negative-control, manifest, coverage and measured-performance gates implemented; integrated adjudicated corpus and release qualification remain |

Completion requires the specification's acceptance behavior and evidence, with
supported scope stated explicitly. Do not equate code added or passing existing
tests with completion. Record remaining obligations before moving to the next
specification.

## Current evidence and limits

The first integrated ThingsBoard case is now accepted: the normal exporter and
comparison pipeline reports a seeded array-to-object response break at the real
notification settings `filter()` consumer, and completes the unchanged control
in scope. Full frozen frontend context is used; the Java producer slice uses an
explicit JSON qualification profile. Each run completes one assessment and
retains 34 pending obligations separately. See
[the evidence and reproduction record](../../../rust/audit/thingsboard-one-case-2026-10-06/RESULTS.md).
This does not qualify the production backend codec or complete all twelve specs.

The next integration check now uses full frozen production backend sources and
the captured `thingsboard.yml`, selected explicitly and corroborated by a build
command. The same seeded break and unchanged control complete in scope. A seeded
opaque Jackson bean correctly returns evidence required. Twenty mapped obligations
remain pending; the reduction from 34 reflects narrower unchanged-control scope,
not fourteen extra proofs. See
[the production-source evidence](../../../rust/audit/thingsboard-production-source-2026-10-06/RESULTS.md).
External/profile/runtime configuration remains an explicit assumption. This
extends the first case; it is not another independent break or release completion.

A second distinct consumed response change is now accepted: GET
`/api/widgetTypeFqns`, with a Java string-array-to-object seed failing the real
service `push()` operation through RxJS `mergeMap`. The unchanged response control
also completes. Symbolic URL guards are explored conservatively, and native array
mutation has a rejecting consumer obligation. Seventeen mapped obligations remain
pending; request acceptance and escaped uses are not declared compatible. See
[the widget case evidence](../../../rust/audit/thingsboard-widget-case-2026-10-06/RESULTS.md).
There are two distinct seeded response cases and two completed unchanged response
controls across the recorded runs, not whole-API or release qualification.

Implementation spans all twelve components, but they are not twelve completed
acceptance milestones. In particular, a standalone schema/observation CLI or
graph comparator does not establish integration into the ordinary customer audit.

Seeded checks now require an actual failing consumer operation for response breaks;
an Angular type assertion or a bare field read alone cannot prove a runtime break.
Request-change checks use actual captured JSON values and separately retain
unresolved encoder/effect obligations. Graph, dependency and evidence provenance
are revision-bound. Unknowns remain explicit evidence requests.

The earlier ThingsBoard run and cold-start measurements are unchanged. No new
5–10-second or below-500-MB claim is made. Optimization remains deferred by the
user. Remaining acceptance work proceeds in numeric order, starting with the
earliest integration gap, rather than declaring completion from unit-test counts.
