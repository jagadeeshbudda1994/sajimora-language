# Resolving Sajimora coverage gaps

Research and implementation proposal, 2026-10-05. These specifications are not implemented capabilities or performance promises.

## Decision

There is a credible engineering path to substantially better results. The main problems include missing dependency context, incomplete HTTP helper evaluation, weak response-flow identity and a wire model that expands recursive declarations as trees. Another syntax-only campaign will not solve them. A language rewrite alone will not solve them either.

The product requirement is **useful, evidenced findings and actionable coverage**, not zero occurrences of the internal UNKNOWN node. Never turn unavailable evidence into a preserved verdict. A changed endpoint may have a confirmed break even when unrelated endpoints remain unevaluated. A safety claim requires complete proof of the stated scope.

## Verified baseline

See [the last run](../../../rust/audit/thingsboard-pilot/generic-static-2026-10-05/RESULTS.md). Frozen ThingsBoard revision 0439df09f31b0e8101b9f0a6be556c087d86818d: 761 client calls, 681 type-blocker occurrences, 1706 total blocker occurrences, 155 calls with response unknowns and 93 with request unknowns. Categories overlap. No newly fully qualified calls resulted from the last parser expansion.

696 blocker occurrences report nonliteral Angular option wrappers; 20 report header/parameter obligations. The captured helper `defaultHttpOptionsFromConfig` leads to a constructed header/params object. This is a concrete generic summary opportunity, **not evidence that all 696 calls will become qualified**. Interceptors and query constraints still need analysis. Function-property blocker messages repeat 336 times for one signature; message counts are not unique customer problems.

## Specifications

| File | Problem | Feasibility judgment |
|---|---|---|
| [01](01-evidence-and-customer-results.md) | Global inconclusive verdict and raw blocker flood | High; product and proof-model change |
| [02](02-pinned-dependency-context.md) | External types and missing declarations | High when exact dependency bytes are available |
| [03](03-recursive-wire-graphs.md) | Recursive DTOs | Feasible for a defined positive structural fragment |
| [04](04-consumer-flow-and-templates.md) | Response usage, RxJS, call identity, templates | Feasible for bounded supported summaries |
| [05](05-http-options-and-interceptors.md) | Option helpers, headers, params, envelopes | High for source-visible helpers; transforms need proof |
| [06](06-dynamic-routes-and-service-ownership.md) | Dynamic routes and backend ownership | Feasible for finite/symbolic expressions |
| [07](07-semantic-type-fidelity.md) | Intersections, utility types, default generics | High for finite checker-normalized types |
| [08](08-request-and-serialization-contracts.md) | Payloads, functions, Map/File/Blob | Feasible with actual encoder context |
| [09](09-java-dynamic-json-and-schemas.md) | Java JsonNode/raw responses and schema evidence | Conditional on source or explicit schema |
| [10](10-observed-contract-evidence.md) | Shapes controlled by database/external data | Observations can show failures, not universal safety |
| [11](11-history-first-bounded-execution.md) | First-install latency and OOM | Architectural path exists; target must be measured |
| [12](12-qualification-and-release-gates.md) | Proving accuracy and customer value | Required before claiming readiness |

## Implementation dependency order

Build stable identity and scoped evidence (01/04), plus bounded orchestration (11), first. Deliver options/route summaries (05/06) and demand-driven dependency context (02) together as the first integrated acceptance milestone. Then add semantic normalization and request/serialization analysis (07/08), cycle graphs (03), and templates/interprocedural flow (04). Integrate Java schema evidence (09) and optional observations (10). Apply 12 continuously.

This is one coordinated program with independently testable components, not a promise to ship twelve disconnected small patches. No restoration of the rejected full-index Java semantic milestone is proposed. Current Java semantics remain TypeScript/Node; Rust remains capture/structural indexing/storage until a separately qualified migration.

## Commercial acceptance

Measure confirmed real or seeded breaks, precision, recall on a declared supported corpus, distinct changed APIs completely assessed, investigation time saved, first evidence latency, total audit latency and private-commit peak. Do not sell an arbitrary blocker-reduction percentage as accuracy. Read 12 for falsifiable release gates. Full source-only resolution of arbitrary runtime behavior is not a defensible promise; 09/10 specify how customer evidence becomes actionable instead of an unexplained unknown.

## Research provenance

[SOURCES.md](SOURCES.md) links primary documentation and states what supports each design. Algorithms, budgets, interfaces and milestones in these documents are Sajimora proposals inferred from those sources and the local code review. Every unresolved baseline reason is classified in `blocker-coverage.json`; counts remain separate from feasibility predictions.
