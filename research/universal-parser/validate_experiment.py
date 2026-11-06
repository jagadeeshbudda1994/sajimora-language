import hashlib
import json
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent


def main():
    corpus = json.loads((ROOT / 'corpus.json').read_text(encoding='utf-8'))
    provenance = json.loads((ROOT / 'raw/provenance.json').read_text(encoding='utf-8'))
    summaries = json.loads((ROOT / 'raw/summary.json').read_text(encoding='utf-8'))
    checks = []
    kinds = ['token', 'expression', 'insert_function', 'delete_function', 'import', 'introduce_error', 'repair_error']
    for language in corpus['languages']:
        fixtures = [f for f in corpus['fixtures'] if f['language'] == language]
        assert len(fixtures) == 25
        assert sum(f['valid'] for f in fixtures) == 18
        assert len({(ROOT / f['path']).read_bytes() for f in fixtures}) == 25
        for f in fixtures:
            data = (ROOT / f['path']).read_bytes()
            assert hashlib.sha256(data).hexdigest() == provenance['fixture_sha256'][f['path']]
            assert len(data) <= 4096
            text = data.decode('utf-8')
            assert [e['kind'] for e in f['edits']] == kinds
            before_error = None
            for edit in f['edits']:
                a = edit['start']
                b = a + len(edit['old_text'])
                assert text[a:b] == edit['old_text']
                if edit['kind'] == 'introduce_error':
                    before_error = text
                text = text[:a] + edit['new_text'] + text[b:]
                if edit['kind'] == 'repair_error':
                    assert text == before_error
        checks.append(f'{language}: 25 distinct fixtures, 18 valid, all seven sequential edits valid')
    failures = []
    for summary in summaries:
        trials = [json.loads((ROOT / 'raw' / f"{summary['tool']}-{summary['language']}-{i}.json").read_text(encoding='utf-8')) for i in range(5)]
        assert all(len(t['results']) == 25 and t['batch'] == 20 for t in trials)
        assert all(len(r['edits']) == 7 for t in trials for r in t['results'])
        for key, selector in [
            ('full_corpus_ms', lambda t: sum(r['full_ns'] for r in t['results']) / 1e6),
            ('incremental_edits_ms', lambda t: sum(e['incremental_ns'] for r in t['results'] for e in r['edits']) / 1e6),
            ('full_edits_ms', lambda t: sum(e['full_reparse_ns'] for r in t['results'] for e in r['edits']) / 1e6)]:
            samples = [selector(t) for t in trials]
            assert samples == summary[key]['samples']
            assert statistics.median(samples) == summary[key]['median']
            assert statistics.pvariance(samples) == summary[key]['variance']
        passing = sum(e['equals_full'] for t in trials for r in t['results'] for e in r['edits'])
        assert passing == summary['differential_pass']
        assert summary['differential_total'] == 875
        failures.extend(summary['differential_failures'])
        # Repeatability of correctness is separate from repeatability of timing.
        correctness = lambda t: [(r['id'], r['basic'], [(e['kind'], e['equals_full'], e['basic']) for e in r['edits']]) for r in t['results']]
        assert all(correctness(t) == correctness(trials[0]) for t in trials)
    checks.append('50 raw workers: 5 independent processes per tool/language; timing statistics independently recomputed')
    checks.append('8750 incremental/full differential results recounted; correctness stable across all trials')
    probe = json.loads((ROOT / 'raw/grammar-probes.json').read_text(encoding='utf-8'))
    for group in ('construction', 'parse', 'valid_only_parse'):
        for entry in probe['measurements'][group].values():
            values = entry['batch_elapsed']
            assert len(values['samples']) == 5
            assert statistics.median(values['samples']) == values['median']
            assert statistics.pvariance(values['samples']) == values['population_variance']
    assert [c['glr_solutions'] for c in probe['self_tests']['ambiguity']['cases']] == [2, 5, 14]
    assert len(probe['failures']['unexpected_reference_tool_failures']) == 2
    assert hashlib.sha256((ROOT / 'grammar_probes.py').read_bytes()).hexdigest() == probe['script']['sha256']
    semantic = json.loads((ROOT / 'raw/semantic.json').read_text(encoding='utf-8'))
    assert semantic['all_assertions_passed']
    assert hashlib.sha256((ROOT / 'semantic_experiment.py').read_bytes()).hexdigest() == semantic['source_provenance']['script_sha256']
    for scenario in semantic['scenarios'].values():
        for entry in scenario['query_benchmark']['modes'].values():
            values = entry['timing']
            assert len(values['raw_ns']) == 5
            assert statistics.median(values['raw_ns']) == values['median_ns']
            assert statistics.pvariance(values['raw_ns']) == values['population_variance_ns2']
            assert all(x == scenario['expected_batch_checksum'] for x in entry['batch_checksums'])
    checks.append('Arithmetic and semantic five-trial statistics, ambiguity counts, failures and script fingerprints checked')
    hashes = json.loads((ROOT / 'raw/native-source-hashes.json').read_text(encoding='utf-8'))
    observed_hashes = {p: hashlib.sha256((REPO / p).read_bytes()).hexdigest() for p in hashes}
    unchanged = {p: observed_hashes[p] == digest for p, digest in hashes.items()}
    before = set((ROOT / 'raw/initial-status.txt').read_text(encoding='utf-8').splitlines())
    after_text = subprocess.check_output(['git', 'status', '--short'], cwd=REPO, text=True)
    after = set(after_text.splitlines())
    outside_changes = sorted(line for line in after.symmetric_difference(before) if not line[3:].startswith('research'))
    result = dict(evidence_integrity='PASS', checks=checks,
                  differential_failures=failures,
                  native_evidence_and_manifests_unchanged=unchanged,
                  observed_current_source_hashes=observed_hashes,
                  workspace_frozen=all(unchanged.values()) and not outside_changes,
                  outside_research_status_changes=outside_changes,
                  scope='PASS certifies evidence arithmetic only, not all parser outcomes or a frozen workspace. Not a full language correctness certificate or native compiler regression run.')
    (ROOT / 'raw/validation.json').write_text(json.dumps(result, indent=2) + '\n')
    (ROOT / 'raw/final-status.txt').write_text(after_text)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
