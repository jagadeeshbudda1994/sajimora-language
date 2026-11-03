# F0 certification refactor handoff — 2026-09-29

**Resumed 2026-09-30:** use `F0_REFACTOR_HANDOFF_2026-09-30.md` for the latest changes, validation and remaining work. The original discovery failure below was repaired; this file is historical context.

## Authorization and stopping rule

User authorized implementing the generic certification methodology discussed in this chat. Monitor the account's five-hour usage window with `get_usage_limits`; stop at 90% used and report completed/remaining work. Initial usage was 18%; latest reading before writing this handoff was 84%. Do not confuse this with a five-hour wall-clock deadline. The usage is account-wide. Recheck on resume.

## Workspace

Work is in E:/sajimora-v32. The checkout already contained substantial modified and untracked work, including most production/Java modules. No commits, staging, dependency installations, deployment, or destructive cleanup were performed. Do not reset the working tree. Ordinary `git diff` omits many edited files because they were already untracked.

## Completed in this session

1. Replaced the globally callable `attestVerifiedVerdict` with `EvidenceAcceptanceSession` in `packages/core/src/sajimora/verification/AcceptedEvidence.ts`. Checkers are registered by the trusted composition root, separately from producers. Acceptance is execution-local, bound to the obligation, provenance, property, scope and repository snapshot inventory. Mutation and cross-session/serialized replay invalidate acceptance. V8 fingerprints preserve signed zero and undefined. This is an in-process trust boundary, not a sandbox against malicious loaded modules; registered checkers remain trusted code.
2. ProductionVerificationCore independently checks F0/witness proposals before accounting; rejected evidence becomes UNKNOWN. ConservationGate and VerdictAuthorityBridge consume that session. No production F0 checker is registered yet.
3. Added `TypeScriptNumericWitnessChecker.ts`: independent source replay of the existing restricted numeric witness profile, with SHA-256/byte-length checks, exact function admission, finite inputs, expression budget, no repository-code execution, rejection of module initialization/rebinding, and IEEE-754 result comparison. Operational evaluator now only proposes witnesses. Worker and TypeScript campaign/test composition roots register the checker.
4. Java V1 proof checking no longer promotes internally consistent but source-unverified DAGs. Direct subtype assertions reject. F1 cannot bypass this or accept an unverifiable F0 baseline. These are **quarantines, not a completed replacement Java proof system**.
5. JavaCertificationEvaluator no longer treats missing benchmarks/adversarial evidence as success or asserts source sealing/coverage. Empty obligations cannot promote. JavaPerConsumerCertification keeps computed source/binary compatibility as advisory candidates but returns UNCERTIFIED verification statuses.
6. Added duplicate/altered/undiscovered reference checks in ConservationGate. TypeScript discovery deduplicates exactly equal records and rejects conflicting records. Discovered a parent/candidate dynamic-boundary ID collision and included snapshot ID in the dynamic boundary ID. Latest integration rerun was pending when this file was first written; see final chat update.
7. Removed unconditional mathematical-soundness wording from text reports; Java text reports expose proof blockers. Audit rows retain separate advisory source/binary candidate fields.
8. Added `EvidenceAcceptanceBoundary.test.ts` and `JavaCertificationBoundary.test.ts`; updated aggregation fixtures to use explicitly registered test checkers. Replaced stale Phase 7 metadata-only/heuristic expectations with 15 source-backed admission and counterexample regressions. Updated J7/J11/Java soundness assertions to require advisory status while preserving candidate-semantics checks.

## Validation

Passed during this session:

- `node node_modules/typescript/bin/tsc -p packages/core/tsconfig.json --noEmit --pretty false`
- `node node_modules/typescript/bin/tsc -p packages/analysis/tsconfig.json --noEmit --pretty false`
- Generic ProductionVerificationCore tests (6 cases).
- TypeScript Phase 0 certification tests (18 fixtures).
- TypeScript Phase 7 operational tests (15 source-backed cases).
- New evidence acceptance and Java certification boundary regressions.
- Java J7 certification tests, J11 F1 tests, J9 CLI/reporting tests.
- `node node_modules/vitest/vitest.mjs run packages/analysis/tests/sajimora/JavaSoundnessInvariants.test.ts --maxWorkers=1 --minWorkers=1 --silent` (14 tests).
- `scripts/sajimora/twoPanelReport.test.ts`.
- TypeScript production integration passed before the stricter discovery accounting. Its later duplicate-reference failure exposed the snapshot ID collision described above; rerun result must be checked.

Known failure still requiring investigation:

- `TypeScriptProductionAdversarial.test.ts`: `Expected DYNAMIC_PROPERTY_INDEX boundary obligation!` around line 296. Do not weaken the assertion without investigating discovery scope/taxonomy. Its pipeline run otherwise returned VIOLATED with conservation satisfied. No pre-change run of this suite was recorded, so do not label it a proven pre-existing failure.

Not completed: full repository test suite or performance qualification. Many older Java suites may still expect unsafe V1 certification and require deliberate migration. Java audit tests regenerate `artifacts/real_java_audit_*` outputs; these now record reduced formal coverage. Test success is not a machine-checked soundness theorem.

## Next work, in order

1. Finish safety-stage review: rerun integration after dynamic-boundary ID repair, investigate adversarial discovery failure, add explicit core integration cases showing rejected evidence becomes UNKNOWN. Audit other snapshot-scoped reference IDs (parse failures etc.). Check the full set of production/campaign constructors for checker registration.
2. Complete the Java replacement as a **new versioned source-bound profile**: verified source/environment facts, explicit proposition types, exact root-obligation relation and member binding, sound leaf rules, independent source/binary checks, verified coverage and receipts. Do not re-enable V1 just to recover coverage. Hashes and producer-supplied booleans are not source proofs.
3. Complete TypeScriptProductionF0Materializer from actual sealed snapshots, not campaign placeholders. It still returns undefined. The production adapter does not yet invoke F0ProofLane. Harden ProductionF0BundleProvider beyond target name/revision IDs: exact target declaration, consumer anchor, property, source bytes and complete obligation set. Preserve existing certified orchestrator gates.
4. Establish independently checked discovery/obligation coverage. Current accounting verifies consistency of supplied references; it does not prove discovery completeness. Snapshot-inventory fingerprinting currently scales with file count per acceptance check; benchmark/optimize without removing binding checks.
5. Introduce separate Java–JSON–TypeScript wire profile: versioned semantic IR, actual serializer/decoder semantics, explicit endpoint mapping, request/response directionality, safe integer/string codecs, null versus missing, consumer preconditions. **Not started in this window.**
6. Prove checker/rule soundness in a proof assistant with a documented trusted computing base and implementation correspondence. No Lean/Rocq/Isabelle proof was created. Extend behavioral/stateful profiles only afterward. Runtime test deferral remains disabled.

## Main edited areas

- `packages/core/src/sajimora/verification/{AcceptedEvidence,ConservationGate,ProductionVerificationCore,VerdictAuthorityBridge,index}.ts`
- `packages/analysis/src/sajimora/languages/typescript/production/{TypeScriptNumericWitnessChecker,TypeScriptOperationalEvaluator,TypeScriptProductionAdapter,ScopeIsolationEngine,index}.ts`
- `packages/analysis/src/sajimora/languages/java/certified/{JavaProofChecker,JavaRuleRegistry,JavaCertificationEvaluator,JavaPerConsumerCertification,JavaF1ProofChecker}.ts`
- `packages/analysis/src/sajimora/advisory/JavaTwoPanelReport.ts`
- `scripts/sajimora/{productionWorker.cjs,twoPanelReport.ts}`
- `scripts/campaign/{run_production_coverage_campaign,semantic_coverage_campaign_v1,test_single_real_case,run_real_java_audit}.ts`
- Boundary, production, Phase 0/7, J7/J9/J11, and Java soundness tests mentioned above.

The frozen VerdictAuthority and existing TypeScript certified kernel were not changed in this session.
