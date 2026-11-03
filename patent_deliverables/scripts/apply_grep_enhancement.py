import os

md_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Sajimora_Comprehensive_Provisional_Specification_Revision.md'))

with open(md_path, 'r', encoding='utf-8') as f:
    text = f.read()

crlf = '\r\n' in text
nl = '\r\n' if crlf else '\n'

sec5_insert = (
    nl + nl +
    '6. **Inadequacy of Syntactic Pattern Matching and Lexical Tools (Grep/Regex):**' + nl +
    '   Conventional developer tooling frequently attempts to discover API routes and client usages using simple lexical pattern matching, regular expression scanners, or text-search utilities (such as `grep` or `ripgrep`). Such approaches suffer from fundamental semantic and architectural failure modes:' + nl +
    '   * **Semantic Blindness:** Lexical search treats source text as unstructured byte streams. It cannot distinguish between live network interfaces and occurrences in comments, string literals, mock fixtures, documentation, or dead code.' + nl +
    '   * **Inability to Resolve Class Hierarchies and Inheritance:** Lexical tools cannot track class inheritance, interface implementations, method overloading, or generic type substitutions. For example, when a controller inherits route mappings or return types from an abstract base class (`class UserController extends BaseCrudController`), lexical tools fail to resolve the concrete types or paths.' + nl +
    '   * **Inability to Peel Reactive and Framework Wire Wrappers:** Lexical tools cannot unwrap framework-specific reactive, container, or pagination envelopes (e.g., Spring Data `Page`, Project Reactor `Mono`, or `ResponseEntity`) to extract the canonical underlying data-transfer schema (`WireType`).' + nl +
    '   * **Fragility Under Code Transformations and Builder Chaining:** Lexical pattern matchers break when HTTP clients, route registrations, or endpoints are aliased (e.g., `import * as transport from \'axios\'`, `got as fetchJson`), instantiated across multiple statements via builder patterns (e.g., `Routing.builder().path(...)`), or evaluated across template strings.' + nl +
    '   * **Absence of Soundness and Conservation Proofs:** Lexical search provides zero mathematical accounting or obligation conservation. When dynamic boundaries or runtime parameters are encountered, lexical tools fail silently, creating dangerous false negatives that permit breaking changes to escape into production.' + nl + nl +
    '   While the present invention incorporates high-throughput raw-byte ASCII token scanning in its native pre-filtering layer (§9.6), said scanning is strictly utilized as a hardware-cooperative pre-filter to bypass Concrete Syntax Tree (CST) construction for non-interface files. Analytical verification and backward-compatibility reasoning are subsequently performed by a semantic compiler-state engine operating over canonical TypeIR records and Control Flow Graphs under closed-loop mathematical obligation accounting.'
)

target_sec5 = 'Furthermore, non-atomic file writing during process interruption can corrupt source code on disk.'
assert target_sec5 in text, 'target_sec5 not found'
text = text.replace(target_sec5, target_sec5 + sec5_insert, 1)

sec6_insert = (
    nl +
    '8. To provide a **semantically sound alternative to lexical text-search utilities (such as grep)** that resolves nominal class hierarchies, unwraps reactive and container wire types, tracks aliased call sites, and enforces closed-loop obligation conservation ($|\\text{Accounted}| = |\\text{Discovered}|$) to prevent false negatives across dynamic software boundaries.'
)
target_sec6 = '7. To provide an **Ed25519 cryptographic contract admission policy engine** to enforce provenance and tamper-evident authorization over serialized contract artifacts.'
assert target_sec6 in text, 'target_sec6 not found'
text = text.replace(target_sec6, target_sec6 + sec6_insert, 1)

sec9_insert = (
    nl +
    '* **Hardware-Cooperative Pre-Filtering vs. Lexical Oracles:** The raw-byte ASCII token scan functions exclusively as an architectural gate to eliminate CST allocation overhead for non-interface files; it is not an oracle for semantic verification. Files passing the pre-filter are parsed into full syntax trees and canonical TypeIR structures, ensuring that lexical pre-filtering does not compromise type soundness or obligation conservation.'
)
target_sec9 = 'prior to process exit.'
assert target_sec9 in text, 'target_sec9 not found'
text = text.replace(target_sec9, target_sec9 + sec9_insert, 1)

with open(md_path, 'w', encoding='utf-8') as f:
    f.write(text)

print('Successfully updated:', md_path)
