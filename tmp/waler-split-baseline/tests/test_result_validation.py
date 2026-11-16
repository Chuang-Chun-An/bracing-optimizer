"""Validation publication is atomic and rejects late worker results."""

import copy
import unittest

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_validation import ValidateProjectResults, ensure_validation_fresh
from tests.test_result_history import layout


def passed(*_args):
    return {"state": "passed", "issues": [], "reason": ""}


class ResultValidationPublicationTests(unittest.TestCase):
    def make(self):
        results = ProjectResultModel()
        results.adopt_batch([layout(), layout("S2")], source="zone-support", event_id="first")
        data = ProjectDataModel()
        return data, results, ValidateProjectResults(plan_validator=passed, combination_validator=passed)

    def test_complete_publication_preserves_layouts_selection_batches_and_time(self):
        data, results, use_case = self.make()
        before = (results.plan_records, results.batches, results.selected_plan_ids, results.last_calculated_time)
        self.assertTrue(use_case.run(data, results))
        self.assertEqual(results.current_validation["combination"]["state"], "passed")
        self.assertEqual((results.plan_records, results.batches, results.selected_plan_ids, results.last_calculated_time), before)
        self.assertTrue(ensure_validation_fresh(data, results))

    def test_selection_input_deletion_and_overwrite_reject_old_worker(self):
        for mutation in (lambda d, r: r.select_plan("support", "S1", None),
                         lambda d, r: d.inventory.append({"Spec": "new"}),
                         lambda d, r: r.delete_member_history("support", "S1"),
                         lambda d, r: r.overwrite_plan(r.selected_plan_ids[("support", "S1")], [("steel", 6000)])):
            with self.subTest(mutation=mutation):
                data, results, use_case = self.make()
                outcome = use_case.evaluate(use_case.snapshot(data, results))
                mutation(data, results)
                before = copy.deepcopy(results)
                self.assertFalse(use_case.commit(data, results, outcome))
                self.assertEqual(results, before)

    def test_failure_does_not_publish_a_partial_green_or_rollback_adoption(self):
        data, results, _ = self.make()
        def evaluator(_data, record):
            if record.member_id == "S2":
                raise RuntimeError("evaluation failed")
            return passed()
        use_case = ValidateProjectResults(plan_validator=evaluator, combination_validator=passed)
        before = copy.deepcopy(results)
        with self.assertRaises(RuntimeError):
            use_case.run(data, results)
        self.assertEqual(results, before)
        self.assertEqual(len(results.plan_records), 2)
        self.assertEqual(results.current_validation["combination"]["state"], "pending")

    def test_stale_proof_is_pending_without_evaluating(self):
        data, results, use_case = self.make()
        use_case.run(data, results)
        data.inventory.append({"Spec": "new"})
        self.assertFalse(ensure_validation_fresh(data, results))
        self.assertEqual(results.current_validation["combination"]["state"], "pending")
        self.assertTrue(all(value["state"] == "pending" for value in results.current_validation["plans"].values()))

    def test_input_snapshot_cannot_be_changed_by_later_edits(self):
        data, results, use_case = self.make()
        snapshot = use_case.snapshot(data, results)
        data.inventory.append({"Spec": "new"})
        self.assertFalse(snapshot.project_data.inventory)
        self.assertFalse(use_case.commit(data, results, use_case.evaluate(snapshot)))

    def test_selection_change_does_not_expire_single_plan_verdicts(self):
        data, results, use_case = self.make()
        use_case.run(data, results)
        results.select_plan("support", "S1", None)
        self.assertFalse(ensure_validation_fresh(data, results))
        self.assertTrue(all(value["state"] == "passed" for value in results.current_validation["plans"].values()))
        self.assertEqual(results.current_validation["combination"]["state"], "pending")

    def test_old_rule_proof_is_pending_but_unknown_signature_format_rejects(self):
        data, results, use_case = self.make()
        use_case.run(data, results)
        value = results.current_validation
        value["proof"]["rule_version"] = "older-supported-rule"
        results.enable_history().replace_validation(value)
        self.assertFalse(ensure_validation_fresh(data, results))
        self.assertEqual(results.current_validation["combination"]["state"], "pending")
        use_case.run(data, results)
        value = results.current_validation
        value["proof"]["format_version"] = 2
        with self.assertRaises(ValueError):
            results.enable_history().replace_validation(value)


if __name__ == "__main__":
    unittest.main()
