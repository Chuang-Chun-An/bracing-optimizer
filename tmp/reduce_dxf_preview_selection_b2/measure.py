"""Focused before/after probe using the read-only audit's Y1A viewport."""
from pathlib import Path
import hashlib
import json
import logging
import statistics
import sys
import time
from types import SimpleNamespace as Event
from unittest.mock import patch
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import tkinter as tk
phase = sys.argv[1]
if phase.startswith('before-final'):
    import importlib.util
    import dxf_import
    for name in ('candidate_points','preview_pan','preview','dialog'):
        spec=importlib.util.spec_from_file_location('dxf_import.'+name,Path(__file__).parent/'before/dxf_import'/f'{name}.py')
        module=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=module
        spec.loader.exec_module(module)
        setattr(dxf_import,name,module)
        if name=='preview':importlib.reload(sys.modules['dxf_import.controllers'])
    for name in ('dxf_import.importer','dxf_import.review_workflow'):
        if name in sys.modules:importlib.reload(sys.modules[name])
from dxf_import.dialog import DXFImportDialog as Dialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.preview import RenderDirty
from tools.dxf_preview_pan_prepared_probe import NormalReference

OUT = Path(__file__).parent
phase = sys.argv[1]
source = next((ROOT / 'assets/sample_dxf').glob('Y1A*.dxf'))
logging.getLogger('ezdxf').setLevel(logging.ERROR)
report = {'phase': phase, 'samples': [], 'errors': [], 'validation': []}
report['implementation_sha256'] = {name: hashlib.sha256(((OUT/'before'/name) if phase.startswith('before-final') else (ROOT/name)).read_bytes()).hexdigest() for name in ('dxf_import/dialog.py','dxf_import/preview.py','dxf_import/preview_pan.py','dxf_import/candidate_points.py')}
root = tk.Tk()
root.withdraw()
root.report_callback_exception = lambda *args: report['errors'].append(str(args))
d = None

def drain():
    root.update()
    deadline = time.perf_counter() + 20
    while d.render_scheduler.pending:
        if time.perf_counter() > deadline:
            raise RuntimeError('render did not settle')
        time.sleep(.001)
        root.update()

def operation(name, fn):
    counts = {'canvas_cursor': 0, 'parent_cursor': 0, 'detail': 0, 'candidate_rebuild': 0, 'error_hits': 0, 'member_hits': 0, 'create': {}, 'delete': {}}
    def wrapped(key, original):
        def call(*args, **kwargs):
            if key in ('detail','candidate_rebuild','error_hits','member_hits') or 'cursor' in kwargs:
                counts[key] += 1
            return original(*args, **kwargs)
        return call
    formal_before = json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
    before_bounds=d.preview_view_bounds
    before = d.performance_diagnostics.full_scene_rebuilds
    with ExitStack() as stack:
        for key, owner, method in [('canvas_cursor', d.canvas, 'configure'),
                                   ('parent_cursor', d._preview_canvas_frame, 'configure'),
                                   ('detail', d, '_update_selected_member_panel'), ('candidate_rebuild',d,'_rebuild_candidate_overlay'), ('error_hits',d,'_rebuild_error_source_hit_index'), ('member_hits',d,'_draw_engineering_members')]:
            stack.enter_context(patch.object(owner, method, wrapped(key, getattr(owner, method))))
        for kind in ('line','oval','text','rectangle'):
            original = getattr(d.canvas, 'create_'+kind)
            def create(*args, _original=original, **kw):
                layer=kw.get('tags',('unknown',))[0]
                counts['create'][layer]=counts['create'].get(layer,0)+1
                return _original(*args,**kw)
            stack.enter_context(patch.object(d.canvas,'create_'+kind,create))
        original_delete=d.canvas.delete
        def delete(*tags):
            for item in set(i for tag in tags for i in d.canvas.find_withtag(tag)):
                layer=d.canvas.gettags(item)[0]
                counts['delete'][layer]=counts['delete'].get(layer,0)+1
            return original_delete(*tags)
        stack.enter_context(patch.object(d.canvas,'delete',delete))
        selection_before=d.performance_diagnostics.selection_overlay_updates
        start = time.perf_counter()
        fn()
        handler = time.perf_counter()
        drain()
        end = time.perf_counter()
    report['samples'].append(dict(name=name, handler_ms=(handler-start)*1000,
        drain_ms=(end-handler)*1000, total_ms=(end-start)*1000, **counts,
        full=d.performance_diagnostics.full_scene_rebuilds-before,
        bounds_before=before_bounds,bounds_after=d.preview_view_bounds, coverage_type=type(d._pan_coverage).__name__,pan_updates=d.performance_diagnostics.pan_updates, live_N=len(d.canvas.find_all()), resource=getattr(d,'_preview_local_resource',None), local_fallback=getattr(d,'_preview_local_fallback',''), pan_fallback=d.performance_diagnostics.pan_fallback_reason, selection_updates=d.performance_diagnostics.selection_overlay_updates-selection_before, detail_text=d.preview_selected_member_var.get(),
        engineering_text=d.engineering_data_text.get('1.0', 'end') if hasattr(d, 'engineering_data_text') else '',
        canvas_cursor_value=d.canvas.cget('cursor'), parent_cursor_value=d._preview_canvas_frame.cget('cursor')))
    formal_after=json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
    if name!='formal_mutation':
        assert formal_before==formal_after, name
    override=d.__dict__.pop('_update_preview_selection_overlay',None)
    try:reference.compare()
    finally:
        if override is not None:d.__dict__['_update_preview_selection_overlay']=override
    report['validation'].append(dict(name=name,normal_scene_hits=True,formal_unchanged=formal_before==formal_after))
    print(phase,len(report['samples']),name,flush=True)


try:
    importer = DXFImporter(source).read()
    workflow = DXFReviewWorkflow(importer, source, support_design_enabled=True, support_design_version=2)
    roles = {layer: Dialog.USE_TO_ROLE[Y1A_LAYER_MAPPING[layer]] if layer in Y1A_LAYER_MAPPING else 'ignore'
             for layer in importer.layer_names}
    workflow.recognize(roles)
    with patch.object(Dialog, '_ui_state_path', return_value=OUT/'isolated.ui.json'):
        d = Dialog(root, source, initial_state=workflow.serialize_review_state(),
                   initial_world_result=workflow.world_result, resume_review=True,
                   support_design_enabled=True, support_design_version=2)
        d._open_preview_window()
        drain()
        d.preview_window.geometry('1100x800+80+80')
        drain()
        for _ in range(5):
            dx, dy = 1000-d.canvas.winfo_width(), 600-d.canvas.winfo_height()
            if not dx and not dy:
                break
            d.preview_window.geometry(f'{d.preview_window.winfo_width()+dx}x{d.preview_window.winfo_height()+dy}+80+80')
            drain()
        bounds = (311265.31840565265,454552.80769001367,-750259.3858663574,-670373.4405131295)
        def reset():
            d.preview_view_bounds = bounds
            d.preview_fit_all = False
            d._draw_preview()
            drain()
        reset()
        report['environment'] = dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            canvas=[d.canvas.winfo_width(),d.canvas.winfo_height()], bounds=bounds,
            python=sys.version, tk=root.tk.call('info','patchlevel'), scaling=root.tk.call('tk','scaling'),
            roles=d._role_visibility_snapshot(), elevation=str(d.preview_elevation_filter),
            source=d.show_source_var.get(), members=len(d._all_members()),
            geometry=len(d.result.source_geometry), texts=len(d.result.source_texts))
        reference=NormalReference(d,root)
        formal = json.dumps(d.review_workflow.serialize_review_state(), sort_keys=True)
        members = [m for m in d._all_members() if len(d.candidate_point_store.component_points(m.id))>=3][:3]
        assert len(members)==3
        report['member_ids']=[m.id for m in members]
        for repeat in range(3):
            if phase.startswith('after-verified'):
                d._select_member(members[-1].id,refit=False,clear_problem=True,source='canvas');drain()
            reset()
            for member in members:
                operation('member',lambda member=member:d._select_member(member.id,refit=False,clear_problem=True,source='canvas'))
            points=d.candidate_point_store.component_points(members[-1].id)[:3]
            for point in points:
                operation('candidate',lambda point=point:d.selection_controller.select_candidate_point(point.id,'canvas'))
            operation('pending_swap',d.selection_controller.swap_pending_points)
            operation('pending_restore',d.selection_controller.restore_recommended_points)
            operation('pending_cancel',d.selection_controller.cancel_pending)
            for category,select in [('member',lambda:d._select_member(members[0].id,refit=False,clear_problem=True,source='canvas')),
                                    ('candidate',lambda:d.selection_controller.select_candidate_point(d.candidate_point_store.component_points(d.selected_member_id)[0].id,'canvas')),
                                    ('pending',d.selection_controller.swap_pending_points)]:
                reset()
                operation(category+'_before_pan',select)
                operation(category+'_press',lambda:d._start_canvas_pan(Event(x=200,y=200)))
                for i in range(1,4):
                    operation(category+'_motion',lambda i=i:d._drag_canvas_pan(Event(x=200+i*2,y=200+i)))
                operation(category+'_release',lambda:d._end_canvas_pan(Event(x=206,y=203)))
            reset()
            operation('list_refit',lambda:d._select_member(members[1].id,refit=True,clear_problem=True,source='component_tree'))
            operation('pick_begin',d.selection_controller.begin_pick_start)
            operation('pick_cancel',d.selection_controller.cancel_pick)
            operation('zoom',lambda:d._on_canvas_mousewheel(Event(x=300,y=250,delta=120)))
            operation('formal_refresh',lambda:d._refresh_result_views())
            operation('formal_mutation',lambda:(d.review_workflow.set_coordinate_origin((float(repeat+1),float(repeat+1))),d._refresh_result_views()))
            # Coverage must be tested on a genuinely incomplete preparation.
            x0,x1,y0,y1=bounds
            cx,cy=(x0+x1)/2,(y0+y1)/2
            d.preview_view_bounds=(cx-(x1-x0)/32,cx+(x1-x0)/32,cy-(y1-y0)/32,cy+(y1-y0)/32)
            d._draw_preview();drain()
            coverage=d._pan_coverage
            fact=next(f for f in coverage.facts if not f.visible)
            tx,ty=(fact.bounds[0]+fact.bounds[1])/2,(fact.bounds[2]+fact.bounds[3])/2
            view=d.preview_view_bounds;ox,oy=(view[0]+view[1])/2,(view[2]+view[3])/2
            fallback_event=Event(x=200+(ox-tx)*d.preview_viewport.scale,y=200+(ty-oy)*d.preview_viewport.scale)
            operation('coverage_press',lambda:d._start_canvas_pan(Event(x=200,y=200)))
            operation('coverage_fallback',lambda:d._drag_canvas_pan(fallback_event))
            operation('coverage_release',lambda:d._end_canvas_pan())
            reset()
            operation('guard_press',lambda:d._start_canvas_pan(Event(x=200,y=200)))
            saved_guard=d._pan_guard
            d._pan_guard=('injected mismatch',)
            operation('guard_fallback',lambda:d._drag_canvas_pan(Event(x=203,y=201)))
            operation('guard_release',lambda:d._end_canvas_pan())
            for reason in ('budget','ratio','registration','partial'):
                if phase.startswith('before-final') and reason=='partial':continue
                reset()
                if reason=='budget': d._pan_coverage.max_items=1
                elif reason=='ratio': d._pan_coverage.max_ratio=.1
                elif reason=='registration': d.canvas.create_line(0,0,1,1,tags=('temporary_overlay',))
                if reason=='partial':
                    original=d._update_preview_selection_overlay
                    calls=[]
                    def fail_once(*args,**kwargs):
                        result=original(*args,**kwargs);calls.append(1)
                        if len(calls)==1:raise RuntimeError('injected partial overlay')
                        return result
                    with patch.object(d,'_update_preview_selection_overlay',fail_once):
                        operation('fallback_'+reason,lambda:d._select_member(members[2].id if d.selected_member_id!=members[2].id else members[0].id,refit=False,clear_problem=True,source='canvas'))
                else:
                    operation('fallback_'+reason,lambda:d._select_member(members[2].id if d.selected_member_id!=members[2].id else members[0].id,refit=False,clear_problem=True,source='canvas'))
            print(phase,'round',repeat+1,flush=True)
        report['formal_ui_invariant'] = all(v['formal_unchanged'] for v in report['validation'] if v['name']!='formal_mutation')
        report['summary'] = {}
        for name in sorted({r['name'] for r in report['samples']}):
            rows = [r for r in report['samples'] if r['name']==name]
            report['summary'][name] = {key: statistics.median(r[key] for r in rows)
                for key in ('handler_ms','drain_ms','total_ms','detail','full','live_N','candidate_rebuild','error_hits','member_hits')}
        print(json.dumps(report['summary'], indent=2), flush=True)
finally:
    if d is not None:
        if 'reference' in globals():reference.close()
        d.window.destroy()
        root.update()
    root.destroy()
    (OUT/f'{phase}.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
