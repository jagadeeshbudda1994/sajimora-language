# Frontend differential report

Harness: `verification/frontend/run_frontend_tests.py`
Machine-readable evidence: `FRONTEND-EVIDENCE.json`

## Corpus

- Deterministic generator: `verification/frontend/generate_corpus.py`, seed
  `20261104`, 100 files in `target/frontend-corpus` (not embedded in the
  compiler).
- Classes: 40 arithmetic `valid_*`, 20 `record_*`, 20 structurally malformed
  `syntax_*`, 10 lexical-error `lex_*`, 10 token-stress `token_*` (CRLF, tabs,
  comments, no trailing newline, strings, floats).
- Reference oracle: the existing Stage 0 lexer/parser/typechecker crates
  (`crates/platform/verifier/examples/frontend_reference.rs`); it never compiles
  or executes source.

## Results (final run)

| Check | Result |
|---|---|
| Token-for-token equivalence (all 100) | **100/100** |
| Final accept/reject agreement with the reference compiler | **100/100** |
| Valid-class programs accepted (parser + checker) | **60/60** |
| Declaration-level AST structure (functions, params, records) | **60/60** |
| Lexical-error files rejected with lex diagnostics | **10/10** |
| Type-error regression cases rejected with one diagnostic each | **4/4** |
| Self-check: parser reads all three frontend sources | pass |
| Self-check: checker typechecks its own 2,123-line source | **0 type errors** |
| Stage builds via native Cranelift (no rustc fallback) | 3/3 |
| End-to-end proofs (artifact == reference == independent expected) | **4/4** |

Proof values: `service.sjm` 117, `arithmetic.sjm` 85, `fib.sjm` 55,
`primes.sjm` 15. The artifact is built by Stage 0's native backend and executed
as a separate PE; the source is an external file.

## Divergences and their reasons

- The reference parser is lenient and accepts dangling binary operators and
  lexical-error tokens. This frontend rejects them (lexical diagnostics and
  parse errors). The final type-level accept/reject decision still agrees on
  100/100 corpus files because the reference typechecker also rejects those
  programs.
- No corpus file had a final accept/reject disagreement.

## AST structure scope

The differential compares the declaration layer: function names and parameter
counts, record names, presence of a start declaration, plus the parser's full
node table (`ast.txt`) and structural summary (`ast_meta.txt`). It does **not**
compare a full CST-to-AST tree isomorphism. Structural confidence at the
statement/expression level comes from the checker consuming the same AST and the
lowered execution matching the reference runtime on the proof programs.

## Honest limitations

- Runtime differential covers four Int-core programs; records/lists/text are
  parsed and typechecked but not lowered.
- The lowering backend is Stage 0 AOT; Component 7/x86 executable integration
  remains blocked.
- The checker is slower on very large sources (about 45 seconds for its own
  2,123-line source); the AST reader was fixed to avoid quadratic scanning.
- Stage 1 remains BLOCKED; no self-hosting claim is made.
