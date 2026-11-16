"""Role/elevation Strategy A contracts against the native normal renderer."""
import copy
from dataclasses import replace
from types import SimpleNamespace as Event
import unittest
from unittest.mock import patch

import test_dxf_preview_pan_prepared as prepared
from dxf_import.preview import RenderDirty
from dxf_import.models import SourceGeometry
from bracing_optimizer.domain.member_elevation import MemberElevation
from dxf_import.preview_visibility import ElevationFilter


class VisibilityRefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepared.PreparedNativePanTests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        prepared.PreparedNativePanTests.tearDownClass()

    def setUp(self):
        self.case = prepared.PreparedNativePanTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.d = self.case.d
        self.case.add_incoming_sources()

    def tearDown(self):
        self.case.tearDown()

    def role(self, value, key='waler'):
        self.d.role_visibility_vars[key].set(value)
        self.d._on_preview_visibility_changed()

    def settled(self):
        self.case.pump()
        self.case.reference.compare()

    def test_role_reference_preserves_selected_focus_and_tools(self):
        d = self.d
        d.focus_handles = {'ERR'}
        d.focus_member_ids = {'W2'}
        d.selection_state.selected_candidate_point_id = 'P1'
        d.selection_state.mode = 'pick_start'
        d._draw_preview()
        self.settled()
        before = copy.deepcopy(d.selection_state)
        for value in (False, True):
            self.role(value)
            self.settled()
            self.assertEqual(before, d.selection_state)
            self.assertEqual(bool(d.canvas_member_hit_lines), value)
            self.assertTrue(d.canvas_candidate_hit_points)
            self.assertTrue(d.canvas_error_source_hit_lines)

    def test_elevation_reference_and_missing_native_members_require_full(self):
        d = self.d
        for choice, ids in ((ElevationFilter('exact', -3500), {'W1'}),
                            (ElevationFilter('exact', -6000), {'W2'}),
                            (ElevationFilter('unset'), set()),
                            (ElevationFilter(), {'W1', 'W2'})):
            before = d.performance_diagnostics.full_scene_rebuilds
            d._set_preview_elevation_filter(choice)
            self.settled()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
            self.assertEqual(set(d.preview_scene.component_items), ids)
            self.assertEqual({x[0] for x in d.canvas_member_hit_lines}, ids)

    def test_pending_scene_must_not_be_treated_as_completed_membership(self):
        d = self.d
        self.role(False)
        self.assertTrue(d.render_scheduler.dirty & RenderDirty.FULL_SCENE)
        self.assertIsNone(d._pan_coverage)
        self.settled()
        self.assertNotIn('W1', d.preview_scene.component_items)
        self.assertNotIn('W2', d.preview_scene.component_items)
        self.assertTrue(d.preview_scene.source_handle_items['H_W2'])
        self.role(True)
        self.assertTrue(d.render_scheduler.dirty & RenderDirty.FULL_SCENE)
        self.settled()
        self.assertIn('W2', d.preview_scene.component_items)

    def test_waler_display_groups_and_source_text_remain_independent(self):
        d = self.d
        d.result.walers = (d.result.walers[0], replace(d.result.walers[1], source_layer='SECOND'))
        d.result.source_geometry = tuple(replace(g, source_layer='SECOND')
            if g.source_handle == 'H_W2' else g for g in d.result.source_geometry)
        d.result.source_texts = tuple(replace(t, source_layer='SECOND')
            if t.source_handle == 'H_W2' else t for t in d.result.source_texts)
        d.result.layer_classification = {'SECOND': 'waler_secondary'}
        d.result.source_geometry += (SourceGeometry('auxiliary', 'REF', ((1., 7.), (9., 7.)), False),)
        d._draw_preview()
        self.settled()
        for key, shown in (('waler', {'W2'}), ('waler_secondary', set())):
            self.role(False, key)
            self.settled()
            self.assertEqual(set(d.preview_scene.component_items), shown)
            text_items = [i for i in d.preview_scene.source_handle_items['H_W2']
                          if d.canvas.type(i) == 'text']
            self.assertTrue(text_items)
            self.assertEqual(all(d.canvas.itemcget(i, 'state') != 'hidden' for i in text_items), bool(shown))
            self.assertTrue(any(d.canvas.itemcget(i, 'state') != 'hidden'
                                for i in d.canvas.find_withtag('preview_role_auxiliary')))

    def test_full_route_skips_old_visibility_but_keeps_final_projection(self):
        d = self.d
        for action in (lambda: self.role(False),
                       lambda: d._set_preview_elevation_filter(ElevationFilter('exact', -6000))):
            before = d.performance_diagnostics.full_scene_rebuilds
            with patch.object(d, '_update_source_layer_visibility', wraps=d._update_source_layer_visibility) as project:
                action()
                project.assert_not_called()
                self.assertIsNotNone(d._preview_visibility_pending)
                self.case.pump()
                self.assertEqual(project.call_count, 1)
                self.assertIsNone(d._preview_visibility_pending)
            self.case.reference.compare()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)

    def test_immediate_member_click_and_hover_finish_latest_scene_first(self):
        d = self.d
        point = d._project_preview_point((5., 4.))
        self.role(False)
        before = copy.deepcopy(d.selection_state)
        with patch.object(d, '_select_member') as select:
            d._on_canvas_click(Event(x=point[0], y=point[1]))
            select.assert_not_called()
        self.assertEqual(before, d.selection_state)
        self.assertIsNone(d._preview_visibility_pending)
        self.role(True)
        d._set_preview_elevation_filter(ElevationFilter('exact', -3500))
        d._on_canvas_motion(Event(x=point[0], y=point[1]))
        self.assertNotEqual(d.selection_state.hovered_component_id, 'W2')
        self.settled()

    def test_lazy_error_query_cannot_certify_old_scene(self):
        d = self.d
        point = d._project_preview_point((5., 8.))
        d._set_preview_elevation_filter(ElevationFilter('exact', -6000))
        before = d.performance_diagnostics.full_scene_rebuilds
        self.assertEqual(d._error_source_hits(point), ())
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assertIsNone(d._preview_visibility_pending)

    def test_unsafe_interactions_are_noops_and_preserve_pending_draft(self):
        d = self.d
        for reason in ('hidden', 'drawing', 'closed', 'failure'):
            with self.subTest(reason=reason):
                self.role(not d.role_visibility_vars['waler'].get())
                before = copy.deepcopy(d.selection_state)
                with patch.object(d, '_preview_canvas_is_displayable', return_value=reason != 'hidden'), \
                     patch.object(d.render_scheduler, '_drawing', reason == 'drawing'), \
                     patch.object(d.render_scheduler, '_closed', reason == 'closed'), \
                     patch.object(d, '_rebuild_preview_scene', side_effect=RuntimeError('render failure')) as rebuild, \
                     patch.object(d, '_select_candidate_point') as select:
                    point = d._candidate_canvas_point(d.candidate_point_store.get('W1', 'P1'))
                    d._on_canvas_click(Event(x=point[0], y=point[1]))
                    d._on_canvas_motion(Event(x=point[0], y=point[1]))
                    self.assertEqual(d._pending_endpoint_hits(point), ())
                    self.assertEqual(d._error_source_hits(point), ())
                    d._start_canvas_pan(Event(x=200, y=200))
                    select.assert_not_called()
                    self.assertEqual(before, d.selection_state)
                    self.assertIsNotNone(d._preview_visibility_pending)
                    self.assertFalse(d._pan_gesture.active)
                    self.assertEqual(rebuild.call_count, 1 if reason == 'failure' else 0)
                d._draw_preview()
                self.settled()

    def test_rapid_role_elevation_and_independent_dirty_are_coalesced(self):
        d = self.d
        before = d.performance_diagnostics.full_scene_rebuilds
        selection = copy.deepcopy(d.selection_state)
        with patch.object(d, '_update_source_layer_visibility', wraps=d._update_source_layer_visibility) as project:
            for value in (False, True, False, True):
                d._set_preview_roles_visible(value)
            for choice in (ElevationFilter('exact', -3500), ElevationFilter('unset'),
                           ElevationFilter('exact', -6000)):
                d._set_preview_elevation_filter(choice)
            d.render_scheduler.request(RenderDirty.COMPONENT_SELECTION | RenderDirty.TREE_SELECTION)
            project.assert_not_called()
            self.case.pump()
            self.assertEqual(project.call_count, 1)
        d._sync_tree_selections_from_state.assert_called_once()
        d._update_selected_member_panel.assert_called_once_with(rebuild_candidates=False)
        self.assertEqual(selection, d.selection_state)
        self.assertEqual(d.preview_elevation_filter, ElevationFilter('exact', -6000))
        self.assertEqual(set(d.preview_scene.component_items), {'W2'})
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.case.reference.compare()

    def test_same_value_elevation_and_batch_noop_create_no_pending_work(self):
        d = self.d
        with patch.object(d.render_scheduler, 'request', wraps=d.render_scheduler.request) as request, \
             patch.object(d, '_invalidate_error_source_hit_index', wraps=d._invalidate_error_source_hit_index) as invalidate:
            d._set_preview_elevation_filter(ElevationFilter())
            d._set_preview_roles_visible(True)
            request.assert_not_called()
            invalidate.assert_not_called()
        self.assertIsNone(getattr(d, '_preview_visibility_pending', None))

    def test_nonprepared_partial_paths_keep_direct_sources_and_candidate_hits(self):
        d = self.d
        d.PREVIEW_PAN_PREPARE_MARGIN = 0.
        d._draw_preview()
        self.settled()
        before = d.performance_diagnostics.full_scene_rebuilds
        for action in (lambda: self.role(False), lambda: self.role(True),
                       lambda: d._set_preview_elevation_filter(ElevationFilter('exact', -6000)),
                       lambda: d._set_preview_elevation_filter(ElevationFilter())):
            candidates = d.canvas_candidate_hit_points
            with patch.object(d, '_update_source_layer_visibility', wraps=d._update_source_layer_visibility) as project:
                action()
                self.assertFalse(d.render_scheduler.dirty & RenderDirty.FULL_SCENE)
                project.assert_called_once()
                self.case.pump()
                project.assert_called_once()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            self.assertIs(d.canvas_candidate_hit_points, candidates)
            self.assertIsNone(d._preview_visibility_pending)
            self.case.reference.compare()

    def test_pending_completion_cannot_clear_a_newer_request(self):
        d = self.d
        self.role(False)
        old = d._preview_visibility_pending
        generation = d._preview_render_generation
        self.role(True)
        latest = d._preview_visibility_pending
        d._finish_preview_visibility_update(old, RenderDirty.FULL_SCENE, generation-1)
        self.assertIs(d._preview_visibility_pending, latest)
        self.settled()
        self.assertIsNone(d._preview_visibility_pending)

    def test_request_during_render_keeps_pending_until_the_latest_update(self):
        d = self.d
        self.role(False)
        draw = d._draw_engineering_members
        fired = False
        def change_then_draw():
            nonlocal fired
            if not fired:
                fired = True
                d._set_preview_elevation_filter(ElevationFilter('exact', -6000))
            draw()
        with patch.object(d, '_draw_engineering_members', side_effect=change_then_draw):
            d.render_scheduler.flush()
            self.assertIsNotNone(d._preview_visibility_pending)
            self.assertTrue(d.render_scheduler.pending)
            self.case.pump()
        self.assertIsNone(d._preview_visibility_pending)
        self.case.reference.compare()

    def test_stale_hover_graphics_hide_without_clearing_selection_or_tree_hover(self):
        d = self.d
        d.selection_state.hovered_component_id = 'W2'
        d._update_preview_selection_overlay()
        before = copy.deepcopy(d.selection_state)
        self.role(False)
        self.assertEqual(before, d.selection_state)
        for key in ('hovered_component', 'component_tooltip_bg', 'component_tooltip'):
            self.assertEqual(d.canvas.itemcget(d.preview_scene.selection_items[key], 'state'), 'hidden')
        d._sync_candidate_tree_hover.assert_not_called()
        self.settled()

    def test_candidate_and_endpoint_interaction_flush_once_before_use(self):
        d = self.d
        d._set_preview_elevation_filter(ElevationFilter('exact', -6000))
        point = d._candidate_canvas_point(d.candidate_point_store.get('W1', 'P1'))
        with patch.object(d.render_scheduler, 'flush', wraps=d.render_scheduler.flush) as flush:
            self.assertEqual(d._pending_endpoint_hits(point), ('start',))
            self.assertEqual(flush.call_count, 1)
        self.assertIsNone(d._preview_visibility_pending)
        self.assertTrue(d.canvas_candidate_hit_points)

    def test_exact_zero_and_unset_are_independent_native_memberships(self):
        d = self.d
        d._review_snapshot.elevation_values = {('waler', 'W1'): MemberElevation(0),
                                              ('waler', 'W2'): MemberElevation(None)}
        for choice, ids in ((ElevationFilter('exact', 0), {'W1'}),
                           (ElevationFilter('unset'), {'W2'}),
                           (ElevationFilter(), {'W1', 'W2'})):
            before = d.performance_diagnostics.full_scene_rebuilds
            d._set_preview_elevation_filter(choice)
            self.settled()
            self.assertEqual(set(d.preview_scene.component_items), ids)
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
            self.assertTrue(d.role_visibility_vars['waler'].get())

    def test_shared_source_union_and_qualified_source_reading_remain_distinct(self):
        d = self.d
        d.result.walers = (d.result.walers[0], replace(d.result.walers[1], source_handles=('H_W1',)))
        d._preview_elevation_projection_cache = None
        d._draw_preview()
        self.settled()
        for value, ids in ((-3500, {'W1'}), (-6000, {'W2'})):
            d._set_preview_elevation_filter(ElevationFilter('exact', value))
            self.settled()
            self.assertEqual(set(d.preview_scene.component_items), ids)
            self.assertTrue(all(d.canvas.itemcget(i, 'state') != 'hidden'
                                for i in d.preview_scene.source_handle_items['H_W1']))
        d.result.source_member_catalogue = (('waler', Event(id='SRC', source_handles=('H_W1',))),)
        d._review_snapshot.elevation_values = {**d._review_snapshot.elevation_values,
                                              ('waler', 'SRC'): MemberElevation(-7000)}
        d._set_preview_elevation_filter(ElevationFilter('exact', -3500))
        self.settled()
        self.assertEqual(set(d.preview_scene.component_items), {'W1'})
        self.assertTrue(all(d.canvas.itemcget(i, 'state') == 'hidden'
                            for i in d.preview_scene.source_handle_items['H_W1']))
        d._set_preview_elevation_filter(ElevationFilter('exact', -7000))
        self.settled()
        self.assertFalse(d.preview_scene.component_items)
        self.assertTrue(all(d.canvas.itemcget(i, 'state') != 'hidden'
                            for i in d.preview_scene.source_handle_items['H_W1']))

    def test_filter_pending_immediate_pan_reuses_new_coverage_and_releases_once(self):
        d = self.d
        for action in (lambda: self.role(False),
                       lambda: d._set_preview_elevation_filter(ElevationFilter('exact', -6000))):
            before = d.performance_diagnostics.full_scene_rebuilds
            action()
            with patch.object(d.render_scheduler, 'flush', wraps=d.render_scheduler.flush) as flush:
                d._start_canvas_pan(Event(x=200, y=200))
                self.assertEqual(flush.call_count, 1)
            self.assertIsNone(d._preview_visibility_pending)
            self.assertTrue(d._pan_gesture.active)
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
            d._drag_canvas_pan(Event(x=202, y=201))
            self.case.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
            self.case.reference.compare()
            d._end_canvas_pan(Event(x=202, y=201))
            self.settled()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+2)
            d._end_canvas_pan(Event(x=202, y=201))
            self.case.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+2)

    def test_active_pan_filter_keeps_latest_target_and_discards_late_timer(self):
        d = self.d
        for action in (lambda: self.role(False),
                       lambda: d._set_preview_elevation_filter(ElevationFilter('exact', -6000))):
            d._start_canvas_pan(Event(x=200, y=200))
            d._drag_canvas_pan(Event(x=203, y=201))
            target = d._pan_gesture.target
            before = d.performance_diagnostics.full_scene_rebuilds
            action()
            self.assertEqual(d._pan_gesture.target, target)
            self.assertFalse(d._pan_gesture.active)
            self.assertTrue(d.render_scheduler.dirty & RenderDirty.FULL_SCENE)
            self.settled()
            for actual, expected in zip(d.preview_view_bounds, target):
                self.assertAlmostEqual(actual, expected, delta=1e-10)
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
            d._end_canvas_pan(Event(x=800, y=400))
            self.case.pump()
            for actual, expected in zip(d.preview_view_bounds, target):
                self.assertAlmostEqual(actual, expected, delta=1e-10)
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)

    def test_hidden_reopen_and_replacement_adopt_only_the_new_canvas(self):
        d = self.d
        before = copy.deepcopy(d.selection_state)
        d._hide_preview_window()
        self.case.pump()
        state = d.preview_window.state()
        self.role(False)
        self.case.pump()
        self.assertIsNotNone(d._preview_visibility_pending)
        self.assertFalse(d._ensure_preview_visibility_current())
        self.assertEqual(d.preview_window.state(), state)
        d.preview_window.deiconify()
        d._draw_preview()
        self.settled()
        self.assertIsNone(d._preview_visibility_pending)
        self.role(True)
        old = d._preview_visibility_pending
        d._create_preview_canvas(d.preview_window)
        self.assertIsNot(d.canvas, old[0])
        self.assertIsNot(d._preview_visibility_pending, old)
        self.settled()
        self.assertIsNone(d._preview_visibility_pending)
        self.assertEqual(before, d.selection_state)

    def test_destroy_pending_does_not_flush_or_use_any_hits(self):
        d = self.d
        self.role(False)
        before = copy.deepcopy(d.selection_state)
        d.preview_window.destroy()
        self.case.pump()
        with patch.object(d.render_scheduler, 'flush', wraps=d.render_scheduler.flush) as flush:
            self.assertFalse(d._ensure_preview_visibility_current())
            self.assertEqual(d._pending_endpoint_hits((1., 1.)), ())
            self.assertEqual(d._error_source_hits((1., 1.)), ())
            flush.assert_not_called()
        self.assertEqual(before, d.selection_state)

    def test_pending_replacement_keeps_outside_mask_and_annotations_dormant(self):
        d = self.d
        outside = d._pan_coverage.outside_items(d.preview_view_bounds)
        self.assertTrue(outside)
        d.preview_renderer.create_text('zone_annotations', 20, 20, text='stale')
        self.role(False)
        d._update_source_layer_visibility()  # The independent direct-source entry.
        self.assertTrue(all(d.canvas.itemcget(i, 'state') == 'hidden' for i in outside))
        self.settled()
        self.assertFalse(d.preview_scene.zone_annotation_items)
        self.assertTrue(d._pan_coverage.ready)
        self.assertTrue(all(d.canvas.itemcget(i, 'state') == 'hidden'
                            for i in d._pan_coverage.outside_items(d.preview_view_bounds)))

    def test_invalid_canvas_size_keeps_pending_until_a_valid_redraw(self):
        d = self.d
        self.role(False)
        with patch.object(d.canvas, 'winfo_width', return_value=1):
            d.render_scheduler.flush()
            self.assertIsNotNone(d._preview_visibility_pending)
            self.assertFalse(d._ensure_preview_visibility_current())
        d._draw_preview()
        self.settled()
        self.assertIsNone(d._preview_visibility_pending)

    def test_filter_full_rebuilds_waler_and_corner_current_tool_overlays(self):
        d = self.d
        d.waler_adjustment_preview_plan = Event(new_waler=d.result.walers[0],
            strut_changes=(), brace_changes=(), corner_brace_changes=())
        d.corner_brace_repair_plan = Event(residual_segments=(((1., 1.), (9., 1.)),))
        candidate = Event(world_start=(1., 1.), world_end=(9., 2.), positional_anchor=(1., 1.))
        d._selected_corner_brace_repair_candidate = lambda: candidate
        d._draw_preview()
        self.settled()
        for action in (lambda: self.role(False),
                       lambda: d._set_preview_elevation_filter(ElevationFilter('exact', -6000))):
            action()
            self.settled()
            self.assertTrue(d._waler_adjustment_overlay_items)
            self.assertTrue(d._corner_brace_repair_overlay_items)
