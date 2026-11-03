# Spec 07 — Semantic normalization beyond AST syntax

Status: proposed. Owners: demand-driven TypeScript worker and wire lowering. Depends on 02/03/08.

## Problem and decision

AST-only expansion remains conservative for incompatible intersections, Partial of unresolved shapes, indexed/key queries and missing generic bindings. Use the pinned TypeScript checker as a selective semantic oracle after the fast AST path. Tree-sitter gives syntax; it does not supply TypeScript checker semantics. A complete rewrite of that checker in Rust is not proposed for this milestone.

## Logic

Create a captured CompilerHost per project/import closure. Query `getTypeAtLocation`, qualified symbols, signatures, type arguments and properties from supported public APIs. Pin the adapter to local TypeScript 5.9.3 initially; compiler APIs/version changes require requalification. Preserve diagnostics: an invalid source contract is a contract defect, not an arbitrary valid shape.

Intern normalized nodes keyed by checker symbol plus arguments/options/profile, then lower to 03's graph. Preserve literal type/value, union alternatives, index signatures, tuple required/optional/rest positions, null vs omission, exact optional and unchecked-indexed-access context. Memoize before recursion. Unbounded conditional/template expansion becomes a selective deep-analysis job.

An intersection can be empty because of conflicting discriminants. An empty producer domain means that branch is unreachable only if its construction is established; it is not evidence that a live server cannot return data. Do not erase conflicting branches solely because an annotation says never. Cross-language inclusion is about wire values, not TypeScript assignability alone.

`keyof EnumType` and `keyof typeof EnumType` have different semantics. A likely source typo must become a source-contract finding with an example, not a silently corrected alias. Utility types named Partial/Record can be locally shadowed; check qualified symbol identity before applying intrinsic rules. Raw any/unknown are unconstrained domains, not automatic compatibility.

Separate normalization completeness from serialization completeness and usage completeness. A MatDialogRef class can be semantically known while its wire relevance is not. Public JS/JSDoc types may be inferred only under the captured project settings.

## Integration, tests and gates

Keep `TypeScriptContractParser` as fast path; add `SemanticTypeNormalizer` as bounded fallback with cache/fingerprint. No whole-repository tsc in the foreground. Test enums, invalid keyof, discriminant conflicts, imported generics, conditional finite types, function properties, branded types, tuples/rest, exact optionality, declaration merging, shadowed utility names and project diagnostics. Differential-check normalized expectations against the pinned checker on generated finite fixtures. Monitor type node count, memory and latency; budgets must not become a fake accepted type.

## Research basis

[Compiler API](https://github.com/microsoft/TypeScript/wiki/Using-the-Compiler-API) establishes available host/checker mechanisms. The public wiki currently warns of future API differences; the spec therefore pins a version. It does not establish wire inclusion or serialization, which remain Sajimora responsibilities.
