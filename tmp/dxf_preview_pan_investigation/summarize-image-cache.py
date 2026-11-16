"""Read-only summary and provenance verification of six isolated paired runs."""
import hashlib
import json
from pathlib import Path
import statistics
import sys

base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent/'image-cache-pairs'
data = {f'{variant}-{i}': json.loads((base/f'{variant}-{i}.json').read_text(encoding='utf-8'))
        for variant in ('vector', 'image') for i in (1, 2, 3)}
first = data['vector-1']
manifest = []
for key, raw in data.items():
    assert raw['formal_state_equal'] and not raw['callback_errors'], key
    assert raw['source_hashes'] == first['source_hashes'], key
    assert raw['source_sha256'] == first['source_sha256'], key
    assert (raw['canvas'], raw['tk'], raw['scaling'], raw['bounds'], raw['display_state']) == (
        first['canvas'], first['tk'], first['scaling'], first['bounds'], first['display_state']), key
    tool_hashes = raw['tool_hashes'] | raw['prepared_probe']['isolated_tool_hashes']
    for name, digest in tool_hashes.items():
        path = base/'tool-source'/name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, (key, name)
    if key.startswith('image'):
        assert all(row['accepted'] for row in raw['prepared_probe']['preparations']), key
        assert all(not row['input_verified'] for row in raw['prepared_probe']['preparations']), key
    manifest.append(dict(sample=key, sha256=hashlib.sha256((base/f'{key}.json').read_bytes()).hexdigest(),
                         source_hashes=raw['source_hashes'], tool_hashes=tool_hashes))

def percentile(values, q):
    values = sorted(values)
    point = (len(values)-1)*q
    low = int(point)
    high = min(low+1, len(values)-1)
    return values[low]+(values[high]-values[low])*(point-low)

summary = dict(groups={}, initial_cached_ready_ms={}, process_peak_mib={}, preparations={})
for group in ('sustained', 'recenter', 'dense', 'large_jump', 'reverse'):
    result = {}
    for variant in ('vector', 'image'):
        rows = [next(row for row in data[f'{variant}-{i}']['prepared_probe']['rows']
                     if row['group'] == group) for i in (1, 2, 3)]
        result[variant] = dict(
            median_ms=[row['median_ms'] for row in rows],
            p95_ms=[percentile([s['wall_ms'] for s in (row['samples'][1:] if len(row['samples']) > 3
                       else row['samples'])], .95) for row in rows],
            max_ms=[row['max_ms'] for row in rows],
            first_motion_ms=[row['samples'][0]['wall_ms'] for row in rows],
            press_to_first_including_producer_sleep_ms=[row['samples'][0]['since_press_ms'] for row in rows],
            ready_ms=[row['ready']['wall_ms'] for row in rows],
            release_ms=[row['release']['wall_ms'] for row in rows],
            full=[row['motion_full'] for row in rows],
            release_full=[row['release_full'] for row in rows],
            source_peak_items=[row['peak_items'] for row in rows])
        assert all(row['release_full'] == 1 for row in rows)
    assert result['vector']['full'] == result['image']['full']
    result['median_improvement_pct'] = [(a-b)/a*100 for a, b in zip(
        result['vector']['median_ms'], result['image']['median_ms'])]
    summary['groups'][group] = result

for variant in ('vector', 'image'):
    raws = [data[f'{variant}-{i}'] for i in (1, 2, 3)]
    summary['initial_cached_ready_ms'][variant] = [r['setup']['cached_dialog_to_ready_ms'] for r in raws]
    summary['process_peak_mib'][variant] = [max(row['memory']['peak_working_set']
        for row in r['prepared_probe']['rows'])/2**20 for r in raws]
    if variant == 'image':
        for i, raw in enumerate(raws, 1):
            rows = raw['prepared_probe']['preparations']
            keys = rows[0]['stages']
            summary['preparations'][str(i)] = dict(count=len(rows),
                max_extra_working_set_mib=max(row['extra_working_set'] for row in rows)/2**20,
                max_combined_native_items=max(row['combined_native_items'] for row in rows),
                stage_median_ms={key: statistics.median(row['stages'][key] for row in rows) for key in keys},
                stage_max_ms={key: max(row['stages'][key] for row in rows) for key in keys},
                first_preparation=rows[0], image_motions=sum(row['image_used'] for row in raw['prepared_probe']['motions']))

(base/'runtime-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
(base/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
for group, row in summary['groups'].items():
    print(group, 'vector', [round(v, 3) for v in row['vector']['median_ms']],
          'image', [round(v, 3) for v in row['image']['median_ms']],
          'gain%', [round(v, 2) for v in row['median_improvement_pct']])
print('peak MiB', summary['process_peak_mib'])
print('all provenance/formal/full-count checks passed')
