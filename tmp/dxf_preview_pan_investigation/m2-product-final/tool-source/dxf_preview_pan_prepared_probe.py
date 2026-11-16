"""Bounded prepared-region experiment, exclusively for the benchmark process.

No application import or product flag enables this prototype. The normal full
renderer is the independent reference; all qualifications remain its responsibility.
"""
from __future__ import annotations

from contextlib import ExitStack, nullcontext
import copy
import statistics
import time
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Callable
from unittest.mock import patch

from dxf_import.preview import PerformanceDiagnostics, PreviewRenderer, PreviewScene, RenderDirty
from dxf_import.preview_pan import CullFact, PanGesture
from bracing_optimizer.presentation.cad_view_interaction import CADViewport
try:
    from .dxf_preview_pan_measurements import native_scene, hit_records, assert_scene_equal, assert_hits_equal
except ImportError:  # Direct benchmark script invocation.
    from dxf_preview_pan_measurements import native_scene, hit_records, assert_scene_equal, assert_hits_equal


@dataclass
class Group:
    fact: CullFact
    items: list[int] = field(default_factory=list)
    components: set[str] = field(default_factory=set)


class PreparedExperiment:
    """Linear culling groups, normal qualifications, one replaceable scene."""

    ITEM_LIMIT = 5000
    ITEM_FACTOR = 4
    EXTRA_MEMORY_LIMIT = 32*1024*1024
    CULLED_LAYERS = {'source_geometry', 'auxiliary_geometry', 'engineering_members'}

    def __init__(self, dialog: Any, margin: float, memory: Callable) -> None:
        self.d = dialog
        self.margin = margin
        self.memory = memory
        self.stack = ExitStack()
        self.collecting = False
        self.scene = None
        self.current = None
        self.rebuilds = []
        self.original_rebuild = dialog._rebuild_preview_scene
        self.original_intersects = dialog._preview_intersects
        self.original_apply = dialog._apply_preview_pan
        self.original_before = dialog.render_scheduler._before_request

    def __enter__(self):
        if hasattr(self.d, 'PREVIEW_PAN_PREPARE_MARGIN'):
            self.stack.enter_context(patch.object(self.d, 'PREVIEW_PAN_PREPARE_MARGIN', 0.))
        original_register = PreviewRenderer._register
        def register(renderer, item_id, layer, **options):
            value = original_register(renderer, item_id, layer, **options)
            if self.collecting and renderer.canvas is self.d.canvas and layer in self.CULLED_LAYERS:
                assert self.current is not None, 'unmapped culled draw operation'
                self.current.items.append(item_id)
                if options.get('component_id'):
                    self.current.components.add(options['component_id'])
            return value
        self.stack.enter_context(patch.object(PreviewRenderer, '_register', register))
        self.stack.enter_context(patch.object(self.d, '_preview_intersects', self.intersects))
        self.stack.enter_context(patch.object(self.d, '_rebuild_preview_scene', self.rebuild))
        self.stack.enter_context(patch.object(self.d, '_apply_preview_pan', self.apply))
        self.stack.enter_context(patch.object(self.d.render_scheduler, '_before_request', self.before))
        return self

    def __exit__(self, *exc):
        self.stack.close()
        self.scene = None
        self.d._pan_coverage = None

    def before(self, dirty: RenderDirty) -> RenderDirty:
        changes = (RenderDirty.FULL_SCENE | RenderDirty.SOURCE_STYLE | RenderDirty.COMPONENT_LAYER
                   | RenderDirty.CANDIDATE_LAYER | RenderDirty.COMPONENT_SELECTION
                   | RenderDirty.CANDIDATE_SELECTION)
        if self.scene is not None and not dirty & RenderDirty.PAN and dirty & changes:
            dirty |= RenderDirty.FULL_SCENE
        return self.original_before(dirty)

    def intersects(self, points) -> bool:
        if not self.collecting:
            return self.original_intersects(points)
        if not points:
            return False
        xs, ys = zip(*points)
        box = (min(xs), max(xs), min(ys), max(ys))
        fact = CullFact(box, False)
        visible = fact.intersects(self.prepared)
        self.current = Group(CullFact(box, visible))
        self.groups.append(self.current)
        # Preserve the existing collector as a trace of preparation predicates.
        self.d._pan_collecting.observe(points, self.prepared)
        return visible

    def mask(self, view: tuple, old_view: tuple) -> bool:
        scene = self.scene
        flags = tuple(group.fact.intersects(view) for group in scene.groups)
        changed = flags != scene.flags
        visible_members = set()
        for index, (group, visible) in enumerate(zip(scene.groups, flags)):
            if visible:
                visible_members.update(group.components)
            if scene.flags is None or visible != scene.flags[index]:
                for item in group.items:
                    state = scene.states[item] if visible else 'hidden'
                    if scene.applied_states[item] != state:
                        self.d.canvas.itemconfigure(item, state=state)
                        scene.applied_states[item] = state
        if changed:
            dx = (scene.base[0]-old_view[0])*scene.scale
            dy = (old_view[2]-scene.base[2])*scene.scale
            self.d.canvas_member_hit_lines = [
                (key, (a[0]+dx, a[1]+dy), (b[0]+dx, b[1]+dy))
                for key, a, b in scene.member_hits if key in visible_members]
        scene.flags = flags
        return changed

    def covers(self, view: tuple) -> bool:
        scene = self.scene
        if scene is None:
            return False
        # Nominal bounds are sufficient, not the sole proof. Empty/long-line
        # scenes can remain complete beyond the rectangle without new items.
        if any(group.fact.intersects(view) and not group.fact.visible for group in scene.groups):
            return False
        self.mask_changed = self.mask(view, self.old_view)
        return True

    def rebuild(self) -> None:
        self.scene = None
        if self.margin == 0 or self.d.preview_view_bounds is None:
            self.original_rebuild()
            return
        view = self.d.preview_view_bounds
        pad_x, pad_y = (view[1]-view[0])*self.margin, (view[3]-view[2])*self.margin
        self.prepared = (view[0]-pad_x, view[1]+pad_x, view[2]-pad_y, view[3]+pad_y)
        self.groups, self.current = [], None
        before_memory = self.memory()['working_set']
        self.collecting = True
        try:
            self.original_rebuild()
        finally:
            self.collecting = False
        if self.d._pan_coverage is None:
            return
        canvas = self.d.canvas
        items = canvas.find_all()
        states = {item: canvas.itemcget(item, 'state') for item in items}
        grouped = {item for group in self.groups for item in group.items}
        normal_count = len(items)-len(grouped)+sum(len(g.items) for g in self.groups if g.fact.intersects(view))
        extra_memory = self.memory()['working_set']-before_memory
        components = [key for group in self.groups for key in group.components]
        known = set(components)
        valid = (len(components) == len(known)
                 and all(record[0] in known for record in self.d.canvas_member_hit_lines))
        accepted = (valid and len(items) <= self.ITEM_LIMIT
                    and len(items) <= self.ITEM_FACTOR*max(normal_count, 1)
                    and extra_memory <= self.EXTRA_MEMORY_LIMIT)
        self.rebuilds.append(dict(margin=self.margin, prepared=self.prepared,
            items=len(items), normal_count_estimate=normal_count,
            extra_working_set=extra_memory, accepted=accepted, mapping_valid=valid))
        if not accepted:
            self.original_rebuild()
            return
        self.scene = SimpleNamespace(groups=self.groups, states=states, flags=None,
            base=self.d.preview_view_bounds, scale=self.d.preview_viewport.scale,
            member_hits=list(self.d.canvas_member_hit_lines), applied_states=dict(states),
            has_prepared_error_hits=bool(self.d.canvas_error_source_hit_lines))
        self.mask(self.d.preview_view_bounds, self.d.preview_view_bounds)
        # Normal builder uses actual viewport and qualifications after masking.
        if self.scene.has_prepared_error_hits:
            self.d._rebuild_error_source_hit_index()
        self.d._pan_coverage = SimpleNamespace(ready=True, facts=self.groups, covers=self.covers)
        self.d._pan_guard = self.d._preview_pan_scene_guard()

    def apply(self, *, force_full: bool = False) -> bool:
        self.old_view = self.d.preview_view_bounds
        self.mask_changed = False
        full = self.original_apply(force_full=force_full)
        if not full and self.mask_changed and self.scene.has_prepared_error_hits:
            self.d._rebuild_error_source_hit_index()
        return full


class NormalReference:
    """Unmapped native Canvas, independent scene/viewport, shared read-only model."""

    def __init__(self, dialog: Any, root: Any) -> None:
        import tkinter as tk
        self.d = dialog
        self.canvas = tk.Canvas(root)
        self.canvas.winfo_width = lambda: dialog.canvas.winfo_width()
        self.canvas.winfo_height = lambda: dialog.canvas.winfo_height()

    def compare(self) -> None:
        d = self.d
        reference = copy.copy(d)
        reference.PREVIEW_PAN_PREPARE_MARGIN = 0.
        for name in ('_rebuild_preview_scene', '_preview_intersects', '_apply_preview_pan'):
            reference.__dict__.pop(name, None)
        reference.canvas = self.canvas
        reference.preview_viewport = CADViewport()
        reference.preview_viewport.configure(d.canvas.winfo_width(), d.canvas.winfo_height(),
                                             d.PREVIEW_CANVAS_MARGIN)
        reference.preview_view_bounds = d.preview_view_bounds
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
        assert_scene_equal(native_scene(d.canvas), native_scene(self.canvas))
        assert_hits_equal(hit_records(d), hit_records(reference))

    def close(self) -> None:
        self.canvas.destroy()


def prepared_probe(dialog: Any, root: Any, drain: Callable, clock: Callable,
                   bounds: tuple, memory: Callable, *, rounds: int = 3,
                   verify_each: bool = False, product_only: bool = False) -> list[dict[str, Any]]:
    """Fixed paths, alternating finite candidates; validation is outside timing."""
    paths = {
        'sustained': (1., [(2*i, i) for i in range(1, 22)]),
        'recenter': (4., [(24*i, 8*i) for i in range(1, 4)]),
        'dense': (8., [(80*i, 24*i) for i in range(1, 4)]),
        'large_jump': (4., [(1200*i, 300*i) for i in range(1, 4)]),
        'reverse': (4., [(24*i, 8*i) for i in (*range(1, 22), *range(20, -1, -1))]),
    }
    rows = []
    reference = NormalReference(dialog, root) if verify_each else None

    def settle():
        drain()
        deadline = time.monotonic()+30
        while dialog.render_scheduler.pending:
            assert time.monotonic() < deadline
            time.sleep(.001)
            drain()

    try:
        for repeat in range(rounds):
            margins = ((None,) if product_only else
                       (0., .1, .25) if repeat % 2 == 0 else (.25, .1, 0.))
            for margin in margins:
                context = (nullcontext(SimpleNamespace(rebuilds=[])) if product_only
                           else PreparedExperiment(dialog, margin, memory))
                with context as experiment:
                    for name, (zoom, positions) in paths.items():
                        dialog._interrupt_preview_pan()
                        cx, cy = (bounds[0]+bounds[1])/2, (bounds[2]+bounds[3])/2
                        sx, sy = (bounds[1]-bounds[0])/zoom/2, (bounds[3]-bounds[2])/zoom/2
                        dialog.preview_view_bounds = (cx-sx, cx+sx, cy-sy, cy+sy)
                        dialog.preview_fit_all = False
                        ready = clock(lambda: (dialog._draw_preview(), settle()))
                        if reference:
                            reference.compare()
                            root.update_idletasks()
                        peak_items = len(dialog.canvas.find_all())
                        before_full = dialog.performance_diagnostics.full_scene_rebuilds
                        press_ns = time.perf_counter_ns()
                        dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
                        press = clock(drain)
                        samples = []
                        for dx, dy in positions:
                            time.sleep(1/60)
                            expected = dialog.preview_interaction.pan_to(
                                (float(200+dx), float(200+dy)),
                                (dialog.preview_viewport.scale,)*2, y_axis_screen_down=True)
                            before = dialog.performance_diagnostics.full_scene_rebuilds
                            def motion():
                                dialog._drag_canvas_pan(SimpleNamespace(x=200+dx, y=200+dy))
                                settle()
                            sample = clock(motion)
                            sample['since_press_ms'] = (time.perf_counter_ns()-press_ns)/1e6
                            sample['full'] = dialog.performance_diagnostics.full_scene_rebuilds-before
                            assert all(abs(a-b)*dialog.preview_viewport.scale <= 1e-6
                                       for a, b in zip(dialog.preview_view_bounds, expected))
                            peak_items = max(peak_items, len(dialog.canvas.find_all()))
                            if reference:
                                reference.compare()
                                root.update_idletasks()
                            samples.append(sample)
                        before_release = dialog.performance_diagnostics.full_scene_rebuilds
                        release = clock(lambda: (dialog._end_canvas_pan(), settle()))
                        release_full = dialog.performance_diagnostics.full_scene_rebuilds-before_release
                        assert release_full == 1
                        if reference:
                            reference.compare()
                            root.update_idletasks()
                        values = [s['wall_ms'] for s in samples[1:]] if len(samples) > 3 else [s['wall_ms'] for s in samples]
                        row = dict(group=name, round=repeat+1, margin=margin, zoom=zoom,
                            path=positions, samples=samples, ready=ready, press_drain=press,
                            median_ms=statistics.median(values), max_ms=max(values),
                            motion_full=before_release-before_full, release=release,
                            release_full=release_full, peak_items=peak_items, memory=memory(),
                            prepared_rebuilds=list(experiment.rebuilds), verify_each=verify_each)
                        rows.append(row)
                        print('prepared', repeat+1, margin, name, 'median', round(row['median_ms'], 3),
                              'full', row['motion_full'], 'peak', peak_items, flush=True)
    finally:
        if reference:
            reference.close()
    return rows
