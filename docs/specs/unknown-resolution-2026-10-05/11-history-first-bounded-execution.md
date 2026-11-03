# Spec 11 — History-first analysis with bounded background work

Status: proposed. Owners: CLI orchestrator, Rust source index, semantic worker pool, SQLite. User target: useful first-install findings within 5–10 seconds on a qualified demo corpus; no measured implementation yet.

## Current state and decision

Latest frontend full extraction takes tens of seconds. Restored Rust structural full indexing previously took roughly 70–85 seconds. Neither is the desired foreground workflow. The rejected 26-minute semantic/report milestone stays archived. Do not attach full repository indexing to a first query.

## Foreground plan

Define the request: branch/head, six-calendar-month boundary, timezone, baseline semantics and audit mode. Separate “changes that ever broke compatibility in the interval” from “net break between interval baseline and head”; they require different comparisons. Preserve merge-parent semantics and historical consumer revision. Six months is not 180 days by accident.

Stream Git commit/file-change metadata and read needed blobs by object ID. Detect API candidates using lightweight language/header fingerprints, configured source roots and dependency/configuration changes. Body-only changes can alter JSON and routes, so signature-only filtering cannot establish complete exclusion. Record candidate-discovery coverage. Prioritize high-confidence endpoint deletions/renames and consumed field changes, not easiest-looking false positives.

For each candidate build a lazy dependency closure: producer endpoint, relevant old/new declarations/config, unique route-linked callers and reachable consumer obligations. Rust captures/content-addresses files and structural facts; pinned Node semantic workers supply checker/framework summaries as needed. New files are admitted on demand. Publish the first completed finding independently of the total queue. When no break exists, publish useful checked scope and ongoing work; never manufacture a positive finding to hit a latency target.

## Storage, limits and invalidation

Cache units by blob hash, parser/compiler/serializer profile, dependency context and options. Track reverse dependencies and SCC invalidation; changed lockfiles, mapper configuration, exported symbols and route config invalidate their affected proofs. A no-change warm query should use completed units; incremental changed query must not reuse stale summaries.

Single bounded SQLite writer, short batch transactions, separate readers and bounded checkpoint schedule. WAL may permit reader/writer overlap but not unlimited writers or unbounded growth. Persist pending/running/completed/failed tasks with generation keys; publish a generation only after manifest integrity checks. Cancellation terminates owned workers and preserves previous valid data.

Initial experimental limits: one foreground semantic worker, one background worker only if aggregate budget permits, 256MiB aggregate private-commit target for structural-only runs; semantic worker cap determined by profiling rather than assuming it fits. Preflight atomic admission and process-tree enforcement must be tested, including native memory. Oversized closure is explicit background/deeper-analysis scope. Prioritize foreground, backpressure producer queues, avoid storing full duplicated DTO trees per call. SQLite graphs hold shared definitions.

## Benchmarks and gates

Measure install-to-command, command-to-first-evidence, candidate metadata completion, total coverage completion, peak private commit/RSS, bytes read, worker restarts and database growth. Separate empty cache, warm OS cache, package-cache state and warm index. Use a predefined hardware/repo/history matrix including 10k files/2M LOC and no-break cases. 5–10 seconds is a target to pass, not an ETA for all repositories. If it fails, report measured bottlenecks before release.

## Research basis

[Git log](https://git-scm.com/docs/git-log) and [diff-tree](https://git-scm.com/docs/git-diff-tree) expose history/change primitives. [SQLite WAL](https://www.sqlite.org/wal.html) documents concurrency/checkpoint behavior. Candidate discovery, demand closure, scheduling and budgets are proposed Sajimora architecture.
