"""Resource/lifecycle/fault gates, excluded from all performance comparisons."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
import threading
from types import SimpleNamespace
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(project/'tests'), str(project)]
    from test_dxf_preview_pan_gui import NativePanTests
    from dxf_preview_image_cache_experiment import ManagedImageExperiment
    from dxf_preview_pan_measurements import native_scene, assert_scene_equal, hit_records, assert_hits_equal
    from probe_dxf_preview_image_cache import OwnWindowCapture
    from benchmark_dxf_preview_pan import memory_bytes
    report = dict(disposition='in_progress', rows=[],
        tool_hashes={name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in (Path(__file__).name, 'dxf_preview_image_cache_experiment.py',
                         'probe_dxf_preview_image_cache.py')})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    NativePanTests.setUpClass()
    case = NativePanTests()
    case.setUp()
    d, root = case.d, case.root
    d.PREVIEW_PAN_PREPARE_MARGIN = .1
    main_thread = threading.get_ident()
    depth = 0
    maximum_depth = 0
    original_update = root.update

    def update():
        nonlocal depth, maximum_depth
        assert depth == 0, 'nested root.update'
        depth += 1
        maximum_depth = max(maximum_depth, depth)
        try:
            return original_update()
        finally:
            depth -= 1

    def on_main(function):
        def call(*args, **kwargs):
            assert threading.get_ident() == main_thread, function.__name__
            return function(*args, **kwargs)
        return call

    capture = OwnWindowCapture()
    try:
        try:
            capture.check(0)
        except ValueError:
            report['invalid_hwnd_rejected'] = True
        else:
            raise AssertionError('invalid HWND accepted')
        with ExitStack() as stack:
            stack.enter_context(patch.object(root, 'update', update))
            for cls, name in ((case.tk.Canvas, '_create'), (case.tk.Canvas, 'move'),
                (case.tk.Canvas, 'itemconfigure'), (case.tk.Canvas, 'delete'),
                (case.tk.BaseWidget, 'destroy'), (case.tk.PhotoImage, '__init__')):
                stack.enter_context(patch.object(cls, name, on_main(getattr(cls, name))))
            base_images = set(root.tk.call('image', 'names'))
            with ManagedImageExperiment(d, root, case.pump, memory_bytes) as managed:
                d.preview_view_bounds = (-1., 11., -2., 10.)
                d._draw_preview()
                managed.drain()
                for step in range(35):
                    if step == 5:
                        report['after_warmup'] = dict(resources=capture.resources(), memory=memory_bytes())
                    d._start_canvas_pan(SimpleNamespace(x=200, y=200))
                    d._drag_canvas_pan(SimpleNamespace(x=202, y=201))
                    managed.drain()
                    d._end_canvas_pan()
                    managed.drain()
                    extra_images = set(root.tk.call('image', 'names'))-base_images
                    assert len(extra_images) == 1, extra_images
                    assert managed.cache.photo is not None
                    assert all(row['accepted'] for row in managed.preparations)
                    report['rows'].append(dict(step=step+1, resources=capture.resources(),
                        memory=memory_bytes(), retained_extra_tk_images=len(extra_images),
                        clone_items=0 if managed.cache.canvas is None else len(managed.cache.canvas.find_all()),
                        source_items=len(d.canvas.find_all())))
                report['after_repeats'] = dict(resources=capture.resources(), memory=memory_bytes())
                before, after = report['after_warmup']['resources'], report['after_repeats']['resources']
                assert after['gdi'] <= before['gdi'] and after['user'] <= before['user'], (before, after)
            assert set(root.tk.call('image', 'names')) == base_images
            report['after_context'] = dict(resources=capture.resources(), memory=memory_bytes(),
                                          extra_tk_images=0)
            # Fault injection checks fallback/restoration, not real resource usage.
            for fault in ('memory_budget', 'capture_failure'):
                d._draw_preview()
                case.pump()
                expected_scene, expected_hits = native_scene(d.canvas), hit_records(d)
                with ExitStack() as faults:
                    if fault == 'memory_budget':
                        values = iter((dict(working_set=0), dict(working_set=33*1024*1024)))
                        memory = lambda: next(values)
                    else:
                        memory = memory_bytes
                    with ManagedImageExperiment(d, root, case.pump, memory) as managed:
                        if fault == 'capture_failure':
                            faults.enter_context(patch.object(managed.cache.capture, 'print_window',
                                                             side_effect=OSError('injected failure')))
                        d._draw_preview()
                        managed.drain()
                        assert managed.preparations[-1]['accepted'] is False
                        assert managed.cache.photo is None and managed.cache.window is None
                        case.pump()
                        assert_scene_equal(native_scene(d.canvas), expected_scene)
                        assert_hits_equal(hit_records(d), expected_hits)
                        report[fault] = dict(rejected=True, native_restored=True,
                                             preparation=managed.preparations[-1])
            report.update(main_thread_mutations=True, max_update_depth=maximum_depth,
                          callback_errors=list(map(str, case.errors)), disposition='resource_pass')
    except Exception as exc:
        report.update(disposition='resource_rejected', error=repr(exc))
        raise
    finally:
        case.tearDown()
        NativePanTests.tearDownClass()
        args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(report['disposition'], report['after_warmup']['resources'],
          report['after_repeats']['resources'], flush=True)


if __name__ == '__main__':
    main()
