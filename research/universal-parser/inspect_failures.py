import ast
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    corpus = json.loads((ROOT / 'corpus.json').read_text(encoding='utf-8'))
    fixtures = {f['id']: f for f in corpus['fixtures']}
    issues, python_checks = [], []
    for fixture in corpus['fixtures']:
        if fixture['language'] != 'python':
            continue
        result = dict(id=fixture['id'], declared_valid=fixture['valid'])
        try:
            ast.parse((ROOT / fixture['path']).read_bytes().decode('utf-8'))
            result['cpython_accepts'] = True
        except SyntaxError as error:
            result.update(cpython_accepts=False, error=str(error))
        assert result['cpython_accepts'] == result['declared_valid']
        python_checks.append(result)
    for tool in ['tree-sitter', 'lezer']:
        for language in corpus['languages']:
            raw = json.loads((ROOT / 'raw' / f'{tool}-{language}-0.json').read_text(encoding='utf-8'))
            for row in raw['results']:
                if row['basic']['parse_ok'] != row['expected_valid']:
                    issues.append(dict(tool=tool, id=row['id'], basic=row['basic'],
                                       source=(ROOT / fixtures[row['id']]['path']).read_bytes().decode('utf-8')))
    environment = json.loads((ROOT / 'environment.json').read_text(encoding='utf-8'))
    script = r'''
const fs = require('node:fs'), path = require('node:path');
const reference = require('node:module').createRequire(path.join(process.argv[2], 'node', 'package.json'));
const parser = reference('@lezer/cpp').parser;
const root = process.argv[1];
const source = fs.readFileSync(path.join(root, 'fixtures/cpp/17_unicode_crlf_comments.cpp'), 'utf8');
const variants = {original: source, LF_only: source.replace(/\r\n/g, '\n'), ASCII_comments_CRLF: source.replace(/[^\x00-\x7F]/g, '?')};
const results = {};
for (const [name, text] of Object.entries(variants)) {
  const cursor = parser.parse(text).cursor(), errors = [];
  do { if (cursor.type.isError) errors.push({from: cursor.from, to: cursor.to}); } while (cursor.next());
  results[name] = {source: text, errors, error_free: errors.length === 0};
}
process.stdout.write(JSON.stringify(results));
'''
    output = subprocess.check_output([environment['node_executable'], '-e', script, str(ROOT), environment['dependency_root']],
                                     env={**os.environ, **environment.get('node_environment', {})})
    variants = json.loads(output)
    result = dict(scope='Untimed diagnosis; benchmark fixtures and expectations are unchanged',
                  issues=issues, cpython_syntax_checks=python_checks,
                  lezer_cpp_line_ending_controls=variants)
    (ROOT / 'raw/failure-inspection.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'syntax_disagreements': len(issues), 'cpython_agrees_with_all_25_flags': True,
                      'cpp_variant_error_counts': {k: len(v['errors']) for k, v in variants.items()}}))


if __name__ == '__main__':
    main()
