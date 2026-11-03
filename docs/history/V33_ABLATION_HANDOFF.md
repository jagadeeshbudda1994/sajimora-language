# V33 Ablation Handoff

## Current state

- Baseline 108-case campaign: 0 certified, 108 unknown, proof-path violations 0.
- Eight synthetic fixtures have independent TypeScript ground truth: 4 preserved, 4 violated.
- Sealed parent/candidate filesystems, closures, identity correspondence, obligations, proofs, coverage, and evidence bundles are produced.
- Flag-off orchestrator run is safe and operational:
  - CASE-2A, CASE-3A, CASE-4A: `PRESERVED`
  - CASE-2B, CASE-3B: `VIOLATED`
  - CASE-1A, CASE-1B, CASE-4B: `UNKNOWN` at semantic scope due unsupported binary expressions.

## Important safety status

- `ENABLE_TARGET_SCOPED_ADMISSION` remains disabled by default.
- The target envelope contract, target declaration checks, scoped import checks, and AST selector are implemented and tested.
- Do not enable flag-on mode yet: admission producer and verifier must receive the same envelope or the certificate fails closed with `EDGE_OMISSION`.

## First task tomorrow

Construct each parent/candidate target envelope before admission production, pass the exact envelope to both `FragmentAdmissionProducer` calls and both verifier contexts, then rerun the eight-case matrix with flag on. Require no gate bypasses and no certified ground-truth mismatches.

## Key tests

```text
node scripts/test-runtime/run-tsx.cjs packages/analysis/tests/sajimora/certified/TargetScopedEnvelope.test.ts
node scripts/test-runtime/run-tsx.cjs packages/analysis/tests/sajimora/certified/FragmentAdmissionVerifier.test.ts
node scripts/test-runtime/run-tsx.cjs scripts/campaign/run_ablation_producers.ts
```
