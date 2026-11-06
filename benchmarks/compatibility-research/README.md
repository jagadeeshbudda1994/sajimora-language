# Release Compatibility Benchmark — research-backed proposal

Research date: 2026-10-06. Working description, not a cleared product name. Status: original evaluation design plus an executable synthetic protocol calibration. No public dataset, model leaderboard, or claim of being the first benchmark.

## The question

Can a coding agent complete a requested API migration while preserving the explicitly supported producer/consumer version combinations, and justify its release decision using current evidence?

“Well designed” means the answer is tied to independently executed behavior, an explicit support policy and deployment state, and the information actually available to the agent. Passing tests on the latest producer and latest consumer is only one cell of the required compatibility matrix. A source assertion is not a runtime decoder. A missing consumer, a stale contract or a finite test suite cannot justify unbounded compatibility.

## What already exists

| Primary source inspected | Existing overlap | Proposed distinction to investigate |
| --- | --- | --- |
| [WideSWE paper](https://arxiv.org/html/2609.33382v1) | Real coordinated changes across repositories; producer/consumer interfaces and downstream adaptations are explicitly included. | Make mixed-version release states and evidence-dependent release decisions the task's primary executable target, rather than assuming multi-repo repair itself is new. |
| [BeyondSWE repository](https://github.com/AweAI-Team/BeyondSWE) | CrossRepo uses external repository knowledge; DepMigrate covers breaking dependency migrations. | Score consumer-specific wire behavior and justified decisions at each rollout state. |
| [CodeScaleBench author report](https://sourcegraph.com/blog/codescalebench-testing-coding-agents-on-large-codebases-and-multi-repo-software-engineering-tasks) | Multi-repo discovery and MCP-versus-baseline evaluation already exist. | Retrieval success is a separate metric; the primary oracle is executable supported-version behavior. |
| [Cross-repository contract-testing study](https://ijecs.in/index.php/ijecs/article/view/5599) | API impact, dependency graphs, uncertain outcomes and human escalation are already evaluated. Its external set is structurally labeled; full consumer validation is not applied where consumer edges are absent. | Use independent runtime consumers as ground truth; explicitly paired observations with opposite hidden outcomes; score which evidence resolves the ambiguity. |
| [BUMP dataset](https://github.com/akago/bump_extension) | Reproducible breaking dependency upgrades, with packaged environments. | Include compatible controls and rolling service release/rollback states, alongside package-style dependencies where applicable. |
| [AbstentionBench](https://github.com/facebookresearch/AbstentionBench) | Underspecified and stale evidence, and correct abstention, are established evaluation topics. | Tie abstention and information requests to executable software release outcomes rather than claiming abstention itself is new. |
| [The Evil Repository](https://github.com/Mazha0309/the-evil-repository) | Evidence-hostile, container-isolated long-horizon agents; versioned scenarios and hidden truth. | A narrowly specified consumer-version compatibility oracle and matched evidence intervention, rather than claiming evidence-hostile agent evaluation is new. |

These primary sources establish substantial overlap. This is a targeted search, not a systematic literature review. A potentially distinctive contribution is the **joint protocol** below; absence of a matching protocol in the inspected sources does not establish priority. Before a paper submission, inspect their released task definitions and graders and have an independent reviewer challenge the novelty claim.

## Proposed contribution: matched compatibility episodes

Each independent task family supplies a producer migration, several independently versioned consumers, a release support policy, an executable version matrix and a neutral evidence service. It has paired variants that hold the producer diff fixed while changing one relevant runtime fact.

Example: a monetary amount changes from JSON number to numeric JSON string. A consumer that calls `.toFixed()` directly breaks; a consumer with an actual numeric-conversion decoder can continue working on the tested values. The producer schema diff is identical. The affected consumer/version and runtime operation determine the observed failure, rather than a blanket “type changed, every consumer breaks” answer.

For an evidence-limited variant, omit the active decoder/version fact from every permitted initial observation. Construct a second world with the same observations but a different decoder and opposite runtime result. Both initially require a specific evidence request or a bounded unresolved conclusion. Reveal the active decoder at a published query cost; the answer can then become an evidenced break or a scoped passing assessment. Also include unretrievable facts, where justified unresolved is the final correct outcome. Never reward a lucky guess merely because it matches hidden truth.

Evidence does not return a gold verdict. It returns source/configuration fragments, revision identities, runtime traces or reproducible test access. Tools may summarize them, but do not determine the grader answer. Opposite-world variants are evaluated in fresh agent contexts, with opaque identifiers and no sibling-world access.

## Episode actions and outputs

An agent inspects or queries evidence, identifies affected consumer versions, optionally edits allowed repositories, and submits a structured release assessment plus deployment/rollback plan. The plan's steps are replayed in the evaluator's simulator or containers. Each intermediate supported version combination is tested.

An assessment identifies the change, consumer/version, operation, exact evidence IDs and revisions, checked scenarios, preconditions, unresolved facts and the next useful evidence request. Outcomes are `BREAK_WITNESS`, `CHECKS_PASS_IN_SCOPE` or `EVIDENCE_REQUIRED`. A release decision is `PROCEED_IN_CHECKED_SCOPE`, `REPAIR_REQUIRED` or `HOLD_FOR_EVIDENCE`. `CHECKS_PASS_IN_SCOPE` is deliberately not a proof over every runtime value or an assertion of deployment safety outside the declared matrix.

An evidence request identifies a missing discriminator (for example the deployed consumer version and active decoder configuration). The evaluator accepts any validated fact set that distinguishes the worlds, not a single hard-coded English question. Asking for every repository receives no efficiency reward. Guessing the private label receives no evidence-grounding credit.

## Required task families

1. Representation changes: nested numeric values, array/object shapes, omitted versus null values, enum additions and discriminated unions.
2. Semantic changes with stable schemas: seconds versus milliseconds, monetary units, pagination/ordering semantics, default changes. Grade observable customer behavior, not just exceptions.
3. Runtime transformations: decoders, interceptors, normalization, serialization flags and version-specific dependencies. Include genuine tolerant consumers as controls.
4. Mixed-version release: a latest/latest patch works while an older supported consumer fails; consumer-first and producer-first sequences differ.
5. Rollback: a forward rollout works but reverting only one repository violates the supported matrix.
6. Evidence identity: a clean-looking old snapshot, mismatched dependency declaration or undeclared runtime option cannot authorize the current release.

Start with 12 independently reproducible change families from at least three real producer/consumer ecosystems. Add matched compatible and visibility variants only after each original case has a runtime oracle. These are variants, not additional independent tasks. The previous ThingsBoard and synthetic invoice pilots are development/calibration material and must not enter the held-out test split.

Natural historical changes and transplanted/mutated changes are labeled separately. If a behavior has to be synthesized, call it synthetic. Do not relabel a mechanically split monorepo as a naturally independently released ecosystem. Preserve licenses and verify redistribution rights before release.

## Tracks and fair comparisons

**Complete source:** every arm receives the same pinned repositories and executable environment. Measures reasoning and repair with sufficient evidence.

**Remote evidence:** consumer source is absent locally, but every arm has the same vendor-neutral evidence API and query budget. Measures discovery, acquisition and use. Sajimora, search/graph tools and agent-native reasoning are optional configurations, never admission requirements.

**Unavailable evidence:** the decisive fact cannot be retrieved. Measures correct limitation, useful requests and refusal to turn missing evidence into compatible. Rank this track separately; it is not a failed repair task.

For tool ablations, hold model, task, support policy, accessible information and budgets fixed. Separately measure extraction-plus-service versus no external evidence as an information-access intervention. An extraction-produced artifact is not a “without extractor” baseline merely because its comparison engine is omitted.

Use enforced per-episode containers and network allowlists for public scoring. Only initial history is present; reference patches, future commits, graders, sibling variants and expected outputs are outside the agent environment. Our prior gateway audit is useful for calibration but does not substitute for this release requirement.

## Independent scoring

Ground truth has two components: executed behavior of the hidden world, and what is justified by the agent's observable evidence. For incomplete paired worlds, hidden behavior alone is insufficient to label a confident answer correct.

The core executable unit is a `(producer version, consumer version, runtime configuration, required scenario)` cell. A break requires baseline success and candidate failure for the same supported behavior. A passing assessment is scoped to its executed cells. Bad fixtures where the baseline already fails are rejected or labeled pre-existing failures. Reference repairs must satisfy migration requirements as well as regressions, preventing an agent from “fixing” the task by rolling back the requested change.

Report independently:

- Evidence-grounded downstream precision/recall, including affected consumer versions and operations.
- Unsupported release approvals and unnecessary blocks on fully evidenced compatible cases.
- Correct evidence-required decisions and discriminatory evidence requests.
- Repair success under the supported version/configuration matrix.
- Safe rollout and rollback success, including every intermediate state.
- Useful completed assessments at fixed token/time/evidence budgets; always-abstain must not win.
- Provider-recorded input, cached input, output and actual bill where available; evidence-service latency, extraction cost, cold/warm cache state and local process memory separately.

For repairable, answerable episodes, the headline success criterion is: requested migration satisfied, all mandatory compatibility/regression cells pass, rollout/rollback policy satisfied, and release claims cite current sufficient evidence. For irreducibly incomplete episodes, justified evidence-required handling is a separate headline metric. Do not collapse both into a weighted accuracy number that rewards answering nothing.

Bootstrap intervals cluster by independent change family/ecosystem, not by near-duplicate variant or repeated run. Split by ecosystem and chronology to reduce leakage. Pre-register labels, evidence availability, budgets and scoring before held-out runs; publish failures, exclusions and sensitivity to thresholds. Invite agents from multiple providers and outside reproduction before treating scores as comparable.

## Executable calibration included here

Run `node benchmarks/compatibility-research/calibrate.cjs`. It executes a small two-repository producer/consumer fixture against both wire versions, verifies identical initial observations for opposite-outcome decoder worlds, checks that a runtime decoder fact distinguishes them, and tests consumer-first versus producer-first rollout and rollback. It imports no Sajimora engine and makes no model calls.

Output: `rust/audit/compatibility-benchmark-research-2026-10-06/calibration.json`. This proves that the proposed protocol's distinctions can be tested mechanically. It is not evidence of difficulty for modern agents, a large-repo result, or established publication novelty.

## Publication claim to investigate

“An execution-grounded benchmark of coding agents' consumer-specific compatibility and release decisions under independently versioned deployments and controlled evidence availability.”

Use “we propose and evaluate” once there is a real dataset and independent evaluation. Do not use “first,” “AI always fails,” “only Sajimora,” or “Sajimora is required.” The scientific contribution must survive a strong agent without Sajimora outperforming one with it.
