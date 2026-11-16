import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
MODULES = [
    'test_design_zone_annotations', 'test_dxf_design_zone_annotations',
    'test_main_design_zone_annotations', 'test_dxf_preview_visibility',
    'test_dxf_preview_elevation_filter', 'test_dxf_review_layout',
    'test_dxf_review_design_zones', 'test_main_preview_popout',
    'test_cad_view_interaction', 'test_support_design_settings',
    'test_application_domain_boundaries', 'test_dxf_module_boundaries',
    'test_presentation_module_boundaries', 'test_dxf_preview_elevation_gui',
    'test_support_design_settings_gui', 'test_member_design_preview_gui',
]
with (ROOT / 'tmp/zone-annotations-regression.log').open('w', encoding='utf-8') as log:
    suite = unittest.defaultTestLoader.loadTestsFromNames(MODULES)
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
summary = dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
               skipped=result.skipped, successful=result.wasSuccessful())
(ROOT / 'tmp/zone-annotations-regression.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False))
sys.exit(0 if result.wasSuccessful() else 1)
