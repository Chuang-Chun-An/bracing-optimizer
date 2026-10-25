from tests.elevation_fixtures import same_plane_project
import copy
import unittest

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_validation import ProjectDataValidator


def support_project() -> ProjectDataModel:
    return same_plane_project(struts=[dict(
        StrutID="S1", StartX=0, StartY=0, EndX=10000, EndY=0,
        Zoning="Z1", ColumnPositions="5000",
    ), dict(
        StrutID="S2", StartX=0, StartY=1000, EndX=10000, EndY=1000,
        Zoning="Z1", ColumnPositions="5000",
    )])


class ProjectValidationRuleTests(unittest.TestCase):
    def test_shared_count_and_full_target_multiset_must_match(self):
        for count, targets in ((2, [2, 2]), (1, [1])):
            with self.subTest(count=count, targets=targets):
                model = support_project()
                for row in model.struts:
                    row["SharedLayoutGroup"] = "G1"
                model.struts[1].update(JackCount=count, TargetJackRegions=targets)
                before = copy.deepcopy(model.to_case_data())
                report = ProjectDataValidator().validate(model)
                conflicts = [item for item in report.errors if "JackCount 與" in item.message]
                self.assertFalse(report.valid)
                self.assertEqual({item.row_index for item in conflicts}, {1, 2})
                self.assertTrue(all(item.field == "SharedLayoutGroup" for item in conflicts))
                self.assertEqual(before, model.to_case_data())

    def test_matching_repeated_targets_and_ordinary_mixed_settings_are_valid(self):
        model = support_project()
        model.struts[1].update(JackCount=2, TargetJackRegions=[2, 2])
        self.assertTrue(ProjectDataValidator().validate(model).valid)
        for row in model.struts:
            row.update(SharedLayoutGroup="G1", JackCount=2, TargetJackRegions=[2, 2])
        self.assertTrue(ProjectDataValidator().validate(model).valid)

    def test_invalid_individual_jack_settings_do_not_raise_or_hide_row_issue(self):
        model = support_project()
        for row in model.struts:
            row["SharedLayoutGroup"] = "G1"
        model.struts[1]["JackCount"] = True
        report = ProjectDataValidator().validate(model)
        self.assertFalse(report.valid)
        self.assertTrue(any(item.row_index == 2 and "JackCount" in item.message for item in report.errors))
        self.assertFalse(any("JackCount 與" in item.message for item in report.errors))

    def test_inventory_rejects_fractional_boolean_nonfinite_and_invalid_bounds(self):
        for field, bad in (
            ("Length", 6000.4), ("Qty", 1.5),
            ("Length", True), ("Qty", False),
            ("Length", "NaN"), ("Qty", float("inf")),
            ("Length", 0), ("Length", -1), ("Qty", -1),
        ):
            with self.subTest(field=field, value=bad):
                model = same_plane_project(inventory=[dict(
                    ItemCode="X", Spec="H350x350", Usage="支撐", Length=6000, Qty=1,
                )])
                model.inventory[0][field] = bad
                before = copy.deepcopy(model.to_case_data())
                report = ProjectDataValidator().validate(model)
                self.assertFalse(report.valid)
                self.assertTrue(any(item.table == "inventory" and item.row_index == 1
                                    and item.field == field for item in report.errors))
                self.assertEqual(before, model.to_case_data())

    def test_inventory_accepts_integer_valued_numbers_and_zero_quantity(self):
        for length, qty in ((6000, 0), (6000.0, 2.0), ("6000.0", "0")):
            with self.subTest(length=length, qty=qty):
                model = same_plane_project(inventory=[dict(
                    ItemCode="X", Spec="H350x350", Usage="支撐", Length=length, Qty=qty,
                )])
                report = ProjectDataValidator().validate(model)
                self.assertTrue(report.valid, [item.message for item in report.errors])


if __name__ == "__main__":
    unittest.main()
