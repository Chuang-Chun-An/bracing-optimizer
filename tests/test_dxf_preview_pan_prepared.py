"""Prepared-region safety, independent normal rendering and native lifecycle."""
from types import SimpleNamespace
import copy
import gc
import unittest
import weakref
from unittest.mock import patch

from dxf_import.preview_pan import PanCoverage, PreparedPanScene, PanPreparationUnavailable
from dxf_import.preview import PreviewRenderer, PreviewScene, RenderDirty
from dxf_import.models import SourceGeometry, SourceText
from dxf_import.preview_visibility import ElevationFilter
from tools.dxf_preview_pan_prepared_probe import NormalReference
import test_dxf_preview_pan_gui as pan_gui


class PreparedFactsTests(unittest.TestCase):
    def test_required_groups_visibility_and_hits_share_the_same_predicate(self):
        scene = PreparedPanScene(.1)
        view = (0., 10., 0., 10.)
        self.assertTrue(scene.observe(((10.5, 5.), (10.8, 5.)), view))
        scene.before_item('engineering_members')
        scene.record_item(1, 'engineering_members', 'incoming')
        self.assertFalse(scene.observe(((11.5, 5.), (12., 5.)), view))
        scene.finish(view, 1., {1: ''}, [('incoming', (10.5, 5.), (10.8, 5.))], has_error_hits=False)
        self.assertFalse(scene.covers(view))  # Not installed yet.
        scene.ready = True
        _changed, updates = scene.visibility_changes(view)
        self.assertEqual(updates, [(1, 'hidden')])
        self.assertEqual(scene.current_member_hits(view), [])
        target = (1., 11., 0., 10.)
        self.assertTrue(scene.covers(target))
        changed, updates = scene.visibility_changes(target)
        self.assertTrue(changed)
        self.assertEqual(updates, [(1, '')])
        self.assertEqual(scene.current_member_hits(target), [('incoming', (9.5, 5.), (9.8, 5.))])
        self.assertFalse(scene.covers((2., 12., 0., 10.)))

    def test_native_budget_is_checked_before_creating_the_next_item(self):
        class Canvas:
            calls = 0
            def create_line(self, *_args, **_options):
                self.calls += 1
                return self.calls
        canvas = Canvas()
        renderer = PreviewRenderer(canvas, PreviewScene())
        renderer.pan_preparation = PreparedPanScene(.1, max_items=1)
        renderer.create_line('coordinate_axis', 0, 0, 1, 1)
        with self.assertRaisesRegex(PanPreparationUnavailable, 'native_item_budget'):
            renderer.create_line('coordinate_axis', 0, 0, 1, 1)
        self.assertEqual(canvas.calls, 1)

    def test_ratio_and_ambiguous_mapping_cannot_be_installed(self):
        scene = PreparedPanScene(10., max_ratio=2)
        view = (0., 1., 0., 1.)
        scene.record_item(1, 'coordinate_axis')
        scene.observe(((5., 5.),), view)
        for item in (2, 3, 4):
            scene.record_item(item, 'source_geometry')
        with self.assertRaisesRegex(PanPreparationUnavailable, 'native_item_ratio'):
            scene.finish(view, 1., {i: '' for i in (1, 2, 3, 4)}, (), has_error_hits=False)
        self.assertFalse(scene.ready)
        scene = PreparedPanScene(.1)
        for item, point in ((1, (0., 0.)), (2, (1., 1.))):
            scene.observe((point,), view)
            scene.record_item(item, 'engineering_members', 'same')
        with self.assertRaisesRegex(PanPreparationUnavailable, 'ambiguous_member_group'):
            scene.finish(view, 1., {1: '', 2: ''}, (), has_error_hits=False)

    def test_crossing_line_and_empty_scene_do_not_depend_only_on_region_rectangle(self):
        scene = PreparedPanScene(.1)
        view = (0., 10., 0., 10.)
        self.assertTrue(scene.observe(((-100., 5.), (100., 5.)), view))
        scene.record_item(1, 'source_geometry')
        scene.finish(view, 1., {1: 'normal'}, (), has_error_hits=False)
        scene.ready = True
        self.assertTrue(scene.covers((50., 60., 0., 10.)))
        empty = PreparedPanScene(.1)
        empty.finish(view, 1., {}, (), has_error_hits=False)
        empty.ready = True
        self.assertTrue(empty.covers((1000., 1010., 0., 10.)))


class PreparedNativePanTests(pan_gui.NativePanTests):
    def setUp(self):
        super().setUp()
        self.d.PREVIEW_PAN_PREPARE_MARGIN = type(self.d).PREVIEW_PAN_PREPARE_MARGIN
        self.d.preview_view_bounds = (-1., 11., -2., 10.)
        self.d._draw_preview()
        self.pump()
        self.assertIsInstance(self.d._pan_coverage, PreparedPanScene)
        self.reference = NormalReference(self.d, self.root)
        self.addCleanup(self.reference.close)

    def assert_normal_scene(self):
        self.reference.compare()

    def add_incoming_sources(self):
        d = self.d
        d.result.source_geometry += (SourceGeometry('beam', 'ERR', ((2., 11.), (8., 11.)), False),)
        d.result.source_texts += (SourceText('beam', 'ERR', 'same handle', (4., 11.5), 1.),)
        d._draw_preview()
        self.pump()

    def test_independent_geometry_and_text_of_same_handle_enter_with_correct_hits(self):
        d = self.d
        self.add_incoming_sources()
        incoming = next(group for group in d._pan_coverage.groups
                        if group.fact.bounds == (2., 8., 11., 11.))
        self.assertTrue(incoming.items)
        self.assertTrue(all(d.canvas.itemcget(i, 'state') == 'hidden' for i in incoming.items))
        self.assertEqual(len(d.canvas_error_source_hit_lines), 1)
        scale = d.preview_viewport.scale
        d._start_canvas_pan(SimpleNamespace(x=200, y=200))
        before = d.performance_diagnostics.full_scene_rebuilds
        d._drag_canvas_pan(SimpleNamespace(x=200, y=200+round(1.1*scale)))
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.assertEqual(len(d.canvas_error_source_hit_lines), 2)
        self.assertTrue(all(d.canvas.itemcget(i, 'state') == 'normal' for i in incoming.items))
        self.assert_normal_scene()
        d._drag_canvas_pan(SimpleNamespace(x=200, y=200+round(2.*scale)))
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assert_normal_scene()

    def test_budget_fallback_finishes_one_full_and_removes_partial_scene(self):
        d = self.d
        d.PREVIEW_PAN_PREPARE_MAX_ITEMS = 1
        before = d.performance_diagnostics.full_scene_rebuilds
        fallback = d.performance_diagnostics.pan_preparation_fallbacks
        d._draw_preview()
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assertEqual(d.performance_diagnostics.pan_preparation_fallbacks, fallback+1)
        self.assertIsInstance(d._pan_coverage, PanCoverage)
        self.assertNotIsInstance(d._pan_coverage, PreparedPanScene)
        self.assertIsNone(d.preview_renderer.pan_preparation)
        self.assertIsNone(d._pan_collecting)
        self.assert_normal_scene()
        d._start_canvas_pan(SimpleNamespace(x=200, y=200))
        d._drag_canvas_pan(SimpleNamespace(x=203, y=201))
        before = d.performance_diagnostics.full_scene_rebuilds
        d._end_canvas_pan(SimpleNamespace(x=204, y=202))
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assert_normal_scene()

    def test_direct_visibility_never_exposes_preloaded_geometry(self):
        d = self.d
        self.add_incoming_sources()
        outside = d._pan_coverage.outside_items(d.preview_view_bounds)
        self.assertTrue(outside)
        for show in (False, True):
            d.show_source_var.set(show)
            d._update_source_layer_visibility()
            self.assertTrue(all(d.canvas.itemcget(i, 'state') == 'hidden' for i in outside))
            d._ensure_error_source_hit_index_current()
            self.assert_normal_scene()
        d.render_scheduler.request(RenderDirty.COMPONENT_LAYER)
        self.pump()
        self.assert_normal_scene()

    def test_queued_source_style_and_pan_use_latest_target(self):
        d = self.d
        self.add_incoming_sources()
        d._start_canvas_pan(SimpleNamespace(x=200, y=200))
        d._drag_canvas_pan(SimpleNamespace(x=204, y=202))
        expected = d._pan_gesture.target
        d.focus_handles = {'ERR'}
        d._pending_source_style_handles.add('ERR')
        d.render_scheduler.request(RenderDirty.SOURCE_STYLE)
        self.pump()
        for a, b in zip(d.preview_view_bounds, expected):
            self.assertAlmostEqual(a, b, delta=1e-8)
        self.assertFalse(d.preview_interaction.pan_active)
        self.assert_normal_scene()

    def test_filters_and_repair_tools_remain_equivalent_with_prepared_scene(self):
        d = self.d
        for mode in ('idle', 'pick_start', 'pick_end'):
            for choice in (ElevationFilter(), ElevationFilter('exact', -3500), ElevationFilter('unset')):
                with self.subTest(mode=mode, choice=choice):
                    d.selection_state.mode = mode
                    d.preview_elevation_filter = choice
                    d.show_source_var.set(False)
                    d.focus_handles = {'ERR'}
                    d.preview_view_bounds = (-1., 11., -2., 10.)
                    d._draw_preview()
                    self.pump()
                    selected = copy.deepcopy(d.selection_state)
                    d._start_canvas_pan(SimpleNamespace(x=200, y=200))
                    for dx, dy in ((2, 1), (24, 8), (80, 24), (-24, -8)):
                        d._drag_canvas_pan(SimpleNamespace(x=200+dx, y=200+dy))
                        self.pump()
                        self.assert_normal_scene()
                    d._end_canvas_pan()
                    self.pump()
                    self.assertEqual(d.selection_state, selected)
                    self.assert_normal_scene()
        d.selection_state.mode = 'idle'
        d.preview_elevation_filter = ElevationFilter()
        for tool in ('waler', 'corner'):
            with self.subTest(tool=tool):
                d.waler_adjustment_preview_plan = (
                    SimpleNamespace(new_waler=d.result.walers[0], strut_changes=(),
                                    brace_changes=(), corner_brace_changes=()) if tool == 'waler' else None)
                d.corner_brace_repair_plan = (
                    SimpleNamespace(residual_segments=(((0., 1.), (9., 1.)),)) if tool == 'corner' else None)
                candidate = SimpleNamespace(world_start=(1., 1.), world_end=(8., 2.), positional_anchor=(1., 1.))
                d._selected_corner_brace_repair_candidate = lambda: candidate if tool == 'corner' else None
                d.preview_view_bounds = (-1., 11., -2., 10.)
                d._draw_preview()
                self.pump()
                d._start_canvas_pan(SimpleNamespace(x=200, y=200))
                d._drag_canvas_pan(SimpleNamespace(x=224, y=208))
                self.pump()
                self.assert_normal_scene()
                d._end_canvas_pan()
                self.pump()
                self.assert_normal_scene()
                if tool == 'corner':
                    d._create_preview_canvas(d.preview_window)
                    self.pump()
                    self.assert_normal_scene()

    def test_ratio_fallback_and_render_failure_never_install_partial_coverage(self):
        d = self.d
        self.add_incoming_sources()
        d.PREVIEW_PAN_PREPARE_MAX_RATIO = 1
        before = d.performance_diagnostics.full_scene_rebuilds
        d._draw_preview()
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assertEqual(d.performance_diagnostics.pan_preparation_reason, 'native_item_ratio')
        self.assertNotIsInstance(d._pan_coverage, PreparedPanScene)
        self.assert_normal_scene()
        d.PREVIEW_PAN_PREPARE_MAX_RATIO = 4
        with patch.object(d.preview_renderer, 'create_line', side_effect=RuntimeError('native failure')):
            with self.assertRaisesRegex(RuntimeError, 'native failure'):
                d._rebuild_preview_scene()
        self.assertIsNone(d._pan_coverage)
        self.assertIsNone(d._pan_collecting)
        self.assertIsNone(d.preview_renderer.pan_preparation)
        d._rebuild_preview_scene()
        self.pump()
        self.assert_normal_scene()

    def test_empty_prepared_error_certificate_does_not_scan_on_visibility_changes(self):
        d = self.d
        self.add_incoming_sources()
        d.review_items = ()
        d._draw_preview()
        self.pump()
        self.assertFalse(d._pan_coverage.has_prepared_error_hits)
        d._start_canvas_pan(SimpleNamespace(x=200, y=200))
        scale = d.preview_viewport.scale
        before = d.performance_diagnostics.full_scene_rebuilds
        with patch.object(d, '_rebuild_error_source_hit_index', wraps=d._rebuild_error_source_hit_index) as rebuild:
            d._drag_canvas_pan(SimpleNamespace(x=200, y=200+round(1.1*scale)))
            self.pump()
            rebuild.assert_not_called()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.assertEqual(d.canvas_error_source_hit_lines, [])
        self.assert_normal_scene()

    def test_repeated_gestures_release_old_prepared_collections(self):
        d = self.d
        expected_count = len(d.canvas.find_all())
        old = []
        for _ in range(10):
            old.append(weakref.ref(d._pan_coverage))
            d._start_canvas_pan(SimpleNamespace(x=200, y=200))
            for dx, dy in ((2, 1), (4, 2), (2, 1), (0, 0)):
                d._drag_canvas_pan(SimpleNamespace(x=200+dx, y=200+dy))
                self.pump()
                self.assert_normal_scene()
            d._end_canvas_pan()
            self.pump()
            self.assertEqual(len(d.canvas.find_all()), expected_count)
        gc.collect()
        self.assertTrue(all(reference() is None for reference in old))


if __name__ == '__main__':
    unittest.main()
