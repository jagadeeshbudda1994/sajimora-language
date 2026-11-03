# Spec 05 — HTTP helper, option and interceptor summaries

Status: proposed. Owners: Angular/Axios adapters and shared bounded evaluator. High-priority integration with 04/06.

Implementation qualification (2026-10-06): 14 focused helper tests pass, including
the generic configuration/query-cleaning shape used in ThingsBoard, mutable
constants, alias identity across branches and unknown effects. Callback creation
does not execute its body or erase independent decoder defaults. Branch joins are
bounded and retain the specific unsummarized constructor/operation. A targeted
frozen ThingsBoard check resolved body/JSON decoder options for 11 calls; it did
not qualify their header/parameter builders or interceptor effects. See
`scratch/captured-http-helper-result.json`. Full cross-language validation passed
325 tests; remaining builder/provider obligations are recorded in EXECUTION.md.

## Evidence and target

The final envelope contains 696 option-wrapper blocker occurrences. ThingsBoard's source-visible `defaultHttpOptionsFromConfig(config)` calls a helper returning headers and `InterceptorHttpParams`. Recognizing helper names would be a repository-specific shortcut. Derive function summaries from lexical declarations and evaluate their effects instead.

## Abstract domain and execution

Use `ValueDomain = Literal | FiniteAlternatives | ObjectFields | Sequence | ParameterRef | SymbolicString | FrameworkInstance | UnresolvedEffect`. Field values carry provenance, branch guards, overwrite order and unknown-write sets. Join branches rather than choose convenient defaults. Function summaries map abstract arguments to returns and mutations; key them by source/dependency/configuration hash. No repository code execution.

Support local/imported constants, defaults, conditionals, finite switches, object spread and known pure object operations. Evaluate spread in JS order: a later unknown spread can overwrite an earlier key. Unknown writes to `observe`, `responseType`, URL, content-type or body transforms affect those obligations specifically. Unknown loading/spinner metadata should not block body compatibility unless it reaches relevant effects.

Model pinned HttpHeaders/HttpParams APIs as immutable builders and retain all required keys, multi-values and encoding rules. Source-defined subclasses such as InterceptorHttpParams need their constructor and interceptor consumers examined; inheritance from a known class does not prove neutrality. Summarize query cleaning and null/undefined omission conservatively.

## Transport and transformations

Partition options into route, request body encoder, query/header acceptance, response body decoder, status/envelope and side effects. Evaluate `observe:'body'|'response'|'events'` and JSON/text/blob/arraybuffer response modes. Model envelopes as status/headers/body, events as discriminated transport events. Never compare a Blob as a JSON DTO.

Resolve interceptor registration and order from captured providers/modules, plus configured profiles. Summarize request.clone modifications, auth headers, base URLs, retry logic, response mapping and error substitution. Unknown interceptor response effects block affected body claims. A successful helper summary alone does not neutralize registered interceptors. Axios transforms/adapters/default mutations follow the same effect model.

## Tests and acceptance

Fixtures: nested helpers, defaults, dynamic overwrite, spread order, content-type change, text vs JSON, events, parameter arrays, header rejection, interceptor body rename, custom subclass effects, unknown transform, scoped providers. For each source-supported helper call either produce a complete relevant summary or identify the exact unsummarized operation. Report distinct calls improved and actual obligations completed. Do not predeclare all 696 occurrences solvable.

## Research basis

[Angular HttpClient](https://angular.dev/api/common/http/HttpClient) and [making requests](https://angular.dev/guide/http/making-requests) define response options and overload behavior. The abstract evaluator and impact partition are Sajimora proposals.

[Angular interceptor documentation](https://angular.dev/guide/http/interceptors) establishes the request/response interception boundary. Registered application transformations therefore need explicit analysis even after helper options are resolved.
