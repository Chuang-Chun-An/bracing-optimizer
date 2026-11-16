"""Compare native DXF pan updates against an isolated pre-change subsystem.

Run each module root in its own process; outputs and local UI state stay in the
requested output directory. Tk event-drain timings are not presentation FPS.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import json
import logging
from pathlib import Path
import platform
import statistics
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch


def memory_bytes() -> dict[str, int]:
    """Native Windows working set, including Tk allocations."""
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "peak", "working", "quota_peak_paged", "quota_paged",
                "quota_peak_nonpaged", "quota_nonpaged", "pagefile", "peak_pagefile")]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    handle = ctypes.windll.kernel32.GetCurrentProcess()
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = (
        wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
        raise ctypes.WinError()
    return {"working_set": counters.working, "peak_working_set": counters.peak}


def native_pan_probe(dialog, drain, clock, bounds, methods=('move','move_all','scroll')):
    """Read-only renderer experiment; scrolling is NOT a production mode.

    Keep the production guard, scheduler and hit updates. Compare screen-space
    coordinates on every step, then compare the final native scene against a
    normal redraw. This does not validate scrolling's full tool/lifecycle contract.
    """
    from math import ceil
    c=dialog.canvas
    width,height=c.winfo_width(),c.winfo_height()

    def reset_origin():
        c.configure(scrollregion=(-width,-height,2*width,2*height),
                    xscrollincrement=1,yscrollincrement=1,confine=False)
        c.xview_moveto(1/3)
        c.yview_moveto(1/3)
        c.xview_scroll(-int(round(c.canvasx(0))),'units')
        c.yview_scroll(-int(round(c.canvasy(0))),'units')
        assert (c.canvasx(0),c.canvasy(0))==(0,0)

    def scene():
        ox,oy=c.canvasx(0),c.canvasy(0)
        result=[]
        for item in c.find_all():
            if c.itemcget(item,'state')=='hidden':
                continue
            options={key:value[-1] for key,value in c.itemconfigure(item).items()}
            # Tk owns "current"; it is not a renderer tag or selection identity.
            options['tags']=tuple(tag for tag in c.gettags(item) if tag!='current')
            if method=='disabled':
                if options['state']=='disabled':
                    for key,value in tuple(options.items()):
                        if key.startswith('disabled') and key[8:] in options:
                            assert value==options[key[8:]],(key,value,options[key[8:]])
                # The experimental variable is native picking state. Compare its
                # effective visible style, not the intentionally different flag.
                options={key:value for key,value in options.items() if not key.startswith('disabled')}
                options['state']='visible'
            coords=tuple(value-(ox if i%2==0 else oy) for i,value in enumerate(c.coords(item)))
            result.append((c.type(item),coords,options))
        return result

    def compare(actual,expected):
        assert len(actual)==len(expected),(len(actual),len(expected))
        for (kind,coords,options),(other,other_coords,other_options) in zip(actual,expected):
            assert (kind,options)==(other,other_options),(kind,other)
            assert len(coords)==len(other_coords)
            assert all(abs(a-b)<=1e-6 for a,b in zip(coords,other_coords)),(coords,other_coords)

    rows=[]
    event_time=[1000000]
    for repeat in range(3):
        ordered=methods if repeat%2==0 else tuple(reversed(methods))
        for method in ordered:
            last_pointer=[200,200]
            def press():
                last_pointer[:]=[200,200]
                if method=='events':
                    event_time[0]+=1000  # Separate gestures from Tk double-click detection.
                    c.event_generate('<ButtonPress-2>',x=200,y=200,time=event_time[0])
                else:
                    dialog._start_canvas_pan(SimpleNamespace(x=200,y=200))
            def motion(i):
                last_pointer[:]=[200+2*i,200+i]
                if method=='events':
                    event_time[0]+=17
                    c.event_generate('<B2-Motion>',x=last_pointer[0],y=last_pointer[1],
                                     state=0x0200,time=event_time[0])
                else:
                    dialog._drag_canvas_pan(SimpleNamespace(x=last_pointer[0],y=last_pointer[1]))
            def release():
                if method=='events':
                    event_time[0]+=17
                    c.event_generate('<ButtonRelease-2>',x=last_pointer[0],y=last_pointer[1],
                                     state=0x0200,time=event_time[0])
                else:
                    dialog._end_canvas_pan()
            dialog._interrupt_preview_pan()
            reset_origin()
            dialog.preview_view_bounds=bounds
            dialog._draw_preview()
            drain()
            if method=='disabled':
                for item in c.find_all():
                    if c.itemcget(item,'state')=='hidden' or 'coordinate_axis' in c.gettags(item):
                        continue
                    options={key:value[-1] for key,value in c.itemconfigure(item).items()}
                    disabled={'disabled'+key:options[key] for key in
                              ('fill','outline','width','dash','stipple','outlinestipple')
                              if 'disabled'+key in options}
                    c.itemconfigure(item,state='disabled',**disabled)
                drain()
            original_move=c.move
            with ExitStack() as stack:
                if method=='move_all':
                    stack.enter_context(patch.object(c,'move',lambda expression,dx,dy:original_move('all',dx,dy)))
                elif method=='scroll':
                    def scroll(expression,dx,dy):
                        c.xview_scroll(-int(round(dx)),'units')
                        c.yview_scroll(-int(round(dy)),'units')
                    stack.enter_context(patch.object(c,'move',scroll))
                    for name in ('create_line','create_text','create_oval','create_rectangle'):
                        original=getattr(dialog.preview_renderer,name)
                        def offset(layer,*coordinates,_original=original,**options):
                            if layer=='coordinate_axis':
                                ox,oy=c.canvasx(0),c.canvasy(0)
                                coordinates=tuple(value+(ox if i%2==0 else oy)
                                                  for i,value in enumerate(coordinates))
                            return _original(layer,*coordinates,**options)
                        stack.enter_context(patch.object(dialog.preview_renderer,name,offset))
                press()
                drain()
                initial_bounds=dialog.preview_view_bounds
                scale=dialog.preview_viewport.scale
                initial={item:tuple(c.coords(item)) for item in c.find_all()
                         if c.itemcget(item,'state')!='hidden' and 'coordinate_axis' not in c.gettags(item)}
                before=dialog.performance_diagnostics.full_scene_rebuilds
                samples=[]
                for i in range(1,22):
                    time.sleep(1/60)
                    def update(i=i):
                        motion(i)
                        drain()
                        while dialog.render_scheduler.pending:
                            time.sleep(.001)
                            drain()
                    samples.append(clock(update))
                    assert dialog.performance_diagnostics.full_scene_rebuilds==before
                    dx=(initial_bounds[0]-dialog.preview_view_bounds[0])*scale
                    dy=(dialog.preview_view_bounds[2]-initial_bounds[2])*scale
                    ox,oy=c.canvasx(0),c.canvasy(0)
                    for item,coords in initial.items():
                        actual=c.coords(item)
                        assert len(actual)==len(coords)
                        assert all(abs(a-(ox if k%2==0 else oy)-b-(dx if k%2==0 else dy))<=1e-6
                                   for k,(a,b) in enumerate(zip(actual,coords)))
                actual=scene()
                reset_origin()
                release()
                drain()
                press()
                drain()  # Clear hover in both comparisons.
                compare(actual,scene())
                release()
                drain()
            values=sorted(s['wall_ms'] for s in samples[1:])
            row=dict(method=method,round=repeat+1,samples=samples,
                     median_ms=statistics.median(values),p95_ms=values[ceil(.95*len(values))-1],
                     max_ms=max(values),final_scene_equal=True,all_step_coords_equal=True)
            rows.append(row)
            print('native probe',method,repeat+1,round(row['median_ms'],3),flush=True)
    reset_origin()
    c.configure(scrollregion='',xscrollincrement=0,yscrollincrement=0,confine=True)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-root", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--steps", type=int, default=21,
                        help="First motion plus at least twenty sustained samples")
    parser.add_argument("--interactive", action="store_true",
                        help="Leave the prepared preview open for real pointer observation")
    parser.add_argument("--profile", action="store_true",
                        help="Profile ten extra coverage-safe updates after measured groups")
    parser.add_argument("--native-probe", action="store_true",
                        help="Current version only: compare native pan methods without product changes")
    parser.add_argument("--native-input-probe", action="store_true",
                        help="Compare direct handlers with Tk Button-2 event dispatch")
    parser.add_argument("--native-pick-probe", action="store_true",
                        help="Ablate native item picking while preserving explicit visible styles")
    parser.add_argument("--measurement-probe", action="store_true",
                        help="Compare minimal, legacy counters, and native events; trace setup/first step")
    parser.add_argument("--reverse-probe-order", action="store_true",
                        help="Reverse the measurement probe order in alternating process pairs")
    parser.add_argument("--event-work-probe", action="store_true",
                        help="Separate timer, idle, and remaining Tk work without product changes")
    parser.add_argument("--native-display-probe", action="store_true",
                        help="Compare identical standalone native Canvas display with an empty control")
    parser.add_argument("--cursor-control-probe", action="store_true",
                        help="Alternate Canvas/Frame cursor in the same current Dialog process")
    parser.add_argument("--prepared-probe", action="store_true",
                        help="Tool-only bounded region candidates; never enables a product mode")
    parser.add_argument("--verify-prepared", action="store_true",
                        help="Separate diagnostic pass: compare every step with an unmapped normal Canvas")
    parser.add_argument("--product-pan-probe", action="store_true",
                        help="Measure the unchanged selected product handlers on all fixed paths")
    parser.add_argument("--native-content-probe", action="store_true",
                        help="Diagnostic clones only: separate text, rotation and dashed-line native costs")
    parser.add_argument("--scheduler-probe", action="store_true",
                        help="Compare positive pan timer delays with native events and continuous input")
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parents[1]
    module_root = args.module_root.resolve()
    sys.path[:0] = [str(module_root), str(project_root)]
    import tkinter as tk
    from dxf_import.dialog import DXFImportDialog
    from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
    from dxf_import.review_workflow import DXFReviewWorkflow

    logging.getLogger("ezdxf").setLevel(logging.ERROR)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    root.withdraw()
    errors: list[str] = []
    root.report_callback_exception = lambda *exc: errors.append(str(exc))

    def drain() -> None:
        # Deliberately outside production handlers; includes Tk events/paint.
        root.update()
        if errors:
            raise AssertionError(errors)

    def clock(action):
        wall, cpu = time.perf_counter(), time.process_time()
        action()
        return {"wall_ms": (time.perf_counter() - wall) * 1000,
                "cpu_ms": (time.process_time() - cpu) * 1000}

    report = {"module_root": str(module_root), "source": str(args.source.resolve()),
              "source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
              "python": sys.version, "platform": platform.platform(), "groups": [],
              "source_hashes": {name: hashlib.sha256((module_root / name).read_bytes()).hexdigest()
                                for name in ("dxf_import/dialog.py", "dxf_import/preview.py")}}
    report['tool_hashes'] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                            for path in (Path(__file__), Path(__file__).with_name('dxf_preview_pan_measurements.py'),
                                         Path(__file__).with_name('dxf_preview_pan_prepared_probe.py'),
                                         Path(__file__).with_name('dxf_preview_pan_native_content.py'),
                                         Path(__file__).with_name('dxf_preview_pan_scheduler_probe.py'))}
    for path in (module_root/'dxf_import/preview_pan.py',
                 project_root/'bracing_optimizer/presentation/cad_view_interaction.py'):
        if path.exists():
            report['source_hashes'][str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    report['occlusion'] = 'not measured; Tk mapped/viewable flags recorded separately'
    dialog = None
    try:
        print("Preparing", module_root, flush=True)
        setup = {}
        started = time.perf_counter()
        importer = DXFImporter(args.source).read()
        print("DXF read", round(time.perf_counter()-started, 3), "seconds", flush=True)
        roles = {layer: DXFImportDialog.USE_TO_ROLE[Y1A_LAYER_MAPPING[layer]]
                 if layer in Y1A_LAYER_MAPPING else "ignore" for layer in importer.layer_names}
        workflow = DXFReviewWorkflow(importer, args.source,
                                     support_design_enabled=True, support_design_version=2)
        workflow.recognize(roles)
        print("Recognition ready", round(time.perf_counter()-started, 3), "seconds", flush=True)
        setup["read_and_recognize_ms"] = (time.perf_counter() - started) * 1000
        with patch.object(DXFImportDialog, "_ui_state_path", return_value=args.output.with_suffix(".ui.json")):
            setup_measurements = None
            setup_stack = ExitStack()
            unmeasured_drain = drain
            if args.measurement_probe or args.event_work_probe or args.product_pan_probe:
                from dxf_preview_pan_measurements import SetupMeasurements
                setup_measurements = SetupMeasurements()
                setup_measurements.install(setup_stack, DXFImportDialog, DXFImporter, DXFReviewWorkflow)
                drain = setup_measurements.wrap('Tk.drain', drain)
            started = time.perf_counter()
            dialog = DXFImportDialog(root, args.source,
                                    initial_state=workflow.serialize_review_state(),
                                    initial_world_result=workflow.world_result,
                                    resume_review=True, support_design_enabled=True,
                                    support_design_version=2)
            dialog._open_preview_window()
            drain()
            print("Preview mapped", flush=True)
            dialog.preview_window.geometry("1100x800+80+80")
            drain()
            for _ in range(4):
                dx, dy = 1000 - dialog.canvas.winfo_width(), 600 - dialog.canvas.winfo_height()
                if not dx and not dy:
                    break
                dialog.preview_window.geometry(
                    f"{dialog.preview_window.winfo_width()+dx}x{dialog.preview_window.winfo_height()+dy}+80+80")
                drain()
            assert (dialog.canvas.winfo_width(), dialog.canvas.winfo_height()) == (1000, 600)
            setup["cached_dialog_to_ready_ms"] = (time.perf_counter() - started) * 1000
            setup_stack.close()
            drain = unmeasured_drain
            if setup_measurements is not None:
                report['setup_trace'] = setup_measurements.rows
            report.update(setup=setup, tk=str(root.tk.call("info", "patchlevel")),
                          scaling=float(root.tk.call("tk", "scaling")), canvas=[1000, 600],
                          ready_memory=memory_bytes())
            baseline = (311265.31840565265, 454552.80769001367,
                        -750259.3858663574, -670373.4405131295)
            report["bounds"] = baseline
            report["display_state"] = {
                "roles": dialog._role_visibility_snapshot(),
                "source": dialog.show_source_var.get(),
                "elevation": repr(dialog.preview_elevation_filter),
                "selected_component": dialog.selection_state.selected_component_id,
                "mode": dialog.selection_state.mode,
                "source_geometry": len(dialog.result.source_geometry),
                "source_texts": len(dialog.result.source_texts),
            }

            def assert_applied(expected) -> None:
                assert expected is not None, "gesture ended before target delivery"
                scale = dialog.preview_viewport.scale
                assert all(abs(a-b)*scale <= 1e-6
                           for a,b in zip(dialog.preview_view_bounds, expected)), (
                               dialog.preview_view_bounds, expected)
            if args.interactive:
                dialog.preview_view_bounds = baseline
                dialog.preview_fit_all = False
                dialog._draw_preview()
                drain()
                print("INTERACTIVE_READY", flush=True)
                root.mainloop()
                return
            formal = json.dumps(dialog.review_workflow.serialize_review_state(), sort_keys=True)
            if args.prepared_probe or args.product_pan_probe:
                from dxf_preview_pan_prepared_probe import prepared_probe
                report['prepared_probe'] = prepared_probe(dialog, root, drain, clock, baseline,
                    memory_bytes, rounds=args.rounds, verify_each=args.verify_prepared,
                    product_only=args.product_pan_probe)
                report['formal_state_equal'] = formal == json.dumps(
                    dialog.review_workflow.serialize_review_state(), sort_keys=True)
                assert report['formal_state_equal']
                report['callback_errors'] = errors
                if args.product_pan_probe:
                    report['product_preparation'] = dict(
                        margin=getattr(dialog, 'PREVIEW_PAN_PREPARE_MARGIN', 0.),
                        max_items=getattr(dialog, 'PREVIEW_PAN_PREPARE_MAX_ITEMS', None),
                        max_ratio=getattr(dialog, 'PREVIEW_PAN_PREPARE_MAX_RATIO', None))
                else:
                    report['prepared_limits'] = dict(margins=[0., .1, .25], items=5000,
                                                    normal_item_factor=4, extra_working_set_mib=32)
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                return
            if args.cursor_control_probe:
                from dxf_preview_pan_measurements import reliability_probe
                assert hasattr(dialog, '_set_preview_cursor')
                report['cursor_control_probe'] = []
                for repeat in range(args.rounds):
                    rows = reliability_probe(dialog, drain, clock, baseline, steps=args.steps,
                        reverse=bool(repeat % 2), methods=('canvas_cursor', 'frame_cursor'))
                    for row in rows:
                        row['round'] = repeat+1
                    report['cursor_control_probe'].extend(rows)
                report['formal_state_equal'] = formal == json.dumps(
                    dialog.review_workflow.serialize_review_state(), sort_keys=True)
                assert report['formal_state_equal']
                report['callback_errors'] = errors
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                return
            if args.scheduler_probe:
                from dxf_preview_pan_scheduler_probe import scheduler_probe
                report['scheduler_probe'] = scheduler_probe(
                    dialog,root,drain,clock,baseline,rounds=args.rounds,steps=args.steps,
                    reverse=args.reverse_probe_order)
                report['formal_state_equal'] = formal == json.dumps(
                    dialog.review_workflow.serialize_review_state(),sort_keys=True)
                assert report['formal_state_equal']
                report['callback_errors'] = errors
                args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
                return
            if args.native_content_probe:
                from dxf_preview_pan_native_content import native_content_probe
                dialog.preview_view_bounds = baseline
                dialog.preview_fit_all = False
                dialog._draw_preview()
                drain()
                report['native_content_probe'] = native_content_probe(
                    dialog, root, drain, clock, rounds=args.rounds, steps=args.steps)
                report['formal_state_equal'] = formal == json.dumps(
                    dialog.review_workflow.serialize_review_state(), sort_keys=True)
                assert report['formal_state_equal']
                report['callback_errors'] = errors
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                return
            if args.native_display_probe:
                from dxf_preview_pan_measurements import native_display_probe
                dialog.preview_view_bounds = baseline
                dialog.preview_fit_all = False
                dialog._draw_preview()
                drain()
                report['native_display_probe'] = native_display_probe(
                    dialog, root, drain, clock, rounds=args.rounds, steps=args.steps)
                report['formal_state_equal'] = formal == json.dumps(
                    dialog.review_workflow.serialize_review_state(), sort_keys=True)
                assert report['formal_state_equal']
                report['callback_errors'] = errors
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                return
            if args.event_work_probe:
                from dxf_preview_pan_measurements import event_work_probe
                report['event_work_probe'] = event_work_probe(
                    dialog, root, drain, clock, baseline, rounds=args.rounds, steps=args.steps)
                report['formal_state_equal'] = formal == json.dumps(
                    dialog.review_workflow.serialize_review_state(), sort_keys=True)
                assert report['formal_state_equal']
                report['callback_errors'] = errors
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                return
            if args.measurement_probe:
                from dxf_preview_pan_measurements import reliability_probe
                report['measurement_probe'] = reliability_probe(
                    dialog, drain, clock, baseline, steps=args.steps, reverse=args.reverse_probe_order)
                report['formal_state_equal'] = formal == json.dumps(
                    dialog.review_workflow.serialize_review_state(), sort_keys=True)
                assert report['formal_state_equal']
                report['callback_errors'] = errors
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                return
            if args.native_probe or args.native_input_probe or args.native_pick_probe:
                assert hasattr(dialog,'_pan_gesture'), '--native-probe requires the M1 version'
                methods=(('move','disabled') if args.native_pick_probe else
                         ('move','events') if args.native_input_probe else ('move','move_all','scroll'))
                report['native_probe']=native_pan_probe(dialog,drain,clock,baseline,methods)
                report['formal_state_equal']=formal==json.dumps(dialog.review_workflow.serialize_review_state(),sort_keys=True)
                assert report['formal_state_equal']
                report['callback_errors']=errors
                args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
                return
            groups = {"sustained": (1.0, 2, 1, args.steps),
                      "recenter": (4.0, 24, 8, 3),
                      "dense_crossing": (8.0, 80, 24, 3),
                      "large_jump": (4.0, 1200, 300, 3)}
            for repeat in range(args.rounds):
                for group, (zoom, step_x, step_y, steps) in groups.items():
                    cx, cy = (baseline[0]+baseline[1])/2, (baseline[2]+baseline[3])/2
                    sx, sy = (baseline[1]-baseline[0])/zoom/2, (baseline[3]-baseline[2])/zoom/2
                    dialog.preview_view_bounds = (cx-sx, cx+sx, cy-sy, cy+sy)
                    dialog.preview_fit_all = False
                    dialog._draw_preview()
                    drain()
                    before_full = dialog.performance_diagnostics.full_scene_rebuilds
                    calls = {name: 0 for name in ("create_line", "create_text", "create_oval",
                                                  "create_rectangle", "delete", "itemconfigure", "move")}
                    with ExitStack() as stack:
                        for name in calls:
                            original = getattr(dialog.canvas, name)
                            def counted(*a, _name=name, _original=original, **kw):
                                calls[_name] += 1
                                return _original(*a, **kw)
                            stack.enter_context(patch.object(dialog.canvas, name, counted))
                        peak = len(dialog.canvas.find_all())  # Instrumentation, before press.
                        pressed_at = time.perf_counter()
                        press = clock(lambda: dialog._start_canvas_pan(SimpleNamespace(x=200, y=200)))
                        press_drain = clock(drain)
                        samples = []
                        for i in range(1, steps+1):
                            time.sleep(1/60)
                            before = dialog.performance_diagnostics.full_scene_rebuilds
                            before_updates = getattr(dialog.performance_diagnostics, "pan_updates", 0)
                            event = SimpleNamespace(x=200+i*step_x, y=200+i*step_y)
                            scale = dialog.preview_viewport.scale
                            expected = dialog.preview_interaction.pan_to(
                                (float(event.x),float(event.y)), (scale,scale), y_axis_screen_down=True)
                            handler = clock(lambda: dialog._drag_canvas_pan(event))
                            # Timer-driven pan is allowed to coalesce. Wait while
                            # processing ordinary Tk events, never inside a handler.
                            def settle():
                                drain()
                                while dialog.render_scheduler.pending:
                                    time.sleep(.001)
                                    drain()
                            event_drain = clock(settle)
                            assert_applied(expected)
                            samples.append(dict(handler=handler, event_drain_ms=event_drain['wall_ms'],
                                                event_drain_cpu_ms=event_drain['cpu_ms'],
                                                applied_bounds=dialog.preview_view_bounds,
                                                since_press_ms=(time.perf_counter()-pressed_at)*1000,
                                                pan_updates=getattr(dialog.performance_diagnostics, "pan_updates", 0)-before_updates,
                                                phases_ms=dict(dialog.performance_diagnostics.last_update_ms),
                                                full_rebuilds=dialog.performance_diagnostics.full_scene_rebuilds-before))
                            peak = max(peak, len(dialog.canvas.find_all()))
                        final_event = SimpleNamespace(x=200+steps*step_x+3, y=200+steps*step_y+2)
                        before_release = dialog.performance_diagnostics.full_scene_rebuilds
                        scale = dialog.preview_viewport.scale
                        final_expected = (dialog.preview_interaction.pan_to(
                            (float(final_event.x),float(final_event.y)),(scale,scale),y_axis_screen_down=True)
                            if hasattr(dialog, "_pan_gesture") else dialog.preview_view_bounds)
                        release = clock(lambda: (dialog._end_canvas_pan(final_event), settle()))
                        assert_applied(final_expected)
                        release_full = dialog.performance_diagnostics.full_scene_rebuilds-before_release
                    entry = dict(group=group, round=repeat+1, zoom=zoom, step=[step_x,step_y],
                                 samples=samples, press=press, press_drain=press_drain, release=release,
                                 release_full_rebuilds=release_full,
                                 full_rebuilds=dialog.performance_diagnostics.full_scene_rebuilds-before_full,
                                 native_calls=calls, peak_items=peak, memory=memory_bytes(),
                                 final_bounds=dialog.preview_view_bounds)
                    report["groups"].append(entry)
                    totals = [s["handler"]["wall_ms"]+s["event_drain_ms"] for s in samples]
                    print(group, repeat+1, "median_ms", round(statistics.median(totals), 3),
                          "full", entry["full_rebuilds"], flush=True)
                    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            if hasattr(dialog, "_pan_coverage"):
                from dxf_import.preview_pan import PanCoverage
                original_observe = PanCoverage.observe
                fact_probe = {"calls": 0, "culling_and_fact_ms": 0.0}
                def timed_observe(*a, **kw):
                    started = time.perf_counter()
                    try:
                        return original_observe(*a, **kw)
                    finally:
                        fact_probe["calls"] += 1
                        fact_probe["culling_and_fact_ms"] += (time.perf_counter()-started)*1000
                with patch.object(PanCoverage, "observe", timed_observe):
                    fact_probe["full_redraw"] = clock(lambda: (dialog._draw_preview(), settle()))
                fact_probe["facts"] = len(dialog._pan_coverage.facts)
                report["fact_capture_probe"] = fact_probe
            if args.profile:
                import cProfile
                import pstats
                dialog.preview_view_bounds = baseline
                dialog._draw_preview()
                settle()
                dialog._start_canvas_pan(SimpleNamespace(x=200,y=200))
                drain()  # Cursor work reported separately, outside this probe.
                before = dialog.performance_diagnostics.full_scene_rebuilds
                profiler = cProfile.Profile()
                profiler.enable()
                for i in range(1,11):
                    time.sleep(1/60)
                    dialog._drag_canvas_pan(SimpleNamespace(x=200+2*i,y=200+i))
                    settle()
                profiler.disable()
                expected_full = 0 if hasattr(dialog, "_pan_gesture") else 10
                assert dialog.performance_diagnostics.full_scene_rebuilds-before == expected_full
                profiler.dump_stats(str(args.output.with_suffix('.prof')))
                stats = pstats.Stats(profiler).stats
                def entry(key, value):
                    filename,line,function = key
                    return dict(file=filename,line=line,function=function,calls=value[1],
                                self_ms=value[2]*1000,cumulative_ms=value[3]*1000)
                top = sorted(stats.items(),key=lambda pair:pair[1][2],reverse=True)[:15]
                tk_callers = [entry(caller,value) for key,values in stats.items()
                              if "method 'call' of '_tkinter.tkapp'" in key[2]
                              for caller,value in values[4].items()]
                report['pan_profile'] = dict(steps=10,top=[entry(k,v) for k,v in top],
                                             tk_callers=tk_callers)
                dialog._end_canvas_pan()
                settle()
                # A separate crop/rebuild probe distinguishes metadata allocation,
                # Python rendering and Tk work; it is not part of the paired samples.
                import gc
                gc_events, gc_started = [], {}
                phase = ['prepare']
                def gc_event(event, info):
                    generation = info['generation']
                    if event == 'start':
                        gc_started[generation] = time.perf_counter()
                    elif generation in gc_started:
                        gc_events.append(dict(phase=phase[0],generation=generation,
                            wall_ms=(time.perf_counter()-gc_started.pop(generation))*1000))
                gc.callbacks.append(gc_event)
                try:
                    cx,cy = (baseline[0]+baseline[1])/2,(baseline[2]+baseline[3])/2
                    sx,sy = (baseline[1]-baseline[0])/8,(baseline[3]-baseline[2])/8
                    dialog.preview_view_bounds=(cx-sx,cx+sx,cy-sy,cy+sy)
                    dialog._draw_preview()
                    settle()
                    dialog._start_canvas_pan(SimpleNamespace(x=200,y=200))
                    drain()
                    rebuild_profiler=cProfile.Profile()
                    rebuild_samples=[]
                    rebuild_profiler.enable()
                    for i in range(1,4):
                        phase[0]=f'motion-{i}'
                        time.sleep(1/60)
                        rebuild_samples.append(clock(lambda i=i:(
                            dialog._drag_canvas_pan(SimpleNamespace(x=200+24*i,y=200+8*i)),settle())))
                    rebuild_profiler.disable()
                    rebuild_profiler.dump_stats(str(args.output.with_suffix('.recenter.prof')))
                    rebuild_stats=pstats.Stats(rebuild_profiler).stats
                    top=sorted(rebuild_stats.items(),key=lambda pair:pair[1][2],reverse=True)[:15]
                    report['recenter_profile']=dict(samples=rebuild_samples,gc=gc_events,
                        top=[entry(k,v) for k,v in top])
                    dialog._end_canvas_pan()
                    settle()
                finally:
                    gc.callbacks.remove(gc_event)
            # Burst/release queued ahead of a pan flush: last release must win.
            dialog._start_canvas_pan(SimpleNamespace(x=200,y=200))
            for i in range(1,31):
                dialog._drag_canvas_pan(SimpleNamespace(x=200+i,y=200+i))
            dialog._end_canvas_pan(SimpleNamespace(x=240,y=245))
            drain()
            while dialog.render_scheduler.pending:
                time.sleep(.001)
                drain()
            report["formal_state_equal"] = formal == json.dumps(dialog.review_workflow.serialize_review_state(), sort_keys=True)
            assert report["formal_state_equal"]
            report["callback_errors"] = errors
            args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
