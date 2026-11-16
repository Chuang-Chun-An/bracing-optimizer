"""All accepted engineering edits retain layouts; only real owners are deleted."""

import copy
from dataclasses import replace
import unittest
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.engineering_input_editing import EngineeringInputEditing
from bracing_optimizer.application.history_input_changes import stage_history_input_change
from bracing_optimizer.application.result_validation import ValidateProjectResults, validation_proof
from bracing_optimizer.application.support_design_editing import SupportDesignEditing, SupportDesignEditRequest, support_design_baseline
from bracing_optimizer.domain.support_design import DesignZone
from tests.test_engineering_input_change_impact import project, request
from tests.test_engineering_result_changes import results
from tests import test_support_design_result_changes as material_fixtures
from tests import test_waler_global_apply as waler_fixtures
from unittest.mock import Mock


class HistoryInputChangeTests(unittest.TestCase):
    def test_input_edits_keep_every_plan_selection_and_time_without_evaluation(self):
        for change in ({"EndY": 11000}, {"ColumnPositions": "4000,7000"}, {"TargetJackRegions": [1]},
                       {"Zoning": "other"}, {"material_spec": "H400"}, {"SharedLayoutGroup": "G"}):
            with self.subTest(change=change):
                data = project()
                saved = results(data)
                saved.enable_history()
                before = copy.deepcopy(saved)
                with patch.object(support, "evaluate_single_support", side_effect=AssertionError("edit evaluated")), \
                     patch.object(support, "validate_support_layout", side_effect=AssertionError("edit revalidated")):
                    prepared = EngineeringInputEditing().prepare(data, saved, request(data, **change))
                current = prepared.project_results
                self.assertEqual(saved, before)
                self.assertEqual(current.plan_records, saved.plan_records)
                self.assertEqual(current.batches, saved.batches)
                self.assertEqual(current.selected_plan_ids, saved.selected_plan_ids)
                self.assertEqual(current.last_calculated_time, saved.last_calculated_time)
                self.assertTrue(prepared.has_result_effects)
                self.assertFalse(prepared.removed_plans)
                self.assertTrue(all(value["state"] == "pending" for value in current.current_validation["plans"].values()))

    def test_pure_rename_keeps_ids_selection_and_current_proof_without_evaluation(self):
        for table, fields, kind, old, new in (("struts", {"StrutID": "S1A"}, "support", "S1", "S1A"),
                                               ("walers", {"WalerID": "W1A"}, "waler", "W1", "W1A")):
            with self.subTest(table=table):
                data, saved = project(), None
                saved = results(data)
                saved.enable_history()
                ValidateProjectResults().run(data, saved)
                statuses = {key: value["state"] for key, value in saved.current_validation["plans"].items()}
                previous_ids = set(saved.plan_records)
                with patch.object(support, "evaluate_single_support", side_effect=AssertionError("rename evaluated")):
                    prepared = EngineeringInputEditing().prepare(data, saved, request(data, table, **fields))
                current = prepared.project_results
                self.assertFalse(prepared.has_result_effects)
                self.assertEqual(set(current.plan_records), previous_ids)
                self.assertEqual({key: value["state"] for key, value in current.current_validation["plans"].items()}, statuses)
                self.assertTrue(any(record.member == (kind, new) for record in current.plan_records.values()))
                self.assertFalse(any(record.member == (kind, old) for record in current.plan_records.values()))
                self.assertEqual(current.current_validation["proof"], validation_proof(prepared.plan.project_data, current.enable_history()))

    def test_unknown_reference_rejects_rename_and_does_not_rewrite_historical_prose(self):
        data = project()
        saved = results(data)
        saved.result_items["Z1"]["result"].search_diagnostics = {"main_issue_message": "historical S1"}
        saved.enable_history()
        prepared = EngineeringInputEditing().prepare(data, saved, request(data, StrutID="S1A"))
        batches = prepared.project_results.batches.values()
        self.assertTrue(any("historical S1" in batch.provenance_json for batch in batches))
        bad = results(data)
        bad.result_items["Z1"]["result"].search_diagnostics = {"future_reference": {"member": "S1"}}
        bad.enable_history()
        before = copy.deepcopy(bad)
        with self.assertRaisesRegex(ValueError, "future_reference"):
            EngineeringInputEditing().prepare(data, bad, request(data, StrutID="S1A"))
        self.assertEqual(bad, before)

    def test_rename_regenerates_current_spacing_reason_from_transferred_facts(self):
        from tests.test_support_common_regions import model
        from tests.test_result_validation_engineering import FIRST, records
        data = model({}, {})
        saved = records(data, {0: FIRST, 1: FIRST})
        ValidateProjectResults().run(data, saved)
        after = copy.deepcopy(data)
        after.struts[0]["StrutID"] = "S0A"
        after.member_elevations["struts"]["S0A"] = after.member_elevations["struts"].pop("S0")
        with patch.object(support, "evaluate_single_support", side_effect=AssertionError("rename evaluated")):
            current, statuses, removed = stage_history_input_change(
                data, after, saved, rename=("struts", "S0", "S0A"), comparison_before=after)
        combo = current.current_validation["combination"]
        self.assertEqual(combo["state"], "failed")
        self.assertIn("S0A／S1 Jack", combo["reason"])
        self.assertNotIn("S0／S1 Jack", combo["reason"])
        self.assertEqual(combo["issues"][0]["facts"]["first_member_id"], "S0A")
        self.assertFalse(statuses or removed)
        self.assertEqual(current.current_validation["proof"], validation_proof(after, current.enable_history()))

    def test_real_deletion_removes_only_deleted_member_and_prunes_batch_links(self):
        data = project()
        for row in data.struts[:2]:
            row["SharedLayoutGroup"] = "G"
        saved = results(data)
        saved.enable_history()
        before = copy.deepcopy(saved)
        after = copy.deepcopy(data)
        after.struts.pop(0)
        after.member_elevations["struts"].pop("S1")
        current, statuses, deleted = stage_history_input_change(data, after, saved)
        self.assertEqual(saved, before)
        self.assertTrue(deleted)
        self.assertTrue(statuses)
        self.assertFalse(any(record.member_id == "S1" for record in current.plan_records.values()))
        self.assertTrue(any(record.member_id == "S2" for record in current.plan_records.values()))
        self.assertEqual({key for batch in current.batches.values() for key in batch.plan_ids}, set(current.plan_records))

    def test_material_and_zone_changes_only_pending_not_revalidated_or_split(self):
        fixture = material_fixtures.SupportDesignMaterialChangesTests()
        fixture.setUp()
        fixture.results.enable_history()
        original = copy.deepcopy(fixture.results)
        settings = replace(fixture.settings, forms=(replace(fixture.settings.forms[0], material_spec="乙"),),
                           zones=(*fixture.settings.zones, DesignZone("Z2", "B區", "T1")))
        with patch.object(support, "validate_support_layout", side_effect=AssertionError("material issue evaluator")), \
             patch.object(support, "evaluate_single_support", side_effect=AssertionError("layout evaluator")):
            prepared = SupportDesignEditing().prepare(fixture.data, fixture.results, SupportDesignEditRequest(
                support_design_baseline(fixture.data, fixture.results), settings, {"S1": "Z2"}))
        current = prepared.project_results
        self.assertEqual(current.plan_records, original.plan_records)
        self.assertEqual(current.batches, original.batches)
        self.assertEqual(current.selected_plan_ids, original.selected_plan_ids)
        self.assertTrue(prepared.has_result_effects)
        self.assertNotIn("retained_design_source", str(current.to_payload([])))
        ValidateProjectResults().run(prepared.project_data, current)
        self.assertTrue(any(issue["code"] == "invalid_steel_length" for value in current.current_validation["plans"].values() for issue in value["issues"]))

    def test_delete_cancel_keeps_all_history_selection_time_and_cache(self):
        app = waler_fixtures.WalerGlobalApplyTests().make_app()
        app._confirm_engineering_impact = Mock(return_value=False)
        app.solver_memory, app.support_candidate_cache = {"old": 1}, {"old": 2}
        before = copy.deepcopy(app._project_results)
        input_before = copy.deepcopy(app.project_data)
        self.assertFalse(app._delete_engineering_member("struts", 0))
        self.assertEqual(app._project_results, before)
        self.assertEqual(app.project_data.__dict__, input_before.__dict__)
        self.assertEqual(app.solver_memory, {"old": 1})
        self.assertEqual(app.support_candidate_cache, {"old": 2})
        app._schedule_result_validation.assert_not_called()

    def test_delete_reconfirms_new_target_history_and_keeps_unrelated_records(self):
        app = waler_fixtures.WalerGlobalApplyTests().make_app()
        app._refresh_tree, app._update_material_summary, app._update_window_title = Mock(), Mock(), Mock()
        messages = []
        def confirm(message):
            messages.append(message)
            if len(messages) == 1:
                app._project_results.adopt_batch([{"member_kind": "support", "member_id": "S1", "pieces": [("steel", 5000)]}],
                                                 source="single-support", event_id="during-confirmation")
            return True
        app._confirm_engineering_impact = confirm
        self.assertTrue(app._delete_engineering_member("struts", 0))
        self.assertEqual(len(messages), 2)
        self.assertIn("全部 2 個歷史方案", messages[1])
        self.assertFalse(app.project_data.struts)
        self.assertFalse(any(record.member_kind == "support" for record in app._project_results.plan_records.values()))
        self.assertTrue(any(record.member_kind == "waler" for record in app._project_results.plan_records.values()))
        self.assertFalse(app.solver_memory)
        self.assertFalse(app.support_candidate_cache)
        app._schedule_result_validation.assert_not_called()


if __name__ == "__main__":
    unittest.main()
