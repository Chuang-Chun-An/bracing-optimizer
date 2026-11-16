"""Frozen pre-migration inputs, independent of future editing implementations."""

import json
from pathlib import Path
import unittest

from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer


FIXTURES = Path(__file__).parent / "fixtures" / "result_history"


def legacy_project(name: str) -> dict:
    return json.loads((FIXTURES / f"schema4_{name}.json").read_text(encoding="utf-8"))


class LegacyResultHistoryFixtureTests(unittest.TestCase):
    def test_material_problem_keeps_all_versions_and_origins(self):
        payload = legacy_project("material_issues")
        ProjectSerializer.validate_for_load(payload)
        self.assertEqual(payload["schema_version"], 4)
        self.assertEqual(payload["support_design_settings"]["format_version"], 1)
        items = payload["result"]["best_solution"]["result_items"]
        self.assertEqual(len(items), 2)
        self.assertEqual(sum(len(item["result"]["plans"]) for item in items), 6)
        self.assertTrue(any(not item["visible"] for item in items))
        self.assertTrue(any("manual" in item["lifecycle"]["support_plan_origins"].values() for item in items))
        for item in items:
            for plan in item["result"]["plans"]:
                self.assertIn("invalid_steel_length", {issue["code"] for issue in plan["validation_issues"]})

    def test_split_sources_span_scopes_without_combining_candidates(self):
        payload = legacy_project("shared_split")
        ProjectSerializer.validate_for_load(payload)
        items = payload["result"]["best_solution"]["result_items"]
        self.assertEqual(len(items), 4)
        cohorts = {}
        for item in items:
            source = item["retained_design_source"]
            self.assertEqual(source["format_version"], 1)
            cohorts.setdefault(source["set_id"], []).append(item)
        self.assertEqual(len(cohorts), 2)
        for containers in cohorts.values():
            self.assertEqual(len({item["lifecycle"]["scope_key"] for item in containers}), 2)
            members = [plan["support_id"] for item in containers for plan in item["result"]["plans"]]
            self.assertCountEqual(members, ["S1", "S2", "S3"])


if __name__ == "__main__":
    unittest.main()
