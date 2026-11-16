"""Run the affected DXF view/workflow and boundary suites with durable results."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
sys.path[:0] = [str(ROOT/'tests'), str(ROOT)]
modules = [
    'test_dxf_preview_interaction_refresh',
    'test_dxf_preview_pan', 'test_dxf_preview_pan_gui',
    'test_dxf_preview_pan_prepared', 'test_dxf_preview_pan_invariants',
    'test_dxf_preview_visibility', 'test_dxf_preview_elevation_filter',
    'test_dxf_preview_elevation_gui',
    'test_dxf_review_layout', 'test_dxf_review_items',
    'test_dxf_review_application', 'test_dxf_review_workflow',
    'test_dxf_elevation_review_refresh',
    'test_dxf_source_exclusion', 'test_double_support',
    'test_dxf_waler_split_gui', 'test_design_conversion_gui',
    'test_member_design_settings_gui', 'test_support_design_entry_gui',
    'test_support_design_settings_gui',
    'test_dxf_module_boundaries', 'test_application_domain_boundaries',
    'test_presentation_module_boundaries',
]
if len(sys.argv)>1:
    modules = sys.argv[1:]
report = {'modules': [], 'tests':0, 'failures':0, 'errors':0, 'skipped':0}
with (OUT/'regression.log').open('w',encoding='utf-8') as log:
    for module in modules:
        suite = unittest.defaultTestLoader.loadTestsFromName(module)
        result = unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
        row = dict(module=module, tests=result.testsRun, failures=len(result.failures),
                   errors=len(result.errors),skipped=len(result.skipped))
        report['modules'].append(row)
        for key in ('tests','failures','errors','skipped'):
            report[key] += row[key]
        report['issues'] = report.get('issues',[]) + [dict(test=str(test),traceback=trace)
            for test,trace in result.failures+result.errors]
        log.flush()
        print(row,flush=True)
        (OUT/'regression.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print({key:report[key] for key in ('tests','failures','errors','skipped')},flush=True)
sys.exit(bool(report['failures'] or report['errors']))
