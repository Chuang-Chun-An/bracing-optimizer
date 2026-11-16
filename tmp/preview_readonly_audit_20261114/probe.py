"""One-off read-only audit. Runtime controls are isolated from product files."""
from pathlib import Path
import sys, time, json, hashlib, statistics, logging
from types import SimpleNamespace as Event
from contextlib import ExitStack
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
sys.path[:0] = [str(ROOT), str(ROOT/'tools')]
import tkinter as tk
from dxf_import.dialog import DXFImportDialog as Dialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow as Workflow
from dxf_import.preview import RenderDirty
from dxf_preview_pan_measurements import SetupMeasurements

logging.getLogger('ezdxf').setLevel(logging.ERROR)
source = next((ROOT/'assets/sample_dxf').glob('Y1A*.dxf'))
paths = [p for folder in ('dxf_import','tests') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p)]
paths += [ROOT/'README.md', ROOT/'bracing_optimizer/presentation/cad_view_interaction.py']
def hashes(): return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
before = hashes()
report = {'source': str(source), 'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(), 'samples':[], 'traces':[], 'errors':[]}
root=tk.Tk(); root.withdraw()
root.report_callback_exception=lambda *args: report['errors'].append(str(args))
def drain():
    root.update()
    limit=time.perf_counter()+10
    while d is not None and d.render_scheduler.pending:
        if time.perf_counter()>limit: raise RuntimeError('scheduler did not settle')
        time.sleep(.001); root.update()
def clock(fn):
    start=time.perf_counter(); value=fn(); return (time.perf_counter()-start)*1000, value
d=None
def save():
    report['files_unchanged'] = before == hashes()
    (OUT/'raw.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
def operation(name, action):
    full=d.performance_diagnostics.full_scene_rebuilds
    h,_=clock(action); wait=time.perf_counter(); t,_=clock(drain)
    row={'name':name,'handler_ms':h,'drain_ms':t,'total_ms':h+t,'full':d.performance_diagnostics.full_scene_rebuilds-full,
         'items':len(d.canvas.find_all()),'diagnostics':d.performance_diagnostics.snapshot()}
    report['samples'].append(row); return row
def reset():
    d._interrupt_preview_pan(); d.preview_view_bounds=baseline; d.preview_fit_all=False
    d._draw_preview(); drain()
try:
    read_ms,importer=clock(lambda:DXFImporter(source).read())
    workflow=Workflow(importer,source,support_design_enabled=True,support_design_version=2)
    roles={layer:Dialog.USE_TO_ROLE[Y1A_LAYER_MAPPING[layer]] if layer in Y1A_LAYER_MAPPING else 'ignore' for layer in importer.layer_names}
    rec_ms,_=clock(lambda:workflow.recognize(roles))
    report['read_ms']=read_ms; report['recognize_ms']=rec_ms
    print('source prepared',read_ms,rec_ms,flush=True)
    with patch.object(Dialog,'_ui_state_path',return_value=OUT/'probe.ui.json'):
        trace=SetupMeasurements()
        with ExitStack() as stack:
            trace.install(stack,Dialog,DXFImporter,Workflow)
            for name in ('_draw_source_geometry_layer','_draw_source_text_layer','_draw_engineering_members','_rebuild_error_source_hit_index','_finish_preview_pan_preparation'):
                stack.enter_context(patch.object(Dialog,name,trace.wrap(name,getattr(Dialog,name))))
            start=time.perf_counter()
            d=Dialog(root,source,initial_state=workflow.serialize_review_state(),initial_world_result=workflow.world_result,
                     resume_review=True,support_design_enabled=True,support_design_version=2)
            report['dialog_construct_ms']=(time.perf_counter()-start)*1000
            open_ms,_=clock(d._open_preview_window); ready_drain,_=clock(drain)
            report['first_open']={'open_ms':open_ms,'drain_ms':ready_drain,'cached_dialog_to_ready_ms':(time.perf_counter()-start)*1000}
            report['setup_trace']=trace.rows
        d.preview_window.geometry('1100x800+80+80'); drain()
        for _ in range(5):
            dx,dy=1000-d.canvas.winfo_width(),600-d.canvas.winfo_height()
            if not dx and not dy: break
            d.preview_window.geometry(f'{d.preview_window.winfo_width()+dx}x{d.preview_window.winfo_height()+dy}+80+80'); drain()
        baseline=(311265.31840565265,454552.80769001367,-750259.3858663574,-670373.4405131295)
        report['environment']={'python':sys.version,'tk':root.tk.call('info','patchlevel'),'scaling':root.tk.call('tk','scaling'),
          'canvas':[d.canvas.winfo_width(),d.canvas.winfo_height()],'bounds':baseline,'roles':d._role_visibility_snapshot(),
          'geometry':len(d.result.source_geometry),'texts':len(d.result.source_texts),'members':len(d._all_members()),
          'elevation':str(d.preview_elevation_filter),'source':d.show_source_var.get(),'occlusion':'not measured'}
        formal=json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
        reset()
        report['initial_hits']=[len(d.canvas_member_hit_lines),len(d.canvas_candidate_hit_points),len(d.canvas_error_source_hit_lines)]
        members=[m for m in d._all_members() if d.candidate_point_store.component_points(m.id)]
        print('ready',report['environment'],flush=True)
        # Uninstrumented timings. Each action returns only after its Tk work settles.
        for repeat in range(3):
            reset()
            for i in range(6): operation('hover_same',lambda i=i:d._on_canvas_motion(Event(x=990-i,y=590)))
            operation('wheel_one',lambda:d._on_canvas_mousewheel(Event(x=500,y=300,delta=120)))
            operation('wheel_burst6',lambda:[d._on_canvas_mousewheel(Event(x=500,y=300,delta=120)) for _ in range(6)])
            operation('fit',d._zoom_extents)
            for value in (False,True):
                operation('outline',lambda value=value:(d.show_source_var.set(value),d._update_source_layer_visibility()))
            for value in (False,True):
                operation('role',lambda value=value:(d.role_visibility_vars['strut'].set(value),d._on_preview_visibility_changed()))
            opts=d._preview_elevation_projection().options(d.preview_elevation_filter)
            if len(opts)>1:
                operation('elevation',lambda:d._set_preview_elevation_filter(opts[-1]))
                operation('elevation',lambda:d._set_preview_elevation_filter(opts[0]))
            reset()
            for m in members[:2]:
                operation('member_select',lambda m=m:d._select_member(m.id,refit=False,clear_problem=True,source='canvas'))
            points=d.candidate_point_store.component_points(d.selected_member_id)
            for point in points[:2]: operation('candidate_select',lambda point=point:d._select_candidate_point(point.id,source='canvas'))
            operation('tool_begin',lambda:d._begin_candidate_pick('pick_start'))
            operation('tool_cancel',d._cancel_active_pick)
            operation('list_locate',d._locate_selected_member)
            reset()
            operation('press',lambda:d._start_canvas_pan(Event(x=500,y=300)))
            operation('pan_first',lambda:d._drag_canvas_pan(Event(x=501,y=301)))
            for i in range(2,8): operation('pan_sustained',lambda i=i:d._drag_canvas_pan(Event(x=500+i,y=300+i)))
            operation('release',lambda:d._end_canvas_pan(Event(x=507,y=307)))
            operation('release_duplicate',d._end_canvas_pan)
            oldgeo=d.preview_window.geometry()
            operation('resize',lambda:d.preview_window.geometry(f'{d.preview_window.winfo_width()+5}x{d.preview_window.winfo_height()+5}+80+80'))
            operation('resize_return',lambda:d.preview_window.geometry(oldgeo))
            operation('hide',d._hide_preview_window)
            operation('reopen',d._open_preview_window)
            print('round',repeat+1,'done',flush=True); save()
        # Isolated cursor controls: same product handler and view; only configure intercepted.
        reset()
        for mode in ('product','skip','parent','parent','skip','product'):
            # Restore inherited cursor before each block.
            d.canvas.configure(cursor=''); d._preview_canvas_frame.configure(cursor='crosshair'); drain()
            original=d.canvas.configure
            def configure(*args,**kwargs):
                if 'cursor' in kwargs and len(kwargs)==1 and not args:
                    if mode=='skip': return None
                    if mode=='parent': return d._preview_canvas_frame.configure(**kwargs)
                return original(*args,**kwargs)
            with patch.object(d.canvas,'configure',configure):
                for i in range(6): operation('cursor_control_'+mode,lambda i=i:d._on_canvas_motion(Event(x=990-i,y=590)))
            d._on_canvas_leave(); drain()
        # Count/timeline diagnostic pass; do not mix its timings with product samples.
        reset()
        with ExitStack() as stack:
            trace=SetupMeasurements()
            for name in ('_flush_render_updates','_rebuild_preview_scene','_rebuild_engineering_member_layer','_rebuild_candidate_overlay',
                         '_update_preview_selection_overlay','_update_source_layer_visibility','_rebuild_error_source_hit_index',
                         '_update_selected_member_panel','_rebuild_candidate_tree','_zone_annotation_world_blocks'):
                stack.enter_context(patch.object(d,name,trace.wrap(name,getattr(d,name))))
            counts={}
            for name in ('create_line','create_text','create_rectangle','create_oval','delete','itemconfigure','configure'):
                fn=getattr(d.canvas,name)
                def wrap(*args,_name=name,_fn=fn,**kwargs):
                    counts[_name]=counts.get(_name,0)+1
                    return _fn(*args,**kwargs)
                stack.enter_context(patch.object(d.canvas,name,wrap))
            def diag(name,action):
                trace.rows.clear(); counts.clear()
                operation('diagnostic_'+name,action)
                report['traces'].append({'name':name,'counts':dict(counts),'calls':list(trace.rows)})
            diag('member',lambda:d._select_member(members[0].id,refit=False,clear_problem=True,source='canvas'))
            points=d.candidate_point_store.component_points(d.selected_member_id)
            diag('candidate',lambda:d._select_candidate_point(points[-1].id,source='canvas'))
            diag('role',lambda:(d.role_visibility_vars['strut'].set(False),d._on_preview_visibility_changed()))
            diag('role_return',lambda:(d.role_visibility_vars['strut'].set(True),d._on_preview_visibility_changed()))
            diag('wheel_burst',lambda:[d._on_canvas_mousewheel(Event(x=500,y=300,delta=120)) for _ in range(6)])
            diag('tool_begin',lambda:d._begin_candidate_pick('pick_start'))
            diag('tool_cancel',d._cancel_active_pick)
            diag('release',lambda:(d._start_canvas_pan(Event(x=500,y=300)),d._drag_canvas_pan(Event(x=505,y=305)),d._end_canvas_pan(Event(x=505,y=305))))
            diag('release_role',lambda:(d._start_canvas_pan(Event(x=500,y=300)),d._drag_canvas_pan(Event(x=505,y=305)),d._end_canvas_pan(Event(x=505,y=305)),d._on_preview_visibility_changed()))
            host=d._preview_canvas_frame.master
            diag('canvas_replace',lambda:d._create_preview_canvas(host))
        report['formal_state_equal']=formal==json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
        report['cursor_after_hover']={'canvas':d.canvas.cget('cursor'),'parent':d._preview_canvas_frame.cget('cursor')}
        save()
finally:
    if d is not None:
        try:d.window.destroy(); root.update()
        except tk.TclError:pass
    root.destroy(); save()
print('DONE',report['files_unchanged'],report.get('formal_state_equal'),report['errors'],flush=True)
