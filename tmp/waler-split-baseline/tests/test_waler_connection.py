"""Accepted Main connections must survive the Waler input boundary."""
from tests.elevation_fixtures import same_plane_project

import copy
import unittest

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.application.solver_input_builder import WalerInputBuilder
from bracing_optimizer.domain.waler_connection import waler_connection_station


class WalerConnectionTests(unittest.TestCase):
    def test_finite_distance_boundary_and_reverse_direction(self):
        for start, end, point, expected in (
            ((0, 0), (10000, 0), (2000, 10), 2000),
            ((0, 0), (10000, 0), (2000, 50), 2000),
            ((0, 0), (10000, 0), (2000, 50.001), None),
            ((0, 0), (10000, 0), (-30, 40), 0),
            ((0, 0), (10000, 0), (-30, 40.001), None),
            ((0, 0), (10000, 0), (10050, 0), 10000),
            ((0, 0), (10000, 0), (10050.001, 0), None),
            ((10000, 0), (0, 0), (2000, 10), 8000),
            ((0, 0), (0, 0), (0, 0), None),
            ((0, 0), (10000, 0), (float('nan'), 0), None),
        ):
            with self.subTest(start=start, point=point):
                self.assertEqual(waler_connection_station(start, end, point), expected)

    def test_validator_and_builder_use_the_same_connection_for_both_roles(self):
        for table, id_field in (("struts", "StrutID"), ("braces", "BraceID")):
            for offset, expected in ((0, 2000), (10, 2000), (50, 2000), (50.001, None)):
                with self.subTest(table=table, offset=offset):
                    model = same_plane_project(walers=[dict(
                        WalerID="W1", StartX=0, StartY=0, EndX=10000, EndY=0,
                    )], **{table: [{
                        id_field: "M1", "FromWaler": "W1", "StartX": 2000,
                        "StartY": offset, "EndX": 2500, "EndY": 10000,
                    }]})
                    before = copy.deepcopy(model.to_case_data())
                    report = ProjectDataValidator().validate(model)
                    self.assertEqual(report.valid, expected is not None)
                    if expected is None:
                        with self.assertRaises(ValueError):
                            WalerInputBuilder().build_all(model)
                        points = WalerInputBuilder._build_prepared(model)['W1'].forbidden_points
                    else:
                        points = WalerInputBuilder().build_all(model)["W1"].forbidden_points
                    self.assertEqual(points, () if expected is None else (expected,))
                    self.assertEqual(model.to_case_data(), before)

    def test_corner_constraints_follow_the_accepted_projected_station(self):
        model = same_plane_project(walers=[dict(
            WalerID="W1", StartX=0, StartY=0, EndX=10000, EndY=0,
        )], struts=[dict(
            StrutID="S1", FromWaler="W1", StartX=2000, StartY=10,
            EndX=2000, EndY=10000,
            FromBraceToWalerStartLen=500, FromBraceToWalerEndLen=700,
        )])
        self.assertTrue(ProjectDataValidator().validate(model).valid)
        self.assertEqual(
            WalerInputBuilder().build_all(model)["W1"].forbidden_points,
            (1500, 2000, 2700),
        )


if __name__ == "__main__":
    unittest.main()
