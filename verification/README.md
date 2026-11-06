# Sajimora verification harness

This directory implements the first two gates from the verification-harness spec
(`verification/preregistration.v1.json`): G0 clean build and G9 claim audit.
G1-G8 and G10 are not implemented yet.

Pinned baseline: `769912dd4298e8dad5fb0732fbc1140dee676e7b` (2026-11-03).

## Run

```bash
# G0: fresh clone at the pinned commit, cargo test --workspace, raw log archived
python verification/g0/run_g0.py --commit 769912dd4298e8dad5fb0732fbc1140dee676e7b

# G9: audit every quantitative public claim against command/artifact/commit
python verification/g9/audit_g9.py
```

Both scripts exit non-zero on failure. They write machine-readable results and a
Markdown report under `verification/artifacts/`.

## Current result (2026-11-03, pinned commit)

| Gate | Result | Evidence |
|---|---|---|
| G0 | **FAIL** | 969 passed, 161 failed, 0 ignored, 122 suites; cargo exit 101. Official run: `artifacts/g0/20261103T114813Z-769912dd/`. Exploratory run with identical counts: `artifacts/g0/2026-11-03-769912d/`. |
| G9 | **FAIL** | 4 backed, 3 partial, 12 unbacked, 2 contradicted of 21 registered claim groups; 1 contradicted file digest; 8 failing supporting checks; 0 unclassified values. Report: `artifacts/g9/2026-11-03/report.md`. |

The complete findings and the prerequisites for turning each gate green are in
[`REPORT-2026-11-03.md`](REPORT-2026-11-03.md).

## Layout

- `preregistration.v1.json` — frozen thresholds, pinned commit, maturity rules.
- `g0/run_g0.py` — fresh-clone test runner; archives the raw log, machine
  snapshot, per-suite counts, failed tests, and panic taxonomy.
- `g9/claims.json` — claim registry. Each claim lists the exact public values it
  covers and, for backed claims, a command, artifact, artifact SHA-256, commit,
  and optional recomputation.
- `g9/audit_g9.py` — extracts quantitative values from the site, whitepaper, and
  patent markdown, enforces coverage, verifies artifacts and commits, and runs
  supporting integrity checks (document digests, table arithmetic, missing
  evidence files, unreachable baseline commits).
- `artifacts/` — raw logs and generated reports. These are evidence, not
  generated code; do not edit them by hand.

## Interpreting G9

A value can be:

- `backed` — command, artifact, commit, and any recomputation all check out.
- `partial` — artifact and recomputation check out, but a command or input pin is
  missing.
- `unbacked` — no command/artifact/commit.
- `contradicted` — a committed artifact or recomputation disagrees with the
  published value.
- exempt — a non-empirical number (date, section, standard identifier, machine
  spec) or a clearly labelled UI simulation value.

G9 passes only when every claim is backed or exempt and every supporting check
passes. A grouped claim still needs per-number evidence before it can be marked
backed; grouping is only a triage device.

## G0 caveat

The fresh clone passes the 20-API benchmark tests on this machine because
`E:\thingsboard`, `E:\sajimora-v32`, and an untracked
`C:\Users\...\.gemini\...\scenarios_20.json` happen to exist. Those tests are not
reproducible from the repository alone; see the G0 summary's
`environment_dependencies`.
