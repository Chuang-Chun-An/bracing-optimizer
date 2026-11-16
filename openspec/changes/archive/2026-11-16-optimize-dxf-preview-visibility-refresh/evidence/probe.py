"""Read-only planning probe: isolated UI preferences, no product patches persisted."""
from pathlib import Path
import copy
import hashlib
import json
import logging
import pickle
import sys
import time
from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import tkinter as tk
from dxf_import.dialog import DXFImportDialog as Dialog
from dxf_import.importer import DXFImporter
from dxf_import.preview import RenderDirty
from dxf_import.models import SelectionState
from dxf_import.preview_visibility import ElevationFilter

logging.getLogger('ezdxf').setLevel(logging.ERROR)
root = tk.Tk()
root.withdraw()
report = {'samples': [], 'errors': [], 'scope': 'current product, observational only'}
root.report_callback_exception = lambda *args: report['errors'].append(str(args))
d = None
BOUNDS = (311265.31840565265, 454552.80769001367, -750259.3858663574, -670373.4405131295)


def drain():
    root.update()
    deadline = time.perf_counter() + 20
    while d.render_scheduler.pending:
        if time.perf_counter() > deadline:
            raise RuntimeError('scheduler timeout')
        time.sleep(.001)
        root.update()


def signature():
    state = asdict(d.selection_state)
    return {'selection': state, 'focus_handles': sorted(d.focus_handles),
            'focus_members': sorted(d.focus_member_ids), 'bounds': d.preview_view_bounds,
            'workflow_revision': d.review_workflow.revision,
            'formal': json.dumps(d.review_workflow.serialize_review_state(), sort_keys=True)}


def prepare(context):
    d._interrupt_preview_pan()
    d.selection_state = SelectionState()
    d.selection_controller.state = d.selection_state
    d.selected_review_item_key = ''
    d.focus_handles.clear()
    d.focus_member_ids.clear()
    for var in d.role_visibility_vars.values():
        var.set(True)
    d.show_source_var.set(True)
    d.preview_elevation_filter = ElevationFilter()
    d.preview_view_bounds = BOUNDS
    d.preview_fit_all = False
    if context in ('selected_member', 'pending_tool'):
        d._select_member(member.id, refit=False, clear_problem=True, source='canvas')
    elif context == 'focus_source':
        d.focus_handles = {member.source_handles[0]}
    elif context == 'unresolved_source':
        d._select_unresolved_review_item(unresolved, source='component_tree')
        d.preview_view_bounds = BOUNDS
    d.render_scheduler.request(RenderDirty.FULL_SCENE)
    drain()
    if context == 'pending_tool':
        d._begin_candidate_pick('pick_start')
        drain()


def operation(context, action_name, action, diagnostic):
    counts = Counter()
    timings = {}
    calls = Counter()
    path = []
    requests = []
    prefull_member_hits = set(x[0] for x in d.canvas_member_hit_lines)
    old_coverage = d._pan_coverage
    before = signature()
    full_before = d.performance_diagnostics.full_scene_rebuilds
    with ExitStack() as stack:
        if diagnostic:
            def wrap(label, fn):
                def call(*args, **kwargs):
                    start = time.perf_counter()
                    calls[label] += 1
                    path.append(label)
                    try:
                        return fn(*args, **kwargs)
                    finally:
                        path.pop()
                        timings[label] = timings.get(label, 0.) + (time.perf_counter()-start)*1000
                return call
            for name in ('_update_source_layer_visibility', '_invalidate_error_source_hit_index',
                         '_rebuild_preview_scene', '_draw_source_geometry_layer', '_draw_source_text_layer',
                         '_draw_engineering_members', '_rebuild_error_source_hit_index',
                         '_rebuild_candidate_overlay', '_flush_render_updates'):
                stack.enter_context(patch.object(d, name, wrap(name, getattr(d, name))))
            original_request = d.render_scheduler.request
            def request(dirty):
                original_request(dirty)
                requests.append({'input': str(dirty), 'scheduled': str(d.render_scheduler.dirty)})
            stack.enter_context(patch.object(d.render_scheduler, 'request', request))
            original_config = d.canvas.itemconfigure
            def config(*args, **kwargs):
                scope = 'full' if '_rebuild_preview_scene' in path else 'pre_full'
                counts[scope + '.itemconfigure'] += 1
                return original_config(*args, **kwargs)
            stack.enter_context(patch.object(d.canvas, 'itemconfigure', config))
            for name in ('create_line', 'create_text', 'create_oval', 'create_rectangle'):
                fn = getattr(d.preview_renderer, name)
                def create(layer, *args, _fn=fn, _name=name, **kwargs):
                    counts[layer+'.'+_name] += 1
                    return _fn(layer, *args, **kwargs)
                stack.enter_context(patch.object(d.preview_renderer, name, create))
            original_delete = d.canvas.delete
            def delete(*args):
                ids = set()
                for target in args:
                    ids.update(d.canvas.find_withtag(target))
                for item in ids:
                    tags = d.canvas.gettags(item)
                    for layer in ('source_geometry', 'auxiliary_geometry', 'engineering_members', 'candidate_overlay'):
                        if layer in tags:
                            counts[layer+'.deleted_items'] += 1
                            if d.canvas.type(item) == 'text':
                                counts[layer+'.deleted_texts'] += 1
                counts['delete_calls'] += 1
                return original_delete(*args)
            stack.enter_context(patch.object(d.canvas, 'delete', delete))
        start = time.perf_counter()
        action()
        handler_end = time.perf_counter()
        # Observe the gap without running another event or changing selection.
        gap_hits = set(x[0] for x in d.canvas_member_hit_lines)
        illegal_gap_hits = sorted(x for x in gap_hits if (m := d._member_by_id(x)) is not None
                                  and not d._member_is_base_visible(m))
        gap = {'old_member_hits_retained': gap_hits == prefull_member_hits,
               'hidden_base_member_ids_still_in_hits': illegal_gap_hits,
               'error_hits': len(d.canvas_error_source_hit_lines),
               'pending': str(d.render_scheduler.dirty),
               'coverage_before': type(old_coverage).__name__,
               'coverage_after': type(d._pan_coverage).__name__}
        drain_start = time.perf_counter()
        drain()
        end = time.perf_counter()
    after = signature()
    row = {'context': context, 'action': action_name, 'diagnostic': diagnostic,
           'handler_ms': (handler_end-start)*1000, 'tk_drain_ms': (end-drain_start)*1000,
           'total_ms': (end-start)*1000, 'observation_gap_ms': (drain_start-handler_end)*1000,
           'full_count': d.performance_diagnostics.full_scene_rebuilds-full_before,
           'counts': dict(counts), 'calls': dict(calls), 'inclusive_ms': timings,
           'requests': requests, 'gap': gap, 'formal_equal': before['formal'] == after['formal'],
           'selection_focus_view_equal': before == after,
           'member_hits': len(d.canvas_member_hit_lines), 'error_hits': len(d.canvas_error_source_hit_lines),
           'candidate_hits': len(d.canvas_candidate_hit_points),
           'prepared_member_groups': len(d._pan_coverage.member_hits) if hasattr(d._pan_coverage, 'member_hits') else None,
           'native_count': len(d.canvas.find_all())}
    report['samples'].append(row)
    print(context, action_name, diagnostic, round(row['total_ms'], 1), 'full', row['full_count'], flush=True)


try:
    source = next((ROOT/'assets/sample_dxf').glob('Y1A*.dxf'))
    seed = ROOT/'tmp/selection_attribution/recognized-input.pickle'
    initial_state, initial_result = pickle.loads(seed.read_bytes())
    print('creating current Dialog from existing recognized Y1A input', flush=True)
    # All preference access remains inside this new change; close does not save.
    with patch.object(Dialog, '_ui_state_path', return_value=OUT/'isolated-ui.json'):
        d = Dialog(root, source, initial_state=initial_state, initial_world_result=initial_result,
                   resume_review=True, support_design_enabled=True, support_design_version=2)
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
        member = next(m for m in d.result.struts if d.candidate_point_store.component_points(m.id))
        unresolved = next((i for i in d.review_items if i.status == 'unresolved'
                           and i.highest_severity in ('error', 'critical') and i.source_handles), None)
        values = d._preview_elevation_projection().values_mm
        choice = ElevationFilter('exact', values[0]) if values else ElevationFilter('unset')
        report['environment'] = {'python': sys.version, 'tk': root.tk.call('info', 'patchlevel'),
            'scaling': root.tk.call('tk', 'scaling'), 'canvas': [d.canvas.winfo_width(), d.canvas.winfo_height()],
            'bounds': BOUNDS, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'seed_sha256': hashlib.sha256(seed.read_bytes()).hexdigest(), 'elevations_mm': values,
            'elevation_test_choice': asdict(choice), 'selected_strut': member.id,
            'unresolved_key': unresolved.key if unresolved else None,
            'unresolved_handles': unresolved.source_handles if unresolved else [],
            'source_geometry': len(d.result.source_geometry), 'source_texts': len(d.result.source_texts),
            'product_hashes': {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in (
                'dxf_import/dialog.py', 'dxf_import/preview.py', 'dxf_import/preview_pan.py', 'dxf_import/preview_visibility.py')}}
        for diagnostic in (False, True):
            for context in ('no_focus', 'focus_source', 'selected_member', 'unresolved_source', 'pending_tool'):
                if context == 'unresolved_source' and unresolved is None:
                    report['unresolved_limitation'] = 'Y1A cached fixture has no unresolved error/critical ReviewItem; use existing synthetic prepared-scene fixture separately.'
                    continue
                prepare(context)
                def role(value):
                    d.role_visibility_vars['strut'].set(value)
                    d._on_preview_visibility_changed()
                operation(context, 'role_on_to_off', lambda: role(False), diagnostic)
                operation(context, 'role_off_to_on', lambda: role(True), diagnostic)
                operation(context, 'elevation_all_to_value', lambda: d._set_preview_elevation_filter(choice), diagnostic)
                operation(context, 'elevation_value_to_all', lambda: d._set_preview_elevation_filter(ElevationFilter()), diagnostic)
finally:
    if d is not None:
        d.window.destroy()
        root.update()
    root.destroy()
    (OUT/'current-baseline.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('DONE', len(report['samples']), 'errors', report['errors'], flush=True)
