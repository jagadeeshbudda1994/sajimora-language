# Java/TypeScript remediation — October 3, 2026

## Outcome

Implemented the cross-language correctness fixes and migrated stale acceptance fixtures to the current source-evidence requirements. The acceptance failures have been addressed without relaxing production certification rules. **This is not a no-gaps production certification sign-off:** independent Java source-bound formal certification and pinned production-repository performance qualification remain outstanding.

## Implemented changes

- Candidate Java responses and candidate TS expectations now use recursive directional value-domain compatibility. Arrays, nested objects, primitive changes, missing required fields, literal/enum/union domains, maps, nullability, optionality, and strict objects are checked. TS-only incompatibility is examined. Unknown facts and comparison-budget exhaustion contribute unresolved evidence.
- Request bodies are conserved even when missing, scalar, or unresolved. Body extraction follows typed function parameters and lexical bindings, handles inline literals, and respects shadowing. Jackson request requiredness no longer follows Java primitive/non-Optional spelling alone. Active parameter validation determines mandatory/null-rejecting fields; unsupported constraints remain unresolved rather than being silently accepted.
- Preservation requires every completeness dimension and absence of extraction blockers. Missing backend ownership and unexamined Java contracts cannot yield preservation. Default-package controllers are discovered from parsed declarations; skipped controllers and duplicate Java class ownership produce blockers.
- Consumer tracing uses a sealed TypeScript program with receiver/import symbol identity. It includes the client file, imported type aliases, local value aliases, bracket access, and destructuring. Unknown receivers prevent a complete repair proof rather than becoming fabricated broken consumers.
- Multiple legitimate TS clients are compared independently. Multiple backend owners remain ambiguous without service identity. Route keys retain service identity and route constraints.
- Both snapshots receive captured Jackson naming configuration. Supported application.properties and nested YAML naming settings are scoped to spring.jackson. Conflicting, external, profile-dependent, custom-mapper, and unsupported settings produce uncertainty. Legacy Jackson naming is supported; serializer comments and unrelated inner-class annotations do not trigger DTO serializer blockers. Parameter annotations no longer leak across method parameters. Inherited overrides and recursive DTO uncertainty are retained.
- Axios requires import/instance identity and respects aliases, shadowing, and static instance base URLs. Angular has a dedicated HttpClient adapter. TanStack object-form query functions can follow relative imported functions and propagate expectations through qualified decoded returns. Cache keys are not HTTP routes; raw Responses and mixed return paths do not inherit DTO expectations.
- URL resolution follows lexical/module identity, preserves protocols and literal concatenation, and rejects dynamic prefixes/global-name fallback. Absolute URLs normalize to pathname segments for linking.
- Unsupported Zod field refinements and object modifiers produce UNKNOWN contracts/blockers. Basic primitives, nullable/optional fields, and nested objects are retained. TS parsing handles relative imports, aliases, named barrels, arrays, null/undefined, interface inheritance, and recursive-type uncertainty. Imports of non-exported declarations are not admitted; unconfigured package/path aliases remain unresolved.
- Working-tree capture admits non-ignored untracked files, recognizes unstaged deletions, rejects symlinks/junction ancestors and committed symlinks, and verifies the complete inventory and all captured/absent entries after reading. Admission can be restricted with includeUntracked=false.
- Reports retain real sealed source/configuration hashes and configuration/profile fingerprints, with actual extracted adapter kinds. CLI error messages now preserve diagnostic details.
- npm run test:cross-language discovers every suite in the cross-language directory, runs each with the appropriate runner, and includes the standalone parser regression script. Root and analysis-package acceptance commands now include it.

## Validation and fixture corrections

The new ReviewRemediation.test.ts has 52 regressions. Existing expansion fixtures were corrected to model nullable Java reference fields and to activate @NotNull enforcement with @Valid. The parser regression fixture now expects unsupported .min() to be UNKNOWN and uses a resolvable relative import instead of an unconfigured path alias. These changes strengthen the supported semantic contract; they do not bypass completeness or certification checks.

- npm run build: PASS.
- npm run test:cross-language: PASS — 109 Vitest cases, 22 snapshot cases, 12 expansion cases, and 5 CLI cases; additionally the standalone parser assertions pass.
- git diff --check: PASS with the repository's normal line-ending configuration.
- npm run test:java: PASS across the complete configured suite. The final strengthened private-interface parser regression and revised wild-taxonomy report also pass in a targeted rerun.
- npm run test:production: PASS across the complete configured suite, including Phase 0 through Phase 8.

The earlier Java failure was a stale expectation: JAVA_F0_RULES_V1 is deliberately rejected with SOURCE_EVIDENCE_UNVERIFIED because it lacks independently reconstructed source facts and exact root-obligation binding. The private-interface regression now checks the parsed helper's private visibility and non-abstract status directly while retaining UNCERTIFIED in the formal panel. Java pilot and real-Git regressions retain that boundary. Campaign reports no longer count abstentions as proven negatives or claim measured precision when no positive certificates exist; they also report actual qualification/abstention totals and latency gate failures.

The TypeScript Phase 2A, 3, 4, and 6 suites previously supplied empty snapshots plus synthetic signature/context metadata. They now seal provider, historical consumer, configuration, hashes, and dependencies, then recompile the historical consumer against the candidate provider. The React tests seal the installed React and csstype declarations. Candidate consumer edits cannot hide breaks. Diagnostics use their numeric compiler codes and COMPILER_STATIC assurance. Explicit prequalified boundary tests verify boundary retention; they do not claim to test discovery of those boundaries. Missing-source regression remains UNKNOWN. Phase 8 now expects the current TEST_DEFERRAL_NOT_QUALIFIED denial; no test deferral is authorized.

No production proof checker or certification gate was changed in this follow-up. Passing these regressions establishes the present supported behavior, not newly implemented Java formal certification.

Validation logs are in scratch/cross-language-remediation-validation.log, scratch/java-remediation-validation.log, and scratch/typescript-remediation-validation.log. Scratch logs are local diagnostics, not release artifacts.

## Supported-scope limits and Rust gate

The analyzer remains ADVISORY_ONLY. Custom codecs/creators, unqualified Lombok configurations, arbitrary wrappers, unconfigured module aliases, query/header acceptance, advanced validation rules, and unknown consumer aliases may produce INCONCLUSIVE. Conservative uncertainty closes false-preservation paths; it does not establish complete ecosystem support.

Rust implementation can use this tested advisory/compiler-static baseline. A production no-gaps sign-off still requires independent source-bound Java formal certification and latency/peak RSS qualification on pinned real repositories. No deployment, commit, or Rust implementation was performed in this task.
