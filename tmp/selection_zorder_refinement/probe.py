"""Disposable attribution probe. No product, spec, test, or persistence writes."""
from pathlib import Path
import ast
import copy
import gc
import hashlib
import importlib.util
import json
import logging
import math
import pickle
import statistics
import sys
import textwrap
import time
from contextlib import ExitStack
from dataclasses import asdict
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).parent
OUT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
version, mode, run = sys.argv[1:4]
import tkinter as tk
if version == 'before':
    import dxf_import
    for name in ('candidate_points', 'preview_pan', 'preview', 'dialog'):
        spec = importlib.util.spec_from_file_location('dxf_import.' + name, BASE / 'before/dxf_import' / (name + '.py'))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        setattr(dxf_import, name, mod)
        if name == 'preview':
            importlib.reload(sys.modules['dxf_import.controllers'])
    for name in ('dxf_import.importer', 'dxf_import.review_workflow'):
        if name in sys.modules:
            importlib.reload(sys.modules[name])
from dxf_import.dialog import DXFImportDialog as Dialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.preview import RenderDirty
from tools.dxf_preview_pan_prepared_probe import NormalReference

logging.getLogger('ezdxf').setLevel(logging.ERROR)
clock = time.perf_counter_ns
report = dict(version=version, mode=mode, run=run, samples=[], errors=[], warmup=2,setup_protocol='coalesced_full_v2')
report['routes']={'candidate_canvas':"_select_candidate_point(source='canvas'), not a physical pointer click",
                  'candidate_mouse':'native <Button-1> at unique non-endpoint P07, fixed prior P01',
                  'candidate_tree':'natural <<TreeviewSelect>> from selection_set',
                  'pending':'real dialog command -> SelectionController'}
report['hashes'] = {name: hashlib.sha256(((BASE/'before'/name) if version=='before' else ROOT/name).read_bytes()).hexdigest()
                    for name in ('dxf_import/dialog.py','dxf_import/preview.py','dxf_import/preview_pan.py','dxf_import/candidate_points.py')}
root = tk.Tk()
root.withdraw()
root.report_callback_exception = lambda *args: report['errors'].append(repr(args))
d = None
BOUNDS = (311265.31840565265,454552.80769001367,-750259.3858663574,-670373.4405131295)

def drain():
    root.update()
    deadline = clock() + 20_000_000_000
    while d.render_scheduler.pending:
        if clock() > deadline:
            raise RuntimeError('scheduler timeout')
        time.sleep(.001)
        root.update()

def ui():
    return dict(state=asdict(d.selection_state), rows=[d.candidate_tree.item(i,'values') for i in d.candidate_tree.get_children()],
                detail=d.candidate_detail_var.get(), status=d.candidate_action_status_var.get(),
                tree=list(d.candidate_tree.selection()), bounds=d.preview_view_bounds,
                scale=d.preview_viewport.scale, transform=d.preview_transform,
                displayable=d._preview_canvas_is_displayable(), mapped=d.canvas.winfo_ismapped(),
                generation=getattr(d.candidate_point_store,'_generation',None), pending=d.render_scheduler.pending,
                live_N=len(d.canvas.find_all()),resource=getattr(d,'_preview_local_resource',None),
                coverage=type(getattr(d,'_pan_coverage',None)).__name__)

class Profile:
    def __init__(self):
        self.events=[]; self.stats={}; self.scope_stats={}; self.stack=[]; self.epoch=clock()
    def wrap(self, label, fn, detailed=True):
        def call(*args,**kwargs):
            start=clock(); frame=[label,start,0]; self.stack.append(frame)
            event={'name':label,'enter_ms':(start-self.epoch)/1e6,'depth':len(self.stack)-1}
            if label=='selection_overlay':event['update_associations']=bool(kwargs.get('update_associations',False))
            if label in ('marker','overlay_line') and args:event['key']=args[0]
            if label=='controller._commit':
                event['state_at_commit']={name:getattr(d.selection_state,name) for name in ('selected_candidate_point_id','pending_start_point_id','pending_end_point_id','mode')}
            if detailed:
                self.events.append(event)
            try:
                result=fn(*args,**kwargs)
                if label=='local_kind': event['result']=result
                if label=='dirty_request':event['scheduler_pending_after']=d.render_scheduler.pending
                return result
            finally:
                end=clock(); self.stack.pop(); elapsed=end-start
                if self.stack: self.stack[-1][2]+=elapsed
                stat=self.stats.setdefault(label,dict(count=0,inclusive_ms=0.,exclusive_ms=0.))
                stat['count']+=1; stat['inclusive_ms']+=elapsed/1e6; stat['exclusive_ms']+=(elapsed-frame[2])/1e6
                scope=(self.stack[-1][0] if self.stack else 'event')+' -> '+label
                scoped=self.scope_stats.setdefault(scope,dict(count=0,inclusive_ms=0.))
                scoped['count']+=1; scoped['inclusive_ms']+=elapsed/1e6
                event.update(exit_ms=(end-self.epoch)/1e6,ms=elapsed/1e6)
        return call
    def install(self, stack):
        names={
          '_select_candidate_point':'candidate_handler','_on_candidate_point_selected':'tree_handler',
          '_swap_pending_points':'swap_handler','_restore_recommended_points':'restore_handler','_cancel_candidate_changes':'cancel_handler',
          '_preview_local_kind':'local_kind','_preview_local_base_signature':'base_signature',
          '_qualify_preview_local_base':'qualification','_check_preview_local_registration':'registration',
          '_record_preview_local_stamp':'stamp','_preview_pan_scene_guard':'guard',
          '_current_error_source_hit_index_stamp':'guard_inputs',
          '_flush_preview_render_updates':'render_body','_rebuild_preview_scene':'full_renderer',
          '_rebuild_candidate_overlay':'candidate_layer','_draw_engineering_members':'member_hits',
          '_rebuild_error_source_hit_index':'error_hits','_update_preview_selection_overlay':'selection_overlay',
          '_update_temporary_line_overlay':'temporary_overlay','_restore_preview_layer_order':'z_order',
          '_set_overlay_marker':'marker','_set_overlay_line':'overlay_line',
          '_update_candidate_tree_rows':'rows','_candidate_row_values':'row_value',
          '_update_candidate_detail_panel':'detail','_sync_tree_selections_from_state':'tree_sync',
          '_rebuild_candidate_tree':'tree_rebuild','_candidate_canvas_point':'candidate_projection',
          '_update_preview_candidate_action_state':'actions','_update_preview_bounds':'bounds',
          '_draw_coordinate_axis_layer':'axis','_pending_endpoint_hits':'endpoint_hits',
        }
        for method,label in names.items():
            if hasattr(d,method): stack.enter_context(patch.object(d,method,self.wrap(label,getattr(d,method))))
        stack.enter_context(patch.object(d.render_scheduler,'_before_request',self.wrap('before_request',d.render_scheduler._before_request)))
        stack.enter_context(patch.object(d.render_scheduler,'request',self.wrap('dirty_request',d.render_scheduler.request)))
        # Controller holds a bound request callback; its body calls patched scheduler.
        for name in ('select_candidate_point','swap_pending_points','restore_recommended_points','cancel_pending','_commit'):
            stack.enter_context(patch.object(d.selection_controller,name,self.wrap('controller.'+name,getattr(d.selection_controller,name))))
        for name in ('get','component_points'):
            stack.enter_context(patch.object(d.candidate_point_store,name,self.wrap('store.'+name,getattr(d.candidate_point_store,name),False)))
        for method in ('find_all','find_withtag','gettags','itemcget','itemconfigure','coords','tag_raise','delete',
                       'create_line','create_oval','create_text','create_rectangle'):
            stack.enter_context(patch.object(d.canvas,method,self.wrap('native.'+method,getattr(d.canvas,method),False)))

def guardless_flush():
    """Analysis-only AST copy: omit only post-qualification guard adoption/stamp."""
    node=ast.parse(textwrap.dedent(__import__('inspect').getsource(Dialog._flush_render_updates))).body[0]
    for item in ast.walk(node):
        if isinstance(item,ast.If) and isinstance(item.test,ast.Name) and item.test.id=='local':
            for i,statement in enumerate(item.body):
                if isinstance(statement,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='guard' for t in statement.targets):
                    item.body=item.body[:i]+[ast.Pass()]
                    break
    ast.fix_missing_locations(node)
    env=dict(sys.modules[Dialog.__module__].__dict__)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<tmp guard adoption ablation>','exec'),env)
    return env['_flush_render_updates'].__get__(d,Dialog)

def prepare(kind, index):
    global mouse_xy
    # Every pending trial begins with identical UI and pending endpoints.
    d.selection_controller.cancel_pending()
    target=points[0]
    d._select_candidate_point(target.id,source='canvas')
    if kind in ('restore','cancel'):
        assert d.selection_controller.swap_pending_points()
    if kind in ('candidate_canvas','candidate_tree'):
        prior=points[index % 2]
        d._select_candidate_point(prior.id,source='canvas' if kind=='candidate_canvas' else 'candidate_tree')
    d.preview_view_bounds=BOUNDS; d.preview_fit_all=False
    d.render_scheduler.request(RenderDirty.FULL_SCENE | RenderDirty.CANDIDATE_SELECTION | RenderDirty.TEMP_LINE | RenderDirty.TREE_SELECTION)
    drain()
    assert not d.render_scheduler.pending
    if kind=='candidate_mouse':
        mouse_xy=tuple(round(x) for x in d._candidate_canvas_point(mouse_point))
        assert not d._pending_endpoint_hits(mouse_xy)
        assert d._preview_candidate_hits(mouse_xy,d.canvas_candidate_hit_points)==('P07',)

def fire(kind,index):
    if kind=='candidate_mouse':
        return d.canvas.event_generate('<Button-1>',x=mouse_xy[0],y=mouse_xy[1])
    if kind=='candidate_canvas':
        return d._select_candidate_point(points[1-index%2].id,source='canvas')
    if kind=='candidate_tree':
        d.candidate_tree.selection_set(d.candidate_tree_adapter.iid_by_point_id[points[1-index%2].id])
        # Treeview's natural virtual event, no extra manually duplicated event.
        return
    if kind=='swap': return d._swap_pending_points()
    if kind=='restore': return d._restore_recommended_points()
    return d._cancel_candidate_changes()

def operation(kind,index,ablation='none',warm=False):
    preparation_start=clock()
    prepare(kind,index)
    initial=ui(); serialization_start=clock()
    formal=(json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
            if mode=='low' else formal_baseline)
    serialization_before_ms=(clock()-serialization_start)/1e6
    gc.collect()  # same untimed collection; leave automatic GC enabled
    gc_before=gc.get_stats()
    preparation_end=clock()
    native_before=set(d.canvas.find_all())
    full=d.performance_diagnostics.full_scene_rebuilds
    counts={}
    profile=Profile() if mode=='profile' else None
    flushes=[]; original_flush=d._flush_render_updates
    with ExitStack() as stack:
        def counted(label, fn):
            def call(*args, **kwargs):
                counts[label]=counts.get(label,0)+1
                return fn(*args, **kwargs)
            return call
        for method,label in (('_restore_preview_layer_order','restore'),
                             ('_draw_engineering_members','member_hits'),
                             ('_rebuild_candidate_overlay','candidate_hits'),
                             ('_rebuild_error_source_hit_index','error_hits')):
            stack.enter_context(patch.object(d,method,counted(label,getattr(d,method))))
        for method in ('tag_raise','delete','create_line','create_oval','create_text','create_rectangle'):
            stack.enter_context(patch.object(d.canvas,method,counted(method,getattr(d.canvas,method))))
        if ablation=='resource': stack.enter_context(patch.object(d,'_qualify_preview_local_base',lambda:None))
        if ablation=='registration': stack.enter_context(patch.object(d,'_check_preview_local_registration',lambda:None))
        if ablation=='guard': original_flush=guardless_flush()
        if ablation=='ui':
            for name in ('_update_candidate_tree_rows','_update_candidate_detail_panel','_sync_tree_selections_from_state'):
                stack.enter_context(patch.object(d,name,lambda *a,**kw:None))
        if ablation=='overlay':
            for name in ('_update_preview_selection_overlay','_update_temporary_line_overlay'):
                stack.enter_context(patch.object(d,name,lambda *a,**kw:None))
        if ablation=='zorder':
            stack.enter_context(patch.object(d,'_restore_preview_layer_order',lambda:None))
        if profile: profile.install(stack)
        def flush(dirty):
            a=clock()
            try:
                return profile.wrap('flush',original_flush)(dirty) if profile else original_flush(dirty)
            finally: flushes.append([a,clock(),int(dirty)])
        stack.enter_context(patch.object(d.render_scheduler,'_render',flush))
        start=clock()
        if profile: profile.epoch=start
        fire(kind,index)
        handler=clock()
        drain()
        end=clock()
    after=ui(); gc_after=gc.get_stats()
    changed = initial['state']['selected_candidate_point_id'] != after['state']['selected_candidate_point_id'] if kind.startswith('candidate') else (
        initial['state']['pending_start_point_id'],initial['state']['pending_end_point_id']) != (
        after['state']['pending_start_point_id'],after['state']['pending_end_point_id'])
    assert changed,(kind,initial,after)
    assert initial['bounds']==after['bounds']
    serialization_start=clock()
    if mode=='low':
        assert formal==json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
    serialization_after_ms=(clock()-serialization_start)/1e6
    validation_start=clock(); pre_repair=True; reference_error=''
    try: reference.compare()
    except AssertionError as exc:
        if ablation not in ('overlay','ui'): raise
        pre_repair=False; reference_error=str(exc)
    # UI/overlay ablation is intentionally incomplete; repair OUTSIDE measured interval.
    if ablation in ('ui','overlay'):
        d._update_preview_selection_overlay(update_associations=False)
        d._update_temporary_line_overlay()
        d._sync_tree_selections_from_state()
        d._update_candidate_tree_rows(); d._update_candidate_detail_panel(); drain()
        reference.compare()
    expected_detail=d._candidate_detail_text(d.candidate_point_store.get(d.selected_member_id,d.selection_state.selected_candidate_point_id))
    assert d.candidate_detail_var.get()==expected_detail
    expected_rows=[d._candidate_row_values(d._selected_member(),p) for p in d.candidate_point_store.component_points(d.selected_member_id)]
    actual_rows=[d.candidate_tree.item(i,'values') for i in d.candidate_tree.get_children()]
    assert [[str(v) for v in row] for row in actual_rows]==[[str(v) for v in row] for row in expected_rows]
    if mode!='low':
        # Compare each completed trial (including untimed repairs/reference) to
        # the one unchanged formal baseline; no per-trial mutation can pass.
        serialization_start=clock()
        assert formal_baseline==json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
        serialization_after_ms=(clock()-serialization_start)/1e6
    validation_end=clock()
    row=dict(kind=kind,index=index,ablation=ablation,initial=initial,final=after,counts=counts,
             native_created=sum(counts.get('create_'+t,0) for t in ('line','oval','text','rectangle')),
             native_deleted=len(native_before-set(d.canvas.find_all())),native_ids_preserved=native_before==set(d.canvas.find_all()),
             handler_ms=(handler-start)/1e6,drain_ms=(end-handler)/1e6,total_ms=(end-start)/1e6,
             flush_ms=sum(b-a for a,b,_ in flushes)/1e6,flushes=[dict(start_ms=(a-start)/1e6,end_ms=(b-start)/1e6,dirty=dirty) for a,b,dirty in flushes],
             residual_ms=((end-start)-sum(b-a for a,b,_ in flushes))/1e6,
             full=d.performance_diagnostics.full_scene_rebuilds-full,
             validation_ms=(validation_end-validation_start)/1e6,reference_before_repair=pre_repair,
             preparation_ms=(preparation_end-preparation_start)/1e6,
             serialization_before_ms=serialization_before_ms,serialization_after_ms=serialization_after_ms,
             reference_error=reference_error,reference_final=True,formal_equal=True,changed=changed,
             gc_collections=[b['collections']-a['collections'] for a,b in zip(gc_before,gc_after)])
    if profile: row.update(events=profile.events,stats=profile.stats,scope_stats=profile.scope_stats)
    if not warm:
        report['samples'].append(row)
        if index%5==4:
            print(version,mode,run,kind,ablation,index+1,round(row['total_ms'],1),flush=True)

try:
    source=next((ROOT/'assets/sample_dxf').glob('Y1A*.dxf'))
    print(version,mode,run,'reading DXF',flush=True)
    importer=DXFImporter(source).read()
    seed=ROOT/'tmp/selection_attribution/recognized-input.pickle'
    if seed.exists():
        # Identical recognized input transferred between isolated processes.
        # Setup only: never read inside a timed product operation.
        initial_state,initial_result=pickle.loads(seed.read_bytes())
    else:
        print(version,mode,run,'recognizing',flush=True)
        workflow=DXFReviewWorkflow(importer,source,support_design_enabled=True,support_design_version=2)
        roles={layer:Dialog.USE_TO_ROLE[Y1A_LAYER_MAPPING[layer]] if layer in Y1A_LAYER_MAPPING else 'ignore' for layer in importer.layer_names}
        workflow.recognize(roles)
        initial_state,initial_result=workflow.serialize_review_state(),workflow.world_result
        seed.write_bytes(pickle.dumps((initial_state,initial_result)))
    report['recognized_input_hash']=hashlib.sha256(seed.read_bytes()).hexdigest()
    print(version,mode,run,'creating Dialog',flush=True)
    with patch.object(Dialog,'_ui_state_path',return_value=OUT/('isolated-'+run+'.ui.json')):
        d=Dialog(root,source,initial_state=initial_state,initial_world_result=initial_result,
                 resume_review=True,support_design_enabled=True,support_design_version=2)
        d._open_preview_window(); drain(); d.preview_window.geometry('1100x800+80+80'); drain()
        for _ in range(5):
            dx,dy=1000-d.canvas.winfo_width(),600-d.canvas.winfo_height()
            if not dx and not dy:break
            d.preview_window.geometry(f'{d.preview_window.winfo_width()+dx}x{d.preview_window.winfo_height()+dy}+80+80'); drain()
        members=[m for m in d._all_members() if len(d.candidate_point_store.component_points(m.id))>=3][:3]
        d._select_member(members[-1].id,refit=False,clear_problem=True,source='canvas'); drain()
        points=d.candidate_point_store.component_points(members[-1].id)[:2]
        if mode=='pointer':
            mouse_point=d.candidate_point_store.get(d.selected_member_id,'P07')
            assert mouse_point is not None
        reference=NormalReference(d,root)
        formal_baseline=json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
        report['environment']=dict(canvas=[d.canvas.winfo_width(),d.canvas.winfo_height()],bounds=BOUNDS,python=sys.version,
            tk=root.tk.call('info','patchlevel'),scaling=root.tk.call('tk','scaling'),roles=d._role_visibility_snapshot(),
            source=d.show_source_var.get(),elevation=str(d.preview_elevation_filter),member=d.selected_member_id,
            points=[asdict(p) for p in points],source_hash=hashlib.sha256(source.read_bytes()).hexdigest(),
            gc_enabled=gc.isenabled(),gc_threshold=gc.get_threshold())
        kinds=('candidate_mouse',) if mode=='pointer' else ('candidate_canvas','candidate_tree','swap','restore','cancel')
        print(version,mode,run,'ready',flush=True)
        for kind in kinds:
            for i in range(2): operation(kind,i,warm=True)
            print(version,mode,run,'warm',kind,flush=True)
        count=10 if mode=='refine' else 3
        for kind in kinds:
            for i in range(count if kind.startswith('candidate') else (10 if mode=='refine' else 3)):
                operation(kind,i)
            (OUT/f'{version}-{mode}-{run}.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
            print(version,mode,run,kind,len(report['samples']),flush=True)
        if mode=='ablation':
            names=('resource','registration','guard','ui','overlay','zorder')
            for i in range(3):
                for kind in kinds:
                    operation(kind,i,ablation='none_pre')
                    for ablation in names[i:]+names[:i]:
                        operation(kind,i,ablation=ablation)
                    operation(kind,i,ablation='none_post')
                    (OUT/f'{version}-{mode}-{run}.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
                    print(version,mode,run,'paired ablations',i,kind,len(report['samples']),flush=True)
finally:
    if d is not None:
        if 'reference' in globals():reference.close()
        d.window.destroy();root.update()
    root.destroy()
    (OUT/f'{version}-{mode}-{run}.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
