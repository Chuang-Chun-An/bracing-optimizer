import copy
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.support_design_editing import (
    StaleSupportDesignEdit, SupportDesignEditing, SupportDesignEditRequest,
    support_design_baseline, validate_prepared_design_edit,
)
from bracing_optimizer.domain.support_design import DesignZone, SupportDesignSettings, SupportForm
from bracing_optimizer.application.material_spec_editing import (
    MaterialSpecEditing, MaterialSpecEditRequest, MaterialSpecEditOperation, MaterialSpecEditStatus,
)
from bracing_optimizer.application.project_service import ProjectService
from bracing_optimizer.algorithms.support import GlobalSolution, SupportPlan, JackPlacement
from tests.test_project_state_transactions import ProjectStateTransactionFixture


class SupportDesignEditingTests(unittest.TestCase):
    def setUp(self):
        self.data = ProjectDataModel(support_design_settings=SupportDesignSettings(),
            material_specs=[{"Usage": "支撐", "Spec": "甲"}, {"Usage": "支撐", "Spec": "乙"}])
        self.data.replace_table("struts", [{"StrutID": "S1"}, {"StrutID": "S2"}])
        self.results = ProjectResultModel()
        self.service = SupportDesignEditing()
        self.settings = SupportDesignSettings((SupportForm("T01", "型式一", "甲"),),
                                              (DesignZone("Z01", "A區", "T01"),))

    def prepare(self, settings=None, assignments=None, baseline=None):
        return self.service.prepare(self.data, self.results, SupportDesignEditRequest(
            support_design_baseline(self.data, self.results) if baseline is None else baseline,
            self.settings if settings is None else settings,
            {"S1": "Z01"} if assignments is None else assignments))

    def test_draft_and_cancel_do_not_modify_project(self):
        baseline = support_design_baseline(self.data, self.results)
        outcome = self.prepare()
        self.assertEqual(support_design_baseline(self.data, self.results), baseline)
        self.assertEqual(outcome.project_data.struts[0]["Zoning"], "A區")
        self.assertEqual(outcome.project_data.struts[0]["material_spec"], "甲")
        self.assertEqual(outcome.project_data.struts[1]["material_spec"], "")
        self.assertEqual(outcome.project_data.member_elevations, self.data.member_elevations)
        validate_prepared_design_edit(outcome, self.data, self.results)

    def test_invalid_final_draft_rolls_back_all_settings_and_rows(self):
        baseline = support_design_baseline(self.data, self.results)
        for assignments in ({"S1": "missing"}, {"missing": "Z01"}):
            with self.subTest(assignments=assignments), self.assertRaises(ValueError):
                self.prepare(assignments=assignments)
            self.assertEqual(support_design_baseline(self.data, self.results), baseline)
        unknown = SupportDesignSettings((SupportForm("T2", "bad", "未知材料"),), ())
        with self.assertRaisesRegex(ValueError, "未知支撐材料"):
            self.prepare(unknown, {})
        self.assertEqual(support_design_baseline(self.data, self.results), baseline)

    def test_past_baseline_and_newer_results_are_rejected(self):
        baseline = support_design_baseline(self.data, self.results)
        self.data.struts[0]["StartX"] = 20
        with self.assertRaises(StaleSupportDesignEdit):
            self.prepare(baseline=baseline)
        outcome = self.prepare()
        self.results.last_calculated_time = "newer"
        with self.assertRaises(StaleSupportDesignEdit):
            validate_prepared_design_edit(outcome, self.data, self.results)

    def test_no_op_has_no_result_effect_or_cache_invalidation(self):
        outcome = self.prepare(SupportDesignSettings(), {})
        self.assertFalse(outcome.changed)
        self.assertFalse(outcome.has_result_effects)
        self.assertFalse(outcome.clear_solver_memory)
        self.assertFalse(outcome.clear_support_candidate_cache)
        self.assertEqual(outcome.project_results.__dict__, self.results.__dict__)

    def test_all_formal_struts_can_be_assigned_without_dxf_or_engineering_readiness(self):
        outcome = self.prepare(assignments={"S1": "Z01", "S2": "Z01"})
        self.assertEqual([row["Zoning"] for row in outcome.project_data.struts], ["A區", "A區"])

    def test_legacy_cannot_be_silently_upgraded_by_project_transaction(self):
        legacy = ProjectDataModel()
        with self.assertRaisesRegex(ValueError, "舊版"):
            self.service.prepare(legacy, self.results, SupportDesignEditRequest(
                support_design_baseline(legacy, self.results), self.settings, {}))
        self.assertIsNone(legacy.support_design_settings)

    def test_catalog_rename_follows_identity_and_used_zone_cannot_be_deleted(self):
        self.data = self.prepare().project_data
        renamed = SupportDesignSettings(self.settings.forms, (DesignZone("Z01", "新區", "T01"),))
        outcome = self.prepare(renamed, {})
        self.assertEqual(outcome.project_data.struts[0]["Zoning"], "新區")
        self.assertEqual(self.data.struts[0]["Zoning"], "A區")
        with self.assertRaisesRegex(ValueError, "引用"):
            self.prepare(SupportDesignSettings(), {})
        moved = self.prepare(SupportDesignSettings(), {"S1": None})
        self.assertEqual(moved.project_data.struts[0]["material_spec"], "")

    def test_failure_during_staging_is_isolated(self):
        baseline = support_design_baseline(self.data, self.results)
        def fail(*_):
            raise ValueError("staging failed")
        self.service._prepare_results = fail
        with self.assertRaisesRegex(ValueError, "staging failed"):
            self.prepare()
        self.assertEqual(support_design_baseline(self.data, self.results), baseline)

    def test_unused_form_still_protects_material_and_usage(self):
        self.data.support_design_settings = self.settings
        editor = MaterialSpecEditing(ProjectService.plan_input_change)
        index = next(i for i, row in enumerate(self.data.material_specs) if row["Spec"] == "甲")
        for operation, field, value in ((MaterialSpecEditOperation.DELETE, None, ""),
                                         (MaterialSpecEditOperation.EDIT, "Usage", "圍令")):
            request = MaterialSpecEditRequest(operation, index, "支撐", "甲", field, value)
            outcome = editor.stage(self.data, self.results, request)
            self.assertEqual(outcome.status, MaterialSpecEditStatus.REJECTED)
            self.assertEqual(outcome.references.forms, ("T01",))

    def test_material_definition_rename_updates_forms_rows_and_all_saved_labels(self):
        self.data = self.prepare().project_data
        self.data.inventory.append({"ItemCode": "I1", "Usage": "支撐", "Spec": "甲", "Length": 6000, "Qty": 2})
        plan = SupportPlan("S1", [("Steel", 6000), ("Jack", 600)], [6000], 0,
                           (JackPlacement(1, 6300., 1),), 12., True, material_spec="甲")
        self.results.result_items = {"A區": {"type": "support", "result": GlobalSolution([plan], 12., True),
                                             "visible": False, "support_visibility": {"S1": False}}}
        self.results.last_calculated_time = "original"
        before = copy.deepcopy(plan)
        editor = MaterialSpecEditing(ProjectService.plan_input_change)
        index = next(i for i, row in enumerate(self.data.material_specs) if row["Spec"] == "甲")
        request = MaterialSpecEditRequest(MaterialSpecEditOperation.EDIT, index, "支撐", "甲", "Spec", "甲改名")
        prompt = editor.stage(self.data, self.results, request)
        request = MaterialSpecEditRequest(MaterialSpecEditOperation.EDIT, index, "支撐", "甲", "Spec", "甲改名",
                                          True, prompt.references)
        outcome = editor.stage(self.data, self.results, request)
        self.assertEqual(outcome.status, MaterialSpecEditStatus.STAGED)
        self.assertEqual(outcome.project_data.support_design_settings.forms[0].material_spec, "甲改名")
        self.assertEqual(outcome.project_data.struts[0]["material_spec"], "甲改名")
        self.assertEqual(outcome.project_data.inventory[-1]["Spec"], "甲改名")
        record = next(iter(outcome.project_results.plan_records.values()))
        self.assertEqual(record.pieces, (("steel", 6000), ("jack", 600)))
        self.assertEqual(record.calculation["material_spec"], "甲")
        projected = next(iter(outcome.project_results.result_items.values()))["result"].plans[0]
        self.assertEqual(projected.material_spec, "甲改名")
        self.assertFalse(outcome.project_results.selected_plan_ids)
        self.assertEqual(outcome.project_results.last_calculated_time, "original")
        self.assertTrue(outcome.clear_solver_memory)
        self.assertEqual(outcome.project_results.current_validation["combination"]["state"], "pending")
        self.assertEqual(self.data.support_design_settings.forms[0].material_spec, "甲")
        self.assertEqual(plan.material_spec, "甲")


class MainSupportDesignTransactionTests(ProjectStateTransactionFixture):
    def setUp(self):
        self.app = self.build_app()
        self.app.project_data = ProjectDataModel(support_design_settings=SupportDesignSettings())
        self.app._project_results = ProjectResultModel()
        self.app._ensure_solver_operation_registry = Mock()
        self.registry = self.app._ensure_solver_operation_registry.return_value
        self.registry.has_current_snapshots.return_value = False
        self.registry.stage_invalidation_barrier.return_value.notify.return_value = ()
        self.app._confirm_engineering_impact = Mock(return_value=True)
        self.app._mark_project_dirty = Mock()
        self.request = SupportDesignEditRequest(support_design_baseline(self.app.project_data, self.app._project_results),
                                               SupportDesignSettings((SupportForm("T1", "空材料型式"),), ()), {})
        self.prepared = replace(SupportDesignEditing().prepare(self.app.project_data, self.app._project_results, self.request),
                                status_changes=("成果狀態更新",))

    def test_confirmation_cancel_leaves_all_formal_references_and_cache_untouched(self):
        old = self.app._current_runtime_outcome()
        self.app._confirm_engineering_impact.return_value = False
        with patch.object(SupportDesignEditing, "prepare", return_value=self.prepared):
            self.assertTrue(self.app._commit_support_design_edit(self.request))
        self.assertIs(self.app.project_data, self.prepared.project_data)
        self.app._confirm_engineering_impact.assert_not_called()
        self.registry.stage_invalidation_barrier.assert_called_once()

    def test_new_results_during_confirmation_reject_stale_prepared_edit(self):
        old_data = self.app.project_data
        self.app.project_data.walers.append({"WalerID": "NEW"})
        self.app._project_results.last_calculated_time = "newer"
        with patch.object(SupportDesignEditing, "prepare", return_value=self.prepared):
            with self.assertRaises(StaleSupportDesignEdit):
                self.app._commit_support_design_edit(self.request)
        self.assertIs(self.app.project_data, old_data)
        self.assertEqual(self.app._project_results.last_calculated_time, "newer")
        self.registry.stage_invalidation_barrier.assert_not_called()

    def test_invalidation_precedes_commit_and_notifications_follow_commit(self):
        review = self.app.dxf_last_import_debug
        self.registry.stage_invalidation_barrier.return_value.notify.side_effect = lambda: (
            self.assertIs(self.app.project_data, self.prepared.project_data) or ())
        with patch.object(SupportDesignEditing, "prepare", return_value=self.prepared):
            self.assertTrue(self.app._commit_support_design_edit(self.request))
        self.assertTrue(self.app.project_dirty)
        self.assertEqual(self.app.solver_memory, {})
        self.assertEqual(self.app.support_candidate_cache, {})
        self.assertIs(self.app.dxf_last_import_debug, review)
        self.registry.stage_invalidation_barrier.assert_called_once()

    def test_failed_barrier_does_not_commit(self):
        old_data = self.app.project_data
        self.registry.stage_invalidation_barrier.side_effect = ValueError("barrier failed")
        with patch.object(SupportDesignEditing, "prepare", return_value=self.prepared):
            with self.assertRaisesRegex(ValueError, "barrier failed"):
                self.app._commit_support_design_edit(self.request)
        self.assertIs(self.app.project_data, old_data)

    def test_projection_failure_keeps_complete_commit_and_sets_guard(self):
        self.app._refresh_tree.side_effect = ValueError("projection failed")
        with patch.object(SupportDesignEditing, "prepare", return_value=self.prepared), patch("main.LOGGER.exception"):
            self.assertTrue(self.app._commit_support_design_edit(self.request))
        self.assertIs(self.app.project_data, self.prepared.project_data)
        self.assertIs(self.app._project_results, self.prepared.project_results)
        self.assertTrue(self.app.projection_stale)
