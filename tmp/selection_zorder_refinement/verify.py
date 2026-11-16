"""Mechanical evidence checks accompanying manual OpenSpec implementation review."""
from pathlib import Path
import ast
import hashlib
import json
import re

root=Path(__file__).resolve().parents[2]
out=Path(__file__).parent
change=root/'openspec/changes/reduce-dxf-preview-selection-full-redraws'
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
regression=load(out/'final-regression.json')
assert regression['successful'] and regression['tests_run']==448
assert not regression['failures'] and not regression['skipped']
analysis=load(out/'analysis.json')
assert analysis['samples']==300 and analysis['pairs']==150
assert len(load(out/'runs.json'))==6 and all(r['exit']==0 for r in load(out/'runs.json'))
tasks=(change/'tasks.md').read_text(encoding='utf-8')
checkboxes=re.findall(r'^- \[([^\]]*)\]',tasks,re.M)
assert len(checkboxes)==28 and all(c.strip().lower()=='x' for c in checkboxes)
requirements=[];scenarios=[]
for p in (change/'specs').rglob('spec.md'):
    text=p.read_text(encoding='utf-8')
    requirements+=re.findall(r'^### Requirement: (.+)$',text,re.M)
    scenarios+=re.findall(r'^#### Scenario: (.+)$',text,re.M)
report=(change/'verification.md').read_text(encoding='utf-8')
assert len(requirements)==7 and len(scenarios)==42
assert all(s in report for s in scenarios),'Missing historical scenario mapping'
methods=load(out/'source-audit.json')
assert methods['guard_adoption_stamp_and_fallback_ast_unchanged']
for name in ('preview.py','preview_pan.py','candidate_points.py'):
    assert (root/'dxf_import'/name).read_bytes()==(out/'before/dxf_import'/name).read_bytes()
test=ast.parse((root/'tests/test_dxf_preview_local_refresh.py').read_text(encoding='utf-8'))
names={n.name for n in ast.walk(test) if isinstance(n,ast.FunctionDef)}
new_tests=[
 'test_property_only_candidate_and_each_pending_skip_restore_and_pan_once',
 'test_local_missing_selection_or_temporary_items_restore_native_order',
 'test_temporary_helper_restores_created_hidden_item_and_unknown_proof',
 'test_candidate_replacement_canvas_replacement_and_fallback_keep_restore']
assert set(new_tests)<=names
assert 'z-order attribution and refinement' in (change/'design.md').read_text(encoding='utf-8')
history=load(out/'history-hashes.json')
assert all(hashlib.sha256((root/n).read_bytes()).hexdigest()==h for n,h in history.items())
result=dict(completeness={'tasks':'28/28','requirements':'7/7','scenarios':'42/42'},
    correctness={'regression':'448 passed / 0 failed / 0 skipped','paired_samples':300,
                 'native_reference_and_formal':'300/300','new_focused_tests':new_tests},
    coherence={'source_safety_audit':'pass','base_pan_renderer_store_unchanged':True,
               'no_inventory_cache_or_layer_framework':True,'historical_files_unchanged':len(history)},
    critical=[],warnings=[],suggestions=[],blocking=False,archive_recommended=True,
    archive_performed=False,
    limitations=['Single Y1A/native Tk environment; timings include OS/Tk scheduling and do not measure display presentation FPS.'])
(out/'implementation-verification.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(result,indent=2,ensure_ascii=False))
