# Component 7 Backend Differential Report

Evidence: `BACKEND-DIFFERENTIAL-EVIDENCE.json` (generated at commit `e65b11d`).
Harness: `python verification/pure_backend/run_backend_differential.py`.

## 1. Method

For every valid program the harness runs three independent paths:

1. **Stage 0 reference**: `sjm run <source>` (native Cranelift standalone).
2. **Component 7**: parser → checker → `c7_lower` → `c7_exec`
   (CFG liveness → interval allocation → ABI lowering → interpreter →
   pure x86 encoder).
3. **Independent oracle**: the generator computes the expected value in Python
   from the same parameters; it never reads either compiler's output.

A program passes only when `c7 == expected == Stage 0`, all four frontend/backend
stages exit 0, both diagnostics files report `STATUS 0`, and the encoder
reports `byte_count > 0`.

Malformed programs must be rejected by the parser, checker or lowerer; the
executor must never produce a result. The frontend checker does not reject
`break`/`continue` outside a loop (Stage 0 does); the C7 lowerer rejects them
with `STATUS 1` and exit 9, so the malformed gate credits rejection at any
stage. This gap is recorded in the evidence under `known_frontend_gaps`.

## 2. Corpus

Seed `20261106`, 225 programs total: 205 valid and 20 malformed.

| Category | Count | Passed |
|---|---:|---:|
| arithmetic | 30 | 30 |
| conditional (simple + nested) | 30 | 30 |
| loop (zero/one/many iterations) | 20 | 20 |
| nested loop | 10 | 10 |
| break/continue | 10 | 10 |
| functions (2–5 helpers) | 30 | 30 |
| recursion (fib/fact/total/gcd/power) | 25 | 25 |
| pressure (10–18 live values, spills) | 20 | 20 |
| pressure across a call | 10 | 10 |
| edge (division, negatives, large constants, zero iterations, loop-carried) | 20 | 20 |
| **valid total** | **205** | **205** |
| malformed | 20 | 20 rejected |

The corpus generator is `verification/pure_backend/generate_backend_corpus.py`;
the manifest records a SHA-256 for every source. Expressions are fully
parenthesized, `not` is excluded, and division operands are non-negative and
non-zero to keep the Stage 0 reference unambiguous.

## 3. Results

```
corpus 205: pipeline 205, stage0==expected 205, c7==expected 205,
            c7==stage0 205, emitter 205 in 92.7s
malformed rejected: 20/20
capacity: PASS
mutations: PASS
```

All eleven gates true:

```
native_builds, corpus_ge_200, pipeline_all, c7_matches_expected,
stage0_matches_expected, c7_matches_stage0, emitter_invoked,
malformed_rejected, mutation_tests, capacity_probe, sources_committed
```

The native build gate verifies `via native Cranelift backend` and the absence
of `falling back to reference compiler` for all four stages. The source gate
verifies that the working tree has no uncommitted changes to the frozen
frontend modules, the Component 7 allocator/emitter, the executor driver or
the composed executor.

## 4. Capacity and mutation gates

- `probe_capacity.py` crosses 64/65/128/256/1000 instructions, 64/65/128/256
  vregs and 64/65/128 blocks; all 12 probes pass (`C7-CAPACITY-EVIDENCE.json`).
- `verification/component7/run_component7_tests.py` executes the baseline
  assertions (exit 1048575) and detects all 8 mutations: branch polarity,
  spill stride, frame padding, division lowering, unsupported-opcode move,
  liveness live-out, prologue push, and return move. Stage 0 AOT also matches
  the JIT result.

## 5. Known Stage 0 defects (documented, not worked around silently)

1. **Chained subtraction is right-associative in the Stage 0 HIR.**
   `return 10 - 1 - 1` returns 10, not 8. Generated programs parenthesize every
   binary expression; C7 follows the parser's left-associative grammar.
2. **Unary `not` is unresolved in the Stage 0 HIR.**
   `if not a:` produces `unresolved external 'not'`. C7 lowering implements
   `not` per the grammar; such programs are excluded from Stage 0-compared
   cases and covered by independent-oracle expectations.

These are host-compiler defects, not Component 7 changes; they are recorded in
`BACKEND-DIFFERENTIAL-EVIDENCE.json` under `known_stage0_defects`.

## 6. Final acceptance

| Requirement | Result |
|---|---|
| Dynamic instruction storage | **PASS** |
| Capacity beyond 64 | **PASS** |
| Multiple functions | **PASS** |
| Recursive calls | **PASS** |
| Conditional lowering | **PASS** |
| Loop lowering | **PASS** (for-range; Revision 3 has no while) |
| CFG correctness | **PASS** |
| Register allocation regression | **PASS** (8/8 mutations) |
| Encoder correctness | **PASS** (opcodes 0–27; invalid fails closed) |
| 200-program differential | **PASS** (205 valid + 20 malformed) |

Native executable generation: **BLOCKED** — the encoder has no byte image,
relocation table, PE writer or runtime linkage. Stage 1 self-hosting:
**BLOCKED**. Neither is claimed.
