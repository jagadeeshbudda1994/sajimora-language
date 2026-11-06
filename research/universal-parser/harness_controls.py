import json
from pathlib import Path

from run_benchmarks import inspect_tree, point, signature
from tree_sitter import Language, Parser
import tree_sitter_typescript

ROOT = Path(__file__).resolve().parent


def main():
    parser = Parser(Language(tree_sitter_typescript.language_typescript()))
    original = '// SUPE_DOC \U0001d6c2\r\nexport function before() { return 17 + 23; }\r\nexport function after() { return 0; }\r\n'.encode()
    tree = parser.parse(original)
    initial = signature(tree, original)
    a = original.index(b'17')
    changed = original[:a] + b'(19 * 2)' + original[a + 2:]
    old = tree.copy()
    old.edit(start_byte=a, old_end_byte=a + 2, new_end_byte=a + 8,
             start_point=point(original, a), old_end_point=point(original, a + 2),
             new_end_point=point(changed, a + 8))
    incremental = parser.parse(changed, old)
    full = parser.parse(changed)
    assert signature(incremental, changed) == signature(full, changed)
    assert initial == signature(tree, original)
    assert initial != signature(full, changed)
    inspection = inspect_tree(tree, original, ['before', 'after'])
    assert inspection['positions_ok'] and inspection['leaf_span_ok']
    assert inspection['comment_markers_covered'] and all(inspection['anchors'].values())
    broken = parser.parse(b'function before( { @ return ;')
    assert broken.root_node.has_error
    assert signature(tree.copy(), original) == initial
    result = {'status': 'PASS', 'controls': [
        'UTF-8 non-BMP comment with CRLF and byte/point conversion',
        'Incremental/full signature agreement for a length-changing edit',
        'Negative control: old/wrong tree differs from edited-tree signature',
        'Original snapshot stays unchanged after copy/edit/parse',
        'Independent before/after identifier and comment marker positions',
        'Missing/ERROR nodes are detected on intentionally broken syntax']}
    (ROOT / 'raw/harness-controls.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
