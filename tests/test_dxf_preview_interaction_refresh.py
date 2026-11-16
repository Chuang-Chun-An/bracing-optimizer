"""Native interaction contracts for the focused Preview refresh change."""
import copy
import time
from types import SimpleNamespace as Event
import unittest
from unittest.mock import patch

import test_dxf_preview_pan_gui as native_pan
from dxf_import.dialog import DXFImportDialog
from dxf_import.preview import RenderDirty
from dxf_import.models import Column


class CursorOwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native_pan.NativePanTests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        native_pan.NativePanTests.tearDownClass()

    def setUp(self):
        self.case = native_pan.NativePanTests()
        self.case.setUp()
        self.d = self.case.d

    def tearDown(self):
        self.case.tearDown()

    def motion(self, *, candidate=(), endpoint=(), member='', error=()):
        d = self.d
        with patch.object(d, '_preview_candidate_hits', return_value=candidate), \
             patch.object(d, '_pending_endpoint_hits', return_value=endpoint), \
             patch.object(d, '_nearest_preview_member', return_value=member), \
             patch.object(d, '_error_source_hits', return_value=error):
            d._on_canvas_motion(Event(x=300, y=250))

    def assert_cursor(self, value):
        self.assertEqual(self.d.canvas.cget('cursor'), '')
        self.assertEqual(self.d._preview_canvas_frame.cget('cursor'), value)

    def test_hover_semantics_and_unchanged_native_configure_counts(self):
        d = self.d
        for hits, cursor in [({}, 'crosshair'), ({'member':'W1'}, 'crosshair'),
                             ({'candidate':('P1',)}, 'hand2'),
                             ({'endpoint':('start',)}, 'hand2'),
                             ({'error':('error:ERR',)}, 'hand2'),
                             ({'error':('a','b')}, 'crosshair')]:
            with self.subTest(hits=hits):
                self.motion(**hits)
                self.case.pump()
                self.assert_cursor(cursor)
                with patch.object(d.canvas, 'configure', wraps=d.canvas.configure) as canvas_write, \
                     patch.object(d._preview_canvas_frame, 'configure', wraps=d._preview_canvas_frame.configure) as parent_write:
                    for _ in range(5):
                        self.motion(**hits)
                    canvas_write.assert_not_called()
                    parent_write.assert_not_called()

    def test_hover_pan_release_leave_and_tool_mode(self):
        d = self.d
        self.motion(candidate=('P1',))
        self.assert_cursor('hand2')
        d._start_canvas_pan(Event(x=200, y=200))
        self.assert_cursor('fleur')
        self.motion()
        d._on_canvas_leave()
        self.assert_cursor('fleur')
        d._end_canvas_pan()
        self.case.pump()
        self.assert_cursor('crosshair')
        d.selection_state.mode = 'pick_start'
        self.motion(candidate=('P1',))
        self.assert_cursor('hand2')
        d._on_canvas_leave()
        self.assertEqual(d.selection_state.hovered_candidate_point_id, '')
        self.assertEqual(d.selection_state.mode, 'pick_start')
        self.assert_cursor('hand2')  # Leave retains the existing cursor semantics.

    def test_replacement_and_hide_reopen_use_current_owner(self):
        d = self.d
        old_frame = d._preview_canvas_frame
        self.motion(candidate=('P1',))
        d._create_preview_canvas(d.preview_window)
        self.case.pump()
        self.assertIsNot(d._preview_canvas_frame, old_frame)
        self.assert_cursor('crosshair')
        self.motion(error=('error:ERR',))
        self.assert_cursor('hand2')
        d._hide_preview_window()
        self.case.pump()
        d.preview_window.deiconify()
        self.case.pump()
        self.motion()
        self.assert_cursor('crosshair')


class MemberDetailRefreshTests(unittest.TestCase):
    def test_pending_filter_and_real_mutation_adopt_latest_snapshot_together(self):
        from dxf_import.preview_visibility import ElevationFilter
        d = self.d
        d._open_preview_window()
        self.select(self.members[0])
        self.pump()
        previous = d.result
        d._set_preview_elevation_filter(ElevationFilter('exact', -6000))
        d.review_workflow.set_member_elevation('waler', self.members[0].id, '-2')
        d._refresh_result_views(preview_dirty=RenderDirty.COMPONENT_SELECTION)
        self.pump()
        self.assertIsNot(d.result, previous)
        self.assertIsNone(d._preview_visibility_pending)
        self.assertEqual(d.preview_elevation_filter, ElevationFilter('exact', -6000))
        self.assertEqual(d._preview_scene_revision, d.review_workflow.revision)
        self.assert_fresh_content()

    def test_visibility_intent_before_canvas_creation_is_adopted_when_opened(self):
        from dxf_import.preview_visibility import ElevationFilter
        d = self.d
        self.assertIsNone(getattr(d, 'canvas', None))
        before = copy.deepcopy(d.selection_state)
        d.role_visibility_vars['waler'].set(False)
        d._on_preview_visibility_changed()
        d._set_preview_elevation_filter(ElevationFilter('exact', -6000))
        self.pump()
        self.assertIsNone(getattr(d, 'canvas', None))
        self.assertIsNotNone(d._preview_visibility_pending)
        self.assertFalse(d._ensure_preview_visibility_current())
        d._open_preview_window()
        self.pump()
        self.assertIsNone(d._preview_visibility_pending)
        self.assertFalse(d.role_visibility_vars['waler'].get())
        self.assertEqual(d.preview_elevation_filter, ElevationFilter('exact', -6000))
        self.assertEqual(before, d.selection_state)

    def setUp(self):
        import tkinter as tk
        from test_dxf_elevation_sources import ElevationSourcePipelineTests
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args)
        fixture = ElevationSourcePipelineTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        workflow = fixture.session
        with patch.object(DXFImportDialog, '_ui_state_path', return_value=fixture.path.parent/'isolated.ui.json'), \
             patch.object(DXFImportDialog, '_open_preview_window'):
            self.d = DXFImportDialog(self.root, fixture.path,
                initial_state=workflow.serialize_review_state(),
                initial_world_result=workflow.world_result, resume_review=True)
        self.addCleanup(self.d.window.destroy)
        self.pump()
        self.members = tuple(self.d.result.walers)
        self.assertGreaterEqual(len(self.members), 2)

    def pump(self):
        self.root.update()
        deadline = time.monotonic()+5
        while self.d.render_scheduler.pending:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.001)
            self.root.update()
        self.assertEqual(self.errors, [])

    def select(self, member, source='programmatic', refit=False):
        self.d._select_member(member.id, refit=refit, clear_problem=True, source=source)

    def contents(self):
        import tkinter as tk
        from tkinter import ttk
        def text(widget):
            values = []
            if isinstance(widget, (ttk.Label, tk.Label)):
                variable = widget.cget('textvariable')
                values.append(str(widget.getvar(variable)) if variable else str(widget.cget('text')))
            elif isinstance(widget, (ttk.Entry, tk.Entry)):
                values.append(widget.get())
            for child in widget.winfo_children():
                values.extend(text(child))
            return values
        return (self.d.preview_selected_member_var.get(),
                tuple(text(self.d.engineering_data_rows_frame)),
                self.d.candidate_detail_var.get(),
                tuple(self.d.candidate_tree.item(iid, 'values')
                      for iid in self.d.candidate_tree.get_children()))

    def assert_fresh_content(self):
        before = self.contents()
        # Independent forced projection must produce exactly the same final UI.
        self.d._update_selected_member_panel(rebuild_candidates=False)
        self.assertEqual(self.contents(), before)
        self.assertIn(self.d.selected_member_id, before[0])

    def test_mouse_list_programmatic_selection_once_with_final_content(self):
        d = self.d
        d._open_preview_window()
        self.pump()
        for index, source in enumerate(('canvas','component_tree','programmatic')):
            with self.subTest(source=source):
                member = self.members[index % 2]
                full = d.performance_diagnostics.full_scene_rebuilds
                with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
                    self.select(member, source=source, refit=True)
                    immediate = self.contents()
                    self.pump()
                    self.assertEqual(refresh.call_count, 1)
                    self.assertEqual(self.contents(), immediate)
                self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, full+1)
                self.assert_fresh_content()

    def test_same_member_noop_and_rapid_changes_keep_latest_detail(self):
        d = self.d
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
            self.select(self.members[0])
            self.select(self.members[0])
            self.select(self.members[1])
            self.select(self.members[0])
            self.pump()
            self.assertEqual(refresh.call_count, 3)
        self.assert_fresh_content()

    def test_not_created_and_hidden_selection_stays_synchronous(self):
        d = self.d
        self.assertIsNone(getattr(d, 'canvas', None))
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
            self.select(self.members[0], source='component_tree', refit=True)
            self.pump()
            self.assertEqual(refresh.call_count, 1)
        self.assertIsNone(getattr(d, 'canvas', None))
        self.assert_fresh_content()
        d._open_preview_window()
        self.pump()
        d._hide_preview_window()
        self.pump()
        hidden_state = d.preview_window.state()
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
            self.select(self.members[1], source='component_tree', refit=True)
            self.pump()
            self.assertEqual(refresh.call_count, 1)
        self.assertEqual(d.preview_window.state(), hidden_state)
        self.assert_fresh_content()

    def test_coalesced_candidate_tool_and_hover_keep_candidate_rows_current(self):
        d = self.d
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
            self.select(self.members[0])
            d.selection_controller.begin_pick_start()
            point = next(p for p in d.candidate_point_store.component_points(self.members[0].id)
                         if 'start' in p.valid_for)
            d.selection_controller.select_candidate_point(point.id, 'candidate_tree')
            d.selection_controller.set_hovered_component(self.members[0].id)
            self.pump()
            self.assertEqual(refresh.call_count, 1)
        self.assertIn(point.id, d.candidate_detail_var.get())
        self.assert_fresh_content()

    def test_real_member_mutation_invalidates_selection_suppression(self):
        d = self.d
        self.select(self.members[0])
        previous = self.contents()
        workflow = d.review_workflow
        workflow.set_member_elevation('waler', self.members[0].id, '-2')
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
            d._refresh_result_views(preview_dirty=RenderDirty.COMPONENT_SELECTION)
            self.pump()
            self.assertGreaterEqual(refresh.call_count, 1)
        self.assertNotEqual(self.contents(), previous)
        self.assert_fresh_content()

    def test_unsynchronized_component_dirty_retains_flush_refresh(self):
        d = self.d
        self.select(self.members[0])
        self.pump()
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
            d.render_scheduler.request(RenderDirty.COMPONENT_SELECTION)
            self.pump()
            refresh.assert_called_once_with(rebuild_candidates=False)
        self.assert_fresh_content()

    def test_revision_change_before_flush_keeps_full_detail_refresh(self):
        d = self.d
        self.select(self.members[0])
        d.review_workflow.set_member_elevation('waler', self.members[0].id, '-3')
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
            self.pump()
            refresh.assert_called_once_with(rebuild_candidates=False)
        self.assertEqual(d.center_elevation_var.get(), '-3.000')
        self.assert_fresh_content()

    def test_canvas_click_and_list_event_keep_once_only_detail(self):
        d = self.d
        d._open_preview_window()
        self.pump()
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh, \
             patch.object(d, '_pending_endpoint_hits', return_value=()), \
             patch.object(d, '_preview_candidate_hits', return_value=()), \
             patch.object(d, '_nearest_preview_member', return_value=self.members[0].id):
            d._on_canvas_click(Event(x=100,y=100))
            self.pump()
            self.assertEqual(refresh.call_count, 1)
        self.assert_fresh_content()
        item = d._review_item_for_member_id(self.members[1].id)
        iid = d._tree_iid_for_review_item_key(item.key)
        with patch.object(d, '_update_selected_member_panel', wraps=d._update_selected_member_panel) as refresh:
            d.member_tree.selection_set(iid)
            d.member_tree.event_generate('<<TreeviewSelect>>')
            self.pump()
            self.assertEqual(refresh.call_count, 1)
        self.assertEqual(d.selected_member_id, self.members[1].id)
        self.assert_fresh_content()


class ColumnOverlayLifecycleTests(unittest.TestCase):
    def test_role_and_elevation_refresh_keep_current_column_choice(self):
        from dxf_import.preview_visibility import ElevationFilter
        d = self.d
        d.PREVIEW_PAN_PREPARE_MARGIN = type(d).PREVIEW_PAN_PREPARE_MARGIN
        d.column_repair_choice_var.set('second')
        d._draw_preview()
        self.case.pump()
        expected = self.overlay()
        before = copy.deepcopy((d.result, d.selection_state, d.review_workflow.world_result, self.plan))
        for action in (lambda: (d.role_visibility_vars['waler'].set(False), d._on_preview_visibility_changed()),
                       lambda: d._set_preview_elevation_filter(ElevationFilter('exact', -6000))):
            previous = self.assert_registered()
            action()
            self.case.pump()
            self.assertIsNone(d._preview_visibility_pending)
            self.assert_removed(previous)
            self.assert_registered()
            self.assertEqual(self.overlay(), expected)
            self.assertEqual(d.column_repair_choice_var.get(), 'second')
            self.assertEqual((d.result, d.selection_state, d.review_workflow.world_result, self.plan), before)

    @classmethod
    def setUpClass(cls):
        native_pan.NativePanTests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        native_pan.NativePanTests.tearDownClass()

    def setUp(self):
        from tkinter import ttk
        self.case = native_pan.NativePanTests()
        self.case.setUp()
        self.d = d = self.case.d
        d.ttk = ttk
        self.column = Column(id='C-refresh', start=(2.,2.), end=(2.,4.),
            source_layer='COLUMN', source_handles=('CR',), reference_point=(2.,3.),
            source_entity_types=('LINE',), recognition_method='fixture',
            centerline_computed=False, source_width=1., confidence=1.)
        self.plan = Event(column_id=self.column.id, column_source_handles=('CR',),
            status='repaired', candidate_strut_ids=('S-first','S-second'),
            selected_strut_ids=('S-first',),
            options=((0.,'S-first',0.,(7.,3.)), (1.,'S-second',0.,(8.,3.))))
        d.review_workflow.world_result = Event(columns=(self.column,))
        d.review_workflow.plan_column_association_repair = lambda _id: self.plan
        d._selected_column_repair_subject_id = lambda: self.column.id
        d._open_column_association_repair()
        self.case.pump()

    def tearDown(self):
        self.case.tearDown()

    def overlay(self):
        c = self.d.canvas
        return [(tuple(c.coords(i)), c.itemcget(i,'fill'), c.itemcget(i,'width'), c.itemcget(i,'dash'))
                for i in self.d._column_repair_overlay_items]

    def assert_registered(self):
        ids = set(self.d._column_repair_overlay_items)
        self.assertEqual(len(ids), 2)
        self.assertLessEqual(ids, set(self.d.canvas.find_all()))
        self.assertLessEqual(ids, set(self.d.preview_scene.temporary_line_items))
        return ids

    def assert_removed(self, ids):
        d = self.d
        self.assertFalse(set(ids) & set(d.canvas.find_all()))
        self.assertFalse(set(ids) & set(d.preview_scene.temporary_line_items))
        self.assertFalse(set(ids) & set(d.preview_scene.item_to_component))
        self.assertFalse(set(ids) & set(d.preview_scene.item_to_candidate_point))

    def button(self, text):
        def walk(widget):
            for child in widget.winfo_children():
                yield child
                yield from walk(child)
        return next(w for w in walk(self.d.column_repair_window)
                    if w.winfo_class() == 'TButton' and w.cget('text') == text)

    def test_current_draft_survives_full_scene_with_formal_state_unchanged(self):
        d = self.d
        original = self.assert_registered()
        before = copy.deepcopy((d.result, d.selection_state, d.review_workflow.world_result, self.plan))
        d.column_repair_choice_var.set('second')
        current = self.assert_registered()
        self.assert_removed(original)
        expected = self.overlay()
        self.assertEqual([r[1] for r in expected], ['#9e9e9e','#0d47a1'])
        d.render_scheduler.request(RenderDirty.FULL_SCENE)
        self.case.pump()
        self.assert_registered()
        self.assert_removed(current)
        self.assertEqual(self.overlay(), expected)
        self.assertEqual(d.column_repair_choice_var.get(), 'second')
        self.assertIs(d.column_repair_plan, self.plan)
        self.assertEqual((d.result,d.selection_state,d.review_workflow.world_result,self.plan), before)

    def test_clear_is_idempotent_and_preserves_other_temporary_items(self):
        d = self.d
        ids = self.assert_registered()
        other = d.preview_renderer.create_line('temporary_overlay', 1,2,3,4)
        # Native deletion can precede tool cleanup, e.g. full scene clear.
        d.canvas.delete(next(iter(ids)))
        d._clear_column_repair_overlay()
        d._clear_column_repair_overlay()
        self.assert_removed(ids)
        self.assertEqual(d._column_repair_overlay_items, [])
        self.assertIn(other, d.canvas.find_all())
        self.assertIn(other, d.preview_scene.temporary_line_items)

    def test_replacement_hide_reopen_and_destroy_keep_or_clear_current_draft(self):
        d = self.d
        d.column_repair_choice_var.set('both')
        old_scene = d.preview_scene
        old = self.assert_registered()
        expected = self.overlay()
        d._create_preview_canvas(d.preview_window)
        self.case.pump()
        self.assertFalse(old & set(old_scene.temporary_line_items))
        self.assert_registered()
        self.assertEqual(self.overlay(), expected)
        current = self.assert_registered()
        d._hide_preview_window()
        self.case.pump()
        self.assert_removed(current)
        d._refresh_column_repair_overlay()
        self.assertEqual(d._column_repair_overlay_items, [])
        self.assertEqual(d.column_repair_choice_var.get(), 'both')
        d.preview_window.deiconify()
        self.case.pump()
        self.assert_registered()
        self.assertEqual(self.overlay(), expected)
        scene = d.preview_scene
        ids = self.assert_registered()
        d.preview_window.destroy()
        self.case.root.update()
        self.assertEqual(d._column_repair_overlay_items, [])
        self.assertFalse(ids & set(scene.temporary_line_items))

    def test_cancel_apply_withdraw_and_review_destroy_do_not_revive_overlay(self):
        from unittest.mock import Mock
        d = self.d
        for action in ('取消','套用','撤銷'):
            with self.subTest(action=action):
                if d.column_repair_plan is None:
                    d._open_column_association_repair()
                d.column_repair_choice_var.set('second')
                ids = self.assert_registered()
                commit = d.review_workflow.commit_column_association_repair = Mock(return_value=Event())
                withdraw = d.review_workflow.withdraw_column_association_repair = Mock(return_value=Event())
                with patch.object(d, '_refresh_result_views'), \
                     patch.object(d, '_show_workflow_confirmation_invalidations'):
                    self.button(action).invoke()
                self.assert_removed(ids)
                self.assertIsNone(d.column_repair_choice_var)
                self.assertIsNone(d.column_repair_plan)
                if action == '套用':
                    commit.assert_called_once_with(self.plan, ('S-second',))
                else:
                    commit.assert_not_called()
                if action == '撤銷':
                    withdraw.assert_called_once_with(self.plan)
                else:
                    withdraw.assert_not_called()
                d._rebuild_preview_scene()
                self.assertEqual(d._column_repair_overlay_items, [])
        d._open_column_association_repair()
        d._on_review_pan_destroy(Event(widget=d.window))
        self.assertIsNone(d.column_repair_plan)
        self.assertEqual(d._column_repair_overlay_items, [])

    def test_requires_review_keeps_disabled_formal_choice_on_rebuild(self):
        d = self.d
        d.column_repair_plan.status = 'requires_review'
        d.column_repair_choice_var.set('second')
        d._rebuild_preview_scene()
        self.assertEqual([r[1] for r in self.overlay()], ['#0d47a1','#9e9e9e'])

    def test_prepared_full_scene_includes_rebuilt_overlay_ids(self):
        from dxf_import.preview_pan import PreparedPanScene
        d = self.d
        d.PREVIEW_PAN_PREPARE_MARGIN = .1
        d.column_repair_choice_var.set('second')
        d._rebuild_preview_scene()
        ids = self.assert_registered()
        self.assertIsInstance(d._pan_coverage, PreparedPanScene)
        self.assertLessEqual(ids, set(d._pan_coverage.item_ids))
        self.assertEqual([r[1] for r in self.overlay()], ['#9e9e9e','#0d47a1'])
