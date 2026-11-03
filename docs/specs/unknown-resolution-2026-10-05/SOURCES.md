# Research sources and boundaries

Reviewed 2026-10-05. Primary documentation/source only. Local installed TypeScript: 5.9.3. Historical dependency profiles must follow spec 02 rather than assume the current docs describe every old version.

| Source | Established fact | Design using it |
|---|---|---|
| [Angular requests](https://angular.dev/guide/http/making-requests) | Response generic types are assertions; options select response representation | 01/05/08 expectation versus encoder evidence |
| [Angular HttpClient](https://angular.dev/api/common/http/HttpClient) | Transport overloads distinguish body/envelope/event behavior | 05 transport obligations |
| [Angular interceptors](https://angular.dev/guide/http/interceptors) | Interceptors can change request and response behavior | 05 effect boundaries |
| [Angular templates](https://angular.dev/tools/cli/template-typecheck) | Template analysis has framework-specific typing modes | 04 template integration |
| [TypeScript module reference](https://www.typescriptlang.org/docs/handbook/modules/reference) | Resolver mode, export conditions and declaration resolution matter | 02 exact dependency context |
| [Project references](https://www.typescriptlang.org/docs/handbook/project-references) | Referenced projects can use generated declarations | 02 closure capture |
| [npm lockfile](https://docs.npmjs.com/files/package-lock.json/) | Lockfiles describe resolved dependency trees | 02 package identity |
| [TypeScript recursive aliases](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-3-7) | Recursive alias types exist in the language | 03 graph representation |
| [TypeScript narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html) | Guards/control flow affect type information | 04 usage obligations |
| [Compiler API](https://github.com/microsoft/TypeScript/wiki/Using-the-Compiler-API) | Compiler hosts, programs and type checking are exposed; APIs are version-sensitive | 02/07 pinned workers |
| [RxJS catchError](https://rxjs.dev/api/operators/catchError) | Error recovery can introduce output alternatives | 04 operator summaries |
| [RxJS 7.8.2 map source](https://raw.githubusercontent.com/ReactiveX/rxjs/7.8.2/src/internal/operators/map.ts) | Projection transforms emitted values | 04 versioned summaries |
| [RxJS 7.8.2 mergeMap source](https://raw.githubusercontent.com/ReactiveX/rxjs/7.8.2/src/internal/operators/mergeMap.ts) | Projection introduces inner stream values | 04 versioned summaries |
| [RxJS 7.8.2 catchError source](https://raw.githubusercontent.com/ReactiveX/rxjs/7.8.2/src/internal/operators/catchError.ts) | Fallback stream changes output alternatives | 04 versioned summaries |
| [ECMAScript JSON serialization](https://tc39.es/ecma262/multipage/structured-data.html#sec-json.stringify) | Serialization has defined observable conversion rules | 08 encoder lowering |
| [MDN JSON serialization](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/JSON/stringify) | Documents function/undefined/toJSON/Map practical behavior | 08 tests |
| [JSON Schema 2020-12 Core](https://json-schema.org/draft/2020-12/json-schema-core) | References and schema dialect mechanisms exist | 03/09/10 schema input |
| [OpenAPI 3.1.0](https://spec.openapis.org/oas/v3.1.0) | Defines endpoint, body, response and schema contract structures | 06/09 contract evidence |
| [Spring message conversion](https://docs.spring.io/spring-framework/reference/web/webmvc/message-converters.html) | Converters and configuration determine HTTP representation | 09 version-specific serializer context |
| [Jackson JsonValue source, 2.18](https://raw.githubusercontent.com/FasterXML/jackson-annotations/2.18/src/main/java/com/fasterxml/jackson/annotation/JsonValue.java) | Annotated accessor can supply the serialized value | 09 producer shape |
| [Git log](https://git-scm.com/docs/git-log) | History filtering/traversal primitives | 11 query planning |
| [Git diff-tree](https://git-scm.com/docs/git-diff-tree) | Tree-change metadata primitives | 11 lazy candidates |
| [SQLite WAL](https://www.sqlite.org/wal.html) | Reader/writer and checkpoint characteristics | 11 bounded publication |

No source above proves Sajimora's future detection accuracy, fixes the 5–10 second target, or establishes automatic all-program compatibility. Graph algorithms, effect summaries, evidence statuses and schedules are proposed designs that require the tests in spec 12.

## Local evidence examined

- `rust/audit/thingsboard-pilot/generic-static-2026-10-05/{RESULTS.md,frontend.json,unknowns.json}`.
- TypeScriptContractParser, SnapshotModuleResolver, CanonicalContractIR, ClientAstBindings and HttpClientAdapters.
- ConsumerImpactGraph, DirectionalWireCompatibility and FourWayCompatibilityEngine.
- exportFrontendContract consumer traversal and artifact call identity.
- Frozen ThingsBoard http-utils/dashboard helpers, report translation map and AiMetricType source.
- Restored structural/indexing status and rejected semantic milestone described in HANDOFF_2026-10-04.md.

The current frontend measurement is authoritative for the baseline. Old backend dynamic-JSON counts are intentionally not presented as current measurement. `blocker-coverage.json` gives complete mapping of current recorded reason strings to proposed handling.
