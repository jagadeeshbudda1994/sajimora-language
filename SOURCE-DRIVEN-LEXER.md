# Source-driven lexer

## What it is

The lexer is written in Sajimora (`sjm-core/frontend/frontend.sjm`) and reads an
external source file through the host ABI. It produces dynamically allocated
token arrays (no fixed capacity, no embedded token lists) and lexical
diagnostics.

Token record (six parallel arrays): category, byte start, byte length, line,
column, keyword id. Categories mirror the Stage 0 reference: whitespace,
newline, comment, `?>`, keyword, delimiters/operators, identifier, string,
float, integer, indent, dedent, error.

## Reference compatibility

The implementation was matched against `sajimora_syntax::tokenize` and the
reference indent algorithm, including:

- `#` comments, `\r\n`, lone `\r` errors, tabs expanding to 4 columns.
- blank and comment-only lines not changing indentation.
- INDENT/DEDENT synthesis (including the reference's "dedent to an intermediate
  level without pushing it" behaviour).
- unterminated strings consuming to EOF as one ERROR token.
- per-byte errors for invalid characters.
- exact keyword classification (77 keywords, byte-exact, not hash-based).
- lossless token text and byte ranges.

The AST/frontend stages consume this stream; the lexer phase also still exposes
`tokens.txt` for differential comparison.

## Evidence

- 100/100 generated files token-for-token equal to the reference
  (`verification/frontend/run_frontend_tests.py`).
- 10/10 intentionally invalid files report lexical diagnostics.
- Real sources: `foundation_compiler.sjm` (8,004 bytes / 2,961 tokens),
  the lexer's own source (47,194 bytes / 17,679 tokens at that time), and
  `pure_regalloc.sjm` (77,310 bytes / 32,706 tokens) matched exactly.
- JIT (`sjm run`) and native Cranelift AOT builds produced identical token
  dumps on sampled files.
- Earlier phase evidence: `verification/frontend/LEXER-EVIDENCE.json`.

## Known limits

- Non-ASCII bytes are diagnosed per byte; the reference groups by UTF-8
  character. The differential corpus is ASCII.
- The source is read from a fixed work path because the host ABI exposes no
  argv. This is a driver limitation, not a lexer limitation.
