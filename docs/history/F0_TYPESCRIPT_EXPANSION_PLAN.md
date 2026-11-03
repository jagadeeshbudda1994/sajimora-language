# F0 TypeScript Expansion Plan

## Rule of promotion

A taxonomy row is not "supported" because TypeScript parses it or because a
compiler reports assignability.  Promotion into certified F0 requires sealed
resolution, exact binding, a finite semantic witness, an independently
verified proof rule, adversarial fixtures, and a public Case-B oracle run with
no certified-oracle mismatch.  Until then it is recorded as `UNKNOWN` with a
specific boundary.

## Phase 1 — Direct named-import baseline

Scope: relative named value import, exact symbol binding, direct identifier
call, explicit scalar parameter/arity/return-context obligations.  Finish the
current six-case baseline, preserving terminal-throw as an explicit F0.2
boundary rather than incorrectly treating `never` assignability as behavioral
preservation.  Exit criteria: certified preserved and violated examples,
repository-wide inventory reconciliation, and zero coverage/identity failures.

## Phase 2 — Terminal outcomes and body semantics

Add a separately versioned operational-return profile.  Its finite outcomes
are `VALUE`, `TERMINAL_THROW`, and `DIVERGES`.  A change from a historically
consumed `VALUE` to `TERMINAL_THROW`/`DIVERGES` is a certified violation only
when an exact sealed body-outcome witness is available.  This phase must not
reuse scalar subtype rules as behavior evidence.

## Phase 3 — Direct binding variants and re-exports

Add renamed named imports, named re-exports, bounded multi-hop chains,
collisions, local shadowing, cycles, and export-star.  Every edge requires an
exact resolution trace and the proof must retain the complete provider path.

## Phase 4 — Signature and consumer relationships

Add optional/rest/default parameters, overload selection, constructors,
members, assignments, callbacks, and generic instantiation one finite rule at
a time.  Variance and overload rules require independently checked selected
signatures, not syntactic name matching.

## Phase 5 — Type surface

Add interfaces, classes, structural objects, unions/intersections, type-only
bindings, declaration files, inheritance, and declaration merging.  Each type
family has its own finite IR and proof rules.

## Phase 6 — Resolution and project topology

Add sealed `paths`/`baseUrl`, package exports/imports and conditions, ESM/CJS,
project references, generated declarations, and workspace packages.  A host
filesystem result is never admissible evidence.

## Phase 7 — TSX and compositions

Add component/prop relationships, then pairwise, three-way, four-way, and
real-repository compositions from the commercial-readiness matrix.

## Campaign policy

Every phase adds: deterministic fixture generator, parent/candidate commits,
independent oracle, positive/negative/expected-UNKNOWN cases, resource test,
and matrix-ledger update.  The 10K campaign begins only after P0 phases have
certified baselines; a generated but unexecuted row is not coverage.
