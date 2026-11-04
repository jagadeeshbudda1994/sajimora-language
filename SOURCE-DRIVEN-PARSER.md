# Source-driven parser

## What it is

`frontend.sjm` parses the lexer's significant token stream into a dynamically
allocated AST. It supports the Revision 3 core grammar used by the generated
corpus and the proof programs:

- `define record` fields, `define choices`, and `to start application` /
  `to <name>` declarations (single-token function names).
- `let` / `let mutable` / `set`, `if` / `otherwise`, `for i from a to b`,
  `return`, `break`, `continue`, and expression statements.
- Expression precedence: `or`, `and`, comparisons (`== != < <= > >= is`),
  additive, multiplicative, unary, postfix (call, member, index), list and
  record literals, parentheses, literals and identifiers.
- Source-positioned parse diagnostics; malformed operators/brackets are
  rejected rather than silently accepted.

AST nodes are stored in eight parallel dynamic arrays (kind, four child/aux
fields, next-sibling, token index), so nesting and statement/argument/field
lists are unbounded by construction. The parser writes:

- `work/ast.txt` — the full node table (id, kind, a, b, c, d, next, token,
  line, column);
- `work/ast_head.txt` — the top-level declaration head;
- `work/ast_meta.txt` — declaration/statement/expression structural summary
  (`D`/`S`/`X` lines).

## Evidence

- 60/60 valid-class programs (40 arithmetic + 20 record) accepted.
- 100/100 token streams still match the reference lexer.
- 100/100 final accept/reject decisions agree with the reference compiler
  (the checker stage supplies the type decision).
- Declaration-level AST structure (function names/parameter counts and record
  names) matched the source for all 60 accepted valid-class programs.
- The parser accepts its own 2,616-line source, the checker's 2,100-line
  source, and the lowerer's 1,658-line source.
- `work/ast.txt` is consumed by the checker and lowerer; a 14,808-node AST is
  produced and consumed without cycles.

## Deliberate divergences

The reference parser is lenient (it silently consumes stray tokens). This
parser rejects:

- dangling binary operators (`let x be a +` followed by a newline);
- invalid characters and unterminated strings (also reported by the lexer);
- malformed/unexpected top-level tokens.

All 10 lexical-error corpus files and the three dangling-operator syntax cases
are therefore rejected here while the reference may accept them. This is
recorded in `FRONTEND-EVIDENCE.json` and `FRONTEND-DIFFERENTIAL-REPORT.md`.

## Limitations

- Services, schemas, native blocks, and query verbs are skipped with a parse
  diagnostic; the mission's required grammar subset does not include them.
- Multiword function declarations are parsed but only the first token is stored,
  so they are not callable or lowerable.
- The AST differential is declaration-level, not full CST tree equality.
