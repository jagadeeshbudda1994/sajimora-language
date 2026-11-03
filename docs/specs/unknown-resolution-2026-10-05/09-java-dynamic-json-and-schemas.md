# Spec 09 — Java producer shapes and explicit schema evidence

Status: proposed. Owners: JavaWireModelEngine, Java source summaries, schema importer. Java semantic execution remains Node/TypeScript; this document does not authorize restoring the rolled-back Rust semantic pipeline.

## Scope and evidence

Previous reports mentioned JsonNode and raw ResponseEntity gaps. Their old counts are not current measured backend totals and must be rebaselined. This spec covers both source-constructed JSON and explicit contracts for database/external JSON.

## Producer algorithm

1. Resolve method return alternatives by status, media type and historical Spring converter/mapper profile.
2. Recover actual source-visible DTO/collection/body builder types from returns through resolved helper summaries. Raw ResponseEntity does not imply an untyped body if its builder receives a resolved concrete value.
3. For ObjectNode/ArrayNode, derive literal key insertions, scalar/value domains, conditional insertion and deletion, nested builders and bounded loops over known domains. Node escapes or data-source reads retain unknown-write effects.
4. Respect Jackson property naming, inclusion/access, JsonValue/creator/type discriminators, views, mixins and configured serializers. Select historical package/config context. Source-visible custom serialization needs a supported summary; annotations alone do not override unknown mapper behavior.
5. Recursion emits 03 graph references instead of expansion. Custom runtime circular identity handling is separate.

## Explicit schema inputs

Accept OpenAPI/JSON Schema/generated declaration artifacts tied to repository revision, endpoint/status/media/profile and digest. Resolve local references in an immutable manifest; external references must be captured and bounded. Support a declared dialect/subset, not arbitrary-schema containment. Reject unsupported composition as a scoped evidence gap rather than a false pass.

Distinguish intended schema from implementation conformance. A schema proves what a client/server claims to accept; implementation adherence requires source proof, validation instrumentation or qualified contract tests. Conflicting schema/source evidence becomes a contract defect. A database JSON column with no schema remains unconstrained; a scalar set observed in samples does not define every future row.

## Customer outcome

Show a resolved producer-shape change and affected consumers where proof exists. Otherwise group one “provide this endpoint's schema or validator” action with the exact dynamic origin and the changes that depend on it. Continue route/status/media and known-field checks while missing dynamic subtrees remain explicit.

## Tests and acceptance

Raw ResponseEntity with concrete DTO; conditional ObjectNode keys; nested unknown-write source; JsonValue scalar; mapper mixin rename; polymorphic discriminator; media converter switch; schema revision mismatch; external reference cycle; contradictory annotations; schema-only compatibility vs implementation-conformance claim. Rebaseline backend after implementing the source summaries before advertising coverage gains.

## Research basis

[Spring message conversion](https://docs.spring.io/spring-framework/reference/web/webmvc/message-converters.html), [Jackson JsonValue source](https://raw.githubusercontent.com/FasterXML/jackson-annotations/2.18/src/main/java/com/fasterxml/jackson/annotation/JsonValue.java), and [OpenAPI 3.1](https://spec.openapis.org/oas/v3.1.0) establish relevant boundary mechanisms. Spring's current documentation is not a substitute for the customer's pinned historical framework version.
