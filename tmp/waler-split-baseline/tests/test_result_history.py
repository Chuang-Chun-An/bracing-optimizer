"""User-visible history invariants, independent of container layout."""

import copy
import unittest
from unittest.mock import patch

from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_history import ResultHistory
from tests.test_result_history_legacy_fixtures import legacy_project


def layout(identifier="S1", pieces=None, **extra):
    return {"member_kind": "support", "member_id": identifier,
            "pieces": pieces or [("steel", 3000), ("jack", 600), ("shim", 300)], **extra}


class ResultHistoryTests(unittest.TestCase):
    def test_split_legacy_sources_normalize_once_and_projection_is_detached(self):
        model = ProjectResultModel.from_payload(legacy_project("shared_split")["result"])
        model.enable_history()
        self.assertEqual(len(model.plan_records), 6)
        self.assertEqual(len(model.batches), 2)
        self.assertEqual(len(model.selected_plan_ids), 2)  # S2 was explicitly unchecked.
        before = copy.deepcopy(model.plan_records)
        for item in model.result_items.values():
            item["result"].plans[0].pieces.clear()
            item["support_visibility"].clear()
        self.assertEqual(model.plan_records, before)
        self.assertEqual(len(model.selected_plan_ids), 2)
        with self.assertRaises(TypeError):
            model.result_items["other"] = {}
        with self.assertRaises(ValueError):
            model.result_items = {}
        self.assertFalse(model._legacy_result_items)

    def test_waler_projection_keeps_actual_tail_and_manual_identity(self):
        model = ProjectResultModel({"W1-方案1": {"type": "waler", "visible": True, "result": {
            "waler_id": "W1", "manual_modified": True, "selected_plan": {
                "pieces": [["steel", 8000], ["steel", 8000], ["shim", 300]], "tail_adjustment": 300,
                "valid": True, "gap": 150}}}})
        model.enable_history()
        record = next(iter(model.plan_records.values()))
        item = next(iter(model.result_items.values()))
        self.assertEqual(record.pieces[-1], ("shim", 300))
        self.assertEqual(item["result"]["selected_plan"]["tail_adjustment"], 300)
        self.assertEqual(item["result"]["selected_plan"]["segments"], [8000, 8000])
        self.assertEqual(record.origin, "manual")
        self.assertEqual(item["current_validation"]["state"], "pending")
        self.assertNotIn("valid", record.calculation["waler_plan"])
        payload = model.to_payload([])
        self.assertNotIn("best_solution", payload)
        self.assertNotIn("retained_design_source", str(payload))
        restored = ProjectResultModel.from_payload(payload)
        self.assertEqual(restored.plan_records, model.plan_records)
        self.assertEqual(restored.selected_plan_ids, model.selected_plan_ids)

    def test_every_new_event_keeps_history_and_selects_covered_members(self):
        model = ProjectResultModel()
        first = model.adopt_batch([layout(), layout("S2")], source="zone-support", event_id="zone-1")
        previous = model.selected_plan_ids
        second = model.adopt_batch([layout()], source="single-support", event_id="single-1")
        self.assertNotEqual(first, second)
        self.assertEqual(len(model.plan_records), 3)
        self.assertNotEqual(model.selected_plan_ids[("support", "S1")], previous[("support", "S1")])
        self.assertEqual(model.selected_plan_ids[("support", "S2")], previous[("support", "S2")])
        snapshot = copy.deepcopy(model)
        self.assertEqual(model.adopt_batch([layout()], source="single-support", event_id="single-1"), second)
        self.assertEqual(model.plan_records, snapshot.plan_records)
        self.assertEqual(model.batches, snapshot.batches)

    def test_bad_batch_does_not_leave_partial_history_or_selection(self):
        history = ResultHistory()
        history.adopt([layout()], source="single-support", event_id="first")
        before = history.to_data()
        with self.assertRaises(ValueError):
            history.adopt([layout("S2"), layout("S3", pieces=[("steel", float("nan"))])], source="zone-support", event_id="bad")
        self.assertEqual(history.to_data(), before)
        batch_id = next(iter(history.batches))
        with patch("bracing_optimizer.application.result_history.uuid4", return_value=batch_id):
            with self.assertRaises(ValueError):
                history.adopt([layout("S2")], source="single-support", event_id="collision")
        self.assertEqual(history.to_data(), before)
        with self.assertRaises(ValueError):
            history.adopt([layout("S2"), layout("S2")], source="zone-support", event_id="bad")
        self.assertEqual(history.to_data(), before)

    def test_manual_overwrite_is_same_history_and_keeps_selection(self):
        history = ResultHistory()
        batch = history.adopt([layout(), layout("S2")], source="zone-support", event_id="first")
        old = history.selected_plan_ids[("support", "S1")]
        history.adopt([layout()], source="single-support", event_id="second")
        selected = history.selected_plan_ids
        count = len(history.batches)
        self.assertTrue(history.overwrite(old, [("steel", 4000), ("jack", 600), ("shim", 300)]))
        self.assertEqual(history.selected_plan_ids, selected)
        self.assertEqual(history.plan_records[old].batch_id, batch)
        self.assertEqual(history.plan_records[old].origin, "manual")
        self.assertEqual(len(history.batches), count)
        history.select_batch(batch)
        self.assertEqual(history.selected_plan_ids[("support", "S1")], old)
        self.assertEqual(history.plan_records[old].pieces[0], ("steel", 4000))
        self.assertFalse(history.overwrite(old, history.plan_records[old].pieces))

    def test_select_zero_or_one_rejects_foreign_plan_atomically(self):
        history = ResultHistory()
        history.adopt([layout(), layout("S2")], source="zone-support", event_id="first")
        selected = history.selected_plan_ids
        before = history.to_data()
        with self.assertRaises(ValueError):
            history.select(("support", "S2"), selected[("support", "S1")])
        self.assertEqual(history.to_data(), before)
        self.assertTrue(history.select(("support", "S1"), None))
        self.assertNotIn(("support", "S1"), history.selected_plan_ids)
        self.assertEqual(history.current_validation["combination"]["state"], "pending")

    def test_delete_one_lane_keeps_partner_and_prunes_empty_batches(self):
        history = ResultHistory()
        batch = history.adopt([layout(), layout("S2")], source="single-support", event_id="shared")
        old = history.selected_plan_ids[("support", "S1")]
        history.adopt([layout()], source="single-support", event_id="second")
        history.delete_member(("support", "S1"))
        self.assertEqual(len(history.batches), 1)
        self.assertEqual(len(history.batches[batch].plan_ids), 1)
        self.assertEqual({plan.member_id for plan in history.plan_records.values()}, {"S2"})
        history.adopt([layout()], source="single-support", event_id="recreated")
        self.assertNotEqual(history.selected_plan_ids[("support", "S1")], old)

    def test_roundtrip_does_not_require_historical_context_to_match_current_owner(self):
        history = ResultHistory()
        history.adopt([layout(calculation={"pile_centers": [1234], "shared_layout_group": "old-group", "jack_count": 9})], source="single-support", event_id="first")
        data = history.to_data()
        restored = ResultHistory.from_data(data, owners=[("support", "S1")])
        self.assertEqual(restored.to_data(), data)
        data["current_validation"]["plans"].clear()
        self.assertTrue(history.current_validation["plans"])
        plans = history.plan_records
        plans.clear()
        self.assertTrue(history.plan_records)

    def test_corrupt_references_ids_owner_and_layout_are_rejected(self):
        history = ResultHistory()
        batch = history.adopt([layout()], source="single-support", event_id="first")
        plan_id = history.selected_plan_ids[("support", "S1")]
        def corrupt(change):
            data = history.to_data()
            change(data)
            with self.assertRaises(ValueError):
                ResultHistory.from_data(data, owners=[("support", "S1")])
        corrupt(lambda d: d["selected_plan_ids"].append(copy.deepcopy(d["selected_plan_ids"][0])))
        corrupt(lambda d: d["selected_plan_ids"][0].update(plan_id="unknown"))
        corrupt(lambda d: d["batches"][batch]["plan_ids"].append("unknown"))
        corrupt(lambda d: d["plan_records"][plan_id].update(member_id="unknown"))
        corrupt(lambda d: d["plan_records"][plan_id].update(plan_id="duplicate"))
        corrupt(lambda d: d["plan_records"][plan_id].update(pieces=[["steel", True]]))
        corrupt(lambda d: d["plan_records"][plan_id].update(pieces=[["steel", float("nan")]]))
        corrupt(lambda d: d["plan_records"][plan_id]["calculation"].update(pieces=[["steel", 4000]]))
        corrupt(lambda d: d["current_validation"]["plans"][plan_id].update(jack_placements=[{"piece_index": 9, "center": 3300}]))
        corrupt(lambda d: d["current_validation"]["plans"][plan_id].update(jack_placements=[{"piece_index": 1, "center": 3301}]))


if __name__ == "__main__":
    unittest.main()
