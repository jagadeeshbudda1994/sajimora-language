# Spec 10 — Runtime evidence for genuinely dynamic contracts

Status: proposed optional capability. Owners: schema/evidence ingestion and test adapter. Does not enable network requests or execute customer applications automatically.

## Why it is needed

Database JSON, external messages, reflection, plugins and opaque serializers may lack a statically recoverable contract. A source-only checker cannot manufacture the missing facts. The product can still identify concrete failures and provide an exact evidence path.

## Evidence model and logic

`Observation {endpointId, buildRevision, environmentProfile, status, mediaType, payloadShape, timestamp, provenance, redaction, consentScope}`. Prefer imported CI artifacts, consumer-driven contract tests, explicit validators and recorded sanitized payloads. Replay/adapters require explicit configured authorization; never call production or send repository data as part of installation.

Derive observed domains with counts and absent/null distinctions. Keep optionality/enum bounds marked empirical. Every observed incompatibility gets a concrete failing payload/consumer witness with sensitive values removed where possible. One observed compatible response does not prove universal compatibility. Samples can expand observed scope, not close unknown branch coverage by decree.

Validate declared schemas against supplied observations and report contradictions. A runtime validator may establish an admitted domain only if the analyzed entry path is known to enforce it. Test fixtures identify tested inputs and branches; report “tests passed for this recorded scope” rather than equivalent to a static proof.

For a missing source shape, the customer action should be specific: attach the existing schema/validator artifact for endpoint X or enable the CI evidence producer for build Y. Sajimora should generate the adapter configuration or contract-test draft as a reviewable artifact; it must not silently invent contracts or perform state-changing requests.

## Privacy, bounds and failure handling

Store shape-only evidence by default; hash or remove sensitive keys/values; permit local-only retention and deletion. Schema-changing redaction must be recorded so it cannot serve as misleading evidence. Cap payload size, reference expansion and ingestion rate. Missing build identity or unknown environment prevents attaching an observation to a historical proof. Instrumentation overhead must be measured separately from static analysis latency.

## Tests and acceptance

Two samples cannot prove an enum; optional missing field; payload violates declared schema; old-build sample; redaction changes shape; error-vs-success response; nonproduction replay side effect; explicit validation gate. A real observed break must be reported even with incomplete general coverage. No compatible sample may generate a universal preserved verdict.

## Research basis

[JSON Schema Core](https://json-schema.org/draft/2020-12/json-schema-core) provides declarative schema mechanisms; the distinction between finite observations and a universal proof is the proposed evidence policy, not a promise that a schema validator infers a complete contract from samples.
