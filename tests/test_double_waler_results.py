from copy import deepcopy
from dataclasses import replace
import unittest

from bracing_optimizer.application.engineering_input_editing import EngineeringInputEditing, EngineeringEditRequest
from bracing_optimizer.application.optimize_waler_pair import build_waler_pair_input, OptimizeWalerPair, OptimizeWalerPairRequest
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_history import ResultHistory
from bracing_optimizer.application.result_validation import ValidateProjectResults
from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from tests.test_double_waler_groups import paired_project


def pair_candidate(data=None, segments=(6000, 6000, 8000), event="pair-event"):
    data = paired_project(5.) if data is None else data
    for row in data.walers:
        row["material_spec"] = ""
    context = build_waler_pair_input(data, "W1")
    ratios = MaterialRatioTargets.normalized(20, 50, 30)
    candidate = OptimizeWalerPair().evaluate_order(OptimizeWalerPairRequest(context, ratios), segments)
    plan = {**candidate.plans[0], "shared_layout_candidate": candidate.link, "shared_layout_plans": list(candidate.plans)}
    return data, {"waler_id": "W1", "selected_plan": plan, "candidate_rank": 1,
                  "adoption_event_id": event, "ratio_targets": ratios.as_dict()}


class DoubleWalerResultTests(unittest.TestCase):
    def stage(self, source=None, data=None, payload=None):
        if payload is None:
            data, payload = pair_candidate(data)
        source = ProjectResultModel() if source is None else source
        return data, source.stage_single_waler_result(payload, data.walers, project_data=data)

    def test_adopting_one_common_candidate_creates_two_plans_and_one_batch(self):
        data, staged = self.stage()
        results = staged.project_results
        self.assertEqual((len(results.plan_records), len(results.batches), len(results.selected_plan_ids)), (2, 1, 2))
        records = tuple(results.plan_records.values())
        self.assertEqual(records[0].pieces, records[1].pieces)
        self.assertEqual(records[0].calculation["shared_layout_candidate"], records[1].calculation["shared_layout_candidate"])
        self.assertTrue(all("shared_layout_plans" not in record.calculation for record in records))
        self.assertEqual(ResultHistory.from_data(results.enable_history().to_data()).plan_records, results.plan_records)
        results.refresh_history_projection(data)
        self.assertEqual(sorted(item["result"]["selected_plan"]["gap"] for item in results.result_items.values()), [0, 5])

    def test_event_replay_does_not_add_another_batch_or_history(self):
        data, payload = pair_candidate()
        first = ProjectResultModel().stage_single_waler_result(payload, data.walers, project_data=data)
        second = first.project_results.stage_single_waler_result(payload, data.walers, project_data=data)
        self.assertFalse(second.changed)
        self.assertEqual(second.project_results.plan_records, first.project_results.plan_records)

    def test_partner_stale_or_missing_plan_causes_zero_commit(self):
        data, payload = pair_candidate()
        source = ProjectResultModel()
        before = deepcopy(source.__dict__)
        for change in ("missing", "partner", "direction", "material", "group"):
            current, candidate = deepcopy(data), deepcopy(payload)
            if change == "missing":
                candidate["selected_plan"]["shared_layout_plans"].pop()
            elif change == "partner":
                current.walers[1]["StartX"] += 1.
                current.walers[1]["EndX"] += 1.
            elif change == "direction":
                current.walers[1]["StartX"], current.walers[1]["EndX"] = current.walers[1]["EndX"], current.walers[1]["StartX"]
            elif change == "material":
                current.walers[1]["material_spec"] = "H400"
            else:
                current.walers[1]["SharedLayoutGroup"] = ""
            with self.subTest(change=change), self.assertRaises(ValueError):
                source.stage_single_waler_result(candidate, current.walers, project_data=current)
            self.assertEqual(source.__dict__, before)

    def test_no_full_project_context_cannot_adopt_half_group(self):
        data, payload = pair_candidate()
        with self.assertRaises(ValueError):
            ProjectResultModel().stage_single_waler_result(payload, data.walers)

    def test_history_selection_and_deselection_use_exact_linked_partner(self):
        data, first = self.stage()
        old_keys = dict(first.project_results.selected_plan_ids)
        _, payload = pair_candidate(data, (4000, 8000, 8000), "pair-event-2")
        second = first.project_results.stage_single_waler_result(payload, data.walers, project_data=data).project_results
        self.assertEqual((len(second.plan_records), len(second.batches)), (4, 2))
        self.assertTrue(second.select_plan("waler", "W1", old_keys["waler", "W1"], project_data=data))
        self.assertEqual(second.selected_plan_ids, old_keys)
        self.assertTrue(second.select_plan("waler", "W2", None, project_data=data))
        self.assertEqual(second.selected_plan_ids, {})

    def test_orphaned_partner_link_does_not_guess_another_historical_plan(self):
        data, staged = self.stage()
        source = staged.project_results
        key = source.selected_plan_ids["waler", "W1"]
        source.delete_member_history("waler", "W2")
        before = deepcopy(source.enable_history().to_data())
        with self.assertRaises(ValueError):
            source.select_plan("waler", "W1", key, project_data=data)
        self.assertEqual(source.enable_history().to_data(), before)

    def test_rename_preserves_linked_history_and_transfers_exact_partner_identifiers(self):
        data, staged = self.stage()
        results = staged.project_results
        prepared = EngineeringInputEditing().prepare(data, results, EngineeringEditRequest(
            "walers", 0, deepcopy(data.walers[0]), {**data.walers[0], "WalerID": "W1A"}))
        self.assertEqual(set(prepared.project_results.plan_records), set(results.plan_records))
        self.assertEqual(len(prepared.project_results.batches), 1)
        self.assertTrue(all(record.calculation["shared_layout_candidate"]["member_ids"] == ["W1A", "W2"]
                            for record in prepared.project_results.plan_records.values()))

    def test_bad_link_version_and_foreign_member_rejected_without_rewriting_history(self):
        _, staged = self.stage()
        saved = staged.project_results.enable_history().to_data()
        for change in ({"version": True}, {"version": 2}, {"member_ids": ["other", "someone"]}):
            raw = deepcopy(saved)
            first = next(iter(raw["plan_records"].values()))
            first["calculation"]["shared_layout_candidate"].update(change)
            with self.assertRaises(ValueError):
                ResultHistory.from_data(raw)

    def test_old_mismatched_results_are_preserved_and_reported_by_combination_validation(self):
        data, staged = self.stage()
        results = staged.project_results
        history = results.enable_history().to_data()
        for index, record in enumerate(history["plan_records"].values()):
            record["calculation"].pop("shared_layout_candidate")
            if index == 1:
                record["pieces"] = [["steel", 4000], ["steel", 8000], ["steel", 8000]]
        results._history = ResultHistory.from_data(history)
        before = deepcopy(results.plan_records)
        ValidateProjectResults().run(data, results)
        self.assertEqual(results.plan_records, before)
        self.assertTrue(any(issue["code"] == "waler_shared_layout_mismatch"
                            for issue in results.current_validation["combination"]["issues"]))


if __name__ == "__main__":
    unittest.main()
