from tests.elevation_fixtures import same_plane_project
import copy
import unittest
from unittest.mock import patch

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_solver_readiness import ProjectSolverReadiness
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, SolverInputBuildError
from tests.test_project_validation_rules import support_project


class ProjectSolverReadinessTests(unittest.TestCase):
    def test_valid_project_is_read_only_and_never_runs_optimizers(self):
        model = support_project()
        before = copy.deepcopy(model.__dict__)
        with patch("bracing_optimizer.application.optimize_support_zone.OptimizeSupportZone.execute") as support, \
                patch("bracing_optimizer.application.optimize_waler.OptimizeWaler.execute") as waler:
            for _ in range(2):
                self.assertEqual(ProjectSolverReadiness().check(model), ())
        support.assert_not_called()
        waler.assert_not_called()
        self.assertEqual(before, model.__dict__)

    def test_missing_zoning_is_preparation_only(self):
        model = support_project()
        model.struts[0]["Zoning"] = ""
        self.assertTrue(ProjectDataValidator().validate(model).valid)
        issues = ProjectSolverReadiness().check(model)
        self.assertEqual(len(issues), 1)
        self.assertEqual((issues[0].table, issues[0].row_index, issues[0].field), ("struts", 1, "Zoning"))
        self.assertIn("尚未指定分區", issues[0].message)

    def test_unreachable_target_uses_the_prepared_local_regions(self):
        model = support_project()
        model.struts[1]["TargetJackRegions"] = [3]
        self.assertTrue(ProjectDataValidator().validate(model).valid)
        issues = ProjectSolverReadiness().check(model)
        self.assertEqual(len(issues), 1)
        self.assertEqual((issues[0].row_index, issues[0].field), (2, "TargetJackRegions"))
        self.assertIn("只有 1～2 區", issues[0].message)

    def test_shared_merged_piles_do_not_create_false_target_warning(self):
        model = support_project()
        for row in model.struts:
            row["SharedLayoutGroup"] = "G1"
        model.struts[1]["ColumnPositions"] = ""
        self.assertEqual(ProjectSolverReadiness().check(model), ())

    def test_geometry_preparation_matches_actual_builder_rejection(self):
        for changes in (
            dict(EndX=9900, EndY=2500),
            dict(StartX=10000, EndX=0),
            dict(StartY=0, EndY=0),
        ):
            with self.subTest(changes=changes):
                model = support_project()
                model.struts[1].update(changes)
                report=ProjectDataValidator().validate(model)
                if changes==dict(StartY=0,EndY=0):
                    self.assertFalse(report.valid)
                    self.assertTrue(any('同高程重複' in issue.message for issue in report.errors))
                else:
                    self.assertTrue(report.valid)
                with self.assertRaises(SolverInputBuildError) as error:
                    SupportInputBuilder().build_zone(model, "Z1")
                issues = ProjectSolverReadiness().check(model)
                self.assertTrue(issues)
                self.assertTrue(all(item.field == "Zoning" for item in issues))
                self.assertTrue(all(str(error.exception) in item.message for item in issues))

    def test_named_specs_need_lengths_but_rc_and_blank_fallback_do_not(self):
        model = support_project()
        model.struts[0]["material_spec"] = "H350x350"
        model.walers = [dict(WalerID="W1", StartX=0, StartY=0, EndX=0, EndY=10000,
                             material_spec="H350x350"),
                        dict(WalerID="W2", StartX=10000, StartY=0, EndX=10000, EndY=10000,
                             material_spec="RC")]
        from tests.elevation_fixtures import set_test_elevations
        set_test_elevations(model)
        self.assertTrue(ProjectDataValidator().validate(model).valid)
        issues = ProjectSolverReadiness().check(model)
        self.assertEqual({(item.table, item.row_index) for item in issues}, {("struts", 1), ("walers", 1)})
        model.inventory = [dict(ItemCode="S", Usage="支撐", Spec="H350x350", Length=6000, Qty=0),
                           dict(ItemCode="W", Usage="圍令", Spec="H350x350", Length=6000, Qty=0)]
        self.assertEqual(ProjectSolverReadiness().check(model), ())

    def test_empty_project_has_no_solveable_members_message(self):
        model = same_plane_project()
        self.assertTrue(ProjectDataValidator().validate(model).valid)
        issues = ProjectSolverReadiness().check(model)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].table, "")
        self.assertIn("尚無", issues[0].message)


if __name__ == "__main__":
    unittest.main()
