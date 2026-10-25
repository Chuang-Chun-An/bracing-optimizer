import copy
from dataclasses import replace
import unittest
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.engineering_facts import support_config
from bracing_optimizer.application.support_design_editing import (
    SupportDesignEditing, SupportDesignEditRequest, support_design_baseline,
)
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_lifecycle import assessment_view, set_origins, ensure_lifecycle
from bracing_optimizer.domain.support_design import DesignZone, SupportDesignSettings, SupportForm
from tests.test_engineering_input_change_impact import project
from tests.test_engineering_input_change_impact import request
from bracing_optimizer.application.engineering_input_editing import EngineeringInputEditing


class SupportDesignMaterialChangesTests(unittest.TestCase):
    def setUp(self):
        self.data = project()
        self.data.material_specs.extend({"Usage": "支撐", "Spec": spec} for spec in ("甲", "乙", "丙", "無料長"))
        self.data.inventory = [
            {"ItemCode": f"{spec}{length}", "Usage": "支撐", "Spec": spec, "Length": length, "Qty": 100}
            for spec, lengths in (("甲", (3000, 4000, 5000, 6000)), ("乙", (4000, 6000)),
                                   ("丙", (3000, 4000, 5000, 6000))) for length in lengths]
        self.settings = SupportDesignSettings((SupportForm("T1", "型式", "甲"),), (DesignZone("Z1", "Z1", "T1"),))
        self.data.support_design_settings = self.settings
        for row in self.data.struts:
            row["material_spec"] = "甲"
        plans = [support.evaluate_single_support(support_config(self.data, row["StrutID"]),
                  [("steel", 3000), ("steel", 6000), ("jack", 600), ("shim", 300)]) for row in self.data.struts]
        self.results = ProjectResultModel({
            "Z1": {"type": "support", "result": support.GlobalSolution(copy.deepcopy(plans), 123., False),
                   "visible": True, "support_visibility": {"S1": True, "S2": False, "S3": True}},
            "other": {"type": "support", "result": support.GlobalSolution(copy.deepcopy(plans), 456., False), "visible": False},
        }, "original-time")
        set_origins(self.results.result_items["Z1"], ["S1"], "manual", scope="Z1")
        ensure_lifecycle(self.results.result_items["other"], "Z1", ["S1", "S2", "S3"])

    def change(self, material, data=None, results=None):
        data, results = (self.data if data is None else data), (self.results if results is None else results)
        settings = replace(data.support_design_settings, forms=(replace(self.settings.forms[0], material_spec=material),))
        return SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(
            support_design_baseline(data, results), settings, {}))

    def test_every_saved_version_keeps_identity_selection_layout_and_pending_without_evaluation(self):
        self.results.enable_history()
        before = copy.deepcopy(self.results)
        with patch.object(support, "evaluate_single_support", side_effect=AssertionError("solver evaluated")), \
             patch.object(support, "validate_support_layout", side_effect=AssertionError("material revalidated")):
            outcome = self.change("乙")
        self.assertEqual(outcome.project_results.plan_records, before.plan_records)
        self.assertEqual(outcome.project_results.batches, before.batches)
        self.assertEqual(outcome.project_results.selected_plan_ids, before.selected_plan_ids)
        self.assertEqual(outcome.project_results.last_calculated_time, "original-time")
        self.assertEqual(self.results, before)
        self.assertTrue(outcome.has_result_effects)
        self.assertTrue(all(value["state"] == "pending" for value in outcome.project_results.current_validation["plans"].values()))
        self.assertTrue(all(plan.material_spec == "乙" for item in outcome.project_results.result_items.values() for plan in item["result"].plans))

    def test_material_problem_only_changes_after_explicit_validation_including_repair(self):
        from bracing_optimizer.application.result_validation import ValidateProjectResults
        self.results.enable_history()
        first = self.change("乙")
        self.assertTrue(all(not value["issues"] for value in first.project_results.current_validation["plans"].values()))
        ValidateProjectResults().run(first.project_data, first.project_results)
        self.assertTrue(all("invalid_steel_length" in {issue["code"] for issue in value["issues"]} for value in first.project_results.current_validation["plans"].values()))
        with patch.object(support, "validate_support_layout", side_effect=AssertionError("repair revalidated")):
            second = self.change("丙", first.project_data, first.project_results)
        self.assertTrue(all(value["state"] == "pending" for value in second.project_results.current_validation["plans"].values()))
        ValidateProjectResults().run(second.project_data, second.project_results)
        self.assertTrue(all("invalid_steel_length" not in {issue["code"] for issue in value["issues"]} for value in second.project_results.current_validation["plans"].values()))
        self.assertEqual(second.project_results.plan_records, self.results.plan_records)
        self.assertEqual(second.project_results.last_calculated_time, "original-time")

    def test_nonempty_spec_without_stock_does_not_fallback_when_validating(self):
        from bracing_optimizer.application.result_validation import ValidateProjectResults
        outcome = self.change("無料長")
        self.assertTrue(all(value["state"] == "pending" for value in outcome.project_results.current_validation["plans"].values()))
        ValidateProjectResults().run(outcome.project_data, outcome.project_results)
        issues = next(iter(outcome.project_results.current_validation["plans"].values()))["issues"]
        self.assertEqual({issue["facts"]["length"] for issue in issues if issue["code"] == "invalid_steel_length"}, {3000, 6000})
        blank = self.change("")
        ValidateProjectResults().run(blank.project_data, blank.project_results)
        self.assertTrue(all("invalid_steel_length" not in {issue["code"] for issue in value["issues"]} for value in blank.project_results.current_validation["plans"].values()))

    def test_details_use_current_material_and_calculation_scores_stay_source_facts(self):
        from main import SupportInputApp
        outcome = self.change("乙")
        for key, item in outcome.project_results.result_items.items():
            self.assertIn("材料規格：乙", SupportInputApp._format_result_details(key, item))
        self.assertEqual({calculation["total_score"] for batch in outcome.project_results.batches.values()
                          for calculation in batch.provenance["support_calculations"]}, {123.0, 456.0})
        self.assertTrue(all(value["state"] == "pending" for value in outcome.project_results.current_validation["plans"].values()))

    def test_material_edit_does_not_require_unrelated_zone_to_be_ready(self):
        self.data.struts.append({**copy.deepcopy(self.data.struts[0]), "StrutID": "INCOMPLETE", "Zoning": "", "material_spec": "",
                                 "StartX": 0, "EndX": 0, "StartY": 0, "EndY": 0})
        outcome = self.change("乙")
        self.assertEqual(len(outcome.project_results.plan_records), 6)
        self.assertTrue(outcome.has_result_effects)
        self.assertTrue(all(plan.material_spec == "乙" for item in outcome.project_results.result_items.values() for plan in item["result"].plans))

    def test_two_jack_purchasable_separation_is_checked_only_on_result_validation(self):
        from bracing_optimizer.application.result_validation import ValidateProjectResults
        self.data.struts = self.data.struts[:1]
        self.data.member_elevations["struts"] = {"S1": 0}
        row = self.data.struts[0]
        row.update(JackCount=2, TargetJackRegions=[1, 1], ColumnPositions="")
        pieces = [("steel", 5000), ("jack", 600), ("steel", 3000), ("jack", 600), ("shim", 300)]
        plan = support.evaluate_single_support(support_config(self.data, "S1"), pieces)
        self.results = ProjectResultModel({"Z1": {"type": "support", "result": support.GlobalSolution([plan], 8.0, True)}})
        with patch.object(support, "validate_support_layout", side_effect=AssertionError("edit revalidated")):
            outcome = self.change("乙")
        self.assertEqual(next(iter(outcome.project_results.plan_records.values())).pieces, tuple(pieces))
        self.assertEqual(next(iter(outcome.project_results.current_validation["plans"].values()))["state"], "pending")
        ValidateProjectResults().run(outcome.project_data, outcome.project_results)
        self.assertIn("invalid_jack_separation", {issue["code"] for value in outcome.project_results.current_validation["plans"].values() for issue in value["issues"]})

    def test_unknown_historical_failure_cannot_become_current_passed_by_changing_material(self):
        plan = self.results.result_items["Z1"]["result"].plans[0]
        plan.valid, plan.validation_issues, plan.reason = False, (), "舊資料尚未完整檢核"
        first = self.change("乙")
        second = self.change("丙", first.project_data, first.project_results)
        self.assertTrue(all(value["state"] == "pending" for value in second.project_results.current_validation["plans"].values()))
        self.assertEqual(second.project_results.plan_records, first.project_results.plan_records)

    def test_unassessed_saved_checks_do_not_claim_current_evaluation_or_change_pieces(self):
        plan = self.results.result_items["Z1"]["result"].plans[0]
        plan.valid, plan.validation_issues = False, ()
        plan.not_evaluable_checks = ("required_joint", "required_joint_jack_side")
        original = tuple(plan.pieces)
        outcome = self.change("乙")
        self.assertTrue(all(value["state"] == "pending" for value in outcome.project_results.current_validation["plans"].values()))
        self.assertTrue(all(record.pieces == original for record in outcome.project_results.plan_records.values()))

    def test_v1_disallows_per_strut_material_override(self):
        with self.assertRaisesRegex(ValueError, "不可逐支覆寫"):
            EngineeringInputEditing().prepare(self.data, self.results, request(self.data, material_spec="乙"))

    def test_legacy_material_edit_uses_same_retain_pending_policy(self):
        self.data.support_design_settings = None
        self.results.enable_history()
        prepared = EngineeringInputEditing().prepare(self.data, self.results, request(self.data, material_spec="乙"))
        self.assertEqual(prepared.project_results.plan_records, self.results.plan_records)
        self.assertEqual(prepared.project_results.selected_plan_ids, self.results.selected_plan_ids)
        self.assertTrue(prepared.has_result_effects)
        self.assertEqual(prepared.plan.project_data.struts[0]["material_spec"], "乙")

    def test_mixed_v1_zone_and_length_edit_keeps_all_history_and_selection(self):
        self.data.support_design_settings = replace(self.settings,
            forms=(*self.settings.forms, SupportForm("T2", "乙型式", "乙")),
            zones=(*self.settings.zones, DesignZone("Z2", "B區", "T2")))
        self.results.enable_history()
        prepared = EngineeringInputEditing().prepare(self.data, self.results, request(self.data, Zoning="B區", EndY=11000))
        self.assertEqual(prepared.plan.project_data.struts[0]["material_spec"], "乙")
        self.assertEqual(prepared.project_results.plan_records, self.results.plan_records)
        self.assertEqual(prepared.project_results.selected_plan_ids, self.results.selected_plan_ids)
        self.assertTrue(prepared.has_result_effects)
