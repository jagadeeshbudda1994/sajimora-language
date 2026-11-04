# Bootstrap Foundation Tests

**Date:** 2026-11-04
**Harness:** `verification/foundation/run_foundation_tests.py`
**Evidence:** `verification/foundation/FOUNDATION-EVIDENCE.json`
**Result:** **14/14 cases PASS**, including Component 7 and encoder regressions.

---

## 1. Run

```bash
# Full foundation gate (JIT + AOT + dynamic structures + capability + regressions)
python verification/foundation/run_foundation_tests.py

# Foundation-only (skip Component 7/encoder regressions)
python verification/foundation/run_foundation_tests.py --skip-regressions

# Stage 0 fail-closed integration tests
cargo test -p sajimora-lang-cli --test stage0_fail_closed_test
```

The harness uses only temporary directories for AOT builds and input/artifact files. It does not modify production files.

---

## 2. Case matrix

| # | Case | JIT | AOT | Result |
|---|---|---|---|---|
| 1 | Proof/reload build | — | PASS | PASS |
| 2 | External file `2 + 3 * 4` | PASS (artifact `14`, reload `14`) | PASS (artifact `14`, reload `14`) | PASS |
| 3 | External file `(10 - 2) * 3` | PASS (`24`) | PASS (`24`) | PASS |
| 4 | External file `100 / 5 - 7` | PASS (`13`) | PASS (`13`) | PASS |
| 5 | Dynamic structures | PASS (`2047`) | PASS (`2047`) | PASS |
| 6 | Capability gate | denied E201 / allowed OK | type-check gate | PASS |
| 7 | Stage 0 fail-closed parse/type | run exits nonzero, no execution | build rejects | PASS |
| 8 | Bounds | safe get `100`, raw OOB `134` | safe get `100`, raw OOB `134` | PASS |
| 9 | Component 7 executable + 8 mutations | PASS | PASS | PASS |
| 10 | Encoder self-tests | PASS (`213`) | — | PASS |

The external-file proof is genuine: the harness writes a source file (no embedded source in the `.sjm` program), the compiler reads it through `host_read_file`, tokenizes into dynamically grown buffers, parses/evaluates, writes `foundation_out.txt`, and a **separate process** reloads the artifact and exits with its value.

The dynamic test covers:

- empty buffer length;
- append to 10 elements;
- indexed reads;
- indexed write and read-back;
- safe OOB get (0) and OOB set (1);
- growth to 1,000 elements and iteration sum `499500`;
- symbol table insert/lookup/miss/update with parallel key/value buffers.

---

## 3. Stage 0 fail-closed tests

`crates/cli/sjm-cli/tests/stage0_fail_closed_test.rs`:

1. `test_run_rejects_parse_errors_without_execution`
2. `test_run_rejects_type_errors_without_execution`
3. `test_run_executes_valid_program`
4. `test_build_fails_closed_for_invalid_sources`
5. `test_build_produces_executable_for_valid_source`

All 5 pass. They assert the absence of execution output, not just the exit code.

---

## 4. Regression evidence

- Component 7: JIT `1048575`, AOT `1048575`, 8/8 mutations detected.
- Encoder: `sjm run sjm-core/codegen/pure_x86_emitter.sjm` → `213`.
- Existing verifier suites (previously validated): phase8 parse/typecheck and manifest integrity pass; the Stage 1/anti-circular tests remain intentionally BLOCKED because no Stage 1 exists.

No existing passing gate regressed.

---

## 5. Evidence JSON

`verification/foundation/FOUNDATION-EVIDENCE.json` records:

- git commit/branch;
- platform, `sjm.exe` SHA-256, proof/reload/dynamic source SHA-256;
- every case with status and observed exits/artifacts;
- summary counts.

No synthetic stage or compiler hashes are included.

---

## 6. What is not tested

- No Stage 1/2/3 compiler exists; bootstrap remains BLOCKED.
- Linux AOT host I/O is not implemented.
- `host_argc`/`host_arg` and raw `host_alloc/realloc/free` are not exposed.
- The proof parses/evaluates directly; it does not build a typed AST or compile a full language.
- The generated artifact is a text result consumed by a separate process; it is not a native executable produced by the pure COFF/PE path.

These boundaries are recorded in `RUNTIME-CAPABILITY-MATRIX.md`.
