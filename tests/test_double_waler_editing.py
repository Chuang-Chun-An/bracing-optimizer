from copy import deepcopy
import unittest

from bracing_optimizer.application.manual_result_history import stage_waler_history_edit
from bracing_optimizer.application.plan_editing import WalerPlanEditing
from tests.test_double_waler_results import pair_candidate
from tests import test_double_waler_groups as group_fixtures
from bracing_optimizer.application.project_results import ProjectResultModel


class DoubleWalerEditingTests(unittest.TestCase):
    def setUp(self):
        self.data, payload = pair_candidate()
        self.results = ProjectResultModel().stage_single_waler_result(payload, self.data.walers,
                                                                    project_data=self.data).project_results
        self.results.refresh_history_projection(self.data)
        self.key = self.results.selected_plan_ids["waler", "W1"]

    def editor(self, data=None, results=None):
        return WalerPlanEditing(self.data if data is None else data,
                                project_results=self.results if results is None else results)

    def own(self, model=None):
        return (model or self.results).history_items(self.data)[self.key]["result"]

    def test_draft_recalculates_both_own_gaps_and_confirm_overwrites_same_two_plans(self):
        before_ids = set(self.results.plan_records)
        selected = dict(self.results.selected_plan_ids)
        draft = self.editor().stage_edit(self.own(), (4000, 8000, 8000), result_id=self.key)
        self.assertEqual(len(draft.paired_results), 2)
        self.assertEqual(sorted(result["selected_plan"]["gap"] for _, result in draft.paired_results), [0, 5])
        saved = stage_waler_history_edit(self.data, self.results, self.key, draft)
        self.assertTrue(saved.changed)
        self.assertEqual(set(saved.project_results.plan_records), before_ids)
        self.assertEqual(len(saved.project_results.batches), 1)
        self.assertEqual(saved.project_results.selected_plan_ids, selected)
        self.assertTrue(all(record.origin == "manual" and record.revision == 2
                            for record in saved.project_results.plan_records.values()))
        self.assertEqual(self.results.plan_records[self.key].revision, 1)
        self.assertEqual(saved.project_results.current_validation["combination"]["state"], "pending")

    def test_same_order_is_noop_without_changing_history_or_selection(self):
        before = deepcopy(self.results.enable_history().to_data())
        draft = self.editor().stage_edit(self.own(), (6000, 6000, 8000), result_id=self.key)
        self.assertFalse(draft.changed)
        saved = stage_waler_history_edit(self.data, self.results, self.key, draft)
        self.assertFalse(saved.changed)
        self.assertEqual(self.results.enable_history().to_data(), before)

    def test_partner_history_change_stales_baseline_and_refuses_both_updates(self):
        editor = self.editor()
        baseline = editor.semantic_baseline(self.key, self.own())
        draft = editor.stage_edit(self.own(), (4000, 8000, 8000), result_id=self.key)
        partner = self.results.selected_plan_ids["waler", "W2"]
        self.results.overwrite_plan(partner, [("steel", 10000), ("steel", 10000)])
        self.assertFalse(self.editor().semantic_baseline_matches(self.key, self.own(), baseline))
        before = deepcopy(self.results.enable_history().to_data())
        with self.assertRaises(ValueError):
            stage_waler_history_edit(self.data, self.results, self.key, draft)
        self.assertEqual(self.results.enable_history().to_data(), before)

    def test_main_mixed_direction_blocks_even_invalid_draft_save(self):
        draft = self.editor().stage_edit(self.own(), (3000, 7000, 10000), result_id=self.key)
        before = deepcopy(self.results.enable_history().to_data())
        row = self.data.walers[1]
        row["StartX"], row["EndX"] = row["EndX"], row["StartX"]
        with self.assertRaises(ValueError):
            stage_waler_history_edit(self.data, self.results, self.key, draft)
        self.assertEqual(self.results.enable_history().to_data(), before)

    def test_invalid_partner_uses_own_forbidden_points_and_can_be_saved_as_invalid(self):
        helper = group_fixtures.DoubleWalerGroupTests()
        helper.add_strut(self.data, "W2")
        self.data.struts[0]["StartX"] = self.data.struts[0]["EndX"] = 6000.
        editor = self.editor()
        draft = editor.stage_edit(self.own(), (6000, 8000, 6000), result_id=self.key)
        by_id = {result["waler_id"]: result for _, result in draft.paired_results}
        self.assertEqual(by_id["W1"]["forbidden_points"], [])
        self.assertEqual(by_id["W2"]["forbidden_points"], [6000])
        self.assertTrue(by_id["W1"]["selected_plan"]["valid"])
        self.assertFalse(draft.plan["valid"])
        saved = stage_waler_history_edit(self.data, self.results, self.key, draft)
        self.assertTrue(saved.changed)
        self.assertEqual(saved.project_results.current_validation["plans"][self.key]["state"], "passed")
        partner = self.results.selected_plan_ids["waler", "W2"]
        self.assertEqual(saved.project_results.current_validation["plans"][partner]["state"], "failed")

    def test_visibility_and_time_do_not_stale_partner_baseline(self):
        baseline = self.editor().semantic_baseline(self.key, self.own())
        self.results.last_calculated_time = "2000-01-01T00:00:00"
        self.assertTrue(self.editor().semantic_baseline_matches(self.key, self.own(), baseline))


if __name__ == "__main__":
    unittest.main()
