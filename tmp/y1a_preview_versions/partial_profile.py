import importlib.util
import json
from pathlib import Path
import pstats
import cProfile
import statistics
import time
from types import SimpleNamespace
from unittest.mock import patch


def run(dialog,drain,baseline,output):
    dialog.preview_view_bounds = baseline
    dialog.preview_fit_all = False
    dialog._draw_preview()
    drain()
    spec = importlib.util.spec_from_file_location('phase_helper',Path(__file__).parent/'phase_instrumentation.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    recorder = helper.Recorder()
    names = ['_on_canvas_motion','_rebuild_candidate_tree','_rebuild_candidate_overlay',
        '_update_preview_selection_overlay','_update_selected_member_panel','_update_candidate_detail_panel',
        '_sync_tree_selections_from_state','_sync_candidate_tree_hover','_update_candidate_tree_rows',
        '_update_preview_candidate_action_state','_update_performance_diagnostics_display',
        '_current_error_source_hit_index_stamp','_pending_endpoint_hits','_preview_candidate_hits',
        '_nearest_preview_member','_error_source_hits','_rebuild_error_source_hit_index']
    for name in names:
        original = getattr(dialog,name,None)
        if original is None:
            continue
        def wrapped(*args,_original=original,_name=name,**kwargs):
            with recorder.span('ui.'+_name):
                return _original(*args,**kwargs)
        recorder.replace(dialog,name,wrapped)
    original_render = dialog.render_scheduler._render
    def render(dirty):
        with recorder.span('ui.render_flush'):
            return original_render(dirty)
    recorder.replace(dialog.render_scheduler,'_render',render)
    rows = []
    for operation in ('hover','select_member'):
        for i in range(6):
            dialog._on_canvas_leave()
            drain()
            if operation == 'hover':
                _,start,end = dialog.canvas_member_hit_lines[i % len(dialog.canvas_member_hit_lines)]
                event = SimpleNamespace(x=(start[0]+end[0])/2,y=(start[1]+end[1])/2)
            recorder.begin_frame()
            started = time.perf_counter()
            if operation == 'hover':
                dialog._on_canvas_motion(event)
            else:
                dialog.selection_controller.select_component(dialog.result.struts[i%len(dialog.result.struts)].id,'programmatic')
            drain()
            elapsed = (time.perf_counter()-started)*1000
            entry = recorder.end_frame()
            rows.append(dict(operation=operation,elapsed_ms=elapsed,frame=entry))
            print('partial',operation,i+1,round(elapsed,2),flush=True)
    recorder.restore()
    original_visibility = dialog._update_source_layer_visibility
    experiment_spec = importlib.util.spec_from_file_location('experiment_helper',Path(__file__).parent/'experiments.py')
    experiment = importlib.util.module_from_spec(experiment_spec)
    experiment_spec.loader.exec_module(experiment)
    dialog._experiment_original_visibility = original_visibility
    visibility = {}
    for name, action in (('original',original_visibility),('bulk',lambda: experiment.bulk_visibility(dialog))):
        counts = dict(itemconfigure=0,gettags=0)
        configure,tags = dialog.canvas.itemconfigure,dialog.canvas.gettags
        def count_configure(*args,**kwargs):
            counts['itemconfigure'] += 1
            return configure(*args,**kwargs)
        def count_tags(*args,**kwargs):
            counts['gettags'] += 1
            return tags(*args,**kwargs)
        with patch.object(dialog.canvas,'itemconfigure',count_configure),patch.object(dialog.canvas,'gettags',count_tags):
            action()
        visibility[name] = counts
    for operation in ('hover','select_member'):
        profiler = cProfile.Profile()
        for i in range(2):
            dialog._on_canvas_leave()
            drain()
            profiler.enable()
            if operation == 'hover':
                _,a,b = dialog.canvas_member_hit_lines[i+3]
                dialog._on_canvas_motion(SimpleNamespace(x=(a[0]+b[0])/2,y=(a[1]+b[1])/2))
            else:
                dialog.selection_controller.select_component(dialog.result.struts[i+8].id,'programmatic')
            drain()
            profiler.disable()
        path = output.with_name(operation+'.pstats')
        profiler.dump_stats(str(path))
        with path.with_suffix('.profile.txt').open('w',encoding='utf-8') as stream:
            pstats.Stats(profiler,stream=stream).strip_dirs().sort_stats('cumulative').print_stats(50)
    output.write_text(json.dumps(dict(rows=rows,visibility_calls=visibility),indent=2),encoding='utf-8')
    print('partial_done',json.dumps(visibility),flush=True)
