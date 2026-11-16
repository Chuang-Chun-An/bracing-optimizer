"""Fail-fast pixel gate for an isolated native Tk image cache, never product code.

Run through the existing Y1A benchmark setup; no desktop capture or new backend.
Preparation/drain below is external test orchestration, never an input callback.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import time
from contextlib import ExitStack
from unittest.mock import patch

from PIL import ImageChops, ImageTk

from probe_dxf_preview_image_cache import OwnWindowCapture


def surface(root, source, width, height, *, border=True):
    import tkinter as tk
    window = tk.Toplevel(root)
    window.overrideredirect(not border)
    # Fresh offscreen windows have no initialized backing bitmap on this Tk/OS.
    # First map behind the owned preview (no topmost requirement).
    # This warm-map requirement is a prototype limitation, not product behavior.
    if not border and (width > root.winfo_screenwidth() or height > root.winfo_screenheight()):
        raise ValueError('buffer cannot be fully initialized on this test display')
    window.geometry(f'{width}x{height}+0+0')
    window.lower(source.winfo_toplevel())
    names = ('background', 'highlightbackground', 'highlightcolor',
             'highlightthickness', 'borderwidth', 'relief')
    options = {key: source.cget(key) for key in names}
    if not border:
        options.update(highlightthickness=0, borderwidth=0)
    canvas = tk.Canvas(window, **options)
    canvas.pack(fill='both', expand=True)
    return window, canvas


class PixelReference:
    """Independent normal full on the same HWND, avoiding window raster context.

    Capture the candidate FIRST, then replace its disposable pixels/items with a
    normal full. Model/viewport/scene/hits are independent; this is outside timing.
    """

    def __init__(self, dialog, root, capture):
        self.d, self.capture = dialog, capture
        self.canvas = dialog.canvas

    def render(self, target=None):
        from dxf_import.preview import PreviewRenderer, PreviewScene, PerformanceDiagnostics
        from dxf_import.preview_pan import PanGesture
        from bracing_optimizer.presentation.cad_view_interaction import CADViewport
        d = self.d
        reference = copy.copy(d)
        reference.PREVIEW_PAN_PREPARE_MARGIN = 0.
        for name in ('_rebuild_preview_scene', '_preview_intersects', '_apply_preview_pan',
                     '_interrupt_preview_pan', '_update_source_layer_visibility'):
            reference.__dict__.pop(name, None)
        reference.canvas = self.canvas
        reference.preview_viewport = CADViewport()
        reference.preview_viewport.configure(d.canvas.winfo_width(), d.canvas.winfo_height(),
                                             d.PREVIEW_CANVAS_MARGIN)
        reference.preview_view_bounds = d.preview_view_bounds if target is None else target
        reference.preview_fit_all = False
        reference._preview_canvas_is_displayable = lambda: True
        reference.preview_scene = PreviewScene()
        reference.preview_renderer = PreviewRenderer(self.canvas, reference.preview_scene)
        reference.performance_diagnostics = PerformanceDiagnostics()
        reference._pan_gesture = PanGesture()
        reference._waler_adjustment_overlay_items = []
        reference._corner_brace_repair_overlay_items = []
        reference._pending_source_style_handles = set()
        type(d)._rebuild_preview_scene(reference)
        return reference

    def close(self):
        pass


class ImageCache:
    """One world raster, fixed native axes, conservative tool-only fallback."""

    def __init__(self, dialog, root, capture):
        self.d, self.root, self.capture = dialog, root, capture
        self.window = self.canvas = self.photo = self.image_id = None
        self.states = {}
        self.reason = None

    def prepare(self, drain, *, evidence=False, verify_input=True):
        from dxf_preview_pan_measurements import native_scene
        d = self.d
        started = time.perf_counter()
        stages = {}
        assert d.canvas.winfo_viewable(), 'never cache a hidden/blank surface'
        self.base, self.scale = d.preview_view_bounds, d.preview_viewport.scale
        self.guard, self.coverage = d._preview_pan_scene_guard(), d._pan_coverage
        assert self.coverage is not None and self.coverage.ready
        self.flags = getattr(self.coverage, 'flags', None)
        self.width, self.height = d.canvas.winfo_width(), d.canvas.winfo_height()
        self.px, self.py = round(self.width*.1), round(self.height*.1)
        self.window, self.canvas = surface(self.root, d.canvas,
            self.width+2*self.px, self.height+2*self.py, border=False)
        excluded = {d.preview_scene.selection_items.get(key) for key in (
            'hovered_component', 'hovered_candidate', 'candidate_tooltip',
            'component_tooltip_bg', 'component_tooltip')}
        items = [item for item in d.canvas.find_all()
                 if 'coordinate_axis' not in d.canvas.gettags(item) and item not in excluded]
        if len(items) > 5000:
            raise ValueError('image clone native budget exceeded')
        self.states = {item: d.canvas.itemcget(item, 'state') for item in items}
        visible = []
        for item in items:
            if self.states[item] == 'hidden':
                continue
            options = {k: v[-1] for k, v in d.canvas.itemconfigure(item).items()}
            options['tags'] = tuple(t for t in d.canvas.gettags(item) if t != 'current')
            coords = tuple(v+(self.px if i % 2 == 0 else self.py)
                           for i, v in enumerate(d.canvas.coords(item)))
            kind = d.canvas.type(item)
            if kind not in ('line', 'text', 'rectangle', 'oval', 'polygon', 'arc'):
                raise ValueError('unknown native capture input')
            getattr(self.canvas, 'create_'+kind)(*coords, **options)
            visible.append((kind, coords, options))
        if verify_input:
            assert native_scene(self.canvas) == visible, 'capture input changed'
        stages['clone_ms'] = (time.perf_counter()-started)*1000
        step = time.perf_counter()
        drain()  # External preparation: never called during press or pan callback.
        stages['warm_map_and_paint_ms'] = (time.perf_counter()-step)*1000
        step = time.perf_counter()
        self.window.geometry(f'{self.width+2*self.px}x{self.height+2*self.py}+20000+20000')
        drain()
        stages['offscreen_move_drain_ms'] = (time.perf_counter()-step)*1000
        assert self.canvas.winfo_viewable()
        if (d._preview_pan_scene_guard() != self.guard or d.preview_view_bounds != self.base
                or d._pan_coverage is not self.coverage):
            raise ValueError('scene changed during cache preparation')
        step = time.perf_counter()
        image, _ = self.capture.print_window(self.canvas.winfo_id(), 3)
        stages['capture_ms'] = (time.perf_counter()-step)*1000
        peak_native_items = len(d.canvas.find_all())+len(self.canvas.find_all())
        # Release the native capture surface BEFORE holding CPU pixels and a
        # PhotoImage together. No capture window survives cache preparation.
        step = time.perf_counter()
        self.window.destroy()
        self.window = self.canvas = None
        stages['capture_surface_release_ms'] = (time.perf_counter()-step)*1000
        try:
            assert image.size == (self.width+2*self.px, self.height+2*self.py)
            if evidence:
                image.save(Path(OUTPUT_DIRECTORY)/'world-buffer.png')
            step = time.perf_counter()
            self.photo = ImageTk.PhotoImage(image, master=d.canvas)
            stages['photo_upload_ms'] = (time.perf_counter()-step)*1000
        finally:
            image.close()
        step = time.perf_counter()
        for item in self.states:
            d.canvas.itemconfigure(item, state='hidden')
        self.image_id = d.canvas.create_image(-self.px, -self.py, anchor='nw',
            image=self.photo, tags=('image_cache_probe',))
        d.canvas.tag_lower(self.image_id)
        stages['install_ms'] = (time.perf_counter()-step)*1000
        step = time.perf_counter()
        drain()
        stages['presentation_drain_ms'] = (time.perf_counter()-step)*1000
        stages['total_ms'] = (time.perf_counter()-started)*1000
        return dict(captured_items=len(visible), buffer=[self.width+2*self.px,
                    self.height+2*self.py], held_surfaces=1, max_held_cache_surfaces=2, stages=stages,
                    input_verified=verify_input,
                    combined_native_items=max(peak_native_items, len(d.canvas.find_all())),
                    retained_native_items=len(d.canvas.find_all()), retained_capture_windows=0,
                    native_photo_bytes_lower_bound=(self.width+2*self.px)*(self.height+2*self.py)*4)

    def check(self, target):
        d = self.d
        if not d.canvas.winfo_viewable():
            return 'hidden'
        if (d._preview_pan_scene_guard() != self.guard or d._pan_coverage is not self.coverage
                or round(d.preview_viewport.scale, 10) != round(self.scale, 10)
                or (d.canvas.winfo_width(), d.canvas.winfo_height()) != (self.width, self.height)):
            return 'scene_changed'
        dx, dy = (self.base[0]-target[0])*self.scale, (target[2]-self.base[2])*self.scale
        if any(abs(v-round(v)) > 1e-6 for v in (dx, dy)):
            return 'fractional_pixel'
        if abs(dx) > self.px or abs(dy) > self.py or not self.coverage.covers(target):
            return 'coverage'
        if self.flags is not None:
            if tuple(g.fact.intersects(target) for g in self.coverage.groups) != self.flags:
                return 'mask_changed'
        return None

    def drop(self):
        try:
            exists = bool(self.d.canvas.winfo_exists())
        except self.d.tk.TclError:
            exists = False
        if self.image_id is not None:
            if exists:
                self.d.canvas.delete(self.image_id)
            self.image_id = self.photo = None
        for item, state in self.states.items():
            if exists and self.d.canvas.type(item):
                self.d.canvas.itemconfigure(item, state=state)
        self.states.clear()
        if self.window is not None:
            self.window.destroy()
            self.window = self.canvas = None


class ManagedImageExperiment:
    """Tool-only loop adapter; preparation runs AFTER the outer Tk drain returns.

    Never calls nested update from a Tk/production callback. A product version
    would need a separately reviewed idle integration; this adapter is NOT one.
    """
    def __init__(self, dialog, root, drain, memory, *, verify_input=False):
        self.d, self.root, self.base_drain, self.memory = dialog, root, drain, memory
        self.cache = ImageCache(dialog, root, OwnWindowCapture())
        self.stack = ExitStack()
        self.pending = False
        self.verify_input = verify_input
        self.preparations, self.motions, self.drops = [], [], []

    def drop(self, reason):
        self.pending = False
        if self.cache.image_id is not None or self.cache.window is not None:
            self.drops.append(reason)
            self.cache.drop()

    def __enter__(self):
        original_full = self.d._rebuild_preview_scene
        original_apply = self.d._apply_preview_pan
        original_interrupt = self.d._interrupt_preview_pan
        original_visibility = self.d._update_source_layer_visibility
        original_before = self.d.render_scheduler._before_request

        def full():
            self.drop('full')
            original_full()
            self.pending = self.d._preview_canvas_is_displayable() and self.d._pan_coverage is not None

        def apply(*, force_full=False):
            reason = ('force_full' if force_full else
                self.cache.check(self.d._pan_gesture.target) if self.cache.image_id is not None
                else 'no_cache')
            if reason:
                self.drop(reason)
            self.motions.append(dict(image_used=reason is None, fallback=reason))
            return original_apply(force_full=force_full)

        def interrupt(*args, **kwargs):
            self.drop('interrupt')
            return original_interrupt(*args, **kwargs)

        def visibility(*args, **kwargs):
            self.drop('direct_visibility')
            return original_visibility(*args, **kwargs)

        def before(dirty):
            from dxf_import.preview import RenderDirty
            if dirty & ~RenderDirty.PAN & ~RenderDirty.HOVER:
                self.drop('dirty')
            return original_before(dirty)

        for target, name, value in ((self.d, '_rebuild_preview_scene', full),
            (self.d, '_apply_preview_pan', apply), (self.d, '_interrupt_preview_pan', interrupt),
            (self.d, '_update_source_layer_visibility', visibility),
            (self.d.render_scheduler, '_before_request', before)):
            self.stack.enter_context(patch.object(target, name, value))
        return self

    def drain(self):
        self.base_drain()
        if self.pending:
            self.pending = False
            before = self.memory()['working_set']
            try:
                row = self.cache.prepare(self.base_drain, verify_input=self.verify_input)
                row['extra_working_set'] = self.memory()['working_set']-before
                row['accepted'] = row['extra_working_set'] <= 32*1024*1024
                if not row['accepted']:
                    self.drop('memory_budget')
            except (ValueError, OSError) as exc:
                row = dict(accepted=False, error=str(exc))
                self.drop('preparation_rejected')
            self.preparations.append(row)

    def __exit__(self, *exc):
        self.drop('context_exit')
        self.stack.close()


def continuous_gate(dialog, root, drain, bounds, output, paths=None, *, managed=False, memory=None):
    """Precompute independent normal frames on this HWND, then keep gestures live.

    Normal PNGs live on disk. Comparison never rebuilds the candidate scene or
    changes its cache/gesture. This pass is deliberately excluded from timing.
    """
    import time
    from PIL import Image
    from dxf_import.preview import PreviewController
    from dxf_preview_pan_measurements import hit_records, assert_hits_equal
    capture = OwnWindowCapture()
    reference = PixelReference(dialog, root, capture)
    cache = ImageCache(dialog, root, capture)
    raw_drain = drain
    active_manager = None
    manager_records = []
    rows = []
    paths = paths or {
        'sustained-reverse': (1., [(2*i, i) for i in (*range(1, 22), *range(20, -1, -1))]),
        'fractional': (1., [(.5, .5), (2., 1.)]),
        'recenter-reverse': (4., [(24*i, 8*i) for i in (*range(1, 22), *range(20, -1, -1))]),
        'dense': (8., [(80*i, 24*i) for i in range(1, 4)]),
        'large-jump': (4., [(1200*i, 300*i) for i in range(1, 4)]),
    }

    def settle():
        drain()
        deadline = time.monotonic()+30
        while dialog.render_scheduler.pending:
            assert time.monotonic() < deadline, 'scheduler did not settle'
            time.sleep(.001)
            drain()

    def reset(view):
        cache.drop()
        dialog._interrupt_preview_pan()
        dialog.preview_view_bounds = view
        dialog.preview_fit_all = False
        dialog._draw_preview()
        settle()

    def equal_frame(name, expected_path, expected_hits):
        actual, _ = capture.print_window(dialog.canvas.winfo_id(), 3)
        expected = Image.open(expected_path).convert('RGB')
        try:
            delta = ImageChops.difference(actual, expected)
            count = sum(p != (0, 0, 0) for p in delta.get_flattened_data())
            hit_equal = True
            try:
                assert_hits_equal(hit_records(dialog), expected_hits)
            except AssertionError:
                hit_equal = False
            row = dict(name=name, different_pixels=count, bbox=delta.getbbox(),
                       hits_equal=hit_equal, hit_counts=list(map(len, hit_records(dialog))))
            rows.append(row)
            if count:
                actual.save(output/(name+'-actual.png'))
                delta.save(output/(name+'-diff.png'))
            delta.close()
            return count == 0 and hit_equal
        finally:
            actual.close()
            expected.close()

    try:
        for name, (zoom, positions) in paths.items():
            cx, cy = (bounds[0]+bounds[1])/2, (bounds[2]+bounds[3])/2
            sx, sy = (bounds[1]-bounds[0])/zoom/2, (bounds[3]-bounds[2])/zoom/2
            reset((cx-sx, cx+sx, cy-sy, cy+sy))
            origin, scale = dialog.preview_view_bounds, dialog.preview_viewport.scale
            controller = PreviewController()
            controller.begin_pan((200., 200.), origin)
            frames = []
            for index, (dx, dy) in enumerate(((0, 0), *positions)):
                target = controller.pan_to((200+dx, 200+dy), (scale, scale), y_axis_screen_down=True)
                normal = reference.render(target)
                drain()
                image, _ = capture.print_window(dialog.canvas.winfo_id(), 3)
                path = output/f'{name}-{index}-normal.png'
                image.save(path)
                image.close()
                frames.append((target, path, hit_records(normal)))
            if managed:
                active_manager = ManagedImageExperiment(dialog, root, raw_drain, memory, verify_input=True)
                active_manager.__enter__()
                drain = active_manager.drain
                cache = active_manager.cache
            reset(origin)
            if managed and cache.image_id is None:
                return dict(disposition='managed_preparation_rejected', rows=rows,
                            preparations=active_manager.preparations)
            preparation = (active_manager.preparations[-1] if managed else cache.prepare(drain))
            if not equal_frame(name+'-ready', frames[0][1], frames[0][2]):
                return dict(disposition='ready_rejected', rows=rows)
            dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
            for index, ((dx, dy), (target, path, hits)) in enumerate(zip(positions, frames[1:]), 1):
                reason = cache.check(target) if cache.image_id is not None else 'already_dropped'
                if reason:
                    cache.drop()
                before = dialog.performance_diagnostics.full_scene_rebuilds
                dialog._drag_canvas_pan(SimpleNamespace(x=200+dx, y=200+dy))
                settle()
                assert all(abs(a-b)*scale < 1e-6 for a, b in zip(dialog.preview_view_bounds, target))
                equal = equal_frame(f'{name}-{index}', path, hits)
                rows[-1].update(image_used=reason is None, fallback=reason,
                    full=dialog.performance_diagnostics.full_scene_rebuilds-before,
                    preparation=preparation if index == 1 else None)
                if not equal:
                    # Same path with native M2 is an attribution control, not a
                    # relaxed pixel tolerance or a replacement for the failure.
                    reset(origin)
                    dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
                    for px, py in positions[:index]:
                        dialog._drag_canvas_pan(SimpleNamespace(x=200+px, y=200+py))
                        settle()
                    control = equal_frame(f'{name}-{index}-native-control', path, hits)
                    return dict(disposition='motion_rejected', rows=rows,
                                native_control_equal=control, failed_step=index, failed_path=name)
            cache.drop()
            before = dialog.performance_diagnostics.full_scene_rebuilds
            dialog._end_canvas_pan()
            settle()
            assert dialog.performance_diagnostics.full_scene_rebuilds == before+1
            if not equal_frame(name+'-release', frames[-1][1], frames[-1][2]):
                return dict(disposition='release_rejected', rows=rows)
            print('CONTINUOUS', name, 'pass', len(positions), flush=True)
            if active_manager is not None:
                manager_records.append(dict(path=name, preparations=active_manager.preparations,
                                            motions=active_manager.motions))
                active_manager.__exit__()
                active_manager = None
                drain = raw_drain
                cache = ImageCache(dialog, root, capture)
        return dict(disposition='continuous_pass', rows=rows, managed=managed,
                    manager_records=manager_records)
    finally:
        if active_manager is not None:
            active_manager.__exit__()
            drain = raw_drain
        cache.drop()
        dialog._interrupt_preview_pan()
        dialog._draw_preview()
        settle()


def pixel_gate(dialog, root, drain, clock, bounds, memory, **unused):
    """Stop before timing if even ready-frame or first integer motion differs."""
    from dxf_preview_pan_measurements import hit_records, assert_hits_equal
    output = Path(OUTPUT_DIRECTORY)
    output.mkdir(parents=True, exist_ok=True)
    capture = OwnWindowCapture()
    reference = PixelReference(dialog, root, capture)
    cache = ImageCache(dialog, root, capture)
    rows = []
    report = dict(stage='pixel_gate', rows=rows,
        prototype_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        capture_sha256=hashlib.sha256(Path(__file__).with_name('probe_dxf_preview_image_cache.py').read_bytes()).hexdigest(),
        timing_gate='not_run', later_fixture_gates='not_run')

    def compare(name):
        from dxf_preview_pan_measurements import native_scene, assert_scene_equal
        drain()
        actual_hits = hit_records(dialog)
        actual_native = native_scene(dialog.canvas) if cache.image_id is None else None
        actual, _ = capture.print_window(dialog.canvas.winfo_id(), 3)
        cache.drop()
        normal = reference.render()
        drain()
        native_equal = None
        if actual_native is not None:
            try:
                assert_scene_equal(actual_native, native_scene(reference.canvas))
                native_equal = True
            except AssertionError:
                native_equal = False
        expected, _ = capture.print_window(reference.canvas.winfo_id(), 3)
        try:
            delta = ImageChops.difference(actual, expected)
            box = delta.getbbox()
            count = sum(pixel != (0, 0, 0) for pixel in delta.get_flattened_data())
            hit_equal = True
            try:
                assert_hits_equal(actual_hits, hit_records(normal))
            except AssertionError:
                hit_equal = False
            row = dict(name=name, different_pixels=count, bbox=box, hits_equal=hit_equal,
                       native_equal=native_equal, reference_items=len(reference.canvas.find_all()),
                       reference_viewable=bool(reference.canvas.winfo_viewable()),
                       actual_sha256=hashlib.sha256(actual.tobytes()).hexdigest(),
                       normal_sha256=hashlib.sha256(expected.tobytes()).hexdigest())
            rows.append(row)
            if box:
                actual.save(output/(name+'-actual.png'))
                expected.save(output/(name+'-normal.png'))
                delta.save(output/(name+'-diff.png'))
            delta.close()
            print('PIXEL', name, count, 'hits', hit_equal, flush=True)
            return box is None and hit_equal
        finally:
            actual.close()
            expected.close()
            # The reference consumed native identities. Restore the real scene
            # before another isolated case; no reference operation is timed.
            dialog._draw_preview()
            drain()

    try:
        drain()
        dialog._interrupt_preview_pan()
        dialog.preview_view_bounds = bounds
        dialog.preview_fit_all = False
        dialog._draw_preview()
        drain()
        report['native_baseline_equal'] = compare('native-ready')
        if not report['native_baseline_equal']:
            report['disposition'] = 'reference_gate_rejected'
            return report
        report['preparation'] = cache.prepare(drain)
        report['image_ready_equal'] = compare('image-ready')
        if not report['image_ready_equal']:
            report['disposition'] = 'image_ready_rejected'
            return report
        for dx, dy in ((2, 1), (4, 2), (0, 0), (.5, .5), (1200, 300)):
            # Independent fail-fast cases: each cache is prepared BEFORE press.
            dialog._interrupt_preview_pan()
            dialog.preview_view_bounds = bounds
            dialog.preview_fit_all = False
            dialog._draw_preview()
            drain()
            cache.prepare(drain)
            dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
            target = dialog.preview_interaction.pan_to((200+dx, 200+dy),
                (dialog.preview_viewport.scale,)*2, y_axis_screen_down=True)
            reason = cache.check(target) if cache.image_id is not None else 'already_dropped'
            if reason:
                cache.drop()
            before = dialog.performance_diagnostics.full_scene_rebuilds
            dialog._drag_canvas_pan(SimpleNamespace(x=200+dx, y=200+dy))
            while dialog.render_scheduler.pending:
                import time
                time.sleep(.001)
                drain()
            drain()
            name = f'motion-{dx}-{dy}'
            equal = compare(name)
            rows[-1].update(fallback=reason,
                full=dialog.performance_diagnostics.full_scene_rebuilds-before)
            if not equal:
                report['disposition'] = 'motion_pixel_rejected'
                return report
        report['continuous'] = continuous_gate(dialog, root, drain, bounds, output,
                                              managed=True, memory=memory)
        report['disposition'] = report['continuous']['disposition']
        return report
    finally:
        cache.drop()
        dialog._interrupt_preview_pan()
        reference.close()
        drain()
        report['resources_after_cleanup'] = capture.resources()
        (output/'pixel-gate.json').write_text(json.dumps(report, indent=2), encoding='utf-8')


OUTPUT_DIRECTORY = ''


if __name__ == '__main__':
    import sys
    # Keep the existing benchmark setup and formal-state check unchanged.
    OUTPUT_DIRECTORY = str(Path(sys.argv[sys.argv.index('--output')+1]).parent)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import dxf_preview_pan_prepared_probe
    import benchmark_dxf_preview_pan
    dxf_preview_pan_prepared_probe.prepared_probe = pixel_gate
    benchmark_dxf_preview_pan.main()
