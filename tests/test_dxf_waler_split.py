from __future__ import annotations

import unittest
from dataclasses import replace
from unittest.mock import Mock

from dxf_import.elevation_context import ElevationContext
from dxf_import.corner_brace_recognition import (
    _CornerBraceWalerContactContributor, _CornerBraceWalerContactPosition,
)
from dxf_import.models import GeometryTolerances, StrutTerminalTopology, ValidationMessage
from dxf_import.waler_split import (
    ProtectedForbiddenPoint, WalerStationRef, committed_split_facts, split_point, validate_split_distance,
)
from tests.test_dxf_review_confirmation import _result


def split_result():
    result = _result()
    waler = replace(result.walers[0], start=(0., 0.), end=(20000., 0.),
                    world_start=(0., 0.), world_end=(20000., 0.), source_entity_types=("LWPOLYLINE",))
    return replace(result, walers=(waler,), struts=(), braces=(), columns=(), beams=(), corner_braces=(),
                   source_fingerprint="FP", elevation_context=ElevationContext(fresh=True))


class WalerSplitGeometryTests(unittest.TestCase):
    def facts(self, result=None):
        return committed_split_facts(result or split_result(), "W1", GeometryTolerances())

    def test_finite_distance_child_minimum_and_decimal_without_material_grid(self):
        facts = self.facts()
        self.assertTrue(facts.assessment.eligible, facts.assessment.reasons)
        for invalid in (0, -1, 20000, 20001, "", "abc", True, False, None, float("nan"), float("inf"), 99.9, 19900.1):
            with self.subTest(invalid=repr(invalid)), self.assertRaises(ValueError):
                validate_split_distance(facts, invalid, 100)
        for valid in (100, 19900, 1234.5, "8000.25"):
            distance = validate_split_distance(facts, valid, 100)
            self.assertEqual(split_point(facts, distance), (float(valid), 0.))

    def test_clearance_retains_decimal_and_out_of_segment_offsets(self):
        facts = self.facts()
        for point, valid in ((5700.4, False), (5700, True), (5699.6, True), (6299.6, False),
                             (6300, True), (6300.4, True)):
            protected = ProtectedForbiddenPoint(WalerStationRef(facts.parent_subject, facts.line_signature, point), "strut:HS", "strut:HS:start")
            candidate = replace(facts, forbidden_points=(protected,))
            if valid:
                self.assertEqual(validate_split_distance(candidate, 6000, 100), 6000)
            else:
                with self.assertRaises(ValueError):
                    validate_split_distance(candidate, 6000, 100)

    def test_committed_strut_stations_include_offsets_and_source_evidence(self):
        result = split_result()
        strut = replace(_result().struts[0], start=(4000, 0), end=(4000, 8000),
            world_start=(4000, 0), world_end=(4000, 8000), to_waler="",
            from_brace_to_waler_start_len=4500.25, from_brace_to_waler_end_len=9000.25)
        facts = self.facts(replace(result, struts=(strut,)))
        self.assertTrue(facts.assessment.eligible, facts.assessment.reasons)
        self.assertEqual([p.reference.station_mm for p in facts.forbidden_points], [4000, -500.25, 13000.25])
        self.assertTrue(all(p.member_identity == "strut:HS" for p in facts.forbidden_points))

    def test_preprotection_rejects_before_any_child_or_rebuild(self):
        facts = self.facts()
        facts = replace(facts, forbidden_points=(ProtectedForbiddenPoint(
            WalerStationRef(facts.parent_subject, facts.line_signature, 10000), "strut:HS", "strut:HS:start"),))
        child_factory, terminal_rebuild = Mock(), Mock()
        with self.assertRaises(ValueError):
            distance = validate_split_distance(facts, 10100, 100)
            child_factory(split_point(facts, distance))
            terminal_rebuild()
        child_factory.assert_not_called()
        terminal_rebuild.assert_not_called()

    def test_local_parent_eligibility_includes_unresolved_competitors_not_unrelated_errors(self):
        result = split_result()
        unrelated = ValidationMessage("error", "OTHER_ERROR", "other", "corner_brace", ("OTHER",), ("CB99",))
        self.assertTrue(self.facts(replace(result, messages=(unrelated,))).assessment.eligible)
        self.assertFalse(self.facts(replace(result, walers=(replace(result.walers[0], contact_face_state="provisional"),))).assessment.eligible)
        strut = replace(_result().struts[0], from_waler="", to_waler="", terminal_topology_authoritative=True,
            terminal_topology=(StrutTerminalTopology("start", reason_code="AMBIGUOUS_WALER_CONNECTION",
                                                    competing_waler_source_handles=(("HW",), ("OTHER",))),))
        facts = self.facts(replace(result, struts=(strut,)))
        self.assertFalse(facts.assessment.eligible)
        with self.assertRaises(ValueError):
            validate_split_distance(facts, 8000, 100)

    def test_multi_contributor_corner_position_blocks_exact_target_split(self):
        result = split_result()
        waler = result.walers[0]
        scope = ("waler", "圍令（第一層）", "automatic", ())
        contributors = (
            _CornerBraceWalerContactContributor(
                waler.source_handles, waler.split_subject,
                (waler.world_start, waler.world_end), scope,
            ),
            _CornerBraceWalerContactContributor(
                ("OTHER",), None, (waler.world_start, waler.world_end), scope,
            ),
        )
        position = _CornerBraceWalerContactPosition(
            waler.world_start, 0.0, scope, contributors,
        )
        facts = self.facts(replace(
            result,
            _corner_brace_contact_positions=(("BODY", position),),
        ))
        self.assertFalse(facts.assessment.eligible)
        self.assertTrue(any("多個圍令 contributors" in reason for reason in facts.assessment.reasons))

    def test_station_ref_cannot_use_an_ancestor_or_other_line(self):
        facts = self.facts()
        for subject, signature in (("waler:OTHER", facts.line_signature), (facts.parent_subject, "old")):
            fact = replace(facts, forbidden_points=(ProtectedForbiddenPoint(
                WalerStationRef(subject, signature, 12000), "strut:HS", "strut:HS:start"),))
            with self.assertRaises(ValueError):
                validate_split_distance(fact, 8000, 100)

    def test_rotated_direction_is_world_interpolation_not_local_rounding(self):
        result = split_result()
        waler = replace(result.walers[0], world_start=(100., 200.), world_end=(12100., 16200.))
        facts = self.facts(replace(result, walers=(waler,)))
        distance = validate_split_distance(facts, 8000.5, 100)
        point = split_point(facts, distance)
        self.assertAlmostEqual(point[0], 4900.3)
        self.assertAlmostEqual(point[1], 6600.4)


if __name__ == "__main__":
    unittest.main()
