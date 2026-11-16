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
from dxf_import.dialog import DXFImportDialog as Dialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow

OUT = Path(__file__).parent
phase = sys.argv[1]
source = next((ROOT / 'assets/sample_dxf').glob('Y1A*.dxf'))
logging.getLogger('ezdxf').setLevel(logging.ERROR)
report = {'phase': phase, 'samples': [], 'errors': []}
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
    counts = {'canvas_cursor': 0, 'parent_cursor': 0, 'detail': 0}
    def wrapped(key, original):
        def call(*args, **kwargs):
            if key == 'detail' or 'cursor' in kwargs:
                counts[key] += 1
            return original(*args, **kwargs)
        return call
    before = d.performance_diagnostics.full_scene_rebuilds
    with ExitStack() as stack:
        for key, owner, method in [('canvas_cursor', d.canvas, 'configure'),
                                   ('parent_cursor', d._preview_canvas_frame, 'configure'),
                                   ('detail', d, '_update_selected_member_panel')]:
            stack.enter_context(patch.object(owner, method, wrapped(key, getattr(owner, method))))
        start = time.perf_counter()
        fn()
        handler = time.perf_counter()
        drain()
        end = time.perf_counter()
    report['samples'].append(dict(name=name, handler_ms=(handler-start)*1000,
        drain_ms=(end-handler)*1000, total_ms=(end-start)*1000, **counts,
        full=d.performance_diagnostics.full_scene_rebuilds-before,
        detail_text=d.preview_selected_member_var.get(),
        engineering_text=d.engineering_data_text.get('1.0', 'end') if hasattr(d, 'engineering_data_text') else '',
        canvas_cursor_value=d.canvas.cget('cursor'), parent_cursor_value=d._preview_canvas_frame.cget('cursor')))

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
        formal = json.dumps(d.review_workflow.serialize_review_state(), sort_keys=True)
        members = [m for m in d._all_members() if d.candidate_point_store.component_points(m.id)][:2]
        for repeat in range(3):
            reset()
            # Warm transition before timing unchanged blank/member hover.
            for name, xy in [('blank', (990,590)), ('member', tuple(d.canvas_member_hit_lines[0][1]))]:
                d._on_canvas_motion(Event(x=xy[0], y=xy[1]))
                drain()
                for _ in range(6):
                    operation('hover_'+name, lambda xy=xy: d._on_canvas_motion(Event(x=xy[0],y=xy[1])))
            for member in members:
                reset()
                operation('selection', lambda member=member: d._select_member(member.id, refit=False, clear_problem=True, source='canvas'))
                assert member.id in d.preview_selected_member_var.get()
            print(phase, 'round', repeat+1, flush=True)
        report['formal_state_equal'] = formal == json.dumps(d.review_workflow.serialize_review_state(),sort_keys=True)
        report['summary'] = {}
        for name in sorted({r['name'] for r in report['samples']}):
            rows = [r for r in report['samples'] if r['name']==name]
            report['summary'][name] = {key: statistics.median(r[key] for r in rows)
                for key in ('handler_ms','drain_ms','total_ms','canvas_cursor','parent_cursor','detail','full')}
        print(json.dumps(report['summary'], indent=2), flush=True)
finally:
    if d is not None:
        d.window.destroy()
        root.update()
    root.destroy()
    (OUT/f'{phase}.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
