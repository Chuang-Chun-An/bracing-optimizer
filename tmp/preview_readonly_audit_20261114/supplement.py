"""Additional setup, cursor inheritance, pan phases and paced-event evidence."""
from pathlib import Path
import sys,time,json,hashlib,logging
from types import SimpleNamespace as E
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]; OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT))
import tkinter as tk
from dxf_import.dialog import DXFImportDialog as D
from dxf_import.importer import DXFImporter,Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow as W
logging.getLogger('ezdxf').setLevel(logging.ERROR)
r={'samples':[],'pan':[],'errors':[]}
def measured(fn):
    t=time.perf_counter(); v=fn(); return (time.perf_counter()-t)*1000,v
root=tk.Tk(); root.withdraw(); d=None
root.report_callback_exception=lambda *args:r['errors'].append(str(args))
def drain():
    root.update(); end=time.perf_counter()+10
    while d.render_scheduler.pending:
        if time.perf_counter()>end:raise RuntimeError('pending')
        time.sleep(.001); root.update()
def op(name,fn):
    before=d.performance_diagnostics.full_scene_rebuilds
    h,_=measured(fn); t,_=measured(drain)
    row={'name':name,'handler_ms':h,'drain_ms':t,'total_ms':h+t,'full':d.performance_diagnostics.full_scene_rebuilds-before}
    r['samples'].append(row);return row
source=next((ROOT/'assets/sample_dxf').glob('Y1A*.dxf'))
try:
    r['read_ms'],imp=measured(lambda:DXFImporter(source).read())
    w=W(imp,source,support_design_enabled=True,support_design_version=2)
    roles={layer:D.USE_TO_ROLE[Y1A_LAYER_MAPPING[layer]] if layer in Y1A_LAYER_MAPPING else 'ignore' for layer in imp.layer_names}
    r['recognition_ms'],_=measured(lambda:w.recognize(roles))
    r['serialization_ms'],state=measured(w.serialize_review_state)
    with patch.object(D,'_ui_state_path',return_value=OUT/'supplement.ui.json'):
        r['constructor_ms'],d=measured(lambda:D(root,source,initial_state=state,initial_world_result=w.world_result,resume_review=True,support_design_enabled=True,support_design_version=2))
        r['open_handler_ms'],_=measured(d._open_preview_window)
        r['ready_drain_ms'],_=measured(drain)
        r['ready_total_excluding_read_recognition_serialize_ms']=r['constructor_ms']+r['open_handler_ms']+r['ready_drain_ms']
        print('plain setup',r['ready_total_excluding_read_recognition_serialize_ms'],flush=True)
        d.preview_window.geometry('1100x800+80+80');drain()
        for _ in range(5):
            dx,dy=1000-d.canvas.winfo_width(),600-d.canvas.winfo_height()
            if not dx and not dy:break
            d.preview_window.geometry(f'{d.preview_window.winfo_width()+dx}x{d.preview_window.winfo_height()+dy}+80+80');drain()
        bounds=(311265.31840565265,454552.80769001367,-750259.3858663574,-670373.4405131295)
        r['environment']={'tk':root.tk.call('info','patchlevel'),'scaling':root.tk.call('tk','scaling'),'canvas':[d.canvas.winfo_width(),d.canvas.winfo_height()],
          'bounds':bounds,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'roles':d._role_visibility_snapshot(),'elevation':str(d.preview_elevation_filter)}
        formal=json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
        def reset(zoom=1):
            d._interrupt_preview_pan();cx,cy=(bounds[0]+bounds[1])/2,(bounds[2]+bounds[3])/2
            sx,sy=(bounds[1]-bounds[0])/zoom/2,(bounds[3]-bounds[2])/zoom/2
            d.preview_view_bounds=(cx-sx,cx+sx,cy-sy,cy+sy);d.preview_fit_all=False;d._draw_preview();drain()
        reset()
        d._on_canvas_motion(E(x=990,y=590));drain()
        d._start_canvas_pan(E(x=500,y=300));drain()
        r['hover_then_press_cursor']={'canvas':d.canvas.cget('cursor'),'parent':d._preview_canvas_frame.cget('cursor')}
        d._end_canvas_pan();drain()
        # Timestamp diagnostic only: scheduler wait, Python flush, remaining Tk.
        for name,zoom,positions in [('inside',1,[(2,1),(4,2),(6,3)]),('recenter',4,[(24,8),(48,16),(72,24)]),
                                     ('dense',8,[(80,24),(160,48),(240,72)]),('large_jump',4,[(1200,300),(2400,600),(3600,900)])]:
            reset(zoom);op('press_'+name,lambda:d._start_canvas_pan(E(x=200,y=200)))
            original=d.render_scheduler._render
            phases=[]
            def render(dirty):
                a=time.perf_counter();original(dirty);b=time.perf_counter();phases.append((a,b,int(dirty)))
            with patch.object(d.render_scheduler,'_render',render):
                for x,y in positions:
                    phases.clear();a=time.perf_counter();full=d.performance_diagnostics.full_scene_rebuilds
                    d._drag_canvas_pan(E(x=200+x,y=200+y));h=time.perf_counter();drain();end=time.perf_counter()
                    r['pan'].append({'name':name,'handler_ms':(h-a)*1000,'input_to_drain_ms':(end-a)*1000,
                      'scheduler_wait_from_handler_ms':(phases[0][0]-h)*1000,'flush_ms':(phases[0][1]-phases[0][0])*1000,
                      'after_flush_tk_ms':(end-phases[-1][1])*1000,'full':d.performance_diagnostics.full_scene_rebuilds-full,
                      'fallback':d.performance_diagnostics.pan_fallback_reason})
                op('release_'+name,d._end_canvas_pan)
        # Product timings and isolated suppression of the already-applied second detail update.
        members=[m for m in d._all_members() if d.candidate_point_store.component_points(m.id)][:2]
        for mode in ('product','one_panel','one_panel','product'):
            for m in members:
                reset()
                original=d._update_selected_member_panel
                def panel(*args,**kwargs):
                    if mode=='one_panel' and kwargs.get('rebuild_candidates') is False:return
                    return original(*args,**kwargs)
                with patch.object(d,'_update_selected_member_panel',panel):
                    op('select_control_'+mode,lambda m=m:d._select_member(m.id,refit=False,clear_problem=True,source='canvas'))
        # Same initial viewport and same six zooms; only delivery pacing differs.
        for mode in ('batched','paced','paced','batched'):
            reset()
            def wheels():
                for _ in range(6):
                    d._on_canvas_mousewheel(E(x=500,y=300,delta=120))
                    if mode=='paced':drain()
            op('wheel_'+mode,wheels)
        # Configure-equivalent synthetic size requests: real geometry and Canvas binding.
        geo=d.preview_window.geometry();width,height=d.preview_window.winfo_width(),d.preview_window.winfo_height()
        for mode in ('batched','paced'):
            d.preview_window.geometry(geo);drain();reset()
            def resize():
                for i in range(1,7):
                    d.preview_window.geometry(f'{width+i*2}x{height+i*2}+80+80')
                    if mode=='paced':drain()
            op('resize_'+mode,resize)
        r['formal_state_equal']=formal==json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
finally:
    if d:
        try:d.window.destroy();root.update()
        except tk.TclError:pass
    root.destroy()
    (OUT/'supplement.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
print('DONE',r.get('formal_state_equal'),r['errors'],flush=True)
