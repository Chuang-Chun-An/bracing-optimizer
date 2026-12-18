"""Real Tk acceptance for the compact Jack summary and complete-setting draft."""

import copy
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from main import SupportInputApp
from tests.test_engineering_input_change_impact import project
from tests.test_engineering_result_changes import results


# Uses the real Windows keyboard focus: tools.verify never runs two such modules at once.
VERIFY_REQUIRES_FOREGROUND = True


class SupportJackSettingsGuiTests(unittest.TestCase):
    def setUp(self):
        confirm = patch("main.messagebox.askyesno", return_value=True)
        confirm.start()
        self.addCleanup(confirm.stop)
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.addCleanup(self.root.destroy)
        self.addCleanup(self.cancel_callbacks)
        self.callback_errors = []
        self.root.report_callback_exception = lambda *args: self.callback_errors.append(args)
        self.root.geometry("1100x780+20+20")
        self.app = SupportInputApp(self.root)
        self.app.project_data = project()
        self.app.project_dirty = False
        self.app.solver_memory = {"waler": [1]}
        self.app.support_candidate_cache = {"support": [1]}
        for table in ("walers", "struts", "braces"):
            self.app._refresh_tree(table)
        self.app.notebook.select(self.app.engineering_workspace)
        self.app.engineering_notebook.select(self.app.table_tabs["struts"])
        self.root.update()

    def tearDown(self):
        if hasattr(self, "root"):
            self.root.update()
            self.assertFalse(self.callback_errors)

    def cancel_callbacks(self):
        for identifier in self.root.tk.call("after", "info"):
            self.root.after_cancel(identifier)

    @staticmethod
    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from SupportJackSettingsGuiTests.descendants(child)

    def button(self, parent, text):
        return next(widget for widget in self.descendants(parent)
                    if isinstance(widget, ttk.Button) and widget.cget("text") == text)

    def open_dialog(self, index=0):
        self.app._load_strut_detail(index)
        self.app._open_strut_jack_settings(index)
        self.root.update()
        return next(widget for widget in self.root.winfo_children()
                    if isinstance(widget, tk.Toplevel) and widget.title().startswith("千斤頂設定"))

    def snapshot(self):
        return copy.deepcopy((self.app.project_data.__dict__, self.app._project_results.to_payload([]),
                              self.app.solver_memory, self.app.support_candidate_cache,
                              self.app.project_dirty, self.app.project_dirty_reason))

    def entries(self, dialog):
        return [widget for widget in self.descendants(dialog) if isinstance(widget, ttk.Entry)]

    def choose(self, dialog, number):
        next(widget for widget in self.descendants(dialog)
             if isinstance(widget, ttk.Radiobutton) and widget.cget("text") == f"{number} 支").invoke()
        self.root.update()

    @staticmethod
    def fill(entry, text):
        entry.delete(0, "end")
        entry.insert(0, text)

    def label_texts(self, dialog):
        return [str(widget.cget("text")) if not widget.cget("textvariable")
                else str(widget.getvar(widget.cget("textvariable")))
                for widget in self.descendants(dialog) if isinstance(widget, ttk.Label)]

    def test_summary_preserves_all_targets_and_multiplicity(self):
        for count, targets, expected in (
            (1, [2], "1 支 · 目標第 2 區"),
            (2, [2, 4], "2 支 · 目標第 2、4 區"),
            (2, [2, 2], "2 支 · 目標第 2、2 區"),
        ):
            with self.subTest(targets=targets):
                self.app.struts[0].update(JackCount=count, TargetJackRegions=targets)
                before = self.snapshot()
                self.app._load_strut_detail(0)
                self.root.update()
                self.assertEqual(self.app.strut_jack_summary_var.get(), expected)
                self.assertEqual(self.snapshot(), before)
        buttons = [widget for widget in self.descendants(self.app.table_tabs["struts"])
                   if isinstance(widget, ttk.Button) and widget.cget("text") == "設定…"]
        self.assertEqual(len(buttons), 1)
        self.assertNotIn("JackCount", self.app.strut_detail_widgets)
        self.assertNotIn("TargetJackRegions", self.app.strut_detail_widgets)
        self.assertIn("Zoning", self.app.strut_detail_widgets)

    def test_selection_loads_own_summary_and_clears_stale_values(self):
        self.app.struts[1].update(JackCount=2, TargetJackRegions=[1, 3])
        tree = self.app.treeviews["struts"]
        for index, expected in ((0, "1 支 · 目標第 2 區"), (1, "2 支 · 目標第 1、3 區")):
            tree.selection_set(f"struts_{index}")
            self.root.update()
            self.assertEqual(self.app.strut_jack_summary_var.get(), expected)
            self.assertFalse(self.app.strut_jack_settings_button.instate(["disabled"]))
        tree.selection_remove(tree.selection())
        self.root.update()
        self.assertEqual(self.app.strut_jack_summary_var.get(), "尚未選取支撐")
        self.assertTrue(self.app.strut_jack_settings_button.instate(["disabled"]))

    def test_summary_and_both_table_fields_open_same_settings(self):
        self.app._load_strut_detail(1)
        with patch.object(self.app, "_open_strut_jack_settings") as opened:
            self.app.strut_jack_settings_button.invoke()
            opened.assert_called_once_with(1)
        for field in ("JackCount", "TargetJackRegions"):
            with self.subTest(field=field), patch.object(self.app, "_open_strut_jack_settings") as opened:
                self.assertTrue(self.app._begin_cell_edit("struts", 0, field))
                opened.assert_called_once_with(0)

    def test_general_detail_still_commits_and_escape_restores(self):
        self.app._load_strut_detail(0)
        variable = self.app.strut_detail_vars["BeamPositions"]
        variable.set("4000")
        self.app._commit_strut_detail_field("BeamPositions")
        self.assertNotEqual(self.app.struts[0]["BeamPositions"], "4000")
        self.assertTrue(self.app._apply_engineering_draft())
        self.assertEqual(self.app.struts[0]["BeamPositions"], "4000")
        variable.set("9000")
        self.app._reload_strut_detail_field("BeamPositions")
        self.assertEqual(variable.get(), "4000")

    def test_narrow_detail_keeps_pending_summary_and_bottom_actions_reachable(self):
        self.root.geometry("1200x850")
        self.app._load_strut_detail(0)
        self.app._commit_strut_jack_settings(0, 2, [2, 4])
        self.root.update()
        button = self.app.strut_jack_settings_button
        host = button.master
        summary = next(w for w in host.winfo_children() if isinstance(w, ttk.Label))
        self.assertIn("尚未套用", self.app.strut_jack_summary_var.get())
        self.assertGreater(summary.winfo_height(), 0)
        self.assertGreaterEqual(summary.winfo_height(), summary.winfo_reqheight())
        self.assertLessEqual(summary.winfo_rootx() + summary.winfo_width(), button.winfo_rootx())
        self.assertLessEqual(button.winfo_rootx() + button.winfo_width(), host.winfo_rootx() + host.winfo_width())
        canvas = host
        while not isinstance(canvas, tk.Canvas):
            canvas = canvas.master
        scrollbar = next(w for w in canvas.master.winfo_children() if isinstance(w, ttk.Scrollbar))
        self.assertTrue(scrollbar.winfo_ismapped())
        self.assertGreater(scrollbar.winfo_width(), 0)
        canvas.yview_moveto(1)
        self.root.update()
        for widget in (*self.app._member_draft_buttons["struts"],
                       *(entry for entry, _side in self.app.required_joint_widgets)):
            self.assertTrue(widget.winfo_ismapped())
            self.assertGreaterEqual(widget.winfo_rooty(), canvas.winfo_rooty())
            self.assertLessEqual(widget.winfo_rooty() + widget.winfo_height(),
                                 canvas.winfo_rooty() + canvas.winfo_height())

    def test_dialog_loads_only_required_rows_without_empty_error_space(self):
        for count, targets in ((1, [2]), (2, [2, 4])):
            with self.subTest(count=count):
                self.app.struts[0].update(JackCount=count, TargetJackRegions=targets)
                dialog = self.open_dialog()
                entries = self.entries(dialog)
                self.assertEqual(dialog.title(), "千斤頂設定")
                self.assertIn("支撐 S1", self.label_texts(dialog))
                self.assertIn("可填寫相同區域，完成設定時依區域編號排序；整筆套用後才更新專案。", self.label_texts(dialog))
                self.assertEqual(entries[0].get(), "2")
                self.assertEqual(bool(entries[1].winfo_ismapped()), count == 2)
                self.assertEqual(entries[1].get(), "4" if count == 2 else "")
                if count == 2:
                    self.assertEqual(entries[0].winfo_width(), entries[1].winfo_width())
                empty_labels = [widget for widget in self.descendants(dialog)
                                if isinstance(widget, ttk.Label) and widget.cget("textvariable")
                                and not widget.getvar(widget.cget("textvariable"))]
                self.assertTrue(all(not widget.winfo_ismapped() for widget in empty_labels))
                self.button(dialog, "取消").invoke()

    def test_quantity_switch_keeps_draft_and_never_commits_on_focusout(self):
        dialog = self.open_dialog()
        first, second = self.entries(dialog)
        before = self.snapshot()
        single_height = dialog.winfo_height()
        self.choose(dialog, 2)
        self.assertEqual(second.get(), "")
        self.assertTrue(second.winfo_ismapped())
        self.assertGreater(dialog.winfo_height(), single_height)
        self.fill(second, "4")
        second.focus_force()
        second.event_generate("<FocusOut>")
        self.choose(dialog, 1)
        self.assertFalse(second.winfo_ismapped())
        self.assertEqual(dialog.winfo_height(), single_height)
        self.assertNotEqual(dialog.focus_get(), second)
        self.assertNotEqual(first.tk_focusNext(), second)
        self.choose(dialog, 2)
        self.assertEqual(second.get(), "4")
        self.assertEqual(self.snapshot(), before)

    def test_second_target_is_required_without_guessing(self):
        dialog = self.open_dialog()
        before = self.snapshot()
        self.choose(dialog, 2)
        self.button(dialog, "完成設定").invoke()
        self.root.update()
        self.assertIn("請填寫目標區域 2。", self.label_texts(dialog))
        self.assertEqual(self.entries(dialog)[1].get(), "")
        self.assertEqual(self.snapshot(), before)

    def test_single_apply_drops_hidden_value_and_reopen_has_empty_second_draft(self):
        self.app.struts[0].update(JackCount=2, TargetJackRegions=[2, 4])
        dialog = self.open_dialog()
        self.choose(dialog, 1)
        self.button(dialog, "完成設定").invoke()
        self.root.update()
        self.assertFalse(dialog.winfo_exists())
        self.assertEqual(self.app.struts[0]["TargetJackRegions"], [2, 4])
        self.assertTrue(self.app._apply_engineering_draft())
        self.assertEqual(self.app.struts[0]["TargetJackRegions"], [2])
        dialog = self.open_dialog()
        self.choose(dialog, 2)
        self.assertEqual(self.entries(dialog)[1].get(), "")

    def test_entry_enter_applies_once_and_keyboard_cancel_never_applies(self):
        dialog = self.open_dialog()
        first = self.entries(dialog)[0]
        self.fill(first, "1")
        first.focus_force()
        self.root.update()
        with patch.object(self.app, "_commit_strut_jack_settings", wraps=self.app._commit_strut_jack_settings) as commit:
            first.event_generate("<Return>")
            self.root.update()
        self.assertEqual(commit.call_count, 1)
        self.assertEqual(self.app.struts[0]["TargetJackRegions"], [2])
        self.assertTrue(self.app._apply_engineering_draft())
        self.assertEqual(self.app.struts[0]["TargetJackRegions"], [1])
        self.assertFalse(dialog.winfo_exists())
        for key in ("<Return>", "<space>"):
            dialog = self.open_dialog()
            self.fill(self.entries(dialog)[0], "3")
            before = self.snapshot()
            cancel = self.button(dialog, "取消")
            cancel.focus_force()
            self.root.update()
            cancel.event_generate(key)
            self.root.update()
            self.assertFalse(dialog.winfo_exists())
            self.assertEqual(self.snapshot(), before)

    def test_keyboard_can_choose_quantity_and_tab_only_visits_visible_controls(self):
        dialog = self.open_dialog()
        first, second = self.entries(dialog)
        self.assertEqual(dialog.focus_get(), first)
        radio = next(widget for widget in self.descendants(dialog)
                     if isinstance(widget, ttk.Radiobutton) and widget.cget("text") == "2 支")
        radio.focus_force()
        self.root.update()
        radio.event_generate("<space>")
        self.root.update()
        self.assertTrue(second.winfo_ismapped())
        radio.event_generate("<Left>")
        self.root.update()
        self.assertFalse(second.winfo_ismapped())
        dialog.focus_get().event_generate("<Right>")
        self.root.update()
        self.assertTrue(second.winfo_ismapped())
        first.focus_force()
        self.root.update()
        first.event_generate("<Tab>")
        self.root.update()
        self.assertEqual(dialog.focus_get(), second)
        self.choose(dialog, 1)
        first.focus_force()
        self.root.update()
        first.event_generate("<Tab>")
        self.root.update()
        self.assertNotEqual(dialog.focus_get(), second)

    def test_invalid_first_or_second_target_preserves_all_committed_state(self):
        self.app._project_results = results(self.app.project_data)
        dialog = self.open_dialog()
        first, second = self.entries(dialog)
        before = self.snapshot()
        for entry in (first, second):
            self.choose(dialog, 2 if entry is second else 1)
            for value in ("", "0", "-1", "1.5", "text"):
                with self.subTest(entry=str(entry), value=value):
                    self.fill(entry, value)
                    with patch.object(self.app, "_confirm_engineering_impact") as confirm:
                        self.button(dialog, "完成設定").invoke()
                        self.root.update()
                    confirm.assert_not_called()
                    self.assertTrue(dialog.winfo_exists())
                    self.assertEqual(entry.get(), value)
                    self.assertTrue(any("區域" in text and ("請填寫" in text or "正整數" in text)
                                        for text in self.label_texts(dialog)))
                    self.assertEqual(self.snapshot(), before)
            self.fill(first, "2")

    def test_changed_replaced_or_missing_row_rejects_stale_draft(self):
        for change in ("changed", "replaced", "removed"):
            with self.subTest(change=change):
                self.app._member_draft = None
                self.app.project_data = project()
                dialog = self.open_dialog()
                self.fill(self.entries(dialog)[0], "1")
                if change == "changed":
                    self.app.struts[0]["BeamPositions"] = "4000"
                elif change == "replaced":
                    self.app.struts[0] = copy.deepcopy(self.app.struts[1])
                else:
                    self.app.struts.clear()
                before = self.snapshot()
                self.button(dialog, "完成設定").invoke()
                self.root.update()
                self.assertIn("資料已變更，請取消後重新開啟設定。", self.label_texts(dialog))
                self.assertEqual(self.snapshot(), before)
                self.button(dialog, "取消").invoke()

    def test_cancel_escape_and_window_close_discard_only_draft(self):
        self.app._project_results = results(self.app.project_data)
        for action in ("button", "escape", "window"):
            with self.subTest(action=action):
                dialog = self.open_dialog()
                self.choose(dialog, 2)
                self.fill(self.entries(dialog)[1], "3")
                before = self.snapshot()
                with patch.object(self.app, "_commit_strut_jack_settings") as commit:
                    if action == "button":
                        self.button(dialog, "取消").invoke()
                    elif action == "escape":
                        dialog.focus_force()
                        self.root.update()
                        dialog.event_generate("<Escape>")
                    else:
                        dialog.tk.call(dialog.protocol("WM_DELETE_WINDOW"))
                    self.root.update()
                commit.assert_not_called()
                self.assertFalse(dialog.winfo_exists())
                self.assertEqual(self.snapshot(), before)

    def test_duplicate_and_reversed_targets_update_summary_and_table(self):
        for targets, expected in (([2, 2], [2, 2]), ([4, 2], [2, 4])):
            with self.subTest(targets=targets):
                dialog = self.open_dialog()
                self.choose(dialog, 2)
                for entry, value in zip(self.entries(dialog), targets):
                    self.fill(entry, str(value))
                self.button(dialog, "完成設定").invoke()
                self.root.update()
                self.assertFalse(dialog.winfo_exists())
                self.assertIn("尚未套用", self.app.strut_jack_summary_var.get())
                self.assertTrue(self.app._apply_engineering_draft())
                self.assertEqual(self.app.struts[0]["TargetJackRegions"], expected)
                self.assertEqual(self.app.struts[0]["JackCount"], 2)
                joined = "、".join(map(str, expected))
                self.assertEqual(self.app.strut_jack_summary_var.get(), f"2 支 · 目標第 {joined} 區")
                columns = self.app.treeviews["struts"]["columns"]
                values = self.app.treeviews["struts"].item("struts_0", "values")
                self.assertEqual(values[columns.index("TargetJackRegions")], str(expected))

    def test_canonical_noop_closes_without_confirmation_or_state_changes(self):
        self.app.struts[0].update(JackCount=2, TargetJackRegions=[2, 4])
        dialog = self.open_dialog()
        for entry, value in zip(self.entries(dialog), ("4", "2")):
            self.fill(entry, value)
        before = self.snapshot()
        with patch.object(self.app, "_confirm_engineering_impact") as confirm:
            self.button(dialog, "完成設定").invoke()
            self.root.update()
        confirm.assert_not_called()
        self.assertFalse(dialog.winfo_exists())
        self.assertEqual(self.snapshot(), before)

    def test_accept_count_change_keeps_all_history_without_confirmation(self):
        self.app._project_results = results(self.app.project_data)
        self.app._project_results.enable_history()
        records = self.app._project_results.plan_records
        selected = self.app._project_results.selected_plan_ids
        dialog = self.open_dialog()
        self.choose(dialog, 2)
        self.fill(self.entries(dialog)[1], "3")
        with patch("main.messagebox.askyesno", return_value=False) as confirm:
            self.button(dialog, "完成設定").invoke()
            self.root.update()
            confirm.assert_not_called()
            self.assertTrue(self.app._apply_engineering_draft())
        confirm.assert_not_called()
        self.assertFalse(dialog.winfo_exists())
        self.assertEqual(self.app._project_results.plan_records, records)
        self.assertEqual(self.app._project_results.selected_plan_ids, selected)
        self.assertTrue(all(v["state"] == "pending" for v in self.app._project_results.current_validation["plans"].values()))
        self.assertEqual(self.app.solver_memory, {})
        self.assertEqual(self.app.support_candidate_cache, {})
        self.assertTrue(self.app.project_dirty)
        self.assertEqual(self.app.strut_jack_summary_var.get(), "2 支 · 目標第 2、3 區")

    def test_cancel_parent_draft_then_noop_preserves_state(self):
        self.app._project_results = results(self.app.project_data)
        self.app._project_results.enable_history()
        dialog = self.open_dialog()
        self.choose(dialog, 2)
        self.fill(self.entries(dialog)[1], "3")
        before = self.snapshot()
        with patch("main.messagebox.askyesno", return_value=False) as confirm:
            self.button(dialog, "完成設定").invoke()
            self.root.update()
            self.assertFalse(dialog.winfo_exists())
            confirm.assert_not_called()
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(self.app._member_draft.values["TargetJackRegions"], [2, 3])
            self.assertIn("尚未套用", self.app.strut_jack_summary_var.get())
            self.app._cancel_engineering_draft()
            self.assertTrue(self.app._apply_engineering_draft())
            confirm.assert_not_called()
        self.assertEqual(self.snapshot(), before)

    def test_target_only_change_keeps_layouts_and_marks_all_validation_pending(self):
        self.app._project_results = results(self.app.project_data)
        self.app._project_results.enable_history()
        records = self.app._project_results.plan_records
        selected = self.app._project_results.selected_plan_ids
        dialog = self.open_dialog()
        self.fill(self.entries(dialog)[0], "1")
        with patch("main.messagebox.askyesno", return_value=False) as confirm:
            self.button(dialog, "完成設定").invoke()
            self.root.update()
            confirm.assert_not_called()
            self.assertTrue(self.app._apply_engineering_draft())
        confirm.assert_not_called()
        self.assertEqual(self.app._project_results.plan_records, records)
        self.assertEqual(self.app._project_results.selected_plan_ids, selected)
        current = self.app._project_results.current_validation
        self.assertEqual(current["combination"]["state"], "pending")
        self.assertTrue(all(v["state"] == "pending" for v in current["plans"].values()))

    def test_long_identity_and_errors_fit_at_supplemental_tk_font_scales(self):
        """Geometry checks supplement, but do not replace real Windows DPI QA."""
        self.app.struts[0]["StrutID"] = "S-" + "長支撐編號" * 12
        for pixels_per_point in (96 / 72, 144 / 72):
            with self.subTest(pixels_per_point=pixels_per_point):
                self.root.tk.call("tk", "scaling", pixels_per_point)
                dialog = self.open_dialog()
                self.choose(dialog, 2)
                first, second = self.entries(dialog)
                self.assertEqual(first.winfo_rootx(), second.winfo_rootx())
                self.assertEqual(first.winfo_width(), second.winfo_width())
                self.fill(second, "3")
                with patch.object(self.app, "_commit_strut_jack_settings",
                                  side_effect=ValueError("請重新確認此支撐的完整設定與目標區域。" * 6)):
                    self.button(dialog, "完成設定").invoke()
                    self.root.update()
                for widget in (first, second, self.button(dialog, "取消"), self.button(dialog, "完成設定")):
                    self.assertTrue(widget.winfo_ismapped())
                    self.assertGreaterEqual(widget.winfo_rootx(), dialog.winfo_rootx())
                    self.assertGreaterEqual(widget.winfo_rooty(), dialog.winfo_rooty())
                    self.assertLessEqual(widget.winfo_rootx() + widget.winfo_width(),
                                         dialog.winfo_rootx() + dialog.winfo_width())
                    self.assertLessEqual(widget.winfo_rooty() + widget.winfo_height(),
                                         dialog.winfo_rooty() + dialog.winfo_height())
                self.assertLessEqual(dialog.winfo_y() + dialog.winfo_height(), dialog.winfo_screenheight())
                self.button(dialog, "取消").invoke()


if __name__ == "__main__":
    unittest.main()
