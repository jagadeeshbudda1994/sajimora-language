# SUPE: Small-Scale Architecture Comparison

Date: 2026-11-06. Status: **bounded reference experiment complete; no production architecture selected**.

## 1. Executive summary

| Corpus (18 expected-valid fixtures each) | Tree-sitter accepted | Lezer accepted |
| --- | --- | --- |
| typescript | 100% (18/18) | 100% (18/18) |
| java | 100% (18/18) | 100% (18/18) |
| python | 100% (18/18) | 100% (18/18) |
| rust | 100% (18/18) | 100% (18/18) |
| cpp | 100% (18/18) | 89% (16/18) |

These are hand-authored **syntax-acceptance percentages**, not full-language correctness or production coverage. The corpus contains 125 files: 90 expected-valid and 35 intentionally invalid. Across both reference configurations, **8750/8750** edited-tree comparisons matched that same tool's full reparse.

**Decision:** recommend a **bounded deterministic LR table interpreter as the first native `.sjm` implementation candidate**, not as the final universal parser. This is a native-feasibility-driven starting point, not a measured overall winner or weighted-score victory. Its implementation burden fits existing integer-array primitives better than a simultaneous generalized/incremental engine. The full-language references inform requirements, but arithmetic LR probes do **not** establish five-language LR coverage. Keep Tree-sitter and Lezer as experimental reference tools, not production dependencies.

**Semantic layer:** a simple dependency-directed cache is sufficient for this acyclic three-file numeric experiment. Equality-based cutoff avoids downstream query bodies when only a comment changes. This does not justify adopting a full Salsa implementation.

**Critical constraint:** the native C7 runtime has a cumulative, non-reclaiming 128 MiB arena. Reference RSS below 128 MiB is not evidence that any candidate fits that arena. No native candidate was implemented or certified.

## 2. Tested architectures and exact boundaries

| Candidate | Executed reference | Evaluated scope | Explicit exclusions |
| --- | --- | --- | --- |
| Tree-sitter | Python binding and five packaged grammars | A–E on all 125 fixtures, seven edits each | Semantic AST, independent complete CST oracle, native port |
| Deterministic LR / IELR | parglare deterministic table parser | Shared small arithmetic grammar; construction conflicts | Five languages; IELR generation/execution; incremental parsing |
| GLR / RNGLR | parglare GLR | Same arithmetic grammar; explicit ambiguity forest counts | RNGLR specifically; five-language forests; incremental parsing |
| PEG / packrat | parsimonious | Equivalent arithmetic language; ordered-choice controls | Five languages; recovery/incremental engine; all PEG variants |
| Lezer | JavaScript runtime and five packaged grammars | A–E on the identical 125 fixtures and edits | Semantic AST; native compact-tree implementation |
| Hybrid adaptive | None | Engineering assessment only | **NOT EVALUATED**: no standalone adaptive implementation |
| Red-green trees + queries | Small Python reference prototype | Separate fixed three-file graph | Not a parser competitor; not actual Salsa; no complete semantic engine |

These families overlap. Tree-sitter is not a pure deterministic-only parser; Lezer uses LR with selective generalized behavior. Their behavior does not independently validate the proposed custom adaptive candidate. No Bison, IELR, or RNGLR result is implied by the parglare probes.

## 3. Experimental methodology

Three **non-interchangeable workload groups** were used:

1. **Full-language group:** Tree-sitter and Lezer consume exactly the same preserved source bytes and sequential edits. Grammar versions, runtime implementations, and representation choices necessarily differ; this compares these reference configurations, not isolated algorithms. Default parser settings are retained, except Lezer's documented TypeScript dialect. No cross-workload ranking is made.
2. **Arithmetic group:** LR, GLR and PEG use the same bounded strings and language, with equivalent precedence grammars. PEG requires a non-left-recursive spelling. Only this group permits direct comparison of its timings; it is not a substitute for five full-language grammars.
3. **Semantic group:** every mode receives the exact same prebuilt snapshots and demands `main.ts`; full recomputation intentionally computes every declared query, while dependency modes reuse unaffected results. Parsing/interning is measured separately.

Full-language benchmarks use **5 fresh worker processes per tool/language**, interleaved tool order by trial, with **20 calls per fixture/state**. Each original has one untimed initial parse; no claim of fully stabilized JavaScript JIT execution is made. The measured incremental operation includes `tree.copy/edit/parse` or `addTree/applyChanges/parse`. Source-string construction, I/O, coordinate conversion, traversal, oracle comparisons and process startup are excluded. The paired full reparse uses the **same post-edit source**. All seven operations are sequential; repairing the injected error restores the state just before that error, which may still contain the fixture's original deliberate error.

Tables give medians and **population variance of five trial batch means**, not confidence intervals or variance of every individual call. GC/JIT and OS scheduling are not controlled beyond identical default configurations and sequential benchmark workers. Other workspace activity appeared during the run: exclusive host idleness, CPU affinity and thermal stability are not established. Common helper scaffolding dominates these very small files; token/expression edits touch that helper, not every focal construct. Do not extrapolate these inputs to repository throughput or asymptotic behavior.

Hardware/runtime: `Windows-11-10.0.26200-SP0`; `AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD`; 6 physical / 12 logical CPUs; 15.3 GiB RAM. Python `3.12.10`; Node `v24.18.0` (local Qoder Electron Node mode). No timings from another machine are mixed in.

Python reference packages: `click 8.5.0`, `parglare 0.22.0`, `parsimonious 0.11.0`, `psutil 7.2.2`, `regex 2026.9.29`, `tree-sitter 0.26.0`, `tree-sitter-cpp 0.23.4`, `tree-sitter-java 0.23.5`, `tree-sitter-python 0.25.0`, `tree-sitter-rust 0.24.2`, `tree-sitter-typescript 0.23.2`.

Lezer references: `@lezer/common 1.5.5`, `@lezer/javascript 1.5.6`, `@lezer/java 1.1.5`, `@lezer/python 1.1.19`, `@lezer/rust 1.0.3`, `@lezer/cpp 1.1.6`; transitive packages and integrity hashes are in [npm-reference-lock.json](npm-reference-lock.json). Default tree buffer length is 1024 and fragment minimum gap is 128; no post-result tuning was applied.

## 4. Five-language fixture corpus

| Language | Files | Expected valid | Intentional errors | UTF-8 bytes total | Bytes/file range |
| --- | --- | --- | --- | --- | --- |
| typescript | 25 | 18 | 7 | 7241 | 222–425 |
| java | 25 | 18 | 7 | 7948 | 220–471 |
| python | 25 | 18 | 7 | 5738 | 166–331 |
| rust | 25 | 18 | 7 | 5944 | 154–422 |
| cpp | 25 | 18 | 7 | 5965 | 149–377 |

[corpus.json](corpus.json) records per-file feature tags, validity expectations, difficult-syntax flags and all edit spans. [generate_fixtures.py](generate_fixtures.py) reproduces [fixtures/](fixtures/). The fixture hashes in [raw/provenance.json](raw/provenance.json) bind measurements to source contents.

Each language includes declarations, parameterized functions, class/struct equivalents, imports and export/visibility equivalents, nested expressions, control flow, generics/templates or Python typing, comments/documentation, invalid syntax and difficult constructs. Python `__all__`, Java ordinary imports/public members, Rust `pub/use` and C++ includes/visibility are not identical module-export systems. No Java module-system or modern C++ module completeness is claimed. Unicode and CRLF fixtures exercise offset conversions. Small `before`/`after` declarations surround focal syntax and serve as limited recovery anchors.

The 18 valid cases per language are representative examples, not a random sample or a language-specification denominator. Intentional errors must not be counted as failed valid parses.

## 5. Basic parsing and correctness

| Tool / language | Valid accepted | Invalid flagged | Positions / leaf bounds | Comment checks |
| --- | --- | --- | --- | --- |
| tree-sitter / typescript | 18/18 | 7/7 | 25/25 | 1/1 |
| tree-sitter / java | 18/18 | 7/7 | 25/25 | 1/1 |
| tree-sitter / python | 18/18 | 6/7 | 25/25 | 2/2 |
| tree-sitter / rust | 18/18 | 7/7 | 25/25 | 1/1 |
| tree-sitter / cpp | 18/18 | 7/7 | 25/25 | 1/1 |
| lezer / typescript | 18/18 | 6/7 | 25/25 | 1/1 |
| lezer / java | 18/18 | 7/7 | 25/25 | 1/1 |
| lezer / python | 18/18 | 7/7 | 25/25 | 2/2 |
| lezer / rust | 18/18 | 6/7 | 25/25 | 1/1 |
| lezer / cpp | 16/18 | 7/7 | 25/25 | 1/1 |

**Measured:** error-free acceptance of expected-valid inputs; detection of expected-invalid syntax; node-span containment/ordering; Tree-sitter byte-to-row/column consistency; Lezer UTF-16 boundary consistency; designated comment span checks; recovery anchor identifiers in function/method syntax.

**Partial only:** these validate observable syntax properties, not every grammar production or every CST node kind. Differential equality compares complete exposed node signatures (types, structure, spans, error flags and leaf text; Tree-sitter also fields and named/missing flags) **within one implementation**. Two matching parses may share the same grammar bug. Cross-tool tree equality is not meaningful because their representations differ.

**AST correctness and five-language AST node counts: NOT EVALUATED.** Neither reference produces a common semantic AST here. The arithmetic probe's small expression-tree oracle is a different, explicitly limited test. Full lossless CST reconstruction from the parser tree alone is also **NOT EVALUATED**: retaining the original source permits trivia-gap recovery but does not prove the tree itself stores every byte.

Original syntax disagreements (tool, language, rejected valid IDs, accepted invalid IDs):

```text
[
  [
    "tree-sitter",
    "python",
    [],
    [
      "python_22_incomplete_class"
    ]
  ],
  [
    "lezer",
    "typescript",
    [],
    [
      "typescript_20_missing_parameter"
    ]
  ],
  [
    "lezer",
    "rust",
    [],
    [
      "rust_21_missing_parameter"
    ]
  ],
  [
    "lezer",
    "cpp",
    [
      "cpp_09_dependent_names",
      "cpp_17_unicode_crlf_comments"
    ],
    []
  ]
]
```

[raw/failure-inspection.json](raw/failure-inspection.json) preserves exact sources and untimed diagnostic controls. CPython 3.12.10 agrees with all 25 Python fixture validity flags, including rejection of the empty class suite that Tree-sitter accepts. For Lezer C++, changing only CRLF to LF removes the error in the Unicode/comment fixture; replacing non-ASCII comment characters while retaining CRLF does not. Thus that observed failure is line-ending/preprocessor related, not evidence that Unicode comments are unsupported. The separate dependent-template-member fixture remains a syntax-coverage failure. No reference grammar or fixture expectation was patched to hide these results.

Comment checks cover only the six comment/documentation-bearing originals (one per language plus Python's incomplete-class comment), using designated text spans in comment/string nodes. They are not 125 complete trivia-preservation certificates.

## 6. Incremental parsing

Every fixture executes: token change, expression replacement, function insertion, deletion of that inserted function, import change, syntax-error injection and repair.

| Tool / language | Differential equality (5 trials) | Reused exposed identities / resulting identities (trial 0) | Incremental/full time ratio |
| --- | --- | --- | --- |
| tree-sitter / typescript | 875/875 | 17220/21037 (82%) | 0.36 |
| tree-sitter / java | 875/875 | 16420/22014 (75%) | 0.40 |
| tree-sitter / python | 875/875 | 7409/16527 (45%) | 0.69 |
| tree-sitter / rust | 875/875 | 15357/18883 (81%) | 0.32 |
| tree-sitter / cpp | 875/875 | 14324/18303 (78%) | 0.40 |
| lezer / typescript | 875/875 | 0/18787 (0%) | 1.04 |
| lezer / java | 875/875 | 0/21152 (0%) | 1.08 |
| lezer / python | 875/875 | 0/15544 (0%) | 1.05 |
| lezer / rust | 875/875 | 0/19114 (0%) | 1.08 |
| lezer / cpp | 875/875 | 0/16566 (0%) | 1.03 |

The ratio is **median incremental time / median full-reparse time on edited inputs**; below 1 means the incremental API was faster in this test. This is not an isolated algorithm speedup.

Tree-sitter reuse counts intersect exposed native node IDs while keeping both trees alive. Lezer reuse counts shared `Tree`/`TreeBuffer` objects, weighting buffers by stored node entries. These identity domains differ: do **not** rank the absolute node/reuse counts across tools. Counts use trial 0; correctness is checked in all five trials. New-identity nodes are stored per edit, but they are not allocation counts or a portable count of semantically changed subtrees. Tree-sitter changed ranges are separately preserved; a lexical edit can leave its structural changed-range list empty. Lezer has no corresponding public changed-subtree count in this harness. **Exact, comparable changed-subtree counts: NOT EVALUATED.**

The installed Lezer LR runtime explicitly enables fragment reuse only when document length is **greater than 4 × bufferLength** (`@lezer/lr/dist/index.cjs`, constructor `Parse`, line 1286 in this run). With default bufferLength 1024, every 149–471-byte corpus file is below that 4096-code-unit threshold, explaining zero reuse without changing parser settings. An **untimed 5780-code-unit positive harness control** reused 1570 stored entries and matched a full parse, verifying the identity counter/API path. It is not added to benchmark timings or language coverage. Larger-file incremental speed/crossover and many retained editor versions remain **NOT EVALUATED**.

## 7. Error recovery

| Tool / language | Invalid originals | Flagged | Both anchors retained | Flagged AND both anchors |
| --- | --- | --- | --- | --- |
| tree-sitter / typescript | 7 | 7 | 7 | 7 |
| tree-sitter / java | 7 | 7 | 7 | 7 |
| tree-sitter / python | 7 | 6 | 7 | 6 |
| tree-sitter / rust | 7 | 7 | 7 | 7 |
| tree-sitter / cpp | 7 | 7 | 7 | 7 |
| lezer / typescript | 7 | 6 | 7 | 6 |
| lezer / java | 7 | 7 | 7 | 7 |
| lezer / python | 7 | 7 | 7 | 7 |
| lezer / rust | 7 | 6 | 7 | 6 |
| lezer / cpp | 7 | 7 | 7 | 7 |

Recovery quality is the strict conjunction in the final column. Preserving an anchor does not prove nearby expression structure or diagnostic quality is correct. Raw records retain individual missing/error-node spans and the results for every injected/repair edit.

The corpus covers missing separators/semicolons where required, unclosed delimiters, missing parameter names, invalid expressions, incomplete classes/structures and incomplete generic syntax. Semicolon omission is not inherently erroneous in Python or TypeScript; validity expectations are language-specific, and optional-semicolon examples are valid. Arithmetic rejection is not recovery: LR/GLR/PEG recovery scores remain unevaluated rather than receiving credit for throwing an error.

## 8. Ambiguity and difficult grammar

| Tool / language | Difficult valid fixtures | Accepted without errors | Independent semantic disambiguation |
| --- | --- | --- | --- |
| tree-sitter / typescript | 1 | 1 | NOT EVALUATED |
| tree-sitter / java | 2 | 2 | NOT EVALUATED |
| tree-sitter / python | 2 | 2 | NOT EVALUATED |
| tree-sitter / rust | 2 | 2 | NOT EVALUATED |
| tree-sitter / cpp | 3 | 3 | NOT EVALUATED |
| lezer / typescript | 1 | 1 | NOT EVALUATED |
| lezer / java | 2 | 2 | NOT EVALUATED |
| lezer / python | 2 | 2 | NOT EVALUATED |
| lezer / rust | 2 | 2 | NOT EVALUATED |
| lezer / cpp | 3 | 2 | NOT EVALUATED |

The difficult flags cover TypeScript generic/comparison syntax, Java nested generics/expressions, Python indentation, Rust macros/turbofish and C++ template/declaration-expression cases. **Acceptance is not proof of the right interpretation.** Python indentation and Rust token-tree macros are context-sensitive lexical/syntactic challenges, not necessarily grammatically ambiguous forests. No alternative-count metric is inferred from Tree-sitter or Lezer returning a single tree.

The controlled probe uses `E -> E + E | number`. Deterministic LR construction reports **one unresolved shift/reduce conflict** with automatic shift preferences disabled. GLR preserves **2, 5 and 14 distinct trees** for three, four and five addends respectively, matching Catalan counts; tree shapes, ordered leaves and evaluated values are checked. PEG selects **one right-associated tree**, not multiple alternatives. In the ordered-choice control, `('a' / 'ab') 'c'` rejects `abc`, whereas reversing the choice accepts it. This illustrates PEG semantics, not a parser bug.

These are functional probes only: ambiguous-forest timing/scalability is **NOT EVALUATED**. Exact grammars, inputs and results are in [raw/grammar-probes.json](raw/grammar-probes.json); the deterministic table constructor is parglare's **LALR-labelled construction**, not IELR, and its generalized engine is GLR, not a verified RNGLR implementation.

## 9. Memory and performance measurements

Each time entry is **median ms / population variance ms²**. Each RSS entry is **median MiB / population variance MiB²**. Original timing is the sum over 25 fixtures; edit timings cover 175 states, each represented by a 20-call mean per trial.

| Tool / language | Original 25 parses | 175 incremental edits | 175 matching full reparses | Peak worker RSS MiB | Original syntax nodes |
| --- | --- | --- | --- | --- | --- |
| tree-sitter / typescript | 1.353 / 0.007276 | 3.585 / 0.065953 | 10.041 / 0.614043 | 28.188 / 0.004459 | 2809 |
| tree-sitter / java | 1.277 / 0.008259 | 3.846 / 0.061045 | 9.711 / 0.225276 | 27.586 / 0.001138 | 2952 |
| tree-sitter / python | 1.440 / 0.045674 | 8.089 / 0.966966 | 11.780 / 2.243372 | 27.625 / 0.003335 | 2186 |
| tree-sitter / rust | 1.197 / 0.013397 | 2.979 / 0.089696 | 9.309 / 0.919979 | 28.078 / 0.008768 | 2519 |
| tree-sitter / cpp | 1.306 / 0.015706 | 3.653 / 0.058097 | 9.231 / 0.548155 | 28.465 / 0.002982 | 2429 |
| lezer / typescript | 3.990 / 0.204465 | 29.080 / 7.098736 | 27.990 / 8.368246 | 122.102 / 0.020756 | 2491 |
| lezer / java | 2.369 / 0.066247 | 15.094 / 1.842605 | 13.948 / 1.331535 | 120.320 / 1.152145 | 2811 |
| lezer / python | 3.036 / 0.067452 | 17.583 / 5.232887 | 16.678 / 3.883773 | 120.824 / 0.036808 | 2017 |
| lezer / rust | 3.816 / 0.253968 | 23.183 / 9.841552 | 21.447 / 8.967595 | 122.258 / 1.013260 | 2552 |
| lezer / cpp | 3.397 / 0.286168 | 20.213 / 8.077573 | 19.651 / 6.016365 | 121.996 / 1.995072 | 2188 |

Peak RSS is the operating-system process high-water mark, **including interpreter, loaded grammar, harness and correctness traversals**. It is not a parser-only heap delta and cannot certify native arena use. Baseline/final RSS and all five samples are in the raw workers. No ranking of `.sjm` memory efficiency is derived from Python-versus-Node RSS.

**Full-language allocation traffic/counts: NOT EVALUATED.** Python `tracemalloc` would miss important C parser allocations; JavaScript heap deltas are not allocation-event counts. Separate arithmetic/semantic Python-traced peaks are proxies only and never replace OS RSS or cumulative arena accounting. CST counts refer to each reference's exposed syntax representation; AST counts are unavailable.

### Bounded arithmetic probe (separate workload)

Five trials × 100 repetitions of the same **24 valid inputs** form the comparable timing lane. Every candidate passed all 24 hand-computed expression AST/value checks, including precedence and associativity. Time is **median ms per 24-input corpus / variance ms²**, excluding AST conversion/evaluation. LR/PEG build native concrete parse trees and GLR builds a packed forest (one solution here); these output representations remain different.

| Candidate | Valid AST/value checks | Normal invalid rejection | Invalid crash cases | 24-valid-input parse time | Separate traced peak bytes / variance bytes² |
| --- | --- | --- | --- | --- | --- |
| parglare_lr | 24/24 | 5/6 | 1 | 1.892 / 0.018956 | 82346 / 0.0 |
| parglare_glr | 24/24 | 5/6 | 1 | 4.983 / 0.378994 | 119786 / 0.0 |
| parsimonious_peg | 24/24 | 6/6 | 0 | 1.372 / 0.031368 | 27976 / 0.0 |

The six invalid inputs are preserved and executed in a separate diagnostic lane: **parglare LR and GLR raise an IndexError for empty input**, rather than producing a normal syntax error; PEG rejects all six normally. The unchanged parglare package's empty-input error-formatting path indexes an empty line list. Crashes are retained as failures, not converted to successful rejection or removed from the corpus. Mixed valid/invalid timings are preserved raw but **are not used for a speed ranking** because outcomes differ. The allocation-proxy column uses this identical 30-input diagnostic workload, not the valid-only timing lane; it measures traced peak live Python bytes, not allocation traffic or native memory efficiency. The shared process's RSS observations are not assigned to individual candidates.

Grammar/parser construction is separately measured, each entry **median ms / population variance ms²** from five 100-construction batches:

| Construction operation | Median ms | Variance ms² |
| --- | --- | --- |
| parglare_shared_grammar | 1.201 | 0.055486 |
| parglare_lr_table_and_parser | 1.250 | 0.006876 |
| parglare_glr_table_and_parser | 1.234 | 0.008560 |
| parsimonious_grammar_and_parser | 1.803 | 0.027548 |

The shared parglare grammar compilation and LR/GLR table construction are separate stages; PEG construction produces its grammar and parser together. Do not rank individual construction stages as if their boundaries were equal. No arithmetic timing is compared with the five-language timings above.

## 10. Persistent syntax and semantic queries (separate layer)

```text
main.ts -> service.ts -> database.ts
```

[semantic_experiment.py](semantic_experiment.py) uses immutable interned token/line/file green nodes, position-bearing red views and a fixed numeric import/export grammar. This is a narrow persistence/cache prototype, not a complete TypeScript semantic engine. The query graph has six file-related queries (shape and value per file) plus one unrelated constant query to expose lazy-demand behavior.

Five iterations of **256 database-only updates** per mode/scenario were run. Timings exclude tree creation, baseline cache priming and correctness checks. The full policy intentionally recomputes all seven declared queries; lazy modes use the same inputs and requested main result but preserve unaffected results.

| Database edit | Mode | Median ms/256 updates | Variance ms² | Invalidated / evaluated per update |
| --- | --- | --- | --- | --- |
| value_change | full_recompute | 11.132 | 0.401417 | 7 / 7 |
| value_change | dependency_lazy | 3.802 | 0.080964 | 4 / 4 |
| value_change | equality_cutoff | 4.080 | 0.012819 | 4 / 4 |
| comment_only | full_recompute | 14.659 | 0.725396 | 7 / 7 |
| comment_only | dependency_lazy | 5.827 | 1.781393 | 4 / 4 |
| comment_only | equality_cutoff | 4.655 | 0.853603 | 4 / 1 |

Cached numeric answers match an independent text-only uncached oracle for every update and reversion. Cold/warm behavior, two edits without an intervening demand, deliberate stale-cache rejection, immutability, lossless reconstruction and shifted red positions are asserted. All assertions passed: **True**. The complete traces and allocation proxies are in [raw/semantic.json](raw/semantic.json).

Dependency-directed recomputation is sufficient **for this fixed acyclic graph**. Equality cutoff reduces comment-only work further; invalidation remains conservative, but unchanged dependency result versions avoid downstream query bodies. Real Salsa, dynamic dependency discovery, cycles, cancellation, concurrency, symbol resolution and type inference are **NOT EVALUATED**.

The prototype re-lexes the whole database and interns immutable structures; sharing is not incremental parser work avoidance. Both unchanged file roots retain identity through all updates. The first database edit shares **11/14 distinct green objects**, and each adjacent database pair shares 11 throughout both scenarios. Token sharing is counted by unique object identity, not node occurrences or allocations.

| Database edit | Reused unique greens min/max | New green objects / batch | Tree build median ms / variance ms² | Traced tree peak bytes / variance bytes² |
| --- | --- | --- | --- | --- |
| value_change | [11, 11] | 21 | 3.640 / 0.013195 | 109814 / 265610.2 |
| comment_only | [11, 11] | 674 | 3.961 / 0.081023 | 273041 / 792942.6 |

These are separate five-trial tree-building/retention measurements for the same 256 updates. Query-only traced peaks and all samples are preserved raw. The strong interner retains unique nodes across the batch; repeated numeric values allow interning of old structures, while unique comments cause greater retention. Thus no long-session or native memory bound is established. Red offsets use Python code points on ASCII/LF semantic fixtures, unlike the separate UTF-8/UTF-16 parser controls.

## 11. Native `.sjm` feasibility (engineering assessment)

### Current executable-source constraints

* [c7_native_driver.sjm:583](file:///E:/sajimora/sjm-core/frontend/c7_native_driver.sjm#L583) allocates a 134,217,728-byte `.bss` arena. [Runtime stubs:320](file:///E:/sajimora/sjm-core/frontend/c7_native_driver.sjm#L320) advance its cursor; no per-object free or rewind is exposed. This is **cumulative allocation**, not RSS. Lists double capacity and abandon prior buffers; an append-only integer list ending at capacity C consumes 16C arena bytes including its handle and abandoned growth buffers (C >= 4).
* Native compiler text uses integer lists rather than packed strings. Integer-list cells consume eight bytes before capacity/growth overhead; file I/O introduces additional packed copies. Existing token/AST arrays and full-file recursive descent are visible in [frontend.sjm:949](file:///E:/sajimora/sjm-core/frontend/frontend.sjm#L949) and [frontend.sjm:2576](file:///E:/sajimora/sjm-core/frontend/frontend.sjm#L2576).
* Native lowering constraints are in [c7_lower.sjm:1641](file:///E:/sajimora/sjm-core/frontend/c7_lower.sjm#L1641): usable integer lists/records and named calls do not imply general native Text/Float lowering, record-list literals or an indirect plugin-call ABI. Records/list handles are not immutable snapshots automatically. An explicit indexed-pool implementation is possible without advanced GC, but would be new parser work.
* The generated PE reserves a 1 MiB stack at [c7_native_driver.sjm:627](file:///E:/sajimora/sjm-core/frontend/c7_native_driver.sjm#L627). Deep recursive grammars need bounded depth or explicit stacks. Available runtime imports are fixed at [c7_native_driver.sjm:499](file:///E:/sajimora/sjm-core/frontend/c7_native_driver.sjm#L499); no exposed dynamic grammar-code loading API is present.
* [request_arena.sjm:32](file:///E:/sajimora/sjm-core/runtime/request_arena.sjm#L32) resets bookkeeping records, not the generated native arena cursor. [query_engine.sjm:26](file:///E:/sajimora/sjm-core/hir/query_engine.sjm#L26) checks supplied revisions/digests; it is not a dependency-tracking semantic engine.

These are source-inspection findings, not a new native compiler execution. Baseline fingerprints are preserved in [raw/native-source-hashes.json](raw/native-source-hashes.json). Concurrent changes appeared in native codegen files and an unrelated verification report directory; no experiment command wrote those files, and they were left untouched. The final audit explicitly records that the workspace was **not frozen**. The arena driver, frontend, lowering and dependency-manifest fingerprints supporting the central constraints remained unchanged at validation; the earlier regalloc snapshot did not. No current full native build or cleanliness claim is made.

| Candidate | Realistic `.sjm` construction / required structures | Expected memory, fixed grammar | Allocation and implementation burden | 128 MiB |
| --- | --- | --- | --- | --- |
| Deterministic LR/IELR | Integer action/goto tables, explicit state/value stack, indexed node pool; external table generation as data is plausible | O(n + T), including tree/stack; generator separate | No sophisticated allocator necessary for bounded inputs; moderate runtime, high grammar/generator work; IELR not implemented | NOT EVALUATED |
| Tree-sitter-style | LR/conflict tables, scanner context, edit maps, reusable subtrees, recovery states | O(n + T) baseline, plus branches/history | Very high: context-valid reuse and version lifetimes missing; bounded pools possible | NOT EVALUATED |
| GLR/RNGLR | Graph-structured stack, reduction worklists, deduplication, shared packed forest; RNGLR nullable handling | General CFG packed representation may require O(n³); enumerated alternatives may be exponential | Very high; graph sharing and branch reclamation essential; arena waste persists | NOT EVALUATED |
| PEG/packrat | Rule dispatch, input checkpoints, memo table, rollback-safe nodes, left-recursion policy | Standard full memo table O(Rn), plus output | High; integer tables can express it, but memo footprint and failed-branch lifetime need bounds | NOT EVALUATED |
| Lezer-style | LR/selective-GLR tables, compact tree buffers, fragments and lexical contexts | O(n + T) baseline plus branch/history costs | Very high; current eight-byte lists do not supply compact packed buffers automatically | NOT EVALUATED |
| Adaptive hybrid | Deterministic stack promotion to shared graph, conflict-preserving tables, safe merge/actions | Deterministic baseline; generalized bounds on fallback | Very high; no existing native LR core to adapt; promotion alone does not provide incremental reuse | NOT EVALUATED |
| Red-green + query layer | Immutable node pool, contextual views, identity/interning, query graph/cache, version lifetime policy | O(n + Q) for one version plus retained history; Q includes cached values/edges | High; no GC strictly required if storage reuse is bounded, but logical eviction does not reclaim bump allocations | NOT EVALUATED |

Here n is input size, T is grammar-table storage and R is memoized rules. These are theoretical storage models, not measurements or promises for arbitrary grammars.

| Candidate | Incremental capability in principle | Lossless CST capability in principle | Grammar plugins within current native constraints |
| --- | --- | --- | --- |
| Deterministic LR/IELR | Requires checkpoints/subtree/context machinery beyond LR | Yes with explicit trivia/source spans; not automatic | Serialized lexer/parser tables possible; loader/validation/generator missing |
| Tree-sitter-style | Core architectural goal; reference measured here | Source/trivia handling must be explicit | Tables possible; external scanners need native interfaces not currently supplied |
| GLR/RNGLR | Incremental generalized variants require additional algorithms | Yes; ambiguity may require a forest instead of one CST | Graph runtime plus tables/actions/scanners needed |
| PEG/packrat | Memo invalidation/dependencies required; ordinary packrat is not incremental | Yes with trivia capture; ordered choice selects one parse | Rule bytecode/data interpreter possible; not current native capability |
| Lezer-style | Fragment/context reuse; reference measured here | Compact syntax trees are not automatically token-lossless | Tables plus contextual tokenizer support needed |
| Adaptive hybrid | Independent reuse layer still required | Yes with a consistent tree/forest contract | Not evaluated; table/conflict/action format would be new |
| Red-green + queries | Structural sharing and query reuse, not a parsing algorithm | Green leaves can preserve every byte | Orthogonal to grammar choice; query APIs are a separate contract |

None requires Rust as an implementation language or adding Tree-sitter to production. No frozen compiler feature was changed to accommodate a candidate.

## 12. Weighted comparison matrix

Weights are exactly those requested. **P** is a measured *partial proxy* on these fixtures; **E** is a subjective engineering assessment. **NE = NOT EVALUATED / not responsibly scoreable**. Every numeric score is on 1–10. Arithmetic-only correctness is not inserted into a five-language score.

| Candidate | Correctness 20% | Grammar 15% | Incremental 15% | Recovery 10% | Memory 10% | Ambiguity 10% | Native 10% | Semantic 10% | Weighted total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tree-sitter | 9.9 P | 10.0 P | NE | 9.7 P | NE | NE | 4 E | NE | NOT CALCULATED |
| lezer | 9.6 P | 9.8 P | NE | 9.4 P | NE | NE | 4 E | NE | NOT CALCULATED |
| Deterministic LR / IELR | NE | NE | NE | NE | NE | NE | 8 E | NE | NOT CALCULATED |
| GLR / RNGLR | NE | NE | NE | NE | NE | NE | 3 E | NE | NOT CALCULATED |
| PEG / packrat | NE | NE | NE | NE | NE | NE | 5 E | NE | NOT CALCULATED |
| Hybrid adaptive | NE | NE | NE | NE | NE | NE | 3 E | NE | NOT CALCULATED |

Proxy rubric, preserved in [raw/scoring-rubric.json](raw/scoring-rubric.json): correctness = 10 × mean(valid acceptance, invalid detection); grammar = 10 × mean valid-fixture acceptance across the five languages; recovery = 10 × fraction of invalid originals both flagged and retaining both anchors; floor 1. These are transparent but correlated partial observations, **not independent full criterion scores**. Incremental timings remain measured quantities rather than being arbitrarily converted into quality points. Memory, true semantic ambiguity and semantic integration have no fair scored experiment here.

Native engineering scores reflect relative implementation burden: LR 8 (direct integer table runtime), PEG 5 (memo/lifetime work), Tree-sitter-style and Lezer-style 4 (several missing reuse/context/compact-tree mechanisms), GLR/RNGLR and hybrid 3 (graph/forest lifecycle). They do not certify runtime correctness or capacity. **No weighted total, normalized missing-weight total or numerical winner is manufactured.**

## 13. Technical risks

1. Tiny, authored examples can overstate coverage; accepted difficult syntax may still have the wrong interpretation.
2. Reparse equality is a same-tool oracle and cannot reveal shared grammar bugs or establish AST correctness.
3. Editor-style recovery can preserve declarations while swallowing important structure; two anchors are a deliberately narrow quality metric.
4. Small files, JIT/GC variance and fragment thresholds can hide benefits that appear only on larger files. No large-file speedup is predicted.
5. Native arena consumption accumulates from growth, discarded branches and retained versions; process RSS and Python-traced peaks do not describe it.
6. C++ context sensitivity, macros, indentation scanners and contextual lexing complicate data-only grammar plugins.
7. Generated-table provenance/licensing, hostile grammar validation, bounded branch growth, nesting and query cycles need explicit policies; none was hardened here.
8. A strong interner or cache eviction policy without native storage recycling can still exhaust the arena.

## 14. Recommended first implementation candidate

**Choose deterministic LR as the first bounded native experiment, not a universal architecture commitment.** The controlled arithmetic evidence demonstrates deterministic parsing and explicit conflict detection; current `.sjm` primitives can represent its tables and stacks without introducing graph/forest, memo invalidation and persistence machinery simultaneously. IELR table generation remains untested and should not be claimed as delivered.

For the five-language reference requirements, retain the measured Tree-sitter/Lezer evidence and their observed failures; do not translate reference acceptance into native readiness. A future native candidate must meet the same fixtures, source/trivia contract and cumulative allocation budget before any production decision. Generalized fallback and incremental persistence remain possible extensions, not promises or an architecture freeze.

For semantics, prefer the **simple dependency cache first**, with equality cutoff only where needed; the current three-file evidence does not warrant a full Salsa-scale engine. Persistence is orthogonal and must respect storage lifetime constraints.

This report closes the requested feasibility pass. **No follow-on implementation, migration, commit or production dependency change is performed.**

## 15. Explicitly untested capabilities and evidence ledger

* **NOT EVALUATED:** complete language grammar coverage; complete CST/AST correctness oracle; five-language semantic AST node counts; semantic disambiguation of C++/TypeScript difficult cases.
* **NOT EVALUATED:** IELR and RNGLR specifically; any five-language LR/GLR/PEG grammar set; standalone hybrid adaptive implementation; incremental LR/GLR/PEG; actual Salsa library.
* **NOT EVALUATED:** comparable exact changed-subtree counts, parser-native allocation-event counts, native `.sjm` memory/time, native 128 MiB fit, long-running editor sessions and retained-history bounds.
* **NOT EVALUATED:** dynamic grammar/code plugins, production grammar table generator, cycles/dynamic semantic dependencies, concurrent queries, cancellation and full compiler typechecking.
* **NOT EVALUATED:** large repositories, large generated datasets, full language parser construction, or any production migration.

Evidence arithmetic/integrity audit: **PASS**; this does not turn parser failures into passes. Workspace stayed frozen: **False**. All fingerprinted native files and production dependency manifests unchanged: **False**. Outside-research status differences (preserved, not modified by this experiment): `[' M sjm-core/codegen/pure_ir.sjm', ' M sjm-core/codegen/pure_pipeline.sjm', '?? verification/bootstrap/clean_room_test.ps1', '?? verification/reports/']`. [raw/validation.json](raw/validation.json) independently recomputes counts/statistics; parser failures remain findings rather than being converted to passes. [raw/harness-controls.json](raw/harness-controls.json) and [raw/lezer-controls.json](raw/lezer-controls.json) record Unicode/CRLF, old-snapshot and wrong-tree negative controls.

### Reproduction and preserved artifacts

All experiment code, fixtures, locks and raw outputs are under this directory. Runtime dependencies are in OS temporary storage only; [environment.json](environment.json) records this run's local paths. These paths are not portable, and the Qoder executable must be rediscovered after an application update. Use a matching runtime for comparable measurements.

From the repository root, with Python 3.12.10 and Node/npm available:

```sh
python research/universal-parser/setup_references.py
python research/universal-parser/generate_fixtures.py
python research/universal-parser/run_benchmarks.py
python research/universal-parser/grammar_probes.py
python research/universal-parser/semantic_experiment.py
python research/universal-parser/harness_controls.py
```

`setup_references.py` creates a fresh temporary dependency directory and uses the pinned Python requirements and npm integrity lock; it does not touch production manifests. To use the current local Qoder Node runtime, pass its freshly discovered executable as `--node` together with `--electron-node`. `run_benchmarks.py` automatically supplies the dependency/runtime environment and executes both control suites before benchmarking. Finish with:

```sh
python research/universal-parser/inspect_failures.py
python research/universal-parser/validate_experiment.py
python research/universal-parser/build_report.py
```

Raw benchmark files are `raw/tree-sitter-<language>-<trial>.json` and `raw/lezer-<language>-<trial>.json` for trials 0–4; [raw/summary.json](raw/summary.json) preserves five samples, medians and variances. Re-running the scripts intentionally replaces experiment outputs, never production artifacts. Validation includes this run's native fingerprints/status snapshot; a later changed workspace must be audited against a new baseline rather than treated as unchanged automatically.

### Documentation references (capabilities, not benchmark evidence)

* [Tree-sitter documentation](https://tree-sitter.github.io/tree-sitter/)
* [Lezer guide](https://lezer.codemirror.net/docs/guide/)
* [GNU Bison manual: LR table construction and generalized parsing](https://www.gnu.org/software/bison/manual/bison.html)
* [Bryan Ford: packrat parsing references](https://bford.info/packrat/)
* [Salsa documentation](https://salsa-rs.github.io/salsa/)

Retrieved documentation notes and claim boundaries are preserved in [raw/reference-notes.json](raw/reference-notes.json).
