"""Structural integrity stays strict without imposing current engineering."""

import copy
import unittest

from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.support_result_contract import validate_support_result_contract
from tests.test_result_history_legacy_fixtures import legacy_project


class ResultHistoryContractTests(unittest.TestCase):
    def test_old_shared_layout_survives_current_group_piles_count_and_required_changes(self):
        old = legacy_project("shared_split")
        model = ProjectResultModel.from_payload(old["result"])
        model.enable_history()
        current = copy.deepcopy(old["input_data"])
        for row in current["struts"]:
            row.update(SharedLayoutGroup="other", ColumnPositions="123,456", JackCount=2,
                       RequiredJoints=[{"position": 7777, "jack_side": "inside"}])
        validate_support_result_contract(current, model.to_payload([]))
        model.delete_member_history("support", "S1")
        current["struts"] = [row for row in current["struts"] if row["StrutID"] != "S1"]
        validate_support_result_contract(current, model.to_payload([]))
        self.assertEqual({record.member_id for record in model.plan_records.values()}, {"S2", "S3"})

    def test_missing_owner_or_corrupt_reference_still_rejects(self):
        old = legacy_project("shared_split")
        model = ProjectResultModel.from_payload(old["result"])
        model.enable_history()
        current = copy.deepcopy(old["input_data"])
        current["struts"].pop()
        with self.assertRaisesRegex(ValueError, "不存在"):
            validate_support_result_contract(current, model.to_payload([]))
        payload = model.to_payload([])
        key = next(iter(payload["plan_records"]))
        payload["plan_records"][key]["pieces"][0][1] = float("nan")
        with self.assertRaises(ValueError):
            validate_support_result_contract(old["input_data"], payload)


if __name__ == "__main__":
    unittest.main()
