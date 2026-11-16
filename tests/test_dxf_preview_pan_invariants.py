"""Native pan integration: cached Review, Project inputs and UI side effects."""
from contextlib import ExitStack
import copy
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch, PropertyMock

import test_dxf_preview_pan_gui as pan_gui


class PanDataIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pan_gui.NativePanTests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        pan_gui.NativePanTests.tearDownClass()

    def test_resume_uses_new_disposable_scene_and_ignores_old_work(self):
        from test_dxf_member_elevations import workflow, result
        from types import SimpleNamespace

        cases = []
        try:
            first = pan_gui.NativePanTests()
            first.setUp()
            cases.append(first)
            old = first.d
            current = result(walers=old.result.walers,
                             source_geometry=old.result.source_geometry,
                             source_texts=old.result.source_texts,
                             coordinate_system=old.result.coordinate_system)
            session = workflow(current)
            old.review_workflow = session
            old.PREVIEW_PAN_PREPARE_MARGIN = .1
            old._rebuild_preview_scene()
            first.pump()
            saved = copy.deepcopy(session.serialize_review_state())
            old._start_canvas_pan(SimpleNamespace(x=200, y=200))
            old._drag_canvas_pan(SimpleNamespace(x=240, y=220))
            old._hide_preview_window()
            first.pump()
            self.assertEqual(session.serialize_review_state(), saved)
            old.render_scheduler.close()

            second = pan_gui.NativePanTests()
            second.setUp()
            cases.append(second)
            fresh = second.d
            resumed = workflow(current, initial_state=saved)
            fresh.review_workflow = resumed
            fresh.PREVIEW_PAN_PREPARE_MARGIN = .1
            fresh._rebuild_preview_scene()
            second.pump()
            self.assertIsNot(fresh.review_workflow, old.review_workflow)
            self.assertIsNot(fresh.preview_scene, old.preview_scene)
            self.assertIsNot(fresh._pan_coverage, old._pan_coverage)
            self.assertIsNot(fresh._pan_gesture, old._pan_gesture)
            self.assertFalse(fresh._pan_gesture.active)
            before = resumed.serialize_review_state()
            view = fresh.preview_view_bounds
            old._end_canvas_pan(SimpleNamespace(x=900, y=900))
            second.pump()
            self.assertEqual(fresh.preview_view_bounds, view)
            self.assertEqual(resumed.serialize_review_state(), before)
            fresh._start_canvas_pan(SimpleNamespace(x=200, y=200))
            fresh._drag_canvas_pan(SimpleNamespace(x=202, y=201))
            second.pump()
            fresh._end_canvas_pan(SimpleNamespace(x=203, y=202))
            second.pump()
            self.assertEqual(resumed.serialize_review_state(), before)
            self.assertEqual(session.serialize_review_state(), saved)
            self.assertFalse(fresh.preview_scene.zone_annotation_items)
        finally:
            for case in reversed(cases):
                case.tearDown()

    def test_real_review_project_and_dirty_remain_unchanged_without_workflow_or_ui_refresh(self):
        from main import SupportInputApp
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone
        from bracing_optimizer.application.optimize_waler import OptimizeWaler
        from test_dxf_member_elevations import workflow, result
        from tkinter import ttk, Misc, Canvas, Frame

        for margin in (0., .1):
            for dirty in (False, True):
                with self.subTest(margin=margin, dirty=dirty), tempfile.TemporaryDirectory() as temp:
                    case = pan_gui.NativePanTests()
                    case.setUp()
                    try:
                        d = case.d
                        d.PREVIEW_PAN_PREPARE_MARGIN = margin
                        current = result(walers=d.result.walers, source_geometry=d.result.source_geometry,
                                         source_texts=d.result.source_texts,
                                         coordinate_system=d.result.coordinate_system)
                        session = workflow(current)
                        d.review_workflow = session
                        d._review_snapshot = session.snapshot
                        for name in d._REVIEW_SNAPSHOT_FIELDS:
                            d.__dict__.pop(name, None)
                        d.__dict__.pop('_selected_member', None)
                        d.__dict__.pop('_member_by_id', None)
                        d.preview_view_bounds = (-1., 11., -2., 10.)
                        d._rebuild_preview_scene()
                        case.pump()
                        owner = SupportInputApp.__new__(SupportInputApp)
                        owner.root = case.root
                        owner.project_data = ProjectDataModel(walers=[dict(
                            WalerID=m.id, StartX=m.start[0], StartY=m.start[1],
                            EndX=m.end[0], EndY=m.end[1]) for m in session.result.walers])
                        owner.project_dirty = dirty
                        owner.project_dirty_reason = 'existing' if dirty else ''
                        # Real native lists, attached to the same review window.
                        trees = [ttk.Treeview(d.window, columns=('value',)) for _ in range(2)]
                        for tree, key in zip(trees, ('W1', 'P1')):
                            tree.insert('', 'end', iid=key, values=(key,))
                            tree.selection_set(key)
                            tree.focus(key)
                        d.member_tree, d.candidate_tree = trees
                        def tree_state():
                            return [(tuple((key, tree.item(key)) for key in tree.get_children()),
                                     tree.selection(), tree.focus()) for tree in trees]
                        def formal():
                            return json.dumps(dict(input_data=owner.project_data.to_case_data(),
                                dxf_import_state=session.serialize_review_state()), sort_keys=True)
                        before = formal()
                        revision = session.revision
                        selected = copy.deepcopy(d.selection_state)
                        lists = copy.deepcopy(tree_state())
                        d.ui_state = dict(role_visibility=d._role_visibility_snapshot(), show_source=True)
                        preferences = copy.deepcopy(d.ui_state)
                        preference_file = Path(temp)/'ui.json'
                        preference_file.write_text(json.dumps(preferences), encoding='utf-8')
                        preference_bytes = preference_file.read_bytes()
                        panels = [d._update_selected_member_panel, d._rebuild_candidate_tree,
                                  d._update_candidate_tree_rows, d._update_candidate_detail_panel,
                                  d._sync_tree_selections_from_state, d._sync_candidate_tree_hover]
                        for spy in panels:
                            spy.reset_mock()
                        thread = threading.get_ident()
                        depth = [0]
                        mutations = [0]
                        with ExitStack() as stack:
                            # These are actual public mutation/use-case entry points.
                            forbidden = [
                                stack.enter_context(patch.object(session, 'recognize', side_effect=AssertionError('recognize'))),
                                stack.enter_context(patch.object(session, 'serialize_review_state', side_effect=AssertionError('serialize'))),
                                stack.enter_context(patch.object(type(session), 'snapshot', new_callable=PropertyMock,
                                                                 side_effect=AssertionError('snapshot'))),
                                stack.enter_context(patch.object(OptimizeSupportZone, 'execute', side_effect=AssertionError('solver'))),
                                stack.enter_context(patch.object(OptimizeWaler, 'execute', side_effect=AssertionError('solver'))),
                                stack.enter_context(patch.object(ProjectDataModel, 'replace_table', side_effect=AssertionError('project'))),
                                stack.enter_context(patch.object(SupportInputApp, '_mark_project_dirty', side_effect=AssertionError('dirty'))),
                                stack.enter_context(patch.object(SupportInputApp, '_clear_project_dirty', side_effect=AssertionError('dirty'))),
                                stack.enter_context(patch.object(d, '_save_ui_state', side_effect=AssertionError('preferences'))),
                            ]
                            stack.enter_context(patch.object(d, '_ui_state_path', return_value=preference_file))
                            for name in ('_start_canvas_pan', '_drag_canvas_pan', '_end_canvas_pan',
                                         '_apply_preview_pan', '_rebuild_preview_scene', '_interrupt_preview_pan'):
                                original = getattr(d, name)
                                def production(*args, _original=original, **kwargs):
                                    depth[0] += 1
                                    try:
                                        return _original(*args, **kwargs)
                                    finally:
                                        depth[0] -= 1
                                stack.enter_context(patch.object(d, name, production))
                            update = Misc.update
                            def checked_update(widget):
                                self.assertEqual(depth[0], 0, 'nested Tk event loop')
                                return update(widget)
                            stack.enter_context(patch.object(Misc, 'update', checked_update))
                            for cls, names in ((Canvas, ('create_line', 'create_text', 'create_oval',
                                    'create_rectangle', 'delete', 'move', 'coords', 'itemconfigure')),
                                               (Frame, ('configure',))):
                                for name in names:
                                    original = getattr(cls, name)
                                    def checked(widget, *args, _original=original, **kwargs):
                                        self.assertEqual(threading.get_ident(), thread)
                                        mutations[0] += 1
                                        return _original(widget, *args, **kwargs)
                                    stack.enter_context(patch.object(cls, name, checked))
                            for dx, dy in ((2, 1), (1200, 300)):
                                d._start_canvas_pan(type('Event', (), dict(x=200, y=200))())
                                d._drag_canvas_pan(type('Event', (), dict(x=200+dx, y=200+dy))())
                                case.pump()
                                d._end_canvas_pan(type('Event', (), dict(x=203+dx, y=202+dy))())
                                case.pump()
                            d._start_canvas_pan(type('Event', (), dict(x=200, y=200))())
                            d._drag_canvas_pan(type('Event', (), dict(x=204, y=202))())
                            d._hide_preview_window()
                            case.pump()
                            d.preview_window.deiconify()  # Explicit user reopen in the fixture.
                            case.pump()
                            d._end_canvas_pan(type('Event', (), dict(x=900, y=900))())
                            case.pump()
                            for spy in forbidden:
                                spy.assert_not_called()
                            for spy in panels:
                                spy.assert_not_called()
                        self.assertGreater(mutations[0], 0)
                        self.assertGreater(d.performance_diagnostics.pan_updates, 0)
                        self.assertEqual(formal(), before)
                        self.assertEqual(session.revision, revision)
                        self.assertEqual(d.selection_state, selected)
                        self.assertEqual(tree_state(), lists)
                        self.assertEqual(d.ui_state, preferences)
                        self.assertEqual(preference_file.read_bytes(), preference_bytes)
                        self.assertEqual(owner.project_dirty, dirty)
                        self.assertEqual(owner.project_dirty_reason, 'existing' if dirty else '')
                        self.assertFalse(d.preview_scene.zone_annotation_items)
                    finally:
                        case.tearDown()


if __name__ == '__main__':
    unittest.main()
