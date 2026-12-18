import tkinter as tk
import copy
from dataclasses import replace
from tkinter import ttk
import unittest
from unittest.mock import Mock

from bracing_optimizer.domain.support_design import DesignZone, SupportDesignSettings, SupportForm
from bracing_optimizer.presentation.dialogs.support_design_settings_dialog import (
    DesignDialogContext, DesignDialogMember, SupportDesignSettingsDialog,
)


# Uses the real Windows keyboard focus: tools.verify never runs two such modules at once.
VERIFY_REQUIRES_FOREGROUND = True


class SupportDesignDialogTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args)
        self.settings = SupportDesignSettings((SupportForm("T01", "同名型式", "H400x350"), SupportForm("T02", "同名型式")),
            (DesignZone("Z01", "A區", "T01"), DesignZone("Z02", "B區", "T02")))
        self.context = DesignDialogContext(self.settings,
            (DesignDialogMember("S1", "S1", "Z01", source_width=350., shared_group="G1"),
             DesignDialogMember("S2", "S2", "Z02", source_width=349., shared_group="G1"),
             DesignDialogMember("S3", "S3"),
             DesignDialogMember("strut:X", "來源 X", "Z01", False, "來源失效待處理")),
            ("H400x350", "H400x400"), "目前工程")
        self.submit = Mock(return_value=True)
        self.editor = SupportDesignSettingsDialog(self.root, self.context, self.submit)
        self.editor.window.withdraw()
        self.root.update()

    def test_two_tabs_and_exactly_two_member_lists_keep_source_eligibility(self):
        editor = self.editor
        self.assertEqual([editor.notebook.tab(tab, "text") for tab in editor.notebook.tabs()], ["設計分區", "支撐型式"])
        self.assertEqual(set(editor.left_list.get_children()), {"S3"})
        self.assertEqual(set(editor.right_list.get_children()), {"S1", "strut:X"})
        self.assertEqual(len(editor.zone_form_combo.cget("values")), 3)
        self.assertEqual(self.errors, [])

    def test_batch_arrows_search_and_cancel_never_submit_or_lose_draft(self):
        editor = self.editor
        editor._load_zone("Z02")
        editor.right_list.selection_set("S2")
        editor.move_left_button.invoke()
        editor._load_zone("Z01")
        editor.left_list.selection_set(("S2", "S3"))
        editor.move_right_button.invoke()
        self.assertEqual(editor.assignments["S2"], "Z01")
        self.assertEqual(editor.assignments["S3"], "Z01")
        editor.search_var.set("S1")
        self.assertEqual(set(editor.right_list.get_children()), {"S1"})
        editor.search_var.set("")
        editor.right_list.selection_set("S2")
        editor.move_left_button.invoke()
        self.assertNotIn("S2", editor.assignments)
        self.assertEqual(editor.assignments["S1"], "Z01")
        self.assertEqual(self.context.members[1].zone_id, "Z02")
        editor.cancel_button.invoke()
        self.submit.assert_not_called()

    def test_only_selected_shared_lane_moves(self):
        editor = self.editor
        editor.right_list.selection_set("S1")
        editor.move_left_button.invoke()
        self.assertNotIn("S1", editor.assignments)
        self.assertEqual(editor.assignments["S2"], "Z02")
        before = dict(editor.assignments)
        editor.right_list.selection_remove(*editor.right_list.selection())
        editor.move_left_button.invoke()
        self.assertEqual(editor.assignments, before)

    def test_width_comparison_uses_draft_material_and_missing_source_is_explicit(self):
        editor = self.editor
        editor.right_list.selection_set("S1")
        editor._select_member(editor.right_list)
        self.assertIn("寬度相符", editor.width_var.get())
        editor.form_material.set("H400x400")
        editor.sync_fields()
        self.assertIn("差異 50 mm", editor.width_var.get())
        self.assertEqual(str(editor.width_label.cget("foreground")), "#9a6700")
        editor.left_list.selection_set("S3")
        editor.move_right_button.invoke()
        editor.right_list.selection_set("S3")
        editor._select_member(editor.right_list)
        self.assertIn("無法比較", editor.width_var.get())

    def test_invalid_duplicate_zone_does_not_open_another_window_or_submit(self):
        editor = self.editor
        editor.zone_name.set(" b區 ")
        editor.apply_button.invoke()
        self.assertIn("重複", editor.error_var.get())
        self.assertTrue(editor.window.winfo_exists())
        self.submit.assert_not_called()
        self.assertEqual(len([child for child in self.root.winfo_children() if isinstance(child, tk.Toplevel)]), 1)

    def test_used_zone_and_form_deletion_are_blocked_until_references_removed(self):
        editor = self.editor
        editor.delete_zone()
        self.assertIn("Z01", editor.zones)
        editor.delete_form()
        self.assertIn("T01", editor.forms)
        editor.right_list.selection_set(("S1", "strut:X"))
        editor.move_left()
        editor.delete_zone()
        self.assertNotIn("Z01", editor.zones)
        editor.delete_form()
        self.assertNotIn("T01", editor.forms)
        editor.add_form()
        self.assertNotEqual(editor.current_form, "T01")

    def test_confirm_sends_both_pages_and_explicit_cleared_membership(self):
        editor = self.editor
        editor.form_id.set("ST-A")
        editor.form_material.set("")
        editor.right_list.selection_set("S1")
        editor.move_left()
        editor.apply_button.invoke()
        settings, assignments = self.submit.call_args.args
        self.assertEqual(settings.forms[0].id, "ST-A")
        self.assertEqual(settings.forms[0].name, "同名型式")
        self.assertEqual(settings.zones[0].form_id, "ST-A")
        self.assertEqual(settings.forms[0].material_spec, "")
        self.assertIsNone(assignments["S1"])
        self.assertEqual(assignments["strut:X"], "Z01")
        self.assertFalse(editor.window.winfo_exists())
        self.assertEqual(self.settings.forms[0].material_spec, "H400x350")

    def test_cancelled_result_confirmation_keeps_editable_draft(self):
        self.submit.return_value = False
        self.editor.zone_name.set("新區")
        self.editor.apply_button.invoke()
        self.assertTrue(self.editor.window.winfo_exists())
        self.assertIn("尚未套用", self.editor.error_var.get())
        self.assertEqual(self.editor.zone_name.get(), "新區")

    def test_no_op_can_close_with_false_changed_outcome(self):
        self.submit.return_value = False
        self.editor.apply_button.invoke()
        self.assertFalse(self.editor.window.winfo_exists())
        self.assertEqual(self.errors, [])

    def test_custom_form_id_updates_every_reference_and_removes_name_displays(self):
        editor = self.editor
        editor.zones["Z03"] = {"id": "Z03", "name": "C區", "form_id": "T01"}
        editor.form_id.set(" 型式-A ")
        self.assertTrue(editor.sync_fields())
        self.root.update()
        self.assertEqual(editor.current_form, "型式-A")
        self.assertEqual(editor.form_list.selection(), ("型式-A",))
        self.assertEqual([editor.zones[key]["form_id"] for key in ("Z01", "Z03")], ["型式-A", "型式-A"])
        self.assertNotIn("name", editor.form_list.cget("columns"))
        self.assertNotIn("同名型式", str(editor.zone_form_combo.cget("values")))
        editor.right_list.selection_set("S1")
        editor._select_member(editor.right_list)
        self.assertIn("型式-A", editor.width_var.get())
        self.assertNotIn("同名型式", editor.width_var.get())
        self.assertEqual(self.errors, [])

    def test_invalid_id_keeps_input_and_blocks_switch_add_delete_and_submit(self):
        editor = self.editor
        editor.notebook.select(editor.form_page)
        self.root.update()
        before = copy.deepcopy((editor.forms, editor.zones, editor.assignments))
        for invalid in (" T02 ", " "):
            with self.subTest(invalid=invalid):
                editor.form_id.set(invalid)
                editor.form_id_entry.event_generate("<FocusOut>")
                editor.form_list.selection_set("T02")
                self.root.update()
                editor.notebook.select(editor.zone_page)
                self.root.update()
                editor.add_form()
                editor.delete_form()
                editor.apply_button.invoke()
                self.assertEqual(editor.form_id.get(), invalid)
                self.assertEqual(editor.current_form, "T01")
                self.assertEqual(editor.notebook.select(), str(editor.form_page))
                self.assertEqual((editor.forms, editor.zones, editor.assignments), before)
                self.submit.assert_not_called()
                self.assertTrue(editor.error_var.get())
        editor.form_id.set("ST-A")
        self.assertTrue(editor.sync_fields())
        editor.notebook.select(editor.zone_page)
        self.root.update()
        self.assertEqual(editor.notebook.select(), str(editor.zone_page))
        editor.cancel_button.invoke()
        self.assertEqual(self.errors, [])

    def test_new_form_uses_editable_suggestion_and_blank_material_without_name(self):
        editor = self.editor
        editor.add_form()
        suggestion = editor.current_form
        self.assertEqual(editor.forms[suggestion]["name"], suggestion)
        editor.form_id.set("ST-new")
        self.assertTrue(editor.sync_fields())
        self.assertEqual(editor.forms["ST-new"]["material_spec"], "")
        self.assertEqual(editor.forms["ST-new"]["name"], suggestion)
        self.assertFalse(hasattr(editor, "form_name_entry"))

    def test_form_id_changed_back_to_original_closes_as_no_op(self):
        editor = self.editor
        self.submit.return_value = False
        for identifier in ("ST-A", "T01"):
            editor.form_id.set(identifier)
            self.assertTrue(editor.sync_fields())
        editor.apply_button.invoke()
        settings, assignments = self.submit.call_args.args
        self.assertEqual(settings, self.settings)
        self.assertEqual(assignments, {member.key: member.zone_id for member in self.context.members})
        self.assertFalse(editor.window.winfo_exists())

    def show_lists(self):
        self.root.deiconify()
        self.editor.window.deiconify()
        self.editor.notebook.select(self.editor.zone_page)
        self.root.update()

    def assert_continuation(self, source, destination, key):
        self.root.update()
        self.assertEqual(source.selection(), (key,) if key else ())
        self.assertEqual(source.focus(), key or "")
        self.assertEqual(self.root.focus_get(), source)
        self.assertEqual(destination.selection(), ())
        self.assertEqual(self.editor._selected_member, key)
        if key:
            self.assertTrue(source.bbox(key))
            self.assertIn(self.editor.members[key].label, self.editor.width_var.get())
        else:
            self.assertEqual(self.editor.width_var.get(), "")
            self.assertEqual(str(self.editor.width_label.cget("foreground")), "#37474f")
        self.assertEqual(self.errors, [])

    def test_move_right_selects_next_left_row_and_returns_keyboard_focus(self):
        editor = self.editor
        self.show_lists()
        editor.right_list.selection_set("S1")
        editor.move_left()
        editor.left_list.selection_set("S1")
        editor.right_list.selection_set("strut:X")
        editor.move_right_button.focus_set()
        editor.move_right_button.invoke()
        self.assert_continuation(editor.left_list, editor.right_list, "S3")
        self.assertEqual(editor.assignments["S1"], "Z01")
        self.assertEqual(editor.assignments["S2"], "Z02")

    def test_move_left_selects_next_right_row_without_moving_partner(self):
        editor = self.editor
        self.show_lists()
        editor.right_list.selection_set("S1")
        editor.move_left_button.invoke()
        self.assert_continuation(editor.right_list, editor.left_list, "strut:X")
        self.assertNotIn("S1", editor.assignments)
        self.assertEqual(editor.assignments["S2"], "Z02")

    def test_noncontiguous_multiselect_tail_and_empty_use_visible_source_order(self):
        editor = self.editor
        self.show_lists()
        editor.members.update({key: DesignDialogMember(key, key) for key in ("S4", "S5")})
        editor._refresh_members()
        editor.left_list.selection_set(("S4", "S3"))
        editor.move_right()
        self.assert_continuation(editor.left_list, editor.right_list, "S5")
        editor.left_list.selection_set("S5")
        editor.move_right()
        self.assert_continuation(editor.left_list, editor.right_list, None)
        self.assertEqual({editor.assignments[key] for key in ("S3", "S4", "S5")}, {"Z01"})
        self.assertEqual(editor.assignments["S2"], "Z02")

    def test_search_continues_only_among_visible_rows_without_resetting_filter(self):
        editor = self.editor
        self.show_lists()
        editor.members["S2"] = replace(editor.members["S2"], shared_group="filter-match")
        editor.members["S4"] = DesignDialogMember("S4", "S4", shared_group="filter-match")
        editor.search_var.set("filter-match")
        self.assertNotIn("S2", editor.left_list.get_children())
        editor.left_list.selection_set("S4")
        editor.move_right()
        self.assert_continuation(editor.left_list, editor.right_list, None)
        self.assertEqual(editor.search_var.get(), "filter-match")
        editor.search_var.set("")
        self.root.update()
        self.assertNotIn("S3", editor.assignments)
        self.assertEqual(editor.assignments["S2"], "Z02")
        self.assertEqual(editor.assignments["S4"], "Z01")

    def test_continuation_scrolls_into_view_after_moving_far_down_list(self):
        editor = self.editor
        self.show_lists()
        editor.members.update({f"S{number}": DesignDialogMember(f"S{number}", f"S{number}") for number in range(4, 85)})
        editor._refresh_members()
        editor.left_list.selection_set("S60")
        editor.left_list.see("S60")
        self.root.update()
        editor.move_right()
        self.assert_continuation(editor.left_list, editor.right_list, "S61")

    def test_missing_selection_zone_and_invalid_fields_do_not_move_or_autoselect(self):
        editor = self.editor
        self.show_lists()
        before = copy.deepcopy(editor.assignments)
        editor.move_right()
        self.assertEqual(editor.left_list.selection(), ())
        editor.left_list.selection_set("S3")
        editor.form_id.set("T02")
        editor.move_right()
        self.assertEqual(editor.assignments, before)
        self.assertEqual(editor.left_list.selection(), ("S3",))
        editor.form_id.set("T01")
        editor.current_zone = None
        editor.move_right()
        self.assertEqual(editor.assignments, before)
        self.assertEqual(editor.left_list.selection(), ("S3",))


if __name__ == "__main__":
    unittest.main()
