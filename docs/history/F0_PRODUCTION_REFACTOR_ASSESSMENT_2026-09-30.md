# Production F0 assessment — 2026-09-30

## Decision

Keep the existing orchestration and advisory analysis. Refactor the evidence boundary, source reconstruction, and certification profiles. Do not attempt a universal Java/TypeScript isomorphism or rewrite the whole engine around category theory.

The current production engine is **not ready for final F0 certification**. This audit and its tests establish specific implementation properties; they are not a machine-checked soundness theorem. No runtime-test deferral is justified by this work.

## What the code actually needs

| Area | Observed production implementation | Required work | Current state |
|---|---|---|---|
| Acceptance | `core/.../verification/AcceptedEvidence.ts` registers independent checkers and keeps execution-local receipts | Exact obligation/property/source binding, reject replay and mutation | Implemented for registered profiles; checkers remain trusted code |
| Aggregate verdict | `ProductionVerificationCore.ts`, `VerdictAuthorityBridge.ts` | Reject uncertified positive **and negative** promotion | Compiler-only negative findings remain visible but aggregate UNKNOWN; accepted F0/witness violations can certify. Empty, all-NOT_APPLICABLE, and local formal preservation also remain UNKNOWN until independent discovery coverage is checked |
| Discovery | TS `ScopeIsolationEngine.ts`, `TypeCheckerSemanticAnalyzer.ts`, `ConservationGate.ts`, `TypeScriptDirectCallCoverageChecker.ts`, `TypeScriptBooleanClosedCoverageChecker.ts` | Complete independently reconstructed consumer domain | Execution-local coverage acceptance and a narrow closed-snapshot import-and-call checker are implemented and registered for the finite Boolean production profile. V3 covers multiple changed functions, direct named aliases and relative imports with constrained config files. Neither checker covers re-exports, unrelated imports, dynamic access, external consumers or general project builds |
| TS witnesses | `TypeScriptNumericWitnessChecker.ts` | Independent replay from exact bytes, valid profile and counterexample | Implemented for a restricted pure numeric function profile; no preservation claim |
| TS finite Boolean vertical profile | `TypeScriptFiniteBooleanProof.ts`, `TypeScriptFiniteBooleanTypeProof.ts`, `TypeScriptBooleanClosedCoverageChecker.ts` | Exhaustively evaluate a closed typed Boolean function domain and independently check API, direct consumers and reference coverage | Implemented and registered in the production worker. A Git-backed two-file CLI fixture now yields scoped aggregate `CERTIFIED_PRESERVED`/`PRESERVED`, and a counterexample yields `CERTIFIED_VIOLATED`. It does not certify arbitrary JS inputs, bundlers, external consumers or general builds |
| TS F0 bridge | `ProductionF0BundleProvider.ts` | Bind the proof to actual repository bytes, declaration, consumer and property | Hardened; conservative single-call bundle admission only |
| TS general materializer | `TypeScriptProductionF0Materializer.ts` | Produce genuine manifests/closure/admission/identity/obligations/proofs/coverage | Still returns undefined; the finite Boolean source profile is a separate completed narrow F0 path |
| Immutable evidence | TS `SealedFilesystem.ts`, Java `JavaSealedCompilerHost.ts` | Stable source bytes and no mutable public aliases | Defensive copies added; Java later reads now use captured content |
| Java V1/F1 | `JavaProofChecker.ts`, `JavaF1ProofChecker.ts`, `JavaPerConsumerCertification.ts` | Replace producer assertions with source-derived propositions and exact root relations | Quarantined; computed compatibility remains advisory |
| Java source leaves | `JavaPrimitiveInterfaceSourceFacts.ts`, `JavaPrimitiveInterfaceMethodProof.ts`, `JavaPrimitiveInterfaceMethodSetProof.ts` | Start a bounded grammar and exact source-bound finite propositions | Source facts, one method signature, and inclusion of every old declared method are independently replayed; none is registered as an F0 compatibility checker |
| Java general frontend | `JavaTypeIRExtractor.ts`, `JavaSealedCompilerHost.ts` | Admission completeness, verified classpath/resolution, precise declaration/consumer binding | Existing broad parser/resolver is advisory infrastructure, not a proven semantic frontend |
| Java–JSON–TS | No completed codec-bound profile found in this work | Endpoint mapping, serializer/decoder semantics, directional obligations, implementation correspondence | Not implemented |
| Mechanized soundness | No proof-assistant artifact found by the audit search; Lean/Rocq/Isabelle commands unavailable on PATH | Formal model, checked theorem and correspondence to the deployed checker | Not implemented |

Paths in this table are under `packages/core/src/sajimora` or `packages/analysis/src/sajimora`, as appropriate.

This is a substantial change to the **certification subsystem**, not evidence that every production module needs rewriting. A responsible percentage or delivery date requires measuring admitted/unsupported cases on a pinned representative repository corpus. The existing 24-case Java advisory benchmark is too small and measures a different claim.

## Mathematical claim to implement

Use profile-specific refinement with an explicit observable property. For a response endpoint, under verified preconditions and codec semantics:

`EncodedOutputs(Java_new, serializer) ⊆ AcceptedWireValues(TS_consumer, decoder)`.

For requests the direction reverses:

`EncodedRequests(TS_producer, encoder) ⊆ AcceptedWireValues(Java_new, deserializer)`.

These are wire acceptance properties. They do not establish business correctness, termination, authorization, persistence, ordering, precision preservation, or state synchronization unless those observables are included in the model and separately proved. A decoder accepting an imprecisely rounded number does not establish value preservation.

An abstraction must overapproximate the concrete semantics, and the checked abstract property must imply the desired concrete property. A Galois connection by itself is not a proof that arbitrary Java and TypeScript code cannot fail at runtime. Abstract interpretation explicitly supports sound but incomplete approximations: [Cousot and Cousot, POPL 1977](https://www.di.ens.fr/~cousot/COUSOTpapers/POPL77.shtml).

Isomorphism is generally stronger than compatibility requires. Category-theoretic structure can describe a model, but it does not supply the missing source semantics. ASTs are useful inputs to a semantic translation; comparing syntax alone is insufficient. Calculus or vectors have no special advantage for these discrete type/codec obligations unless a particular program's semantics calls for them. Stateful properties may need simulation/refinement; bisimulation is appropriate only when the specified observations require matching behavior in both directions.

## First Java source-fact profile

`JAVA_PRIMITIVE_INTERFACE_SOURCE_FACTS_V1` reads a unique tracked `.java` file, validates SHA-256, byte length and text/binary agreement, and consumes every token in this grammar:

```text
File   := [package Id (. Id)* ;] public interface Id { Method+ }
Method := [public] [abstract] (Primitive | void) Id (Params?) ;
Params := Primitive Id (, Primitive Id)*
```

Only the eight Java primitive parameter types are admitted. The profile rejects Unicode escapes/non-ASCII input, reference types, arrays, overloads, inheritance, generics, annotations, bodies, Object method names and syntax outside the grammar. It bounds input size, token count, methods and parameters. These exclusions are intentional scope limits.

The result means “these declared method facts were reconstructed from these bytes.” It does **not** mean source compatibility, binary compatibility, interface implementer compatibility, behavior preservation or F0 certification. No general parser IR or producer boolean is accepted as a substitute for reading the source.

The added method proof checks, for a named method `m`, whether its primitive parameter and result tuple in the candidate equals the parent's. The finite set proof checks `∀m ∈ Methods(parent), signature(candidate,m) = signature(parent,m)` by requiring one checked member proof for every independently reconstructed parent method. Both roots are tied to repository ID, snapshot IDs, paths and interface name. This proves only a proposition about declarations in the admitted source files. It does not account for newly added abstract methods, implementers, callers, classpath, compiler behavior, runtime behavior, or cross-language serialization. Even the source-fact grammar and replay checker have not been mechanically proved sound against the Java language specification.

The certified TypeScript environment verifier currently checks manifest consistency and sealed bytes but does not independently derive the compiler distribution digest, effective compiler options, Git object identity, or historical build basis. Some campaign fixtures use synthetic metadata. A production F0 materializer must supply independently verifiable evidence for these fields before a formal result can be trusted as a claim about the actual build; matching a manifest's own hash is not enough.

An additional production lane proves a **different, narrower property** without pretending to satisfy that general PR0–PR5 environment model: an exported function with at most eight explicitly Boolean parameters, explicit Boolean result, one return statement, and only Boolean literals, parameters, `!`, `&&`, `||`, `===`, `!==`, parentheses and conditionals has a finite typed input domain. The checker reads and hashes both source files, rejects all other source statements/expressions, computes all `2^n` outputs, and replays the proposed trace. It records the parser version and distribution-file hash. A `PRESERVED` behavior route means equality **on all Boolean tuples in this grammar**. Exact Boolean API signatures, unchanged direct named imports, Boolean-literal calls and all admitted import/call references are checked separately. In a closed two-file, one-project Git-backed CLI fixture, these checks combine into aggregate `CERTIFIED_PRESERVED`; a changed Boolean output yields `CERTIFIED_VIOLATED`. The artifact marks the input domain explicitly. This says nothing about JavaScript callers passing non-Boolean values, arbitrary build transformations, external consumers, or unsupported API/consumer routes. The deployed code is still not backed by a mechanized checker-correctness theorem, so this is not final repository-wide F0 certification.

Unicode escapes must be handled before comment removal because Java translates them before tokenization. The profile conservatively rejects backslashes before skipping comments. See [JLS 25 lexical structure](https://docs.oracle.com/javase/specs/jls/se25/html/jls-3.html) and [interface declarations and members](https://docs.oracle.com/javase/specs/jls/se25/html/jls-9.html).

Before promotion, prove at least:

1. Parser admission implies complete recognition of the declared profile; every admitted declaration is represented exactly once.
2. Extracted facts correspond to the specified source semantics, with environment assumptions stated.
3. Each rule preserves the meaning of its exact proposition; the root proposition equals the requested obligation.
4. Acceptance implies the requested property under the admitted environment and verified coverage.
5. The deployed implementation corresponds to the proved checker. Testing and matching hashes do not discharge this obligation.

## Implementation sequence and release gates

1. **Finish source/environment trust.** Add immutable snapshots and verified identities/resolution to any remaining profile. Audit Java duplicate FQCNs and external classpath assumptions. `JavaSealedCompilerHost` still has advisory shortcuts (for example qualified `java.lang`/`java.util` names); they must not feed formal leaves as verified declarations.
2. **Complete one Java compatibility proof profile.** The declaration proposition roots are in place. Add verified project/classpath semantics, exhaustive caller and implementer obligations, and a rule connecting those obligations to a precisely scoped compatibility claim. Keep source and binary compatibility separate; do not reenable V1 broadly.
3. **Complete TS production materialization.** Produce actual sealed inputs, replay the existing gates, expose per-obligation checked results for multi-consumer bundles, register a dedicated independent checker, and add end-to-end source-backed positive and negative cases. The current bridge intentionally declines multi-obligation bundles to avoid attributing another route's violation to the requested route.
4. **Prove discovery coverage.** Independently reconstruct the finite admitted domain, including boundaries. A ledger with zero dropped supplied references is not enough. Make absent coverage explicit in certificate scope.
5. **Add wire semantics.** Pin Jackson options/custom serializers, JSON number/string representations, TypeScript decoder/runtime validation and endpoint correspondence. Specify null versus missing, enums, collections, exceptions and numeric precision. Unknown custom code must remain a boundary.
6. **Mechanize and qualify.** Check the soundness theorem, record the trusted computing base, benchmark a representative pinned corpus, and audit false promotion separately from coverage. Expand grammar only with corresponding rules and proofs.

The narrow source-fact profile is deliberately not connected to Java V1 promotion. The dormant TS materializer is deliberately not filled with fabricated scalar or campaign evidence. These are remaining implementation tasks, not completed certification.
