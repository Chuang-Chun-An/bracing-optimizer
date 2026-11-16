"""Diagnostic study of the existing displayed Canvas, never an image-pan mode.

Captures only owned HWNDs; no desktop capture, offscreen clone or image install.
All drains are external test orchestration, never production input callbacks.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
import os
from pathlib import Path
import sys

from PIL import Image, ImageChops

from investigate_dxf_preview_capture import PairedCapture, pattern, sha


ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ('dxf_import/dialog.py', 'dxf_import/preview.py', 'dxf_import/preview_pan.py')


def hashes() -> dict:
    paths = (*PRODUCT, 'tools/dxf_preview_image_cache_experiment.py',
             'tools/investigate_dxf_displayed_cache.py',
             'tools/investigate_dxf_preview_capture.py', 'tools/probe_dxf_preview_image_cache.py')
    return {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in paths}


def native(canvas) -> list:
    """Include hidden items and states; ignore transient Tk current tagging."""
    return [(item, canvas.type(item), canvas.coords(item),
             {key: value[-1] for key, value in canvas.itemconfigure(item).items() if key != 'tags'},
             tuple(tag for tag in canvas.gettags(item) if tag != 'current'))
            for item in canvas.find_all()]


def capture_image(capture, canvas):
    first, image, details = capture.paired(canvas.winfo_id())
    first.close()  # The pre-flush diagnostic snapshot is never presented.
    if not details['api_success'] or not details['gdi_flush_success']:
        image.close()
        raise RuntimeError(details)
    return image, details


@contextmanager
def hidden_layer(canvas, items, drain):
    states = {item: canvas.itemcget(item, 'state') for item in items}
    try:
        for item in states:
            canvas.itemconfigure(item, state='hidden')
        yield states
    finally:
        if canvas.winfo_exists():
            for item, state in states.items():
                if canvas.type(item):
                    canvas.itemconfigure(item, state=state)
            drain()


def synthetic(output: Path, count: int, reverse: bool) -> dict:
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda *args: errors.append(str(args))
    width, height = 840, 600
    window = tk.Toplevel(root)
    window.overrideredirect(True)
    window.geometry(f'{width}x{height}+0+0')
    canvas = tk.Canvas(window, background='white', borderwidth=0, highlightthickness=0)
    canvas.pack(fill='both', expand=True)
    cover = tk.Toplevel(root)
    cover.overrideredirect(True)
    cover.geometry(f'{width}x{height}+0+0')
    tk.Canvas(cover, background='#ff00ff', borderwidth=0, highlightthickness=0).pack(fill='both', expand=True)
    capture = PairedCapture()
    report = dict(pid=os.getpid(), reverse=reverse, repetitions=count, rows=[],
                  callback_errors=errors, disposition='diagnostic_only', hashes=hashes())
    saved = set()
    root.update()
    assert (canvas.winfo_width(), canvas.winfo_height()) == (width, height)
    report['resources_before'] = capture.resources()

    def compare(stage, expected, frame, covered, barrier):
        fence = {}
        if barrier == 'gdi_dwm':
            fence = dict(source_gdi_success=bool(capture.gdi.GdiFlush()),
                         source_dwm_hresult=capture.dwm.DwmFlush())
        image, details = capture_image(capture, canvas)
        difference = ImageChops.difference(image, expected)
        row = dict(stage=stage, frame=frame, covered=covered, barrier=barrier, equal=difference.getbbox() is None,
                   expected_sha256=sha(expected), actual_sha256=sha(image),
                   expected_independent=True, extrema=image.getextrema(), **fence, **details)
        report['rows'].append(row)
        key = stage+'-'+barrier
        if not row['equal'] and key not in saved:
            image.save(output/(key+'-actual.png'))
            expected.save(output/(key+'-expected.png'))
            saved.add(key)
        difference.close()
        image.close()
        return row

    try:
        variants = (True, False) if reverse else (False, True)
        barriers = ('gdi_dwm', 'none') if reverse else ('none', 'gdi_dwm')
        for covered, barrier in ((v, b) for v in variants for b in barriers):
            (cover.lift(window) if covered else cover.lower(window))
            for iteration in range(count):
                frame = len(report['rows'])+1
                expected = pattern(canvas, frame, width, height, empty=iteration % 5 == 0)
                panel = canvas.create_rectangle(10, 10, 305, 72, fill='white', outline='', tags='fixed')
                composite = expected.copy()
                composite.paste((255, 255, 255), (10, 10, 305, 72))
                root.update()
                compare('composite', composite, frame, covered, barrier)
                before = native(canvas)
                with hidden_layer(canvas, [panel], root.update):
                    # A negative control: do not assert that changing Tk state
                    # has already completed native painting.
                    compare('world_without_drain_control', expected, frame, covered, barrier)
                    root.update()
                    compare('world_after_drain', expected, frame, covered, barrier)
                assert native(canvas) == before
                compare('restored', composite, frame, covered, barrier)
                expected.close()
                composite.close()
            print('SYNTHETIC', 'covered' if covered else 'exposed', barrier, count, flush=True)

        # Two distinct worlds can yield exactly the same composite screenshot.
        # This is a full-frame equality proof, not sparse-marker validation.
        composites, worlds, expected_composites, expected_worlds = [], [], [], []
        for color, rgb in (('#ff0000', (255, 0, 0)), ('#0000ff', (0, 0, 255))):
            canvas.delete('all')
            canvas.configure(background='white')
            canvas.create_rectangle(20, 20, 80, 60, fill=color, outline='', tags='world')
            panel = canvas.create_rectangle(10, 10, 305, 72, fill='white', outline='', tags='fixed')
            expected = Image.new('RGB', (width, height), 'white')
            expected_composites.append(sha(expected))
            expected.paste(rgb, (20, 20, 80, 60))
            expected_worlds.append(sha(expected))
            expected.save(output/(color[1:]+'-world-expected.png'))
            expected.close()
            root.update()
            image, _ = capture_image(capture, canvas)
            composites.append(sha(image))
            image.save(output/(color[1:]+'-composite.png'))
            image.close()
            before = native(canvas)
            try:
                with hidden_layer(canvas, [panel], root.update):
                    root.update()
                    image, _ = capture_image(capture, canvas)
                    worlds.append(sha(image))
                    image.save(output/(color[1:]+'-world.png'))
                    image.close()
                    raise ValueError('deliberate restore probe')
            except ValueError as exc:
                assert str(exc) == 'deliberate restore probe'
            assert native(canvas) == before
        report['occlusion_counterexample'] = dict(composites=composites, worlds=worlds,
            expected_composites=expected_composites, expected_worlds=expected_worlds,
            composite_captures_correct=composites == expected_composites,
            world_captures_correct=worlds == expected_worlds,
            equal_composites=composites[0] == composites[1], different_worlds=worlds[0] != worlds[1],
            exception_restore=True, interpretation='composite alone cannot recover the hidden world pixels')
        assert expected_composites[0] == expected_composites[1]
        assert expected_worlds[0] != expected_worlds[1]
        assert not errors
    finally:
        window.destroy()
        cover.destroy()
        root.update()
        report['resources_after'] = capture.resources()
        root.destroy()
    return report


def analyze_dialog(d, drain, output: Path, name: str) -> dict:
    from dxf_preview_pan_measurements import hit_records
    capture = PairedCapture()
    c = d.canvas
    fixed = set(c.find_withtag('coordinate_axis'))
    transient = {d.preview_scene.selection_items.get(key) for key in (
        'hovered_component', 'hovered_candidate', 'candidate_tooltip',
        'component_tooltip_bg', 'component_tooltip')}
    excluded = fixed | transient
    visible = [item for item in c.find_all() if item not in excluded and c.itemcget(item, 'state') != 'hidden']
    boxes = [(item, c.bbox(item)) for item in visible]
    width, height = c.winfo_width(), c.winfo_height()
    inset = int(float(c.cget('highlightthickness')))+int(float(c.cget('borderwidth')))
    clipped = [(item, box) for item, box in boxes if box is None or
               not (inset <= box[0] <= box[2] <= width-inset and inset <= box[1] <= box[3] <= height-inset)]
    before, hits = native(c), hit_records(d)
    bounds, scale = d.preview_view_bounds, d.preview_viewport.scale
    guard, coverage = d._preview_pan_scene_guard(), d._pan_coverage
    flags = getattr(coverage, 'flags', None)
    targets = []
    for dx, dy in ((0, 0), (.5, .5), (2, 1), (-2, -1), (24, 8), (1200, 300)):
        target = (bounds[0]-dx/scale, bounds[1]-dx/scale,
                  bounds[2]+dy/scale, bounds[3]+dy/scale)
        reasons = []
        if dx != round(dx) or dy != round(dy):
            reasons.append('fractional_pixel')
        if clipped:
            reasons.append('world_pixels_clipped_at_capture')
        if coverage is None or not coverage.covers(target):
            reasons.append('normal_coverage_insufficient')
        if flags is not None and tuple(group.fact.intersects(target) for group in coverage.groups) != flags:
            reasons.append('normal_culling_changed')
        # Even an empty list is only a necessary structural check, never a
        # generic screenshot validity certificate or an installation decision.
        targets.append(dict(delta=[dx, dy], structural_rejections=reasons,
                            capture_integrity_proven=False, installation_allowed=False))
    directory = output/name
    directory.mkdir(parents=True, exist_ok=True)
    full, _ = capture_image(capture, c)
    full.save(directory/'composite.png')
    world_sha = None
    try:
        for inject in (False, True):
            try:
                with hidden_layer(c, [item for item in excluded if item and c.type(item)], drain):
                    drain()
                    world, _ = capture_image(capture, c)
                    world_sha = sha(world)
                    if not inject:
                        world.save(directory/'world-only.png')
                    world.close()
                    if inject:
                        raise ValueError('deliberate restore probe')
            except ValueError as exc:
                assert inject and str(exc) == 'deliberate restore probe'
            assert native(c) == before, name+' native restore'
            assert hit_records(d) == hits, name+' hits restore'
            assert d.preview_view_bounds == bounds and d._pan_coverage is coverage
            assert d._preview_pan_scene_guard() == guard
        restored, _ = capture_image(capture, c)
        restored_equal = sha(full) == sha(restored)
        restored.save(directory/'restored.png')
        restored.close()
    finally:
        full.close()
    return dict(name=name, canvas=[width, height], border_inset=inset,
        fixed_items=len(fixed), world_items=len(visible), clipped_count=len(clipped), clipped=clipped,
        native_restore=True, hits_restore=True, exception_restore=True,
        hit_counts=list(map(len, hits)), composite_restored_equal=restored_equal,
        world_sha256=world_sha, world_only_extra_paint=True, targets=targets,
        qualification='structural diagnostic only; no image installed')


def fixtures(output: Path) -> dict:
    from types import SimpleNamespace
    sys.path[:0] = [str(ROOT/'tests'), str(ROOT)]
    from test_dxf_preview_pan_gui import NativePanTests
    from dxf_import.models import SourceGeometry, SourceText
    from dxf_import.preview_visibility import ElevationFilter
    configurations = [(f'{mode}-{elevation}', mode, elevation, 'normal')
        for mode in ('idle', 'pick_start', 'pick_end') for elevation in ('all', 'exact', 'unset')]
    configurations += [(name, 'idle', 'all', name) for name in
                       ('source-hidden-focused', 'role-hidden', 'waler', 'corner')]
    report = dict(pid=os.getpid(), disposition='diagnostic_only', hashes=hashes(), rows=[])
    NativePanTests.setUpClass()
    try:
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
                d.preview_view_bounds = (-1., 11., -2., 10.)
                d.preview_fit_all = False
                d._draw_preview()
                case.pump()
                model = copy.deepcopy(d.result)
                selection = copy.deepcopy(d.selection_state)
                row = analyze_dialog(d, case.pump, output, name)
                assert d.result == model and d.selection_state == selection
                row['model_selection_unchanged'] = True
                report['rows'].append(row)
                print('FIXTURE', name, row['hit_counts'], 'clipped', row['clipped_count'], flush=True)
            finally:
                case.tearDown()
    finally:
        NativePanTests.tearDownClass()
    return report


def y1a(output: Path, source: Path) -> dict:
    sys.path.insert(0, str(ROOT))
    from unittest.mock import patch
    import benchmark_dxf_preview_pan as benchmark
    import dxf_preview_pan_prepared_probe as prepared
    rows = []

    def study(d, root, drain, clock, bounds, memory, **kwargs):
        formal = json.dumps(d.review_workflow.serialize_review_state(), sort_keys=True)
        for zoom in (1., 4., 8.):
            cx, cy = (bounds[0]+bounds[1])/2, (bounds[2]+bounds[3])/2
            sx, sy = (bounds[1]-bounds[0])/zoom/2, (bounds[3]-bounds[2])/zoom/2
            d.preview_view_bounds = (cx-sx, cx+sx, cy-sy, cy+sy)
            d.preview_fit_all = False
            d._draw_preview()
            drain()
            row = analyze_dialog(d, drain, output, f'zoom-{zoom:g}')
            assert formal == json.dumps(d.review_workflow.serialize_review_state(), sort_keys=True)
            row['formal_unchanged'] = True
            rows.append(row)
            print('Y1A', zoom, row['world_items'], 'clipped', row['clipped_count'], flush=True)
        return dict(disposition='diagnostic_only', rows=rows)

    argv = sys.argv
    try:
        sys.argv = [str(benchmark.__file__), '--module-root', str(ROOT), '--source', str(source),
                    '--output', str(output/'setup.json'), '--prepared-probe']
        with patch.object(prepared, 'prepared_probe', study):
            benchmark.main()
    finally:
        sys.argv = argv
    return dict(pid=os.getpid(), disposition='diagnostic_only', hashes=hashes(), rows=rows,
                source=str(source), source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('synthetic', 'fixtures', 'y1a'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--count', type=int, default=20)
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--source', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.mode == 'synthetic':
        report = synthetic(args.output, args.count, args.reverse)
    elif args.mode == 'fixtures':
        report = fixtures(args.output)
    else:
        if args.source is None:
            parser.error('--source is required for y1a')
        report = y1a(args.output, args.source)
    assert report['hashes'] == hashes(), 'sources changed during diagnostic'
    (args.output/'diagnosis.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('DONE', args.mode, 'diagnostic only', flush=True)


if __name__ == '__main__':
    main()
