import json
from pathlib import Path

root = Path('tmp/enforce_same_elevation_connections')
path = root / 'verification.json'
report = json.loads(path.read_text(encoding='utf-8'))
report['full_regression_first_run'] = {
    'tests': 2371, 'passed': 2248, 'failures': 24, 'errors': 77, 'skipped': 22,
    'seconds': 1217.006, 'log': str(root / 'full-regression-1.log'),
    'status': 'Not green. Missing elevation/full-project-validation fixture inputs corrected subsequently; affected reruns recorded separately.'
}
report['late_regressions'] = [
    {'tests': 372, 'skipped': 1, 'failures': 0, 'errors': 0, 'log': str(root/'gate-fixture-repairs-final.log')},
    {'tests': 27, 'failures': 0, 'errors': 0, 'log': str(root/'c25-cache-repair-2.log')},
    {'tests': 22, 'failures': 0, 'errors': 0, 'log': str(root/'bound-owner-exclusion-2.log')},
    {'tests': 11, 'failures': 0, 'errors': 0, 'log': str(root/'brace-revalidation-repair.log')},
    {'tests':225, 'skipped':13, 'failures':0, 'errors':0, 'seconds':129.634, 'log':str(root/'boundary-integration-final.log')},
    {'tests':58, 'failures':0, 'errors':0, 'seconds':3.698, 'log':str(root/'source-owner-regression-final.log')},
    {'tests':87, 'failures':0, 'errors':0, 'seconds':39.869, 'log':str(root/'corner-preview-parity-final-2.log')},
    {'tests':2, 'failures':0, 'errors':0, 'seconds':344.885, 'log':str(root/'y29-source-replay-final.log')},
    {'tests':3, 'failures':0, 'errors':0, 'seconds':485.624, 'log':str(root/'y05-source-replay-6.log')},
    {'tests':25, 'failures':0, 'errors':0, 'seconds':35.927, 'log':str(root/'hatch-c25-final.log')},
    {'tests':57, 'failures':0, 'errors':0, 'seconds':5.330, 'log':str(root/'recovery-source-focused-3.log')},
    {'tests': 17, 'failures': 0, 'errors': 0, 'seconds':236.575, 'log': str(root/'zoning-shim-repair.log')},
]
if 'design_issue' in report:
    report['approved_source_binding_issue'] = report.pop('design_issue')
report.pop('pending_recovery_decision',None)
report['recovery_decision'] = {
    'status': 'A approved by user on 2026-10-19; artifacts and implementation updated; focused tests passed',
    'observed': 'Adding an unused DXF layer changes fingerprint. Missing re-confirmed elevations withdraw the formal Waler contact line, so the unchanged raw source no longer matches the old world line within 1 mm.',
    'options': ['Match with traceable original source geometry while keeping elevation and relationship effects pending review', 'Keep formal-contact-line matching and reject recovery when it cannot match'],
    'test': 'tests.test_dxf_waler_level_groups.WalerLevelGroupTests.test_changed_fingerprint_recovery_preserves_second_group_in_isolated_stage'
}
report['strict_validation'] = {'command':'openspec validate enforce-same-elevation-connections --strict','result':'passed; latest after late regression repairs'}
report['apply_status'] = 'final full-suite regression running: A implemented; 39/41; tasks 9.2 and 9.4 remain incomplete; no archive or spec sync'
report['remaining_regression_issues'] = [
    'Pre-existing mappingproxy deepcopy baseline error; unrelated implementation preserved',
    'Final full-suite rerun running; see full-regression-final.log and completion JSON when available'
]
path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
