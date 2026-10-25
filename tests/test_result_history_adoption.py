"""Calculation-entry coordination and history append invariants."""

import copy
import unittest

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel
from tests.test_result_history import layout
from tests import test_waler_global_apply as waler_fixtures


def solution(identifier="S1"):
    config = support.SupportConfig(identifier, 10000, [], [], 1, (1,))
    plan = support.evaluate_single_support(config, [("steel", 4000), ("jack", 600), ("shim", 300), ("steel", 5000)])
    return support.GlobalSolution([plan], plan.score, plan.valid)


class ResultHistoryAdoptionTests(unittest.TestCase):
    def test_zone_runs_keep_all_versions_and_other_zone_selection(self):
        result = ProjectResultModel()
        result.adopt_batch([layout("OTHER")], source="zone-support", event_id="other-zone")
        other = result.selected_plan_ids[("support", "OTHER")]
        for event in ("zone-1", "zone-2"):
            self.assertTrue(result.store_item("Z1", "support", solution(), adoption_event_id=event))
            self.assertEqual(result.selected_plan_ids[("support", "OTHER")], other)
        self.assertEqual(len(result.plan_records), 3)
        self.assertEqual(len(result.batches), 3)
        before = copy.deepcopy(result)
        self.assertFalse(result.store_item("Z1", "support", solution(), adoption_event_id="zone-2"))
        self.assertEqual(result, before)

    def test_main_zone_adoption_schedules_one_validation_and_no_empty_results(self):
        app = waler_fixtures.WalerGlobalApplyTests().make_app()
        app._store_support_solution("Z1", solution(), adoption_event_id="zone-1")
        app._schedule_result_validation.assert_called_once()
        count = len(app._project_results.plan_records)
        app._store_support_solution("Z1", solution(), adoption_event_id="zone-1")
        app._schedule_result_validation.assert_called_once()
        self.assertEqual(len(app._project_results.plan_records), count)
        self.assertFalse(app._store_result_item("Z1", "support", support.GlobalSolution([], 0, False), adoption_event_id="empty"))
        app._schedule_result_validation.assert_called_once()

    def test_failed_legacy_to_history_adoption_keeps_original_format_and_metadata(self):
        result = waler_fixtures.WalerGlobalApplyTests().make_app()._project_results
        before = copy.deepcopy(result)
        with self.assertRaises(ValueError):
            result.adopt_batch([layout(pieces=[("steel", float("nan"))])], source="single-support", event_id="bad")
        self.assertEqual(result, before)


if __name__ == "__main__":
    unittest.main()
