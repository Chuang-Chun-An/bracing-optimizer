"""Selection refresh contracts against an independent native full renderer."""
import copy
from dataclasses import replace
from types import SimpleNamespace as Event
import unittest
from unittest.mock import patch

import test_dxf_preview_pan_prepared as prepared
from dxf_import.candidate_points import CandidatePointStore
from dxf_import.models import CandidatePoint
from dxf_import.preview import RenderDirty
import test_dxf_preview_interaction_refresh as interaction


class LocalRefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepared.PreparedNativePanTests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        prepared.PreparedNativePanTests.tearDownClass()

    def setUp(self):
        self.case = prepared.PreparedNativePanTests()
        self.case.setUp()
        self.d = d = self.case.d
        d._selected_member = lambda: d._member_by_id(d.selection_state.selected_component_id)
        store = CandidatePointStore(.01)
        for index, member in enumerate(d.result.walers):
            store.register_component(member.id, tuple(
                CandidatePoint(f'P{n}', (x, index*4.), (x, index*4.), 'exact', f'Point {n}')
                for n, x in enumerate((1., 9., 1500. if index else 5.), 1)))
        d.candidate_point_store = d.selection_controller.candidate_store = store
        d.selection_controller.request_render = d.render_scheduler.request
        if hasattr(d, '_request_selection_render'):
            d.selection_controller.request_render = d._request_selection_render
        d._draw_preview()
        self.case.pump()

    def tearDown(self):
        self.case.tearDown()

    def assert_native_layer_order(self):
        """Compare actual native drawing positions, including hidden items."""
        d = self.d
        positions = {item: index for index, item in enumerate(d.canvas.find_all())}
        previous = []
        for layer in d.preview_renderer.LAYERS:
            current = [positions[item] for item in d.canvas.find_withtag(layer)]
            if current:
                if previous:
                    self.assertLess(max(previous), min(current), layer)
                previous = current

    def test_property_only_candidate_and_each_pending_skip_restore_and_pan_once(self):
        d = self.d
        # Real repair projections overlap candidate/selection/pending lines.
        d.waler_adjustment_preview_plan = Event(new_waler=d.result.walers[0],
            strut_changes=(), brace_changes=(), corner_brace_changes=())
        d.corner_brace_repair_plan = Event(residual_segments=(((1., 0.), (9., 0.)),))
        candidate = Event(world_start=(1., 0.), world_end=(9., 0.), positional_anchor=(1., 0.))
        d._selected_corner_brace_repair_candidate = lambda: candidate
        original = copy.deepcopy(d.result)
        for kind in ('candidate', 'swap', 'restore', 'cancel'):
            with self.subTest(kind=kind):
                state = d.selection_state
                state.selected_component_id = 'W1'
                state.selected_candidate_point_id = 'P1'
                state.selected_start_point_id, state.selected_end_point_id = 'P1', 'P2'
                pair = ('P2', 'P1') if kind in ('restore', 'cancel') else ('P1', 'P2')
                state.pending_start_point_id, state.pending_end_point_id = pair
                d._draw_preview()
                self.case.pump()
                ids = tuple(d.canvas.find_all())
                candidates = dict(d.preview_scene.candidate_point_items)
                hits = (d.canvas_member_hit_lines, d.canvas_candidate_hit_points,
                        d.canvas_error_source_hit_lines)
                coverage = d._pan_coverage
                full = d.performance_diagnostics.full_scene_rebuilds
                initial = copy.deepcopy(state)
                operation = {'candidate': lambda: d.selection_controller.select_candidate_point('P2', 'canvas'),
                    'swap': d.selection_controller.swap_pending_points,
                    'restore': d.selection_controller.restore_recommended_points,
                    'cancel': d.selection_controller.cancel_pending}[kind]
                with patch.object(d, '_restore_preview_layer_order', wraps=d._restore_preview_layer_order) as restore, \
                     patch.object(d.canvas, 'tag_raise', wraps=d.canvas.tag_raise) as raises, \
                     patch.object(d.canvas, 'delete', wraps=d.canvas.delete) as deletes:
                    operation()
                    # Exercise pending flush on the same immediate press.
                    d._start_canvas_pan(Event(x=200, y=200))
                    restore.assert_not_called()
                    raises.assert_not_called()
                    deletes.assert_not_called()
                self.assertNotEqual(initial, state)
                self.assertEqual(full, d.performance_diagnostics.full_scene_rebuilds)
                self.assertEqual(ids, tuple(d.canvas.find_all()))
                self.assertEqual(candidates, d.preview_scene.candidate_point_items)
                for old, new in zip(hits, (d.canvas_member_hit_lines, d.canvas_candidate_hit_points,
                                          d.canvas_error_source_hit_lines)):
                    self.assertIs(old, new)
                self.assertIs(coverage, d._pan_coverage)
                self.assert_native_layer_order()
                # Overlapping candidate and selected marker use native order.
                x, y = d._candidate_canvas_point(d.candidate_point_store.get('W1', state.selected_candidate_point_id))
                overlap = list(d.canvas.find_overlapping(x-10, y-10, x+10, y+10))
                base = candidates[state.selected_candidate_point_id]
                marker = d.preview_scene.selection_items['selected_candidate']
                self.assertIn(base, overlap)
                self.assertIn(marker, overlap)
                self.assertLess(overlap.index(base), overlap.index(marker))
                self.case.reference.compare()
                d._drag_canvas_pan(Event(x=203, y=201))
                self.case.pump()
                self.assertEqual(full, d.performance_diagnostics.full_scene_rebuilds)
                self.assert_native_layer_order()
                self.case.reference.compare()
                d._end_canvas_pan(Event(x=203, y=201))
                self.case.pump()
                self.assertEqual(full+1, d.performance_diagnostics.full_scene_rebuilds)
                self.case.reference.compare()
        self.assertEqual(original, d.result)

    def test_local_missing_selection_or_temporary_items_restore_native_order(self):
        d = self.d
        for layer in ('selection_overlay', 'temporary_overlay'):
            with self.subTest(layer=layer):
                d.selection_state.selected_candidate_point_id = 'P1'
                d._draw_preview()
                self.case.pump()
                full = d.performance_diagnostics.full_scene_rebuilds
                with patch.object(d, '_restore_preview_layer_order', wraps=d._restore_preview_layer_order) as restore:
                    d.preview_renderer.delete_layer(layer)
                    d.selection_controller.select_candidate_point('P2', 'canvas')
                    self.case.pump()
                    self.assertGreater(restore.call_count, 0)
                self.assertEqual(full, d.performance_diagnostics.full_scene_rebuilds)
                self.assert_native_layer_order()
                self.case.reference.compare()

    def test_temporary_helper_restores_created_hidden_item_and_unknown_proof(self):
        d = self.d
        # Direct helper is conservative even when a caller requests preservation.
        d.selection_state.selected_start_point_id = d.selection_state.pending_start_point_id
        d.selection_state.selected_end_point_id = d.selection_state.pending_end_point_id
        d._draw_preview()
        self.case.pump()
        d.preview_renderer.delete_layer('temporary_overlay')
        with patch.object(d, '_restore_preview_layer_order', wraps=d._restore_preview_layer_order) as restore:
            d._update_temporary_line_overlay(preserve_layer_order=True)
            restore.assert_called_once()
        self.assertEqual(d.canvas.itemcget(d.preview_scene.pending_line_item, 'state'), 'hidden')
        self.assert_native_layer_order()
        self.case.reference.compare()
        with patch.object(d, '_ensure_preview_overlay_items', return_value=None), \
             patch.object(d, '_restore_preview_layer_order', wraps=d._restore_preview_layer_order) as restore:
            d._update_preview_selection_overlay(preserve_layer_order=True)
            d._update_temporary_line_overlay(preserve_layer_order=True)
            self.assertEqual(restore.call_count, 2)
        self.assert_native_layer_order()

    def test_candidate_replacement_canvas_replacement_and_fallback_keep_restore(self):
        d = self.d
        before = set(d.preview_scene.candidate_point_items.values())
        with patch.object(d, '_restore_preview_layer_order', wraps=d._restore_preview_layer_order) as restore:
            d.selection_controller.select_component('W2', 'canvas')
            self.case.pump()
            self.assertGreater(restore.call_count, 0)
        self.assertFalse(before & set(d.preview_scene.candidate_point_items.values()))
        self.assert_native_layer_order()
        self.case.reference.compare()
        for control in ('canvas', 'fallback', 'membership'):
            with self.subTest(control=control):
                full = d.performance_diagnostics.full_scene_rebuilds
                with patch.object(d, '_restore_preview_layer_order', wraps=d._restore_preview_layer_order) as restore:
                    if control == 'canvas':
                        old = d.canvas
                        d._create_preview_canvas(d.preview_window)
                        self.assertIsNot(old, d.canvas)
                        self.case.pump()
                    else:
                        d.selection_state.selected_candidate_point_id = 'P1'
                        d._draw_preview()
                        self.case.pump()
                        full = d.performance_diagnostics.full_scene_rebuilds
                        # Unknown registration or layer membership forces FULL.
                        if control == 'membership':
                            d.canvas.addtag_withtag('temporary_overlay',
                                d.preview_scene.candidate_point_items['P1'])
                        else:
                            d.canvas.create_line(0, 0, 1, 1, tags=('temporary_overlay',))
                        restore.reset_mock()
                        d.selection_controller.select_candidate_point('P2', 'canvas')
                        self.case.pump()
                    self.assertGreater(restore.call_count, 0)
                self.assertEqual(full+1, d.performance_diagnostics.full_scene_rebuilds)
                self.assert_native_layer_order()
                self.case.reference.compare()

    def compare(self):
        self.case.reference.compare()
        d = self.d
        endpoints = copy.deepcopy(d._pending_endpoint_hits((300, 200)))
        zoom = d.preview_zoom_factor
        state = copy.deepcopy(d.selection_state)
        # A separate viewport/scene is checked above; also compare metadata and
        # on-demand endpoints against a normal full refresh of the current UI.
        d._rebuild_preview_scene()
        self.assertEqual(state, d.selection_state)
        self.assertEqual(endpoints, d._pending_endpoint_hits((300, 200)))
        self.assertAlmostEqual(zoom, d.preview_zoom_factor)

    def test_member_candidate_pending_match_independent_full_renderer(self):
        d = self.d
        original = copy.deepcopy(d.result)
        for member in ('W2', 'W1', 'W2'):
            d.selection_controller.select_component(member, 'canvas')
            self.case.pump()
            self.compare()
        for point in ('P1', 'P2', 'P3'):
            d.selection_controller.select_candidate_point(point, 'candidate_tree')
            self.case.pump()
            self.compare()
        for operation in (d.selection_controller.swap_pending_points,
                          d.selection_controller.restore_recommended_points,
                          d.selection_controller.cancel_pending):
            operation()
            self.case.pump()
            self.compare()
        self.assertEqual(original, d.result)

    def test_member_keeps_base_ids_hits_and_immediate_pan_uses_new_overlays(self):
        d = self.d
        coverage = d._pan_coverage
        facts = tuple(coverage.facts)
        groups = tuple(coverage.groups)
        base = {i for layer, ids in d._preview_local_base_items for i in ids}
        member_hits = d.canvas_member_hit_lines
        error_hits = d.canvas_error_source_hit_lines
        before = d.performance_diagnostics.full_scene_rebuilds
        with patch.object(d, '_rebuild_error_source_hit_index', wraps=d._rebuild_error_source_hit_index) as error:
            d.selection_controller.select_component('W2', 'canvas')
            # Press flushes the pending member selection in this same event.
            d._start_canvas_pan(Event(x=200, y=200))
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            error.assert_not_called()
        self.assertIs(coverage, d._pan_coverage)
        self.assertEqual(facts, tuple(coverage.facts))
        self.assertEqual(groups, tuple(coverage.groups))
        self.assertEqual(base, {i for layer, ids in d._preview_local_base_items for i in ids})
        self.assertIs(member_hits, d.canvas_member_hit_lines)
        self.assertIs(error_hits, d.canvas_error_source_hit_lines)
        self.assertEqual({key for key, _ in d.canvas_candidate_hit_points}, {'P1','P2','P3'})
        self.assertNotEqual(set(coverage.item_ids), set(d.canvas.find_all()))
        d._drag_canvas_pan(Event(x=202, y=201))
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.case.reference.compare()
        d._end_canvas_pan(Event(x=202, y=201))
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.case.reference.compare()

    def test_member_coalescing_same_noop_and_unknown_late_full(self):
        d = self.d
        before = d.performance_diagnostics.full_scene_rebuilds
        for member in ('W2','W1','W2','W2'):
            d.selection_controller.select_component(member, 'programmatic')
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.compare()
        for dirty in (RenderDirty.CANDIDATE_LAYER, RenderDirty.COMPONENT_SELECTION,
                      RenderDirty.FULL_SCENE, RenderDirty.SOURCE_STYLE):
            before = d.performance_diagnostics.full_scene_rebuilds
            d.selection_controller.select_component('W1' if d.selected_member_id=='W2' else 'W2', 'canvas')
            d.render_scheduler.request(dirty)
            self.case.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
            self.case.reference.compare()

    def test_stable_role_and_elevation_filters_keep_minimum_selection_local(self):
        from dxf_import.preview_visibility import ElevationFilter
        d = self.d
        for filtered in ('role','elevation'):
            with self.subTest(filtered=filtered):
                d.role_visibility_vars['waler'].set(filtered!='role')
                d.preview_elevation_filter = ElevationFilter('exact',-3500) if filtered=='elevation' else ElevationFilter()
                d.selection_state.selected_component_id = 'W1'
                d._draw_preview()
                self.case.pump()
                base = {item for _layer,items in d._preview_local_base_items for item in items}
                before = d.performance_diagnostics.full_scene_rebuilds
                d.selection_controller.select_component('W2','canvas')
                self.case.pump()
                self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before)
                self.assertEqual(base,{item for _layer,items in d._preview_local_base_items for item in items})
                self.assertNotIn('W2',{key for key,*_points in d.canvas_member_hit_lines})
                self.case.reference.compare()

    def test_request_and_flush_both_reject_changed_data_mode_focus_and_view(self):
        d = self.d
        for phase in ('before_request', 'before_flush'):
            for change in ('data', 'mode', 'focus', 'view', 'revision', 'snapshot'):
                with self.subTest(phase=phase, change=change):
                    d.selection_state.mode = 'idle'
                    d.focus_handles.clear()
                    d._draw_preview()
                    self.case.pump()
                    member = 'W1' if d.selected_member_id == 'W2' else 'W2'
                    before = d.performance_diagnostics.full_scene_rebuilds
                    def mutate():
                        if change == 'data':
                            points = d.candidate_point_store.component_points(member)
                            d.candidate_point_store.register_component(member, tuple(replace(p, world_point=(p.world_point[0]+1, p.world_point[1])) for p in points))
                        elif change == 'mode':
                            if phase == 'before_request':
                                d.selection_controller.begin_pick_start()
                            else:
                                d.selection_state.mode = 'pick_start'
                        elif change == 'focus':
                            d.focus_handles = {'ERR'}
                        elif change == 'view':
                            d.preview_view_bounds = tuple(value+1. for value in d.preview_view_bounds)
                        elif change == 'snapshot':
                            d._review_snapshot = copy.copy(d._review_snapshot)
                        else:
                            d.review_workflow.revision += 1
                    if phase == 'before_request':
                        mutate()
                    d.selection_controller.select_component(member, 'canvas')
                    if phase == 'before_flush':
                        mutate()
                    self.case.pump()
                    self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
                    self.case.reference.compare()

    def test_partial_local_failure_repairs_once_and_failed_full_never_certifies(self):
        d = self.d
        for method in ('_rebuild_candidate_overlay', '_update_preview_selection_overlay',
                       '_qualify_preview_local_base'):
            with self.subTest(method=method):
                original = getattr(d, method)
                calls = []
                def fail_once(*args, **kwargs):
                    value = original(*args, **kwargs)
                    calls.append(True)
                    if len(calls) == 1:
                        raise RuntimeError('injected '+method)
                    return value
                before = d.performance_diagnostics.full_scene_rebuilds
                with patch.object(d, method, fail_once):
                    d.selection_controller.select_component('W1' if d.selected_member_id=='W2' else 'W2', 'canvas')
                    self.case.pump()
                self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
                self.assertIn('injected', d._preview_local_fallback)
                self.case.reference.compare()
        d.selection_controller.select_component('W1' if d.selected_member_id=='W2' else 'W2', 'canvas')
        with patch.object(d, '_qualify_preview_local_base', side_effect=RuntimeError('local')), \
             patch.object(d, '_rebuild_preview_scene_contents', side_effect=RuntimeError('full')):
            with self.assertRaisesRegex(RuntimeError, 'full'):
                d.render_scheduler.flush()
        self.assertIsNone(d._preview_local_stamp)
        self.assertIsNone(d._pan_coverage)
        d._rebuild_preview_scene()
        self.case.reference.compare()

    def test_pick_data_rebuild_focus_and_unknown_requests_keep_normal_reference(self):
        d = self.d
        for operation in (d.selection_controller.begin_pick_start,
                          lambda: d.selection_controller.select_candidate_point('P1', 'canvas'),
                          d.selection_controller.begin_pick_end,
                          d.selection_controller.cancel_pick):
            operation()
            self.case.pump()
            self.compare()
        points = d.candidate_point_store.component_points('W1')
        d.candidate_point_store.register_component('W1', (replace(points[0], valid_for=('end',)),))
        d.render_scheduler.request(RenderDirty.CANDIDATE_LAYER)
        self.case.pump()
        self.compare()

    def test_live_resource_boundaries_and_stale_registration(self):
        d = self.d
        coverage = d._pan_coverage
        d._qualify_preview_local_base()
        count, grouped, visible, normal = d._preview_local_resource
        self.assertEqual(normal, count-grouped+visible)
        with patch.object(coverage, 'max_items', count):
            d._qualify_preview_local_base()
        with patch.object(coverage, 'max_items', count-1):
            with self.assertRaisesRegex(RuntimeError, 'local_native_item_budget'):
                d._qualify_preview_local_base()
        with patch.object(coverage, 'max_ratio', count/max(normal, 1)):
            d._qualify_preview_local_base()
        with patch.object(coverage, 'max_ratio', (count-.5)/max(normal, 1)):
            with self.assertRaisesRegex(RuntimeError, 'local_native_item_ratio'):
                d._qualify_preview_local_base()
        item = d.canvas.create_line(0, 0, 1, 1, tags=('temporary_overlay',))
        with self.assertRaisesRegex(RuntimeError, 'local_registration'):
            d._qualify_preview_local_base()
        d.canvas.delete(item)
        d.preview_scene.item_to_candidate_point[999999] = 'stale'
        with self.assertRaisesRegex(RuntimeError, 'local_candidate_index'):
            d._qualify_preview_local_base()

    def test_native_5000_boundary_includes_hidden_unculled_items(self):
        d = self.d
        for _ in range(5000-len(d.canvas.find_all())):
            d.preview_renderer.create_line('temporary_overlay', 0, 0, 0, 0, state='hidden')
        d._qualify_preview_local_base()
        self.assertEqual(d._preview_local_resource[0], 5000)
        d.preview_renderer.create_line('temporary_overlay', 0, 0, 0, 0, state='hidden')
        with self.assertRaisesRegex(RuntimeError, 'local_native_item_budget'):
            d._qualify_preview_local_base()

    def test_normal_unprepared_scene_has_no_global_5000_limit(self):
        d = self.d
        d.PREVIEW_PAN_PREPARE_MARGIN = 0.
        d._rebuild_preview_scene()
        for _ in range(5001-len(d.canvas.find_all())):
            d.preview_renderer.create_line('temporary_overlay',0,0,0,0,state='hidden')
        before = d.performance_diagnostics.full_scene_rebuilds
        d.selection_controller.select_component('W2','canvas')
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.assertGreater(len(d.canvas.find_all()),5000)

    def test_exact_four_times_live_ratio_accepts_local_selection(self):
        from dxf_import.models import SourceGeometry
        from dxf_import.preview_pan import PreparedPanScene
        d = self.d
        d._qualify_preview_local_base()
        normal = d._preview_local_resource[3]
        d.result.source_geometry += tuple(SourceGeometry('beam',f'RATIO-{i}',
            ((2.,10.5),(8.,10.5)),False) for i in range(3*normal))
        d._draw_preview()
        self.case.pump()
        self.assertIsInstance(d._pan_coverage,PreparedPanScene)
        d._qualify_preview_local_base()
        count,_g,_v,normal = d._preview_local_resource
        self.assertEqual(count,4*normal)
        before = d.performance_diagnostics.full_scene_rebuilds
        d.selection_controller.select_component('W2','canvas')
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before)
        self.assertEqual(d._preview_local_resource[0],4*d._preview_local_resource[3])
        self.case.reference.compare()

    def test_candidate_preserves_layer_hits_and_pending_then_immediate_pan(self):
        d = self.d
        before = d.performance_diagnostics.full_scene_rebuilds
        items = dict(d.preview_scene.candidate_point_items)
        hits = d.canvas_candidate_hit_points
        coverage = d._pan_coverage
        pending = (d.selection_state.pending_start_point_id, d.selection_state.pending_end_point_id)
        for point in ('P1','P2','P3','P3'):
            with patch.object(d, '_rebuild_candidate_overlay', wraps=d._rebuild_candidate_overlay) as layer:
                d.selection_controller.select_candidate_point(point, 'candidate_tree')
                self.case.pump()
                self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
                self.assertEqual(items, d.preview_scene.candidate_point_items)
                self.assertIs(hits, d.canvas_candidate_hit_points)
                layer.assert_not_called()
            self.case.reference.compare()
        self.assertEqual(pending, (d.selection_state.pending_start_point_id, d.selection_state.pending_end_point_id))
        d.selection_controller.select_candidate_point('P1', 'canvas')
        d._start_canvas_pan(Event(x=200, y=200))
        self.assertIs(coverage, d._pan_coverage)
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        d._drag_canvas_pan(Event(x=203, y=201))
        self.case.pump()
        self.case.reference.compare()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        d._end_canvas_pan(Event(x=203, y=201))
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)

    def test_candidate_data_removal_validity_pick_and_recenter_keep_full(self):
        d = self.d
        for change in ('rebuild','remove','position','valid_for','pick','recenter'):
            with self.subTest(change=change):
                d.selection_state.mode = 'idle'
                d.selection_state.selected_candidate_point_id = ''
                points = tuple(CandidatePoint(f'P{i}', (float(i),0.), (float(i),0.), 'exact', f'point {i}') for i in (1,2,3))
                d.candidate_point_store.register_component('W1', points)
                d.selection_state.selected_component_id = 'W1'
                d._draw_preview()
                self.case.pump()
                before = d.performance_diagnostics.full_scene_rebuilds
                if change == 'rebuild':
                    d.candidate_point_store.rebuild(())
                    d.candidate_point_store.register_component('W1', points)
                elif change in ('remove','position','valid_for'):
                    updated = points[1:] if change=='remove' else (replace(points[0], **({'world_point':(100.,100.)} if change=='position' else {'valid_for':('end',)})), *points[1:])
                    d.candidate_point_store.register_component('W1', updated)
                elif change == 'pick':
                    d.selection_controller.begin_pick_end()
                else:
                    d.preview_viewport.recenter((100.,100.))
                d.selection_controller.select_candidate_point('P2', 'canvas')
                self.case.pump()
                self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
                self.assertEqual({p.id for p in d.candidate_point_store.component_points('W1')},
                                 {key for key, _ in d.canvas_candidate_hit_points})
                self.case.reference.compare()

    def test_real_candidate_entry_recenters_and_pick_targets_follow_current_eligibility(self):
        d = self.d
        d.selection_controller.select_component('W2','canvas')
        self.case.pump()
        before = d.performance_diagnostics.full_scene_rebuilds
        bounds = d.preview_view_bounds
        d._select_candidate_point('P3',center_if_hidden=True,source='candidate_tree')
        self.case.pump()
        self.assertNotEqual(d.preview_view_bounds,bounds)
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
        self.case.reference.compare()
        points = d.candidate_point_store.component_points('W2')
        d.candidate_point_store.register_component('W2',(replace(points[0],valid_for=('end',)),*points[1:]))
        d._draw_preview()
        self.case.pump()
        d.selection_controller.begin_pick_start()
        self.case.pump()
        self.assertNotIn('P1',{key for key,_point in d.canvas_candidate_hit_points})
        self.assertFalse(d.selection_controller.select_candidate_point('P1','canvas'))
        self.assertEqual(d.selection_state.mode,'pick_start')
        before = d.performance_diagnostics.full_scene_rebuilds
        d._select_candidate_point('P2',source='canvas')
        self.case.pump()
        self.assertEqual(d.selection_state.mode,'idle')
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
        self.assertIn('P1',{key for key,_point in d.canvas_candidate_hit_points})
        self.case.reference.compare()

    def test_idle_pending_tools_preserve_formal_state_and_pan_once(self):
        d = self.d
        original = copy.deepcopy(d.result)
        for operation in (d.selection_controller.swap_pending_points,
                          d.selection_controller.restore_recommended_points,
                          d.selection_controller.cancel_pending):
            d.selection_state.pending_start_point_id = 'P1'
            d.selection_state.pending_end_point_id = 'P2'
            d._draw_preview()
            self.case.pump()
            coverage = d._pan_coverage
            hits = d.canvas_candidate_hit_points
            before = d.performance_diagnostics.full_scene_rebuilds
            operation()
            d._start_canvas_pan(Event(x=200, y=200))
            self.assertIs(coverage, d._pan_coverage)
            self.assertIs(hits, d.canvas_candidate_hit_points)
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            self.case.reference.compare()
            d._drag_canvas_pan(Event(x=203, y=201))
            self.case.pump()
            self.case.reference.compare()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            d._end_canvas_pan(Event(x=203, y=201))
            self.case.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assertEqual(original, d.result)

    def test_association_replacement_and_other_tool_overlays_survive_local_pan(self):
        from dxf_import.models import Strut, Column
        from test_dxf_preview_visibility import _member_arguments
        d = self.d
        column = Column(id='C-local', start=(2.,2.), end=(2.,4.), source_layer='COLUMN',
                        source_handles=('C-local',), reference_point=(2.,3.),
                        source_entity_types=('LINE',), recognition_method='fixture',
                        centerline_computed=False, source_width=1., confidence=1.)
        strut = Strut(**_member_arguments('S-local', (1.,1.), (8.,1.)), associated_columns=(column.id,), from_waler='W1', to_waler='W2')
        d.result.columns = (column,)
        d.result.struts = (strut,)
        d._member_by_id = lambda key: next((m for m in (*d.result.walers, *d.result.struts, *d.result.columns) if m.id==key), None)
        d.selection_controller.member_lookup = d._member_by_id
        d.candidate_point_store.register_component(strut.id, ())
        d.waler_adjustment_preview_plan = Event(new_waler=d.result.walers[0], strut_changes=(), brace_changes=(), corner_brace_changes=())
        d.corner_brace_repair_plan = Event(residual_segments=(((0.,1.),(9.,1.)),))
        candidate = Event(world_start=(1.,1.), world_end=(8.,2.), positional_anchor=(1.,1.))
        d._selected_corner_brace_repair_candidate = lambda: candidate
        d._draw_preview()
        self.case.pump()
        waler = set(d._waler_adjustment_overlay_items)
        corner = set(d._corner_brace_repair_overlay_items)
        before = d.performance_diagnostics.full_scene_rebuilds
        with patch.object(d, '_restore_preview_layer_order', wraps=d._restore_preview_layer_order) as restore:
            d.selection_controller.select_component(strut.id, 'canvas')
            self.case.pump()
            self.assertGreater(restore.call_count, 0)
        self.assert_native_layer_order()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        associations = {i for key,i in d.preview_scene.selection_items.items() if key.startswith('associated::')}
        self.assertTrue(associations)
        self.assertLessEqual(waler|corner, set(d.canvas.find_all()))
        self.case.reference.compare()
        d._start_canvas_pan(Event(x=200, y=200))
        d._drag_canvas_pan(Event(x=203, y=201))
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.case.reference.compare()
        d._end_canvas_pan()
        self.case.pump()
        with patch.object(d, '_restore_preview_layer_order', wraps=d._restore_preview_layer_order) as restore:
            d.selection_controller.select_component('W1','canvas')
            self.case.pump()
            self.assertGreater(restore.call_count, 0)
        self.assert_native_layer_order()
        self.assertFalse({i for key,i in d.preview_scene.selection_items.items() if key.startswith('associated::')})
        self.case.reference.compare()

    def test_pending_line_is_not_first_other_tool_item_and_clear_is_idempotent(self):
        d = self.d
        old = d.preview_scene.pending_line_item
        d.preview_renderer.delete_layer('temporary_overlay')
        other = d.preview_renderer.create_line('temporary_overlay', 1, 2, 3, 4)
        d._ensure_preview_overlay_items()
        pending = d.preview_scene.pending_line_item
        self.assertNotEqual(old, pending)
        self.assertNotEqual(pending, other)
        self.assertEqual(d.preview_scene.temporary_line_items[0], other)
        d._update_temporary_line_overlay()
        self.assertEqual(d.canvas.coords(other), [1., 2., 3., 4.])
        d._restore_preview_layer_order()
        d._check_preview_local_registration()
        for _ in range(2):
            d.preview_renderer.delete_layer('temporary_overlay')
            self.assertIsNone(d.preview_scene.pending_line_item)

    def test_queued_invalidation_keeps_adopted_mask_until_native_replacement(self):
        d = self.d
        self.case.add_incoming_sources()
        outside = d._pan_coverage.outside_items(d.preview_view_bounds)
        self.assertTrue(outside)
        d.render_scheduler.request(RenderDirty.SOURCE_STYLE)
        self.assertIsNone(d._pan_coverage)
        # The viewport may already contain a newer zoom/fit target while the
        # native scene still has the previously adopted mask and coordinates.
        x0,x1,y0,y1 = d.preview_view_bounds
        d.preview_view_bounds = (x0,x1,y0+2.,y1+2.)
        d._update_source_layer_visibility()
        self.assertTrue(all(d.canvas.itemcget(i, 'state') == 'hidden' for i in outside))
        self.case.pump()
        self.case.reference.compare()

    def test_stale_overlay_preparation_inventory_does_not_require_synchronization(self):
        d = self.d
        coverage = d._pan_coverage
        base = {i for group in coverage.groups for i in group.items}
        for item in set(coverage.states)-base:
            coverage.states.pop(item)
            coverage.applied_states.pop(item)
        coverage.item_ids.append(9999999)
        before = d.performance_diagnostics.full_scene_rebuilds
        d.selection_controller.select_component('W2','canvas')
        self.case.pump()
        self.assertIs(d._pan_coverage, coverage)
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.assertIn(9999999, coverage.item_ids)
        d._start_canvas_pan(Event(x=200,y=200))
        d._drag_canvas_pan(Event(x=203,y=201))
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.case.reference.compare()
        d._end_canvas_pan()
        self.case.pump()

    def test_resource_registration_hits_and_culling_failure_use_one_normal_full(self):
        d = self.d
        for failure in ('budget','ratio','registration','hits','culling'):
            with self.subTest(failure=failure):
                d._draw_preview()
                self.case.pump()
                coverage = d._pan_coverage
                before = d.performance_diagnostics.full_scene_rebuilds
                if failure == 'budget':
                    coverage.max_items = 1
                elif failure == 'ratio':
                    coverage.max_ratio = .1
                elif failure == 'registration':
                    d.canvas.create_line(1,2,3,4,tags=('temporary_overlay',))
                elif failure == 'hits':
                    d.canvas_error_source_hit_lines = []
                else:
                    coverage.groups[0].items.append(d.preview_scene.pending_line_item)
                d.selection_controller.select_component('W1' if d.selected_member_id=='W2' else 'W2', 'canvas')
                self.case.pump()
                self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
                self.assertTrue(d._preview_local_fallback)
                self.case.reference.compare()

    def test_hover_after_local_and_real_guard_mismatch_do_not_resnapshot_on_press(self):
        d = self.d
        d.selection_controller.select_component('W2', 'canvas')
        self.case.pump()
        before = d.performance_diagnostics.full_scene_rebuilds
        coverage, guard = d._pan_coverage, d._pan_guard
        d.selection_controller.set_hovered_candidate('P1')
        self.case.pump()
        d._start_canvas_pan(Event(x=200,y=200))
        d._end_canvas_pan(Event(x=200,y=200))
        self.case.pump()
        self.assertIs(coverage, d._pan_coverage)
        self.assertEqual(guard, d._pan_guard)
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        d.focus_member_ids.add('W1')
        d._start_canvas_pan(Event(x=200,y=200))
        self.assertEqual(guard, d._pan_guard)
        d._drag_canvas_pan(Event(x=203,y=201))
        self.case.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assertEqual(d.performance_diagnostics.pan_fallback_reason, 'scene_changed')
        self.case.reference.compare()
        d.focus_handles = {'ERR'}
        d.render_scheduler.request(RenderDirty.SOURCE_STYLE)
        self.case.pump()
        self.compare()


class LocalWorkflowTests(interaction.MemberDetailRefreshTests):
    def open_fixed(self):
        d = self.d
        d._open_preview_window()
        self.pump()
        d.preview_fit_all = False
        d._draw_preview()
        self.pump()

    def test_real_workflow_local_member_detail_pan_zoom_and_formal_refresh(self):
        from tools.dxf_preview_pan_prepared_probe import NormalReference
        self.open_fixed()
        d = self.d
        formal = copy.deepcopy(d.review_workflow.serialize_review_state())
        reference = NormalReference(d, self.root)
        self.addCleanup(reference.close)
        before = d.performance_diagnostics.full_scene_rebuilds
        for member in (self.members[0], self.members[1], self.members[0]):
            with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as panel:
                self.select(member)
                immediate = self.contents()
                self.pump()
                self.assertEqual(panel.call_count, 1)
                self.assertEqual(self.contents(), immediate)
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            reference.compare()
        self.assertEqual(formal, d.review_workflow.serialize_review_state())
        d._start_canvas_pan(Event(x=200, y=200))
        d._end_canvas_pan(Event(x=200, y=200))
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        d._on_canvas_mousewheel(Event(x=300, y=250, delta=120))
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        reference.compare()
        d._refresh_result_views()
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+2)
        reference.compare()

    def test_focus_clearing_refit_and_hidden_member_controls(self):
        self.open_fixed()
        d = self.d
        self.select(self.members[0])
        self.pump()
        d.focus_member_ids = {self.members[0].id}
        d.focus_handles = set(self.members[0].source_handles)
        d._draw_preview()
        self.pump()
        before = d.performance_diagnostics.full_scene_rebuilds
        self.select(self.members[1])
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assertFalse(d.focus_handles)
        self.select(self.members[0], source='component_tree', refit=True)
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+2)

    def test_real_candidate_and_pending_local_keep_serialization_detail_and_zoom(self):
        self.open_fixed()
        d = self.d
        self.select(self.members[0])
        self.pump()
        points = d.candidate_point_store.component_points(d.selected_member_id)
        self.assertGreaterEqual(len(points),3)
        formal = copy.deepcopy(d.review_workflow.serialize_review_state())
        before = d.performance_diagnostics.full_scene_rebuilds
        for point in points[:3]:
            d._select_candidate_point(point.id, source='programmatic')
            self.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            self.assert_fresh_content()
        d.selection_controller.set_pending_pair(points[0].id,points[1].id,'programmatic')
        self.pump()
        for operation in (d.selection_controller.swap_pending_points,
                          d.selection_controller.restore_recommended_points,
                          d.selection_controller.cancel_pending):
            operation()
            self.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            self.assert_fresh_content()
        self.assertEqual(formal,d.review_workflow.serialize_review_state())
        d._on_canvas_mousewheel(Event(x=300,y=250,delta=120))
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)


class LocalColumnLifecycleTests(interaction.ColumnOverlayLifecycleTests):
    def test_current_second_both_and_subject_survive_local_member_pending_and_pan(self):
        from tools.dxf_preview_pan_prepared_probe import NormalReference
        d = self.d
        d.PREVIEW_PAN_PREPARE_MARGIN = .1
        d._selected_member = lambda: d._member_by_id(d.selected_member_id)
        d.selection_controller.request_render = d._request_selection_render
        reference = NormalReference(d, self.case.root)
        self.addCleanup(reference.close)
        formal = copy.deepcopy((d.result, d.review_workflow.world_result, self.plan))
        for choice in ('second','both'):
            d.column_repair_choice_var.set(choice)
            d._draw_preview()
            self.case.pump()
            expected = self.overlay()
            ids = self.assert_registered()
            before = d.performance_diagnostics.full_scene_rebuilds
            d.selection_controller.select_component('W2' if d.selected_member_id=='W1' else 'W1', 'canvas')
            self.case.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            self.assertEqual(self.assert_registered(), ids)
            self.assertEqual(self.overlay(), expected)
            self.assertIs(d.column_repair_plan, self.plan)
            reference.compare()
            d._start_canvas_pan(Event(x=200,y=200))
            d._end_canvas_pan(Event(x=200,y=200))
            self.case.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            self.assertEqual(d.column_repair_choice_var.get(), choice)
            d._start_canvas_pan(Event(x=200,y=200))
            d._drag_canvas_pan(Event(x=203,y=201))
            self.case.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before)
            self.assertEqual(d.column_repair_choice_var.get(),choice)
            reference.compare()
            d._end_canvas_pan(Event(x=203,y=201))
            self.case.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
            self.assertEqual(d.column_repair_choice_var.get(),choice)
            reference.compare()
        self.assertEqual(formal, (d.result, d.review_workflow.world_result, self.plan))


if __name__ == '__main__':
    unittest.main()
