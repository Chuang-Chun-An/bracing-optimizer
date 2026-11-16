from copy import deepcopy
import unittest

from bracing_optimizer.application.project_service import ProjectService
from bracing_optimizer.infrastructure.project_persistence import (
    PROJECT_SCHEMA_VERSION, ProjectSerializer, ProjectPersistenceError,
)
from tests.test_project_persistence import payload
from tests.test_double_waler_groups import paired_project


class DoubleWalerSchemaTests(unittest.TestCase):
    def test_current_version_is_six_and_known_legacy_rows_gain_only_empty_group(self):
        self.assertEqual(PROJECT_SCHEMA_VERSION, 6)
        for version in (3, 4, 5):
            raw = payload()
            raw["schema_version"] = version
            raw["input_data"]["walers"][0].pop("SharedLayoutGroup")
            before = deepcopy(raw)
            prepared = ProjectSerializer.prepare_for_load(raw)
            self.assertEqual(prepared["input_data"]["walers"][0]["SharedLayoutGroup"], "")
            self.assertEqual(raw, before)

    def test_present_group_is_preserved_on_known_legacy_and_current_versions(self):
        for version in (3, 4, 5, 6):
            raw = payload()
            raw["schema_version"] = version
            raw["input_data"]["walers"][0]["SharedLayoutGroup"] = "custom"
            self.assertEqual(ProjectSerializer.prepare_for_load(raw)["input_data"]["walers"][0]["SharedLayoutGroup"], "custom")

    def test_current_missing_group_and_bad_types_are_rejected(self):
        for version in (3, 4, 5, 6):
            for value in (None, True, 1, [], {}):
                raw = payload()
                raw["schema_version"] = version
                raw["input_data"]["walers"][0]["SharedLayoutGroup"] = value
                with self.subTest(version=version, value=value), self.assertRaises(ProjectPersistenceError):
                    ProjectSerializer.prepare_for_load(raw)
        raw = payload()
        raw["schema_version"] = 6
        raw["input_data"]["walers"][0].pop("SharedLayoutGroup")
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.prepare_for_load(raw)

    def test_adapter_does_not_repair_other_fields_or_unknown_versions(self):
        for version in (None, 1, 2, 4, 5, 6, 7, True):
            raw = payload()
            if version is None:
                raw.pop("schema_version")
            else:
                raw["schema_version"] = version
            raw["input_data"]["walers"][0].pop("SharedLayoutGroup")
            if version in (4, 5):
                raw["input_data"]["walers"][0].pop("Remark")
            with self.subTest(version=version), self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.prepare_for_load(raw)

    def test_schema_six_manual_pair_hydrates_without_dxf_or_search(self):
        raw = payload()
        raw["schema_version"] = 6
        data = paired_project()
        raw["input_data"] = data.to_case_data()
        raw["member_elevations"] = data.member_elevations
        hydrated = ProjectService().hydrate_project(ProjectSerializer.prepare_for_load(raw))
        self.assertEqual([row["SharedLayoutGroup"] for row in hydrated.project_data.walers], ["G1", "G1"])
        self.assertEqual(hydrated.project_data.member_elevations, data.member_elevations)


if __name__ == "__main__":
    unittest.main()
