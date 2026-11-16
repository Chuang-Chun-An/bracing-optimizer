"""Paired isolated image-cache timing; only run after the pixel/hit gates pass."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import benchmark_dxf_preview_pan as benchmark
    import dxf_preview_pan_prepared_probe as prepared
    from dxf_preview_image_cache_experiment import ManagedImageExperiment
    enabled = '--image-cache' in sys.argv
    if enabled:
        sys.argv.remove('--image-cache')
        def report_option(name):
            if name not in sys.argv:
                raise SystemExit(f'{name} is required: current image prototype is not qualified')
            index = sys.argv.index(name)
            path = Path(sys.argv.pop(index+1))
            sys.argv.pop(index)
            return json.loads(path.read_text(encoding='utf-8'))
        pixels = report_option('--gate-report')
        fixtures = report_option('--fixture-report')
        digest = hashlib.sha256(Path(__file__).with_name('dxf_preview_image_cache_experiment.py').read_bytes()).hexdigest()
        if not (pixels.get('disposition') == 'continuous_pass'
                and pixels.get('prototype_sha256') == digest
                and fixtures.get('disposition') == 'fixture_pass'
                and fixtures.get('experiment_sha256') == digest):
            raise SystemExit('Image timing blocked: pixel/hit/fallback gates must pass for this exact prototype source')
    original = prepared.prepared_probe

    def run(dialog, root, drain, clock, bounds, memory, **kwargs):
        if enabled:
            with ManagedImageExperiment(dialog, root, drain, memory) as experiment:
                rows = original(dialog, root, experiment.drain, clock, bounds, memory, **kwargs)
                result = dict(variant='isolated_image', rows=rows,
                    preparations=experiment.preparations, motions=experiment.motions,
                    drops=experiment.drops)
        else:
            result = dict(variant='current_vector', rows=original(
                dialog, root, drain, clock, bounds, memory, **kwargs))
        result['isolated_tool_hashes'] = {name: hashlib.sha256(
            Path(__file__).with_name(name).read_bytes()).hexdigest() for name in (
                Path(__file__).name, 'dxf_preview_image_cache_experiment.py',
                'probe_dxf_preview_image_cache.py')}
        return result

    prepared.prepared_probe = run
    benchmark.main()
