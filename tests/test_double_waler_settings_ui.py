from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import Mock

from dxf_import.double_support_settings import DoubleSupportSettingsEditor
from tests import test_double_waler_settings as fixtures


class DoubleWalerSettingsUITests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.DoubleWalerSettingsTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.root.geometry("220x60+0+0")
        self.dialog = SimpleNamespace(tk=tk, ttk=ttk, window=self.root, review_workflow=self.fixture.workflow,
            _sync_review_workflow_state=Mock(), _refresh_result_views=Mock(),
            _show_workflow_confirmation_invalidations=Mock(), _show_double_support_settings_error=Mock())

    def editor(self):
        editor = DoubleSupportSettingsEditor(self.dialog)
        self.root.update()
        return editor

    def prepare_both_pages(self, editor):
        editor.open_add()
        for variable, identifier in zip(editor.variables, ("S1", "S2")):
            variable.set(identifier)
        editor.assess()
        self.root.update()
        self.assertFalse(editor.add_button.instate(["disabled"]))
        editor.add_button.invoke()
        editor.notebook.select(editor.waler_tab)
        self.root.update()
        key = next(key for key, row in editor.waler_page.rows.items() if row.origin == 'auto')
        editor.waler_tree.selection_set(key)
        editor.selected_waler()
        editor.unpair_waler()

    def test_switch_pages_keeps_draft_and_cancel_discards_both(self):
        before = self.fixture.workflow.world_result
        editor = self.editor()
        self.assertEqual([editor.notebook.tab(tab, "text") for tab in editor.notebook.tabs()], ["支撐", "圍令"])
        self.prepare_both_pages(editor)
        self.assertEqual(len(editor.draft.manual_pairs), 1)
        self.assertEqual(len(editor.draft.waler_changes.excluded), 1)
        editor.notebook.select(editor.support_tab)
        self.root.update()
        self.assertEqual(len(editor.tree.get_children()), 1)
        editor.close()
        self.assertEqual(self.fixture.workflow.world_result, before)
        self.dialog._sync_review_workflow_state.assert_not_called()

    def test_apply_commits_both_pages_once_and_closes_window(self):
        editor = self.editor()
        self.prepare_both_pages(editor)
        editor.apply()
        self.assertEqual(self.fixture.workflow.manual_double_support_data.definitions, (self.fixture.support,))
        self.assertEqual(len(self.fixture.workflow.waler_pair_settings.excluded_auto_pairs), 1)
        self.dialog._sync_review_workflow_state.assert_called_once()
        self.assertIsNone(self.dialog.double_support_settings_window)

    def test_stale_apply_keeps_both_live_pages_unchanged_and_displays_error(self):
        editor = self.editor()
        self.prepare_both_pages(editor)
        self.fixture.workflow.revision += 1
        before = self.fixture.workflow.world_result
        editor.apply()
        self.assertEqual(self.fixture.workflow.world_result, before)
        self.dialog._show_double_support_settings_error.assert_called_once()
        self.assertTrue(editor.window.winfo_exists())
        editor.close()

    def test_waler_page_has_four_columns_management_tools_and_reachable_actions_at_dpi_scales(self):
        for ratio in (1., 1.25, 1.5):
            self.root.tk.call("tk", "scaling", (96 / 72) * ratio)
            editor = self.editor()
            editor.window.geometry("620x420")
            editor.notebook.select(editor.waler_tab)
            self.root.update()
            self.assertEqual(editor.waler_tree["columns"], ("first", "second", "origin", "status"))
            self.assertEqual(len(editor.waler_tree.get_children()), 1)
            page = editor.waler_page
            buttons = [widget for widget in page.remove_button.master.winfo_children() if isinstance(widget, ttk.Button)]
            self.assertEqual([button["text"] for button in buttons], ["人工新增", "移除人工配對", "詳細資訊"])
            self.assertTrue(editor.unpair_waler_button.winfo_ismapped())
            self.assertLess(editor.unpair_waler_button.winfo_rooty(), editor.window.winfo_rooty() + editor.window.winfo_height())
            self.assertTrue(editor.waler_tree.winfo_ismapped())
            editor.close()


if __name__ == "__main__":
    unittest.main()
