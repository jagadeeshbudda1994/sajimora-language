# Release evidence and claim register

Every number below is reproducible from this repository with the commands in the last section.
Anything not reproducible from a committed input is listed under **Blocked** or **Not claimed**
and must not appear in public material.

Durable machine-readable record: [`docs/release-baseline.json`](release-baseline.json).
Historical pre-release record: [`docs/m0-baseline.json`](m0-baseline.json).

## Claims that are backed

| Claim | Number | Backing evidence |
|---|---|---|
| Artifacts are deterministic | 6 of 6 corpora byte-identical across two independent extraction passes | `release-baseline.json → determinism` |
| Sealed contract sizes are unchanged by the current work | JHipster 38 routes / 72 records / 0 blockers; eladmin 145 / 248 / 36; ThingsBoard 902 / 1,737 / 28 | `release-baseline.json → payloadCounts`, `seals` |
| Frontend contract sizes | JHipster 46, eladmin 93, ThingsBoard 690 client contracts | `release-baseline.json → payloadCounts` |
| Cross-language verdicts are real, with a zero-change ratchet | ThingsBoard `LIKELY_VIOLATED` 8,703 findings / 662 linked / 1,766 unresolved; eladmin 57 / 91 / 137; JHipster 56 / 36 / 100; all with `delta.newFindings = 0` when base == candidate | `release-baseline.json → pairs` |
| JVM provider lanes read real code | Spring MVC, Spring WebFlux (annotated + functional), JAX-RS, Micronaut, Quarkus (JAX-RS and `@Route`), Helidon SE — proven on JHipster, eladmin, ThingsBoard, `micronaut-guides`, `quarkus-quickstarts`, `helidon-examples`, `eclipse-ee4j/jersey` | corpus + real-repo sweep |
| Java HTTP client lanes read real code | RestTemplate, WebClient, RestClient, Retrofit, Feign (`@FeignClient` and bare `@RequestLine`), Spring HTTP Interface, MicroProfile REST Client, Apache HttpClient 4/5, OkHttp, `java.net.http`, Jersey `WebTarget`, generated SDK wrappers — 33–108 contracts each on `OpenAPITools/openapi-generator` samples, `square/retrofit`, `OpenFeign/feign`, `spring-guides`, Jersey managed-client example | real-repo sweep |
| Node/browser provider lanes read real code | Next.js App + Pages, NestJS, Express, Fastify, Koa, Hono, Hapi, Restify, Polka, Elysia, Bun, Cloudflare Workers, SvelteKit, Nuxt, Remix, Astro, Fresh — proven on `vercel/commerce`, `gothinkster`/`avanelli`/`hapijs` RealWorld apps, `cloudflare/templates`, `denoland/fresh`, `sveltejs/realworld`, Directus, and a 47-job sweep | real-repo sweep |
| Emptiness is always explained | Unsupported families carry named blockers; a Java tree with no endpoint and no reason is sealed incomplete (`JAVA_NO_PROVIDER_EVIDENCE`) | `rust/crates/source-index/tests/silent_provider_families_test.rs`; `javaee-samples/javaee7-servlet` and `trpc/examples` probes |
| Enforcement is advisory by default | `check-contract` exits 0 on `INCONCLUSIVE`/`ANALYSIS_ERROR` unless `--strict` | `rust/crates/sajimora-cli` CLI tests |

## Known limits that are named in the artifact (not defects)

- Fastify plugin `options.prefix` paths, Hapi `server.route([...])` arrays, Workers dispatch inside a
  helper function, Bun bare-handler route tables, the `java.net.http` generated wrapper, Directus
  router mount prefixes, and Medusa `src/api/**/route.ts` are **not** extracted; each emits a named
  blocker and marks the artifact incomplete.
- Kotlin, Scala and Groovy are grammar-blocked (no offline tree-sitter grammar).
- ThingsBoard frontend: 354 of 690 client routes stay parameterized because the source builds the
  URL at runtime; untyped JavaScript has no annotations to read, so shape rates there are a property
  of the source, not of the extractor.
- Vue single-file components contribute call sites only (`<script>` blocks); 34 eladmin mixin
  components fail closed.

## Blocked

- **JHipster Maven contract proof is not reproducible from committed inputs.** Executed today:
  38 generated checks, 5 passed, 33 refused (27 `INSUFFICIENT_EVIDENCE_TO_SYNTHESIZE_VALID_REQUEST`
  — 16 request bodies, 1 query parameter, 7 `Pattern`-constrained fields — plus 6
  `AUTHENTICATION_OR_AUTHORIZATION_REQUIREMENT`), and **0 response-shape mismatches**.
  Prerequisite: a committed `--request-fixtures` JSON for `jhipster-sample-app` and a provisioned
  admin bearer token. The fixtures used on 2026-10-28 were never committed, so the earlier
  "38 passed / 6 full / 20 partial" run cannot be re-derived and must not be quoted as current.

## Not claimed

- No certification of Java contract correctness: the V1 certified-Java path is unreachable by design.
- No "comprehensive contract proof" for the MockMvc lane; it is a booted in-process context.
- No untyped-JS unknown/shape rate, and `unresolvedLinks` is a record count, never a link metric.
- No public number from a run whose inputs are not in this repository.
- Publication itself (repo flip, npm/brew/winget tap, site launch) stays gated on the patent filing.

## Reproduce

```bash
# Corpora extraction (two passes each; compare files byte-for-byte)
sajimora extract-backend  --repo <jhipster-sample-app> --java-root src/main/java --out be.json
sajimora extract-backend  --repo <eladmin> --out be.json
sajimora extract-backend  --repo <thingsboard> --java-root application/src/main/java --out be.json
sajimora extract-frontend --repo <jhipster-sample-app> --ts-root src/main/webapp \
  --service-id frontend-service --target-service-id jhipster-sample-app --out fe.json
sajimora extract-frontend --repo <eladmin-web> --ts-root src --service-id frontend-service \
  --target-service-id eladmin --out fe.json
sajimora extract-frontend --repo <thingsboard> --ts-root ui-ngx/src --service-id frontend-service \
  --target-service-id thingsboard --out fe.json

# Pair verdict (writes nothing into the corpus)
sajimora check-contract --trusted-local --require-service-mapping false \
  --base be.json --candidate be.json --target fe.json --out pair.json

# Suites
cd rust && cargo test --workspace

# JHipster proof (currently blocked on the missing fixtures file)
sajimora generate-tests --contract be.json --framework junit5 \
  --out <app>/src/test/java/.../GeneratedContractTest.java --name GeneratedContractTest \
  --package <base package> [--request-fixtures fixtures.json]
cd <app> && ./mvnw test -Dtest=GeneratedContractTest \
  -Dskip.installnodenpm=true -Dskip.npm=true -Dspotless.apply.skip=true
```

Extraction roots matter: ThingsBoard must be scoped with `--java-root application/src/main/java`
(a repository-root scan finds sibling modules and yields 982 routes, not the 902 sealed here).
