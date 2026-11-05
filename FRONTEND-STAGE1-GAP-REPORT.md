# Frontend Stage 1 Gap Report

**Status: PARTIAL — parser/checker accept the real sources; the lowerer is the gap.**
Evidence: `STAGE1-UNSUPPORTED-FEATURES.md`, `STAGE1-INDEPENDENT-TEST-RESULTS.json`.

## 1. Measured frontend coverage

The parser and checker were run on the actual compiler sources:

| Source | Parser | Checker | c7_lower |
|---|---:|---:|---:|
| `frontend.sjm` | 0 | 0 | 9 |
| `c7_lower.sjm` | 0 | 0 | 9 |
| `pure_regalloc.sjm` | 0 | 0 | 9 |
| `runtime/dynamic_list.sjm` | 0 | 0 | 9 |
| record fixture | 0 | 0 | 9 |

The frontend already handles record declarations, record literals, member
access, lists, indexing, host calls and the language's control flow at the
parse/typecheck level. The checker self-check on its own 2,148-line source is
0 errors (frontend evidence).

## 2. Missing frontend/semantic work

- **Record field table for lowering**: parser/checker validate fields, but no
  field-index/type table is exposed to `c7_lower`.
- **Annotated `let` semantics**: the AST annotation is stored but ignored by
  the lowerer; record resolution needs it.
- **Lowerer diagnostics**: `c7_lower` reports only `STATUS 1`; construct-specific
  diagnostics are needed for Stage 1 developer feedback.
- **Unsupported constructs must remain fail-closed** until implemented:
  records, lists, member/index access, host calls, >6 params, non-Int returns.
- **Frontend tests for the real compiler sources**: parse/check probes exist;
  lowering/executable tests do not because the lowerer blocks them.

## 3. Assessment

The parser and checker are not the critical path. Do not redesign them. The
required work is the aggregate value/field interface consumed by the lowerer and
backend, plus diagnostics. No parser/checker source was modified in this
milestone.

## 4. Tests not produced

`FRONTEND-STAGE1-TESTS.md` was not produced because the feature family cannot
execute: valid compiler source fixtures stop at `c7_lower` with `STATUS 1`.
Invalid-type/field/collection fixtures are exercised by the existing frontend
checker suite; no new Stage 1 execution tests could pass.
