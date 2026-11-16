"""Real ttk lifecycle and font/DPI layout checks for the nested editor."""

from dataclasses import replace
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from dxf_import.double_support_settings import DoubleSupportSettingsEditor
from dxf_import.models import DXFImportError
from tests.test_dxf_manual_double_support import drawing, pair, strut, workflow


class ManualPairEditorTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.title("DXF 配對介面測試")
        self.root.geometry("220x60+0+0")
        self.workflow = workflow(drawing(strut("S1", 0.), strut("S2", 1280.), strut("S3", 4000.)))
        self.refreshes = []
        self.dialog = SimpleNamespace(tk=tk, ttk=ttk, window=self.root, review_workflow=self.workflow,
            _sync_review_workflow_state=lambda: None,
            _refresh_result_views=lambda **kw: self.refreshes.append(kw),
            _show_workflow_confirmation_invalidations=lambda _mutation: None)

    def tearDown(self):
        self.root.destroy()

    def editor(self):
        result = DoubleSupportSettingsEditor(self.dialog)
        self.root.update()
        return result

    def choose(self, editor, first="S1", second="S2"):
        for variable, value in zip(editor.variables, (first, second)):
            variable.set(value)
        editor.assess()
        self.root.update()

    def test_four_columns_search_and_nested_cancel_are_draft_only(self):
        editor = self.editor()
        before = self.workflow.snapshot
        self.assertEqual(editor.tree["columns"], ("first", "second", "origin", "status"))
        self.assertFalse(editor.tree.bind("<Double-1>"))
        self.assertFalse(editor.tree.bind("<space>"))
        editor.open_add()
        child = editor.child
        editor.open_add()
        self.assertIs(editor.child, child)
        self.choose(editor, "S", "S2")
        self.assertIn("S1", editor.boxes[0]["values"])
        self.assertTrue(editor.add_button.instate(["disabled"]))
        self.choose(editor, "S1", "S1")
        self.assertTrue(editor.add_button.instate(["disabled"]))
        self.choose(editor)
        self.assertFalse(editor.add_button.instate(["disabled"]))
        editor.add()
        self.assertEqual(editor.tree.item("0", "values")[2:], ("人工", "待套用"))
        self.assertEqual(self.workflow.snapshot, before)
        editor.open_add()
        child = editor.child
        editor.close()
        self.assertFalse(child.winfo_exists())
        self.assertEqual(self.workflow.snapshot, before)

    def test_success_applies_once_and_failure_or_stale_preserves_editor(self):
        editor = self.editor()
        editor.open_add()
        self.choose(editor)
        editor.add()
        with patch.object(self.workflow, "commit_double_support_settings", side_effect=DXFImportError("failed")), patch.object(editor, "warn"):
            editor.apply()
        self.assertTrue(editor.window.winfo_exists())
        self.assertEqual(editor.draft.manual_pairs, (pair(),))
        self.workflow.revision += 1
        with patch.object(editor, "warn") as warn:
            editor.apply()
        warn.assert_called_once()
        self.assertTrue(editor.window.winfo_exists())
        self.assertEqual(self.workflow.manual_double_support_data.definitions, ())
        editor.close()
        editor = self.editor()
        editor.open_add()
        self.choose(editor)
        editor.add()
        revision = self.workflow.revision
        editor.apply()
        self.assertEqual(self.workflow.revision, revision + 1)
        self.assertEqual(len(self.refreshes), 1)
        self.assertIsNone(self.dialog.double_support_settings_window)

    def test_occupied_search_shows_partner_and_blockers_disable_add(self):
        self.workflow = workflow(drawing(strut("S1", 0.), strut("S2", 1000.), strut("S3", 4000.)))
        self.dialog.review_workflow = self.workflow
        editor = self.editor()
        editor.open_add()
        self.choose(editor, "S1", "S3")
        self.assertNotIn("S1", editor.options)
        self.assertIn("S2", editor.add_summary.get())
        self.assertTrue(editor.add_button.instate(["disabled"]))
        editor.close()

    def test_windows_font_scaling_100_125_150_has_visible_rows_and_actions(self):
        from tkinter import font
        previous_line_height = 0
        for ratio in (1., 1.25, 1.5):
            with self.subTest(ratio=ratio):
                self.root.tk.call("tk", "scaling", (96 / 72) * ratio)
                for name in ("TkDefaultFont", "TkHeadingFont", "TkTextFont"):
                    current_font = font.nametofont(name, root=self.root)
                    current_font.configure(size=current_font.actual("size"))
                editor = self.editor()
                editor.open_add()
                self.choose(editor)
                self.root.update_idletasks()
                default_font = font.nametofont("TkDefaultFont", root=self.root)
                self.assertGreater(default_font.metrics("linespace"), previous_line_height)
                previous_line_height = default_font.metrics("linespace")
                rowheight = int(ttk.Style(self.root).lookup("DoubleSupport.Treeview", "rowheight"))
                self.assertGreaterEqual(rowheight, default_font.metrics("linespace") + 4)
                for window in (editor.window, editor.child):
                    self.assertLessEqual(window.winfo_reqwidth(), self.root.winfo_screenwidth())
                    self.assertLessEqual(window.winfo_reqheight(), self.root.winfo_screenheight())
                self.assertTrue(editor.add_button.winfo_ismapped())
                self.assertGreater(editor.add_button.winfo_width(), default_font.measure(editor.add_button["text"]))
                self.assertGreater(editor.child.winfo_height(), editor.add_button.winfo_rooty()-editor.child.winfo_rooty()+editor.add_button.winfo_height())
                editor.close()


if __name__ == "__main__":
    unittest.main()
