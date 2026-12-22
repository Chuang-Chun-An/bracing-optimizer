from __future__ import annotations

from dataclasses import fields
import logging
from types import SimpleNamespace
import unittest

from dxf_import.elevation_connection_assessment import assess_elevation_connection
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord, elevation_identity
from dxf_import.models import Brace, CornerBrace, GeometryTolerances, ProblemRecord, Strut, ValidationMessage, Waler


def waler(identifier: str, x: float, elevation: int, *, y1: float = -500., y2: float = 500.):
    member = Waler(identifier, (x, y1), (x, y2), "W", (identifier,), ("LINE",),
                   "existing_centerline", False, 350., 1.)
    record = ElevationRecord(elevation_identity("waler", member), "waler",
                             f"waler:{identifier}", "primary_support", elevation)
    return member, record


def brace(identifier="B1"):
    return Brace(identifier, (0., 0.), (1000., 0.), "B", (identifier,), ("LWPOLYLINE",),
                 "closed_outline_axis", True, 400., "", "", 1., selection_source="unresolved")


def strut(identifier="S1"):
    return Strut(identifier, (0., 0.), (1000., 0.), "S", (identifier,), ("LINE",),
                 "existing_centerline", False, 400., "", "", 1.)


def problem(role: str, identifier: str, code: str):
    return ProblemRecord("error", code, identifier, code, role, (identifier,), (identifier,))


def context(role: str, member, member_elevation: int, *waler_records):
    member_record = ElevationRecord(elevation_identity(role, member), role, f"{role}:{member.id}",
                                    "brace" if role == "brace" else "primary_support", member_elevation)
    return ElevationContext((member_record, *waler_records))


class ElevationPendingAssessmentTests(unittest.TestCase):
    def test_brace_unique_other_level_is_pending_without_host_identity(self):
        member = brace()
        current, current_record = waler("W0", 0., 0)
        first, first_record = waler("W1", 0., 100)
        second, second_record = waler("W2", 1000., 100)
        assessment = assess_elevation_connection(
            "brace", member, (current, first, second),
            context("brace", member, 0, current_record, first_record, second_record),
            (problem("brace", "B1", "BRACE_NOT_CONNECTED"),),
        )
        self.assertEqual(assessment.cross_elevation_probe_status, "unique_complete")
        self.assertEqual(assessment.presentation_category, "pending")
        self.assertTrue(assessment.geometry_eligible)
        self.assertTrue(assessment.design_zone_eligible)
        self.assertFalse(any("waler" in item.name or "host" in item.name for item in fields(assessment)))
        self.assertEqual((member.from_waler, member.to_waler), ("", ""))
        self.assertEqual((member.to_project_row()["FromWaler"], member.to_project_row()["ToWaler"]),
                         ("", ""))

    def test_strut_unique_other_level_is_pending_and_disposable(self):
        member = strut()
        current, current_record = waler("W0", 5000., 0)
        first, first_record = waler("W1", 0., 100)
        second, second_record = waler("W2", 1000., 100)
        assessment = assess_elevation_connection(
            "strut", member, (current, first, second),
            context("strut", member, 0, current_record, first_record, second_record),
            (problem("strut", "S1", "STRUT_NOT_CONNECTED"),),
        )
        self.assertEqual((assessment.cross_elevation_probe_status, assessment.presentation_category),
                         ("unique_complete", "pending"))
        self.assertEqual((member.from_waler, member.to_waler), ("", ""))

    def test_zero_multiple_same_and_over_distance_stay_error(self):
        cases = []
        member = brace()
        # No complete alternative.
        only, only_record = waler("W1", 0., 100)
        cases.append(((only,), (only_record,), "none"))
        # Competing endpoint W2/W3.
        first, r1 = waler("W1", 0., 100)
        second, r2 = waler("W18", 1000., 100)
        competing, r3 = waler("W19", 1000., 100)
        cases.append(((first, second, competing), (r1, r2, r3), "ambiguous"))
        # Both endpoints touch one finite Waler.
        same, same_record = waler("W1", 0., 100, y1=0., y2=0.)
        same = Waler("W1", (0., 0.), (1000., 0.), "W", ("W1",), ("LINE",),
                     "existing_centerline", False, 350., 1.)
        cases.append(((same,), (same_record,), "same_waler"))
        # Both outward intersections exist, but only beyond 600 mm.
        left, left_record = waler("W1", -700., 100)
        right, right_record = waler("W2", 1700., 100)
        cases.append(((left, right), (left_record, right_record), "over_distance"))
        for walers, records, expected in cases:
            with self.subTest(expected=expected):
                assessment = assess_elevation_connection(
                    "brace", member, walers, context("brace", member, 0, *records),
                    (problem("brace", "B1", "BRACE_NOT_CONNECTED"),),
                    GeometryTolerances(),
                )
                self.assertEqual(assessment.cross_elevation_probe_status, expected)
                self.assertEqual(assessment.presentation_category, "error")

    def test_other_blocker_and_corner_brace_never_guess_pending(self):
        member = brace()
        first, first_record = waler("W1", 0., 100)
        second, second_record = waler("W2", 1000., 100)
        assessment = assess_elevation_connection(
            "brace", member, (first, second), context("brace", member, 0, first_record, second_record),
            (problem("brace", "B1", "BRACE_NOT_CONNECTED"),
             problem("brace", "B1", "AMBIGUOUS_WALER_CONNECTION")),
        )
        self.assertEqual(assessment.cross_elevation_probe_status, "not_run")
        self.assertEqual(assessment.presentation_category, "error")
        corner = CornerBrace("CB1", (0., 0.), (1., 1.), "C", ("CB1",), ("LINE",),
                             "existing_centerline", False, 0., 1.)
        corner_assessment = assess_elevation_connection("corner_brace", corner, (), None, ())
        self.assertEqual(corner_assessment.cross_elevation_probe_status, "unsupported_role")
        self.assertEqual(corner_assessment.presentation_category, "error")

    def test_review_projection_keeps_blocking_error_while_displaying_pending(self):
        from dxf_import.validation import build_problem_records, build_review_items
        from tests.test_dxf_member_elevations import result

        member = brace()
        first, first_record = waler("W1", 0., 100)
        second, second_record = waler("W2", 1000., 100)
        current = result(
            walers=(first, second),
            braces=(member,),
            messages=(ValidationMessage("error", "BRACE_NOT_CONNECTED", "missing", "brace",
                                        member.source_handles, (member.id,)),),
            elevation_context=context("brace", member, 0, first_record, second_record),
        )
        item = next(item for item in build_review_items(current, build_problem_records(current))
                    if item.member_id == "B1")
        self.assertEqual(item.highest_severity, "error")
        self.assertEqual(item.presentation_category, "pending")
        self.assertFalse(current.can_import)

    def test_pending_color_is_review_only_and_error_priority_is_preserved(self):
        from dxf_import.dialog import DXFImportDialog
        from dxf_import.models import ReviewItem

        assessment = assess_elevation_connection(
            "brace", brace(),
            tuple(item[0] for item in (waler("W1", 0., 100), waler("W2", 1000., 100))),
            context("brace", brace(), 0,
                    waler("W1", 0., 100)[1], waler("W2", 1000., 100)[1]),
            (problem("brace", "B1", "BRACE_NOT_CONNECTED"),),
        )
        pending = ReviewItem("member:brace:B1", "B1", "brace", "recognized", "B1",
                             ("B1",), ("B",), ("LINE",), "unresolved", (), "error",
                             elevation_connection_assessment=assessment)
        critical = ReviewItem("member:brace:B2", "B2", "brace", "recognized", "B2",
                              ("B2",), ("B",), ("LINE",), "auto", (), "critical")
        fake = SimpleNamespace(review_items=(pending, critical))
        levels = DXFImportDialog._member_issue_levels(fake)
        self.assertEqual(levels, {"B1": "pending", "B2": "critical"})
        self.assertEqual(DXFImportDialog.LEVEL_COLORS["info"], "#1565c0")
        self.assertEqual(DXFImportDialog.LEVEL_COLORS["pending"], "#75657f")

    def test_assessment_recomputes_from_context_and_is_not_persisted_on_result(self):
        from dxf_import.models import DXFImportResult

        member = brace()
        first, first_record = waler("W1", 0., 100)
        second, second_record = waler("W2", 1000., 100)
        relation_problem = (problem("brace", "B1", "BRACE_NOT_CONNECTED"),)
        pending = assess_elevation_connection(
            "brace", member, (first, second),
            context("brace", member, 0, first_record, second_record), relation_problem,
        )
        current_level = assess_elevation_connection(
            "brace", member, (first, second),
            context("brace", member, 100, first_record, second_record), relation_problem,
        )
        self.assertEqual(pending.presentation_category, "pending")
        self.assertEqual(current_level.presentation_category, "error")
        self.assertFalse(any(item.name == "elevation_connection_assessment"
                             for item in fields(DXFImportResult)))


class Y29PendingClassificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from dxf_import.importer import DXFImporter, Y29_FIRST_FLOOR_LAYER_MAPPING
        from dxf_import.review_workflow import DXFReviewWorkflow
        from tests.sample_dxf_assets import Y29_FIRST_FLOOR_DXF_PATH
        from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles

        if not Y29_FIRST_FLOOR_DXF_PATH.is_file():
            raise unittest.SkipTest("Y29 first-floor DXF unavailable")
        logging.disable(logging.CRITICAL)
        cls.session = DXFReviewWorkflow(
            DXFImporter(Y29_FIRST_FLOOR_DXF_PATH).read(),
            Y29_FIRST_FLOOR_DXF_PATH,
            support_design_enabled=True,
            support_design_version=2,
        )
        cls.session.recognize(_internal_layer_roles(
            cls.session.importer, Y29_FIRST_FLOOR_LAYER_MAPPING
        ))

    @classmethod
    def tearDownClass(cls):
        logging.disable(logging.NOTSET)

    def test_b12_through_b19_end_on_second_layer_rc_walers_and_are_pending(self):
        # User decision 2026-12-22: ES-圍令RC defaults to the second waler
        # layer.  B12-B19 end on those RC walers, so at the 0 mm initial
        # elevation they stay unconnected but have one complete connection at
        # another elevation: pending (待補高程), not an error.
        entries = {entry.member_id: entry for entry in self.session.support_design_entries()}
        items = {item.member_id: item for item in self.session.review_items if item.member_id}
        result = self.session.world_result
        rc_walers = [waler for waler in result.walers if waler.source_layer == "ES-圍令RC"]
        self.assertEqual(len(rc_walers), 4)
        for waler in rc_walers:
            with self.subTest(waler=waler.id):
                self.assertEqual(waler.source_entity_types, ("HATCH",))
                self.assertEqual(waler.recognition_method, "hatch_rc_outline_axis")
        braces = {brace.id: brace for brace in result.braces}
        for identifier in (f"B{index}" for index in range(12, 20)):
            with self.subTest(identifier=identifier):
                self.assertTrue(entries[identifier].eligible)
                assessment = items[identifier].elevation_connection_assessment
                self.assertEqual(assessment.current_relation_status, "incomplete")
                self.assertEqual(assessment.cross_elevation_probe_status, "unique_complete")
                self.assertEqual(items[identifier].presentation_category, "pending")
                brace = braces[identifier]
                for end in (brace.start, brace.end):
                    self.assertLessEqual(
                        min(_point_to_segment_distance(end, waler.start, waler.end)
                            for waler in rc_walers),
                        1.0,
                    )


def _point_to_segment_distance(point, start, end) -> float:
    dx, dy = end[0] - start[0], end[1] - start[1]
    length_sq = dx * dx + dy * dy
    t = 0.0 if length_sq == 0 else max(0.0, min(1.0, (
        (point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length_sq))
    return ((start[0] + t * dx - point[0]) ** 2 + (start[1] + t * dy - point[1]) ** 2) ** 0.5


if __name__ == "__main__":
    unittest.main()
