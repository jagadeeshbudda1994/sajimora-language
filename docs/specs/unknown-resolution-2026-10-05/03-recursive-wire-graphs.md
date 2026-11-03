# Spec 03 — Recursive contracts without unrolling

Status: proposed. Owners: canonical IR, artifact validator, directional comparator. Depends on 02/07 for symbol identity.

## Implementation qualification, 2026-10-05

`RecursiveWireGraph`, `TypeScriptGraphExtractor`, `GraphInclusion`, and the explicit
`scripts/sajimora/typeGraph.ts` export/compare CLI implement a separately versioned
positive structural graph artifact. Fifteen tests qualify finite witnesses,
recursive and mutually recursive contracts, generic identity, union alternatives,
invalid artifacts, bounded failures, and frozen Git revision exports. The combined
cross-language regression run passed 254 Vitest tests plus standalone suites
(`scratch/spec03-qualification.log`). This is not qualification of arbitrary
TypeScript types or runtime serializers. Semantic normalization, encoder facts,
Java graph extraction, and integration into ordinary contract exports remain
obligations for 07/08/09. Legacy envelope readers reject graph artifacts explicitly.

## Problem and supported fragment

The parser's visited declaration returns UNKNOWN for `KeyFilterPredicate`, `FormProperty`, `AlarmRuleFilterPredicate` and other recursive shapes. The directional comparator also has tree depth/check limits. Depth truncation loses nested breaks. Replace declaration trees with a finite graph for positive regular structural types: objects, arrays, fixed tuples, finite unions, literals, nullable/optional nodes and resolved references. Exclude arbitrary recursive conditionals, negation and parameter transformations that create infinitely many instantiations.

## IR and extraction

Add `REF {typeId}` and `TypeGraph {roots, definitions, manifest}`. Intern IDs from qualified symbol identity, canonical type arguments, revision and serializer profile. Allocate a placeholder before extracting members; a repeated identical instantiation emits REF. Distinct `Node<string>` and `Node<number>` must not alias. Expanding `Node<Node<T>>` must hit an explicit growing-instantiation limit rather than pretending to be a regular cycle.

Serialize definitions once; every REF must have a target. Compute strongly connected components for canonical hashing without recursively hashing an unfinished reference. Artifact V2 declares graph semantics; legacy consumers must reject incompatible graph profiles rather than silently erase references.

## Directional comparison algorithm

Compare producer S to receiver T using a worklist of node pairs, plus direction, validation and serializer context. Construct pair obligations with explicit AND/OR dependencies: producer alternatives must all be accepted; target union membership is an alternative proof. Check local labels, requiredness, nullability, keys, tuple positions and constraints before adding referenced child obligations.

For the positive regular fragment, initialize candidate compatible pairs and iteratively remove pairs with failed local checks or unsatisfied child obligations until a greatest fixed point is reached. A revisited pair is a dependency, not an unconditional success. UNKNOWN or unsupported constraints yield evidence-required obligations and cannot participate in a completed compatibility proof. Store mismatch predecessors to construct a finite counterexample path. SCC processing must handle OR choices correctly; a naive visited-set comparator is insufficient.

Graph cycles describe families of finite JSON trees. They do not claim circular runtime object identities are JSON serializable. Termination/base alternatives and actual encoders remain separate facts in 08.

## Bounds, tests and release

Initial proposed budgets: 50000 pair nodes/job, 4096 unique generic instantiations, configurable worker deadline. Budget exhaustion becomes pending/deeper-analysis scope, never acceptance.

Tests: field rename inside children at arbitrary depth; mutual recursion; nullable cycle; recursive discriminated unions; incompatible root with compatible cyclic child; an OR branch revisited then contradicted; expanding generics; invalid/dangling REF; Java/TS graph comparison. Differential-check finite unfoldings as a test oracle, not production semantics. Require graph artifact parity, deterministic IDs and demonstrated nested break detection before release.

## Research basis

TypeScript supports recursive aliases ([3.7 notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-3-7)). JSON Schema specifies references ([2020-12 Core](https://json-schema.org/draft/2020-12/json-schema-core)). Those sources justify representing references; they do not prove this proposed inclusion algorithm, which needs its own tests and supported-fragment review.
