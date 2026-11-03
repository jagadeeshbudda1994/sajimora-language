# Spec 06 — Symbolic routes and unique service ownership

Status: proposed. Owners: URL resolver, endpoint identity, deployment context. Depends on shared summaries in 05.

## Problem

240 dynamic URL blockers and 61 query-obligation blockers remain. A dynamic query value does not imply an unknown endpoint path. Matching only strings or defaulting dynamic URLs to root creates poor results or false links.

## Model and logic

`RouteDomain {scheme, hostDomain, serviceDomain, segments, query, method, guards, evidence}`. Segments are literals, encoded data parameters, finite alternatives or unconstrained expressions. Query entries retain key, value domain, optionality, repeated-values semantics and encoding. Host uncertainty and path uncertainty are separate.

1. Evaluate historical constants, templates, concatenation, finite branches, URL/URLSearchParams, imported configuration and source-visible builders through 05's evaluator.
2. Distinguish path-building helpers from query builders using derived effects. Do not assume a method named toQuery is harmless. Analyze whether its output can modify path delimiters or only append encoded query data.
3. Substitute caller arguments into function summaries. Retain symbolic dynamic IDs instead of enumerating every value. A template ID with verified encoding maps to a backend path parameter; arbitrary unencoded slash content may change route structure.
4. Match HTTP method, service identity, path constraints, API version and media/condition predicates. Resolve service from known base URL, declared deployment/gateway mapping or user-supplied profile. Never select the first same-shaped path across services.
5. Compare query/header requirements independently of body shape: added required key, accepted value domain narrowing, multiplicity and null omission can be breaks.
6. Track endpoint deletions even without a complete response schema. A known surviving uniquely linked caller can establish a route break.

Imported receivers with relative URLs need source/manifest HTTP qualification; a URL-looking string is candidate evidence, not proof of a client. Dynamic routes left unresolved must report their source expression, missing binding and affected change.

## Bounds and tests

Proposed finite alternative limit 64/routes per summary; arbitrary expressions remain symbolic/pending. Tests cover slash/query encoding, env profiles, two service owners, gateway rewrites, variable URL reassignment, custom query helper, dynamic host with known path, optional parameters, and source-visible relative clients. The endpoint linker must never match an unconstrained path to `/` or a wildcard just to remove a gap.

## Acceptance and basis

All resolvable seeded route changes receive the correct caller/service witness. No ambiguous service receives a compatible verdict. [OpenAPI 3.1](https://spec.openapis.org/oas/v3.1.0) supplies a standard representation for paths, parameters and responses; symbolic route evaluation is a Sajimora proposal.
