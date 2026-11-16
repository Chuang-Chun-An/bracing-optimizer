"""Audit fixed displayed-Canvas diagnosis evidence; no Tk or product mutation."""
import hashlib
import json
from collections import Counter
from pathlib import Path

base = Path(__file__).parent
project = base.parents[2]
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
rounds = [json.loads((base/f'confirmed-{n}/diagnosis.json').read_text()) for n in (1, 2, 3)]
assert len({r['pid'] for r in rounds}) == 3
assert [r['reverse'] for r in rounds] == [False, True, False]
expected_hashes = rounds[0]['hashes']
matrix = {}
stale_composite_on_world = 0
stale_world_on_restored = 0
for report in rounds:
    assert report['repetitions'] == 20 and len(report['rows']) == 320
    assert not report['callback_errors'] and report['hashes'] == expected_hashes
    by_frame = {}
    for row in report['rows']:
        assert row['api_success'] and row['gdi_flush_success'] and row['expected_independent']
        if row['barrier'] == 'gdi_dwm':
            assert row['source_gdi_success'] and row['source_dwm_hresult'] == 0
        by_frame.setdefault(row['frame'], {})[row['stage']] = row
        key = row['stage']+'/'+row['barrier']+('/covered' if row['covered'] else '/exposed')
        entry = matrix.setdefault(key, dict(total=0, wrong=0))
        entry['total'] += 1
        entry['wrong'] += not row['equal']
    assert len(by_frame) == 80
    for frame in by_frame.values():
        c, w, r = (frame[stage] for stage in ('composite', 'world_after_drain', 'restored'))
        stale_composite_on_world += not w['equal'] and w['actual_sha256'] == c['expected_sha256']
        stale_world_on_restored += not r['equal'] and r['actual_sha256'] == w['expected_sha256']
    counterexample = report['occlusion_counterexample']
    assert counterexample['expected_composites'][0] == counterexample['expected_composites'][1]
    assert counterexample['expected_worlds'][0] != counterexample['expected_worlds'][1]
    assert counterexample['exception_restore']

fixtures = json.loads((base/'fixtures-final/diagnosis.json').read_text())
y1a = json.loads((base/'y1a/diagnosis.json').read_text())
for report in (fixtures, y1a):
    assert report['hashes'] == expected_hashes and report['disposition'] == 'diagnostic_only'
    for row in report['rows']:
        assert row['native_restore'] and row['hits_restore'] and row['exception_restore']
        assert all(not target['installation_allowed'] for target in row['targets'])
assert len(fixtures['rows']) == 13 and len(y1a['rows']) == 3
assert max(row['hit_counts'][0] for row in fixtures['rows']) > 0
assert max(row['hit_counts'][1] for row in fixtures['rows']) > 0
assert max(row['hit_counts'][2] for row in fixtures['rows']) > 0
assert all(row['model_selection_unchanged'] for row in fixtures['rows'])
assert all(row['formal_unchanged'] for row in y1a['rows'])
setup = json.loads((base/'y1a/setup.json').read_text())
assert setup['formal_state_equal'] and not setup['callback_errors']
for name, value in expected_hashes.items():
    assert digest(project/name) == value, name
old = json.loads((base.parent/'black-frame-diagnosis/verification.json').read_text())
for name, value in old['product_unchanged'].items():
    assert expected_hashes[name] == value
assert expected_hashes['tools/dxf_preview_image_cache_experiment.py'] == old['failed_prototype_unchanged']

aggregate = Counter()
for report in rounds:
    for row in report['rows']:
        aggregate[(row['barrier'], row['stage'], 'wrong' if not row['equal'] else 'correct')] += 1
paths = [base/f'confirmed-{n}/diagnosis.json' for n in (1, 2, 3)]
paths += [base/'fixtures-final/diagnosis.json', base/'y1a/diagnosis.json', base/'y1a/setup.json']
summary = dict(disposition='diagnostic_only', candidate_adopted=False,
    comparisons=960, painted_comparisons=720, no_drain_controls=240,
    counterexample_captures=12, matrix=matrix,
    aggregate={'/'.join(key): value for key, value in aggregate.items()},
    stale_composite_on_world=stale_composite_on_world, stale_world_on_restored=stale_world_on_restored,
    sources=expected_hashes, independent_pids=[r['pid'] for r in rounds],
    resources=[dict(before=r['resources_before'], after=r['resources_after']) for r in rounds],
    fixtures=[{key: row[key] for key in ('name', 'canvas', 'fixed_items', 'world_items', 'clipped_count',
        'hit_counts', 'composite_restored_equal', 'native_restore', 'hits_restore', 'exception_restore', 'targets')}
        for row in fixtures['rows']],
    y1a=[{key: row[key] for key in ('name', 'canvas', 'fixed_items', 'world_items', 'clipped_count',
        'hit_counts', 'composite_restored_equal', 'formal_unchanged', 'targets')} for row in y1a['rows']],
    source_dxf_sha256=y1a['source_sha256'],
    counterexamples=[r['occlusion_counterexample'] for r in rounds],
    raw_manifest=[dict(path=str(path.relative_to(base)), sha256=digest(path)) for path in paths])
(base/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps({key: summary[key] for key in ('comparisons', 'painted_comparisons',
    'stale_composite_on_world', 'stale_world_on_restored', 'aggregate', 'y1a')}, indent=2))
