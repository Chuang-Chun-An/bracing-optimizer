import ast
import copy
import hashlib
import json
import sys
import time
import tkinter as tk
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from main import SupportInputApp
from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.application.optimize_single_support import OptimizeSingleSupport
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from bracing_optimizer.application.solver_operation_registry import SolverKind
from bracing_optimizer.application.result_lifecycle import set_origins, assessment_view
from bracing_optimizer.presentation.dialogs.single_support_solver_dialog import SingleSupportSolverDialog
from tests.test_support_shim_fixture_regression import _build_y1a_support_project
base=Path.cwd()
inventory=json.loads((base/'data/inventory.json').read_text(encoding='utf-8'))['inventory']
data=_build_y1a_support_project(inventory)
for row in data.struts: row['Zoning']='DXF'
source=base/'tmp_compare_manual_h1.py'
pattern=next(ast.literal_eval(node.value) for node in ast.parse(source.read_text(encoding='utf-8')).body
             if isinstance(node, ast.Assign) and any(isinstance(n,ast.Name) and n.id=='manual_steel' for n in node.targets))
zone=SupportInputBuilder().build_geometry_zone(data,'DXF')
plans=[]
for cfg in zone.configs:
    pieces=[]
    for piece in pattern[cfg.support_id]:
        if piece=='jack': pieces.extend([('jack',support.JACK_LENGTH),('shim',150)])
        else: pieces.append(('steel',piece))
    plans.append(support.evaluate_single_support(cfg,pieces))
results=ProjectResultModel({'DXF':{'type':'support','result':support.GlobalSolution(plans,0,False),
                                'visible':True,'support_visibility':{p.support_id:True for p in plans}}})
set_origins(results.result_items['DXF'],[p.support_id for p in plans],'manual',scope='DXF')
request=SingleSupportInputBuilder().build(data,results,'S7','DXF')
root=tk.Tk()
root.geometry('1280x900')
app=SupportInputApp(root)
app.project_data=data
app._project_results=results
app.project_dirty=False
app._refresh_tree('struts')
app._refresh_results_tree()
registry=app._ensure_solver_operation_registry()
handle=registry.register_snapshot(SolverKind.SINGLE_SUPPORT)
dialog=SingleSupportSolverDialog(root,request,OptimizeSingleSupport(app.support_candidate_cache),
     app._apply_single_support_result,operation_registry=registry,snapshot_handle=handle,
     adoption_guard=app._ensure_mutation_allowed)
before=copy.deepcopy(results.to_payload([]))
dialog._run_solver()
start=time.monotonic()
while dialog._calculation_running and time.monotonic()-start<180:
    root.update()
    time.sleep(.02)
root.update()
assert not dialog._calculation_running, 'worker timeout'
search=dialog.search_result
assert search is not None, dialog.summary_var.get()
assert len(search.candidates)==5, search.message
assert before==results.to_payload([]) and not app.project_dirty
record={'source':'Y1A geometry from tests/test_support_shim_fixture_regression.py; H1 manual_steel + shim150-after-jack from tmp_compare_manual_h1.py; in-memory reconstructed fixture, not a supplied Project file',
        'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'target':'S7','neighbor_sources':[n.sources for n in request.neighbors],
        'counts':asdict(search.counts),'top5':[{'rank':i+1,'pieces':c.plan.pieces,'score':c.plan.score,'gap':c.plan.gap,
        'checks':[{'side':s.relation,'members':s.member_ids,'minimum':s.distance,'valid':s.valid,
                   'pairs':[asdict(p) for p in s.comparisons]} for s in c.checks]} for i,c in enumerate(search.candidates)],
        'draft_preserved_formal':True}
for i in range(5):
    dialog.candidate_tree.selection_set(str(i))
    dialog._show_candidate()
    root.update()
dialog.candidate_tree.selection_set('0')
dialog._apply()
root.update()
assert app.project_dirty
item=app.result_items['DXF']
assert all(p.pieces==plans[i].pieces for i,p in enumerate(item['result'].plans) if p.support_id!='S7')
assert dict(assessment_view(item).origins)['S7']=='automatic'
assert all(origin=='manual' for identifier,origin in assessment_view(item).origins if identifier!='S7')
full=item['result']
record['after_apply']={'valid':full.valid,'reason':full.reason,'total_score':full.total_score,
 'minimum':full.min_jack_distance,'lifecycle':item['lifecycle'],
 'full_boundaries':full.search_diagnostics['support_common_assessment']['boundary_records'],
 'detail':app._format_result_details('DXF',item) if hasattr(app,'_format_result_details') else app.material_assessment_var.get(),
 'local_report_not_saved':'single_support_reoptimization' not in str(app._project_results.persisted_payload)}
(base/'tmp/add_single_support_reoptimization/y1a_acceptance.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
for identifier in root.tk.call('after','info'): root.after_cancel(identifier)
root.destroy()
print(json.dumps({'top5':len(search.candidates),'counts':record['counts'],'full_valid':full.valid,'minimum':full.min_jack_distance},ensure_ascii=False))
