"""Real Tk acceptance through DXFImportDialog and its normal Preview/list."""

import os
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from bracing_optimizer.infrastructure.cad_builder import TempEventWatcher
from dxf_import.dialog import DXFImportDialog
from tests.waler_split_fixtures import open_split_workflow, write_split_dxf


class WalerSplitGuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            if os.environ.get("WALER_SPLIT_REQUIRE_TK") == "1":
                raise
            self.skipTest(f"Tk display unavailable: {exc}")
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.errors = []
        self.root.report_callback_exception = lambda *error: self.errors.append(error)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "split.dxf"
        write_split_dxf(self.path)
        self.enterContext(patch.object(DXFImportDialog, "_ui_state_path", return_value=Path(self.directory.name) / "ui.json"))
        self.addCleanup(self.cancel_callbacks)

    def cancel_callbacks(self):
        for identifier in self.root.tk.call("after", "info"):
            self.root.after_cancel(identifier)

    def open_dialog(self, usage="waler", saved=None, cached=None):
        if saved is None:
            session = open_split_workflow(self.path, usage=usage)
            saved, cached = session.serialize_review_state(), session.world_result
        dialog = DXFImportDialog(self.root, self.path, initial_state=saved,
            initial_world_result=cached, resume_review=True,
            cad_event_watcher=TempEventWatcher(Path(self.directory.name) / "cad-event.json"))
        self.root.update()
        self.assertFalse(self.errors)
        return dialog

    def widgets(self, parent):
        for child in parent.winfo_children():
            yield child
            yield from self.widgets(child)

    def test_split_buttons_are_uncovered_and_clickable_with_cad_status(self):
        dialog = self.open_dialog()
        dialog._select_member("W1", refit=False, clear_problem=True)
        dialog.cad_temp_status_var.set("請先選取構件，再由 CAD 指定工程線。")
        baseline = dialog.review_workflow.snapshot
        for geometry in ("1024x768+0+0", "1280x720+0+0"):
            with self.subTest(geometry=geometry):
                dialog.window.state("normal")
                dialog.window.geometry(geometry)
                dialog.window.lift()
                dialog.waler_split_reason_var.set("相關支撐連接尚未完成；" * 6)
                self.root.update()
                status = dialog.cad_temp_status_label
                tools = dialog.waler_split_tools
                self.assertGreaterEqual(
                    tools.winfo_rooty(), status.winfo_rooty() + status.winfo_height()
                )
                canvas = dialog.review_detail_canvas
                content = dialog.review_detail_content
                button = dialog.waler_split_button
                target_y = button.winfo_rooty() - content.winfo_rooty()
                canvas.yview_moveto(max(0, target_y - 30) / content.winfo_height())
                self.root.update()
                for action in (button, dialog.waler_split_cancel_button):
                    self.assertTrue(action.winfo_ismapped())
                    self.assertGreaterEqual(action.winfo_rootx(), canvas.winfo_rootx())
                    self.assertGreaterEqual(action.winfo_rooty(), canvas.winfo_rooty())
                    self.assertLessEqual(
                        action.winfo_rootx() + action.winfo_width(),
                        canvas.winfo_rootx() + canvas.winfo_width(),
                    )
                    self.assertLessEqual(
                        action.winfo_rooty() + action.winfo_height(),
                        canvas.winfo_rooty() + canvas.winfo_height(),
                    )
                x, y = button.winfo_width() // 2, button.winfo_height() // 2
                button.event_generate("<Enter>")
                button.event_generate("<ButtonPress-1>", x=x, y=y)
                button.event_generate("<ButtonRelease-1>", x=x, y=y)
                self.root.update()
                self.assertIsNotNone(dialog.waler_split_editor)
                dialog.waler_split_editor.close()
                self.assertEqual(dialog.review_workflow.snapshot, baseline)
        self.assertFalse(self.errors)

    def test_one_field_errors_split_selection_preview_undo_and_native_cancel(self):
        raw = self.path.read_bytes()
        dialog = self.open_dialog()
        dialog._select_member("W1", refit=False, clear_problem=True)
        viewport = dialog.preview_viewport.view_bounds
        dialog.waler_split_button.invoke()
        editor = dialog.waler_split_editor
        self.root.update()
        self.assertEqual(len([w for w in self.widgets(editor.window) if isinstance(w, ttk.Entry)]), 1)
        baseline = dialog.review_workflow.snapshot
        for invalid in ("abc", "0", "2000", "2500"):
            editor.distance.set(invalid)
            editor.apply_button.invoke()
            self.root.update()
            self.assertTrue(editor.status.get())
            self.assertEqual(dialog.review_workflow.snapshot, baseline)
            self.assertIs(dialog.waler_split_editor, editor)
        editor.window.event_generate("<Escape>")
        self.root.update()
        if dialog.waler_split_editor is not None:  # Native window-close path.
            editor.close()
        self.assertEqual(dialog.review_workflow.snapshot, baseline)
        dialog._open_waler_split()
        editor = dialog.waler_split_editor
        editor.distance.set("4000")
        editor.apply_button.invoke()
        self.root.update()
        self.assertFalse(self.errors)
        self.assertIsNone(dialog.waler_split_editor)
        self.assertEqual(len(dialog.result.walers), 3)
        self.assertEqual(dialog.preview_viewport.view_bounds, viewport)
        children = [member for member in dialog.result.walers if member.split_subject is not None]
        self.assertEqual(dialog.selected_member_id, children[0].id)
        for member in children:
            dialog._select_member("W2", refit=False, clear_problem=True)
            self.root.update()
            midpoint = ((member.start[0]+member.end[0])/2, (member.start[1]+member.end[1])/2)
            if member is children[0]:
                midpoint = (member.start[0], member.start[1] + 1000)
            screen = dialog._project_preview_point(midpoint)
            dialog.canvas.event_generate("<Button-1>", x=round(screen[0]), y=round(screen[1]))
            self.root.update()
            self.assertEqual(dialog.selected_member_id, member.id)
            dialog._select_member(member.id, refit=False, clear_problem=True)
            self.root.update()
            self.assertEqual(dialog._selected_review_item().split_subject, member.split_subject)
        dialog._confirm_selected_review_item()
        self.assertTrue(dialog.review_workflow.is_review_item_confirmed(dialog._selected_review_item()))
        sibling = next(item for item in dialog.review_items if item.member_id == children[0].id)
        self.assertFalse(dialog.review_workflow.is_review_item_confirmed(sibling))
        # Avoid the unrelated informational confirmation-invalidation message.
        dialog.review_workflow.review_confirmations = {}
        dialog.waler_split_cancel_button.invoke()
        self.root.update()
        self.assertEqual(len(dialog.result.walers), 2)
        self.assertFalse(dialog.review_workflow.waler_splits.operations)
        self.assertEqual(dialog.preview_viewport.view_bounds, viewport)
        self.assertFalse(self.errors)
        self.assertEqual(self.path.read_bytes(), raw)

    def test_second_group_save_disk_resume_then_cancel_in_normal_dialog(self):
        dialog = self.open_dialog("waler_secondary")
        dialog._select_member("W1", refit=False, clear_problem=True)
        dialog._open_waler_split()
        dialog.waler_split_editor.distance.set("4000")
        dialog.waler_split_editor.apply_button.invoke()
        self.root.update()
        self.assertEqual(len(dialog.result.walers), 3)
        saved = dialog.review_workflow.serialize_review_state()
        subjects = {member.split_subject for member in dialog.result.walers if member.split_subject}
        dialog._cancel()
        self.cancel_callbacks()
        resumed = self.open_dialog(saved=saved)
        self.assertEqual({member.split_subject for member in resumed.result.walers if member.split_subject}, subjects)
        resumed.waler_split_cancel_button.invoke()
        self.root.update()
        self.assertEqual(len(resumed.result.walers), 2)
        self.assertFalse(self.errors)


if __name__ == "__main__":
    unittest.main()
