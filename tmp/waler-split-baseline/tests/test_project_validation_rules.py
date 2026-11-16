from tests.elevation_fixtures import same_plane_project
import copy
import unittest
from unittest.mock import patch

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


def direction_project(targets=(2,), joints=((5000, "inside"),)) -> ProjectDataModel:
    slots = [{"position": None, "jack_side": "any"} for _ in range(3)]
    for index, (position, side) in enumerate(joints):
        slots[index] = {"position": position, "jack_side": side}
    return same_plane_project(struts=[dict(
        StrutID="S5", StartX=0, StartY=0, EndX=21300, EndY=0,
        Zoning="Z1", ColumnPositions="7699.94,13599.9", JackCount=len(targets),
        TargetJackRegions=list(targets), RequiredJoints=slots,
    )])


class SupportDirectionValidationTests(unittest.TestCase):
    def directions(self, data):
        return [issue for issue in ProjectDataValidator().validate(data).errors
                if issue.field == "RequiredJoints"]

    def test_screenshot_is_a_located_read_only_basic_error_without_search(self):
        data = direction_project()
        data.struts[0]["Zoning"] = ""
        before = copy.deepcopy(data.__dict__)
        with patch("bracing_optimizer.application.solver_input_builder.SupportInputBuilder.build_zone") as build, \
                patch("bracing_optimizer.algorithms.support.preflight_required_joints") as arithmetic:
            first = ProjectDataValidator().validate(data)
            second = ProjectDataValidator().validate(data)
        self.assertFalse(first.valid)
        self.assertEqual(first, second)
        self.assertEqual(data.__dict__, before)
        issue, = first.errors
        self.assertEqual((issue.severity, issue.table, issue.row_index, issue.field),
                         ("error", "struts", 1, "RequiredJoints"))
        for text in ("S5", "斷點 1", "5000 mm", "第 1 區", "以內", "目標第 2 區", "後方"):
            self.assertIn(text, issue.message)
        build.assert_not_called()
        arithmetic.assert_not_called()

    def test_two_jacks_at_least_one_match_and_repeated_targets_are_one_error(self):
        for side in ("inside", "outside"):
            self.assertTrue(ProjectDataValidator().validate(
                direction_project((1, 3), ((10000, side),))).valid)
        issues = self.directions(direction_project((2, 2), ((2000, "inside"),)))
        self.assertEqual(len(issues), 1)
        self.assertIn("目標第 2、2 區皆位於斷點後方", issues[0].message)
        self.assertTrue(ProjectDataValidator().validate(direction_project(
            (1, 3), ((10000, "inside"), (11000, "outside")))).valid)

    def test_nonexistent_targets_remain_preparation_only_but_do_not_hide_existing_ones(self):
        from bracing_optimizer.application.project_solver_readiness import ProjectSolverReadiness
        data = direction_project((4,))
        self.assertTrue(ProjectDataValidator().validate(data).valid)
        self.assertIn("只有 1～3 區", ProjectSolverReadiness().check(data)[0].message)
        issues = self.directions(direction_project((2, 4)))
        self.assertEqual(len(issues), 1)
        self.assertIn("目標第 2 區", issues[0].message)
        self.assertNotIn("第 4", issues[0].message)

    def test_multiple_conflicts_sort_by_row_and_slot_not_position(self):
        base = direction_project(joints=((6000, "inside"), (None, "any"), (5000, "inside")))
        first = base.struts[0]
        second = dict(first, StrutID="S6", StartY=1000, EndY=1000)
        data = same_plane_project(struts=[first, second])
        issues = self.directions(data)
        self.assertEqual([issue.row_index for issue in issues], [1, 1, 2, 2])
        self.assertEqual(["斷點 1" in issue.message for issue in issues], [True, False, True, False])
        self.assertTrue(all("斷點 3" in issues[index].message for index in (1, 3)))

    def test_bad_source_does_not_guess_or_hide_other_ordinary_conflict(self):
        base = direction_project()
        second = dict(base.struts[0], StrutID="S6", StartY=1000, EndY=1000)
        data = same_plane_project(struts=[base.struts[0], second])
        for changes in ({"ColumnPositions": "bad"}, {"ColumnPositions": "99999"},
                        {"RequiredJoints": []}, {"StartX": ""}, {"JackCount": True}):
            with self.subTest(changes=changes):
                changed = copy.deepcopy(data)
                changed.struts[0].update(changes)
                report = ProjectDataValidator().validate(changed)
                self.assertTrue(any(issue.row_index == 1 for issue in report.errors))
                self.assertEqual([issue.row_index for issue in report.errors
                                  if issue.field == "RequiredJoints"], [2])

    def test_shared_union_owns_the_region_and_each_lane_keeps_own_slots(self):
        base = direction_project(joints=((6000, "inside"),))
        first = dict(base.struts[0], ColumnPositions="", SharedLayoutGroup="G")
        second = dict(first, StrutID="S6", StartY=1000, EndY=1000,
                      ColumnPositions="4000,8000")
        data = same_plane_project(struts=[first, second])
        self.assertEqual(self.directions(data), [])
        data.struts[1]["RequiredJoints"] = [
            {"position": None, "jack_side": "any"},
            {"position": None, "jack_side": "any"},
            {"position": 3000, "jack_side": "inside"}]
        issue, = self.directions(data)
        self.assertEqual(issue.row_index, 2)
        self.assertIn("S6：斷點 3", issue.message)
        for row in data.struts:
            row.update(JackCount=2, TargetJackRegions=[1, 3])
        self.assertEqual(self.directions(data), [])
        data.struts[1]["RequiredJoints"][2] = {"position": 6000, "jack_side": "outside"}
        self.assertEqual(self.directions(data), [])
        data.struts[1]["ColumnPositions"] = "bad"
        self.assertEqual(self.directions(data), [])

    def test_fixing_side_or_clearing_setting_removes_the_direction_error(self):
        data = direction_project()
        self.assertTrue(self.directions(data))
        data.struts[0]["RequiredJoints"][0]["jack_side"] = "outside"
        self.assertEqual(self.directions(data), [])
        data.struts[0]["RequiredJoints"][0]["jack_side"] = "any"
        self.assertEqual(self.directions(data), [])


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


class SupportDirectionContextTests(unittest.TestCase):
    def contexts(self, data):
        from bracing_optimizer.application.project_validation import _support_direction_contexts
        report = ProjectDataValidator().validate(data)
        return _support_direction_contexts(data, list(report.errors))

    def test_ordinary_rounding_and_shared_union_match_formal_builder(self):
        from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
        for shared in (False, True):
            for reverse in (False, True):
                data = support_project()
                data.struts[0]["ColumnPositions"] = "4000.4,4001.4,4002.4,8000.6"
                data.struts[1]["ColumnPositions"] = "" if shared else "5000.6"
                if shared:
                    for row in data.struts:
                        row["SharedLayoutGroup"] = "G1"
                if reverse:
                    data.struts.reverse()
                before = copy.deepcopy(data.__dict__)
                actual = {member.id: piles for _, member, piles in self.contexts(data)}
                expected = [4000, 4002, 8001] if shared else [4000, 4001, 4002, 8001]
                self.assertEqual(actual["S1"], expected)
                self.assertEqual(actual["S2"], expected if shared else [5001])
                configs = SupportInputBuilder().build_all(data)
                self.assertEqual(actual, {cfg.support_id: cfg.pile_centers for cfg in configs})
                self.assertEqual(data.__dict__, before)

    def test_invalid_member_prevents_partial_union_but_not_other_ordinary_rows(self):
        data = support_project()
        data.struts[0]["ColumnPositions"] = "bad"
        self.assertEqual([member.id for _, member, _ in self.contexts(data)], ["S2"])
        for row in data.struts:
            row["SharedLayoutGroup"] = "G1"
        self.assertEqual(self.contexts(data), ())
        data.struts[0]["ColumnPositions"] = "5000"
        data.struts.pop()
        self.assertEqual(self.contexts(data), ())

    def test_empty_piles_and_missing_geometry_remain_distinct(self):
        data = support_project()
        data.struts[0]["ColumnPositions"] = ""
        self.assertEqual(self.contexts(data)[0][2], [])
        data.struts[0]["EndX"] = ""
        self.assertEqual([member.id for _, member, _ in self.contexts(data)], ["S2"])


if __name__ == "__main__":
    unittest.main()
