import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = json.loads((ROOT / 'environment.json').read_text(encoding='utf-8'))
DEPS = Path(ENV['dependency_root'])
sys.path.insert(0, str(DEPS / 'python'))
ITERATIONS = 5
BATCH = 20


def point(data, offset):
    prefix = data[:offset]
    return (prefix.count(b'\n'), len(prefix.rsplit(b'\n', 1)[-1]))


def nodes(root):
    result = []
    stack = [(root, 0, None)]
    while stack:
        node, depth, field = stack.pop()
        result.append((node, depth, field))
        stack.extend((child, depth + 1, node.field_name_for_child(i))
                     for i, child in reversed(list(enumerate(node.children))))
    return result


def signature(tree, data):
    return [(n.type, d, field, n.start_byte, n.end_byte, tuple(n.start_point),
             tuple(n.end_point), n.is_named, n.is_missing, n.is_error,
             data[n.start_byte:n.end_byte].hex() if not n.child_count else None)
            for n, d, field in nodes(tree.root_node)]


def inspect_tree(tree, data, anchors):
    all_nodes = nodes(tree.root_node)
    errors = [dict(type=n.type, start=n.start_byte, end=n.end_byte, missing=n.is_missing)
              for n, _, _ in all_nodes if n.is_error or n.is_missing]
    ordered = sorted((n.start_byte, n.end_byte) for n, _, _ in all_nodes
                     if not n.child_count and n.end_byte > n.start_byte)
    span_ok = all(0 <= a <= b <= len(data) for a, b in ordered)
    span_ok &= all(b <= c for (_, b), (c, _) in zip(ordered, ordered[1:]))
    positions_ok = all(tuple(n.start_point) == point(data, n.start_byte)
                       and tuple(n.end_point) == point(data, n.end_byte)
                       and 0 <= n.start_byte <= n.end_byte <= len(data)
                       for n, _, _ in all_nodes)
    comments = [(n.start_byte, n.end_byte) for n, _, _ in all_nodes if 'comment' in n.type.lower()]
    documented = comments + [(n.start_byte, n.end_byte) for n, _, _ in all_nodes if n.type == 'string']
    markers = [m for m in [b'SUPE_DOC', b'SUPE_COMMENT', b'Unicode offset probe:',
                          b'Return a length:', b'Return a value:', b'Unicode stays in comments:',
                          b'Outer comment', b'nested comment', b'The required suite'] if m in data]
    comment_ok = all(any(a <= data.index(m) and data.index(m) + len(m) <= b
                        for a, b in documented) for m in markers) if markers else None
    found = {}
    for name in anchors:
        found[name] = any(data[n.start_byte:n.end_byte] == name.encode()
                          and 'identifier' in n.type.lower()
                          and any('function' in p.type or 'method' in p.type
                                  for p in ancestors(n))
                          for n, _, _ in all_nodes)
    return dict(parse_ok=not tree.root_node.has_error, errors=errors,
                node_count=len(all_nodes), positions_ok=positions_ok,
                leaf_span_ok=span_ok, comment_markers_covered=comment_ok,
                comment_nodes=len(comments), anchors=found)


def ancestors(node):
    while node.parent is not None:
        node = node.parent
        yield node


def worker(language, trial, output):
    import psutil
    from tree_sitter import Language, Parser
    import importlib
    module = importlib.import_module('tree_sitter_' + language)
    capsule = module.language_typescript if language == 'typescript' else module.language
    parser = Parser(Language(capsule()))
    process = psutil.Process()
    baseline = process.memory_info().rss
    corpus = json.loads((ROOT / 'corpus.json').read_text(encoding='utf-8'))
    results = []
    for fixture in corpus['fixtures']:
        if fixture['language'] != language:
            continue
        data = (ROOT / fixture['path']).read_bytes()
        tree = parser.parse(data)
        basic = inspect_tree(tree, data, fixture['anchors'])
        start = time.perf_counter_ns()
        for _ in range(BATCH):
            full = parser.parse(data)
        full_ns = (time.perf_counter_ns() - start) / BATCH
        row = dict(id=fixture['id'], expected_valid=fixture['valid'], bytes=len(data),
                   full_ns=full_ns, basic=basic, edits=[])
        text = data.decode('utf-8')
        for edit in fixture['edits']:
            a = edit['start']
            b = a + len(edit['old_text'])
            assert text[a:b] == edit['old_text'], (fixture['id'], edit)
            changed = text[:a] + edit['new_text'] + text[b:]
            new_data = changed.encode('utf-8')
            ba = len(text[:a].encode('utf-8'))
            bb = len(text[:b].encode('utf-8'))
            nb = ba + len(edit['new_text'].encode('utf-8'))
            kwargs = dict(start_byte=ba, old_end_byte=bb, new_end_byte=nb,
                          start_point=point(data, ba), old_end_point=point(data, bb),
                          new_end_point=point(new_data, nb))
            elapsed = 0
            for _ in range(BATCH):
                start = time.perf_counter_ns()
                old = tree.copy()
                old.edit(**kwargs)
                incremental = parser.parse(new_data, old)
                elapsed += time.perf_counter_ns() - start
            old_ids = {n.id for n, _, _ in nodes(old.root_node)}
            new_nodes = nodes(incremental.root_node)
            reused = sum(n.id in old_ids for n, _, _ in new_nodes)
            changed_ranges = [dict(start=r.start_byte, end=r.end_byte)
                              for r in old.changed_ranges(incremental)]
            oracle = parser.parse(new_data)
            start = time.perf_counter_ns()
            for _ in range(BATCH):
                reparsed = parser.parse(new_data)
            reparse_ns = (time.perf_counter_ns() - start) / BATCH
            row['edits'].append(dict(kind=edit['kind'], incremental_ns=elapsed / BATCH,
                                     full_reparse_ns=reparse_ns,
                                     equals_full=signature(incremental, new_data) == signature(oracle, new_data),
                                     node_count=len(new_nodes), reused_nodes=reused,
                                     new_identity_nodes=len(new_nodes) - reused,
                                     changed_ranges=changed_ranges,
                                     basic=inspect_tree(incremental, new_data, fixture['anchors'])))
            text, data, tree = changed, new_data, incremental
        results.append(row)
    mem = process.memory_info()
    payload = dict(tool='tree-sitter', language=language, trial=trial, batch=BATCH,
                   rss_baseline_bytes=baseline, rss_final_bytes=mem.rss,
                   peak_rss_bytes=getattr(mem, 'peak_wset', None), results=results)
    output.write_text(json.dumps(payload, separators=(',', ':')) + '\n')


def stat(values):
    return dict(median=statistics.median(values), variance=statistics.pvariance(values), samples=values)


def run():
    corpus = json.loads((ROOT / 'corpus.json').read_text(encoding='utf-8'))
    assert len(corpus['fixtures']) == 125
    files = {p['path']: hashlib.sha256((ROOT / p['path']).read_bytes()).hexdigest()
             for p in corpus['fixtures']}
    versions = {d.metadata['Name']: d.version
                for d in importlib.metadata.distributions(path=[str(DEPS / 'python')])}
    (ROOT / 'requirements-reference.txt').write_text(''.join(f'{k}=={v}\n' for k, v in sorted(versions.items())))
    (ROOT / 'npm-reference-lock.json').write_bytes((DEPS / 'node' / 'package-lock.json').read_bytes())
    node = ENV.get('node_executable', 'node')
    node_env = {**os.environ, **ENV.get('node_environment', {}), 'SUPE_DEPS': str(DEPS)}
    import psutil
    meta = dict(python=sys.version, executable=sys.executable, node=subprocess.check_output(
                    [node, '--version'], env=node_env, text=True).strip(),
                platform=platform.platform(), processor=platform.processor(),
                logical_cpus=os.cpu_count(), physical_cpus=psutil.cpu_count(logical=False),
                total_ram_bytes=psutil.virtual_memory().total,
                versions=versions, iterations=ITERATIONS, batch=BATCH,
                fixture_sha256=files, timer='perf_counter_ns / process.hrtime.bigint',
                timestamp_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                git_head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                execution='Sequential workers; interleaved tool order by trial; fresh process per language/tool/trial; no tracing in timed regions',
                timings='In-process parse calls after one initial parse. Incremental includes tree.copy/edit or addTree/applyChanges and parse. No source construction, IO, oracle, traversal or startup inside timers. One warmup parse is not a guarantee of JIT steady state.',
                ast_correctness='NOT EVALUATED', memory_allocations='NOT EVALUATED')
    (ROOT / 'raw' / 'provenance.json').write_text(json.dumps(meta, indent=2) + '\n')
    subprocess.run([sys.executable, str(ROOT / 'harness_controls.py')], env=node_env, check=True)
    subprocess.run([node, str(ROOT / 'lezer_worker.cjs'), '--controls'], env=node_env, check=True)
    for trial in range(ITERATIONS):
        for language in corpus['languages']:
            tools = ['tree-sitter', 'lezer'] if trial % 2 == 0 else ['lezer', 'tree-sitter']
            for tool in tools:
                out = ROOT / 'raw' / f'{tool}-{language}-{trial}.json'
                command = ([sys.executable, str(Path(__file__).resolve()), '--worker', language,
                            '--trial', str(trial), '--output', str(out)] if tool == 'tree-sitter'
                           else [node, str(ROOT / 'lezer_worker.cjs'), language, str(trial), str(out)])
                subprocess.run(command, env=node_env, check=True, timeout=120)
        print(f'Completed paired full-language trial {trial + 1}/{ITERATIONS}', flush=True)
    summarize()


def summarize():
    corpus = json.loads((ROOT / 'corpus.json').read_text(encoding='utf-8'))
    summaries = []
    for tool in ['tree-sitter', 'lezer']:
        for language in corpus['languages']:
            trials = [json.loads((ROOT / 'raw' / f'{tool}-{language}-{i}.json').read_text(encoding='utf-8'))
                      for i in range(ITERATIONS)]
            rows = trials[0]['results']
            edits = [e for r in rows for e in r['edits']]
            invalid = [r for r in rows if not r['expected_valid']]
            valid = [r for r in rows if r['expected_valid']]
            all_edits = [e for t in trials for r in t['results'] for e in r['edits']]
            summaries.append(dict(tool=tool, language=language,
                valid_accepted=sum(r['basic']['parse_ok'] for r in valid), valid_total=len(valid),
                invalid_flagged=sum(not r['basic']['parse_ok'] for r in invalid), invalid_total=len(invalid),
                invalid_surrounding_anchors=sum(all(r['basic']['anchors'].values()) for r in invalid),
                position_checks=sum(r['basic']['positions_ok'] and r['basic']['leaf_span_ok'] for r in rows),
                comment_checks=sum(r['basic']['comment_markers_covered'] is True for r in rows),
                comment_applicable=sum(r['basic']['comment_markers_covered'] is not None for r in rows),
                differential_pass=sum(e['equals_full'] for e in all_edits), differential_total=len(all_edits),
                full_corpus_ms=stat([sum(r['full_ns'] for r in t['results']) / 1e6 for t in trials]),
                incremental_edits_ms=stat([sum(e['incremental_ns'] for r in t['results'] for e in r['edits']) / 1e6 for t in trials]),
                full_edits_ms=stat([sum(e['full_reparse_ns'] for r in t['results'] for e in r['edits']) / 1e6 for t in trials]),
                peak_rss_mib=stat([t['peak_rss_bytes'] / 2**20 for t in trials]) if all(t['peak_rss_bytes'] for t in trials) else None,
                baseline_rss_mib=stat([t['rss_baseline_bytes'] / 2**20 for t in trials]),
                cst_nodes=sum(r['basic']['node_count'] for r in rows),
                reused_nodes=sum(e['reused_nodes'] for e in edits),
                edit_nodes=sum(e.get('storage_node_count', e['node_count']) for e in edits),
                valid_failures=[r['id'] for r in valid if not r['basic']['parse_ok']],
                unflagged_invalid=[r['id'] for r in invalid if r['basic']['parse_ok']],
                differential_failures=[dict(id=r['id'],kind=e['kind'],trial=t['trial']) for t in trials for r in t['results'] for e in r['edits'] if not e['equals_full']],
                edit_kinds={kind: dict(equal=sum(e['equals_full'] for e in edits if e['kind'] == kind),
                    reused_nodes=sum(e['reused_nodes'] for e in edits if e['kind'] == kind),
                    nodes=sum(e['node_count'] for e in edits if e['kind'] == kind))
                    for kind in dict.fromkeys(e['kind'] for e in edits)}))
    (ROOT / 'raw' / 'summary.json').write_text(json.dumps(summaries, indent=2) + '\n')
    for s in summaries:
        print(s['tool'], s['language'], f"valid={s['valid_accepted']}/{s['valid_total']}",
              f"invalid={s['invalid_flagged']}/{s['invalid_total']}",
              f"diff={s['differential_pass']}/{s['differential_total']}")


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--worker')
    args.add_argument('--trial', type=int)
    args.add_argument('--output', type=Path)
    args.add_argument('--summarize', action='store_true')
    options = args.parse_args()
    if options.worker:
        worker(options.worker, options.trial, options.output)
    elif options.summarize:
        summarize()
    else:
        run()
