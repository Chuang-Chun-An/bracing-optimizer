"""Re-run existing closure suites without altering tests or assertions."""
from pathlib import Path
import faulthandler
import hashlib
import json
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT)]
GROUPS = {
    'boundaries': ['test_dxf_module_boundaries', 'test_presentation_module_boundaries'],
    'final': [
        'test_dxf_preview_pan', 'test_dxf_preview_pan_gui',
        'test_dxf_preview_pan_prepared', 'test_dxf_preview_pan_invariants',
        'test_dxf_input', 'test_cad_view_interaction',
        'test_dxf_preview_visibility', 'test_dxf_preview_elevation_filter',
        'test_dxf_preview_elevation_gui', 'test_dxf_review_items',
        'test_dxf_review_layout', 'test_dxf_source_exclusion',
        'test_dxf_design_zone_annotations', 'test_presentation_module_boundaries',
    ],
}
group = sys.argv[1]
output = Path(__file__).parent
watchdog = '--no-watchdog' not in sys.argv
started = time.perf_counter()
with (output / f'{group}.log').open('w', encoding='utf-8') as stream:
    faulthandler.enable(file=stream)
    if watchdog:
        faulthandler.dump_traceback_later(60, repeat=True, file=stream)
    try:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromNames(GROUPS[group]))
    finally:
        faulthandler.cancel_dump_traceback_later()
    data = {
        'group': group, 'watchdog': watchdog, 'modules': GROUPS[group], 'run': result.testsRun,
        'failures': [(str(case), trace) for case, trace in result.failures],
        'errors': [(str(case), trace) for case, trace in result.errors],
        'skipped': [(str(case), reason) for case, reason in result.skipped],
        'seconds': time.perf_counter() - started,
        'test_hashes': {name: hashlib.sha256(
            (ROOT / 'tests' / f'{name}.py').read_bytes()).hexdigest()
            for name in GROUPS[group]},
    }
(output / f'{group}.json').write_text(
    json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({key: data[key] for key in ('group', 'run', 'seconds')}, ensure_ascii=False))
print('failures', len(result.failures), 'errors', len(result.errors), 'skipped', len(result.skipped))
sys.exit(not result.wasSuccessful() or bool(result.skipped))
