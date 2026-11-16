"""Verify the fixed independent runs and summarize diagnosis, not performance."""
import hashlib
import json
from pathlib import Path

base = Path(__file__).parent
project = base.parents[2]
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
raws = [json.loads((base/f'confirmed-{i}/diagnosis.json').read_text()) for i in (1, 2, 3)]
assert len({r['pid'] for r in raws}) == 3
assert [r['reverse'] for r in raws] == [False, True, False]
assert all(r['repetitions'] == 20 and len(r['rows']) == 480 and not r['callback_errors'] for r in raws)
assert len({r['script_sha256'] for r in raws}) == 1
assert raws[0]['script_sha256'] == digest(base/'final-tool-source/investigate_dxf_preview_capture.py')
assert raws[0]['capture_base_sha256'] == digest(base/'final-tool-source/probe_dxf_preview_image_cache.py')
for raw in raws:
    assert len({r['frame'] for r in raw['rows']}) == 480
    for name, sha in raw['product_hashes'].items():
        assert sha == digest(project/name), name
    assert raw['product_hashes'] == raws[0]['product_hashes']
    assert all(row['api_success'] and row['gdi_flush_success'] for row in raw['rows'])
    assert all(row.get('source_gdi_flush_success', True) for row in raw['rows'])
    assert all(row.get('dwm_flush_hresult', 0) == 0 and row.get('warm_dwm_hresult', 0) in (0, None)
               for row in raw['rows'])

rows = [row for raw in raws for row in raw['rows']]
summary = dict(primary_captures=len(rows), different_before_after=sum(not r['same_raw_bytes'] for r in rows),
    stale_initial_frames=sum(r['stale_initial_frame'] for r in rows), matrix={}, fixture_diagnostics={}, exploratory_fixtures={},
    product_hashes=raws[0]['product_hashes'], resources=[dict(before=r['resources_before'], after=r['resources_after']) for r in raws],
    secondary_rescue_captures=sum('rescue' in r for r in rows))
for scenario in ('fresh_covered', 'warm_move_offscreen', 'rebuild_offscreen', 'fresh_offscreen', 'hidden', 'empty'):
    summary['matrix'][scenario] = {}
    for barrier in ('none', 'source_gdi', 'source_gdi_dwm', 'warm_gdi_dwm'):
        selected = [r for r in rows if r['scenario'] == scenario and r['barrier'] == barrier]
        assert len(selected) == 60
        summary['matrix'][scenario][barrier] = dict(total=60,
            before_wrong=sum(not r['before_equal'] for r in selected),
            after_wrong=sum(not r['after_equal'] for r in selected),
            stale=sum(r['stale_initial_frame'] for r in selected))
for name in ('fixture-none', 'fixture-warm-dwm', 'fixture-postflush', 'fixture-warm-postflush'):
    raw = json.loads((base/name/'fixture-diagnosis.json').read_text())
    assert raw['disposition'] == 'diagnostic_only'
    exploratory = name in ('fixture-none', 'fixture-warm-dwm')
    source_folder = 'final-tool-source' if exploratory else 'trace-final-tool-source'
    for filename, sha in raw['tool_hashes'].items():
        assert sha == digest(base/source_folder/filename), filename
    frames = [row for config in raw['fixture_result']['rows'] for row in config['result']['rows']]
    target = summary['exploratory_fixtures'] if exploratory else summary['fixture_diagnostics']
    target[name] = dict(observed=raw['observed_fixture_disposition'],
        configurations=len(raw['fixture_result']['rows']), frames=len(frames),
        different_pixels=sum(row['different_pixels'] for row in frames),
        lifecycle=len(raw['fixture_result']['lifecycle']),
        captured_pairs=sum('same_raw_bytes' in r for r in raw['captures']),
        changed_pairs=sum(not r['same_raw_bytes'] for r in raw['captures'] if 'same_raw_bytes' in r),
        black_cache_captures=[r for r in raw['captures'] if r.get('preparing_cache') and
                              r.get('after_extrema') == [[0, 0], [0, 0], [0, 0]]])

rejection = json.loads((base/'rejection.json').read_text())
assert rejection['script_sha256'] == digest(base/'final-tool-source/check_dxf_capture_rejection.py')
summary['rejection'] = rejection
summary['manifest'] = [dict(path=str(path.relative_to(base)), sha256=digest(path)) for path in (
    *(base/f'confirmed-{i}/diagnosis.json' for i in (1, 2, 3)),
    base/'fixture-none/fixture-diagnosis.json', base/'fixture-warm-dwm/fixture-diagnosis.json',
    base/'fixture-postflush/fixture-diagnosis.json', base/'fixture-warm-postflush/fixture-diagnosis.json',
    base/'rejection.json')]
(base/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print('verified', summary['primary_captures'], 'primary captures, before/after changed', summary['different_before_after'])
print('stale initial frames', summary['stale_initial_frames'], 'rescue captures', summary['secondary_rescue_captures'])
for scenario, modes in summary['matrix'].items():
    print(scenario, {key: value['after_wrong'] for key, value in modes.items()})
print('fixtures', summary['fixture_diagnostics'])
