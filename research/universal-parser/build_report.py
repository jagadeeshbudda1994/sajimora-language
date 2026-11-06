import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |'] +
                     ['| ' + ' | '.join(str(cell) for cell in row) + ' |' for row in rows])


def measurement(stats):
    return f"{stats['median']:.3f} / {stats['variance']:.6f}"


def main():
    summary = load('raw/summary.json')
    corpus = load('corpus.json')
    provenance = load('raw/provenance.json')
    semantic = load('raw/semantic.json')
    validation = load('raw/validation.json')
    probe = load('raw/grammar-probes.json')
    lezer_control = load('raw/lezer-controls.json')
    by_key = {(s['tool'], s['language']): s for s in summary}
    total_diff = sum(s['differential_total'] for s in summary)
    pass_diff = sum(s['differential_pass'] for s in summary)
    fixture_by_id = {f['id']: f for f in corpus['fixtures']}
    headline = table(['Corpus (18 expected-valid fixtures each)', 'Tree-sitter accepted', 'Lezer accepted'], [
        [language, *[f"{by_key[tool, language]['valid_accepted'] / 18:.0%} ({by_key[tool, language]['valid_accepted']}/18)" for tool in ['tree-sitter', 'lezer']]] for language in corpus['languages']])
    correctness = table(['Tool / language', 'Valid accepted', 'Invalid flagged', 'Positions / leaf bounds', 'Comment checks'], [
        [f"{s['tool']} / {s['language']}", f"{s['valid_accepted']}/18", f"{s['invalid_flagged']}/7", f"{s['position_checks']}/25", f"{s['comment_checks']}/{s['comment_applicable']}"] for s in summary])
    performance = table(['Tool / language', 'Original 25 parses', '175 incremental edits', '175 matching full reparses', 'Peak worker RSS MiB', 'Original syntax nodes'], [
        [f"{s['tool']} / {s['language']}", measurement(s['full_corpus_ms']), measurement(s['incremental_edits_ms']), measurement(s['full_edits_ms']), measurement(s['peak_rss_mib']) if s['peak_rss_mib'] else 'NOT EVALUATED', s['cst_nodes']] for s in summary])
    incremental = table(['Tool / language', 'Differential equality (5 trials)', 'Reused exposed identities / resulting identities (trial 0)', 'Incremental/full time ratio'], [
        [f"{s['tool']} / {s['language']}", f"{s['differential_pass']}/{s['differential_total']}", f"{s['reused_nodes']}/{s['edit_nodes']} ({s['reused_nodes'] / s['edit_nodes']:.0%})", f"{s['incremental_edits_ms']['median'] / s['full_edits_ms']['median']:.2f}"] for s in summary])
    recovery_rows, difficult_rows = [], []
    for tool in ['tree-sitter', 'lezer']:
        for language in corpus['languages']:
            results = load(f'raw/{tool}-{language}-0.json')['results']
            invalid = [r for r in results if not r['expected_valid']]
            difficult = [r for r in results if fixture_by_id[r['id']]['ambiguity'] and r['expected_valid']]
            recovery_rows.append([f'{tool} / {language}', len(invalid), sum(not r['basic']['parse_ok'] for r in invalid), sum(all(r['basic']['anchors'].values()) for r in invalid), sum(not r['basic']['parse_ok'] and all(r['basic']['anchors'].values()) for r in invalid)])
            difficult_rows.append([f'{tool} / {language}', len(difficult), sum(r['basic']['parse_ok'] for r in difficult), 'NOT EVALUATED'])
    semantic_rows = []
    for scenario, result in semantic['scenarios'].items():
        for mode, data in result['query_benchmark']['modes'].items():
            counts, timing = data['counts_per_batch'], data['timing']
            semantic_rows.append([scenario, mode, f"{timing['median_ms']:.3f}", f"{timing['population_variance_ms2']:.6f}", f"{counts['invalidated']['total'] // 256} / {counts['evaluated']['total'] // 256}"])
    probe_rows, construction_rows, persistence_rows = [], [], []
    for candidate, data in probe['measurements']['valid_only_parse'].items():
        timing = data['per_corpus']
        outcomes = probe['self_tests']['arithmetic'][candidate]
        traced = probe['measurements']['python_traced_memory_proxy'][candidate]['peak_above_baseline']
        probe_rows.append([candidate, '24/24',
            f"{sum(r.get('outcome') == 'SYNTAX REJECTION' for r in outcomes)}/6",
            sum(r.get('outcome') == 'REFERENCE TOOL CRASH' for r in outcomes),
            f"{timing['median'] / 1e6:.3f} / {timing['population_variance'] / 1e12:.6f}",
            f"{traced['median']:.0f} / {traced['population_variance']:.1f}"])
    for candidate, data in probe['measurements']['construction'].items():
        timing = data['per_construction']
        construction_rows.append([candidate, f"{timing['median'] / 1e6:.3f}", f"{timing['population_variance'] / 1e12:.6f}"])
    for scenario, data in semantic['scenarios'].items():
        trees = data['tree_interning_benchmark']
        peaks = [x['peak_above_baseline_bytes'] for x in trees['python_traced_allocation_proxy']['separate_untimed_runs']]
        persistence_rows.append([scenario, data['trees']['database_reused_unique_range'],
            trees['per_iteration_interning_counters'][0]['new_green_nodes'],
            f"{trees['timing']['median_ms']:.3f} / {trees['timing']['population_variance_ms2']:.6f}",
            f"{statistics.median(peaks):.0f} / {statistics.pvariance(peaks):.1f}"])
    score_rows = []
    for tool, native in [('tree-sitter', 4), ('lezer', 4)]:
        entries = [s for s in summary if s['tool'] == tool]
        accepted = sum(s['valid_accepted'] for s in entries) / 90
        detected = sum(s['invalid_flagged'] for s in entries) / 35
        recovery = sum(row[4] for row in recovery_rows if row[0].startswith(tool + ' /')) / 35
        score_rows.append([tool, f'{max(1, 10 * (accepted + detected) / 2):.1f} P', f'{max(1, 10 * accepted):.1f} P', 'NE', f'{max(1, 10 * recovery):.1f} P', 'NE', 'NE', f'{native} E', 'NE', 'NOT CALCULATED'])
    for tool, native in [('Deterministic LR / IELR', 8), ('GLR / RNGLR', 3), ('PEG / packrat', 5), ('Hybrid adaptive', 3)]:
        score_rows.append([tool, 'NE', 'NE', 'NE', 'NE', 'NE', 'NE', f'{native} E', 'NE', 'NOT CALCULATED'])
    corpus_rows = []
    for language in corpus['languages']:
        fixtures = [f for f in corpus['fixtures'] if f['language'] == language]
        sizes = [(ROOT / f['path']).stat().st_size for f in fixtures]
        corpus_rows.append([language, len(fixtures), 18, 7, sum(sizes), f'{min(sizes)}–{max(sizes)}'])
    failures = [(s['tool'], s['language'], s['valid_failures'], s['unflagged_invalid']) for s in summary if s['valid_failures'] or s['unflagged_invalid']]
    version_text = ', '.join(f"`{name} {version}`" for name, version in sorted(provenance['versions'].items()))
    text = f'''# SUPE: Small-Scale Architecture Comparison

Date: 2026-11-06. Status: **bounded reference experiment complete; no production architecture selected**.

## 1. Executive summary

{headline}

These are hand-authored **syntax-acceptance percentages**, not full-language correctness or production coverage. The corpus contains 125 files: 90 expected-valid and 35 intentionally invalid. Across both reference configurations, **{pass_diff}/{total_diff}** edited-tree comparisons matched that same tool's full reparse.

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

Hardware/runtime: `{provenance['platform']}`; `{provenance['processor']}`; {provenance['physical_cpus']} physical / {provenance['logical_cpus']} logical CPUs; {provenance['total_ram_bytes'] / 2**30:.1f} GiB RAM. Python `{provenance['python'].split()[0]}`; Node `{provenance['node']}` (local Qoder Electron Node mode). No timings from another machine are mixed in.

Python reference packages: {version_text}.

Lezer references: `@lezer/common 1.5.5`, `@lezer/javascript 1.5.6`, `@lezer/java 1.1.5`, `@lezer/python 1.1.19`, `@lezer/rust 1.0.3`, `@lezer/cpp 1.1.6`; transitive packages and integrity hashes are in [npm-reference-lock.json](npm-reference-lock.json). Default tree buffer length is 1024 and fragment minimum gap is 128; no post-result tuning was applied.

## 4. Five-language fixture corpus

{table(['Language', 'Files', 'Expected valid', 'Intentional errors', 'UTF-8 bytes total', 'Bytes/file range'], corpus_rows)}

[corpus.json](corpus.json) records per-file feature tags, validity expectations, difficult-syntax flags and all edit spans. [generate_fixtures.py](generate_fixtures.py) reproduces [fixtures/](fixtures/). The fixture hashes in [raw/provenance.json](raw/provenance.json) bind measurements to source contents.

Each language includes declarations, parameterized functions, class/struct equivalents, imports and export/visibility equivalents, nested expressions, control flow, generics/templates or Python typing, comments/documentation, invalid syntax and difficult constructs. Python `__all__`, Java ordinary imports/public members, Rust `pub/use` and C++ includes/visibility are not identical module-export systems. No Java module-system or modern C++ module completeness is claimed. Unicode and CRLF fixtures exercise offset conversions. Small `before`/`after` declarations surround focal syntax and serve as limited recovery anchors.

The 18 valid cases per language are representative examples, not a random sample or a language-specification denominator. Intentional errors must not be counted as failed valid parses.

## 5. Basic parsing and correctness

{correctness}

**Measured:** error-free acceptance of expected-valid inputs; detection of expected-invalid syntax; node-span containment/ordering; Tree-sitter byte-to-row/column consistency; Lezer UTF-16 boundary consistency; designated comment span checks; recovery anchor identifiers in function/method syntax.

**Partial only:** these validate observable syntax properties, not every grammar production or every CST node kind. Differential equality compares complete exposed node signatures (types, structure, spans, error flags and leaf text; Tree-sitter also fields and named/missing flags) **within one implementation**. Two matching parses may share the same grammar bug. Cross-tool tree equality is not meaningful because their representations differ.

**AST correctness and five-language AST node counts: NOT EVALUATED.** Neither reference produces a common semantic AST here. The arithmetic probe's small expression-tree oracle is a different, explicitly limited test. Full lossless CST reconstruction from the parser tree alone is also **NOT EVALUATED**: retaining the original source permits trivia-gap recovery but does not prove the tree itself stores every byte.

Original syntax disagreements (tool, language, rejected valid IDs, accepted invalid IDs):

```text
{json.dumps(failures, indent=2)}
```

[raw/failure-inspection.json](raw/failure-inspection.json) preserves exact sources and untimed diagnostic controls. CPython 3.12.10 agrees with all 25 Python fixture validity flags, including rejection of the empty class suite that Tree-sitter accepts. For Lezer C++, changing only CRLF to LF removes the error in the Unicode/comment fixture; replacing non-ASCII comment characters while retaining CRLF does not. Thus that observed failure is line-ending/preprocessor related, not evidence that Unicode comments are unsupported. The separate dependent-template-member fixture remains a syntax-coverage failure. No reference grammar or fixture expectation was patched to hide these results.

Comment checks cover only the six comment/documentation-bearing originals (one per language plus Python's incomplete-class comment), using designated text spans in comment/string nodes. They are not 125 complete trivia-preservation certificates.

## 6. Incremental parsing

Every fixture executes: token change, expression replacement, function insertion, deletion of that inserted function, import change, syntax-error injection and repair.

{incremental}

The ratio is **median incremental time / median full-reparse time on edited inputs**; below 1 means the incremental API was faster in this test. This is not an isolated algorithm speedup.

Tree-sitter reuse counts intersect exposed native node IDs while keeping both trees alive. Lezer reuse counts shared `Tree`/`TreeBuffer` objects, weighting buffers by stored node entries. These identity domains differ: do **not** rank the absolute node/reuse counts across tools. Counts use trial 0; correctness is checked in all five trials. New-identity nodes are stored per edit, but they are not allocation counts or a portable count of semantically changed subtrees. Tree-sitter changed ranges are separately preserved; a lexical edit can leave its structural changed-range list empty. Lezer has no corresponding public changed-subtree count in this harness. **Exact, comparable changed-subtree counts: NOT EVALUATED.**

The installed Lezer LR runtime explicitly enables fragment reuse only when document length is **greater than 4 × bufferLength** (`@lezer/lr/dist/index.cjs`, constructor `Parse`, line 1286 in this run). With default bufferLength 1024, every 149–471-byte corpus file is below that 4096-code-unit threshold, explaining zero reuse without changing parser settings. An **untimed {lezer_control['untimed_reuse_control']['code_units']}-code-unit positive harness control** reused {lezer_control['untimed_reuse_control']['shared_stored_entries']} stored entries and matched a full parse, verifying the identity counter/API path. It is not added to benchmark timings or language coverage. Larger-file incremental speed/crossover and many retained editor versions remain **NOT EVALUATED**.

## 7. Error recovery

{table(['Tool / language', 'Invalid originals', 'Flagged', 'Both anchors retained', 'Flagged AND both anchors'], recovery_rows)}

Recovery quality is the strict conjunction in the final column. Preserving an anchor does not prove nearby expression structure or diagnostic quality is correct. Raw records retain individual missing/error-node spans and the results for every injected/repair edit.

The corpus covers missing separators/semicolons where required, unclosed delimiters, missing parameter names, invalid expressions, incomplete classes/structures and incomplete generic syntax. Semicolon omission is not inherently erroneous in Python or TypeScript; validity expectations are language-specific, and optional-semicolon examples are valid. Arithmetic rejection is not recovery: LR/GLR/PEG recovery scores remain unevaluated rather than receiving credit for throwing an error.

## 8. Ambiguity and difficult grammar

{table(['Tool / language', 'Difficult valid fixtures', 'Accepted without errors', 'Independent semantic disambiguation'], difficult_rows)}

The difficult flags cover TypeScript generic/comparison syntax, Java nested generics/expressions, Python indentation, Rust macros/turbofish and C++ template/declaration-expression cases. **Acceptance is not proof of the right interpretation.** Python indentation and Rust token-tree macros are context-sensitive lexical/syntactic challenges, not necessarily grammatically ambiguous forests. No alternative-count metric is inferred from Tree-sitter or Lezer returning a single tree.

The controlled probe uses `E -> E + E | number`. Deterministic LR construction reports **one unresolved shift/reduce conflict** with automatic shift preferences disabled. GLR preserves **2, 5 and 14 distinct trees** for three, four and five addends respectively, matching Catalan counts; tree shapes, ordered leaves and evaluated values are checked. PEG selects **one right-associated tree**, not multiple alternatives. In the ordered-choice control, `('a' / 'ab') 'c'` rejects `abc`, whereas reversing the choice accepts it. This illustrates PEG semantics, not a parser bug.

These are functional probes only: ambiguous-forest timing/scalability is **NOT EVALUATED**. Exact grammars, inputs and results are in [raw/grammar-probes.json](raw/grammar-probes.json); the deterministic table constructor is parglare's **LALR-labelled construction**, not IELR, and its generalized engine is GLR, not a verified RNGLR implementation.

## 9. Memory and performance measurements

Each time entry is **median ms / population variance ms²**. Each RSS entry is **median MiB / population variance MiB²**. Original timing is the sum over 25 fixtures; edit timings cover 175 states, each represented by a 20-call mean per trial.

{performance}

Peak RSS is the operating-system process high-water mark, **including interpreter, loaded grammar, harness and correctness traversals**. It is not a parser-only heap delta and cannot certify native arena use. Baseline/final RSS and all five samples are in the raw workers. No ranking of `.sjm` memory efficiency is derived from Python-versus-Node RSS.

**Full-language allocation traffic/counts: NOT EVALUATED.** Python `tracemalloc` would miss important C parser allocations; JavaScript heap deltas are not allocation-event counts. Separate arithmetic/semantic Python-traced peaks are proxies only and never replace OS RSS or cumulative arena accounting. CST counts refer to each reference's exposed syntax representation; AST counts are unavailable.

### Bounded arithmetic probe (separate workload)

Five trials × 100 repetitions of the same **24 valid inputs** form the comparable timing lane. Every candidate passed all 24 hand-computed expression AST/value checks, including precedence and associativity. Time is **median ms per 24-input corpus / variance ms²**, excluding AST conversion/evaluation. LR/PEG build native concrete parse trees and GLR builds a packed forest (one solution here); these output representations remain different.

{table(['Candidate', 'Valid AST/value checks', 'Normal invalid rejection', 'Invalid crash cases', '24-valid-input parse time', 'Separate traced peak bytes / variance bytes²'], probe_rows)}

The six invalid inputs are preserved and executed in a separate diagnostic lane: **parglare LR and GLR raise an IndexError for empty input**, rather than producing a normal syntax error; PEG rejects all six normally. The unchanged parglare package's empty-input error-formatting path indexes an empty line list. Crashes are retained as failures, not converted to successful rejection or removed from the corpus. Mixed valid/invalid timings are preserved raw but **are not used for a speed ranking** because outcomes differ. The allocation-proxy column uses this identical 30-input diagnostic workload, not the valid-only timing lane; it measures traced peak live Python bytes, not allocation traffic or native memory efficiency. The shared process's RSS observations are not assigned to individual candidates.

Grammar/parser construction is separately measured, each entry **median ms / population variance ms²** from five 100-construction batches:

{table(['Construction operation', 'Median ms', 'Variance ms²'], construction_rows)}

The shared parglare grammar compilation and LR/GLR table construction are separate stages; PEG construction produces its grammar and parser together. Do not rank individual construction stages as if their boundaries were equal. No arithmetic timing is compared with the five-language timings above.

## 10. Persistent syntax and semantic queries (separate layer)

```text
main.ts -> service.ts -> database.ts
```

[semantic_experiment.py](semantic_experiment.py) uses immutable interned token/line/file green nodes, position-bearing red views and a fixed numeric import/export grammar. This is a narrow persistence/cache prototype, not a complete TypeScript semantic engine. The query graph has six file-related queries (shape and value per file) plus one unrelated constant query to expose lazy-demand behavior.

Five iterations of **256 database-only updates** per mode/scenario were run. Timings exclude tree creation, baseline cache priming and correctness checks. The full policy intentionally recomputes all seven declared queries; lazy modes use the same inputs and requested main result but preserve unaffected results.

{table(['Database edit', 'Mode', 'Median ms/256 updates', 'Variance ms²', 'Invalidated / evaluated per update'], semantic_rows)}

Cached numeric answers match an independent text-only uncached oracle for every update and reversion. Cold/warm behavior, two edits without an intervening demand, deliberate stale-cache rejection, immutability, lossless reconstruction and shifted red positions are asserted. All assertions passed: **{semantic['all_assertions_passed']}**. The complete traces and allocation proxies are in [raw/semantic.json](raw/semantic.json).

Dependency-directed recomputation is sufficient **for this fixed acyclic graph**. Equality cutoff reduces comment-only work further; invalidation remains conservative, but unchanged dependency result versions avoid downstream query bodies. Real Salsa, dynamic dependency discovery, cycles, cancellation, concurrency, symbol resolution and type inference are **NOT EVALUATED**.

The prototype re-lexes the whole database and interns immutable structures; sharing is not incremental parser work avoidance. Both unchanged file roots retain identity through all updates. The first database edit shares **11/14 distinct green objects**, and each adjacent database pair shares 11 throughout both scenarios. Token sharing is counted by unique object identity, not node occurrences or allocations.

{table(['Database edit', 'Reused unique greens min/max', 'New green objects / batch', 'Tree build median ms / variance ms²', 'Traced tree peak bytes / variance bytes²'], persistence_rows)}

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

{table(['Candidate', 'Correctness 20%', 'Grammar 15%', 'Incremental 15%', 'Recovery 10%', 'Memory 10%', 'Ambiguity 10%', 'Native 10%', 'Semantic 10%', 'Weighted total'], score_rows)}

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

Evidence arithmetic/integrity audit: **{validation['evidence_integrity']}**; this does not turn parser failures into passes. Workspace stayed frozen: **{validation['workspace_frozen']}**. All fingerprinted native files and production dependency manifests unchanged: **{all(validation['native_evidence_and_manifests_unchanged'].values())}**. Outside-research status differences (preserved, not modified by this experiment): `{validation['outside_research_status_changes']}`. [raw/validation.json](raw/validation.json) independently recomputes counts/statistics; parser failures remain findings rather than being converted to passes. [raw/harness-controls.json](raw/harness-controls.json) and [raw/lezer-controls.json](raw/lezer-controls.json) record Unicode/CRLF, old-snapshot and wrong-tree negative controls.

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
'''
    (ROOT / 'ARCHITECTURE_COMPARISON.md').write_text(text, encoding='utf-8')
    print('Wrote ARCHITECTURE_COMPARISON.md from preserved evidence')


if __name__ == '__main__':
    main()
