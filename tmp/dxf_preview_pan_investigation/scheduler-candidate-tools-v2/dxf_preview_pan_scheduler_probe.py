"""Same product pipeline with positive timer delays; not a product switch."""
from __future__ import annotations

import time
from types import SimpleNamespace
from typing import Any, Callable
from unittest.mock import patch

try:
    from .dxf_preview_pan_measurements import reliability_probe, native_scene, assert_scene_equal
except ImportError:
    from dxf_preview_pan_measurements import reliability_probe, native_scene, assert_scene_equal


def scheduler_probe(dialog: Any, root: Any, drain: Callable, clock: Callable,
                    bounds: tuple, *, rounds: int = 3, steps: int = 21,
                    reverse: bool = False) -> list[dict]:
    """Compare 16/8/1ms without changing content, scheduler algorithm or cursor.

    Positive timers preserve an opportunity for idle work between producer
    ticks. Continuous native-generated inputs measure idle opportunities and
    latest target delivery, not actual screen presentation/FPS.
    """
    rows = []
    scheduler = dialog.render_scheduler
    original_delay = scheduler.PAN_INTERVAL_MS
    try:
        for repeat in range(rounds):
            delays = (16, 8, 1) if repeat % 2 == 0 else (1, 8, 16)
            for index, delay in enumerate(tuple(reversed(delays)) if reverse else delays):
                scheduler.PAN_INTERVAL_MS = delay
                measured = reliability_probe(dialog, drain, clock, bounds, steps=steps,
                    methods=('minimal', 'events'),
                    event_time_base=1_000_000+(repeat*3+index)*100_000)
                dialog._interrupt_preview_pan()
                dialog.preview_view_bounds = bounds
                dialog._draw_preview()
                drain()
                origin = dialog.preview_view_bounds
                scale = dialog.preview_viewport.scale
                before = dialog.performance_diagnostics.full_scene_rebuilds
                input_trace, applied_trace, idle_trace = [], [], []
                render = scheduler._render
                def measured_render(dirty):
                    render(dirty)
                    applied_trace.append(dict(ns=time.perf_counter_ns(), delivered=len(input_trace),
                                              bounds=dialog.preview_view_bounds))
                    root.after_idle(lambda: idle_trace.append(dict(
                        ns=time.perf_counter_ns(), delivered=len(input_trace))))
                start = time.perf_counter_ns()
                finish = start+1_000_000_000
                finished = [False]
                ticks = [0]
                def produce():
                    now = time.perf_counter_ns()
                    ticks[0] += 1
                    # Fixed elapsed-time path: only the newest scheduled input
                    # is emitted after each synchronous native drawing interval.
                    fraction = min(1., (now-start)/1_000_000_000)
                    x, y = 200+42*fraction, 200+21*fraction
                    input_trace.append(dict(ns=now, x=x, y=y))
                    dialog._drag_canvas_pan(SimpleNamespace(x=x, y=y))
                    if now >= finish:
                        finished[0] = True
                    else:
                        root.after(5, produce)
                dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
                with patch.object(scheduler, '_render', measured_render):
                    root.after(5, produce)
                    deadline = time.monotonic()+10
                    while not finished[0] or scheduler.pending:
                        assert time.monotonic() < deadline, 'producer/scheduler did not settle'
                        drain()
                        time.sleep(.001)
                    drain()
                expected = (origin[0]-42/scale, origin[1]-42/scale,
                            origin[2]+21/scale, origin[3]+21/scale)
                assert all(abs(a-b)*scale <= 1e-6
                           for a,b in zip(dialog.preview_view_bounds, expected))
                assert dialog.performance_diagnostics.full_scene_rebuilds == before
                during_idle = [r for r in idle_trace if r['ns'] < finish]
                assert during_idle, 'no idle opportunity during sustained input'
                actual = native_scene(dialog.canvas)
                dialog._end_canvas_pan(SimpleNamespace(x=242,y=221))
                drain()
                assert not scheduler.pending
                assert dialog.performance_diagnostics.full_scene_rebuilds == before+1
                assert_scene_equal(actual,native_scene(dialog.canvas))
                row=dict(round=repeat+1, delay_ms=delay, methods=measured,
                         continuous=dict(start_ns=start, finish_ns=finish, inputs=input_trace,
                             applies=applied_trace, idle_opportunities=idle_trace,
                             idle_during_input=len(during_idle), motion_full=0,
                             release_full=1, final_scene_equal=True, final_target_equal=True))
                rows.append(row)
                print('scheduler',repeat+1,delay,'ms', 'minimal',round(measured[0]['median_ms'],3),
                      'events',round(measured[1]['median_ms'],3),
                      'continuous idle',len(during_idle),flush=True)
    finally:
        scheduler.PAN_INTERVAL_MS = original_delay
    return rows
