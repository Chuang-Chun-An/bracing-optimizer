"""Real Tk acceptance for one-member drafts and explicit application."""

import copy
import tkinter as tk
import unittest
from tkinter import ttk
from unittest.mock import Mock, patch

from main import SupportInputApp
from tests.test_engineering_input_change_impact import project
from tests.test_engineering_result_changes import results


# Uses the real Windows keyboard focus: tools.verify never runs two such modules at once.
VERIFY_REQUIRES_FOREGROUND = True


class EngineeringMemberDraftGuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.addCleanup(self.cancel_callbacks)
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args)
        self.root.geometry("1200x850+20+20")
        self.app = SupportInputApp(self.root)
        self.app.project_data = project()
        self.app._project_results = results(self.app.project_data)
        self.app._project_results.enable_history()
        self.app.project_dirty = False
        self.app.project_dirty_reason = ""
        self.app.solver_memory = {"waler": 1}
        self.app.support_candidate_cache = {"support": 2}
        self.action = Mock(return_value="stay")
        self.app._ask_member_draft_action = self.action
        self.app._confirm_engineering_impact = Mock(return_value=True)
        for name in ("walers", "struts", "braces"):
            self.app._refresh_tree(name)
        self.app.notebook.select(self.app.engineering_workspace)
        self.app.engineering_notebook.select(self.app.table_tabs["struts"])
        self.root.update()
        self.select("struts", 0)

    def cancel_callbacks(self):
        for identifier in self.root.tk.call("after", "info"):
            self.root.after_cancel(identifier)

    def tearDown(self):
        if hasattr(self, "app"):
            self.root.update()
            self.assertFalse(self.errors)

    def select(self, table, index):
        tree = self.app.treeviews[table]
        tree.selection_set(f"{table}_{index}")
        if table == "struts":
            self.app._load_strut_detail(index)
        else:
            self.app._load_geometry_detail(table, index)
        self.root.update()

    def snapshot(self):
        a = self.app
        return copy.deepcopy((a.project_data.__dict__, a._project_results.to_payload([]),
                              a.solver_memory, a.support_candidate_cache, a.project_dirty,
                              a.project_dirty_reason, a._ensure_solver_operation_registry().has_current_snapshots()))

    @staticmethod
    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from EngineeringMemberDraftGuiTests.descendants(child)

    def button(self, parent, text):
        return next(w for w in self.descendants(parent) if isinstance(w, ttk.Button) and w.cget("text") == text)

    def open_jack(self):
        self.app._open_strut_jack_settings(0)
        self.root.update()
        return self.app._member_jack_dialog

    def test_detail_inputs_focus_and_selection_only_change_draft(self):
        a = self.app
        before = self.snapshot()
        a.strut_detail_vars["FromWaler"].set("W2")
        a.strut_detail_widgets["FromWaler"].event_generate("<<ComboboxSelected>>")
        a.strut_detail_vars["StartY"].set("abc")
        for event in ("<Return>", "<FocusOut>", "<Tab>"):
            a.strut_detail_widgets["StartY"].event_generate(event)
        self.root.update()
        self.assertEqual(self.snapshot(), before)
        self.assertIn("未套用", a.treeviews["struts"].set("struts_0", "No"))
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(a.strut_detail_vars["StartY"].get(), "abc")
        a._confirm_engineering_impact.assert_not_called()

    def test_waler_and_brace_detail_use_same_explicit_draft_contract(self):
        a = self.app
        a.project_data.replace_table("braces", [dict(BraceID="B1", FromWaler="W1", ToWaler="W2",
                                                   StartX=1000, StartY=0, EndX=2000, EndY=10000)])
        a.project_data.member_elevations["braces"]["B1"] = 0
        a._refresh_tree("braces")
        for table in ("walers", "braces"):
            with self.subTest(table=table):
                a.engineering_notebook.select(a.table_tabs[table])
                self.root.update()
                self.select(table, 0)
                old = a.project_data.rows(table)[0]["EndX"]
                variable = a.geometry_detail_vars[table]["EndX"]
                widget = a.geometry_detail_widgets[table]["EndX"]
                variable.set(str(old + 500))
                widget.event_generate("<Return>")
                widget.event_generate("<FocusOut>")
                self.assertEqual(a.project_data.rows(table)[0]["EndX"], old)
                self.assertTrue(a._member_draft_buttons[table][0].winfo_ismapped())
                a._member_draft_buttons[table][0].invoke()
                self.assertEqual(a.project_data.rows(table)[0]["EndX"], old + 500)
                variable.set("invalid")
                a._member_draft_buttons[table][1].invoke()
                self.assertEqual(variable.get(), str(old + 500))
                self.assertFalse(a._member_draft_modified())

    def test_complete_direction_coordinates_elevation_and_joint_apply_once(self):
        a = self.app
        records = a._project_results.plan_records
        selected = a._project_results.selected_plan_ids
        for field, value in {"FromWaler": "W2", "ToWaler": "W1", "StartY": "10000", "EndY": "0"}.items():
            a.strut_detail_vars[field].set(value)
        a.member_elevation_vars["struts"].set("-3.500")
        a.required_joint_vars[0][0].set("4500")
        a.required_joint_vars[0][1].set("以內")
        self.assertTrue(a._apply_engineering_draft())
        self.root.update()
        self.assertEqual((a.struts[0]["FromWaler"], a.struts[0]["ToWaler"], a.struts[0]["EndY"]), ("W2", "W1", 0))
        self.assertEqual(a.project_data.member_elevations["struts"]["S1"], -3500)
        self.assertEqual(a.struts[0]["RequiredJoints"][0], {"position": 4500, "jack_side": "inside"})
        a._confirm_engineering_impact.assert_not_called()
        self.assertEqual(a._project_results.plan_records, records)
        self.assertEqual(a._project_results.selected_plan_ids, selected)
        self.assertTrue(all(v["state"] == "pending" for v in a._project_results.current_validation["plans"].values()))
        self.assertNotIn("未套用", a.treeviews["struts"].set("struts_0", "No"))
        self.assertFalse(a._member_draft_modified())

    def test_new_length_checks_new_joint_and_original_is_untouched_on_error(self):
        a = self.app
        a.strut_detail_vars["EndY"].set("8000")
        a.required_joint_vars[0][0].set("9000")
        before = self.snapshot()
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(self.snapshot(), before)
        a.required_joint_vars[0][0].set("7000")
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(a.struts[0]["EndY"], 8000)
        self.assertEqual(a.struts[0]["RequiredJoints"][0]["position"], 7000)
        self.assertFalse(any(isinstance(w, ttk.Button) and w.cget("text") == "套用斷點" for w in self.descendants(self.root)))

    def test_jack_completion_only_updates_parent_and_can_be_reopened(self):
        a = self.app
        a.strut_detail_vars["EndY"].set("9000")
        before = self.snapshot()
        dialog = self.open_jack()
        next(w for w in self.descendants(dialog) if isinstance(w, ttk.Radiobutton) and w.cget("text") == "2 支").invoke()
        entries = [w for w in self.descendants(dialog) if isinstance(w, ttk.Entry)]
        entries[1].insert(0, "4")
        self.button(dialog, "完成設定").invoke()
        self.root.update()
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(a._member_draft.values["TargetJackRegions"], [2, 4])
        self.assertIn("尚未套用", a.strut_jack_summary_var.get())
        dialog = self.open_jack()
        entries = [w for w in self.descendants(dialog) if isinstance(w, ttk.Entry)]
        self.assertEqual(entries[1].get(), "4")
        entries[1].delete(0, "end")
        entries[1].insert(0, "3")
        self.button(dialog, "取消").invoke()
        self.assertEqual(a._member_draft.values["TargetJackRegions"], [2, 4])
        self.assertEqual(a.strut_detail_vars["EndY"].get(), "9000")
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual((a.struts[0]["JackCount"], a.struts[0]["TargetJackRegions"]), (2, [2, 4]))

    def test_cancel_and_noop_preserve_state_without_clear_confirmation(self):
        a = self.app
        before = self.snapshot()
        a.strut_detail_vars["StartX"].set("1000.0")
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(self.snapshot(), before)
        a.strut_detail_vars["ColumnPositions"].set("4000,7000")
        a._confirm_engineering_impact.return_value = False
        self.assertEqual(a.strut_detail_vars["ColumnPositions"].get(), "4000,7000")
        a._cancel_engineering_draft()
        self.assertEqual(a.strut_detail_vars["ColumnPositions"].get(), "3000,7000")
        self.assertEqual(self.snapshot(), before)
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(self.snapshot(), before)
        a._confirm_engineering_impact.assert_not_called()

    def test_inline_stays_in_parent_and_marks_own_row(self):
        a = self.app
        self.assertTrue(a._begin_cell_edit("struts", 0, "Zoning"))
        editor = a.editing_entry
        editor.delete(0, "end")
        editor.insert(0, "Z2")
        a._finish_edit(*a.editing_context)
        self.root.update()
        self.assertEqual(a.struts[0]["Zoning"], "Z1")
        self.assertEqual(a.strut_detail_vars["Zoning"].get(), "Z2")
        tree = a.treeviews["struts"]
        self.assertIn("未套用", tree.set("struts_0", "No"))
        self.assertNotIn("未套用", tree.set("struts_1", "No"))
        a._cancel_engineering_draft()
        self.assertNotIn("未套用", tree.set("struts_0", "No"))

    def test_joint_escape_discards_whole_draft_and_inline_navigation_keeps_raw(self):
        a = self.app
        a.strut_detail_vars["EndY"].set("12000")
        a.required_joint_vars[0][0].set("4000")
        widget = a.required_joint_widgets[0][0]
        widget.focus_force()
        self.root.update()
        widget.event_generate("<Escape>")
        self.root.update()
        self.assertEqual(a.strut_detail_vars["EndY"].get(), "10000")
        self.assertFalse(a._member_draft_modified())
        self.assertTrue(a._begin_cell_edit("struts", 0, "Zoning"))
        a.editing_entry.delete(0, "end")
        a.editing_entry.insert(0, "Z2")
        self.assertFalse(a._prepare_member_detail_load("struts", 1))
        self.assertEqual(a._member_draft.values["Zoning"], "Z2")
        self.assertEqual(a.struts[0]["Zoning"], "Z1")
        self.assertIsNone(a.editing_entry)

    def test_selection_and_tab_stay_restore_current_member(self):
        a = self.app
        a.strut_detail_vars["StartX"].set("1200")
        a.treeviews["struts"].selection_set("struts_1")
        self.root.update()
        self.assertEqual(a.treeviews["struts"].selection(), ("struts_0",))
        self.assertEqual(a.strut_detail_vars["StartX"].get(), "1200")
        a.engineering_notebook.select(a.table_tabs["walers"])
        self.root.update()
        self.assertEqual(a.engineering_notebook.select(), str(a.table_tabs["struts"]))
        self.assertEqual(a.struts[0]["StartX"], 1000)

    def test_stale_row_and_elevation_cannot_be_overwritten(self):
        a = self.app
        a.strut_detail_vars["EndY"].set("12000")
        a.struts[0]["EndY"] = 11000
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(a.struts[0]["EndY"], 11000)
        a._cancel_engineering_draft()
        self.assertEqual(a.strut_detail_vars["EndY"].get(), "11000")
        a.strut_detail_vars["EndY"].set("12000")
        a.project_data.member_elevations["struts"]["S1"] = 700
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(a.project_data.member_elevations["struts"]["S1"], 700)

    def test_cancel_after_external_identity_change_or_removal_loads_current_state(self):
        a = self.app
        a.strut_detail_vars["EndY"].set("12000")
        a.struts[0].update(StrutID="CAD-S1", EndY=11000)
        a._cancel_engineering_draft()
        self.assertEqual(a.strut_detail_vars["StrutID"].get(), "CAD-S1")
        self.assertEqual(a.strut_detail_vars["EndY"].get(), "11000")
        a.strut_detail_vars["EndY"].set("12000")
        a.struts.clear()
        a._cancel_engineering_draft()
        self.assertIsNone(a._member_draft)
        self.assertIsNone(a.selected_strut_index)
        self.assertTrue(a._member_draft_buttons["struts"][0].instate(["disabled"]))
        self.assertEqual(a.strut_detail_vars["EndY"].get(), "")

    def test_two_lane_detach_and_jack_changes_allow_sequential_application(self):
        a = self.app
        for case in ("detach", "jack"):
            with self.subTest(case=case):
                a._member_draft = None
                a.project_data = project()
                for row in a.struts[:2]:
                    row.update(SharedLayoutGroup="G1", ColumnPositions="2000,4000,6000")
                a._project_results = results(a.project_data)
                a._refresh_tree("struts")
                for index in (0, 1):
                    self.select("struts", index)
                    if case == "detach":
                        a.strut_detail_vars["SharedLayoutGroup"].set("")
                    else:
                        a._commit_strut_jack_settings(index, 2, [2, 4])
                    self.assertTrue(a._apply_engineering_draft())
                    from bracing_optimizer.application.project_validation import ProjectDataValidator
                    from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, SolverInputBuildError
                    self.assertEqual(ProjectDataValidator().validate(a.project_data).valid, index == 1)
                    if index == 0:
                        self.assertEqual((a.struts[1]["JackCount"], a.struts[1]["SharedLayoutGroup"]), (1, "G1"))
                        with self.assertRaises(SolverInputBuildError):
                            SupportInputBuilder().build_zone(a.project_data, "Z1")
                    else:
                        SupportInputBuilder().build_zone(a.project_data, "Z1")

    def test_guard_keyboard_enter_applies_and_escape_stays(self):
        a = self.app
        original = SupportInputApp._ask_member_draft_action
        def timeout():
            self.errors.append("draft keyboard dialog did not close")
            for window in self.root.winfo_children():
                if isinstance(window, tk.Toplevel):
                    window.destroy()
        def guarded_call(operation):
            timer = self.root.after(3000, timeout)
            try:
                return operation()
            finally:
                self.root.after_cancel(timer)
        for key, expected in (("<Return>", "apply"), ("<Escape>", "stay")):
            def press(event=key):
                dialog = next((w for w in self.root.winfo_children()
                               if isinstance(w, tk.Toplevel) and w.title() == "尚未套用工程修改"), None)
                focused = dialog.focus_get() if dialog is not None else None
                # Native focus may still belong to the canvas at 100 ms.
                # Send the key only once the intended modal owns focus; the
                # original timeout still fails if that never happens.
                if focused is None or focused.winfo_toplevel() != dialog:
                    self.root.after(20, press, event)
                    return
                focused.event_generate(event)
            self.root.after(100, press)
            self.assertEqual(guarded_call(lambda: original(a)), expected)
            self.root.update()
        a._ask_member_draft_action = lambda: original(a)
        for raw, confirm, expected in (("invalid", True, False), ("12000", False, True), ("12000", True, True)):
            with self.subTest(raw=raw, confirm=confirm):
                a.strut_detail_vars["EndY"].set(raw)
                a._confirm_engineering_impact.return_value = confirm
                self.root.update()

                self.root.after(100, lambda: press("<Return>"))
                self.assertEqual(guarded_call(a._complete_active_edit_before_save), expected)
                self.assertEqual(a.struts[0]["EndY"], 12000 if expected else 10000)
                self.root.update()

        a._confirm_engineering_impact.assert_not_called()

    def test_guard_decisions_and_invalid_draft_do_not_use_old_values(self):
        a = self.app
        a.strut_detail_vars["StartX"].set("abc")
        self.action.return_value = "apply"
        a.save_project_case = Mock()
        self.assertFalse(a._complete_active_edit_before_save())
        a.save_project_case.assert_not_called()
        self.assertEqual(a.strut_detail_vars["StartX"].get(), "abc")
        self.action.return_value = "discard"
        self.assertTrue(a._complete_active_edit_before_save())
        self.assertEqual(a.strut_detail_vars["StartX"].get(), "1000")
        self.assertFalse(a._member_draft_modified())


if __name__ == "__main__":
    unittest.main()
