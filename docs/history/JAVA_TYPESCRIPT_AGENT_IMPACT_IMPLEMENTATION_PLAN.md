# Java → TypeScript consumer impact: implementation plan

Status: implementation plan, 2026-10-01. No cross-language feature is claimed as implemented by this document.

## Product contract

When a coding agent changes Java backend code, Sajimora compares an immutable parent revision with an immutable candidate snapshot, identifies changed HTTP request/response contracts, follows each contract to TypeScript clients and consumer sites, and emits machine-readable evidence and repair hints. The agent edits code and reruns Sajimora. The result is **advisory**: `LIKELY_VIOLATED`, `LIKELY_PRESERVED`, `INCONCLUSIVE`, or `ANALYSIS_ERROR`. It must never be represented as F0 certification or permission to skip tests. A source change with no observed contract change can still alter business behavior; the report must say which property it assessed.

First supported vertical slice: a monorepo containing Java Spring MVC controllers, a pinned Jackson bean-serialization profile, explicit DTOs, and TypeScript `fetch` callers or explicitly configured thin HTTP-client wrappers whose URL and response type or Zod decoder can be resolved statically. Choose one real small fixture repository, pin its parent commit, and include a candidate that changes a DTO's *serialized* field name/type/nullability. Do not implement a generic Java/TypeScript type isomorphism. Expand framework profiles only after the first end-to-end link works.

### Current code to reuse, and boundaries

| Existing component | Reuse | Limitation |
|---|---|---|
| `packages/analysis/src/sajimora/snapshots/{GitRepository,GitObjectReader,SnapshotFilesystem}.ts` | Git object identity, changed paths, sealed file bytes | Production CLI currently compares commits; IDE edits may be uncommitted. Avoid an implicit `HEAD` assumption. |
| `scripts/sajimora/productionCommand.ts` and `scripts/sajimora/cli.ts` | CLI conventions and artifact writing | Current production command instantiates `TypeScriptProductionAdapter`; do not route mixed-language analysis through it or alter F0 authority. |
| `packages/analysis/src/sajimora/advisory/JavaImpactAnalyzer.ts` | Java source inventory, class/member changes, same-language evidence | No HTTP endpoint or Jackson wire semantics. Its `LIKELY_PRESERVED` is not a cross-language result. |
| `packages/analysis/src/sajimora/advisory/TypeScriptImpactAnalyzer.ts` and `RepositoryRevisionAnalyzer.ts` | TypeScript project/consumer analysis and bounded sealed selection | Follows TS imports, not HTTP links to Java. It cannot take a Java DTO as a TS provider directly. |
| `packages/analysis/src/sajimora/languages/java/programs/JavaBuildModelExtractor.ts` | Java module ownership/dependency context | Build metadata alone does not establish runtime endpoint mapping. |
| `packages/analysis/src/sajimora/languages/typescript/production/{SealedChangeInventory,ProgramSetManager}.ts` and `packages/analysis/src/sajimora/languages/typescript/programs/TypeScriptProjectSelector.ts` | Changed-file selection and project ownership concepts | Compiler programs must be bounded/released; these are not a ready cross-language index. |
| `packages/analysis/src/sajimora/advisory/{AdvisoryReport,JavaTwoPanelReport}.ts` | Presentation patterns | Make a new versioned JSON contract; do not call the cross-language result certified. |

`F0_PRODUCTION_REFACTOR_ASSESSMENT_2026-09-30.md` records Java–JSON–TS as unimplemented. The existing Java `JavaProofChecker`/`JavaPerConsumerCertification` route is quarantined from production F0 promotion. Keep the new path under `advisory`; do not register cross-language results with `ProductionVerificationCore`, `AcceptedEvidence`, or `VerdictAuthorityBridge`.

## Architecture and exact data flow

```text
parent Git commit + candidate committed tree OR sealed working-tree capture
  → changed-file inventory and project ownership
  → Java endpoint/DTO inventory for both revisions
  → Jackson-profile wire contracts and change set
  → TypeScript HTTP-client inventory for both revisions
  → exact endpoint links + unresolved-link inventory
  → TS consumer graph, decoder/type checks, before/after diagnostics
  → cross-language findings + completeness accounting
  → versioned JSON on stdout / atomic output file
  → coding agent repairs files and reruns
```

Use repository-relative POSIX paths in artifacts. Bind every result to repository ID, parent commit SHA, candidate snapshot ID, configuration/toolchain fingerprints, source-file SHA-256, and schema/profile versions. Internal compiler/AST objects never appear in JSON. Sort arrays and use deterministic IDs derived from stable identities, not timestamps/random values.

Recommended new directory: `packages/analysis/src/sajimora/cross-language/`. Suggested modules below are new files, not existing APIs:

| Module | Responsibility |
|---|---|
| `CrossLanguageContracts.ts` | Versioned DTOs for snapshot identity, endpoint, wire shape, link, consumer finding, evidence, blocker, summary. |
| `CrossLanguageSnapshotPair.ts` | Capture/validate parent and candidate bytes; diff paths; reject unsafe paths, duplicate paths, unreadable or changed-during-capture files. |
| `JavaHttpEndpointExtractor.ts` | Java framework-specific route and DTO extraction; start with Spring MVC. |
| `JacksonWireShapeExtractor.ts` | Resolve effective serialized properties from getters, public fields, records, annotations and pinned mapper visibility; extract required/nullable shapes and codec blockers. |
| `TypeScriptHttpClientExtractor.ts` | Recognize supported `fetch` calls and manifest-declared thin wrappers, route constants, response type assertions, and Zod parse points. |
| `EndpointLinker.ts` | Match method + normalized route segments + service/base URL identity with explicit provenance; retain route constraints. |
| `WireCompatibility.ts` | Compare directional request/response wire contracts and emit field-level counterexamples or uncertainty. |
| `TypeScriptConsumerTracer.ts` | Follow linked response values into imports, property access, destructuring, return/assignment/call sites. |
| `CrossLanguageImpactAnalyzer.ts` | Orchestrate bounded steps, conserve all changed endpoint/link obligations, and produce advisory verdict. |
| `AgentImpactJson.ts` | Validate, sort, redact, serialize, and version the output contract. |

Create `scripts/sajimora/analyzeCrossLanguage.ts` as a separate CLI entry point initially; add a package script such as `sajimora:analyze:cross` after its tests pass. Later, `scripts/sajimora/cli.ts` may dispatch `--mode cross-language`, but keep the certified production route separate.

## Step-by-step build sequence

### 0. Freeze the first fixture and success criteria

1. Add `packages/analysis/tests/fixtures/cross-language/spring-fetch/` (or construct the same repository in tests). Parent: `GET /api/users/{id}` returns `{ id: string, displayName: string }`; TS client fetches it and a consumer reads `displayName`. Candidate Java changes the *effective JSON property* `displayName` to `name` while TS remains unchanged. Include a second candidate where the TS client/consumer is repaired. Include controls with an unrelated Java method edit and with a private field rename that retains `getDisplayName()`; the latter must produce no wire-rename finding.
2. Record exact supported versions/configuration in a fixture manifest: Java source level, Spring annotation profile, Jackson profile and effective naming strategy, Lombok version/configuration if present, TypeScript compiler version/options, Zod version if used. Do not silently fall back to a different profile. Include one Lombok DTO and one `SNAKE_CASE` fixture as explicit admission/unknown tests.
3. Set acceptance criteria before coding: broken candidate names the endpoint and TS file/line with old/new wire fields; repaired candidate has no detected violation and reports analyzed scope; unknown serializer or route returns `INCONCLUSIVE` with a blocker; identical snapshot yields byte-identical JSON; no changes to tracked user files.

### 1. Support the actual IDE invocation model

1. Define inputs `--repo`, `--parent <commit>`, and exactly one candidate selector: `--candidate <commit>` or `--working-tree`. The latter is essential because Cursor/IDE agents usually have uncommitted edits. Do not silently mix index, working tree, and `HEAD`.
2. For `--working-tree`, take a one-time immutable capture of tracked candidate files and explicitly selected untracked source/config files. Hash bytes before analysis; reject files that change while capturing. On Windows, retry only transient sharing/locking failures (`EBUSY`/`EPERM`) with a small bounded backoff (for example at most three retries, 50/100/200 ms); fail with a blocker if reads still fail. Check size, modification identity and content hash around capture so retries cannot combine files from different edit moments. Record the index/worktree policy and untracked inclusion in metadata. Never run `git add`, commit, or mutate the repository.
3. Reuse `GitObjectReader` for the parent and committed candidate. Apply the same safe relative-path, symlink, binary, and duplicate-file checks as production. A file that cannot be read is a blocker, never an absent contract.
4. Diff Java, TypeScript, config, lockfiles, generated-client files, and endpoint manifests. An environment/config change invalidates affected extraction and cannot be treated as an unrelated source edit.
5. Test committed pair, uncommitted edit, added/deleted/renamed files, concurrent edit during capture, transient and persistent Windows-style read failures, symlink escape, missing blob, and identical reruns. Inject the file reader in tests rather than depending on a real IDE to hold locks.

### 2. Build a bounded Java HTTP contract extractor

1. Select Java modules owning changed `.java` files with `JavaBuildModelExtractor`; map source roots and relevant classpath/config files. Avoid scanning every module when a known owner and endpoint closure suffice. Report owner ambiguity.
2. For V1 recognize Spring `@RestController`, class and method `@RequestMapping`, `@GetMapping`, `@PostMapping`, `@PutMapping`, `@PatchMapping`, `@DeleteMapping`; combine class/method paths and HTTP methods. An `@RequestMapping` with no `method` restriction is an unconstrained method mapping, not a fixed list of five verbs. Resolve the effective mapping with class/method restrictions and Spring's relevant routing rules; ambiguity or unsupported conditions/headers/consumes/produces clauses become blockers. Resolve literal paths and compile-time constants only when unambiguous. Keep path variables distinct from query params and body.
3. Follow explicit return DTOs (`ResponseEntity<T>` only if `T` resolves) and `@RequestBody` DTOs. Determine the *effective serialized properties*, not merely declared fields: under a pinned Jackson profile account for public `getX()` getters, boolean `isX()` getters, public fields, records, and explicit `@JsonProperty` on fields/getters, including property merging and configured visibility/naming. A renamed private backing field with unchanged `getDisplayName()` must retain JSON `displayName`. If getter/field annotations conflict or mapper settings are unknown, report a codec blocker. Link each effective property and its contributing accessors to Java file/line and exact source hash.
4. Inspect Lombok `@Data`, class/field `@Getter`, `@Value`, relevant `@Accessors`, `AccessLevel.NONE`, explicitly declared getters, and `lombok.config` before deciding a getter is absent. For V1 either implement a *pinned and tested* subset of generated accessor semantics or use a trustworthy delombok/compiled-class extraction under the repository's actual Lombok version; unsupported modifiers/configuration yield `UNSUPPORTED_LOMBOK_ACCESSOR`, not a missing JSON field. Lombok prevalence is a reason to measure corpus admission, not an assumed percentage. Test a field rename under `@Data`, suppressed getter, fluent/prefixed accessor, and explicit getter override.
5. Inventory `application.yml`/`application.yaml`/`application.properties`, profile-specific configuration, `@JsonNaming`, Jackson modules, `ObjectMapper`/`Jackson2ObjectMapperBuilder` beans and customizers, and any other effective serializer configuration before applying default camelCase. Admit a simple verified naming strategy such as `SNAKE_CASE` only with explicit rules and tests; dynamic, profile-ambiguous or custom configuration yields `UNRESOLVED_JACKSON_CONFIG`. Hash the effective configuration in both snapshots and invalidate wire facts when it changes. Do not assume a DTO's local annotations override all global settings.
6. Handle `@JsonProperty`, `@JsonIgnore`, `@JsonInclude`, `@JsonAlias`, `@JsonFormat`, naming strategies and global ObjectMapper configuration only after each is explicitly modeled. Initially accept only the pinned default bean profile and simple explicit `@JsonProperty`, plus any separately qualified Lombok/naming subprofile; any unsupported annotation, custom serializer/deserializer, mixin, dynamic map, polymorphic type, reflection, or unresolved generic becomes a specific blocker.
7. Model scalar wire values distinctly: Java `long`/`BigInteger` versus JavaScript safe integers, `BigDecimal`, dates/timezones, enum spellings, `null` versus omitted, arrays and nested DTOs. For V1, unsupported precision/date configuration yields `INCONCLUSIVE`, not “same type.”
8. Extract both revisions independently and compare endpoint identity by HTTP method, normalized path, and service identity. A rename/move is never matched by class name alone.
9. Test combinations and negatives: private-field rename with stable getter, getter rename, public field, record component, `isX()` getter, Lombok-generated getter and suppression, `@JsonProperty` on getter versus field, nullable/omitted field, enum member removal, nested DTO, `ResponseEntity`, unqualified `@RequestMapping` method, ambiguous mapping, custom serializer, duplicate route, missing type, global `SNAKE_CASE`, profile-dependent configuration, changed ObjectMapper config.

### 3. Build the TS HTTP-client and consumer side

1. Discover candidate TS projects/configs owning API clients **and the reverse closure of projects containing their consumers**; use the sealed source inventory and change-driven selection concepts already in the repo. Do not assume the client project's tsconfig contains every React/UI consumer. Require ownership and reverse-edge evidence for every excluded project; unresolved imports/re-exports expand selection or produce a blocker. Do not retain every parent/candidate `ts.Program` across a large monorepo. Build one selected project or bounded worker batch at a time, extract serializable facts, release references, and terminate disposable workers where necessary. Do not call a nonexistent general `ts.Program.dispose()` API. Record Program count, wall time and peak RSS.
2. V1 admit static `fetch` URLs (literal or resolved constants), literal HTTP method, and `await response.json()` assigned to a declared interface/type or passed to a recognized Zod `parse`/`safeParse`. Also admit thin wrappers declared in a versioned repository manifest, such as `apiClient.get<User>(route)`, only when the manifest states the exact resolved function/method identity, URL argument position, method mapping, base URL mapping, and response-type/decoder convention. A function returning `Promise<T>` alone is not evidence of an HTTP call. An annotation such as `as User` is a **claim**, not runtime validation. Record which one it is.
3. Parse TS response shape and decoder separately. Follow named imports, aliases, barrel exports, and module/package edges to consumers. Record the exact client declaration, consumer site, dependency path, and source hash. If resolution fails, surface a blocker; do not conclude “zero consumers.”
4. Normalize Spring `{id}` and admitted TS `` `${id}` `` path segments to positional parameter segments while retaining static segments, HTTP method, service base, and any Spring regex/path constraints. V1 admits template literals whose interpolation occupies a whole path segment and whose surrounding text is static; admit simple concatenation/path helpers only after separate rules and tests. Do not reduce constrained `{id:[0-9]+}` and an unconstrained TS expression to an unconditional exact match: validate or report `UNRESOLVED_ROUTE`. Dynamic expressions spanning segments, multiple expressions in one segment, interceptor rewrites, undeclared wrappers, generated OpenAPI clients, GraphQL, websocket/SSE, or proxy base URLs remain unsupported until an adapter or explicit mapping is added. Prioritize OpenAPI/generated-client and Axios adapter research after measuring V1's unresolved client rate; do not infer route identity from TanStack Query or SWR hooks when the underlying fetcher is unresolved.
5. Distinguish old and new consumer diagnostics. A TS compile pass cannot prove that a Java-produced JSON value matches `as User`; comparing wire shape to the declared TS type/decoder is the core check. A new TS diagnostic is additional evidence, not the sole oracle.
6. Test direct fetch, static template path parameter, regex-constrained parameter, manifest-declared wrapper, wrapper identity mismatch, imported type, alias, barrel, Zod decoder, unchecked assertion, missing source project, dynamic URL, external consumer, consumer project separate from client project, and a consumer unchanged while Java changes.

### 4. Interlock by endpoint, not matching names

1. Link by `(service identity, effective HTTP-method constraint, normalized route segments and constraints, request/response direction)`. Map Spring `{param}` and admitted TS template interpolation to positional segments, preserving static text; parameter variable names need not match. Derive service identity from configured base URL/declared service mapping. For V1 allow an explicit checked repository manifest mapping TS API base URLs to Java service roots and declaring supported client wrappers; make its path/hash visible in evidence. Do not guess from `UserDto` versus `User` names.
2. If two Java handlers match one route, one TS call matches multiple services, a proxy rewrites paths, or an endpoint is only in an external service, mark the link ambiguous/unknown. The report must list candidate links and why none was accepted.
3. Response obligation: all possible Java serialized outputs should be accepted by the TS decoder/declared contract. Request obligation: all TS encoded requests should be accepted by Java deserialization/validation. Implement response first, then request as a separate milestone. Do not reverse assignability accidentally.
4. Compare structural wire types with explicit rules for required/optional, nullable, extra fields, unions/enums, scalar precision, arrays, nested objects and property renames. For an advisory result, provide a concrete illustrative JSON value for each definite structural mismatch when possible. Label the sample as a model-derived counterexample, not an observed production payload.
5. Propagate a changed field through the linked TS client to consumer sites. A wire mismatch at the client is one finding; additional consumer sites explain repair locations. Avoid duplicating the same root mismatch as unrelated breaks.
6. Track every changed Java endpoint and every TS client reference as `LINKED`, `NOT_RELEVANT` with a reason, or `UNRESOLVED`. Before returning `LIKELY_PRESERVED`, assert no unaccounted changed endpoint, unresolved link, unsupported codec, or incomplete selected TS project remains in the claimed scope.

### 5. Produce an agent-facing JSON contract

Use a new schema version, for example `SAJIMORA_CROSS_LANGUAGE_IMPACT_V1`. Suggested shape (illustrative, finalize in `CrossLanguageContracts.ts` and test JSON-schema/runtime validation):

```json
{
  "schemaVersion": "SAJIMORA_CROSS_LANGUAGE_IMPACT_V1",
  "assurance": "ADVISORY_ONLY",
  "verdict": "LIKELY_VIOLATED",
  "property": "JAVA_JSON_TS_RESPONSE_COMPATIBILITY",
  "repository": { "id": "...", "parentCommit": "...", "candidateSnapshot": "..." },
  "scope": { "framework": "SPRING_MVC", "codec": "JACKSON_DEFAULT_V1", "client": "STATIC_FETCH_V1", "complete": true },
  "findings": [{
    "id": "stable-hash",
    "endpoint": { "method": "GET", "path": "/api/users/{id}", "javaFile": "backend/src/main/java/.../UserController.java", "line": 18 },
    "wirePath": "$.displayName",
    "change": { "before": "required string", "after": "missing; $.name is string" },
    "typescriptClient": { "file": "frontend/src/api/users.ts", "line": 12, "expectation": "required string" },
    "consumers": [{ "file": "frontend/src/components/UserCard.tsx", "line": 27, "usage": "user.displayName" }],
    "evidence": [{ "kind": "JAVA_SOURCE", "file": "...", "sha256": "...", "line": 18 }, { "kind": "TS_SOURCE", "file": "...", "sha256": "...", "line": 12 }],
    "examplePayload": { "id": "u1", "name": "Ada" },
    "repairHint": "Update the client contract and affected readers, or restore the old wire field."
  }],
  "blockers": [],
  "counts": { "changedEndpoints": 1, "linkedEndpoints": 1, "affectedConsumers": 1, "unresolvedLinks": 0 }
}
```

`LIKELY_PRESERVED` means no detected incompatibility **within a complete admitted analysis scope**; it never means production cannot break. `LIKELY_VIOLATED` requires at least one source-bound mismatch or newly failing consumer. If there is a definite violation *and* unresolved scope, retain the finding and set `scope.complete=false`; the aggregate may still say `LIKELY_VIOLATED`, with explicit incomplete coverage. If no definite violation and any relevant boundary is unresolved, return `INCONCLUSIVE`. `ANALYSIS_ERROR` is for tool failure and includes a stable error category. stdout is one JSON object only; logs go to stderr. Provide `--output <path>` with atomic write and a `--format json` default for agent use. Exit status distinguishes executed analysis from malformed input/tool failure; agents must read `verdict`, not infer it from exit code.

Never put credentials, authorization headers, response bodies from real traffic, absolute temp paths, or entire source files into the artifact. Cap snippets and redact known secrets. Include stable blocker codes (`UNRESOLVED_ROUTE`, `UNSUPPORTED_SERIALIZER`, `UNRESOLVED_TS_CLIENT`, `BUDGET_EXCEEDED`, `EXTERNAL_CONSUMER_BOUNDARY`, etc.) so an agent can decide its next action.

Keep repair advice separate from proof/evidence. Do not emit an unconditional `suggestedEdit` such as replacing every `user.displayName` with `user.name`: the correct fix might be restoring the Java wire field, changing the client decoder, or regenerating a client. A later optional edit proposal may include repository-relative file path, exact expected old text, source hash, and range; an agent must verify those anchors before applying it and rerun analysis/tests afterward. An optional human-readable `agentPrompt` can summarize a finding, but structured endpoint, wire, consumer, and evidence fields remain authoritative.

### 6. End-to-end tests and release gates

1. Test the CLI against a temporary Git repo, not only extractor unit inputs. Create parent commit, edit Java without committing, invoke CLI, parse stdout, assert endpoint → TS client → consumer path and line, mismatch, hashes, and `ADVISORY_ONLY`.
2. Repair TS consumer and rerun; verify the old finding disappears and no stale cached finding survives. Also test Java revert. Ensure all parent/candidate identifiers change correctly.
3. Adversarial cases must fail closed: unsupported Jackson feature, getter/field annotation conflict, unsupported Lombok accessor/configuration, unverified global naming strategy or active profile, TS `as` assertion without decoder, dynamic or regex-constrained URL, route collision, bare `@RequestMapping` method semantics, undeclared HTTP wrapper, missing tsconfig, skipped reverse-consumer project, external client, changed lockfile, generated client out of sync, unreadable/symlink file, budget cutoff, parent pre-existing TS error, changed config only, empty/no changed endpoints.
4. Compare independently labelled fixtures: true break, benign additive change, repaired coordinated change, and unknown. Report precision, recall, unresolved rate, consumer-discovery recall, median/p95 time, and peak RSS. Fixture results are calibration only; qualify on pinned real repositories before claiming production accuracy.
5. Run `npm run build`, focused cross-language tests via `scripts/test-runtime/run-tsx.cjs`, existing `npm run test:java`, `npm run test:advisory`, and production regression tests. Keep the certified verdict gate unchanged. Add a test proving advisory output cannot become `CERTIFIED_PRESERVED` or `CERTIFIED_VIOLATED`.
6. Release V1 only when the supported fixture and at least one pinned real Spring/TS repository complete end to end, unknown cases are explicit, output is stable JSON, and bounded runs meet a measured latency/memory target on the same hardware. Record scope and benchmark evidence in a short release note; do not promise zero production breakages.

## First contributor PRs in order

1. **Snapshot + contract PR:** add `CrossLanguageContracts.ts`, immutable working-tree capture, schema validation and CLI skeleton returning `INCONCLUSIVE`. Tests cover bytes/identity/JSON; no semantic verdict yet.
2. **Java endpoint PR:** Spring route + default Jackson DTO extractor, source-bound output, blocker taxonomy, parent/candidate diff. Tests cover simple route and codec negatives.
3. **TS client PR:** static `fetch`/response contract extractor, manifest-declared thin wrapper adapter, canonical parameter segments, and client-plus-reverse-consumer project ownership; tests include unchanged consumer, unresolved URL, and cross-project consumer.
4. **Link + compare PR:** explicit service mapping, endpoint linker, response wire rules, conservation/completeness, first `LIKELY_VIOLATED` JSON end to end.
5. **Consumer + agent PR:** reverse TS consumer trace, repair hints, working-tree rerun test, real-repo benchmark, release documentation.
6. **Expansion PRs:** request direction, `ResponseEntity`/more Jackson modes, pinned Lombok accessor profiles, verified global Jackson naming strategies, generated OpenAPI clients, Axios/custom wrappers, cross-repo service mapping, incremental indexing. Prioritize by measured blockers in real repositories. Each new profile gets an explicit grammar, negative tests, completeness rules, and benchmark cases.

## Decisions that must remain explicit

- **Type assertions versus decoders:** A TS type annotation or `as T` is not runtime validation. Report structural expectation and whether the runtime actually validates it.
- **Jackson property identity:** Effective wire property names come from the pinned serialization rules, not private field names. Public getters and fields, records, annotations, and mapper configuration may all matter.
- **Lombok and global configuration:** Source ASTs may omit generated accessors. Inspect pinned Lombok behavior and effective `ObjectMapper` configuration before comparing wire shapes. Unknown annotation/configuration behavior is `INCONCLUSIVE`, never a guessed rename or preservation.
- **Client ecosystems:** TanStack Query/SWR often wrap a separate HTTP client; follow the underlying fetcher. Measure how often thin-wrapper admission succeeds, then add OpenAPI and Axios adapters where real-repo evidence justifies them.
- **Endpoint identity:** Normalize parameter positions but retain Spring regex/path constraints and method restrictions. An unqualified `@RequestMapping` is not a five-verb enumeration.
- **Compiler lifecycle:** Select the matched client projects plus their reverse-consumer closure. Build bounded Programs and release the owning worker after extraction; never treat a single-client-project scan as complete consumer coverage.
- **Contract compatibility versus behavior:** Even matched JSON shapes do not establish value meaning, ordering, authorization, persistence, or runtime availability.
- **External consumers:** A monorepo inventory cannot prove there are none. Expose the boundary, especially for public APIs.
- **F0:** Once the advisory loop has real users and calibrated cases, a separate codec-bound profile can attempt `EncodedOutputs(Java_new) ⊆ AcceptedWireValues(TS_consumer)`. That requires independently checked endpoint identity, serializer/decoder semantics, complete admitted consumer scope, and implementation correspondence. It is future work, not a prerequisite for the agent feedback loop.
