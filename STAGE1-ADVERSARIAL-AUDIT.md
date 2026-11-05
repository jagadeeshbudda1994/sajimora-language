# Stage 1 Adversarial Audit

Auditor: Agent 8 (independent, read-only). Evidence:
`STAGE1-INDEPENDENT-TEST-RESULTS.json`. Baseline at `bcb7337`.

## 1. Baseline verification

Independently inspected the committed native evidence and re-ran no heavy
suites concurrently. The committed native run (git_commit `1d22dea`) reports
205/205 native/interpreter/Stage 0/oracle agreement, 20/20 malformed
rejection, 44/44 encoder bytes, 12 capacity probes, 8 mutations, PE validation
and independence PASS. Source diff `b11d5b1..HEAD -- sjm-core` is empty; later
commits touch tests/evidence only. The working tree is dirty from baseline
evidence regeneration, not source edits.

## 2. Critical findings

| ID | Severity | Finding |
|---|---|---|
| F1 | HIGH | Native results are observed only through signed 32-bit `ExitProcess` codes. The stub uses `mov ecx,eax`; high 32 bits are discarded. The 205 expected values are non-negative and <2^31, so truncation/negative boundaries are untested. Stage 1 aggregate/file outputs cannot be observed this way. |
| F2 | HIGH | **FIXED (bcb7337).** Harnesses now require non-skipped builds, all four recorded regressions, present dumpbin and PASS mutation/capacity gates. |
| F3 | MEDIUM | **FIXED (bcb7337).** The legacy harness now compares exact results; the authoritative harnesses already did. |
| F4 | MEDIUM | Malformed rejection conflates parser/checker/lowerer exits; it does not always require `STATUS 1`, construct-specific diagnostics, and absence of an artifact. |
| F5 | MEDIUM | No native boundary tests for >6 arguments, 13k-line functions or deep recursion; corpus maximum is 2 params. |
| F6 | LOW | Evidence `git_commit` is `b11d5b1` while HEAD is `1d22dea`; source diff is empty, but the tree is dirty and not frozen. |
| F7 | LOW | 205 artifacts produce 200 distinct hashes and only 2 sizes; template-and-patch could pass structural gates. Execution is the discriminator. |
| F8 | INFO | `LANGUAGE-LOWERING-CAPABILITY-MATRIX.md` and `SELF-COMPILATION-FEASIBILITY.md` contain stale pre-CFG/native status and line counts. |

## 3. Stale bootstrap artifacts rejected

- `target/stage1_sjm_compiler.exe` (3,072 B, SHA-256 `118290ed…`) is rustc
  output with a PDB (`main_standalone…rcgu.o`), not a Sajimora compiler.
- `target/stage2_compiler.exe` and `stage3_compiler.exe` are byte-identical
  2,560-byte rustc mocks (`143fe624…`); they cannot read source or write a
  binary and are not a bootstrap chain.
- No `verification/bootstrap/stage1_compiler.exe` or build transcript exists.

## 4. Compiler-source probes

All real sources parse and typecheck, then fail at `c7_lower` with status 9:
`frontend.sjm`, `c7_lower.sjm`, `pure_regalloc.sjm`, `dynamic_list.sjm`, and a
record fixture. This independently confirms the blocker is the aggregate
lowerer/backend/runtime, not the parser.

## 5. Independent test plan for the missing features (not yet executable)

1. Require byte-exact file/stdout output for every aggregate/string case; no
   exit-code-only PASS.
2. Integer boundaries: 0, 1, −1, 2^31−1, 2^31, 2^32, 2^32+5, 2^63−1, INT_MIN.
3. Records: empty/1/64 fields, nesting 5–10, copy vs alias, whole-record
   assignment, record args/returns, list-of-record, invalid fields.
4. Lists: 0/1/1000/100k, index 0/len−1/len/−1/huge, get vs set vs raw-index
   bounds, resize while aliased, lists in records, args/returns.
5. Files: empty/1-byte/>64KB/compiler source, embedded NUL, invalid path,
   permission denied, missing directory, byte-for-byte artifacts.
6. Stack/frame: >6 params (6 vs 7 boundary), 10k/100k recursion, many live
   aggregate handles, spill-heavy calls.
7. Determinism/clean build: compile twice, external temp cwd, no Rust/Cranelift
   tools visible, anti-circular source change.

## 6. Refuse-to-accept list

- Any PASS derived only from 32-bit exit codes for aggregates/strings/files.
- Any PASS produced with `--skip-*`, SKIPPED builds, or absent dumpbin.
- Any modulo-256 comparison or non-exact aggregate output check.
- Rejection asserted only by exit 9 without STATUS/no-artifact checks.
- Evidence whose commit does not match a frozen tree.
- Feature PASS with fewer than two distinct executed outputs.
- Any hierarchy where Stage 0, interpreter and native agree but the independent
  oracle disagrees (oracle wins).

## 7. Verdict

The **native scalar milestone** is independently credible within its 32-bit
observable subset. **Stage 1 is BLOCKED**: no Stage 1 artifact exists, and the
aggregate/file surface cannot be verified through the current observation
channel. These findings are prerequisites for the next implementation phase.
