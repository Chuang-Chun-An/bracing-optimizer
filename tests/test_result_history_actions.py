"""Selections and entry order share one current combination and never re-search."""
import copy
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_validation import ValidateProjectResults
from tests import test_project_state_transactions as app_fixtures
from tests.test_engineering_input_change_impact import project
from tests.test_engineering_result_changes import results
from tests.test_result_validation_engineering import FIRST, SECOND
from tests.test_support_common_regions import model


class ResultHistoryActionsTests(unittest.TestCase):
    def app(self):
        app = app_fixtures.ProjectStateTransactionFixture().build_app()
        app.project_data = project()
        app._project_results = results(app.project_data)
        app._project_results.enable_history()
        app._project_results.refresh_history_projection(app.project_data)
        app._project_after_commit = Mock()
        return app

    def test_repeated_selection_preserves_single_verdicts_and_only_marks_combination(self):
        app = self.app()
        results = app._project_results
        ValidateProjectResults().run(app.project_data, results)
        singles = results.current_validation["plans"]
        count, batches = len(results.plan_records), results.batches
        key = next(key for key, record in results.plan_records.items() if record.member == ("support", "S1"))
        with patch.object(ValidateProjectResults, "evaluate", side_effect=AssertionError("selection evaluated")):
            for _ in range(3):
                app._select_history_plan(key)
        current = app._project_results
        self.assertEqual(current.current_validation["plans"], singles)
        self.assertEqual(current.current_validation["combination"]["state"], "pending")
        self.assertEqual(current.selected_plan_ids[("support", "S1")], key)
        self.assertEqual(len(current.plan_records), count)
        self.assertEqual(current.batches, batches)
        app._schedule_result_validation.assert_not_called()

    def test_batch_selection_keeps_other_members_and_uses_current_manual_content(self):
        app = self.app()
        results = app._project_results
        batch = next(batch for batch in results.batches.values()
                     if any(results.plan_records[key].member_kind == "support" for key in batch.plan_ids))
        target = batch.plan_ids[0]
        results.overwrite_plan(target, [("steel", 4000), ("jack", 600)])
        before = results.plan_records
        outside = {ref: key for ref, key in results.selected_plan_ids.items() if ref[0] == "waler"}
        with patch.object(ValidateProjectResults, "evaluate", side_effect=AssertionError("batch evaluated")):
            app._select_history_batch(batch.batch_id)
        current = app._project_results
        self.assertTrue(all(key in current.selected_plan_ids.values() for key in batch.plan_ids))
        self.assertTrue(all(current.selected_plan_ids[ref] == key for ref, key in outside.items()))
        self.assertEqual(current.plan_records, before)
        self.assertEqual(current.plan_records[target].origin, "manual")
        self.assertEqual(current.current_validation["combination"]["state"], "pending")
        app._schedule_result_validation.assert_not_called()

    def test_selection_staging_failure_leaves_every_formal_value(self):
        app = self.app()
        before = copy.deepcopy(app._project_results.to_payload([]))
        key = next(iter(app._project_results.plan_records))
        with patch.object(app, "_stage_result_model_outcome", side_effect=RuntimeError("staging failed")):
            with self.assertRaisesRegex(RuntimeError, "staging failed"):
                app._select_history_plan(key)
        self.assertEqual(app._project_results.to_payload([]), before)
        self.assertFalse(app.project_dirty)

    def test_global_then_single_or_single_then_global_same_selected_layout_same_verdict(self):
        data = model({}, {}, {})
        outcomes = []
        for order in ("zone-first", "single-first"):
            results = ProjectResultModel()
            def adopt(ids, source, event):
                results.adopt_batch([{"member_kind": "support", "member_id": f"S{index}", "pieces": pieces}
                                     for index, pieces in ids.items()], source=source, event_id=event)
            if order == "zone-first":
                adopt({0: FIRST, 1: FIRST, 2: FIRST}, "zone-support", "zone")
                adopt({1: SECOND}, "single-support", "single")
            else:
                adopt({1: SECOND}, "single-support", "single")
                adopt({0: FIRST, 1: SECOND, 2: FIRST}, "zone-support", "zone")
            before = results.plan_records
            ValidateProjectResults().run(data, results)
            self.assertEqual(results.plan_records, before)
            outcomes.append(results.current_validation["combination"])
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertEqual(outcomes[0]["state"], "passed", outcomes[0])


if __name__ == "__main__":
    unittest.main()
