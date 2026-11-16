"""Run scoped tests with an actual exit code and UTF-8 logs on PowerShell."""
from pathlib import Path
import sys
import time
import json
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
modules = [
    'tests.test_design_zone_annotations',
    'tests.test_main_design_zone_annotations',
    'tests.test_dxf_design_zone_annotations',
    'tests.test_main_preview_popout',
    'tests.test_dxf_preview_visibility',
    'tests.test_dxf_preview_elevation_filter',
    'tests.test_member_design_preview_gui',
    'tests.test_support_design_roundtrip',
    'tests.test_dxf_review_design_zones',
    'tests.test_application_domain_boundaries',
    'tests.test_dxf_module_boundaries',
    'tests.test_presentation_module_boundaries',
]
out = Path(__file__).resolve().parent
started = time.perf_counter()
suite = unittest.defaultTestLoader.loadTestsFromNames(modules)
with (out / 'regression.log').open('w', encoding='utf-8') as log:
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
summary = dict(modules=modules, tests=result.testsRun, failures=len(result.failures),
               errors=len(result.errors), skipped=[(str(t), why) for t, why in result.skipped],
               seconds=round(time.perf_counter() - started, 3), passed=result.wasSuccessful())
(out / 'regression-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps(summary))
raise SystemExit(not result.wasSuccessful())
