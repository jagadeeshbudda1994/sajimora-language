# Java → TypeScript agent impact handoff — 2026-10-01

## Goal

Build Sajimora as an IDE/coding-agent feedback tool. After an agent edits Java backend code, Sajimora should compare a Git parent with a committed candidate or sealed **uncommitted working tree**, identify changed HTTP/JSON contracts, link them to TypeScript clients and downstream consumers, and return structured JSON with affected files/lines, evidence, blockers, and repair hints. The agent fixes code and reruns analysis and normal tests.

V1 is **advisory**, with `LIKELY_VIOLATED`, `LIKELY_PRESERVED`, `INCONCLUSIVE`, or `ANALYSIS_ERROR`. Do not claim “no production break,” automatically skip tests, or promote advisory results to F0 certification. Broad F0 may be a later, separately qualified product capability. This prioritization was chosen because the user wants a useful agent workflow and later hopes to validate a startup/YC application; funding is not guaranteed by a roadmap.

## Current repository reality

- `packages/analysis/src/sajimora/advisory/JavaImpactAnalyzer.ts` analyzes Java source changes and same-language consumers. It has no Spring endpoint/Jackson wire model linked to TS.
- `packages/analysis/src/sajimora/advisory/TypeScriptImpactAnalyzer.ts` analyzes TS imports/consumers and diagnostics. It does not connect HTTP calls to Java endpoints.
- `scripts/sajimora/productionCommand.ts` is a TypeScript production certification CLI path. The general TS F0 materializer still returns `undefined`; a very narrow closed finite-Boolean profile can certify. Java production results remain advisory. No completed Java–JSON–TS profile exists. See `F0_PRODUCTION_REFACTOR_ASSESSMENT_2026-09-30.md`.
- `scripts/sajimora/analyzeJava.ts` has Java advisory/two-panel output, including older proof-related code. Do **not** treat that as working cross-language F0 or wire compatibility.
- Existing Git/snapshot, project-ownership, Java build-model, and TS program-selection infrastructure can be reused, but a cross-language endpoint linker and wire comparator must be built.

## Document created in this chat

`JAVA_TYPESCRIPT_AGENT_IMPACT_IMPLEMENTATION_PLAN.md` is the detailed, step-by-step implementation plan. Read it first. It includes proposed modules, snapshot/CLI contract, initial Spring/Jackson + TS fetch/wrapper profile, route/link rules, JSON example, tests, release gates, and six ordered contributor PRs. It is a **plan only**; no cross-language implementation was written in this chat.

The user supplied six proposed gaps in an attachment. The plan was updated to incorporate them with corrections:

1. Resolve **effective Jackson serialized properties** from getters, public fields, records, annotations and pinned mapper settings. A private field rename with an unchanged public getter must not create a false wire-rename finding.
2. Normalize Spring `{id}` and TS template interpolation by parameter position, retaining static segments and route constraints. Constrained regex paths cannot be treated as unconditional wildcards.
3. Support explicit manifest-declared thin HTTP wrappers (for example `apiClient.get`) in the first useful release. `Promise<T>` alone does not identify an HTTP call.
4. Treat `@RequestMapping` without `method` as an unconstrained method mapping, not a hardcoded five-verb list; apply effective Spring mapping rules and block ambiguity.
5. Retry transient Windows `EBUSY`/`EPERM` reads with a small bound, then validate a stable immutable working-tree capture.
6. Select TS projects owning the matched client **and the reverse-consumer closure**, then build/release Programs in bounded workers. Only the client project may miss UI consumers. There is no general `ts.Program.dispose()` API.

The attachment also proposed automatic `suggestedEdit` and `agentPrompt`. Decision: retain evidence and `repairHint` for V1; never issue an unconditional replacement. A future optional edit proposal needs exact old text, source hash and range and must be revalidated before application. A human-readable prompt is optional, not the evidence source.

Further real-repository risks added after the initial handoff: Lombok may generate DTO getters that are absent from source ASTs; global Spring/Jackson `ObjectMapper` settings (for example `SNAKE_CASE`) may change wire names; React/Vue clients may use wrappers, Axios, TanStack Query/SWR or generated OpenAPI SDKs instead of raw fetch. The plan now requires a pinned/tested Lombok accessor subset or verified generated-class extraction, effective mapper configuration discovery, and explicit `INCONCLUSIVE` blockers for unsupported cases. It also calls for measuring unresolved client patterns on real repositories before prioritizing OpenAPI/Axios adapters. The user-supplied “>80%” Lombok prevalence claim was not independently verified and must not be used as a planning metric.

## Next work, when user asks to implement

Follow the plan's “First contributor PRs in order.” Start with PR 1: `CrossLanguageContracts.ts`, immutable working-tree/commit snapshot pair, versioned JSON validation, and a separate `scripts/sajimora/analyzeCrossLanguage.ts` CLI skeleton that returns honest `INCONCLUSIVE`. Then implement Spring endpoint/Jackson extraction, TS client extraction, endpoint linking/wire comparison, and consumer tracing, each with a Git-backed end-to-end test. The first fixture should show a serialized `displayName` → `name` break at a TS consumer, a coordinated repair, and a private-field rename with stable getter that does **not** change JSON.

Keep the existing production/F0 authority untouched. Never infer safety from zero discovered consumers when resolution or project coverage is incomplete. Record performance on the same workload; prior Zod all-project TypeScript compilation hit a 120-second timeout, so avoid eager parent/candidate Programs for every tsconfig.

## Workspace precautions and validation

The repository had substantial pre-existing tracked modifications and untracked artifacts before this chat. Do not reset/clean or overwrite them. `JAVA_TYPESCRIPT_AGENT_IMPACT_IMPLEMENTATION_PLAN.md` and this handoff are new untracked files. This chat changed documentation only; no code tests were run. Verify `git status --short` before implementation, preserve existing work, and use `npm run build` plus focused tests when code is added.
