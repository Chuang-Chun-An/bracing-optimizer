"""Real Tk acceptance for the DXF Preview elevation display projection."""

import copy
import json
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.dialog import DXFImportDialog
from dxf_import.preview_visibility import ElevationFilter
from tests import test_dxf_elevation_sources as source_fixtures


# Uses the real Windows keyboard focus: tools.verify never runs two such modules at once.
VERIFY_REQUIRES_FOREGROUND = True


class ElevationPreviewGuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.callback_errors = []
        self.root.report_callback_exception = lambda *error: self.callback_errors.append(error)
        fixture = source_fixtures.ElevationSourcePipelineTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        document = ezdxf.readfile(fixture.path)
        document.layers.new("REFERENCE")
        document.modelspace().add_line((-1000, -1000), (11000, 7000),
                                      dxfattribs={"layer": "REFERENCE"})
        document.saveas(fixture.path)
        fixture.roles["REFERENCE"] = "auxiliary"
        fixture.session = fixture.workflow()
        fixture.session.recognize(fixture.roles)
        combined = next(x for x in fixture.session.result.walers if len(x.source_handles) == 2)
        fixture.session.set_member_elevation("waler", combined.id, "-1")
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.preferences = Path(self.folder.name) / "ui.json"
        self.enterContext(patch.object(DXFImportDialog, "_ui_state_path", return_value=self.preferences))
        self.dialog = self.open_dialog(fixture.session.serialize_review_state(),
                                       fixture.session.world_result)

    def open_dialog(self, state, cached=None):
        dialog = DXFImportDialog(self.root, self.fixture.path, initial_state=state,
                                 resume_review=True, initial_world_result=cached)
        self.root.update()
        self.assertFalse(self.callback_errors)
        self.addCleanup(self.cancel_callbacks, dialog)
        return dialog

    def cancel_callbacks(self, dialog):
        for identifier in self.root.tk.call("after", "info"):
            self.root.after_cancel(identifier)

    def choose(self, choice):
        dialog = self.dialog
        dialog.preview_elevation_control.current(dialog._preview_elevation_options.index(choice))
        dialog.preview_elevation_control.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.assertFalse(self.callback_errors)

    @staticmethod
    def tree_states(parent):
        states = {}

        def visit(widget):
            if isinstance(widget, ttk.Treeview):
                rows = []

                def descendants(iid=""):
                    for child in widget.get_children(iid):
                        rows.append((child, iid, widget.item(child)))
                        descendants(child)

                descendants()
                states[str(widget)] = (rows, widget.selection(), widget.focus(),
                    widget.xview(), widget.yview(), widget.cget("columns"),
                    widget.cget("displaycolumns"), widget.pack_info() if widget.winfo_manager() == "pack"
                    else widget.grid_info())
            for child in widget.winfo_children():
                visit(child)

        visit(parent)
        return states

    def test_minimum_window_controls_and_native_keyboard_remain_usable(self):
        dialog = self.dialog
        preview = dialog.preview_window
        preview.geometry("640x480")
        self.root.update()
        self.assertEqual(tuple(map(int, preview.minsize())), (640, 480))
        control = dialog.preview_elevation_control
        self.assertEqual(str(control.cget("state")), "readonly")
        for expanded in (False, True):
            if dialog.preview_visibility_expanded != expanded:
                dialog._toggle_preview_visibility_panel()
            self.root.update()
            for widget in (control, dialog.preview_visibility_toggle_button, dialog.canvas):
                self.assertTrue(widget.winfo_ismapped())
                self.assertGreater(widget.winfo_width(), 20)
                self.assertGreater(widget.winfo_height(), 1)
                self.assertGreaterEqual(widget.winfo_rootx(), preview.winfo_rootx())
                self.assertLessEqual(widget.winfo_rootx() + widget.winfo_width(),
                                     preview.winfo_rootx() + preview.winfo_width())
                self.assertLessEqual(widget.winfo_rooty() + widget.winfo_height(),
                                     preview.winfo_rooty() + preview.winfo_height())
            previous = control.tk.call("tk_focusPrev", str(control))
            self.assertEqual(str(control.tk.call("tk_focusNext", previous)), str(control))
            control.focus_force()
            control.event_generate("<KeyPress-Down>")
            self.root.update()
            # Escape closes the native dropdown; there are no added widget key bindings.
            control.event_generate("<KeyPress-Escape>")
            self.root.update()
        self.choose(ElevationFilter("exact", -1000))
        self.assertEqual(dialog.preview_elevation_filter.value_mm, -1000)

    def test_all_real_trees_and_formal_state_survive_every_filter_and_idle_flush(self):
        dialog = self.dialog
        self.assertEqual(set(dialog.review_item_by_tree_iid.values()),
                         {item.key for item in dialog.review_items})
        dialog.problem_filter_var.set("error")
        dialog._refresh_problem_tree()
        member_id = dialog.result.walers[0].id
        dialog.member_tree.selection_set(dialog.member_tree_iid_by_member_id[member_id])
        self.root.update()
        for tree in (dialog.member_tree, dialog.problem_tree, dialog.candidate_tree,
                     dialog.detail_problem_tree, dialog.pending_source_tree):
            children = tree.get_children()
            if children:
                tree.item(children[0], tags=(*tree.item(children[0], "tags"), "hover"))
            tree.yview_moveto(1)
        self.root.update()
        before_trees = self.tree_states(dialog.window)
        before_problem_filter = dialog.problem_filter_var.get()
        workflow = dialog.review_workflow
        before_payload = copy.deepcopy(dialog._build_review_state())
        before_snapshot, revision = workflow.snapshot, workflow.revision
        before_selection = copy.deepcopy(dialog.selection_state)
        before_view = dialog.preview_view_bounds
        protected = ("_rebuild_candidate_tree", "_update_candidate_tree_rows",
            "_sync_tree_selections_from_state", "_sync_candidate_tree_hover",
            "_update_selected_member_panel", "_update_candidate_detail_panel")
        spies = [self.enterContext(patch.object(dialog, name, wraps=getattr(dialog, name)))
                 for name in protected]
        recognize = self.enterContext(patch.object(workflow, "recognize", wraps=workflow.recognize))
        commit = self.enterContext(patch.object(workflow, "set_member_elevation",
                                               wraps=workflow.set_member_elevation))
        for choice in (ElevationFilter("unset"), ElevationFilter("exact", -1000),
                       ElevationFilter("exact", 0), ElevationFilter()):
            self.choose(choice)
            self.assertEqual(self.tree_states(dialog.window), before_trees)
            self.assertEqual(dialog.problem_filter_var.get(), before_problem_filter)
            self.assertEqual(dialog.selection_state, before_selection)
            self.assertEqual(dialog.preview_view_bounds, before_view)
            self.assertEqual(workflow.snapshot, before_snapshot)
            self.assertEqual(workflow.revision, revision)
            self.assertEqual(dialog._build_review_state(), before_payload)
        for spy in (*spies, recognize, commit):
            spy.assert_not_called()

    def test_hide_reopen_pause_memory_and_disk_resume_keep_only_session_choice(self):
        dialog = self.dialog
        self.choose(ElevationFilter("exact", -1000))
        dialog._hide_preview_window()
        dialog._open_preview_window()
        self.root.update()
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("exact", -1000))
        dialog.role_visibility_vars["auxiliary"].set(False)
        dialog.show_source_var.set(False)
        cached = dialog.world_result
        dialog._pause()
        state = dialog.review_state
        preferences = json.loads(self.preferences.read_text(encoding="utf8"))
        self.assertNotIn("preview_elevation_filter", preferences)
        self.assertNotIn("preview_elevation_filter", state)
        self.assertEqual(set(preferences), {"main_geometry", "main_maximized", "preview_geometry",
            "show_source", "role_visibility", "show_auxiliary", "performance_diagnostics"})
        for memory in (cached, None):
            resumed = self.open_dialog(json.loads(json.dumps(state)), memory)
            self.assertEqual(resumed.preview_elevation_filter, ElevationFilter())
            self.assertFalse(resumed.role_visibility_vars["auxiliary"].get())
            self.assertFalse(resumed.show_source_var.get())
            self.assertEqual(set(resumed.review_item_by_tree_iid.values()),
                             {item.key for item in resumed.review_items})
            resumed.window.destroy()

    def test_member_edit_rebuilds_canvas_without_old_items_or_list_refresh(self):
        dialog = self.dialog
        self.choose(ElevationFilter("exact", -1000))
        old_items = set(dialog.canvas.find_all())
        old_result = dialog.result
        member = next(member for member in dialog.result.walers
                      if self.fixture.first in member.source_handles)
        dialog.review_workflow.set_member_elevation("waler", member.id, "-2")
        refresh = self.enterContext(patch.object(dialog, "_refresh_result_views", wraps=dialog._refresh_result_views))
        dialog._sync_review_workflow_state()
        self.root.update()
        self.assertFalse(self.callback_errors)
        self.assertIsNot(dialog.result, old_result)
        self.assertFalse(old_items & set(dialog.canvas.find_all()))
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("exact", -1000))
        refresh.assert_not_called()
        projection = dialog._preview_elevation_projection()
        checked = 0
        for handle, items in dialog.preview_scene.source_handle_items.items():
            expected = projection.source_matches("waler", handle, dialog.preview_elevation_filter)
            for item in items:
                role = dialog.canvas.gettags(item)
                if dialog._preview_role_tag("waler") in role:
                    checked += 1
                    self.assertEqual(dialog.canvas.itemcget(item, "state"), "normal" if expected else "hidden")
        self.assertGreater(checked, 0)
        for member_id, _start, _end in dialog.canvas_member_hit_lines:
            member = dialog._member_by_id(member_id)
            self.assertTrue(dialog._member_is_base_visible(member))

    def test_display_selection_does_not_commit_existing_editor_draft(self):
        dialog = self.dialog
        member_id = dialog.result.walers[0].id
        dialog.member_tree.selection_set(dialog.member_tree_iid_by_member_id[member_id])
        self.root.update()
        self.assertIsNotNone(dialog.center_elevation_entry)
        dialog.center_elevation_var.set("-3")
        dialog.center_elevation_entry.focus_force()
        commit = self.enterContext(patch.object(dialog.review_workflow, "set_member_elevation",
                                                wraps=dialog.review_workflow.set_member_elevation))
        dialog.preview_elevation_control.focus_force()
        self.choose(ElevationFilter("unset"))
        commit.assert_not_called()
        self.assertEqual(dialog.center_elevation_var.get(), "-3")
        dialog.center_elevation_entry.focus_force()
        dialog.center_elevation_entry.event_generate("<KeyPress-Return>")
        self.root.update()
        commit.assert_called_once()
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("unset"))

    def test_active_pick_candidates_temporary_line_and_escape_keep_original_contract(self):
        dialog = self.dialog
        member_id = dialog.result.struts[0].id
        dialog.member_tree.selection_set(dialog.member_tree_iid_by_member_id[member_id])
        self.root.update()
        dialog._begin_candidate_pick("pick_start")
        self.root.update()
        self.assertEqual(dialog.selection_state.mode, "pick_start")
        before = copy.deepcopy(dialog.selection_state)
        hits = tuple(dialog.canvas_candidate_hit_points)
        temporary = [(dialog.canvas.coords(item), dialog.canvas.itemcget(item, "state"))
                     for item in dialog.preview_scene.temporary_line_items]
        self.choose(ElevationFilter("exact", -1000))
        self.assertEqual(dialog.selection_state, before)
        self.assertEqual(tuple(dialog.canvas_candidate_hit_points), hits)
        self.assertEqual([(dialog.canvas.coords(item), dialog.canvas.itemcget(item, "state"))
                         for item in dialog.preview_scene.temporary_line_items], temporary)
        dialog.preview_window.event_generate("<KeyPress-Escape>")
        self.root.update()
        self.assertEqual(dialog.selection_state.mode, "idle")
        self.assertEqual(dialog.selection_state.pending_start_point_id, before.pending_start_point_id)
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("exact", -1000))

    def test_batch_reintegration_exclusion_cancel_and_failed_edit_refresh_only_adopted_data(self):
        self.dialog.window.destroy()
        self.fixture.restore_legacy_source_elevation(self.fixture.first, '-2')
        self.dialog = self.open_dialog(self.fixture.session.serialize_review_state(),
                                       self.fixture.session.world_result)
        dialog = self.dialog
        workflow = dialog.review_workflow
        self.choose(ElevationFilter("exact", -1000))
        with patch.object(workflow.importer, "convert", wraps=workflow.importer.convert) as rebuild:
            workflow.set_elevation_groups({"primary_support": "-1"})
        rebuild.assert_called_once()
        dialog._sync_review_workflow_state()
        self.root.update()
        # Explicitly separated assignments remain independent even when equal.
        # Display consumes the adopted rebuild without forcing a new owner merge.
        self.assertEqual(set(dialog._preview_elevation_projection().members.values()), {-1000})
        self.assertTrue(all(dialog._member_is_base_visible(member) for member in dialog.result.walers))
        item = next(item for item in workflow.review_items
                    if item.role == "waler" and self.fixture.first in item.source_handles)
        before = workflow.serialize_review_state()
        plan, _, _ = workflow.plan_source_exclusion_for_item(item)
        self.assertEqual(workflow.serialize_review_state(), before)
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("exact", -1000))
        workflow.commit_source_exclusion_plan(plan)
        dialog._sync_review_workflow_state()
        self.root.update()
        self.assertFalse(any(self.fixture.first in member.source_handles for member in dialog.result.walers))
        before = workflow.serialize_review_state()
        with patch.object(workflow.importer, "convert", side_effect=RuntimeError("failed stage")):
            with self.assertRaisesRegex(RuntimeError, "failed stage"):
                workflow.set_elevation_groups({"primary_support": "-3"})
        self.assertEqual(workflow.serialize_review_state(), before)
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("exact", -1000))
        self.assertFalse(self.callback_errors)

    def test_old_missing_values_stay_unset_until_original_engineering_command(self):
        self.dialog.window.destroy()
        state = self.fixture.session.serialize_review_state()
        state.pop("center_elevations")
        self.dialog = self.open_dialog(state)
        dialog = self.dialog
        self.choose(ElevationFilter("unset"))
        self.assertEqual(dialog._preview_elevation_projection().values_mm, ())
        self.assertTrue(all(value is None for value in dialog._preview_elevation_projection().members.values()))
        dialog.review_workflow.set_elevation_groups({"primary_support": "-3.5"})
        dialog._sync_review_workflow_state()
        self.root.update()
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("unset"))
        self.assertIn(-3500, dialog._preview_elevation_projection().values_mm)
        self.assertFalse(any(dialog._member_is_base_visible(member) for member in dialog.result.walers))

    def test_real_fit_uses_visible_geometry_and_keeps_empty_view_operable(self):
        dialog = self.dialog
        dialog.show_source_var.set(False)
        dialog.role_visibility_vars["auxiliary"].set(False)
        dialog._on_preview_visibility_changed()
        self.choose(ElevationFilter("unset"))
        self.assertFalse(dialog._has_visible_preview_content())
        empty_bounds = dialog.preview_view_bounds
        dialog._zoom_extents()
        self.root.update()
        self.assertEqual(dialog.preview_view_bounds, empty_bounds)
        self.choose(ElevationFilter("exact", -1000))
        dialog._zoom_extents()
        self.root.update()
        hidden = max(dialog.result.walers, key=lambda member: member.start[1])
        visible = min(dialog.result.walers, key=lambda member: member.start[1])
        self.assertFalse(dialog._member_is_base_visible(hidden))
        self.assertLess(dialog.preview_view_bounds[3], hidden.start[1])
        dialog._select_member(hidden.id, source="component_tree", refit=False, clear_problem=True)
        self.root.update()
        selected_item = dialog.preview_scene.selection_items["selected_component"]
        self.assertEqual(dialog.canvas.itemcget(selected_item, "state"), "normal")
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("exact", -1000))
        dialog._zoom_extents()
        self.root.update()
        self.assertGreaterEqual(dialog.preview_view_bounds[3], hidden.start[1])
        dialog._select_member(visible.id, source="component_tree", refit=False, clear_problem=True)
        self.root.update()
        selected_item = dialog.preview_scene.selection_items["selected_component"]
        self.assertEqual(dialog.canvas.coords(selected_item),
            [*dialog._project_preview_point(visible.start), *dialog._project_preview_point(visible.end)])
        self.assertNotIn(hidden.id, {identifier for identifier, _, _ in dialog.canvas_member_hit_lines})
        self.assertFalse(self.callback_errors)


if __name__ == "__main__":
    unittest.main()
