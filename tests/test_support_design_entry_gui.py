import copy
import tkinter as tk
import tempfile
from pathlib import Path
import unittest
from dataclasses import replace
from tkinter import ttk
from unittest.mock import Mock, patch

from main import SupportInputApp
from bracing_optimizer.application.project_checks import check_project
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_solver_readiness import CalculationOperation
from bracing_optimizer.domain.support_design import SupportDesignSettings, SupportForm, DesignZone
from dxf_import.dialog import DXFImportDialog, DXFImportDialogOutcome
from dxf_import.source_exclusion import source_file_fingerprint
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
from dxf_import.design_zones import ReviewDesignState
from tests import test_support_design_result_changes as material_fixtures
from tests.test_dxf_review_design_zones import workflow
from tests.test_support_design_integration import formal_result, design
from tests.test_dxf_review_workflow import create_dxf


def _project_tmp_dir() -> Path:
    """Return the git-ignored project tmp folder, creating it for clean checkouts."""
    path = Path(__file__).resolve().parents[1] / "tmp"
    path.mkdir(exist_ok=True)
    return path


class SupportDesignEntryGuiTests(unittest.TestCase):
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
        material_fixtures.SupportDesignMaterialChangesTests.setUp(self)
        self.app.project_data, self.app._project_results = self.data, self.results
        self.prepare_current_editor_fixture()
        self.app._project_results.enable_history()
        self.app._member_draft = None
        self.app._confirm_engineering_impact = Mock(return_value=True)
        self.app._ask_member_draft_action = Mock(return_value="stay")
        self.app.dxf_last_import_debug = {"historical_review": "unchanged"}
        self.refresh()

    def refresh(self):
        for table in ("walers", "struts", "braces"):
            self.app._refresh_tree(table)
        self.app.notebook.select(self.app.engineering_workspace)
        self.app.engineering_notebook.select(self.app.table_tabs["struts"])
        self.root.update()
        self.app._select_input_row("struts", 0)
        self.root.update()

    def cancel_callbacks(self):
        for identifier in self.root.tk.call("after", "info"):
            self.root.after_cancel(identifier)

    def tearDown(self):
        if hasattr(self, "app"):
            self.root.update()
            self.assertEqual(self.errors, [])

    def prepare_current_editor_fixture(self):
        if not self.app.project_data.uses_member_design:
            # These tests exercise the current editor; legacy conversion itself
            # has its own cancel/difference/atomic owner tests.
            from bracing_optimizer.application.design_conversion import build_project_conversion, conversion_report
            from bracing_optimizer.domain.member_design import MemberForm, MemberAssignment, ZoneForms
            from bracing_optimizer.application.support_design_editing import SupportDesignEditing, SupportDesignEditRequest
            data, results = self.app.project_data, self.app._project_results
            draft = build_project_conversion(data, results)
            settings = replace(draft.settings, forms=(*draft.settings.forms, MemberForm('WT', 'waler')),
                zones=tuple(replace(zone, form_ids=replace(zone.form_ids, waler='WT')) for zone in draft.settings.zones),
                assignments=(*draft.settings.assignments, *(MemberAssignment('waler', row['WalerID'], 'Z1') for row in data.walers)))
            report = conversion_report(draft.members, settings)
            prepared = SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(draft.baseline, settings,
                conversion=draft, acknowledged_differences=report.differences))
            self.app.project_data, self.app._project_results = prepared.project_data, prepared.project_results
            self.app._member_draft = None

    def open_main(self):
        self.app.context_toolbar_buttons["support_design"].invoke()
        self.root.update()
        return self.app._support_design_dialog

    def test_toolbar_order_readonly_fields_and_no_dxf_width(self):
        app = self.app
        buttons = list(app.context_toolbar.pack_slaves())
        self.assertLess(buttons.index(app.context_toolbar_buttons["support_design"]),
                        buttons.index(app.context_toolbar_buttons["single_support_solver"]))
        self.assertEqual(str(app.strut_detail_widgets["Zoning"].cget("state")), "readonly")
        self.assertEqual(str(app.strut_detail_widgets["material_spec"].cget("state")), "disabled")
        self.assertIn("T1", app.strut_design_form_var.get())
        self.assertFalse(app._begin_cell_edit("struts", 0, "material_spec"))
        editor = self.open_main()
        editor.right_list.selection_set("strut:S1")
        editor._select_member(editor.right_list)
        self.assertIn("無法比較", editor.width_var.get())
        editor.cancel_button.invoke()

    def test_main_material_cancel_then_apply_keeps_every_version_without_confirmation(self):
        app = self.app
        before = copy.deepcopy((app.project_data.__dict__, app._project_results.to_payload([])))
        review = copy.deepcopy(app.dxf_last_import_debug)
        records = app._project_results.plan_records
        selected = app._project_results.selected_plan_ids
        editor = self.open_main()
        app._confirm_engineering_impact.return_value = False
        editor.form_material.set("乙")
        editor.cancel_button.invoke()
        self.assertEqual((app.project_data.__dict__, app._project_results.to_payload([])), before)
        editor = self.open_main()
        editor.form_material.set("乙")
        editor.apply_button.invoke()
        self.root.update()
        self.assertTrue(all(plan.material_spec == "乙" for item in app.result_items.values() for plan in item["result"].plans))
        self.assertEqual(app.dxf_last_import_debug, review)
        self.assertEqual(app._project_results.last_calculated_time, "original-time")
        app._confirm_engineering_impact.assert_not_called()
        self.assertEqual(app._project_results.plan_records, records)
        self.assertEqual(app._project_results.selected_plan_ids, selected)
        self.assertTrue(all(v["state"] == "pending" for v in app._project_results.current_validation["plans"].values()))

    def test_main_creates_zone_and_moves_only_selected_member_without_losing_versions(self):
        editor = self.open_main()
        # The left list now shows only unzoned members, so S1 must first
        # leave its current zone Z1 before it can join the new zone.
        editor.right_list.selection_set("strut:S1")
        editor.move_left_button.invoke()
        editor.add_zone()
        editor.zone_name.set("B區")
        editor.zone_form_combos['strut'].current(1)
        editor.left_list.selection_set("strut:S1")
        editor.move_right_button.invoke()
        editor.apply_button.invoke()
        self.root.update()
        self.assertEqual(self.app.struts[0]["Zoning"], "B區")
        self.assertEqual(self.app.struts[1]["Zoning"], "Z1")
        self.assertEqual(sum(len(item["result"].plans) for item in self.app.result_items.values()), 6)

    def test_manual_empty_v2_can_create_catalog_assign_and_prepare_calculation(self):
        app = self.app
        from bracing_optimizer.domain.member_design import MemberDesignSettings
        from bracing_optimizer.application.member_design_projection import apply_design_projection
        apply_design_projection(app.project_data, MemberDesignSettings())
        app._project_results = ProjectResultModel()
        app._member_draft = None
        app.dxf_last_import_debug = None
        self.refresh()
        editor = self.open_main()
        editor.add_form()
        editor.form_id.set("手動型式")
        editor.add_zone()
        editor.zone_name.set("手動區")
        editor.zone_elevation.set('0')
        editor.zone_form_combos['strut'].current(1)
        editor.left_list.selection_set(editor.left_list.get_children())
        editor.move_right_button.invoke()
        editor.form_role_var.set('圍令')
        editor._select_form_role()
        editor.add_form()
        editor.zone_form_combos['waler'].current(1)
        editor.member_role_var.set('圍令')
        editor._select_member_role()
        editor.left_list.selection_set(editor.left_list.get_children())
        editor.move_right_button.invoke()
        editor.apply_button.invoke()
        self.root.update()
        self.assertEqual({row["Zoning"] for row in app.struts}, {"手動區"})
        self.assertTrue(check_project(app.project_data).can_execute(CalculationOperation.SUPPORT_ZONE, "手動區"))

    def test_inline_zone_draft_projects_material_and_form_before_apply_without_committing(self):
        app = self.app
        from bracing_optimizer.domain.member_design import MemberDesignZone, MemberForm, ZoneForms
        settings = app.project_data.support_design_settings
        app.project_data.support_design_settings = replace(settings,
            forms=(*settings.forms, MemberForm('T2', 'strut', '乙')),
            zones=(*settings.zones, MemberDesignZone('Z2', 'B區', 0, ZoneForms(strut='T2'))))
        app._member_draft = None
        self.refresh()
        self.assertTrue(app._begin_cell_edit("struts", 0, "Zoning"))
        app.editing_entry.set("B區")
        app.editing_entry.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.assertEqual(app.strut_detail_vars["material_spec"].get(), "乙")
        self.assertIn("T2", app.strut_design_form_var.get())
        self.assertEqual(app._member_draft.values["material_spec"], "乙")
        self.assertEqual((app.struts[0]["Zoning"], app.struts[0]["material_spec"]), ("Z1", "甲"))
        self.assertTrue(app._apply_engineering_draft(), app.strut_detail_status_var.get())
        self.assertEqual((app.struts[0]["Zoning"], app.struts[0]["material_spec"]), ("B區", "乙"))
        app._confirm_engineering_impact.assert_not_called()
        self.assertEqual(len(app._project_results.plan_records), 6)
        self.assertTrue(all(v["state"] == "pending" for v in app._project_results.current_validation["plans"].values()))

    def test_whole_member_draft_guard_stay_then_discard_precedes_open(self):
        app = self.app
        app.strut_detail_vars["StartX"].set("1234")
        self.root.update()
        self.assertIsNone(app._open_support_design_settings())
        app._ask_member_draft_action.assert_called()
        app._ask_member_draft_action.return_value = "discard"
        editor = app._open_support_design_settings()
        self.assertIsNotNone(editor)
        self.assertEqual(app.struts[0]["StartX"], 1000)
        editor.close()

    def test_legacy_toolbar_opens_cancellable_conversion_and_original_inputs_remain_editable(self):
        app = self.app
        app._member_draft = None
        app.project_data.support_design_settings = None
        self.refresh()
        self.assertTrue(app.context_toolbar_buttons["support_design"].winfo_ismapped())
        self.assertEqual(str(app.strut_detail_widgets["Zoning"].cget("state")), "normal")
        self.assertEqual(str(app.strut_detail_widgets["material_spec"].cget("state")), "readonly")
        self.assertFalse(app.strut_design_form_label.winfo_ismapped())
        before = copy.deepcopy(app.project_data.__dict__)
        editor = app._open_support_design_settings()
        self.assertIsNotNone(editor.context.conversion)
        editor.close()
        self.assertEqual(app.project_data.__dict__, before)
        self.assertIsNone(app.project_data.support_design_settings)

    def test_whole_member_draft_apply_commits_before_management_and_standard_size_is_usable(self):
        app = self.app
        app.strut_detail_vars["StartX"].set("1234")
        app._ask_member_draft_action.return_value = "apply"
        editor = app._open_support_design_settings()
        self.assertIsNotNone(editor)
        self.assertEqual(app.struts[0]["StartX"], 1234)
        editor.close()
        self.root.geometry("1024x768")
        self.root.update()
        for name in ("support_design", "single_support_solver", "support_solver"):
            widget = app.context_toolbar_buttons[name]
            self.assertTrue(widget.winfo_ismapped())
            self.assertLessEqual(widget.winfo_rootx() + widget.winfo_width(), self.root.winfo_rootx() + self.root.winfo_width())

    def review_dialog(self):
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.window = self.root
        dialog.review_workflow = workflow()
        dialog.review_workflow.support_design_state = ReviewDesignState(design("甲"))
        dialog.material_specs = [{"Usage": "支撐", "Spec": spec} for spec in ("甲", "H400x400")]
        dialog._shared_layout_group_for_strut = lambda _identifier: ""
        dialog._sync_review_workflow_state = Mock()
        dialog._refresh_result_views = Mock()
        return dialog

    def test_review_uses_same_component_but_never_changes_project_or_confirmation(self):
        before = copy.deepcopy(self.app.project_data.__dict__)
        dialog = self.review_dialog()
        editor = dialog._open_support_design_settings()
        self.assertEqual(editor.context.owner_label, "DXF 匯入")
        editor.form_id.set("ST-Review")
        editor.left_list.selection_set("strut:A")
        editor.move_right_button.invoke()
        editor.apply_button.invoke()
        self.assertEqual(dict(dialog.review_workflow.support_design_state.assignments), {"strut:A": "Z01"})
        self.assertEqual(dialog.review_workflow.support_design_state.settings.forms[0].id, "ST-Review")
        self.assertEqual(dialog.review_workflow.support_design_state.settings.zones[0].form_id, "ST-Review")
        self.assertEqual(self.app.project_data.__dict__, before)
        dialog._refresh_result_views.assert_called_once()

    def test_review_design_button_replaces_elevation_and_legacy_is_disabled(self):
        dialog = self.review_dialog()
        dialog.ttk = ttk
        dialog._set_widget_tooltip = Mock()
        frame = ttk.Frame(self.root)
        frame.pack()
        dialog._build_high_impact_settings(frame)
        buttons = dialog.support_design_settings_button.master.pack_slaves()
        self.assertFalse(hasattr(dialog, 'elevation_settings_button'))
        self.assertFalse(hasattr(dialog, '_open_elevation_settings'))
        self.assertEqual(buttons[-1], dialog.support_design_settings_button)
        dialog.support_design_settings_button.invoke()
        self.assertEqual(len(dialog.support_design_settings_editor.notebook.tabs()), 2)
        dialog.support_design_settings_editor.close()
        frame.destroy()
        dialog.review_workflow.support_design_state = None
        frame = ttk.Frame(self.root)
        frame.pack()
        dialog._build_high_impact_settings(frame)
        self.assertEqual(str(dialog.support_design_settings_button.cget("state")), "disabled")
        dialog._set_widget_tooltip.assert_called()
        dialog.review_workflow.pending_mutation_disabled_reason = Mock(side_effect=["等待排除來源提交", ""])
        dialog._update_pending_action_gate()
        dialog._update_pending_action_gate()
        self.assertEqual(str(dialog.support_design_settings_button.cget("state")), "disabled")
        self.assertIn("舊版設定模式", dialog._set_widget_tooltip.call_args.args[1])

    def test_review_engineering_material_and_width_are_projected_without_changing_source(self):
        dialog = self.review_dialog()
        result = formal_result()
        dialog.result = result
        dialog.review_workflow.result = result
        dialog.review_workflow.review_items = ()
        dialog.review_workflow.support_design_state = ReviewDesignState(design("H400x400"), (("strut:A", "Z01"),))
        dialog.review_workflow.elevation = Mock(return_value=Mock(value_mm=None))
        original = result.struts[0]
        rows = dict(dialog._engineering_data_rows(original))
        self.assertIn("H400x400", rows.values())
        self.assertIn("400.000", rows.values())
        self.assertIn("寬度不一致", rows["寬度比較"])
        self.assertEqual(rows["支撐型式"], "T01")
        self.assertEqual(original.material_spec, "自動材料")
        self.assertEqual(original.source_width, 350.)

    def test_main_id_change_preserves_validation_cache_and_independent_review(self):
        from bracing_optimizer.application.result_validation import ValidateProjectResults, ensure_validation_fresh
        app = self.app
        ValidateProjectResults().run(app.project_data, app._project_results)
        before = app._project_results.current_validation
        records, batches, selected = app._project_results.plan_records, app._project_results.batches, app._project_results.selected_plan_ids
        app.solver_memory, app.support_candidate_cache = {"keep": 1}, {"keep": 2}
        review = copy.deepcopy(app.dxf_last_import_debug)
        editor = self.open_main()
        editor.form_id.set("ST-Main")
        editor.apply_button.invoke()
        self.root.update()
        self.assertTrue(ensure_validation_fresh(app.project_data, app._project_results))
        current = app._project_results.current_validation
        self.assertEqual(current["plans"], before["plans"])
        self.assertEqual(current["combination"], before["combination"])
        self.assertEqual(current["validated_at"], before["validated_at"])
        self.assertEqual((app._project_results.plan_records, app._project_results.batches, app._project_results.selected_plan_ids),
                         (records, batches, selected))
        self.assertEqual((app.solver_memory, app.support_candidate_cache), ({"keep": 1}, {"keep": 2}))
        self.assertEqual(app.dxf_last_import_debug, review)
        app._update_support_design_detail(app.struts[0])
        self.assertEqual(app.strut_design_form_var.get(), "ST-Main")
        editor = self.open_main()
        self.assertEqual(editor.form_id.get(), "ST-Main")
        editor.form_id.set("cancelled-id")
        editor.close()
        self.assertEqual(app.project_data.support_design_settings.forms[0].id, "ST-Main")

    def test_review_gui_to_main_handoff_conflict_retry_append_and_replace(self):
        app = self.app
        with tempfile.TemporaryDirectory(dir=_project_tmp_dir()) as directory:
            source = create_dxf(Path(directory) / "review.dxf")
            result = replace(formal_result(), source_path=str(source.resolve()), source_fingerprint=source_file_fingerprint(source))
            for mode in ("append", "replace"):
                with self.subTest(mode=mode):
                    app.project_data, app._project_results = copy.deepcopy(self.data), copy.deepcopy(self.results)
                    app._member_draft = None
                    app.dxf_workflow_status = DxfWorkflowStatus.NONE
                    app.dxf_last_import_debug = None
                    app.dxf_asset_status_report = None
                    self.refresh()
                    dialog = self.review_dialog()
                    dialog.review_workflow.result = dialog.review_workflow.world_result = result
                    editor = dialog._open_support_design_settings()
                    editor.form_id.set("T1")
                    editor.left_list.selection_set("strut:A")
                    editor.move_right_button.invoke()
                    editor.apply_button.invoke()
                    def outcome():
                        state = {**result.to_debug_dict(), "support_design_settings": dialog.review_workflow.support_design_state.to_data()}
                        return DXFImportDialogOutcome("complete", state, mode, result, result)
                    before = copy.deepcopy((app.project_data.__dict__, app._project_results.to_payload([])))
                    if mode == "append":
                        with self.assertRaisesRegex(ValueError, "識別碼衝突：T1"):
                            app._handle_dxf_review_outcome(outcome(), source)
                        self.assertEqual((app.project_data.__dict__, app._project_results.to_payload([])), before)
                        self.assertEqual(app.dxf_workflow_status, DxfWorkflowStatus.REVIEW)
                        editor = dialog._open_support_design_settings()
                        editor.form_id.set("ST-Imported")
                        editor.apply_button.invoke()
                        with self.assertRaisesRegex(ValueError, "分區名稱衝突"):
                            app._handle_dxf_review_outcome(outcome(), source)
                        self.assertEqual((app.project_data.__dict__, app._project_results.to_payload([])), before)
                        editor = dialog._open_support_design_settings()
                        editor.zone_name.set("匯入區")
                        editor.apply_button.invoke()
                    self.assertEqual(app._handle_dxf_review_outcome(outcome(), source), "complete")
                    self.root.update()
                    self.assertEqual(app.dxf_workflow_status, DxfWorkflowStatus.COMPLETED)
                    self.assertEqual(len(app.struts), 4 if mode == "append" else 1)
                    self.assertEqual(app.project_data.support_design_settings.forms[-1].id,
                                     "ST-Imported" if mode == "append" else "T1")
                    history = copy.deepcopy(app.dxf_last_import_debug["support_design_settings"])
                    editor = self.open_main()
                    self.assertEqual(len(editor.members), len(app.struts) + len(app.walers) + len(app.braces))
                    self.assertEqual(editor.context.owner_label, "目前工程")
                    editor.close()
                    self.assertEqual(app.dxf_last_import_debug["support_design_settings"], history)


if __name__ == "__main__":
    unittest.main()
