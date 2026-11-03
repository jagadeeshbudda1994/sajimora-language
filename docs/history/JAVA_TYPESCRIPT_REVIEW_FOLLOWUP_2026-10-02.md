# Java/TypeScript implementation follow-up — October 2, 2026

Verdict: **NOT READY for a no-gaps sign-off.** Reviewed the current working tree against JAVA_TYPESCRIPT_CODE_REVIEW_2026-10-02.md. This is a review; implementation code was not changed.

## Verified fixes

The CLI now invokes the canonical Java engine, native client adapters, and four-way engine. Existing probes confirm imported type aliases/module selection, DTO inheritance, basic Zod string parsing, fetch/Axios typed payload extraction, recursive array/nested primitive response changes, request primitive type comparison, and coordinated Java/TS primitive type repair.

## Remaining findings

1. **P1: Controller discovery silently omits Java default-package controllers.** CrossLanguageImpactAnalyzer.ts:56 and :72 require a package declaration to discover a controller. No blocker is added when discovery fails. AnalyzeCrossLanguageCli tests 1 and 3 consequently fail: a changed controller/DTO or deleted frontend can return preservation.
2. **P1: Extraction blockers do not gate the final verdict.** CrossLanguageImpactAnalyzer.ts:153–162 merges extraction blockers after engine analysis but returns analysisResult.verdict unchanged. Unresolved extraction must prevent preservation; scope.complete also checks only two completeness dimensions.
3. **P1: Jackson configuration changes remain invisible.** The CLI passes only Java/TS files, and the analyzer supplies no snapshot-specific mapper configuration. Existing actual-CLI probe changes application.properties from LOWER_CAMEL_CASE to SNAKE_CASE and receives LIKELY_PRESERVED with complete=true. Profile metadata remains hardcoded STATIC_FETCH_V1/JACKSON_DEFAULT_V1; finding hashes remain literal 'canonical'.
4. **P1: Request obligations and completeness remain unsound.** FourWayCompatibilityEngine.ts:206 skips non-object Java requests; :215 skips absent TS bodies; no matching request client contributes no unresolved evidence. Existing probe returns LIKELY_PRESERVED with all dimensions true for a changed request with no client. Verdict gating omits requestResolved, responseResolved, and consumerTraversalComplete. Array-versus-scalar request mismatch is not reported. Requiredness still uses !optional or validation annotations without qualifying effective deserialization/active validation. TS optionality/nullability and validation value ranges are not compared.
5. **P1: Consumer tracing still produces both error directions.** ConsumerImpactGraph.ts:59 excludes the client file; :102/:120 accept unresolved receivers as target values. Existing probes report an unrelated displayName access as a violation and preserve a stale displayName access in client.ts. Traversal completeness is always initialized true and never downgraded.
6. **P1: Response comparison has further acceptance holes.** Primitive incompatibility is reported only when Java changed (FourWayCompatibilityEngine.ts:344), so a TS-only incompatible expectation can be preserved. Candidate OBJECT versus non-OBJECT TS expectations does not produce a kind mismatch. Missing TS-required properties are checked through removed parent properties rather than every candidate expectation. Optionality/nullability and unsupported wire kinds are not comprehensively compared.
7. **P1/P2: Multiple clients and service identity remain unresolved.** FourWayCompatibilityEngine.ts:156 rejects multiple legitimate consumers as ambiguity; :266 excludes service from route keys. Active conversion sets service=null.
8. **P2: Client framework and URL gaps remain.** Existing probes reproduce Angular classified as AXIOS and https://example.com/users corrupted into https:/example.com/users. TanStack object-form inline fetch remains extracted without hook expectation propagation; referenced/imported query functions have no dedicated resolution. Axios admission still uses receiver substrings, and query keys are still treated as routes.
9. **P2: Jackson annotation scoping/legacy naming remain broken.** Existing probes reproduce a serializer annotation in a comment causing CUSTOM_JACKSON_SERIALIZER and legacy PropertyNamingStrategy.SnakeCaseStrategy leaving displayName unchanged.
10. **P1/P2: Snapshot hardening remains incomplete.** CrossLanguageSnapshotPair.ts:250 inventories tracked files only; unstaged deletions become read errors; reads lack symlink containment checks; stability is checked per file immediately, with no whole-capture verification. These are code-inspection findings.
11. **P1: Unsupported Zod refinements are silently simplified.** PolyrepoCorrectness.test.ts:63 fails because an unsupported refined schema resolves to PRIMITIVE rather than UNKNOWN. Basic Zod primitive parsing is fixed, but this acceptance criterion is not.
12. **Acceptance wiring remains incomplete.** package.json test:cross-language runs only the snapshot suite. The package acceptance command does not include the CLI, expansion, or newer artifact/polyrepo suites.

## Verification

- npm run build: PASS, exit 0.
- CrossLanguageV2Expansion: 12/12 PASS.
- CrossLanguageSnapshotPair: 22/22 PASS.
- AnalyzeCrossLanguageCli: 3 PASS, 2 FAIL (tests 1 and 3).
- Vitest artifact/envelope/frontend/polyrepo suites: 56 PASS, 1 FAIL (unsupported Zod refinements).
- TypeScriptContractParserFixes is a standalone assertion script, not a Vitest suite; its assertions pass.
- Reran scratch/cross-language-review-repros.ts and scratch/cross-language-review-additions.ts. Their historical case labels are not verdicts; conclusions above use current printed outputs.

The initial aggregate command needed correction because PowerShell did not expand the wildcard. The tests use two runners: standalone scripts through run-tsx.cjs and Vitest suites through vitest.mjs. Passing isolated tests does not outweigh the reproduced false-preservation cases. Full Java/TypeScript production regression and pinned real-repository latency/RSS qualification were not run; there is already sufficient evidence to reject a no-gaps sign-off.

Recommendation: close the false-preservation findings and failing acceptance tests before treating Java/TypeScript as complete and moving to Rust implementation.
