"""External Tk measurements; never imported by the application."""
from __future__ import annotations

from contextlib import ExitStack
import copy
import statistics
import time
from types import SimpleNamespace
from typing import Any, Callable
from unittest.mock import patch


def native_scene(canvas: Any) -> list[tuple[str, tuple[float, ...], dict[str, Any]]]:
    """Visible draw order and effective renderer options, without Tk current."""
    scene = []
    for item in canvas.find_all():
        if canvas.itemcget(item, 'state') == 'hidden':
            continue
        options = {key: value[-1] for key, value in canvas.itemconfigure(item).items()}
        options['tags'] = tuple(tag for tag in canvas.gettags(item) if tag != 'current')
        scene.append((canvas.type(item), tuple(canvas.coords(item)), options))
    return scene


def assert_scene_equal(actual: list, expected: list) -> None:
    assert len(actual) == len(expected), (len(actual), len(expected))
    for (kind, points, options), (other, reference, other_options) in zip(actual, expected):
        assert (kind, options) == (other, other_options), (kind, other)
        assert len(points) == len(reference)
        assert all(abs(a-b) <= 1e-6 for a, b in zip(points, reference)), (points, reference)


def hit_records(dialog: Any) -> tuple:
    return copy.deepcopy((dialog.canvas_member_hit_lines, dialog.canvas_candidate_hit_points,
                          dialog.canvas_error_source_hit_lines))


def assert_hits_equal(actual: tuple, expected: tuple) -> None:
    for records, references in zip(actual, expected):
        assert len(records) == len(references)
        for record, reference in zip(records, references):
            assert record[0] == reference[0]
            for point, other in zip(record[1:], reference[1:]):
                assert all(abs(a-b) <= 1e-6 for a, b in zip(point, other))


class SetupMeasurements:
    """Inclusive and exclusive Python entry times, including nested callbacks."""

    def __init__(self) -> None:
        self.rows = []
        self.active = []

    def wrap(self, name: str, function: Callable) -> Callable:
        def measured(*args, **kwargs):
            row = dict(name=name, start_ns=time.perf_counter_ns(), child_ns=0,
                       cpu_start_ns=time.process_time_ns(), depth=len(self.active))
            self.active.append(row)
            try:
                return function(*args, **kwargs)
            finally:
                row['end_ns'] = time.perf_counter_ns()
                row['cpu_ns'] = time.process_time_ns()-row.pop('cpu_start_ns')
                row['inclusive_ns'] = row['end_ns']-row['start_ns']
                row['exclusive_ns'] = row['inclusive_ns']-row.pop('child_ns')
                self.active.pop()
                if self.active:
                    self.active[-1]['child_ns'] += row['inclusive_ns']
                self.rows.append(row)
        return measured

    def install(self, stack: ExitStack, dialog_class: type,
                importer_class: type, workflow_class: type) -> None:
        for cls, names in (
            (dialog_class, ('__init__', '_build_high_impact_settings', '_build_engineering_review',
                            '_build_diagnostics_tab', '_restore_memory_review',
                            '_sync_review_workflow_state', '_refresh_result_views',
                            '_rebuild_preview_scene', '_open_preview_window')),
            (importer_class, ('read',)),
            (workflow_class, ('__init__', 'reapply_coordinate_system', 'serialize_review_state')),
        ):
            for name in names:
                stack.enter_context(patch.object(cls, name,
                    self.wrap(cls.__name__+'.'+name, getattr(cls, name))))
        snapshot = workflow_class.snapshot
        stack.enter_context(patch.object(workflow_class, 'snapshot', property(
            self.wrap('DXFReviewWorkflow.snapshot', snapshot.fget))))


def reliability_probe(dialog: Any, drain: Callable, clock: Callable, bounds: tuple,
                      *, steps: int = 21, reverse: bool = False,
                      methods: tuple[str, ...] = ('minimal', 'instrumented', 'events'),
                      event_time_base: int = 1000000) -> list[dict[str, Any]]:
    """One three-way comparison, no per-step native queries in minimal modes.

    Uses the unchanged production scheduler. The instrumented mode duplicates the
    legacy Canvas call counters and between-step find_all. All modes validate
    delivered bounds; expensive geometry proof happens before press / after motion.
    """
    canvas = dialog.canvas
    current = hasattr(dialog, '_pan_gesture')
    if reverse:
        methods = tuple(reversed(methods))
    rows = []
    event_time = event_time_base

    def settle():
        drain()
        deadline = time.monotonic()+30
        while dialog.render_scheduler.pending:
            assert time.monotonic() < deadline, 'scheduler did not settle'
            time.sleep(.001)
            drain()

    for method in methods:
        if current:
            dialog._interrupt_preview_pan()
        if method in ('canvas_cursor', 'frame_cursor'):
            canvas.configure(cursor='crosshair' if method == 'canvas_cursor' else '')
        dialog.preview_view_bounds = bounds
        dialog.preview_fit_all = False
        dialog._draw_preview()
        settle()
        # All expensive native inspection precedes press-to-first timing.
        initial = {item: tuple(canvas.coords(item)) for item in canvas.find_all()
                   if canvas.itemcget(item, 'state') != 'hidden'
                   and 'coordinate_axis' not in canvas.gettags(item)}
        initial_bounds = dialog.preview_view_bounds
        initial_scale = dialog.preview_viewport.scale
        peak_items = len(canvas.find_all())
        full_start = dialog.performance_diagnostics.full_scene_rebuilds
        pan_start = getattr(dialog.performance_diagnostics, 'pan_updates', 0)
        trace = []
        original_render = dialog.render_scheduler._render

        def render(dirty):
            event = dict(start_ns=time.perf_counter_ns(), dirty=int(dirty))
            try:
                return original_render(dirty)
            finally:
                event['end_ns'] = time.perf_counter_ns()
                trace.append(event)

        calls = {name: 0 for name in ('create_line', 'create_text', 'create_oval',
                 'create_rectangle', 'delete', 'itemconfigure', 'move')}
        with ExitStack() as stack:
            stack.enter_context(patch.object(dialog.render_scheduler, '_render', render))
            if method == 'canvas_cursor':
                stack.enter_context(patch.object(dialog, '_set_preview_cursor',
                                                 lambda value: canvas.configure(cursor=value)))
            if method == 'instrumented':
                for name in calls:
                    original = getattr(canvas, name)
                    def counted(*args, _name=name, _original=original, **kwargs):
                        calls[_name] += 1
                        return _original(*args, **kwargs)
                    stack.enter_context(patch.object(canvas, name, counted))
            event_time += 1000  # Avoid accidental double-middle fit.
            pressed_ns = time.perf_counter_ns()
            if method == 'events':
                press = clock(lambda: canvas.event_generate('<ButtonPress-2>', x=200, y=200,
                                                           time=event_time))
            else:
                press = clock(lambda: dialog._start_canvas_pan(SimpleNamespace(x=200, y=200)))
            press_return_ns = time.perf_counter_ns()
            press_phases = dict(dialog.performance_diagnostics.last_update_ms)
            press_drain = clock(drain)
            press_drained_ns = time.perf_counter_ns()
            samples = []
            for i in range(1, steps+1):
                time.sleep(1/60)
                x, y = 200+2*i, 200+i
                expected = dialog.preview_interaction.pan_to(
                    (float(x), float(y)), (initial_scale, initial_scale), y_axis_screen_down=True)
                assert expected is not None
                event_time += 17
                input_ns = time.perf_counter_ns()
                if method == 'events':
                    handler = clock(lambda: canvas.event_generate('<B2-Motion>', x=x, y=y,
                                                    state=0x0200, time=event_time))
                else:
                    handler = clock(lambda: dialog._drag_canvas_pan(SimpleNamespace(x=x, y=y)))
                drained = clock(settle)
                applied_ns = time.perf_counter_ns()
                assert all(abs(a-b)*initial_scale <= 1e-6
                           for a, b in zip(dialog.preview_view_bounds, expected))
                samples.append(dict(input_ns=input_ns, applied_ns=applied_ns, handler=handler,
                    drain=drained, input_to_applied_ms=(applied_ns-input_ns)/1e6,
                    since_press_ms=(applied_ns-pressed_ns)/1e6,
                    full_total=dialog.performance_diagnostics.full_scene_rebuilds-full_start,
                    pan_total=getattr(dialog.performance_diagnostics, 'pan_updates', 0)-pan_start))
                if method == 'instrumented':
                    peak_items = max(peak_items, len(canvas.find_all()))
            motion_finished_ns = time.perf_counter_ns()
            # Catch the historical no-op selector even if release would repair it.
            if current:
                dx = (initial_bounds[0]-dialog.preview_view_bounds[0])*initial_scale
                dy = (dialog.preview_view_bounds[2]-initial_bounds[2])*initial_scale
                for item, coords in initial.items():
                    moved = canvas.coords(item)
                    assert len(moved) == len(coords)
                    assert all(abs(a-b-(dx if k % 2 == 0 else dy)) <= 1e-6
                               for k, (a, b) in enumerate(zip(moved, coords)))
            proof_finished_ns = time.perf_counter_ns()
            full_before_release = dialog.performance_diagnostics.full_scene_rebuilds
            event_time += 17
            final_x, final_y = 200+2*steps+3, 200+steps+2
            final_expected = (dialog.preview_interaction.pan_to(
                (float(final_x), float(final_y)), (initial_scale, initial_scale),
                y_axis_screen_down=True) if current else dialog.preview_view_bounds)
            def release():
                if method == 'events':
                    canvas.event_generate('<ButtonRelease-2>', x=final_x, y=final_y,
                                          state=0x0200, time=event_time)
                else:
                    dialog._end_canvas_pan(SimpleNamespace(x=final_x, y=final_y))
                settle()
            release_time = clock(release)
            assert all(abs(a-b)*initial_scale <= 1e-6
                       for a, b in zip(dialog.preview_view_bounds, final_expected))
            release_full = dialog.performance_diagnostics.full_scene_rebuilds-full_before_release
            assert release_full == int(current), release_full
        final_scene, final_hits = native_scene(canvas), hit_records(dialog)
        if current:
            dialog._interrupt_preview_pan()
        dialog._draw_preview()
        settle()
        assert_scene_equal(final_scene, native_scene(canvas))
        assert_hits_equal(final_hits, hit_records(dialog))
        latencies = [s['input_to_applied_ms'] for s in samples[1:]]
        row = dict(method=method, samples=samples, flush_trace=trace,
            press_ns=pressed_ns, press_return_ns=press_return_ns,
            press_drained_ns=press_drained_ns, press=press, press_phases=press_phases,
            press_drain=press_drain, first_ms=samples[0]['since_press_ms'],
            median_ms=statistics.median(latencies), max_ms=max(latencies),
            motion_full=full_before_release-full_start, release_full=release_full,
            release=release_time, native_calls=calls, peak_items=peak_items,
            post_motion_geometry_proof_ms=(proof_finished_ns-motion_finished_ns)/1e6,
            native_move_equal=current, final_scene_equal=True, final_hits_equal=True,
            displayable=dialog._preview_canvas_is_displayable(),
            mapped=bool(canvas.winfo_ismapped()), viewable=bool(canvas.winfo_viewable()))
        rows.append(row)
        print('reliability', method, 'median', round(row['median_ms'], 3),
              'first', round(row['first_ms'], 3), 'full', row['motion_full'], flush=True)
    if any(method in ('canvas_cursor', 'frame_cursor') for method in methods):
        canvas.configure(cursor='')
        drain()
    return rows


def native_display_probe(dialog: Any, root: Any, drain: Callable, clock: Callable,
                         *, rounds: int = 3, steps: int = 21) -> list[dict[str, Any]]:
    """Isolate a Canvas with identical visible native items, without Review UI.

    Cursor configure requests a redraw while leaving all item geometry/options
    unchanged. Empty Canvas is a diagnostic control, not a product alternative.
    """
    import tkinter as tk
    reference = native_scene(dialog.canvas)
    width, height = dialog.canvas.winfo_width(), dialog.canvas.winfo_height()
    rows = []
    for repeat in range(rounds):
        modes = ('same_scene', 'empty_control', 'frame_cursor')
        if repeat % 2:
            modes = tuple(reversed(modes))
        for mode in modes:
            window = tk.Toplevel(root)
            window.title('DXF native display diagnostic')
            parent = window
            if mode == 'frame_cursor':
                parent = tk.Frame(window, cursor='crosshair')
                parent.pack()
            canvas = tk.Canvas(parent, width=width-2, height=height-2,
                               background='white', highlightthickness=1,
                               highlightbackground='#999',
                               cursor='' if mode == 'frame_cursor' else 'crosshair')
            canvas.pack()
            if mode != 'empty_control':
                for kind, points, options in reference:
                    getattr(canvas, 'create_'+kind)(*points, **options)
            drain()
            assert (canvas.winfo_width(), canvas.winfo_height()) == (width, height)
            expected = reference if mode != 'empty_control' else []
            assert_scene_equal(native_scene(canvas), expected)
            samples = []
            for _ in range(steps):
                time.sleep(1/60)
                owner = parent if mode == 'frame_cursor' else canvas
                configure = clock(lambda: owner.configure(cursor='crosshair'))
                idle = clock(root.update_idletasks)
                events = clock(drain)
                samples.append(dict(configure=configure, idle=idle, rest=events))
            assert_scene_equal(native_scene(canvas), expected)
            row = dict(method=mode, round=repeat+1, samples=samples,
                       items=len(expected), unchanged_native_scene=True)
            rows.append(row)
            print('native display', mode, repeat+1, 'idle', round(statistics.median(
                  s['idle']['wall_ms'] for s in samples[1:]), 3), flush=True)
            window.destroy()
            drain()
    return rows


def event_work_probe(dialog: Any, root: Any, drain: Callable, clock: Callable,
                     bounds: tuple, *, rounds: int = 3, steps: int = 21) -> list[dict[str, Any]]:
    """Separate timer callbacks, idle work, and remaining events externally.

    Different pumping order is a diagnostic, never a production optimization.
    Idle work may contain paint AND other callbacks; it is not pure paint time.
    """
    import _tkinter
    assert hasattr(dialog, '_pan_gesture')
    canvas = dialog.canvas
    rows = []
    for repeat in range(rounds):
        methods = ('all_events', 'split_events')
        if repeat % 2:
            methods = tuple(reversed(methods))
        for method in methods:
            dialog._interrupt_preview_pan()
            dialog.preview_view_bounds = bounds
            dialog.preview_fit_all = False
            dialog._draw_preview()
            drain()
            # Isolate cursor configure with exactly the same visible scene.
            cursor_call = clock(lambda: canvas.configure(cursor='fleur'))
            cursor_idle = clock(root.update_idletasks)
            cursor_events = clock(drain)
            canvas.configure(cursor='crosshair')
            drain()
            press = clock(lambda: dialog._start_canvas_pan(SimpleNamespace(x=200, y=200)))
            press_idle = clock(root.update_idletasks)
            press_events = clock(drain)
            before = dialog.performance_diagnostics.full_scene_rebuilds
            samples = []
            for i in range(1, steps+1):
                time.sleep(1/60)
                handler = clock(lambda i=i: dialog._drag_canvas_pan(
                    SimpleNamespace(x=200+2*i, y=200+i)))
                deadline = time.monotonic()+30
                def timers():
                    while dialog.render_scheduler.pending:
                        assert time.monotonic() < deadline
                        if not root.tk.dooneevent(_tkinter.TIMER_EVENTS | _tkinter.DONT_WAIT):
                            time.sleep(.001)
                def all_events():
                    drain()
                    while dialog.render_scheduler.pending:
                        assert time.monotonic() < deadline
                        time.sleep(.001)
                        drain()
                if method == 'split_events':
                    timer = clock(timers)
                    idle = clock(root.update_idletasks)
                    rest = clock(drain)
                    sample = dict(handler=handler, timer=timer, idle=idle, rest=rest)
                else:
                    sample = dict(handler=handler, all_events=clock(all_events))
                assert dialog.performance_diagnostics.full_scene_rebuilds == before
                samples.append(sample)
            actual_scene, actual_hits = native_scene(canvas), hit_records(dialog)
            dialog._end_canvas_pan()
            drain()
            assert_scene_equal(actual_scene, native_scene(canvas))
            assert_hits_equal(actual_hits, hit_records(dialog))
            row = dict(method=method, round=repeat+1, samples=samples,
                cursor_call=cursor_call, cursor_idle=cursor_idle, cursor_events=cursor_events,
                press=press, press_idle=press_idle, press_events=press_events,
                final_scene_equal=True, final_hits_equal=True, motion_full=0)
            rows.append(row)
            stage = 'idle' if method == 'split_events' else 'all_events'
            print('event work', method, repeat+1, stage,
                  round(statistics.median(s[stage]['wall_ms'] for s in samples[1:]), 3), flush=True)
    return rows
