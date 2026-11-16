"""Measure only the selected, unchanged product; no candidate research."""
from pathlib import Path
import hashlib
import json
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
prior = json.loads((ROOT / 'tmp/dxf_preview_pan_investigation/timer8-product-final/after-1.json').read_text(encoding='utf-8'))
source = Path(prior['source'])
manifest = {'source': str(source), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'python': sys.version, 'runs': []}
for index in range(1, 4):
    output = OUT / f'product-{index}.json'
    assert not output.exists(), f'Keep previous evidence: {output}'
    command = [sys.executable, '-B', '-X', 'utf8', str(ROOT / 'tools/benchmark_dxf_preview_pan.py'),
               '--module-root', str(ROOT), '--source', str(source), '--output', str(output),
               '--product-pan-probe', '--rounds', '1']
    started = time.perf_counter()
    with (OUT / f'product-{index}.log').open('w', encoding='utf-8') as stream:
        result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f'Product run {index} failed: {result.returncode}; see its log')
    raw = json.loads(output.read_text(encoding='utf-8'))
    assert raw['formal_state_equal'] and not raw['callback_errors']
    assert raw['product_preparation']['margin'] == .1
    entry = {'run': index, 'command': command, 'seconds': time.perf_counter()-started,
             'raw_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
             'source_hashes': raw['source_hashes'], 'tool_hashes': raw['tool_hashes'],
             'setup': raw['setup'], 'paths': []}
    for row in raw['prepared_probe']:
        samples = row['samples'][1:] if len(row['samples']) > 3 else row['samples']
        values = sorted(sample['wall_ms'] for sample in samples)
        position = (len(values)-1)*.95
        low = int(position)
        p95 = values[low] + (values[min(low+1, len(values)-1)]-values[low])*(position-low)
        item = {'group': row['group'], 'samples': len(values),
                'median_ms': statistics.median(values), 'max_ms': max(s['wall_ms'] for s in row['samples']),
                'p95_ms': p95 if len(values) >= 20 else None,
                'first_step_ms': row['samples'][0]['since_press_ms'],
                'ready_ms': row['ready']['wall_ms'], 'press_drain_ms': row['press_drain']['wall_ms'],
                'release_ms': row['release']['wall_ms'], 'motion_full': row['motion_full'],
                'release_full': row['release_full'], 'peak_items': row['peak_items'], 'memory': row['memory']}
        assert item['release_full'] == 1
        if row['group'] == 'sustained':
            assert item['motion_full'] == 0
        entry['paths'].append(item)
    manifest['runs'].append(entry)
    (OUT/'product-summary.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Product run', index, [(p['group'], round(p['median_ms'], 3), p['motion_full']) for p in entry['paths']], flush=True)
