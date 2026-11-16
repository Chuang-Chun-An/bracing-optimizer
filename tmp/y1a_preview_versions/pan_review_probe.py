"""Read-only review probe; process-local patches, outputs only under tmp."""
import importlib.util
import json
from pathlib import Path
import statistics
import time
from types import SimpleNamespace
from unittest.mock import patch


def run(dialog, drain, baseline, output):
    spec = importlib.util.spec_from_file_location('review_experiments', Path(__file__).with_name('experiments.py'))
    exp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exp)
    before = json.dumps(dialog.review_workflow.serialize_review_state(), sort_keys=True)
    result = dialog.result
    counts = {
        'source_geometry_total': len(result.source_geometry),
        'source_geometry_preview_roles': len(dialog._preview_source_geometry(result)),
        'source_text_total': len(result.source_texts),
        'source_text_preview_roles': len(dialog._preview_source_texts(result.source_texts)),
        'engineering_members': {name: len(getattr(result, name)) for name in ('walers','struts','braces','beams','columns','corner_braces')},
    }
    cs = result.coordinate_system
    started = time.perf_counter()
    facts = []
    for geometry in dialog._preview_source_geometry(result):
        points = tuple(cs.transform(point) for point in geometry.points)
        if points:
            facts.append((min(p[0] for p in points), max(p[0] for p in points), min(p[1] for p in points), max(p[1] for p in points)))
    for text in dialog._preview_source_texts(result.source_texts):
        x, y = cs.transform(text.position)
        facts.append((x,x,y,y))
    preparation_ms = (time.perf_counter()-started)*1000
    scan_ms = []
    for _ in range(21):
        started = time.perf_counter()
        for _ in range(100):
            selected = [i for i,(x0,x1,y0,y1) in enumerate(facts)
                        if x1 >= baseline[0] and x0 <= baseline[1] and y1 >= baseline[2] and y0 <= baseline[3]]
        scan_ms.append((time.perf_counter()-started)*10)
    scan = dict(facts=len(facts),selected=len(selected),prepare_world_bounds_ms=preparation_ms,
                median_query_ms=statistics.median(scan_ms),max_query_ms=max(scan_ms),
                note='Geometry/text bbox candidate query only; no eligibility/native drawing; no spatial index')
    rows=[]
    for case in ('existing_scene', 'press_drain', 'no_cursor_press'):
        for repeat in range(3):
            dialog.preview_view_bounds=baseline
            dialog.preview_fit_all=False
            started=time.perf_counter()
            if case == 'draw_all_experiment':
                with patch.object(dialog,'_preview_intersects',lambda points: True):
                    dialog._draw_preview()
                    drain()
            else:
                dialog._draw_preview()
                drain()
            setup_ms=(time.perf_counter()-started)*1000
            native_count=len(dialog.canvas.find_all())
            hit_counts=dict(member=len(dialog.canvas_member_hit_lines),candidate=len(dialog.canvas_candidate_hit_points),error_source=len(dialog.canvas_error_source_hit_lines))
            started=time.perf_counter()
            if case == 'no_cursor_press':
                with patch.object(dialog.canvas,'configure',lambda **kwargs: None):
                    dialog._start_canvas_pan(SimpleNamespace(x=200,y=200))
            else:
                dialog._start_canvas_pan(SimpleNamespace(x=200,y=200))
            if case == 'press_drain':
                drain()
            press_ms=(time.perf_counter()-started)*1000
            samples=[]
            for i in range(1,5):
                time.sleep(1/60)
                parts={}
                def wrap(name, original):
                    def timed(*args,**kwargs):
                        started=time.perf_counter()
                        try: return original(*args,**kwargs)
                        finally: parts[name]=parts.get(name,0)+(time.perf_counter()-started)*1000
                    return timed
                with patch.object(dialog.canvas,'move',wrap('canvas_move_ms',dialog.canvas.move)), \
                     patch.object(dialog,'_current_error_source_hit_index_stamp',wrap('stamp_ms',dialog._current_error_source_hit_index_stamp)), \
                     patch.object(dialog.preview_renderer,'delete_layer',wrap('axis_delete_ms',dialog.preview_renderer.delete_layer)), \
                     patch.object(dialog,'_draw_coordinate_axis_layer',wrap('axis_draw_ms',dialog._draw_coordinate_axis_layer)):
                    started=time.perf_counter()
                    exp.retained_pan(dialog,SimpleNamespace(x=200+i*8,y=200+i*3))
                    handler_ms=(time.perf_counter()-started)*1000
                    started=time.perf_counter()
                    drain()
                    drain_ms=(time.perf_counter()-started)*1000
                samples.append(dict(step=i,handler_ms=handler_ms,drain_ms=drain_ms,**parts))
            dialog._end_canvas_pan()
            rows.append(dict(case=case,repeat=repeat+1,preparation_and_drain_ms=setup_ms,press_ms=press_ms,native_items=native_count,hits=hit_counts,samples=samples))
            print('review_probe',case,repeat+1,'press_ms',press_ms,json.dumps(samples[0]),flush=True)
    formal_equal=before==json.dumps(dialog.review_workflow.serialize_review_state(),sort_keys=True)
    assert formal_equal
    output.write_text(json.dumps(dict(counts=counts,linear_scan=scan,rows=rows,formal_state_equal=formal_equal),indent=2),encoding='utf-8')
    print('review_counts',json.dumps(counts),flush=True)
    print('review_scan',json.dumps(scan),flush=True)
