# TypeScript production implementation review — September 28, 2026

## Decision

**Do not accept the current “100% qualified / commercial pilot release” claim.** The public production command is connected to the new adapter, but several phase implementations are only partially connected to real extraction, some advertised verification methods have no production callers, and confirmed soundness defects can produce false preservation, missed changes, or runtime failures.

This review changed no production implementation. It added this report and a standalone reproducibility probe with its output under `scratch/`.

### Verification performed

- `npm run build`: PASS.
- `npm run test:production`: PASS, including all newly registered phase suites.
- Frozen `VerdictAuthority.ts` SHA-256: still `7bc9af6915eab2f1c4ad7ebf5e1e8181007021ad0c4328cdb30679dc0a0576bc`.
- Independent probes through real snapshot extraction and `ProductionVerificationCore`, plus isolated verifier/evaluator probes: confirmed defects below despite the passing phase suites.
- TypeScript compiler checks for optional-property assignability and removed property use establish counterexamples independently of the custom relation evaluator.
- This was a targeted TypeScript production audit, not the entire repository test suite, full formal proof, hosted security audit, or long-running heap profile.

Reproduce:

```powershell
node scripts/test-runtime/run-tsx.cjs scratch/typescript-review-2026-09-28.ts
```

Files:

- [Executable review probes](E:/sajimora-v32/scratch/typescript-review-2026-09-28.ts)
- [Captured probe results](E:/sajimora-v32/scratch/typescript-review-2026-09-28-results.jsonl)

The probes report observed behavior rather than encoding the current defects as desirable passing assertions. The production-core probes use real in-memory source snapshots and the default production adapter. Small helper probes are labeled separately in their output. `cliDeferral` applies the same verdict selection and policy function used by the public command; the probe does not invoke a Git-backed CLI checkout.

## Confirmed findings, ordered by severity

### R1 — [P1] Behavioral heuristics issue false F0_FORMAL preservation outside the proof kernel

**Locations:** [Operational evaluator:323](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptOperationalEvaluator.ts:323), [formal result:348](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptOperationalEvaluator.ts:348), [arithmetic rules:889](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptOperationalEvaluator.ts:889), [gate:190](E:/sajimora-v32/packages/core/src/sajimora/verification/ConservationGate.ts:190).

The operational evaluator creates `F0FormalEvidence` and labels its own results `F0_FORMAL`; these branches do not submit evidence to `CertifiedEvaluationOrchestrator`. Conservation checks evidence presence rather than independently proving the claim.

Confirmed counterexamples:

1. Parent `{ return x; }`, candidate `{ throw new Error("stop"); return x; }` produces `PRESERVED / F0_FORMAL` with `deadCodeElimination: true`. This reproduces through `ProductionVerificationCore`. The code searches the candidate statement array for `parentLiveReturn.parent`, an AST object from a different tree. The index is -1, so a throw before the return is classified as unreachable.
2. `(x + 1) + 2` to `x + 3` produces formal preservation, but at `x = 9007199254740992` the actual JavaScript outputs are `9007199254740994` and `9007199254740996`. The hardcoded reassociation is not valid for unrestricted JavaScript numbers.

Other preservation branches also rely on incomplete syntactic checks of catch/finally and identifier renaming rather than verified pure operational semantics. The two cases above alone invalidate the current formal claim.

**Required repair:** Immediately prevent these branches from emitting formal preservation until a restricted, independently verified operational profile is wired. Correct control-flow analysis, require sealed dependencies and admitted input domains, and verify proof artifacts against source. Add the counterexamples as rejection tests through the production core.

### R2 — [P1] Test deferral is authorized from one verdict even when the aggregate is UNKNOWN

**Locations:** [CLI selection:68](E:/sajimora-v32/scripts/sajimora/productionCommand.ts:68), [policy:288](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptPilotQualifier.ts:288).

The command selects the first behavioral verdict and asks whether runtime tests can be deferred. It does not pass the aggregate decision, all required obligations, test scope, or an explicit test allowlist. The qualifier accepts the existence of `f0Formal` as sufficient behavioral proof.

In the production throw-before-return probe, the aggregate is `UNKNOWN`, the behavior route is falsely formal-preserved, and the same policy used by the command returns `authorized: true`. Even after R1 is repaired, one legitimately preserved function cannot authorize deferring an unspecified runtime/integration suite covering other code.

**Required repair:** Deny deferral until a verified receipt covers the exact named checks and all their required obligations. Bind the authorization to aggregate/scope/property/profile, current revision/environment, and profile revocation policy. Do not select a sample verdict.

### R3 — [P1] Normal tsconfig projects crash on behavioral changes because target IDs disagree

**Locations:** [behavior target selection:36](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptOperationalEvaluator.ts:36), [project IDs:48](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProjectGraphBuilder.ts:48), [integrity check:168](E:/sajimora-v32/packages/core/src/sajimora/verification/ConservationGate.ts:168).

The evaluator prefers the candidate entity ID, but a provider obligation is checked against the parent entity ID. Configured project IDs include the snapshot ID, so parent and candidate IDs differ in ordinary comparisons.

**Reproduction:** A repository with `tsconfig.json: {}` and `f(x:number) { return x * 2; }` changed to `x * 3` throws `Target entity mismatch ... candidate::root::f.ts::f ... parent::root::f.ts::f` through the real production core.

**Required repair:** Use a consistent obligation target identity and verified parent/candidate correspondence throughout evaluation, provenance, and conservation. Add an end-to-end two-revision configured-project test, not equal-ID mock entities.

### R4 — [P1] Change fingerprints miss breaking edits, producing NOT_APPLICABLE

**Locations:** [signature serialization:589](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeCheckerSemanticAnalyzer.ts:589), [non-function cases:598](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeCheckerSemanticAnalyzer.ts:598), [skip unchanged:260](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProductionAdapter.ts:260).

Function signature text omits optional markers/default/rest distinctions. Variable declarations fall through to fingerprint `any` with an empty body; classes are represented by their names rather than their members. Unchanged signature/body fingerprints suppress obligations. Environment changes are not included in this trigger.

Confirmed real-source cases:

- `f(x?:number)` -> `f(x:number)` with unchanged body and consumer `f()` gives `NOT_APPLICABLE`, zero obligations.
- Exported `{ count: 1 }` -> `{ label: "ok" }` while a consumer reads `cfg.count` gives `NOT_APPLICABLE`. Independent TypeScript emits TS2339.
- `strict:false` -> `strict:true` with unchanged provider and `f(null)` consumer gives `NOT_APPLICABLE`.

**Required repair:** Fingerprint the complete supported semantic surface and dependencies/configuration; represent unsupported extraction as unknown rather than unchanged. Generate obligations from all relevant change triggers and preserve historical consumer requirements.

### R5 — [P1] JSX dispatch is connected but required extraction data is not

**Locations:** [JSX extraction:229](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeCheckerSemanticAnalyzer.ts:229), [default props:171](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptJsxSpecializer.ts:171).

JSX reference extraction passes `undefined` consumer context. Candidate entity extraction does not populate the specializer's `props` shape. The specializer defaults to empty props and attributes, so it has nothing to reject and returns compiler-static preservation.

**Reproduction:** `Button(props:{label:string})` -> `Button(props:{label:string;required:number})` with unchanged `<Button label='hi' />` is `PRESERVED / COMPILER_STATIC` at the JSX route with `attributesCount: 0`. Aggregate remains unknown; this is a false local compatibility claim, not an observed aggregate preservation.

**Required repair:** Extract and bind historical attributes/children/spreads and candidate contextual props under the qualified JSX environment. Missing context must be unknown. Test the actual extraction path, not hand-populated `candidateProps`.

### R6 — [P1] Overload mutation never reaches the new overload dispatcher

**Locations:** [identity classification:140](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProductionAdapter.ts:140), [early return:368](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProductionAdapter.ts:368), [late dispatch:514](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProductionAdapter.ts:514).

Changed overload fingerprints still become `AMBIGUOUS_IDENTITY`, causing an early unknown before dispatch. The analyzer also emits overload counts but not the `overloadSignatures` list expected by the new branch. Phase 4 tests construct overload descriptions manually and call the dispatcher directly.

**Reproduction:** Safe insertion of a string overload before an existing number overload makes all real production obligations unknown with `AMBIGUOUS_IDENTITY`; the phase test reports the helper's safe-insertion behavior as qualified.

**Required repair:** Implement declaration-group correspondence and full signature extraction before dispatch. Preserve unknown for genuinely ambiguous identity. Exercise the change detector and discovery pipeline in the acceptance suite.

### R7 — [P1] Conservation still permits discovered references to have no obligations

**Location:** [conservation predicate:119](E:/sajimora-v32/packages/core/src/sajimora/verification/ConservationGate.ts:119).

Discovered-reference counts are informational; success only compares generated obligations to verdicts. A probe passing one discovered reference, no obligations, and no verdicts returns `conservationSatisfied: true` and `silentDropsCount: 0`. R4's real-source cases exhibit the same gap.

The stricter `TypeScriptPilotQualifier.verifyCoverageCompleteness` helper is not called by the production core. Its simple reference/obligation count equality is not an adequate replacement either, because one reference can require multiple properties and provider obligations need not correspond one-to-one to references.

**Required repair:** Enforce an explicit coverage mapping from each relevant inventory/reference occurrence to required obligations or a verified not-applicable/boundary disposition, then separately conserve obligation verdicts. Independently verify discovery inventory.

### R8 — [P1] String-based type comparison is unsound and synthesizes compiler evidence

**Locations:** [assignability:281](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptCallCompatibilityEvaluator.ts:281), [property parser:333](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptCallCompatibilityEvaluator.ts:333), [return comparison:231](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptCallCompatibilityEvaluator.ts:231).

The evaluator splits type strings on union/property/function punctuation and removes optional markers. It is not a TypeScript assignability oracle or a bounded three-state relation engine. Unsupported forms fall through to false and are reported as violations rather than unknown. Diagnostic counts/codes are constructed by the evaluator rather than measured candidate-context compiler diagnostics.

Independent counterexamples:

- `{ a?: number }` -> `{ a: number }`: helper returns true; TypeScript rejects with TS2322.
- `{}` -> `{ a?: number }`: helper returns false; TypeScript accepts.

Return compatibility also compares against the entire old return type rather than actual downstream requirements, so compatible widening at a broadly typed consuming site can be over-rejected.

**Required repair:** Use actual frozen-consumer candidate-context compiler checking for S evidence, or a typed IR relation with verified admission and explicit unknown outcomes. Preserve optionality, nominal origins, nesting, variance, and contextual requirements. Keep formal normalization proofs separate from compiler support.

### R9 — [P1] Scope verification accepts exclusion of an actual barrel consumer; production does not invoke it

**Locations:** [barrel fixed point:277](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/ScopeIsolationEngine.ts:277), [production scope call:237](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProductionAdapter.ts:237).

The barrel loop permanently marks each barrel visited before the transitive exposure relation converges. With inventory order `consumer.ts`, `b1.ts`, `b2.ts`, `target.ts`, the chain `consumer -> b1 -> b2 -> target` fails to include the consumer in the reverse-consumer set. `verifyScopeIsolation` accepts a claimed exclusion of `consumer.ts` and returns `VERIFIED`.

Separately, the production adapter calls only `computeTargetScope` and appends its dynamic boundaries. It never calls `verifyScopeIsolation` or uses the verified scope to implement the claimed isolation. Thus the incorrect verifier is exposed/tested but not currently shown pruning this production pipeline.

**Required repair:** Compute a monotone fixed point or reverse graph traversal independent of file order; verify both revisions and all exclusions against sealed inventory. Integrate validated scope at the actual universe/closure boundary. Do not simply wire the current unsound helper.

### R10 — [P2] Traversal guard rejects valid relative imports

**Location:** [module traversal check:167](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/SealedCompilerHost.ts:167).

The guard calculates depth from the specifier alone instead of the importing file's directory. `src/nested/main.ts` importing `../../lib` is a valid in-repository path to `lib.ts`, but is rejected as traversal. The standalone sealed-host probe reproduces this.

**Required repair:** Resolve against the importer directory and enforce containment of the normalized result; retain actual escape rejection. Test both valid parent-directory imports and real root escapes.

### R11 — [P1] Claimed proof integrity and pilot qualification do not establish production safety

**Locations:** [proof verifier:85](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptPilotQualifier.ts:85), [cold/warm test:196](E:/sajimora-v32/packages/analysis/tests/sajimora/TypeScriptPhase8IntegratedPilotQualification.test.ts:196), [repeat test:221](E:/sajimora-v32/packages/analysis/tests/sajimora/TypeScriptPhase8IntegratedPilotQualification.test.ts:221).

`verifyProofIntegrity` only checks consecutive step numbers; it accepts `{ruleApplied:'NOT_A_REAL_RULE', premises:['false'], conclusion:'PRESERVED', stepIndex:1}`. It does not check rule semantics, premise truth, DAG connectivity, source binding, or target conclusion.

The production core/CLI do not call the qualifier's proof integrity, witness replay, coverage, cache, cancellation, or cold/warm checks. The only production qualifier call found is test-deferral authorization. Phase 8 tests compare a verdict to its shallow copy, stringify the same verdict twice, hash two identical hand-authored payloads for relocation, and clear a standalone Map for cache invalidation. They do not perform the claimed production executions.

**Required repair:** Replace purported qualification evidence with real sealed-repository/CLI replay, artifact tampering, cache/environment mutations, interruption during work, and cold/warm independent runs. Validate semantic proofs through the kernel. Reopen Phase 8 and the acceptance ledger's commercial promotion claim.

### R12 — [P2] The sealed compiler environment substitutes hardcoded library definitions

**Locations:** [synthetic declarations:138](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/SealedCompilerHost.ts:138), [source-file selection:66](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProjectGraphBuilder.ts:66), [program options:49](E:/sajimora-v32/packages/analysis/src/sajimora/languages/typescript/production/ProgramSetManager.ts:49).

Root `lib.d.ts` / `lib.es5.d.ts` are replaced with a short synthetic declaration string declaring `Object`, `Array`, `Promise`, and other globals as `any`. This is not the sealed TypeScript 5.9.3 standard-library environment. The project builder also includes every TypeScript file beneath a config directory rather than honoring its `files/include/exclude` root contract, and program construction does not enforce conversion diagnostics as a fail-closed environment boundary.

**Required repair:** Seal exact supported compiler library/dependency contents and effective config, honor real root selection and inheritance, and reject unsupported or invalid environments. Synthetic libraries may remain explicitly labeled test fixtures, not production compiler evidence.

## Phase wiring assessment

| Phase | Actual wiring observed | Review status |
| :--- | :--- | :--- |
| 0 | Production core, conservation and bridge connected | Partial; proof trust, coverage, and baseline contracts not satisfied |
| 1A | Project builder and sealed host connected | Partial; synthetic libs, valid import rejection, config root gaps |
| 1B | Scope computation invoked only for dynamic boundaries | Isolation verifier not integrated; verifier itself unsound |
| 2A | Call evaluator connected after F0 attempt | Connected but unsound string semantics and missed change triggers |
| 2B | Call evaluator invokes `normalizeTypeString` | Limited inline utility normalization; direct reducer tests do not establish full production conditional/indexed/template paths or formal admission |
| 3 | Non-call switch connected | Candidate member/heritage/callback data contracts incomplete; missing mutation detection |
| 4 | Dispatcher present behind metadata condition | Changed overloads return early; signature list not extracted |
| 5 | Native TS resolution plus symlink guard connected; custom monorepo evaluator behind context fields | `exportsMap/workspacePackages/projectReferences/isStaleDeclaration` are not populated by reference extraction; isolated helper tests overstate integration |
| 6 | JSX switch calls specializer | Historical attributes and candidate props absent; false local preservation reproduced |
| 7 | Operational evaluator connected | False formal claims and configured-project crash; block promotion |
| 8 | Deferral policy connected | Other qualification helpers are not runtime gates; deferral itself unsafe |

`TSR16`–`TSR19` in the existing semantic-rule file remain undecidable stubs. A new string reducer and passing standalone reduction tests do not, by themselves, complete the plan's formal IR normalization/verifier work.

## Hardcoding, leaks, and resource observations

### Confirmed hardcoding relevant to correctness

- Exact arithmetic expressions such as `(x+1)+2`, `x+3`, `x*2`, and `x+x` are recognized as preservation cases in production. Numeric counterexample above proves one rule invalid.
- Numeric-edge detection uses text inclusion and fixed witness inputs rather than an admitted general interpreter.
- Synthetic standard-library globals are hardcoded as `any`.
- Operational metadata defaults include `phase7-mock-repo` and parameter name `x`; unsupported missing metadata should be rejected, not filled with fixture-shaped assumptions.
- Compiler diagnostic counts are fabricated as 0/1 by heuristics, not captured from independent candidate checking.
- Public artifact targets are always reported at line 1 (`productionCommand.ts:116`), so this field is not the exact promised source location.

These observations concern implementation patterns and their consequences, not developer intent. Mock-based tests conceal the missing extraction contracts.

### Data and memory leak limits

- No direct outbound network calls or obvious embedded credentials were found in the inspected TypeScript production directory, verification core, and production command by source inspection and targeted pattern scans. This is not a repository-wide secret/dependency/security certification.
- The public command has snapshot cleanup in `finally`, and program/source caches are instance-owned rather than an obvious process-global retained cache. No confirmed persistent heap leak was established by this review.
- The planned whole-run resource/cancellation limits are not enforced by `ProductionVerificationCore`; the qualifier's cancellation wrapper has no production caller. `OperationalEvaluationOptions.maxExecutionSteps` is declared but not used to bound execution. Eager repeated program construction and retained source/evidence arrays can raise peak memory on large repositories.
- Therefore the reported interruption/memory/performance qualification is unverified. Run a long-lived repeated-query heap profile and real worker timeout/OOM/cancellation tests before claiming leak-free or bounded execution. Existing F0 kernel budgets do not automatically bound the outer production compiler/discovery pipeline.

## Recommended repair order

1. Disable unsafe behavioral formal promotion and runtime test deferral; correct target identity crashes.
2. Fix change detection and discovery-to-obligation coverage; preserve unknown for unsupported extraction.
3. Replace string heuristics with admitted contextual checks; populate candidate and historical contexts for non-call and JSX routes.
4. Repair and integrate overload correspondence, sealed environment/resolution, and scope verification.
5. Replace mock-only acceptance claims with real-source production/CLI regressions, independent oracle checks, proof tampering, actual resource/cancellation tests, and measured performance.
6. Requalify each profile at S/F separately and update the ledger only with that evidence. Keep all CI/runtime tests enabled meanwhile.

The existence of modules and passing fixtures demonstrates implementation work, but it does not demonstrate the completed production guarantees stated by the acceptance ledger.
