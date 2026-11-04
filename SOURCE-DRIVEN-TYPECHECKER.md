# Source-driven typechecker

## What it is

`checker.sjm` reads the parser stage's AST artifact, re-lexes the external
source for token text/positions, and performs semantic analysis with:

- scoped variables (`let`, `let mutable`, parameters, loop variables), with
  in-place slot reuse on scope exit;
- function signatures pre-collected in a first pass (recursion works), duplicate
  detection, argument count/type checks, and return-type checks;
- record tables and field resolution for member access and record literals;
- list typing (`List of T` element type stored by the parser, list literal
  unification, index result typing);
- unary/binary operators, comparison/logical boolean rules, calls, parentheses;
- capability-gated `host_read_file` / `host_write_file` and typed
  `host_buf_new/push/len/get/set`;
- source-positioned diagnostics (`2001` unknown name, `2002` mismatch, `2003`
  arity, `2004` argument type, `2005` immutable, `2006` condition, `2007`
  record/field, `2008` return, `2009` unsupported, `2010` duplicate, `2011`
  unknown function, `2012` capability, `2013` missing return, `2014` unknown
  type).

Outputs: `work/types.txt` (function/record signatures) and
`work/type_diag.txt` (`STATUS <n>` plus `D line col code` lines).

## Evidence

- Final accept/reject agreement with the reference compiler: 100/100 generated
  programs.
- All 60 valid-class programs that the reference accepts are accepted; the
  checker's stricter decisions match the reference exactly on the corpus.
- Type-error regression cases: 4/4 rejected with exactly one diagnostic
  (wrong arity, wrong argument type, immutable assignment, return mismatch).
- Self-check: the checker typechecks its own 2,123-line source with **0 type
  errors** (about 45 seconds; the AST reader was fixed to avoid an O(n²) scan).
- The parser and checker together accept every proof program and every accepted
  corpus program.

## Deliberate strictness

Unlike the reference parser, this frontend can reject a file before semantic
analysis when the syntax is malformed. For files the reference accepts
leniently, the checker still mirrors the reference's type-level accept/reject
decision (100/100).

## Limitations

- Unsupported lower-level features (services, schemas, native blocks, queries)
  are not typechecked.
- Ownership/move analysis is not implemented; the checker is type- and
  scope-based.
- Multiword function names are not resolvable.
