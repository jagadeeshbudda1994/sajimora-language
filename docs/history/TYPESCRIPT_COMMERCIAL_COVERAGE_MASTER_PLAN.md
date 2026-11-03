# SAJIMORA — TypeScript Commercial Coverage & Phased Engineering Master Plan

> **Revision:** September 26, 2026 — implementation contract after repository review.
> **Status:** Ready to begin Phase 0. Later phases require passing prerequisite gates.
> **Scope:** TypeScript compatibility and certification for a bounded commercial pilot; not a complete hosted SaaS launch plan.
> **Repository:** `E:\sajimora-v32`.
> **Frozen invariant:** `packages/core/src/sajimora/authority/VerdictAuthority.ts` SHA-256 remains `7bc9af6915eab2f1c4ad7ebf5e1e8181007021ad0c4328cdb30679dc0a0576bc`.

## 1. Decision and guarantees

Begin with Phase 0, not broad reachability pruning or advanced type reduction. This document defines implementation obligations and release gates; it does not certify an unimplemented system. Passing a finite campaign is necessary regression evidence, not a mathematical proof for all TypeScript programs.

The question is versioned and scoped: do parent consumers remain compatible with the candidate provider under a declared environment and semantic profile? Every result names the compared revisions, target, consumer scope, property, assurance, supported fragment, environment, and exclusions.

- **PRESERVED:** All required obligations in a verified complete scope have admissible formal proofs for the requested property. “All evaluable consumers passed” is insufficient when required consumers were omitted or remain unknown.
- **VIOLATED:** A validated incompatible consumer or operational counterexample exists in scope. Establish applicability and parent baseline validity. This does not claim that other consumers are complete or compatible.
- **UNKNOWN:** Required identity, discovery, resolution, semantics, evidence, or resources are insufficient. Include a stable reason code, affected scope, and remediation.
- **NOT_APPLICABLE:** No relevant obligations exist after verified discovery and trigger evaluation. This is not preservation and cannot justify test deferral.

`CONSUMER_TYPE` and `BEHAVIOR` are separate properties. Compiler compatibility cannot prove behavior preservation. Hashing establishes artifact identity, not semantic truth. Test deferral requires a valid formal receipt and an explicit mapping to the static checks it discharges. Compiler-only preservation, unknown, not-applicable, and type-only receipts for runtime checks cannot authorize deferral.

## 2. Calibrated repository baseline

The September 26 review ran `npm run test:production` successfully and the workspace-subpath suite successfully (5/5); the frozen authority hash matched. This is targeted baseline evidence, not a complete build/campaign qualification. The worktree contains modified and untracked implementation, so Git HEAD alone cannot identify the reviewed state. No general soundness claim follows from these tests.

| Existing component | Observed behavior | Planning consequence |
| :--- | :--- | :--- |
| `packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProductionAdapter.ts` | Attempts F0 first; stable non-call bindings can return compiler-static preservation; changed contexts can remain unknown | Test route and aggregate outcomes separately |
| Same adapter, static-call fallback | Required-argument count can be followed by compiler-static preservation without full argument/return-use checking in that branch | Foundational call specialization is mandatory |
| Same adapter, overload handling | Changed overload fingerprints can cause ambiguous identity | Separate declaration correspondence from overload-set evolution |
| Same adapter, behavior handling | Includes body comparison and a scalar-multiplication regex witness path | Audit and reject heuristic witnesses without verified applicability/replay |
| `packages/analysis/src/sajimora/languages/typescript/compatibility/TypeScriptSemanticRules.ts` | TSR0–TSR15 exist; TSR16–TSR19 have undecidable stubs | Rule presence does not establish production integration or F0 admission; utility types may already be reduced before reaching a stub |
| `packages/analysis/src/sajimora/compatibility/TypeScriptCompatibility.ts` | Contains richer call, overload, receiver, and predicate checks | Map/reuse the actual route with explicit trust assumptions |
| `packages/analysis/src/sajimora/certified/integration/F0ProofLane.ts` | Calls the certified orchestrator with execution bundles | Formal promotion needs complete independently checked evidence |
| `ProductionF0BundleProvider.ts` in that integration directory | Checks eligible identity and sealed PR0–PR5 inputs | Extend exact route-binding and tamper checks for new profiles |
| `packages/analysis/src/sajimora/languages/typescript/production/TypeScriptProductionF0Materializer.ts` | Narrow top-level declaration materialization | Non-call, overload, and JSX formal support requires materializer/admission/proof work |
| `packages/core/src/sajimora/verification/VerdictAuthorityBridge.ts` | Direct `PRODUCTION_CERTIFIER` decisions; compiler-static preservation blocks aggregate preservation; violations take precedence after conservation | It does not directly invoke frozen `VerdictAuthority`; document both policies |
| `packages/core/src/sajimora/verification/ProductionVerificationCore.ts` | Computes ledger status separately from bridge verdict | Reconcile empty/all-not-applicable and mixed-evidence statuses |
| `packages/analysis/src/sajimora/universe/RepositoryAnalysisUniverse.ts` | Contains `RepositoryAnalysisUniverseBuilder` | Use this actual file, not an assumed builder filename |
| Existing scope infrastructure | `extractor/ExportReachabilityAnalyzer.ts`, `certified/fragment/TargetScopedEnvelope.ts`, and scope tests exist | Audit/extend before introducing another subsystem |

The last row's paths are relative to `packages/analysis/src/sajimora`. Existing tests include `TypeScriptProductionVerification.test.ts`, `TypeScriptProductionAdversarial.test.ts`, `WorkspaceSubpathResolution.test.ts`, `TargetScopedClosureForensicAudit.test.ts`, and certified envelope/admission tests under `packages/analysis/tests/sajimora`. Existence does not imply that the requirements below already pass.

## 3. Certification contract

### 3.1 Evidence and aggregation

| Assurance | Permitted claim | Aggregate effect |
| :--- | :--- | :--- |
| `F0_FORMAL` | Only the property and scope independently verified by an admitted kernel/profile | Preservation eligible when all required obligations and aggregate gates pass |
| `COMPILER_STATIC` | Reproducible contextual compiler compatibility | Route-level type compatibility only; never silently becomes formal preservation |
| `WITNESS` | Replayed concrete counterexample under an admitted operational profile | Violation eligible only after validity, applicability, and baseline checks |
| `UNRESOLVED` | Boundary, incomplete discovery, invalid evidence, or budget exhaustion | Blocks preservation for affected required scope |

The production bridge is a summary layer with a named versioned policy, not an alias for the frozen authority. Preserve the source and gate of each decision. Do not manufacture legacy inputs to make the two paths appear equivalent. Keep the frozen file unchanged.

Required production decision order:

1. Reject corrupt, misbound, duplicate, missing, or unconserved evidence before semantic promotion.
2. Issue violation only for an independently accepted incompatible obligation. Unrelated unknowns may coexist and remain visible; do not claim global completeness.
3. Without a valid violation, any required unknown obligation or inventory/proof boundary makes the aggregate unknown.
4. Issue not-applicable only after verified absence of relevant obligations.
5. Issue preservation only when every required obligation has admissible formal evidence for the requested property and scope.

Frozen authority gate precedence remains unchanged even if stricter. Tests must show that an early-unknown legacy result is not relabeled as a frozen-authority violation by production aggregation. Ledger status, displayed verdict, CLI policy, and receipt must agree; empty/all-not-applicable ledgers cannot be `CERTIFIED_PRESERVED`.

A target-scoped result is not a repository-wide result. The aggregate manifest enumerates selected targets and unresolved inventory boundaries; broader claims require broader verified inventories.

### 3.2 Two promotion levels per feature

**S: compiler-static support** may report route compatibility with explicit assurance and aggregate unknown. **F: formal certification** requires:

- A versioned admission predicate and semantic rules with assumptions and exclusions.
- A route-specific producer/materializer for exact obligations and evidence.
- A verifier that checks sealed inputs and recomputes required relations; accepting a producer's success flag is forbidden.
- Verified discovery/coverage, identity, resolution, and scope certificates.
- Production end-to-end tests asserting property, assurance, route verdict, aggregate verdict, and conservation.
- Rejection tests for altered source/configuration, invalid proof steps, omitted obligations, wrong routes, stale revisions, and duplicate evidence.

Use versioned extensions of existing proof protocols. Do not call a new unsupported fragment existing F0. If it cannot be independently verified without changing the frozen authority, keep S support and mark F blocked until a compatible verifier design is specified and qualified. Never weaken admission to meet coverage targets.

Receipts bind repository identity; both content manifests/revisions; exact target declaration; consumer source blob and AST anchor; obligation ID; property/scope; environment/config/dependency hashes; resolver/parser/semantic/normalization/budget profiles; proof/coverage hashes; assurance; decision source; exclusions. Check exact consumer and target binding, not merely names or commits. Canonical proof payloads exclude timestamps, random ledger IDs, absolute checkout paths, and presentation metadata.

### 3.3 Independent discovery completeness

Conservation cannot catch a reference that was never discovered. Independently inventory all admitted files, declaration roots, references, import/re-export edges, and non-import semantic effects in scope. Map each potentially relevant occurrence to an obligation, justified not-applicable classification, or unknown boundary. Producer and verifier cannot share an unchecked filtered list as their only inventory source.

Fault-injection tests deliberately omit a file, call, type-only use, JSX use, re-export, dynamic boundary, or project. The verifier must reject the omission. Report inventory coverage separately from obligation conservation.

### 3.4 Change triggers and query boundaries

Discover changes from both sealed revisions, including declaration deletion/addition, moves/renames, body edits, dependency edits, declaration merging, and resolution/configuration/library changes. An unchanged target source file does not imply unchanged semantics. Recompute affected identities, scopes, and obligations when a semantic input changes; fingerprint equality alone cannot suppress evaluation.

Historical-consumer compatibility evaluates parent consumers even when candidate consumers are repaired or deleted. Candidate-only consumers belong to a separate candidate-build question and must not inflate historical coverage. A new provider with no historical consumers is not-applicable for that question only after complete discovery. Added/deleted projects, target renames, and provider/consumer changes in the same file require explicit composition/correspondence or unknown.

CLI/API requests must select a property and scope explicitly or use a documented versioned default. Unknown cannot have the same success/deferral semantics as preservation. Test all triggers through the real command path, including config-only and dependency-only changes that leave provider text unchanged.

### 3.5 Trust boundary review

Each F-profile review lists trusted parser/compiler operations, resolver/environment assumptions, canonical encoding, inventory logic, operational semantics, and proof verifier. For each new rule, record why admitted premises imply its conclusion, how recursion terminates, and how unsupported constructs are rejected. Differential tests supplement this review; they do not replace it. A verifier that merely repeats a producer decision through the same unchecked shortcut is insufficient.

Use repository-consistent deterministic identities and canonical encodings. Any schema/ruleset change must define version negotiation, old-receipt replay policy, and profile revocation; silently interpreting an old proof under new rules is forbidden.

## 4. Environment and resource boundaries

### 4.1 Initial pilot profile

- Exact TypeScript pin `5.9.3` and compiler artifact hash. Other versions need separate qualification.
- Record exact Node/package-manager versions and dependency contents in Phase 0; broad `>=` ranges are not certified environments.
- Start with `strict: true`; record effective `strictNullChecks`, `strictFunctionTypes`, `exactOptionalPropertyTypes`, and `noUncheckedIndexedAccess`. Initially admit the latter two disabled; qualify enabled variants separately. Unsupported combinations are unknown.
- Start with tracked `.ts` and sealed declaration dependencies under one pinned relative-ESM module/resolution profile. Phase 0 records exact effective settings before Phase 1 entry.
- Add `.tsx` in Phase 6. JavaScript/checkJs, arbitrary transformers/plugins, decorators, unsealed generated files, arbitrary CommonJS mutation, and open dynamic resolution remain excluded until separately qualified.
- Seal standard libraries, external declarations, package manifests, and inherited config. A lockfile without verified dependency contents is insufficient.
- No install scripts, arbitrary repository code execution, network fallback, or user compiler plugins during analysis. Missing contents yield unknown.
- Treat configuration/dependency changes as semantic changes. Unrepresentable historical-consumer composition yields `ENVIRONMENT_COMPOSITION_UNSUPPORTED`, never silent local dependency substitution.

### 4.2 Initial engineering resource profile

These are proposed limits, not measured capability claims. Version them and invalidate affected caches when they change.

| Resource | Initial limit | Exceedance |
| :--- | :--- | :--- |
| Reduction nesting | 64 | `TYPE_DEPTH_EXCEEDED` |
| Mapped keys/template alternatives per reduction | 256 | `TYPE_EXPANSION_EXCEEDED` |
| Relation steps per obligation | 10,000 | `RELATION_BUDGET_EXCEEDED` |
| Sealed scope files / edges | 10,000 / 100,000 | `SCOPE_BUDGET_EXCEEDED` |
| Single source/config artifact | 5 MiB | `ARTIFACT_SIZE_EXCEEDED` |
| Worker process memory | 4 GiB | Resource failure; no partial certificate |
| Cold comparison wall time | 120 seconds | Operational timeout; no preservation receipt |

Deterministic operation budgets govern semantic results. Wall-clock/OOM aborts are operational outcomes and may vary by machine. Neither implies compatibility. Check product size before expansion. Test limit-minus-one, limit, and limit-plus-one; cancellation must not leave reusable partial evidence.

Pilot performance qualification: recorded dedicated 4-vCPU/8-GiB worker, corpus tiers of 100/1,000/10,000 admitted files, at least 20 measured comparisons per tier, explicit cold/warm cache definitions, all samples retained. Initial targets: cold p95 <=120 seconds, warm p95 <=30 seconds, process peak <=4 GiB. Failure narrows advertised tiers or blocks release; it cannot weaken semantic gates. Advertise measured results only.

## 5. Oracle and coverage protocol

### 5.1 Case-B static oracle

1. Seal both snapshots and compiler environments; retain seed and complete input manifests.
2. Establish parent validity. Initially require a clean admitted baseline; baseline errors yield `BASELINE_INVALID`, reported separately and excluded from compatibility-accuracy denominators.
3. Freeze parent consumer bytes, call arguments, contextual requirements, and downstream uses. Compose with candidate provider and its required dependencies using an explicit ownership/overlay manifest. If provider/consumer overlap cannot be composed soundly, report unknown rather than silently editing the consumer.
4. Use an independent full-program diagnostic harness with pinned TypeScript. Do not derive expected results by invoking Sajimora relation rules. Include affected downstream contexts, not only the changed declaration.
5. Report actual candidate-tree build results separately. Simultaneous consumer repair must not hide a historical-consumer break.
6. Classify compatible/incompatible only for valid scoped oracle cases. Resolution failure, invalid composition, baseline error, and timeout are separate outcomes, not automatic violations.
7. Preserve raw diagnostics, manifests, source, expected relation, and minimized mismatch artifacts. Deduplicate semantic cases instead of inflating counts with repeated seeds.

The compiler harness is independent of custom relation rules but may share parsing/resolution infrastructure. Disclose that correlated trust. Add hand-reviewed semantic goldens, metamorphic tests, independent inventories, and proof mutation tests. Compiler agreement alone is not formal soundness.

### 5.2 Behavioral oracle

Compiler diagnostics cannot label behavioral equivalence. Use a specified restricted interpreter/operational verifier with explicit values, effects, exceptions, and numeric semantics. Executions can validate a concrete violation; sampled executions cannot prove universal preservation. Do not execute untrusted repository code in the analysis process.

### 5.3 Matrix, metrics, and thresholds

Extend the existing `scripts/campaign/typescript_readiness_taxonomy_v1.json`, `typescript_commercial_readiness_matrix_v1.md`, `generate_typescript_readiness_campaign.ts`, and `run_typescript_caseb_coverage_campaign.ts`. Synchronize their versioned contracts rather than inventing an unrelated taxonomy.

Each promoted feature needs compatible, incompatible, expected-unknown, malformed-evidence, and budget-boundary cases. Cover every feasible pair of admitted dimension values and named high-risk triples: generics/overloads/contextual return; JSX/spread/callback; aliases/exports/project references; parse failure/entry-point consumer/pruning; provider change/consumer repair/historical replay. Record infeasible combinations and reasons.

Report raw counts and denominators per feature/property/assurance and aggregate level: independent inventory, discovered references, expected/discharged obligations, baseline-invalid cases, oracle failures, expected/unexpected unknowns, false preserved, false violated, proof-rejection outcomes, throughput, and resources.

Required gates: zero known false preserved, zero known false violated, zero omitted required references, zero accepted invalid proofs, and zero unexpected unknowns on mandatory admitted fixtures within budgets. Unsupported/over-budget cases have a separate expected-unknown matrix. At least 50 distinct adversarial cases per promoted feature family is a regression floor, not a proof; all named obligations and feasible pairwise requirements remain mandatory.

Real-repository comparisons provide external-validity evidence with sealed revisions, dependency inputs, selection criteria, and failures. Passing examples outside a profile do not expand its certification claim.

## 6. Phase dependencies

| Phase | Deliverable | Prerequisites | Ceiling until F gate passes |
| :--- | :--- | :--- | :--- |
| 0 | Baseline, aggregation/evidence contract, oracle, acceptance ledger | None | Existing verified profiles only |
| 1A | Minimal sealed resolution and independent inventory | 0 | No new pruning |
| 1B | Proved target-scope isolation | 1A | Unknown on unproved disjointness |
| 2A | Foundational call/context checks | 0, 1A | Compiler-static |
| 2B | Finite type reduction | 2A | Compiler-static |
| 3 | Non-call contextual specializers | 1B, 2A; 2B for utility types | Compiler-static |
| 4 | Overload correspondence and dispatch | 2A; 2B for reduced/generic cases | Compiler-static |
| 5 | Broader sealed monorepo resolution | 1A, 1B | Individually qualified profiles only |
| 6 | Restricted React TSX semantics | 2B, 3, 4; 5 for workspace cases | Compiler-static |
| 7 | Restricted operational behavior | 0, 1A, 1B and valid identity | Witness-only until preservation proof passes |
| 8 | Integrated pilot qualification | Every advertised feature phase | No unsupported promotion |

Default implementation follows this order. Phase 7 is optional for a type-only pilot. Phases 5/6 may be excluded for a narrower pilot, with explicit exclusions. Prerequisite failures block dependent promotion. Dates and percentage targets never substitute for evidence.

Prerequisite completion means the infrastructure and S-level acceptance needed by the dependent phase are complete. F promotion additionally requires F-qualified evidence for every transitive proof dependency. This permits compiler-static development without pretending its unresolved formal dependencies have passed.

### Feature disposition and non-goals

The campaign taxonomy remains the exhaustive planning inventory. Every taxonomy value needs an explicit supported profile or an expected-unknown/excluded disposition in Phase 0; an item absent from the pilot is not implicitly supported. Initial dispositions include:

| Surface | Planned disposition |
| :--- | :--- |
| Direct calls, primitive/literal/union/object relations | Phase 2A only where actual production integration and admission are verified |
| Finite utilities, mapped/indexed/conditional/template types | Phase 2B restricted reductions; other forms unknown |
| Property reads/writes, type uses, callbacks, static aliases | Phase 3 context-specific support |
| Inheritance/implementation and member overrides | Phase 3 admitted nominal/structural obligations |
| Overload mutation | Phase 4; ambiguous correspondence remains unknown |
| Workspace aliases, exports/imports, project references | Phase 5 individually qualified profiles |
| JSX | Phase 6 restricted function components |
| Getters/setters | Phase 3 type-use obligations only; effectful behavior excluded from Phase 7 |
| Private fields, constructors, enums, namespace/declaration merging | No blanket promotion; existing routes must qualify individually, otherwise explicit unknown |
| Ambient/global augmentations | Always considered in scope/environment safety; new mutation certification deferred unless separately qualified |
| Decorators, tagged templates, dynamic indexed calls, runtime reflection | Deferred; explicit unknown where relevant |
| Arbitrary HOCs, polymorphic/generic JSX, open spreads | Deferred beyond initial Phase 6 |
| Async/effects, general loops/recursion/divergence | Deferred beyond initial Phase 7 |

Unresolved feature families stay visible in the published matrix and unknown-rate report. Supporting one provider form does not automatically support all its consumer contexts, mutations, or resolution topologies.

### Phase 0 — Baseline and certification contracts

**Implementation:** Capture the reviewed content manifest, dirty-worktree state, exact toolchain, commands/logs, and expected route/aggregate results. Map CLI -> production core -> adapter -> materializer -> certified orchestrator/verifiers -> production bridge; document legacy paths separately. Reconcile misleading comments and status mappings without changing frozen authority.

Implement Section 3 contracts, independent oracle, and an acceptance ledger before new feature successes. Audit existing body-identity and multiplication evidence: regex matches alone establish neither binding nor executable reachability nor the claimed output. Reject/disable heuristic witnesses without replayable admitted counterexamples. Check unchanged bodies with changed globals, closures, dependencies, or configuration.

**Mandatory fixtures:** Empty/all-not-applicable ledgers; compiler-only/formal-only preservation; mixed assurance; unknown plus valid violation; unknown plus forged violation; missing/duplicate obligations; stale/wrong-consumer proof; identical body with changed dependency; multiplication in comments, strings, dead branches, and altered operand expressions.

**Exit:** Baseline manifest and command results recorded; authority hash passes; ledger/receipt/CLI decisions agree; unsafe witness promotion blocked; discovery fault injection and oracle tests run; each phase has named implementer/reviewer and a fixture-to-requirement ledger. Production smoke tests alone do not establish certification.

### Phase 1A — Minimal sealed environment and inventory

**Implementation:** Extend `SealedCompilerHost.ts`, `TypeScriptProjectGraphBuilder.ts`, universe builder, certified closure producers/verifiers, and repository inventory. Initially qualify relative named/default/type-only imports, explicit re-exports, and finite export-star chains. Trace all source/config/dependency reads from immutable contents. Verify both revisions independently.

Receipts record importer, specifier, usage mode, effective options, consulted manifests, successful/failed lookup candidates, selected file/content, conditions, and resolver version. Negative lookups matter: adding a file can change resolution without changing its importer. Cache keys include snapshots, complete environment/ruleset profiles, and lookup dependencies.

**Mandatory fixtures:** Missing import; cycle; collision; type-only/declaration dependency; changed manifest/config; added higher-priority lookup file; untracked local import satisfier; omitted project/file/reference; case collision; path traversal; malformed/cyclic config inheritance.

**Exit:** Independent inventory and receipts cover all relevant reached edges/reads; no filesystem/network leakage; unsupported edges are explicit unknowns; evidence replays in a fresh process and relocated checkout.

### Phase 1B — Scope isolation with non-interference proofs

**Implementation:** Audit existing reachability/envelope/admission/closure logic before extending it. Scope includes target forward dependencies, all reverse consumers in the declared root inventory, and ambient/global/augmentation effects. Model dynamic edges conservatively. Prove scope and exclusions in both revisions.

No incoming imports does NOT imply no outgoing consumer uses: an entry point can import the target while nobody imports the entry point. A parse-failed/unresolvable file cannot be excluded merely because no reached module targets it. If its outgoing uses or global effects cannot be ruled out, retain an unknown boundary. Uncertainty is not absence.

Exclusion evidence binds contents/inventory, root policy, both revision graphs, forward/reverse checks, and ambient-effect checks. A smaller selected project scope may exclude other projects only through a declared supported isolation contract and corresponding label. Directory distance or missing symbol-name text is insufficient.

**Mandatory fixtures:** Unimported entry-point consumer; parse-failed potential consumer; ambient augmentation outside target directory; unresolved alias; dynamic consumer; barrel cycle; rename/move; added/removed project; candidate-only new edge; malformed file provably outside an isolated sealed root; tampered exclusion evidence.

**Exit:** Unsafe exclusions rejected; safe scoped cases retain complete inventories; local results remain visible when broader aggregate is unknown. Do not promise that all unrelated-looking dynamic files can be ignored.

### Phase 2A — Foundational call compatibility

**Implementation:** Replace arity-only fallback success with candidate-context evaluation. Reuse existing compatibility/relation engines through documented contracts. Check frozen arguments; optional/rest/spread arity; receivers; type arguments/constraints; contextual callbacks; return use/downstream narrowing; predicates/assertions. Unsupported inference/callable forms remain unknown.

The candidate must accept actual historical arguments, and its result must satisfy actual historical use. Signature widening/narrowing alone is not a violation. Unused returns need no invented downstream requirement. Distinguish strict function assignment from compiler method variance rules.

**Mandatory fixtures:** Same arity/incompatible argument; safe parameter widening; safe return narrowing; unsafe consumed return change; unused return change; required argument; finite tuple spread; optional/rest transitions; detached receiver; callback variance; predicate removal; explicit/inferred bounded generic; any boundary.

**F work:** Route-bound materialization, admitted call relations, verified coverage/obligations, proof producer/verifier changes, and production aggregate tests. Adapter success alone cannot complete F.

**Exit:** Unsupported calls cannot receive arity-only preservation; named fixtures, oracle comparisons, and malformed-proof tests pass with explicit S/F distinctions.

### Phase 2B — Finite type reduction

**Implementation:** Extend IR extraction and TSR16–TSR19 with normalization derivations, provenance, modifiers, and budgets. Apparent types or compiler-normalized shapes alone are not formal proofs.

Initial forms:

- Finite mapped literal keys and `Pick`, `Omit`, `Record`, `Partial`, `Required`, `Readonly` only when definitions and inputs reduce under the profile. Preserve optional/readonly modifiers and string/number/symbol key distinctions.
- Known-member indexed access and finite key unions when every alternative is checked. Open index signatures initially remain unknown.
- Ground non-distributive conditional reduction with a verified condition relation. Distributive forms, unresolved infer, open parameters, recursive conditionals, and utilities needing those steps initially remain unknown.
- Finite literal template products within budgets. Open patterns and unqualified intrinsic transformations remain unknown.

**Mandatory fixtures:** Optional/readonly transitions; missing/union keys; never/any boundaries; distributive versus wrapped conditional; modifier-erasure attack; unsupported key remapping; budget edges; equal reduced shapes from different declaration origins; shadowed utility definitions.

**F work:** Independently verify normalization and provenance before relation proofs. Unsupported IR cannot bypass admission through canonical equality.

**Exit:** Zero unexpected unknowns on mandatory admitted fixtures within budgets, not every finite TypeScript expression. Unsupported cases retain explicit reproducible classifications.

### Phase 3 — Non-call contextual specializers

**Implementation:** Separate import/re-export binding, property read, write, read-modify-write, type reference, function assignment/callback, and heritage contexts. Member existence is insufficient. Reads check downstream use; writes check actual value and writability; compound operations check both. Getter/setter typing does not prove runtime effects. Type references require surrounding obligations, not name survival.

Heritage checks required/abstract members, visibility, nominal private/protected origins, overrides, and applicable constructor constraints. Admit local destructuring/alias tracking only for explicitly static forms; escapes/dynamic forms stay unknown.

**Mandatory fixtures:** Safe narrowed read versus unsafe write; readonly mutation; removed setter/property; receiver narrowing; safe sibling addition; required interface addition; private-origin mismatch; callback variance; destructuring alias; surviving import with broken call.

**F work:** Context-specific materialization, admission, obligations, and proofs; distinct binding and usage coverage.

**Exit:** Usage-specific oracle and proof-rejection tests pass. Binding evidence cannot discharge call, property-use, or behavior obligations.

### Phase 4 — Overload correspondence and dispatch

**Implementation:** Separate stable declaration-group identity from overload-set changes. Use sealed correspondence, not overload ordinal alone; ambiguous split/merge/move remains unknown. Retain parent selected-signature evidence, then replay candidate selection for frozen arguments and contextual inference. Verify receiver, applicability, inferred types, return use, and predicates. Do not expose implementation signatures as public overloads.

A changed selected overload/return type is violated only when historical usage fails. Implementation body changes create separate behavior questions even with unchanged overload declarations.

**Mandatory fixtures:** Safe insertion; unsafe hijack; safe reorder; changed return still acceptable; broken downstream return use; literal specialization; union with no valid overload; contextual generic inference; implementation-only change; ambiguous correspondence.

**F work:** Verified declaration correspondence, applicability/order/selection evidence, and call-context proofs. Unsupported inference/selection remains unknown, not guessed dispatch.

**Exit:** Zero false preserved and false violated in the admitted matrix; S/F route and aggregate assertions pass independently.

### Phase 5 — Broader sealed monorepo topology

**Implementation:** Qualify separate batches: paths/baseUrl/config inheritance; workspace packages; exports/imports/self-reference; conditional import/require/types/default resolution; project references and sealed declaration outputs. Qualify workspace manifest formats individually; build-tool branding is not resolution semantics.

Respect pinned module-resolution modes and ordered conditions. Trace negative lookups, extension substitution, package versions/boundaries, null exports, and patterns. `dist` -> `src` heuristics are not certified semantics without independently verified mappings. Untracked dependencies/generated declarations require sealed manifests; never rebuild missing declarations from arbitrary local state.

**Mandatory fixtures:** Condition-order error; import/require and types/default divergence; forbidden subpath; wildcard collision; alias precedence; renamed/duplicate workspace names; project cycle; symlink escape; stale declaration; lockfile/config-extends changes.

**F work:** Resolver-profile verifiers and scope-proof invalidation; recompute reverse consumers when resolution changes.

**Exit:** All consulted inputs have provenance; replay/oracle matches per qualified profile; unsupported topologies remain unknown. No arbitrary-monorepo claim.

### Phase 6 — Restricted React TSX

**Implementation:** Pin exact React declarations and JSX settings. Begin with statically resolved function components and concrete prop objects. Derive props from actual JSX rules, including children and admitted managed attributes, not a plain object comparison alone.

Preserve spread order/overrides, optional keys, required children, contextual callbacks, and key/ref semantics. Initially exclude generic components, HOCs, class components, polymorphic `as`, custom JSX runtimes, and open dynamic spreads unless separately qualified. Render props require admitted callback rules.

**Mandatory fixtures:** Missing prop; safe optional addition/widening; spread/explicit override in both orders; optional spread missing required key; children arity/type; invalid callback; key/ref; unsupported managed attributes/generic/HOC; qualified barrel import.

**F work:** JSX admission and obligations, sealed React declarations, verified prop construction and contextual proofs.

**Exit:** S/F gates independently pass for the restricted profile; prop synthesis cannot erase spread order, special attributes, or contextual typing.

### Phase 7 — Restricted operational behavior

**Implementation:** Specify observable return, exception, termination, and effects. Initially admit pure synchronous functions with sealed dependencies, excluding getters/proxies, external state, async/generators, eval/reflection, and unmodeled calls. Specify JavaScript numeric semantics (NaN, signed zero, infinities, rounding) or require proved bounded exact-integer preconditions; never silently use mathematical integers.

Binding-preserving AST alpha-normalization proves only an admitted equivalence in an unchanged semantic environment. Preserve bindings, evaluation order, literals, directives, and observable names. Shorthand properties, name reflection, eval, and captured state require exclusion or explicit rules. Comment/whitespace normalization must preserve parsing and semantic directives.

Initial outcomes: verified normal return and unconditional terminal throw. Model try/catch/finally or exclude them explicitly. General divergence is deferred; unsupported loops/recursion yield unknown. Throw introduction is violated only for an applicable input/consumer whose parent satisfies the contract and candidate differs.

**Mandatory fixtures:** Shadowing/capture rename; shorthand rename; unchanged body/changed dependency; internally caught throw; finally overriding return; unreachable throw; numeric edges; false regex witness; arithmetic edit with same result; unsupported loop.

**F work:** Restricted operational proof rules and independent witness replay. Sampled executions cannot establish universal preservation.

**Exit:** Valid counterexamples replay, false witnesses reject, admitted equivalences have formal end-to-end proofs, unsupported effects/termination remain unknown.

### Phase 8 — Integrated pilot qualification

**Implementation:** Publish a versioned manifest of completed pilot profiles. Run integrated CLI/artifact, proof, oracle, cache, clean replay, and performance gates. Exercise actual user entry points and publish unsupported combinations and unknown rates.

**Mandatory fixtures:** Relocated replay; compiler/dependency/options cache invalidation; wrong repository/same symbol; removed proof node; altered witness; omitted coverage; cold/warm equivalence; cancellation/crash; repeated input determinism; type-only receipt denied runtime test deferral; not-applicable denied deferral.

**Exit:** All Section 8 release gates pass for advertised scope. A narrow paid pilot is permitted; a hosted enterprise launch additionally requires its own completed plan for tenant isolation, repository access/secrets, retention/deletion, authorization, incidents, availability, and support. Language coverage does not certify those operations.

## 7. Per-phase acceptance ledger

Create a versioned execution ledger in Phase 0. Before each phase starts, fill its record; these are future deliverable requirements, not claims of existing artifacts.

| Field | Required content |
| :--- | :--- |
| Accountability | Phase/feature, named implementer, independent reviewer |
| Baseline | Content manifests, revisions, dirty-worktree manifest, exact toolchain |
| Admission | Machine-readable profile, exclusions, expected-unknown families |
| Integration | Producer, verifier, materializer, adapter, aggregate/CLI route, cache changes |
| Expected output | Property, assurance, local/aggregate verdict, receipt, CLI behavior |
| Fixture mapping | Requirement ID -> positive, negative, unknown, tamper, composition, budget cases |
| Proof contract | Assumptions, derivations, remaining trusted components |
| Commands | Registered executable package/CI commands; pending ones explicitly labeled |
| Evidence | Logs, oracle artifacts, inventory/conservation counts, mismatches, resource samples |
| Promotion | S/F status, reviewer findings, exclusions, rollback profile/version |

Acceptance must exercise production entry points and verifier rejection paths. Resolve findings before promotion; author assertion or unit-rule success alone is insufficient.

## 8. CI, release, and rollback

Preserve and run existing baseline commands as applicable:

```powershell
npm run build
npm run test:core
npm run test:production
node scripts/test-runtime/run-tsx.cjs packages/analysis/tests/sajimora/WorkspaceSubpathResolution.test.ts
npm run test
Get-FileHash -Algorithm SHA256 packages/core/src/sajimora/authority/VerdictAuthority.ts
```

Phase 0 records broader baseline failures rather than assuming all these commands pass. A failure is pre-existing only with reproducible baseline evidence. Register new commands for inventory/scope fault injection, oracle campaigns, profile-specific proofs, receipt replay/tampering, JSX, operational witnesses, and performance. Unregistered commands must not be presented as runnable.

Every formal release requires:

1. Frozen hash equality, successful build/regressions, no unexplained relevant failures.
2. Independent discovery completeness and conservation, exact obligation/property/scope binding.
3. Admitted proofs and verifier rejection tests; no compiler-only or hash-only formal promotion.
4. Zero known false preserved/false violated on mandatory fixtures and qualified campaigns; any mismatch blocks the affected profile.
5. Expected-unknown coverage and zero unexpected unknowns within mandatory admitted/budgeted fixtures.
6. Deterministic canonical proof payloads across fresh processes, cold/warm runs, and relocated checkouts; presentation metadata may differ.
7. Complete environment seals and cache invalidation for all semantic inputs, including negative resolution dependencies.
8. Replayable receipts and tamper rejection; aborts cannot produce usable partial certification.
9. Measured performance targets for advertised tiers; unsupported combinations excluded.
10. Explicit receipt/property/profile-bound test-deferral allowlist, never a blanket skip-CI policy.

On a soundness mismatch: quarantine the profile, invalidate affected cached certifications, retain/minimize evidence, add a regression, and default affected decisions to unknown until repaired and requalified. Revocation must make old receipts ineligible for new deferral decisions; retain historical receipts unchanged. Roll back only to a profile whose inputs and assumptions still qualify.

## 9. Review-gap traceability and start condition

| Review gap | Resolution |
| :--- | :--- |
| Compiler versus formal evidence | Section 3; S/F gates; per-phase proof work; bridge/legacy distinction |
| Unsafe parse-failure exclusion and late resolution | Phases 1A/1B; reverse consumers and ambient effects; no incoming-edge shortcut |
| Missing foundational production call checks | Phase 2A before advanced reductions/overloads/JSX |
| Signature difference treated as breakage | Usage-specific obligations in Phases 2A, 3, 4 |
| Undefined oracle/mismatch criteria | Section 5; frozen consumers, baseline validity, independent harness, denominators |
| Unbounded finite reductions | Section 4.2 and Phase 2B; budgets and expected unknowns |
| Overbroad JSX/behavior claims | Phases 6/7 restricted profiles and explicit exclusions |
| Missing commercial/discovery gates | Sections 3.3, 7, 8; fault injection, replay, performance, deferral, rollback |
| Baseline confused with certified coverage | Section 2 separates observed code/tests from required future evidence |
| Potential duplication of existing systems | Sections 2/5 require extension of current scoping and campaign infrastructure |

**Start condition:** Begin Phase 0 now. Before later phase coding, require passing prerequisite acceptance records and specified admission, expected verdicts, evidence routes, and mandatory fixtures. S-level implementation may proceed while F remains blocked, but formal commercial claims and test deferral cannot. Never trade an unresolved soundness finding for coverage or delivery targets.
