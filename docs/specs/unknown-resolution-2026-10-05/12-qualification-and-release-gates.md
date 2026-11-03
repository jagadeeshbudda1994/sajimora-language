# Spec 12 — Qualification that measures customer value

Status: proposed mandatory acceptance plan. Owners: fixtures, test harness, report validation. Applies to all specs.

## Success criteria

A lower blocker count is diagnostic, not product success. Count distinct changes, calls, completed obligations and confirmed breaks separately. Do not combine occurrence totals into affected-customer counts. The current 761-call ThingsBoard snapshot is a coverage fixture, not a historical break-detection accuracy dataset.

Build a versioned truth corpus of real adjudicated changes plus seeded mutations: endpoint delete, wire rename, required request field, query/header acceptance narrowing, enum member changes, recursive nested rename, serializer rename, RxJS projection, template access, binary mode, schema contradiction and cross-service route collision. Include coordinated safe refactors and untouched negative controls. Pin producer/consumer commits, dependency manifests and profiles.

## Test layers

1. Transfer-rule tests check lexical identity, conservative joins, precise field effects and encoder semantics.
2. Differential semantic tests compare finite normalized types with the pinned compiler and framework parser; they do not treat compiler assignability as a wire oracle.
3. Inclusion tests check recursive graphs with finite unfoldings, counterexamples and adversarial union cycles. Unsupported cases must stay outside the proven fragment.
4. Repository tests reproduce frozen artifacts, call inventory and historical profile. Mutation tests require expected finding path and consumer witness, not only an exit code.
5. Bounded execution tests exercise worker crashes, timeout, memory admission, cancellation, stale cache, lock changes and incomplete publication. Verify real process-tree private commit as well as sampled RSS.
6. Report tests ensure partial scope cannot become globally safe, raw internal gaps are grouped with exact next actions, and observed failures remain visible.

## Proposed launch gates

Declare the supported analysis fragment before testing. On its qualified truth corpus: every seeded supported break detected with a correct witness; no negative control reported as a proved break; no stale-cache or incomplete-generation result reported compatible. For adjudicated real changes publish measured precision, recall and abstention/coverage with sample size; zero failures on a finite corpus is not a universal accuracy claim.

Customer pilot: report investigator time saved against manual investigation, percentage of changed APIs assessed, evidence request burden, first useful result latency and total audit duration. Require a substantial measured increase from the present zero newly-qualified-call outcome on the frozen fixture or a justified changed-obligation metric. Do not prescribe a fake numeric coverage guarantee before the independent inventory exists.

For the 5–10 second demo target, predefine machine, cache/network state and repository/history workloads; record p50/p95 over repeated runs with no-break cases. Full six-month history completion gets a separate SLO. Release latency claims only for the tested workload envelope.

## Deliverables and stop conditions

Emit manifests, source/profile hashes, test results, truth judgments, grouped evidence gaps and performance traces. Maintain old structural incremental baseline and release checker hash. Stop a release on false preserved results, identity loss, unmeasured memory violations, inability to reproduce historical dependency context or report claims exceeding proof. Do not stop emitting valid findings because unrelated jobs need evidence.

## Research basis

This is an original proposed acceptance plan grounded in the local benchmark and code review. It deliberately makes no unverified market claim, detection percentage or runtime guarantee.
