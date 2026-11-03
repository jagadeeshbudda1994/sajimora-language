P0-1 — Adapted usage sites are skipped, but PRESERVED treats them as proven

This is the biggest remaining bug.

B7 says:

ADAPTED_SAME_COMMIT → obligation dissolved for this site

and B9 says to skip adapted sites before compatibility evaluation.

But your oracle explicitly requires:

adapted sites verified compatible with the new contract.

Those are not equivalent.

Consider:

R-1:

B.foo(oldType)

Provider changes:

foo(oldType) → foo(newType)

Consumer changes in the same commit:

B.foo(completelyWrongType)

Your B7 sees:

ADAPTED_SAME_COMMIT

and skips it.

Then, if every other active usage is compatible:

∀ active usage → COMPATIBLE

B9 can emit:

PRESERVED

even though the adapted call itself is incompatible.

That is a direct false PRESERVED.

The conceptual error

“Changed in the same commit” is not adaptation.

It is only:

candidate adaptation

You already recognized this in V32.4's oracle, but V32.5's execution path still skips it.

Correct rule

Replace:

ADAPTED_SAME_COMMIT → skip

with:

CHANGED_SAME_COMMIT
    ↓
evaluate against NewContract
    ↓
COMPATIBLE → ADAPTED_AND_COMPATIBLE
INCOMPATIBLE → VIOLATED
UNDECIDABLE → UNKNOWN

Then:

REMOVED_SAME_COMMIT → excluded

is the only genuine dissolution.

The universal proof should be:

∀ retained usage:
    compatibility against R contract = COMPATIBLE

not:

∀ unchanged usage = COMPATIBLE

P0.

P0-2 — IDENTITY_UNCERTAIN is skipped, which can still produce false PRESERVED

B6 says:

IDENTITY_UNCERTAIN → skip u and record it.

B9 subsequently says:

if ∃ incompatible → VIOLATED
else if completeness != DISCOVERY_COMPLETE → UNKNOWN
else if ∀ active u → COMPATIBLE → PRESERVED

That creates a hole.

Imagine:

Usage 1 → COMPATIBLE
Usage 2 → IDENTITY_UNCERTAIN

and enumeration itself is:

DISCOVERY_COMPLETE

Because the uncertain usage is skipped, it isn't an incompatible usage and isn't an evaluated undecidable usage.

The rollup can therefore satisfy:

∀ active evaluated usages = COMPATIBLE

and emit:

PRESERVED

But you didn't prove compatibility of Usage 2.

That violates the very universal quantifier V32.5 introduces.

Required rule

IDENTITY_UNCERTAIN must be a PRESERVED blocker.

Something like:

if ∃ usage with IDENTITY_UNCERTAIN:
    → UNKNOWN

unless that usage is independently proven irrelevant.

The principle should be:

Anything that prevents evaluation of a potentially relevant usage cannot disappear from the universal quantifier.

You cannot solve uncertainty by skipping the subject.

P0.

P0-3 — Wildcard re-export semantics contradict themselves

This is a genuine internal specification contradiction.

The enumeration rules say:

Standard wildcard re-export (export * from './A') → RESOLUTION_COMPLETE because it is statically resolvable.

But your new adversarial fixture says:

export * from './provider'

and expects:

ConsumerEnumerationCompleteness = UNDECIDABLE
verdict = UNKNOWN

Those cannot both be normative.

And this isn't merely terminology.

The semantic question is:

Does export * itself prevent exhaustive consumer discovery?

If the answer is no, then the fixture is wrong.

If the answer is yes, then §3.3 is wrong.

I recommend the first interpretation

A normal static wildcard re-export is actually statically traversable:

A exports S
   ↓
index exports *
   ↓
consumer imports S

If the implementation resolves the export set and recursively traverses it, then it should not automatically cause UNDECIDABLE.

The real undecidable case is something like:

namespace[key]

or dynamic module loading.

So I would change ADV-NEW-2 to a genuinely dynamic case, e.g. dynamic property access or an unsupported dynamic module path.

Alternatively, if you intentionally want wildcard exports to block completeness, change §3.3 accordingly.

But you cannot ship both definitions.

P0.

P1-1 — “Six reference form closures” still aren't actually algorithms

You state:

“Each has a distinct search algorithm.”

But the specification provides only names:

VALUE_REFERENCE_CLOSURE
TYPE_REFERENCE_CLOSURE
INHERITANCE_CLOSURE
INTERFACE_IMPL_CLOSURE
OVERRIDE_CLOSURE
RE_EXPORT_CLOSURE

There is no actual algorithm for any of them.

For example, what precisely does:

VALUE_REFERENCE_CLOSURE

do?

Is it:

AST identifier matching?
resolved symbol table lookup?
import graph traversal followed by identifier resolution?
namespace member lookup?
property access resolution?

Likewise, what makes an OVERRIDE_CLOSURE exhaustive?

You have formally named the search spaces, which is a major improvement.

But naming a closure is not yet defining its enumeration algorithm.

This is probably P1 rather than P0 because the architecture is now clear enough to implement, but for a “freeze-ready specification” it should be tightened.

P1-2 — DISCOVERY_COMPLETE is dangerously tied to scanning every repository file

The requirement is:

repositoryFilesScanned = totalRepositoryFiles across all closures.

That is conservative, which is good for epistemic safety.

But there is an implementation question:

Does “repository file” mean:

every Git-tracked file?
every working-tree file?
source files only?
generated files?
vendored dependencies?
submodules?
ignored files?
binary files?

The earlier file classification exists, but V32.5 doesn't connect it to the completeness universe.

You should define:

RepositoryAnalysisUniverse(R)

once.

Then:

all files in RepositoryAnalysisUniverse

rather than ambiguous “repository files.”

Otherwise two implementations can both claim DISCOVERY_COMPLETE while scanning different universes.

P1.

P1-3 — PersistentSymbolId is now conceptually correct, but persistence mechanics remain underspecified

This revision correctly identifies the V32.4 mistake:

content fingerprint ≠ persistent identity.

Good.

And PersistentSymbolId is now assigned and carried through identity resolution.

But now the hard question moves one level down:

What exactly establishes the first cross-revision identity before a PersistentSymbolId can be carried?

You define:

MUTATED:
PersistentSymbolId established as SAME across previous revisions

and:

RENAMED:
Git similarity + name + kind + fingerprint...

But the persistent ID doesn't exist in the source repository.

It exists in Sajimora's ledger.

So the implementation needs a deterministic operation:

resolve(old symbol, new symbol, prior ledger) → IdentityResolution

including what happens when:

the ledger is missing;
cache is stale;
multiple old symbols match one new symbol;
one old symbol maps to multiple new symbols;
history starts before Sajimora's ledger.

You already have IDENTITY_UNCERTAIN, which saves the safety model.

But the ledger bootstrap/recovery semantics need to be explicit.

P1.

P1-4 — IDENTITY_UNCERTAIN “treated as deleted + new” conflicts slightly with the new usage model

You correctly say uncertainty must never be coerced.

But:

“treated as DELETED + NEW”

can have downstream consequences beyond history.

Suppose the old symbol is still clearly referenced by a consumer, but identity resolution between revisions is uncertain.

The system must not accidentally convert that uncertainty into:

SYMBOL_DELETED

and then produce:

VIOLATED

The text says historical continuity is broken, which is correct.

But the proof engine must distinguish:

historical identity uncertainty

from:

proven current symbol deletion

Otherwise conservative identity handling can paradoxically create a false violation.

I would explicitly add:

IDENTITY_UNCERTAIN may break historical mining continuity but MUST NOT itself constitute SYMBOL_DELETED compatibility evidence.

P1.

P1-5 — UsageSiteStatus still mixes temporal dimensions

The type says:

ACTIVE = usage present at R-1 and active at R
ADAPTED_SAME_COMMIT
REMOVED_SAME_COMMIT
RE_EXPORTED

This is convenient, but semantically these are not all the same dimension.

You're mixing:

existence at R-1;
existence at R;
changed/not changed;
semantic role.

A cleaner model would be:

existenceAtParent: PRESENT | ABSENT
existenceAtCandidate: PRESENT | ABSENT

mutationStatus:
  UNCHANGED
  CHANGED
  REMOVED

usageRole:
  DIRECT
  RE_EXPORT
  INHERITANCE
  ...

Then derive the lifecycle status.

This becomes important because your new rule must distinguish:

CHANGED

from:

ADAPTED_AND_COMPATIBLE

You shouldn't encode a semantic conclusion into an initial discovery status.

P1.

P1-6 — BINDING_ONLY is still potentially contradictory

You say:

binding exists but no direct usage sites found

and then:

treated as UNDECIDABLE_TS_SUBSET_EXCEEDED or potential false negatives depending on reference form.

This is not deterministic enough for a proof engine.

The engine needs:

BINDING_ONLY + supported reference form

→ exact state.

Not:

or annotated as potential false negatives

That phrase is benchmark language, not execution semantics.

Define exactly when it is:

irrelevant,
unresolved usage,
unsupported construct,
UNKNOWN.

P1.

P1-7 — The oracle is independent, but grep is not equivalent to product semantics

The oracle requirement is much better now:

Product uses indexed AST/reference engine; oracle uses manual/IDE/grep-based enumeration.

Good.

But:

“grep-based static search”

is not a credible independent implementation for some language semantics.

It can be useful as an independent cross-check, but not as the normative oracle mechanism for:

overload resolution;
inheritance;
aliases;
TypeScript type relationships;
Java method overriding.

The important thing is not that the oracle is manual.

It's that it uses a semantically independent mechanism.

I would phrase it as:

Independent reference enumeration and adjudication, not necessarily a specific tool.

P1.

P1-8 — ADV-NEW-2 is not actually testing enumeration completeness

This deserves separate emphasis from the contradiction.

The fixture says:

one known compatible consumer exists, but wildcard re-export could expose unknown consumers.

That's really testing:

unsupported/uncertain export traversal

not general:

You need at least one fixture where:

repository contains a second consumer

but the discovery engine is deliberately prevented from seeing it unless completeness accounting works correctly.

Otherwise you're mostly testing the status label, not the completeness proof.

I'd add:

ADV-NEW-3:
B = compatible consumer
C = incompatible consumer
C hidden behind supported-but-nontrivial reference chain
ASSERT discovery finds C
ASSERT verdict = VIOLATED

This would be far more valuable.

P1-9 — The new universal algebra is good, but the empty-set case is unspecified

Suppose:

ConsumerClosure = {}

and:

DISCOVERY_COMPLETE

What is the verdict?

Mathematically:

∀ u ∈ ∅, compatible(u)

is vacuously true.

So you'd emit:

PRESERVED

But is that intended?

For a mutation with no consumers, I'd expect:

NOT_APPLICABLE

or possibly:

PRESERVED

depending on what PRESERVED means.

This must be explicit.

Otherwise a trivial mutation with zero consumers can become an authoritative preservation result accidentally.

P1.

P2 — Good fixes that I would keep

Several changes are solid and should remain:

Predicate polarity

Changing the boundary predicate to a positive invariant is cleaner:

BOUNDARY_INTEGRITY_MAINTAINED.

Algorithm registry

The explicit registry with specification version and contract hash is good architecture.

Annotation provenance

Keeping rawAnnotationText while guaranteeing the engine doesn't interpret it is a good future-proofing measure.

Explicit UNKNOWN semantics

The distinction is now crisp:

UNKNOWN = semantic question undecidable; INSUFFICIENT_EVIDENCE = required evidence unavailable.

Lifecycle policy labeling

Explicitly marking N_total_viol <= 1 as a lifecycle policy rather than epistemic truth is correct.

The most important correction

If you only fix one thing, fix this:

Don't model “adapted” as a reason to skip proof.

The correct pipeline is:

Provider mutation
       │
       ▼
Complete UsageClosure
       │
       ├── removed same commit ───────► excluded
       │
       ├── unchanged ─────────────────► evaluate against NEW contract
       │
       └── changed same commit ───────► evaluate against NEW contract
                                              │
                                    ┌─────────┼─────────┐
                                    ▼         ▼         ▼
                               COMPATIBLE INCOMPATIBLE UNDECIDABLE
                                    │         │         │
                                    ▼         ▼         ▼
                               PRESERVED   VIOLATED   UNKNOWN

“Adapted” should be an explanatory/provenance classification, not a proof shortcut.

Revised formal algebra I'd freeze

I would make this the canonical rule:

VIOLATED =
  ∃ usage u:
    u is relevant
    AND u is evaluable
    AND Compatibility(u, R-1 → R) = INCOMPATIBLE

PRESERVED =
  DiscoveryCompleteness = DISCOVERY_COMPLETE
  AND no relevant usage is IDENTITY_UNCERTAIN
  AND ∀ relevant usage u:
       Compatibility(u, R-1 → R) = COMPATIBLE

UNKNOWN =
  no proven incompatible usage
  AND at least one relevant usage cannot be conclusively evaluated
  OR discovery completeness != DISCOVERY_COMPLETE

INSUFFICIENT_EVIDENCE =
  mandatory evidence unavailable/unparseable

And:

REMOVED_SAME_COMMIT

is the only usage that disappears from the universal domain.

That would make the epistemology extremely hard to accidentally violate.

Final scorecard
Area	V32.5
Historical ≠ causal	✅ PASS
Explicit proposition	✅ PASS
Dual pipeline	✅ PASS
Deterministic algorithm registry	✅ PASS
State invariants	✅ PASS
Quantifier algebra	✅ Major improvement
Usage-site granularity	✅ PASS
Consumer discovery vs resolution	✅ PASS
Six reference-form model	⚠️ P1 — algorithms not fully specified
Adaptation semantics	❌ P0
Identity uncertainty handling	❌ P0
Wildcard re-export semantics	❌ P0 contradiction
Persistent identity model	⚠️ P1
TS scope	✅ PASS
Java scope	✅ PASS
Oracle independence	⚠️ P1
Lifecycle	✅ PASS
Statistical epistemology	✅ PASS
Boundary authority	✅ PASS
Benchmark cardinality	✅ PASS
Annotation provenance	✅ PASS
UNKNOWN semantics	✅ PASS
FINAL: NO-GO

But this is a much healthier NO-GO than V32.4.

V32.4 had a fundamental completeness problem.

V32.5 now has the right conceptual architecture:

discovery → usage enumeration → per-usage proof → quantified rollup

The remaining failures are mostly formal consistency failures inside that architecture, rather than a missing architectural layer.

I would make V32.6 a very narrow “Proof Rollup & State Semantics” pass, not another broad redesign.

The three things that absolutely must be fixed before freeze are:

same-commit adaptation must be compatibility-checked;
identity uncertainty must block PRESERVED;
wildcard re-export must have one—and only one—defined completeness semantics.

Once those are fixed, I would expect this to be very close to genuine implementation-freeze quality, assuming the actual implementation later proves the specification rather than merely reproducing its labels.