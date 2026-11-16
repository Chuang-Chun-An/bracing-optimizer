import unittest
import copy
from types import SimpleNamespace
from unittest.mock import Mock

from dxf_import.preview import RenderDirty, RenderScheduler, PerformanceDiagnostics, PreviewController, PreviewRenderer
from dxf_import.preview_pan import PanCoverage, PanGesture


class Queue:
    def __init__(self):
        self.callbacks = {}
        self.sequence = 0
        self.delays = []

    def after(self, delay, callback):
        self.sequence += 1
        self.callbacks[self.sequence] = callback
        self.delays.append(delay)
        return self.sequence

    def after_idle(self, callback):
        return self.after(0, callback)

    def cancel(self, token):
        self.callbacks.pop(token, None)

    def flush(self):
        while self.callbacks:
            token = next(iter(self.callbacks))
            self.callbacks.pop(token)()


class PanSchedulingTests(unittest.TestCase):
    def test_latest_input_and_release_win_without_replaying_old_callbacks(self):
        queue = Queue()
        gesture = PanGesture()
        rendered = []
        scheduler = RenderScheduler(queue.after_idle,
                                    lambda dirty: rendered.append((dirty, gesture.target)),
                                    after_delay=queue.after, after_cancel=queue.cancel)
        gesture.begin((0, 100, 0, 100))
        for x in range(1, 50):
            gesture.offer((x, 100+x, 0, 100))
            scheduler.request(RenderDirty.PAN)
        self.assertEqual(len(queue.callbacks), 1)
        late = next(iter(queue.callbacks.values()))
        gesture.finish((70, 170, 0, 100))
        scheduler.discard(RenderDirty.PAN)
        scheduler.request(RenderDirty.FULL_SCENE)
        late()
        self.assertEqual(rendered, [])
        queue.flush()
        self.assertEqual(rendered, [(RenderDirty.FULL_SCENE, (70, 170, 0, 100))])
        self.assertFalse(gesture.finish((99, 199, 0, 100)))

    def test_pan_timer_and_reentrant_dirty_preserve_other_work(self):
        queue = Queue()
        rendered = []
        def render(dirty):
            rendered.append(dirty)
            if len(rendered) == 1:
                scheduler.request(RenderDirty.TREE_SELECTION)
        scheduler = RenderScheduler(queue.after_idle, render, after_delay=queue.after,
                                    after_cancel=queue.cancel)
        scheduler.request(RenderDirty.PAN)
        self.assertEqual(queue.delays, [8])
        scheduler.request(RenderDirty.FULL_SCENE)
        scheduler.discard(RenderDirty.PAN)
        queue.flush()
        self.assertEqual(rendered, [RenderDirty.FULL_SCENE, RenderDirty.TREE_SELECTION])
        scheduler.request(RenderDirty.PAN)
        late = next(iter(queue.callbacks.values()))
        scheduler.close()
        late()
        self.assertEqual(len(rendered), 2)

    def test_no_motion_and_move_back_are_different_gestures(self):
        gesture = PanGesture()
        original = (0, 100, 0, 100)
        gesture.begin(original)
        self.assertFalse(gesture.finish(original))
        gesture.begin(original)
        gesture.offer((1, 101, 0, 100))
        self.assertTrue(gesture.finish(original))
        gesture.adopted(original)
        self.assertIsNone(gesture.target)


class PanCoverageTests(unittest.TestCase):
    def test_new_content_and_exiting_content_require_rebuild(self):
        facts = PanCoverage()
        self.assertTrue(facts.observe(((1, 1), (2, 2)), (0, 10, 0, 10)))
        self.assertFalse(facts.observe(((12, 1), (13, 2)), (0, 10, 0, 10)))
        facts.ready = True
        self.assertTrue(facts.covers((.5, 10.5, 0, 10)))
        self.assertFalse(facts.covers((2, 12, 0, 10)))
        self.assertFalse(facts.covers((3, 13, 0, 10)))

    def test_inclusive_long_line_empty_and_unknown(self):
        facts = PanCoverage()
        self.assertTrue(facts.observe(((-100, 5), (100, 5)), (0, 10, 0, 10)))
        facts.ready = True
        self.assertTrue(facts.covers((10, 20, 5, 15)))
        self.assertFalse(facts.covers((10, 20, 5.01, 15)))
        self.assertFalse(PanCoverage().covers((0, 1, 0, 1)))
        self.assertTrue(PanCoverage(ready=True).covers((0, 1, 0, 1)))


def make_dialog():
    from test_dxf_preview_elevation_filter import ElevationPreviewTests
    from test_dxf_preview_visibility import _Canvas
    from dxf_import.models import CandidatePoint, SelectionState, SourceGeometry

    class Canvas(_Canvas):
        def __init__(self):
            super().__init__()
            self.exists = self.viewable = True
            self.options = {}

        def move(self, expression, dx, dy):
            for item in self.items.values():
                if 'coordinate_axis' not in item['tags']:
                    item['coordinates'] = tuple(value + (dx if i % 2 == 0 else dy)
                                                for i, value in enumerate(item['coordinates']))

        def configure(self, **options):
            self.options.update(options)

        def winfo_width(self): return 1000
        def winfo_height(self): return 600
        def winfo_exists(self): return self.exists
        def winfo_viewable(self): return self.viewable
        def find_all(self): return tuple(self.items)

    dialog, _, scene = ElevationPreviewTests().make_dialog()
    # This suite retains the M1 coverage/fallback contract unchanged. M2 has
    # independent prepared-scene tests and a normal renderer reference.
    dialog.PREVIEW_PAN_PREPARE_MARGIN = 0.
    canvas = dialog.canvas = Canvas()
    dialog.preview_renderer = PreviewRenderer(canvas, scene)
    dialog.preview_interaction = PreviewController()
    dialog._pan_gesture = PanGesture()
    dialog._pan_coverage = None
    dialog._pan_collecting = None
    dialog.preview_fit_all = False
    dialog._preview_render_generation = 0
    dialog._pending_source_style_handles = set()
    dialog._waler_adjustment_overlay_items = []
    dialog.waler_adjustment_preview_plan = None
    dialog.corner_brace_repair_plan = None
    dialog._selected_corner_brace_repair_candidate = lambda: None
    dialog.review_workflow = SimpleNamespace(revision=1, pending_source_exclusion_draft=None)
    dialog.result.source_geometry += (
        SourceGeometry('beam', 'ERR', ((2., 8.), (8., 8.)), False),
        SourceGeometry('auxiliary', 'FAR', ((10000., 0.), (10010., 0.)), False),
    )
    dialog.review_items = (SimpleNamespace(key='error:ERR',status='unresolved',
                                         highest_severity='error',source_handles=('ERR',)),)
    points = tuple(CandidatePoint(f'P{i}', point, point, 'exact', f'Point {i}', component_id='W1')
                   for i, point in enumerate(((1., 0.), (9., 0.)), 1))
    dialog.candidate_point_store = SimpleNamespace(
        component_points=lambda member: points if member == 'W1' else (),
        get=lambda member, key: next((x for x in points if member == 'W1' and x.id == key), None))
    dialog.selection_state = SelectionState(selected_component_id='W1',
                                            pending_start_point_id='P1', pending_end_point_id='P2')
    dialog._selected_member = lambda: dialog.result.walers[0]
    dialog._member_by_id = lambda key: next((m for m in dialog.result.walers if m.id == key), None)
    dialog._preview_canvas_is_displayable = lambda: canvas.exists and canvas.viewable
    dialog.performance_diagnostics = PerformanceDiagnostics()
    dialog._update_preview_candidate_action_state = Mock()
    dialog._update_performance_diagnostics_display = Mock()
    dialog._update_selected_member_panel = Mock()
    dialog._sync_tree_selections_from_state = Mock()
    dialog._sync_candidate_tree_hover = Mock()
    dialog._update_candidate_tree_rows = Mock()
    dialog._update_candidate_detail_panel = Mock()
    dialog._rebuild_candidate_tree = Mock()
    queue = Queue()
    dialog.render_scheduler = RenderScheduler(queue.after_idle, dialog._flush_render_updates,
        dialog.performance_diagnostics, after_delay=queue.after, after_cancel=queue.cancel,
        before_request=dialog._before_preview_render_request)
    from dxf_import.controllers import SelectionController
    from test_dxf_preview_visibility import _Variable
    dialog.selection_controller = SelectionController(dialog.selection_state,
        dialog.candidate_point_store, dialog._member_by_id, dialog.render_scheduler.request)
    dialog.preview_cursor_var = _Variable('')
    dialog.candidate_action_status_var = _Variable('')
    dialog._rebuild_preview_scene()
    return dialog, canvas, queue


def visible_scene(canvas):
    return [(item['kind'], item['coordinates'],
             {key: value for key, value in item.items() if key not in ('coordinates',)})
            for item in canvas.items.values() if item.get('state') != 'hidden']


class DialogPanTests(unittest.TestCase):
    def assert_matches_full(self, dialog, canvas):
        scene = visible_scene(canvas)
        hits = copy.deepcopy((dialog.canvas_member_hit_lines, dialog.canvas_candidate_hit_points,
                              dialog.canvas_error_source_hit_lines))
        dialog._rebuild_preview_scene()
        expected = visible_scene(canvas)
        self.assertEqual(len(scene), len(expected))
        for (kind, coords, options), (other_kind, other_coords, other_options) in zip(scene, expected):
            self.assertEqual((kind, options), (other_kind, other_options))
            self.assertEqual(len(coords), len(other_coords))
            for a,b in zip(coords, other_coords): self.assertAlmostEqual(a,b,delta=1e-6)
        actual = (dialog.canvas_member_hit_lines, dialog.canvas_candidate_hit_points,
                  dialog.canvas_error_source_hit_lines)
        for records, other_records in zip(hits, actual):
            self.assertEqual(len(records),len(other_records))
            for record, other in zip(records,other_records):
                self.assertEqual(record[0],other[0])
                for point, other_point in zip(record[1:],other[1:]):
                    for a,b in zip(point,other_point): self.assertAlmostEqual(a,b,delta=1e-6)

    def test_fast_path_matches_normal_scene_and_all_three_nonempty_hits(self):
        d,c,q = make_dialog()
        self.assertTrue(d.canvas_candidate_hit_points)
        self.assertTrue(d.canvas_error_source_hit_lines)
        original = copy.deepcopy((d.result, d.selection_state))
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        before = d.performance_diagnostics.full_scene_rebuilds
        d._drag_canvas_pan(SimpleNamespace(x=205,y=202))
        q.flush()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before)
        self.assertEqual((d.result,d.selection_state),original)
        self.assert_matches_full(d,c)
        d._update_selected_member_panel.assert_not_called()
        d._sync_candidate_tree_hover.assert_not_called()

    def test_release_before_timer_is_single_final_normalization(self):
        d,c,q = make_dialog()
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        before = d.performance_diagnostics.full_scene_rebuilds
        for i in range(1,31): d._drag_canvas_pan(SimpleNamespace(x=200+i,y=200+i))
        late = next(iter(q.callbacks.values()))
        scale = d.preview_viewport.scale
        expected = d.preview_interaction.pan_to((240.,245.),(scale,scale),y_axis_screen_down=True)
        d._end_canvas_pan(SimpleNamespace(x=240,y=245))
        late()
        q.flush()
        self.assertEqual(d.preview_view_bounds,expected)
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
        d._end_canvas_pan(SimpleNamespace(x=999,y=999))
        q.flush()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
        self.assert_matches_full(d,c)

    def test_repeated_release_before_full_keeps_the_first_release_target(self):
        d,c,q = make_dialog()
        before=d.performance_diagnostics.full_scene_rebuilds
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=210,y=205))
        d._end_canvas_pan(SimpleNamespace(x=215,y=208))
        target=d._pan_gesture.target
        d._end_canvas_pan(SimpleNamespace(x=500,y=500))
        q.flush()
        self.assertEqual(d.preview_view_bounds,target)
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)

    def test_new_gesture_before_old_final_full_uses_pending_origin(self):
        for flush_before_second_release in (False,True):
            d,c,q = make_dialog()
            before=d.performance_diagnostics.full_scene_rebuilds
            d._start_canvas_pan(SimpleNamespace(x=200,y=200))
            d._end_canvas_pan(SimpleNamespace(x=220,y=210))
            target=d._pan_gesture.target
            d._start_canvas_pan(SimpleNamespace(x=300,y=300))
            if flush_before_second_release: q.flush()
            d._end_canvas_pan(SimpleNamespace(x=300,y=300))
            q.flush()
            self.assertEqual(d.preview_view_bounds,target)
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)

    def test_filters_focus_and_pick_modes_remain_equivalent_during_pan(self):
        from dxf_import.preview_visibility import ElevationFilter
        for mode in ('idle','pick_start','pick_end'):
            for choice in (ElevationFilter(),ElevationFilter('exact',-3500),ElevationFilter('unset')):
                with self.subTest(mode=mode,choice=choice):
                    d,c,q=make_dialog()
                    d.selection_state.mode=mode
                    d.preview_elevation_filter=choice
                    d.show_source_var.set(False)
                    d.focus_handles={'ERR'}
                    d._rebuild_preview_scene()
                    selected=copy.deepcopy(d.selection_state)
                    d._start_canvas_pan(SimpleNamespace(x=200,y=200))
                    d._drag_canvas_pan(SimpleNamespace(x=202,y=201))
                    q.flush()
                    self.assertEqual(d.selection_state,selected)
                    self.assertEqual(d.preview_elevation_filter,choice)
                    self.assertFalse(d.show_source_var.get())
                    self.assertTrue(d.canvas_error_source_hit_lines)
                    self.assert_matches_full(d,c)

    def test_reverse_motion_and_repeated_gestures_have_no_item_growth(self):
        d,c,q=make_dialog()
        count=len(c.items)
        for repeat in range(5):
            original=d.preview_view_bounds
            d._start_canvas_pan(SimpleNamespace(x=200,y=200))
            for x in (205,195,208,192,200):
                d._drag_canvas_pan(SimpleNamespace(x=x,y=200))
                q.flush()
            d._end_canvas_pan(SimpleNamespace(x=200,y=200))
            q.flush()
            self.assertEqual(len(c.items),count)
            for a,b in zip(d.preview_view_bounds,original): self.assertAlmostEqual(a,b,delta=1e-8)
            self.assert_matches_full(d,c)

    def test_coverage_crossing_rebuilds_before_move_and_rebases_without_jump(self):
        d,c,q = make_dialog()
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        before = d.performance_diagnostics.full_scene_rebuilds
        move = Mock(wraps=c.move)
        c.move=move
        d._drag_canvas_pan(SimpleNamespace(x=-33000,y=200))
        q.flush()
        move.assert_not_called()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
        self.assertTrue(d.preview_interaction.pan_active)
        self.assert_matches_full(d,c)
        expected=d.preview_interaction.pan_to((-33002.,200.),(d.preview_viewport.scale,)*2,y_axis_screen_down=True)
        d._drag_canvas_pan(SimpleNamespace(x=-33002,y=200))
        q.flush()
        for a,b in zip(d.preview_view_bounds,expected): self.assertAlmostEqual(a,b,delta=1e-8)
        self.assert_matches_full(d,c)

    def test_visibility_change_invalidates_old_motion_and_preserves_latest_target(self):
        d,c,q = make_dialog()
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=208,y=203))
        target = d._pan_gesture.target
        late=next(iter(q.callbacks.values()))
        d.role_visibility_vars['beam'].set(False)
        d.render_scheduler.request(RenderDirty.COMPONENT_LAYER)
        self.assertFalse(d.preview_interaction.pan_active)
        late()
        q.flush()
        self.assertEqual(d.preview_view_bounds,target)
        self.assertEqual(d.canvas_error_source_hit_lines,[])
        self.assert_matches_full(d,c)

    def test_external_fit_and_hidden_canvas_do_not_replay_old_target(self):
        d,c,q = make_dialog()
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=208,y=203))
        d._interrupt_preview_pan(adopt_target=True)
        saved=d.preview_view_bounds
        c.viewable=False
        d._draw_preview()
        q.flush()
        self.assertIsNone(d._pan_coverage)
        self.assertEqual(d.preview_view_bounds,saved)
        d._end_canvas_pan(SimpleNamespace(x=800,y=800))
        q.flush()
        self.assertEqual(d.preview_view_bounds,saved)
        c.viewable=True
        d._draw_preview()
        q.flush()
        self.assertTrue(d._pan_coverage.ready)

    def test_rebuild_exception_does_not_install_coverage(self):
        d,c,q = make_dialog()
        d._rebuild_preview_scene_contents=Mock(side_effect=RuntimeError('render failed'))
        with self.assertRaises(RuntimeError): d._rebuild_preview_scene()
        self.assertIsNone(d._pan_coverage)
        self.assertIsNone(d._pan_collecting)

    def test_each_scene_dirty_invalidates_pending_pan_without_losing_other_updates(self):
        for dirty in (RenderDirty.SOURCE_STYLE,RenderDirty.COMPONENT_LAYER,
                      RenderDirty.CANDIDATE_LAYER,RenderDirty.COMPONENT_SELECTION,
                      RenderDirty.CANDIDATE_SELECTION,RenderDirty.TEMP_LINE):
            with self.subTest(dirty=dirty):
                d,c,q=make_dialog()
                d._start_canvas_pan(SimpleNamespace(x=200,y=200))
                d._drag_canvas_pan(SimpleNamespace(x=205,y=202))
                target=d._pan_gesture.target
                before=d.performance_diagnostics.full_scene_rebuilds
                d.render_scheduler.request(dirty | RenderDirty.TREE_SELECTION)
                q.flush()
                self.assertFalse(d.preview_interaction.pan_active)
                self.assertEqual(d.preview_view_bounds,target)
                self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
                d._sync_tree_selections_from_state.assert_called_once()
                self.assert_matches_full(d,c)

    def test_external_viewport_change_wins_over_pending_input(self):
        d,c,q=make_dialog()
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=205,y=202))
        d.preview_viewport.zoom_at_screen((500.,300.),.5)
        expected=d.preview_view_bounds
        d._draw_preview()
        d._end_canvas_pan(SimpleNamespace(x=900,y=900))
        q.flush()
        self.assertEqual(d.preview_view_bounds,expected)
        self.assertFalse(d.preview_interaction.pan_active)
        self.assert_matches_full(d,c)

    def test_internal_focus_keeps_pan_external_focus_finishes_without_grab(self):
        d,c,q=make_dialog()
        preview=SimpleNamespace()
        internal=SimpleNamespace(winfo_toplevel=lambda:preview)
        preview.focus_get=lambda:internal
        d.preview_window=preview
        d.window=SimpleNamespace(after_idle=q.after_idle)
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=205,y=202))
        d._on_pan_focus_out(None)
        q.flush()
        self.assertTrue(d.preview_interaction.pan_active)
        preview.focus_get=lambda:None
        d._on_pan_focus_out(None)
        q.flush()
        self.assertFalse(d.preview_interaction.pan_active)
        self.assertEqual(c.options['cursor'],'crosshair')
        self.assert_matches_full(d,c)

    def test_destroy_cancels_timers_and_deferred_focus_without_touching_widget(self):
        d,c,q=make_dialog()
        d.window=SimpleNamespace(after_idle=q.after_idle)
        d.preview_window=SimpleNamespace(focus_get=Mock(side_effect=RuntimeError('destroyed')))
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=205,y=202))
        d._on_pan_focus_out(None)
        late=list(q.callbacks.values())
        d._on_review_pan_destroy(SimpleNamespace(widget=d.window))
        c.exists=False
        for callback in late: callback()
        q.flush()
        d.preview_window.focus_get.assert_not_called()
        self.assertFalse(d.preview_interaction.pan_active)
        self.assertFalse(d.render_scheduler.pending)

    def test_no_motion_does_not_add_full_or_change_drafts(self):
        d,c,q=make_dialog()
        before=d.performance_diagnostics.full_scene_rebuilds
        state=copy.deepcopy(d.selection_state)
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._end_canvas_pan(SimpleNamespace(x=200,y=200))
        q.flush()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before)
        self.assertEqual(d.selection_state,state)

    def test_hover_cleanup_preserves_pick_draft_and_later_escape(self):
        d,c,q=make_dialog()
        d.selection_controller.begin_pick_start()
        q.flush()
        d.selection_state.hovered_candidate_point_id='P2'
        d._update_preview_selection_overlay()
        d._update_temporary_line_overlay()
        pending=(d.selection_state.pending_start_point_id,d.selection_state.pending_end_point_id)
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        for key in ('candidate_tooltip','component_tooltip_bg','component_tooltip'):
            self.assertEqual(c.items[d.preview_scene.selection_items[key]]['state'],'hidden')
        d._on_candidate_hover(SimpleNamespace(y=0))  # No tree access during pan.
        d._clear_candidate_hover()
        d._on_canvas_leave()
        self.assertTrue(d.preview_interaction.pan_active)
        d._drag_canvas_pan(SimpleNamespace(x=202,y=201))
        q.flush()
        self.assert_matches_full(d,c)
        d._end_canvas_pan()
        q.flush()
        self.assertEqual(d.selection_state.mode,'pick_start')
        self.assertEqual((d.selection_state.pending_start_point_id,d.selection_state.pending_end_point_id),pending)
        self.assertEqual(d._cancel_active_pick(),'break')
        q.flush()
        self.assertEqual(d.selection_state.mode,'idle')
        self.assertEqual((d.selection_state.pending_start_point_id,d.selection_state.pending_end_point_id),pending)

    def test_idle_hover_does_not_discard_coverage_or_force_first_pan_rebuild(self):
        d,c,q=make_dialog()
        coverage=d._pan_coverage
        d.selection_controller.set_hovered_candidate('P2')
        q.flush()
        self.assertIs(d._pan_coverage,coverage)
        before=d.performance_diagnostics.full_scene_rebuilds
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=202,y=201))
        q.flush()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before)
        self.assert_matches_full(d,c)

    def test_new_hit_positions_are_valid_and_old_positions_are_stale(self):
        d,c,q=make_dialog()
        old_candidate=d.canvas_candidate_hit_points[0][1]
        old_error=d.canvas_error_source_hit_lines[0]
        old_error_mid=tuple((a+b)/2 for a,b in zip(old_error[1],old_error[2]))
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=200,y=240))
        q.flush()
        point=d.canvas_candidate_hit_points[0][1]
        self.assertEqual(d._preview_candidate_hits(point,d.canvas_candidate_hit_points),('P1',))
        self.assertEqual(d._preview_candidate_hits(old_candidate,d.canvas_candidate_hit_points),())
        error=d.canvas_error_source_hit_lines[0]
        mid=tuple((a+b)/2 for a,b in zip(error[1],error[2]))
        self.assertEqual(d._error_source_hits(mid),('error:ERR',))
        self.assertEqual(d._error_source_hits(old_error_mid),())

    def test_left_click_flushes_latest_pan_and_keeps_endpoint_priority(self):
        d,c,q=make_dialog()
        d._begin_candidate_pick=Mock()
        d._select_candidate_point=Mock()
        d._select_member=Mock()
        old=d.canvas_candidate_hit_points[0][1]
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=200,y=240))
        d._on_canvas_click(SimpleNamespace(x=old[0],y=old[1]+40))
        d._begin_candidate_pick.assert_called_once_with('pick_start')
        d._select_candidate_point.assert_not_called()
        d._select_member.assert_not_called()
        self.assertFalse(d.render_scheduler.pending)

    def test_live_sessions_have_independent_disposable_pan_state(self):
        d,c,q=make_dialog()
        state=copy.deepcopy((d.result,d.selection_state))
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=-33000,y=200))
        q.flush()
        d._interrupt_preview_pan(adopt_target=True)
        d.render_scheduler.close()
        fresh,canvas,queue=make_dialog()
        self.assertEqual((d.result,d.selection_state),state)
        self.assertIsNot(fresh._pan_gesture,d._pan_gesture)
        self.assertIsNot(fresh.preview_scene,d.preview_scene)
        self.assertFalse(fresh._pan_gesture.active)
        self.assertIsNone(fresh._pan_gesture.target)
        self.assertTrue(fresh._pan_coverage.ready)
        self.assertFalse(fresh.preview_scene.zone_annotation_items)

    def test_real_review_serialization_and_revision_survive_all_pan_paths(self):
        from test_dxf_member_elevations import result, workflow

        d,c,q=make_dialog()
        session=workflow(result(walers=d.result.walers,
            source_geometry=d.result.source_geometry,source_texts=d.result.source_texts,
            coordinate_system=d.result.coordinate_system))
        d.review_workflow=session
        d._rebuild_preview_scene()
        before=copy.deepcopy(session.serialize_review_state())
        revision=session.revision
        state=copy.deepcopy(d.selection_state)
        session.recognize=Mock(side_effect=AssertionError('pan must not recognize'))
        for endpoint in ((203,201),(-33000,200)):
            d._start_canvas_pan(SimpleNamespace(x=200,y=200))
            d._drag_canvas_pan(SimpleNamespace(x=endpoint[0],y=endpoint[1]))
            q.flush()
            d._end_canvas_pan(SimpleNamespace(x=endpoint[0]+2,y=endpoint[1]+1))
            q.flush()
            self.assertEqual(session.serialize_review_state(),before)
            self.assertEqual(session.revision,revision)
            self.assertEqual(d.selection_state,state)
            self.assertFalse(d.preview_scene.zone_annotation_items)
        d._start_canvas_pan(SimpleNamespace(x=200,y=200))
        d._drag_canvas_pan(SimpleNamespace(x=205,y=202))
        d._interrupt_preview_pan(adopt_target=True)
        q.flush()
        self.assertEqual(session.serialize_review_state(),before)
        session.recognize.assert_not_called()

    def test_guard_changes_reject_reuse_without_rehashing_models(self):
        changes=(lambda d:setattr(d.review_workflow,'revision',2),
                 lambda d:setattr(d,'candidate_point_store',copy.copy(d.candidate_point_store)),
                 lambda d:setattr(d,'focus_member_ids',{'W2'}),
                 lambda d:setattr(d.result,'source_geometry',tuple(list(d.result.source_geometry))),
                 lambda d:setattr(d.selection_state,'mode','pick_start'))
        for change in changes:
            d,c,q=make_dialog()
            d._start_canvas_pan(SimpleNamespace(x=200,y=200))
            d._drag_canvas_pan(SimpleNamespace(x=202,y=201))
            change(d)
            before=d.performance_diagnostics.full_scene_rebuilds
            q.flush()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
            self.assertFalse(d.preview_interaction.pan_active)
            self.assert_matches_full(d,c)

    def test_repair_overlays_move_with_scene_without_committing_plan(self):
        for tool in ('waler','corner'):
            with self.subTest(tool=tool):
                d,c,q=make_dialog()
                member=d.result.walers[0]
                if tool=='waler':
                    plan=SimpleNamespace(new_waler=member,strut_changes=(),brace_changes=(),corner_brace_changes=())
                    d.waler_adjustment_preview_plan=plan
                else:
                    plan=SimpleNamespace(residual_segments=(((0.,1.),(9.,1.)),))
                    d.corner_brace_repair_plan=plan
                    candidate=SimpleNamespace(world_start=(1.,1.),world_end=(8.,2.),positional_anchor=(1.,1.))
                    d._selected_corner_brace_repair_candidate=lambda:candidate
                    d._corner_brace_repair_overlay_items=[]
                d._rebuild_preview_scene()
                state=copy.deepcopy(d.selection_state)
                d._start_canvas_pan(SimpleNamespace(x=200,y=200))
                d._drag_canvas_pan(SimpleNamespace(x=202,y=201))
                q.flush()
                self.assert_matches_full(d,c)
                self.assertEqual(d.selection_state,state)
                self.assertIs(getattr(d,'waler_adjustment_preview_plan' if tool=='waler' else 'corner_brace_repair_plan'),plan)


if __name__ == '__main__':
    unittest.main()
