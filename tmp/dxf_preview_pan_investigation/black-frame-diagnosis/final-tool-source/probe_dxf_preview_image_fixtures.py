"""Isolated image-cache pixel/hit/tool matrix using existing native fixtures."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import weakref
from types import SimpleNamespace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root_path = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root_path/'tests'), str(root_path)]
    import dxf_preview_image_cache_experiment as experiment
    from test_dxf_preview_pan_gui import NativePanTests
    from dxf_import.models import SourceGeometry, SourceText
    from dxf_import.preview_visibility import ElevationFilter
    from benchmark_dxf_preview_pan import memory_bytes
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    report = dict(rows=rows, lifecycle=[], disposition='in_progress',
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        experiment_sha256=hashlib.sha256(Path(experiment.__file__).read_bytes()).hexdigest(),
        timing_gate='not_run')
    NativePanTests.setUpClass()
    try:
        configurations = [(f'{mode}-{elevation}', mode, elevation, 'normal')
            for mode in ('idle', 'pick_start', 'pick_end')
            for elevation in ('all', 'exact', 'unset')]
        configurations += [(name, 'idle', 'all', name) for name in
                           ('source-hidden-focused', 'role-hidden', 'waler', 'corner')]
        for name, mode, elevation, extra in configurations:
            case = NativePanTests()
            case.setUp()
            try:
                d = case.d
                d.PREVIEW_PAN_PREPARE_MARGIN = .1
                d.result.source_geometry += (SourceGeometry('beam', 'ERR', ((2., 11.), (8., 11.)), False),)
                d.result.source_texts += (SourceText('beam', 'ERR', 'same handle', (4., 11.5), 1.),)
                d.selection_state.mode = mode
                d.preview_elevation_filter = {'all': ElevationFilter(),
                    'exact': ElevationFilter('exact', -3500), 'unset': ElevationFilter('unset')}[elevation]
                if extra == 'source-hidden-focused':
                    d.show_source_var.set(False)
                    d.focus_handles = {'ERR'}
                elif extra == 'role-hidden':
                    for var in d.role_visibility_vars.values():
                        var.set(False)
                elif extra == 'waler':
                    d.waler_adjustment_preview_plan = SimpleNamespace(new_waler=d.result.walers[0],
                        strut_changes=(), brace_changes=(), corner_brace_changes=())
                elif extra == 'corner':
                    d.corner_brace_repair_plan = SimpleNamespace(residual_segments=(((0., 1.), (9., 1.)),))
                    candidate = SimpleNamespace(world_start=(1., 1.), world_end=(8., 2.), positional_anchor=(1., 1.))
                    d._selected_corner_brace_repair_candidate = lambda: candidate
                directory = args.output/name
                directory.mkdir(parents=True, exist_ok=True)
                experiment.OUTPUT_DIRECTORY = str(directory)
                value = experiment.continuous_gate(d, case.root, case.pump,
                    (-1., 11., -2., 10.), directory, paths={
                        'integer-mask-reverse': (1., [(2, 1), (4, 2), (0, 0), (24, 8),
                                                     (0, 60), (0, 120), (-24, -8), (0, 0)]),
                        'fractional': (1., [(.5, .5)]),
                        'large': (1., [(1200, 300)]),
                    }, managed=True, memory=memory_bytes)
                rows.append(dict(configuration=name, result=value))
                print('FIXTURE', name, value['disposition'], flush=True)
                if value['disposition'] != 'continuous_pass':
                    report['disposition'] = 'fixture_rejected'
                    return
            finally:
                case.tearDown()
        for operation in ('hide', 'resize', 'zoom', 'replace', 'destroy'):
            case = NativePanTests()
            case.setUp()
            try:
                d = case.d
                d.PREVIEW_PAN_PREPARE_MARGIN = .1
                with experiment.ManagedImageExperiment(d, case.root, case.pump, memory_bytes) as managed:
                    d.preview_view_bounds = (-1., 11., -2., 10.)
                    d._draw_preview()
                    managed.drain()
                    assert managed.cache.photo is not None, managed.preparations
                    photo = weakref.ref(managed.cache.photo)
                    photo_name = str(managed.cache.photo)
                    old_window = managed.cache.window
                    d._start_canvas_pan(SimpleNamespace(x=200, y=200))
                    d._drag_canvas_pan(SimpleNamespace(x=205, y=202))
                    if operation == 'hide':
                        d._hide_preview_window()
                    elif operation == 'resize':
                        d.preview_window.geometry('730x510+220+80')
                    elif operation == 'zoom':
                        d._on_canvas_mousewheel(SimpleNamespace(x=300, y=250, delta=120))
                    elif operation == 'replace':
                        d._create_preview_canvas(d.preview_window)
                    else:
                        d.preview_window.destroy()
                    managed.drain()
                    released = photo() is None and photo_name not in case.root.tk.call('image', 'names')
                    assert released and (old_window is None or not old_window.winfo_exists()), operation
                    assert not d.preview_interaction.pan_active, operation
                    assert not d.render_scheduler.pending, operation
                    report['lifecycle'].append(dict(operation=operation, old_photo_released=released,
                        old_surface_destroyed=True, new_cache=managed.cache.photo is not None,
                        callback_errors=list(map(str, case.errors))))
                assert managed.cache.photo is None and managed.cache.window is None
            finally:
                case.tearDown()
        report['disposition'] = 'fixture_pass'
    finally:
        NativePanTests.tearDownClass()
        (args.output/'fixtures.json').write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
