"""Isolated candidate measurements; never installed in product source files."""
from contextlib import ExitStack, contextmanager
import hashlib
import json
import statistics
import time
from types import MethodType, SimpleNamespace
from unittest.mock import patch


def bulk_visibility(self):
    """Exact original fallback for elevation filters; batch the all-level path."""
    if self._preview_elevation_choice().mode != 'all':
        return self._experiment_original_visibility()
    self._invalidate_error_source_hit_index()
    visibility = self._role_visibility_snapshot()
    show = self._ui_boolean_value(self.show_source_var, True)
    source = '(source_geometry || auxiliary_geometry)'
    try:
        self.canvas.itemconfigure(source, state='hidden')
        for role in self.PREVIEW_ROLE_ORDER:
            if self._source_role_is_visible(role, show_source=show, role_visibility=visibility):
                self.canvas.itemconfigure(f'{source} && {self._preview_role_tag(role)}', state='normal')
        for handle in self.focus_handles:
            for item in self.preview_scene.source_handle_items.get(handle, ()):
                self.canvas.itemconfigure(item, state='normal')
    except self.tk.TclError:
        return


@contextmanager
def projection(dialog):
    original = dialog._rebuild_preview_scene
    def rebuild():
        transform = None
        viewport = dialog.preview_viewport
        def project(point):
            nonlocal transform
            if transform is None:
                if viewport.view_bounds is None:
                    return float(point[0]), float(point[1])
                transform = viewport.view_bounds[0], viewport.view_bounds[2], viewport.scale, viewport.margin, viewport.canvas_height
            min_x, min_y, scale, margin, height = transform
            return margin+(float(point[0])-min_x)*scale, height-margin-(float(point[1])-min_y)*scale
        with patch.object(viewport, 'data_to_screen', project):
            return original()
    with patch.object(dialog, '_rebuild_preview_scene', rebuild):
        yield


def snapshot(dialog):
    canvas = dialog.canvas
    items = []
    for item in canvas.find_all():
        options = canvas.itemconfigure(item)
        items.append((canvas.type(item), canvas.coords(item), canvas.gettags(item),
                      sorted((name, values[-1]) for name, values in options.items())))
    value = (items, dialog.canvas_member_hit_lines, dialog.canvas_candidate_hit_points,
             dialog.canvas_error_source_hit_lines)
    return hashlib.sha256(repr(value).encode()).hexdigest()


def retained_pan(dialog, event):
    if not dialog.preview_interaction.pan_active:
        return
    viewport = dialog.preview_viewport
    old = viewport.view_bounds
    scale = viewport.scale
    updated = dialog.preview_interaction.pan_to((float(event.x), float(event.y)),
        (scale, scale), y_axis_screen_down=True)
    if updated is None:
        return
    dialog.preview_view_bounds = updated
    dialog.preview_fit_all = False
    dx = (old[0]-updated[0])*scale
    dy = (updated[2]-old[2])*scale
    dialog.preview_transform = viewport.legacy_transform
    dialog.canvas.move('all && !coordinate_axis', dx, dy)
    def moved(point):
        return point[0]+dx, point[1]+dy
    dialog.canvas_member_hit_lines = [(key,moved(start),moved(end))
        for key,start,end in dialog.canvas_member_hit_lines]
    dialog.canvas_candidate_hit_points = [(key,moved(point)) for key,point in dialog.canvas_candidate_hit_points]
    dialog.canvas_error_source_hit_lines = [(key,moved(start),moved(end))
        for key,start,end in dialog.canvas_error_source_hit_lines]
    dialog._error_source_hit_index_stamp = dialog._current_error_source_hit_index_stamp()
    dialog.preview_renderer.delete_layer('coordinate_axis')
    dialog._draw_coordinate_axis_layer()


def run(dialog, drain, baseline, output):
    formal_before = json.dumps(dialog.review_workflow.serialize_review_state(), sort_keys=True, ensure_ascii=False)
    original_visibility = dialog._update_source_layer_visibility
    dialog._experiment_original_visibility = original_visibility
    cases = ['baseline', 'bulk_visibility', 'cached_projection', 'both', 'retained_pan_prototype']
    rows, expected = [], {}
    for round_index in range(3):
        order = cases if round_index % 2 == 0 else list(reversed(cases))
        for case in order:
            with ExitStack() as stack:
                if case in ('bulk_visibility', 'both'):
                    stack.enter_context(patch.object(dialog, '_update_source_layer_visibility', MethodType(bulk_visibility,dialog)))
                if case in ('cached_projection', 'both'):
                    stack.enter_context(projection(dialog))
                dialog.preview_view_bounds = baseline
                dialog.preview_fit_all = False
                if case == 'retained_pan_prototype':
                    # Conservative buffer for this finite experiment only. A
                    # production design needs a bounded overscan/rebuild rule.
                    with patch.object(dialog, '_preview_intersects', lambda points: True):
                        dialog._draw_preview()
                        drain()
                else:
                    dialog._draw_preview()
                    drain()
                prepared_items = len(dialog.canvas.find_all())
                dialog._start_canvas_pan(SimpleNamespace(x=200,y=200))
                samples, phase_samples = [], []
                for i in range(1,9):
                    event = SimpleNamespace(x=200+i*8,y=200+i*3)
                    started = time.perf_counter()
                    if case == 'retained_pan_prototype':
                        retained_pan(dialog,event)
                    else:
                        dialog._drag_canvas_pan(event)
                    drain()
                    samples.append((time.perf_counter()-started)*1000)
                    if case != 'retained_pan_prototype' and i in (1,8):
                        actual = snapshot(dialog)
                        if case == 'baseline':
                            expected[i] = actual
                        else:
                            assert expected[i] == actual, (case,i,'scene or hit mismatch')
                dialog._end_canvas_pan()
                release_ms = None
                if case == 'retained_pan_prototype':
                    started = time.perf_counter()
                    dialog._draw_preview()
                    drain()
                    release_ms = (time.perf_counter()-started)*1000
                    assert snapshot(dialog) == expected[8], 'release scene or hit mismatch'
                row = dict(case=case, round=round_index+1, samples_ms=samples,
                    median_ms=statistics.median(samples), prepared_items=prepared_items,
                    release_redraw_ms=release_ms, output_and_hits_equal=True)
                rows.append(row)
                output.write_text(json.dumps(dict(rounds=rows),indent=2),encoding='utf-8')
                print('experiment',case,round_index+1,'median_ms',round(row['median_ms'],3),
                    'release_ms',round(release_ms,3) if release_ms is not None else None,flush=True)
    # Check bulk visibility in all-level mode with source hidden, one role
    # hidden and focused source exceptions, then the exact-elevation fallback.
    show_before = dialog.show_source_var.get()
    role_var = dialog.role_visibility_vars['strut']
    role_before = role_var.get()
    focus_before = set(dialog.focus_handles)
    original_choice = dialog.preview_elevation_filter
    checks = []
    try:
        from dxf_import.preview_visibility import ElevationFilter
        for show, role, focus, elevation in ((True,True,False,'all'),(False,True,False,'all'),
                (True,False,False,'all'),(False,False,True,'all'),(True,True,False,'exact')):
            dialog.show_source_var.set(show)
            role_var.set(role)
            dialog.focus_handles = set(list(dialog.preview_scene.source_handle_items)[:2]) if focus else set()
            dialog.preview_elevation_filter = ElevationFilter('exact',0) if elevation == 'exact' else ElevationFilter()
            original_visibility()
            reference = tuple((item,dialog.canvas.itemcget(item,'state')) for item in dialog.canvas.find_all())
            bulk_visibility(dialog)
            actual = tuple((item,dialog.canvas.itemcget(item,'state')) for item in dialog.canvas.find_all())
            assert reference == actual
            checks.append(dict(show=show,strut_visible=role,focus=focus,elevation=elevation,equal=True))
    finally:
        dialog.show_source_var.set(show_before)
        role_var.set(role_before)
        dialog.focus_handles = focus_before
        dialog.preview_elevation_filter = original_choice
        original_visibility()
    formal_after = json.dumps(dialog.review_workflow.serialize_review_state(),sort_keys=True,ensure_ascii=False)
    assert formal_before == formal_after, 'formal Review state mutated'
    summary = {}
    for case in cases:
        values = [v for row in rows if row['case']==case for v in row['samples_ms']]
        summary[case] = dict(median_ms=statistics.median(values), mean_ms=statistics.mean(values),samples=len(values))
    output.write_text(json.dumps(dict(rounds=rows,summary=summary,visibility_checks=checks,
        formal_state_equal=True),indent=2),encoding='utf-8')
    print('experiment_summary',json.dumps(summary),flush=True)
