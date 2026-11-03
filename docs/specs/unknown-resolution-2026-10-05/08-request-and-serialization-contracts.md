# Spec 08 — Request values and actual serialization boundaries

Status: proposed. Owners: payload inference, transport IR, serializer summaries. Depends on 02/04/05/07.

## Problem

93 calls have request unknowns; 58 have unresolved payload expressions. Functions, Map/File/Blob, broad object types and runtime-only client classes are mixed into DTO shapes. A type declaration alone does not describe bytes sent on the wire.

## Data model

`TransportBody {kind:JSON|TEXT|BINARY|MULTIPART|FORM|ABSENT, encoderId, valueGraph, parts, effects, evidence}`. Add explicit null and absence semantics to the versioned IR, with definitions in schema validators and comparators. null, undefined, omitted property and absent HTTP body must not be conflated.

## Extraction logic

Trace the exact argument value using lexical symbols and reaching definitions. For parameters, substitute qualified caller domains; if exported/external, retain the boundary domain. Support initialized locals, field reads, object/array literals, immutable constants, finite branches, safe computed literal keys and ordered spreads. Track mutations; const object binding does not mean its members are immutable. Later unknown spreads may overwrite known keys. Empty arrays and dynamic values must not acquire invented any-based proofs.

Resolve transport encoder from the client library, content type, transforms, framework version and interceptors. Lower wire values through that encoder. For standard JSON encoding, implement object/array-specific omission behavior and source-visible toJSON/replacer effects. Function-valued object properties may be omitted only with verified encoder semantics and receiver use: dropping a function from a frontend interface does not prove that the frontend never calls it. Model construction after receipt separately from network decoding.

Native JavaScript Map is not the same as a JSON key dictionary. Require evidence of entries/fromEntries/custom serializer before mapping it to canonical MAP. File/Blob and FormData use binary/multipart obligations including part names, filenames, media types and optional parts. A binary response can be checked for media/status/consumer operations without inventing a DTO.

Extract consumer obligations from uses when a declared request/response shape is broad. Validators establish runtime acceptance for supported predicates; casts establish expectations only. Failure witnesses should identify a value/part path rejected by the endpoint. An ignored response body has no shape-use obligation only after 04 proves complete body-use traversal.

## Tests and acceptance

JSON null vs omission; undefined/function object member vs array slot; toJSON override; mutating const object; spread overwrite order; binary/multipart endpoint; caller substitution; broad object with a known consumed field; class hydration; custom interceptor encoder; body ignored but status used. Seeded request-requiredness/type/media changes must produce correct witnesses. Comparing non-JSON bodies with JSON DTOs is forbidden.

## Research basis

[ECMAScript JSON.stringify](https://tc39.es/ecma262/multipage/structured-data.html#sec-json.stringify) defines the standard serializer algorithm. [MDN serializer reference](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/JSON/stringify) explains practical cases. The framework boundary must be verified independently; those references do not prove every HTTP library uses unmodified JSON.stringify.
