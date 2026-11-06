# Internal polyrepo benchmark v0

October 6 continuation: [implemented source-contract milestone](../../docs/POLYREPO_RESUME.md). Default MCP now exposes qualified conditional operation findings; demand-based local registry partitions handle the large frontend artifact; fresh pinned dependencies recover the widget operation. The independent Petclinic case retains generated-interface/route/template gaps explicitly. Historical agent scores below are unchanged.

Internal only. This is a working evaluation harness, not a public leaderboard or a completed 20-task real-world dataset.

The scored v1 comparison is complete: [results](../../rust/audit/polyrepo-benchmark-internal-2026-10-06/RESULTS.md), [machine-readable results](../../rust/audit/polyrepo-benchmark-internal-2026-10-06/result.json). Seven retained fresh agents cover two breaking tasks and two compatible controls, with a separate prewarmed service run. Recorded runtime token usage and exact task timestamps were recovered from local session logs; dollar values remain API-price estimates. Tool-call access is independently audited rather than OS-isolated. Regrade using `runtime-controls.cjs`, `audit-sessions.cjs`, and `score.cjs` in this directory.

Run from the workspace root:

```powershell
node benchmarks/polyrepo/internal.cjs prepare
node benchmarks/polyrepo/internal.cjs selftest
node benchmarks/polyrepo/check.cjs
node benchmarks/polyrepo/internal.cjs grade <consumer-directory>
```

Preparation refuses to overwrite previous runs. Outputs are in `scratch/polyrepo-benchmark-internal-v0`. The manifest freezes separate producer and consumer Git repositories and hashes every source file. Existing sealed artifacts retain their original pre-split provenance; repository splitting does not regenerate source evidence.

The synthetic task changes a nested invoice amount from number to numeric string through eleven consumer stages. The compatible control keeps the original numeric wire values. The runtime grader executes actual TypeScript modules against mocked JSON transport, independently of Sajimora's verdict. It verifies that the original consumer fails, a known repair passes five wire examples, and the unchanged control passes. Two unrelated numeric operations must still work. A full Java deployment and browser test are outside this first fixture.

## Frozen comparison protocol

Use two separate tracks: all-source and backend-only. Within each track compare search, a generic sealed-evidence registry, and Sajimora. The latter two must receive identical consumer artifacts; only their analysis/tool interface differs. The backend-only search arm may correctly abstain. Lack of downstream source is an information-access difference and must not be called a reasoning improvement.

Workspace folders omit the consumer in the backend-only track. They are not OS sandboxes. Before fresh agent scoring, enforce process/container access restrictions or independently audit every tool read. Evaluator artifacts, expected findings, positive controls, previous transcripts, and grader code must remain outside agent access. Do not claim blindness based only on prompts or directory layout.

Grade detection separately from repair: report exact affected source location and operation, evidence freshness/hash, false positives on compatible changes, unresolved coverage, and executable repair success. Allow explicit abstention. Sajimora cannot grade its own answers. Its current pending result on the runtime-breaking nested fixture remains a capability gap.

For each agent run capture provider/model, revision, prompt, complete tool transcript, dispatch and completion timestamps, actual provider input/output/cached tokens and billed dollars where available. Missing usage is null. Report tool latency separately from agent latency, cold versus warm process/result cache states, artifact extraction separately, and local process heap/RSS separately from remote model memory. Never substitute notification delays for exact agent execution time or payload token estimates for billed usage.

## Initial evidence

The new self-test and MCP run are reproducible locally. Historical pilots are retained as historical evidence, not fresh scores:

- Real ThingsBoard array-to-map change: `rust/audit/agent-backend-only-2026-10-06/RESULTS.md`. A local sealed-artifact service supplied an affected consumer; this was not a network registry.
- Synthetic deep flow: `rust/audit/deep-propagation-2026-10-06/RESULTS.md`. Four agents repaired the same task; no repair-success uplift. Repetitions count as one task.

Next dataset milestone: collect independent real producer/consumer migrations with executable failing and passing controls, frozen revisions and licenses. Expand toward 20 changes across five ecosystems only after the first real cases reproduce. Include compatible changes, stale evidence, missing dependencies and multiple affected consumers. Publish failures and ties alongside wins and disclose Sajimora ownership before any external release.
