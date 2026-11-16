"""Other navigation operations and realistically paced retained-item pan."""
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import time
from types import SimpleNamespace
from unittest.mock import patch


def load(name):
    spec = importlib.util.spec_from_file_location(name,Path(__file__).parent/(name+'.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(dialog,drain,baseline,output):
    experiment = load('experiments')
    recorder = load('phase_instrumentation').install(type(dialog))
    original_state = json.dumps(dialog.review_workflow.serialize_review_state(),sort_keys=True)
    results = []
    for operation in ('full_redraw','zoom_in','resize','hover','select_member'):
        for repeat in range(4):
            dialog.preview_view_bounds = baseline
            dialog.preview_fit_all = False
            dialog._draw_preview()
            drain()
            dialog._on_canvas_leave()
            drain()
            before = dialog.performance_diagnostics.full_scene_rebuilds
            recorder.begin_frame()
            started = time.perf_counter()
            if operation == 'full_redraw':
                dialog._draw_preview()
            elif operation == 'zoom_in':
                dialog._on_canvas_mousewheel(SimpleNamespace(x=500,y=300,delta=120))
            elif operation == 'resize':
                window = dialog.preview_window
                window.geometry(f'{window.winfo_width()+16}x{window.winfo_height()+8}+80+80')
            elif operation == 'hover':
                _,start,end = dialog.canvas_member_hit_lines[repeat % len(dialog.canvas_member_hit_lines)]
                dialog._on_canvas_motion(SimpleNamespace(x=(start[0]+end[0])/2,y=(start[1]+end[1])/2))
            else:
                member = dialog.result.struts[repeat % len(dialog.result.struts)]
                dialog.selection_controller.select_component(member.id,'programmatic')
            drain()
            elapsed = (time.perf_counter()-started)*1000
            phases = recorder.end_frame()
            row = dict(operation=operation,repeat=repeat+1,elapsed_ms=elapsed,phases=phases,
                full_scene_rebuilds=dialog.performance_diagnostics.full_scene_rebuilds-before)
            results.append(row)
            print('interaction',operation,repeat+1,round(elapsed,3),row['full_scene_rebuilds'],flush=True)
            if operation == 'resize':
                window.geometry(f'{window.winfo_width()-16}x{window.winfo_height()-8}+80+80')
                drain()
    recorder.restore()
    visibility_counts = {}
    for name, action in (('original',dialog._update_source_layer_visibility),
                         ('bulk',lambda: experiment.bulk_visibility(dialog))):
        counters = dict(itemconfigure=0,gettags=0)
        original_configure, original_tags = dialog.canvas.itemconfigure, dialog.canvas.gettags
        def configure(*args,**kwargs):
            counters['itemconfigure'] += 1
            return original_configure(*args,**kwargs)
        def tags(*args,**kwargs):
            counters['gettags'] += 1
            return original_tags(*args,**kwargs)
        dialog._experiment_original_visibility = dialog._update_source_layer_visibility
        with patch.object(dialog.canvas,'itemconfigure',configure),patch.object(dialog.canvas,'gettags',tags):
            action()
        visibility_counts[name] = counters
    print('visibility_call_counts',json.dumps(visibility_counts),flush=True)
    # Start a fresh unselected view for the paced pan comparison.
    from dxf_import.models import SelectionState
    dialog.selection_state = SelectionState()
    dialog.selection_controller.state = dialog.selection_state
    paced = []
    reference = {}
    for repeat in range(3):
        for case in ('baseline','retained') if repeat % 2 == 0 else ('retained','baseline'):
            dialog.preview_view_bounds = baseline
            dialog.preview_fit_all = False
            if case == 'retained':
                with patch.object(dialog,'_preview_intersects',lambda points: True):
                    dialog._draw_preview()
                    drain()
            else:
                dialog._draw_preview()
                drain()
            dialog._start_canvas_pan(SimpleNamespace(x=200,y=200))
            times = []
            for i in range(1,13):
                # Avoid interpreting rapid queued operations as display FPS.
                time.sleep(1/60)
                event = SimpleNamespace(x=200+i*8,y=200+i*3)
                started = time.perf_counter()
                if case == 'retained':
                    experiment.retained_pan(dialog,event)
                else:
                    dialog._drag_canvas_pan(event)
                drain()
                times.append((time.perf_counter()-started)*1000)
            dialog._end_canvas_pan()
            release_ms = None
            if case == 'retained':
                started = time.perf_counter()
                dialog._draw_preview()
                drain()
                release_ms = (time.perf_counter()-started)*1000
            actual = experiment.snapshot(dialog)
            if case == 'baseline':
                reference[repeat] = actual
            elif repeat in reference:
                assert reference[repeat] == actual
            # Both cases must equal the same independent final canonical draw.
            dialog._draw_preview()
            drain()
            assert experiment.snapshot(dialog) == actual
            paced.append(dict(case=case,round=repeat+1,samples_ms=times,first_ms=times[0],
                steady_median_ms=statistics.median(times[1:]),release_redraw_ms=release_ms,output_equal=True))
            print('paced',case,repeat+1,'first',round(times[0],2),'steady',round(statistics.median(times[1:]),2),
                  'release',round(release_ms,2) if release_ms is not None else None,flush=True)
            output.write_text(json.dumps(dict(interactions=results,paced=paced,visibility_counts=visibility_counts),indent=2),encoding='utf-8')
    after = json.dumps(dialog.review_workflow.serialize_review_state(),sort_keys=True)
    assert original_state == after
    output.write_text(json.dumps(dict(interactions=results,paced=paced,visibility_counts=visibility_counts,formal_state_equal=True),indent=2),encoding='utf-8')
