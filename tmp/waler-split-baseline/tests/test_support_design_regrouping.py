import copy
from dataclasses import replace
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.application.support_design_editing import (
    SupportDesignEditing, SupportDesignEditRequest, support_design_baseline,
)
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_lifecycle import assessment_view, validate_lifecycles
from bracing_optimizer.application.support_result_contract import validate_support_result_contract
from bracing_optimizer.domain.support_design import DesignZone
from tests import test_support_design_result_changes as material_fixtures
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.application.plan_editing import SupportPlanEditing
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from tests import test_project_state_transactions as transaction_fixtures
from tests import test_main_project_editing as main_fixtures


class SupportDesignRegroupingTests(unittest.TestCase):
    def setUp(self):
        material_fixtures.SupportDesignMaterialChangesTests.setUp(self)
        self.expanded = replace(self.settings, zones=(*self.settings.zones, DesignZone("Z2", "B區", "T1")))

    def prepare(self, settings=None, assignments=None, data=None, results=None):
        data = self.data if data is None else data
        results = self.results if results is None else results
        return SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(
            support_design_baseline(data, results), self.expanded if settings is None else settings,
            {"S1": "Z2"} if assignments is None else assignments))

    def check_contract(self, outcome):
        payload = outcome.project_results.to_payload([])
        validate_lifecycles(outcome.project_data.to_case_data(), payload)
        validate_support_result_contract(outcome.project_data.to_case_data(), payload)
        return payload

    def shared(self):
        for row in self.data.struts[:2]:
            row["SharedLayoutGroup"] = "G1"
        for item in self.results.result_items.values():
            for plan in item["result"].plans[:2]:
                plan.shared_layout_group = "G1"

    def snapshot(self):
        self.results.enable_history()
        return copy.deepcopy(self.results)

    def assert_retained(self, before, outcome):
        model = outcome.project_results
        self.assertEqual(model.plan_records, before.plan_records)
        self.assertEqual(model.batches, before.batches)
        self.assertEqual(model.selected_plan_ids, before.selected_plan_ids)
        self.assertEqual(model.last_calculated_time, before.last_calculated_time)
        self.assertNotIn("retained_design_source", str(model.to_payload([])))

    def test_independent_versions_are_retained_without_splitting(self):
        before = self.snapshot()
        with patch("bracing_optimizer.algorithms.support.evaluate_single_support", side_effect=AssertionError("unexpected validation")):
            outcome = self.prepare()
        self.assert_retained(before, outcome)
        self.assertEqual(len(outcome.project_results.batches), 2)
        self.assertEqual(len(outcome.project_results.plan_records), 6)
        self.assertEqual(outcome.project_results.current_validation["combination"]["state"], "pending")
        self.assertEqual(self.results, before)

    def test_pure_zone_rename_keeps_evidence_and_time(self):
        before = self.snapshot()
        renamed = replace(self.settings, zones=(DesignZone("Z1", "新區", "T1"),))
        outcome = self.prepare(renamed, {})
        self.assert_retained(before, outcome)
        self.assertFalse(outcome.has_result_effects)
        self.assertEqual(outcome.project_results.current_validation, before.current_validation)
        self.assertTrue(all(item["lifecycle"]["scope_key"] == "新區"
                            for item in outcome.project_results.result_items.values()))

    def test_zone_label_does_not_collide_with_old_source_label(self):
        self.results.result_items["新區"] = copy.deepcopy(self.results.result_items["Z1"])
        before = self.snapshot()
        outcome = self.prepare(replace(self.settings, zones=(DesignZone("Z1", "新區", "T1"),)), {})
        self.assert_retained(before, outcome)
        self.assertEqual(len(outcome.project_results.batches), 3)

    def test_shared_cross_zone_and_repair_only_mark_pending(self):
        self.shared()
        before = self.snapshot()
        with patch("bracing_optimizer.algorithms.support.evaluate_single_support", side_effect=AssertionError("unexpected validation")):
            first = self.prepare()
            repaired = self.prepare(assignments={"S1": "Z1"}, data=first.project_data, results=first.project_results)
        self.assert_retained(before, first)
        self.assert_retained(before, repaired)
        self.assertTrue(all(row["Zoning"] == "Z1" for row in repaired.project_data.struts))
        self.assertEqual(repaired.project_results.current_validation["combination"]["state"], "pending")

    def test_shared_missing_lane_duplicate_reference_or_mixed_layout_is_rejected(self):
        from tests.test_result_history_legacy_fixtures import legacy_project
        original = legacy_project("shared_split")
        for kind in ("missing", "duplicate", "mixed"):
            payload = copy.deepcopy(original)
            items = payload["result"]["best_solution"]["result_items"]
            selected = next(item for item in items if item["result"]["plans"][0]["support_id"] == "S1")
            if kind == "missing":
                items.remove(selected)
            elif kind == "duplicate":
                items.append(copy.deepcopy(selected))
            else:
                for item in items:
                    item["retained_design_source"] = copy.deepcopy(selected["retained_design_source"])
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                validate_support_result_contract(payload["input_data"], payload["result"])

    def test_removing_membership_keeps_all_layouts(self):
        before = self.snapshot()
        outcome = self.prepare(self.settings, {"S1": None})
        self.assert_retained(before, outcome)
        self.assertEqual(outcome.project_data.struts[0]["material_spec"], "")
        self.assertEqual(outcome.project_data.struts[0]["Zoning"], "")

    def test_metadata_round_trip_is_complete_and_unknown_version_fails(self):
        from tests.test_result_history_legacy_fixtures import legacy_project
        payload = legacy_project("shared_split")
        for item in payload["result"]["best_solution"]["result_items"]:
            restored = ProjectResultModel.deserialize_result_item(item)
            self.assertEqual(restored["retained_design_source"], item["retained_design_source"])
        for version in (2, True):
            broken = copy.deepcopy(payload)
            broken["result"]["best_solution"]["result_items"][0]["retained_design_source"]["format_version"] = version
            with self.subTest(version=version), self.assertRaises(ValueError):
                validate_support_result_contract(broken["input_data"], broken["result"])

    def repaired_shared(self):
        self.shared()
        self.results.enable_history()
        first = self.prepare()
        return self.prepare(assignments={"S1": "Z1"}, data=first.project_data, results=first.project_results)

    def test_batch_views_have_complete_shared_unit_without_storage_mutation(self):
        outcome = self.repaired_shared()
        model = outcome.project_results
        original = copy.deepcopy(model)
        for key in model.batches:
            view = model.support_item_view(key)
            self.assertEqual({plan.support_id for plan in view["result"].plans}, {"S1", "S2", "S3"})
            session = SingleSupportInputBuilder().build(outcome.project_data, model, "S1")
            self.assertEqual(set(session.target.member_ids), {"S1", "S2"})
            self.assertIsNone(session.source_result_id)
        self.assertEqual(model, original)

    def test_manual_confirm_updates_both_lanes_without_new_batch(self):
        outcome = self.repaired_shared()
        model = outcome.project_results
        key = next(iter(model.batches))
        before_ids, before_batches = set(model.plan_records), set(model.batches)
        selected = model.selected_plan_ids
        view = model.support_item_view(key)
        editor = SupportPlanEditing(outcome.project_data, SupportInputBuilder())
        with patch.object(editor, "recalculate_global_solution", side_effect=AssertionError("unexpected combination evaluation")):
            staged = editor.stage_edit(view["result"], "S1", [("steel", 4000), ("shim", 300), ("jack", 600), ("steel", 5000)])
        self.assertEqual(set(staged.updated_support_ids), {"S1", "S2"})
        app = main_fixtures.MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data, app._project_results = outcome.project_data, model
        app._project_after_commit = Mock()
        self.assertTrue(app._adopt_support_plan_edit(view, staged, key, "S1"))
        self.assertEqual(set(model.plan_records), before_ids)
        self.assertEqual(set(model.batches), before_batches)
        self.assertEqual(model.selected_plan_ids, selected)
        edited = [record for record in model.plan_records.values() if record.batch_id == key and record.member_id in ("S1", "S2")]
        self.assertEqual({record.origin for record in edited}, {"manual"})
        self.assertEqual(model.current_validation["combination"]["state"], "pending")

    def test_real_main_transactions_keep_review_and_skip_clear_confirmation(self):
        app = transaction_fixtures.ProjectStateTransactionFixture().build_app()
        self.results.enable_history()
        app.project_data, app._project_results = self.data, self.results
        before_ids = set(self.results.plan_records)
        review = app.dxf_last_import_debug
        settings = replace(self.settings, forms=(replace(self.settings.forms[0], material_spec="乙"),))
        app._confirm_engineering_impact = Mock(return_value=False)
        request = SupportDesignEditRequest(support_design_baseline(app.project_data, app._project_results), settings, {})
        self.assertTrue(app._commit_support_design_edit(request))
        app._confirm_engineering_impact.assert_not_called()
        self.assertEqual(set(app._project_results.plan_records), before_ids)
        self.assertEqual(app.solver_memory, {})
        self.assertEqual(app.support_candidate_cache, {})
        self.assertIs(app.dxf_last_import_debug, review)
        expanded = replace(settings, zones=(*settings.zones, DesignZone("Z2", "B區", "T1")))
        request = SupportDesignEditRequest(support_design_baseline(app.project_data, app._project_results), expanded, {"S1": "Z2"})
        self.assertTrue(app._commit_support_design_edit(request))
        self.assertEqual(app.struts[0]["Zoning"], "B區")
        self.assertEqual(set(app._project_results.plan_records), before_ids)
        self.assertIs(app.dxf_last_import_debug, review)
