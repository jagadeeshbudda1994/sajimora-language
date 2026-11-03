# Spec 04 — Stable call identity and consumer obligations

Status: proposed. Owners: client adapters, consumer graph, Angular integration. Depends on 01/02; shares summaries with 05/08.

## Implementation qualification, 2026-10-05

The bounded consumer traversal now tracks body/envelope/event roles, origin paths,
branch guards, and captured function parameter/return call sites. Fetch decoding,
Axios data, Angular response bodies, indexed elements, imported RxJS 7.8.2 map/tap,
filter guards, and flattening stream-origin replacement have dedicated checks.
Error fallback alternatives remain explicit evidence requests; reads before a
catchError are guarded. Eleven consumer-flow tests and eleven integrated tests
passed together. Exact framework template checking and recursive function SCC
summaries are not implemented. Direct template reads carry source witnesses and
an exact parser/checker request, never an unconditional break proof. Guarded reads
and array length alone cannot prove a changed element-type break.

## Observed failures

Current traversal selects calls by line/column and reports ambiguity or absence. Returning a response unconditionally adds an external-entry-point gap. map projections, opaque calls and component assignment create generic blockers. The JS icon metadata call is absent from the sealed consumer program. No extra call became fully qualified after generic syntax improvements.

## Identity and graph

Persist `CallId {snapshot, fileHash, startOffset, endOffset, adapterKind}` with method/route as attributes, not identity. Export and traverse the same SourceFile byte sequence and compiler parsing mode. Include admitted JS/JSX roots with allowJs; declaration files support resolution but are not call roots. Assert every exported call maps to exactly one AST call before analysis; report an internal identity defect separately from missing customer evidence.

Represent flow facts as `(symbolId, propertyPath, valueDomain, asyncKind, guards, originCallId)`. Build parameter/return/capture summaries keyed by function identity, type arguments and source/config hashes. Follow lexical symbol references, destructuring, callbacks, return sites, property assignments and imported callers. Compute SCC summaries to a fixed point; widening records the precision lost rather than discharging proof.

## Transfer rules

Distinguish Observable stream, emitted value, Promise, HTTP envelope and body. Resolve operator imports by symbol and pinned dependency, not text. `map` creates a projected value; `tap` preserves the value but still has side effects/reads; filter adds guard conditions; flattening operators link new stream origins; catchError adds fallback/error alternatives; finalize contributes effects. Custom operators require source-visible summaries. Async scheduling is not modeled as proof of cancellation or delivery.

Extract obligations from property reads, destructuring, validators, branch predicates and operations. `response.total.toFixed()` requires a numeric total on that reachable branch, even without a complete declared DTO. A null guard changes the obligation. Passing a value to an external function records a precise escape unless a trusted declaration plus behavior summary establishes required paths. No generic response type is invented from the producer being checked.

For Angular, map assignments to component fields and inline/external templates. Use the captured framework version's parser/type-check blocks to resolve bindings, async pipe, aliases, inputs, loops and guarded reads. Pure TS reference scanning does not prove absence of template consumers. Treat externally exported APIs as boundary obligations unless an explicit whole-application inventory proves closure; return alone is not universally a blocker.

## Tests and acceptance

Same-line nested calls; JS/JSX; overloaded aliases; two responses with identical DTO names; map shape changes; switchMap origin replacement; catchError fallback; imported operator alias; shadowed map; component/template stale field; multiple call sites; escaped exported service. All reads of seeded changed paths must be traced or assigned a specific escape. The first acceptance corpus must demonstrate newly completed changed-field assessments, not just fewer messages.

## Research basis

[TypeScript narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html), [Angular template checking](https://angular.dev/tools/cli/template-typecheck), and [RxJS catchError](https://rxjs.dev/api/operators/catchError) establish relevant framework semantics. Interprocedural summaries and the obligation graph are proposed Sajimora logic.

Versioned implementation references: [RxJS 7.8.2 map](https://raw.githubusercontent.com/ReactiveX/rxjs/7.8.2/src/internal/operators/map.ts), [mergeMap](https://raw.githubusercontent.com/ReactiveX/rxjs/7.8.2/src/internal/operators/mergeMap.ts), [catchError](https://raw.githubusercontent.com/ReactiveX/rxjs/7.8.2/src/internal/operators/catchError.ts). Qualify summaries against the customer's dependency version rather than assuming all releases match.
