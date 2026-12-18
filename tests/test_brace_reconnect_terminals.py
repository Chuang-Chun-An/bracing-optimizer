"""Automatic Brace reconnection uses the recognition terminal rules.

Change unify-brace-reconnect-rule (tasks 1.1, 2.2): Waler envelopes are
rebuilt from formal data, and the recognition core decides the terminals.
"""
from __future__ import annotations

from dataclasses import replace
import unittest

from dxf_import.brace_reconnect_terminals import formal_waler_envelope_facts, resolve_automatic_brace
from dxf_import.candidate_points import connect_components_to_walers
from dxf_import.double_waler_models import DoubleWalerMember
from dxf_import.models import Brace, EngineeringLineCandidate, GeometryTolerances, Waler

TOLERANCES = GeometryTolerances()
WIDTH = 400.0


def body_waler(identifier, y_centre, contact_side=1, *, x0=-2000.0, x1=12000.0, **changes):
    """Horizontal Waler: centre line y_centre, contact face on ``contact_side``."""
    contact = y_centre + contact_side * WIDTH / 2.0
    waler = Waler(identifier, (x0, contact), (x1, contact), "W", (f"H{identifier}",), ("LINE",),
                  "existing_centerline", False, WIDTH, 1.,
                  line_candidates=(EngineeringLineCandidate(f"{identifier}-axis", "中心線", (x0, y_centre), (x1, y_centre),
                                                            "recognized_axis"),
                                   EngineeringLineCandidate(f"{identifier}-face", "接觸面", (x0, contact), (x1, contact),
                                                            "recognized_boundary")))
    return replace(waler, **changes) if changes else waler


def brace(identifier, start, end, selection_source="unresolved"):
    return Brace(identifier, start, end, "B", (f"H{identifier}",), ("LINE",),
                 "existing_centerline", False, 0., "", "", 1., selection_source=selection_source)


def face_levels(fact):
    return sorted(round(face[0][1], 3) for face in fact.outer_faces)


class FormalWalerEnvelopeTests(unittest.TestCase):
    def test_y29_w6_like_waler_gets_both_faces(self):
        # y29 W6: centre 312430, contact face 312630, width 400.
        [fact] = formal_waler_envelope_facts((body_waler("W6", 312430.0),))
        self.assertEqual([312230.0, 312630.0], face_levels(fact))
        self.assertEqual(WIDTH, fact.source_width)
        self.assertTrue(fact.has_physical_envelope)
        self.assertAlmostEqual(312430.0, fact.provisional_axis[0][1])

    def test_contact_face_on_the_other_side(self):
        [fact] = formal_waler_envelope_facts((body_waler("W", 0.0, contact_side=-1),))
        self.assertEqual([-200.0, 200.0], face_levels(fact))

    def test_walers_that_cannot_be_rebuilt_use_the_formal_line_only(self):
        base = body_waler("W", 0.0)
        cases = {
            "no centre line": replace(base, line_candidates=base.line_candidates[1:]),
            "manual repair": replace(base, engineering_line_authority="manual_repair"),
            "unknown width": replace(base, source_width=0.0, source_width_state=""),
            "moved contact line": replace(base, start=(-2000.0, 260.0), end=(12000.0, 260.0),
                                          world_start=(-2000.0, 260.0), world_end=(12000.0, 260.0)),
        }
        for label, waler in cases.items():
            with self.subTest(label):
                [fact] = formal_waler_envelope_facts((waler,))
                self.assertEqual(0.0, fact.source_width)
                self.assertFalse(fact.has_physical_envelope)
                line = waler.world_start, waler.world_end
                self.assertEqual((line,), fact.outer_faces)

    def test_double_waler_keeps_its_recorded_faces(self):
        faces = (((0.0, 0.0), (10000.0, 0.0)), ((0.0, 300.0), (10000.0, 300.0)))
        metadata = DoubleWalerMember("a" * 64, ("HD",), 0, ((0.0, 150.0), (10000.0, 150.0)), faces, "waler")
        waler = Waler("WD", (0.0, 300.0), (10000.0, 300.0), "W", ("HD",), ("LINE",),
                      "existing_centerline", False, 300.0, 1., split_subject=metadata.subject,
                      double_waler=metadata)
        [fact] = formal_waler_envelope_facts((waler,))
        self.assertEqual(faces, fact.outer_faces)
        self.assertEqual(metadata.source_axis, fact.provisional_axis)


class ResolveAutomaticBraceTests(unittest.TestCase):
    # Lower Waler: centre 0, contact face y=200 (towards the upper Waler).
    LOW = body_waler("W6", 0.0, contact_side=1)
    # Upper Waler: centre 6000, contact face y=5800.
    HIGH = body_waler("W9", 6000.0, contact_side=-1)

    def resolve(self, member, walers=None, compatible=None):
        walers = walers or (self.LOW, self.HIGH)
        return resolve_automatic_brace(member, walers, formal_waler_envelope_facts(walers), TOLERANCES, compatible)

    def test_end_inside_the_waler_body_connects_like_recognition(self):
        # The end lies 80 mm from the far face and 320 mm from the contact face (y29 B21).
        member = brace("B21", (3000.0, 5800.0), (3000.0, -120.0))
        result = self.resolve(member)
        self.assertTrue(result.is_resolved, result.reason_codes)
        self.assertEqual(("W9", "W6"), (result.endpoint("start").waler_id, result.endpoint("end").waler_id))
        self.assertEqual("direct", result.endpoint("end").relation_kind)
        self.assertEqual(((3000.0, 5800.0), (3000.0, 200.0)), (result.start, result.end))

    def test_reversed_brace_keeps_its_own_endpoint_names(self):
        member = brace("B21", (3000.0, -120.0), (3000.0, 5800.0))
        result = self.resolve(member)
        self.assertEqual(("W6", "W9"), (result.endpoint("start").waler_id, result.endpoint("end").waler_id))
        self.assertEqual(((3000.0, 200.0), (3000.0, 5800.0)), (result.start, result.end))

    def test_unresolved_brace_extends_along_its_axis(self):
        member = brace("B1", (3000.0, 5400.0), (3000.0, 600.0))
        result = self.resolve(member)
        self.assertTrue(result.is_resolved, result.reason_codes)
        self.assertEqual({"axis_extension"}, {item.relation_kind for item in result.endpoints})
        self.assertEqual(((3000.0, 5800.0), (3000.0, 200.0)), (result.start, result.end))

    def test_other_elevation_waler_is_not_measured(self):
        member = brace("B21", (3000.0, 5800.0), (3000.0, -120.0))
        result = self.resolve(member, compatible=lambda waler: waler.id != "W6")
        self.assertFalse(result.is_resolved)
        self.assertIsNone(result.endpoint("end"))
        self.assertEqual("W9", result.endpoint("start").waler_id)
        self.assertIn("BRACE_ONE_END_NOT_CONNECTED", result.reason_codes)

    def test_overlapping_walers_stay_ambiguous(self):
        twin = body_waler("W7", 10.0, contact_side=1)
        member = brace("B2", (3000.0, 5800.0), (3000.0, 150.0))
        result = self.resolve(member, (self.LOW, twin, self.HIGH))
        self.assertFalse(result.is_resolved)
        [ambiguity] = result.ambiguities
        self.assertEqual(("end", "direct"), (ambiguity.endpoint_name, ambiguity.relation_kind))
        self.assertEqual({"W6", "W7"}, set(ambiguity.waler_ids))


def reconnect(braces, walers, **options):
    return connect_components_to_walers((), braces, walers, TOLERANCES, atomic_brace_connections=True, **options)


def summary(messages):
    return [(m.severity, m.code, m.message, m.member_ids) for m in messages]


class ReconnectMappingTests(unittest.TestCase):
    """Task 2.2: the verdict keeps the established fields, codes and texts."""

    LOW, HIGH = ResolveAutomaticBraceTests.LOW, ResolveAutomaticBraceTests.HIGH

    def test_end_inside_the_waler_body_reconnects(self):
        member = brace("B21", (3000.0, 5800.0), (3000.0, -120.0))
        _, [connected], messages = reconnect((member,), (self.LOW, self.HIGH))
        self.assertEqual(("W9", "W6"), (connected.from_waler, connected.to_waler))
        self.assertEqual(((3000.0, 5800.0), (3000.0, 200.0)), (connected.world_start, connected.world_end))
        self.assertEqual((connected.start, connected.end), (connected.local_start, connected.local_end))
        self.assertEqual("unresolved", connected.selection_source)
        self.assertEqual([], summary(messages))

    def test_axis_extension_keeps_the_info_message(self):
        member = brace("B1", (3000.0, 5400.0), (3000.0, 600.0))
        _, [connected], messages = reconnect((member,), (self.LOW, self.HIGH))
        self.assertEqual(("W9", "W6"), (connected.from_waler, connected.to_waler))
        self.assertEqual([
            ("info", "BRACE_AXIS_EXTENDED_TO_WALER", "B1 起點沿斜撐軸線向外延伸 400.0 mm，連接圍令 W9。", ("B1", "W9")),
            ("info", "BRACE_AXIS_EXTENDED_TO_WALER", "B1 終點沿斜撐軸線向外延伸 400.0 mm，連接圍令 W6。", ("B1", "W6")),
        ], summary(messages))

    def test_direct_competition_is_an_error_without_an_unconnected_message(self):
        twin = body_waler("W7", 10.0, contact_side=1)
        member = brace("B2", (3000.0, 5800.0), (3000.0, 150.0), selection_source="auto")
        _, [connected], messages = reconnect((member,), (self.LOW, twin, self.HIGH))
        self.assertEqual(("", "", "unresolved"), (connected.from_waler, connected.to_waler, connected.selection_source))
        [message] = messages
        self.assertEqual(("error", "AMBIGUOUS_WALER_CONNECTION"), (message.severity, message.code))
        self.assertRegex(message.message, r"^B2 終點同時接近 W[67] 與 W[67]，無法唯一決定連接。$")
        self.assertEqual({"B2", "W6", "W7"}, set(message.member_ids))
        self.assertEqual({"HB2", "HW6", "HW7"}, set(message.source_handles))

    def test_unconnected_codes_and_texts(self):
        one = brace("B3", (3000.0, 5800.0), (3000.0, 3000.0))
        none = brace("B4", (3000.0, 2500.0), (3500.0, 3500.0))
        same = brace("B5", (1000.0, 100.0), (4000.0, 150.0))
        _, braces, messages = reconnect((one, none, same), (self.LOW, self.HIGH))
        self.assertEqual({("", "")}, {(b.from_waler, b.to_waler) for b in braces})
        self.assertEqual([
            ("error", "BRACE_ONE_END_NOT_CONNECTED", "B3 僅一端唯一連接圍令。", ()),
            ("error", "BRACE_NOT_CONNECTED", "B4 兩端皆未唯一連接圍令。", ()),
            ("error", "BRACE_SAME_WALER_CONNECTION", "B5 兩端皆連接同一圍令，斜撐連接無效。", ()),
        ], summary(messages))

    def test_blocked_member_gets_no_unconnected_message(self):
        member = brace("B3", (3000.0, 5800.0), (3000.0, 3000.0))
        _, _, messages = reconnect((member,), (self.LOW, self.HIGH), blocked_connection_members=frozenset({"B3"}))
        self.assertEqual([], summary(messages))

    def test_manual_braces_use_the_same_rule_but_non_atomic_callers_keep_the_legacy_one(self):
        # unify-manual-brace-reconnect-rule (user decision 2026-12-17): every
        # Brace source uses the recognition rule in formal reconnection.
        for source in ("cad_manual", "manual_candidate_points", "waler_contact_adjustment"):
            with self.subTest(source):
                member = brace("B21", (3000.0, 5800.0), (3000.0, -120.0), selection_source=source)
                _, [connected], _ = reconnect((member,), (self.LOW, self.HIGH))
                self.assertEqual(("W9", "W6"), (connected.from_waler, connected.to_waler))
                self.assertEqual(((3000.0, 5800.0), (3000.0, 200.0)), (connected.world_start, connected.world_end))
                self.assertEqual(source, connected.selection_source)
        member = brace("B21", (3000.0, 5800.0), (3000.0, -120.0), selection_source="auto")
        _, [connected], _ = connect_components_to_walers((), (member,), (self.LOW, self.HIGH), TOLERANCES)
        self.assertEqual(("W9", ""), (connected.from_waler, connected.to_waler))


class SharedRuleTests(unittest.TestCase):
    """Tasks 3.1, 3.2: the elevation note and the elevation probe use the same rule."""

    LOW, HIGH = ResolveAutomaticBraceTests.LOW, ResolveAutomaticBraceTests.HIGH
    B21 = brace("B21", (3000.0, 5800.0), (3000.0, -120.0))

    def test_note_names_the_end_inside_the_other_elevation_body(self):
        from tests.test_dxf_elevation_relations import context
        heights = context(("brace", self.B21, 0), ("waler", self.HIGH, 0), ("waler", self.LOW, 100))
        _, [connected], messages = reconnect((self.B21,), (self.LOW, self.HIGH), elevation_context=heights)
        self.assertEqual(("", ""), (connected.from_waler, connected.to_waler))
        self.assertEqual([("error", "BRACE_ONE_END_NOT_CONNECTED",
                           "B21 僅一端唯一連接圍令。（終點碰到 W6，但高程不同：斜撐 0.000 m、圍令 0.100 m）", ())],
                         summary(messages))

    def test_elevation_probe_finds_the_unique_other_elevation(self):
        from dxf_import.elevation_connection_assessment import assess_elevation_connection
        from tests.test_dxf_elevation_relations import context
        heights = context(("brace", self.B21, 0), ("waler", self.HIGH, 100), ("waler", self.LOW, 100))
        assessment = assess_elevation_connection("brace", self.B21, (self.LOW, self.HIGH), heights, ())
        self.assertEqual(("unique_complete", "pending"),
                         (assessment.cross_elevation_probe_status, assessment.presentation_category))
        # unify-manual-brace-reconnect-rule: a manual Brace uses the same rule.
        manual = replace(self.B21, selection_source="cad_manual")
        heights = context(("brace", manual, 0), ("waler", self.HIGH, 100), ("waler", self.LOW, 100))
        assessment = assess_elevation_connection("brace", manual, (self.LOW, self.HIGH), heights, ())
        self.assertEqual("unique_complete", assessment.cross_elevation_probe_status)

    def test_manual_brace_note_uses_the_same_rule(self):
        from tests.test_dxf_elevation_relations import context
        manual = replace(self.B21, selection_source="manual_candidate_points")
        heights = context(("brace", manual, 0), ("waler", self.HIGH, 0), ("waler", self.LOW, 100))
        _, [connected], messages = reconnect((manual,), (self.LOW, self.HIGH), elevation_context=heights)
        self.assertEqual(("", "", "manual_candidate_points"),
                         (connected.from_waler, connected.to_waler, connected.selection_source))
        self.assertEqual([("error", "BRACE_ONE_END_NOT_CONNECTED",
                           "B21 僅一端唯一連接圍令。（終點碰到 W6，但高程不同：斜撐 0.000 m、圍令 0.100 m）", ())],
                         summary(messages))

    def test_elevation_and_contact_face_notes_for_a_provisional_contact_face(self):
        # Review 1 finding 2 of unify-manual-brace-reconnect-rule: a provisional
        # Waler cannot be an endpoint at any elevation, so elevation is not the
        # sole reason.  explain-provisional-waler-brace-endpoints (user decision
        # 2026-12-18): both reasons are named.
        from tests.test_dxf_elevation_relations import context
        provisional = replace(self.LOW, contact_face_state="provisional")
        manual = replace(self.B21, selection_source="manual_candidate_points")
        heights = context(("brace", manual, 0), ("waler", self.HIGH, 0), ("waler", provisional, 100))
        _, [connected], messages = reconnect((manual,), (provisional, self.HIGH), elevation_context=heights)
        self.assertEqual(("", "", "manual_candidate_points"),
                         (connected.from_waler, connected.to_waler, connected.selection_source))
        self.assertEqual([("error", "BRACE_ONE_END_NOT_CONNECTED",
                           "B21 僅一端唯一連接圍令。（終點碰到 W6，但高程不同：斜撐 0.000 m、圍令 0.100 m，"
                           "且 W6 接觸面未確定）", ())],
                         summary(messages))

    def test_elevation_probe_reports_over_distance(self):
        from dxf_import.elevation_connection_assessment import assess_elevation_connection
        from tests.test_dxf_elevation_relations import context
        short = brace("B5", (3000.0, 4800.0), (3000.0, 1200.0))
        heights = context(("brace", short, 0), ("waler", self.HIGH, 100), ("waler", self.LOW, 100))
        assessment = assess_elevation_connection("brace", short, (self.LOW, self.HIGH), heights, ())
        self.assertEqual("over_distance", assessment.cross_elevation_probe_status)


class RecognitionBoundaryTests(unittest.TestCase):
    """Review 1: provisional contact faces and split-child identities."""

    LOW, HIGH = ResolveAutomaticBraceTests.LOW, ResolveAutomaticBraceTests.HIGH
    B21 = brace("B21", (3000.0, 5800.0), (3000.0, -120.0))

    def test_provisional_contact_face_keeps_the_brace_unresolved(self):
        provisional = replace(self.LOW, contact_face_state="provisional")
        result = resolve_automatic_brace(self.B21, (provisional, self.HIGH),
                                         formal_waler_envelope_facts((provisional, self.HIGH)), TOLERANCES)
        self.assertFalse(result.is_resolved)
        self.assertIn("WALER_CONTACT_FACE_UNRESOLVED", result.reason_codes)
        _, [connected], _ = reconnect((self.B21,), (provisional, self.HIGH))
        self.assertEqual(("", "", "unresolved"), (connected.from_waler, connected.to_waler, connected.selection_source))
        from dxf_import.elevation_connection_assessment import assess_elevation_connection
        from tests.test_dxf_elevation_relations import context
        heights = context(("brace", self.B21, 0), ("waler", self.HIGH, 100), ("waler", provisional, 100))
        assessment = assess_elevation_connection("brace", self.B21, (provisional, self.HIGH), heights, ())
        self.assertNotEqual("unique_complete", assessment.cross_elevation_probe_status)

    def test_competing_split_children_keep_their_own_ids(self):
        from dxf_import.waler_identity import WalerSubjectKey
        root = "waler:HS"
        left = Waler("WS1", (0.0, 0.0), (3000.0, 0.0), "W", ("HS",), ("LINE",), "existing_centerline", False, 0., 1.,
                     split_subject=WalerSubjectKey.fresh(root))
        right = Waler("WS2", (3000.0, 0.0), (6000.0, 0.0), "W", ("HS",), ("LINE",), "existing_centerline", False, 0.,
                      1., split_subject=WalerSubjectKey.fresh(root))
        member = brace("B6", (3000.0, 5800.0), (3000.0, 100.0))
        walers = (left, right, self.HIGH)
        result = resolve_automatic_brace(member, walers, formal_waler_envelope_facts(walers), TOLERANCES)
        [ambiguity] = result.ambiguities
        self.assertEqual("end", ambiguity.endpoint_name)
        self.assertEqual(["WS1", "WS2"], sorted(ambiguity.waler_ids))


class ManualBraceReconnectTests(unittest.TestCase):
    """unify-manual-brace-reconnect-rule task 1.1: manual endpoints are the Brace axis."""

    LOW, HIGH = ResolveAutomaticBraceTests.LOW, ResolveAutomaticBraceTests.HIGH

    def test_manual_points_250_to_600_mm_away_extend_along_the_axis(self):
        member = brace("B1", (3000.0, 5400.0), (3000.0, 600.0), selection_source="manual_candidate_points")
        _, [connected], messages = reconnect((member,), (self.LOW, self.HIGH))
        self.assertEqual(("W9", "W6"), (connected.from_waler, connected.to_waler))
        self.assertEqual(((3000.0, 5800.0), (3000.0, 200.0)), (connected.world_start, connected.world_end))
        self.assertEqual(["BRACE_AXIS_EXTENDED_TO_WALER"] * 2, [m.code for m in messages])

    def test_formal_end_is_the_axis_intersection_not_the_perpendicular_projection(self):
        member = brace("B2", (0.0, 5800.0), (3000.0, 100.0), selection_source="cad_manual")
        _, [connected], messages = reconnect((member,), (self.LOW, self.HIGH))
        self.assertEqual(("W9", "W6"), (connected.from_waler, connected.to_waler))
        x, y = connected.world_end
        self.assertAlmostEqual(200.0, y)
        self.assertAlmostEqual(5600.0 / 5700.0 * 3000.0, x)  # 2947.4, not the projected 3000.0
        self.assertEqual([], summary(messages))

    def test_provisional_contact_face_keeps_a_manual_brace_unconnected(self):
        provisional = replace(self.LOW, contact_face_state="provisional")
        for source in ("cad_manual", "manual_candidate_points"):
            with self.subTest(source):
                member = brace("B5", (3000.0, 5800.0), (3000.0, 200.0), selection_source=source)
                _, [connected], _ = reconnect((member,), (provisional, self.HIGH))
                self.assertEqual(("", "", source), (connected.from_waler, connected.to_waler, connected.selection_source))

    def test_failed_contact_adjustment_brace_becomes_unresolved(self):
        member = brace("B3", (3000.0, 5800.0), (3000.0, 3000.0), selection_source="waler_contact_adjustment")
        _, [connected], messages = reconnect((member,), (self.LOW, self.HIGH))
        self.assertEqual(("", "", "unresolved"), (connected.from_waler, connected.to_waler, connected.selection_source))
        self.assertEqual(["BRACE_ONE_END_NOT_CONNECTED"], [m.code for m in messages])


class ManualSelectionFlowTests(unittest.TestCase):
    """Task 1.2: the full candidate-point selection flow uses the same rule."""

    LOW, HIGH = ResolveAutomaticBraceTests.LOW, ResolveAutomaticBraceTests.HIGH

    def apply(self, start, end):
        from dxf_import.candidate_points import apply_candidate_point_selection
        from dxf_import.models import CandidatePoint
        from tests.test_brace_elevation_blocked_notes import result_with
        points = (CandidatePoint("P1", start, start, "endpoint", "起點"),
                  CandidatePoint("P2", end, end, "endpoint", "終點"))
        member = replace(brace("B1", (3000.0, 5000.0), (3000.0, 1000.0), selection_source="auto"),
                         candidate_points=points)
        result = apply_candidate_point_selection(result_with((member,), (self.LOW, self.HIGH), None),
                                                 "B1", "P1", "P2", TOLERANCES, allow_current_blockers=True)
        [connected] = result.braces
        return connected, result.messages

    def test_points_on_the_contact_lines_connect_as_before(self):
        connected, _ = self.apply((3000.0, 5800.0), (3000.0, 200.0))
        self.assertEqual(("W9", "W6", "manual_candidate_points"),
                         (connected.from_waler, connected.to_waler, connected.selection_source))
        self.assertEqual(((3000.0, 5800.0), (3000.0, 200.0)), (connected.world_start, connected.world_end))

    def test_points_short_of_the_walers_extend_along_the_axis(self):
        connected, messages = self.apply((3000.0, 5400.0), (3000.0, 600.0))
        self.assertEqual(("W9", "W6"), (connected.from_waler, connected.to_waler))
        self.assertEqual(((3000.0, 5800.0), (3000.0, 200.0)), (connected.world_start, connected.world_end))
        self.assertEqual(2, sum(m.code == "BRACE_AXIS_EXTENDED_TO_WALER" for m in messages))


class PendingPairWarningTests(unittest.TestCase):
    """Task 2.1: the pre-apply warning follows the same rule (Braces only)."""

    LOW, HIGH = ResolveAutomaticBraceTests.LOW, ResolveAutomaticBraceTests.HIGH

    def warnings(self, start, end, walers=None):
        from dxf_import.models import CandidatePoint
        from dxf_import.validation import validate_candidate_point_pair
        points = (CandidatePoint("P1", start, start, "endpoint", "起點"),
                  CandidatePoint("P2", end, end, "endpoint", "終點"))
        member = replace(brace("B1", start, end), candidate_points=points)
        messages = validate_candidate_point_pair(member, "P1", "P2", TOLERANCES, walers or (self.LOW, self.HIGH))
        return [m.message for m in messages if m.code == "CANDIDATE_ENDPOINT_NOT_NEAR_WALER"]

    def test_no_warning_when_the_rule_connects_beyond_250_mm(self):
        self.assertEqual([], self.warnings((3000.0, 5400.0), (3000.0, -120.0)))  # extension; inside the body

    def test_warning_kept_when_the_rule_cannot_connect(self):
        self.assertEqual(["B1 終點距圍令內側線 2800.0 mm，套用後可能無法連接。"],
                         self.warnings((3000.0, 5800.0), (3000.0, 3000.0)))

    def test_warning_kept_for_a_provisional_contact_face(self):
        provisional = replace(self.LOW, contact_face_state="provisional")
        # explain-provisional-waler-brace-endpoints D4: the reason is named.
        self.assertEqual(["B1 終點碰到 W6，但 W6 接觸面未確定，套用後無法連接。"],
                         self.warnings((3000.0, 5800.0), (3000.0, -120.0), (provisional, self.HIGH)))

    def test_warning_for_a_provisional_contact_face_within_250_mm(self):
        # Review 1 finding 1: the formal rule cannot connect, so warn even
        # though the endpoint is within the connection tolerance.
        provisional = replace(self.LOW, contact_face_state="provisional")
        # explain-provisional-waler-brace-endpoints D4: the reason is named.
        self.assertEqual(["B1 終點碰到 W6，但 W6 接觸面未確定，套用後無法連接。"],
                         self.warnings((3000.0, 5800.0), (3000.0, 100.0), (provisional, self.HIGH)))
        self.assertEqual([], self.warnings((3000.0, 5800.0), (3000.0, 100.0)))

    def test_warning_names_competing_walers(self):
        twin = body_waler("W7", 10.0, contact_side=1)
        [message] = self.warnings((3000.0, 5800.0), (3000.0, 150.0), (self.LOW, twin, self.HIGH))
        self.assertRegex(message, r"^B1 終點同時接近 W[67]、W[67]，無法唯一決定，套用後無法連接。$")

    def test_warning_for_the_y05_b5_pick(self):
        # Y05 first floor B5 picking W1 -> W9 (W9 provisional, same elevation).
        provisional = replace(self.LOW, id="W9", contact_face_state="provisional")
        high = replace(self.HIGH, id="W1")
        member_messages = self.warnings((3000.0, 5800.0), (3000.0, 200.0), (provisional, high))
        self.assertEqual(["B1 終點碰到 W9，但 W9 接觸面未確定，套用後無法連接。"], member_messages)
        self.assertNotIn("0.0 mm", member_messages[0])


class ProvisionalContactFaceExplanationTests(unittest.TestCase):
    """explain-provisional-waler-brace-endpoints tasks 1.1-3.1."""

    LOW, HIGH = ResolveAutomaticBraceTests.LOW, ResolveAutomaticBraceTests.HIGH
    B21 = brace("B21", (3000.0, 5800.0), (3000.0, -120.0))

    def blockers(self, member, walers, heights=None):
        from dxf_import.brace_waler_connection import brace_endpoint_blockers
        compatible = (None if heights is None
                      else (lambda waler: heights.compatible("brace", member, "waler", waler)))
        return [(item.endpoint_name, item.waler.id, item.elevation_blocked, item.contact_unresolved)
                for item in brace_endpoint_blockers(member, walers, compatible, TOLERANCES)]

    def test_endpoint_blockers_cover_the_four_cases(self):
        from tests.test_dxf_elevation_relations import context
        provisional = replace(self.LOW, contact_face_state="provisional")
        other = context(("brace", self.B21, 0), ("waler", self.HIGH, 0), ("waler", self.LOW, 100))
        self.assertEqual([("end", "W6", True, False)], self.blockers(self.B21, (self.LOW, self.HIGH), other))
        same = context(("brace", self.B21, 0), ("waler", self.HIGH, 0), ("waler", provisional, 0))
        self.assertEqual([("end", "W6", False, True)], self.blockers(self.B21, (provisional, self.HIGH), same))
        self.assertEqual([("end", "W6", False, True)], self.blockers(self.B21, (provisional, self.HIGH)))
        both = context(("brace", self.B21, 0), ("waler", self.HIGH, 0), ("waler", provisional, 100))
        self.assertEqual([("end", "W6", True, True)], self.blockers(self.B21, (provisional, self.HIGH), both))
        twin = replace(body_waler("W7", 10.0, contact_side=1), contact_face_state="provisional")
        competing = brace("B2", (3000.0, 5800.0), (3000.0, 150.0))
        heights = context(("brace", competing, 0), ("waler", self.HIGH, 0), ("waler", self.LOW, 100),
                          ("waler", twin, 100))
        self.assertEqual([], self.blockers(competing, (self.LOW, twin, self.HIGH), heights))
        from dxf_import.brace_waler_connection import elevation_blocked_brace_endpoints
        self.assertEqual((), elevation_blocked_brace_endpoints(
            self.B21, (provisional, self.HIGH), lambda waler: waler.id != "W6", TOLERANCES))

    def test_one_provisional_end_reconnects_as_one_end_with_a_note(self):
        provisional = replace(self.LOW, id="W9", contact_face_state="provisional")
        high = replace(self.HIGH, id="W1")
        for source in ("unresolved", "manual_candidate_points"):
            with self.subTest(source):
                member = brace("B5", (3000.0, 5800.0), (3000.0, 200.0), selection_source=source)
                _, [connected], messages = reconnect((member,), (provisional, high))
                self.assertEqual(("", "", source),
                                 (connected.from_waler, connected.to_waler, connected.selection_source))
                self.assertEqual([("error", "BRACE_ONE_END_NOT_CONNECTED",
                                   "B5 僅一端唯一連接圍令。（終點碰到 W9，但 W9 接觸面未確定）", ())],
                                 summary(messages))

    def test_two_provisional_ends_reconnect_as_not_connected(self):
        low = replace(self.LOW, contact_face_state="provisional")
        high = replace(self.HIGH, id="W10", contact_face_state="provisional")
        member = brace("B6", (3000.0, 5800.0), (3000.0, 200.0))
        _, _, messages = reconnect((member,), (low, high))
        self.assertEqual([("error", "BRACE_NOT_CONNECTED",
                           "B6 兩端皆未唯一連接圍令。（起點碰到 W10、終點碰到 W6，但接觸面未確定）", ())],
                         summary(messages))

    def test_note_is_idempotent(self):
        from dxf_import.candidate_points import annotate_brace_elevation_blocks
        from tests.test_dxf_elevation_relations import context
        provisional = replace(self.LOW, contact_face_state="provisional")
        heights = context(("brace", self.B21, 0), ("waler", self.HIGH, 0), ("waler", provisional, 100))
        _, _, messages = reconnect((self.B21,), (provisional, self.HIGH), elevation_context=heights)
        again = annotate_brace_elevation_blocks(messages, (self.B21,), (provisional, self.HIGH), heights, TOLERANCES)
        self.assertEqual(summary(messages), summary(again))
        plain = annotate_brace_elevation_blocks(again, (self.B21,), (provisional, self.HIGH), None, TOLERANCES)
        self.assertEqual(["B21 僅一端唯一連接圍令。（終點碰到 W6，但 W6 接觸面未確定）"], [m.message for m in plain])

    def test_retained_messages_are_annotated_without_elevation_data(self):
        from dxf_import.elevation_relations import revalidate_elevation_relations
        from dxf_import.models import ValidationMessage
        from tests.test_brace_elevation_blocked_notes import result_with
        provisional = replace(self.LOW, contact_face_state="provisional")
        recognised = ValidationMessage("error", "BRACE_ONE_END_NOT_CONNECTED", "斜撐僅一端唯一連接圍令，整支斜撐維持未解析。",
                                       "brace", ("HB21",))
        result = revalidate_elevation_relations(
            result_with((self.B21,), (provisional, self.HIGH), None, (recognised,)), TOLERANCES)
        self.assertIn("斜撐僅一端唯一連接圍令，整支斜撐維持未解析。（終點碰到 W6，但 W6 接觸面未確定）",
                      [m.message for m in result.messages])

    def test_design_zone_eligibility_is_unchanged_by_the_new_message(self):
        from bracing_optimizer.domain.member_design import (MemberAssignment, MemberDesignSettings,
                                                            MemberDesignZone, ZoneForms)
        from dxf_import.design_zones import ReviewDesignState, member_design_entries
        from dxf_import.member_elevations import elevation_identity
        from dxf_import.validation import build_problem_records, build_review_items
        from tests.test_brace_elevation_blocked_notes import result_with
        from tests.test_dxf_elevation_relations import context
        provisional = replace(self.LOW, id="W9", contact_face_state="provisional")
        high = replace(self.HIGH, id="W1")
        member = brace("B5", (3000.0, 5800.0), (3000.0, 200.0), selection_source="manual_candidate_points")
        walers = (provisional, high)
        _, _, messages = reconnect((member,), walers)
        self.assertEqual(["BRACE_ONE_END_NOT_CONNECTED"], [m.code for m in messages])
        key = elevation_identity("brace", member)
        state = ReviewDesignState(MemberDesignSettings(
            forms=(), zones=(MemberDesignZone("Z", "Z", 0, ZoneForms()),),
            assignments=(MemberAssignment("brace", key, "Z"),)))
        heights = context(("brace", member, 0), ("waler", provisional, 0), ("waler", high, 0))

        def eligibility(extra):
            result = result_with((member,), walers, heights, tuple(extra))
            items = build_review_items(result, build_problem_records(result, TOLERANCES))
            [brace_item] = [item for item in items if item.role == "brace"]
            [entry] = [entry for entry in member_design_entries(result, items, state, tolerances=TOLERANCES)
                       if entry.role == "brace"]
            return brace_item.elevation_connection_assessment.design_zone_eligible, entry.eligible

        self.assertEqual(eligibility(()), eligibility(messages))

    def recognition_codes(self, member, walers):
        """The recognition verdict over the same envelopes, mapped as recognition does."""
        from dxf_import.recognition import _brace_message_codes
        from dxf_import.waler_contact_face import (CanonicalWalerContactLine, MemberGeometryFacts,
                                                   build_brace_terminal_verdicts_from_contact_lines,
                                                   build_member_terminal_evidence)
        facts = formal_waler_envelope_facts(walers)
        geometry = MemberGeometryFacts("brace", member.source_handles, (member.start, member.end),
                                       allow_axis_extension=True)
        topology = build_member_terminal_evidence((geometry,), facts, TOLERANCES)
        lines = tuple(CanonicalWalerContactLine(w.source_handles, (w.start, w.end), w.split_subject, w.double_waler)
                      for w in walers if w.contact_face_state == "formal")
        [verdict] = build_brace_terminal_verdicts_from_contact_lines((geometry,), topology, lines, TOLERANCES)
        return verdict, [code for code in _brace_message_codes(verdict)
                         if code.startswith("BRACE_") or code == "WALER_CONTACT_FINALIZE_FAILED"]

    def test_recognition_gives_the_same_code_as_reconnection(self):
        member = brace("B5", (3000.0, 5800.0), (3000.0, 200.0))
        one = (replace(self.LOW, contact_face_state="provisional"), self.HIGH)
        two = (one[0], replace(self.HIGH, contact_face_state="provisional"))
        cases = [(member, one, "BRACE_ONE_END_NOT_CONNECTED", 1), (member, two, "BRACE_NOT_CONNECTED", 2),
                 # review_1 finding 1: one end on a provisional face, the other
                 # without any relation -> no formal end in both paths.
                 (brace("B7", (3000.0, 3000.0), (3000.0, 200.0)), one, "BRACE_NOT_CONNECTED", 1)]
        for member, walers, expected, unresolved in cases:
            with self.subTest(member=member.id, expected=expected):
                verdict, codes = self.recognition_codes(member, walers)
                self.assertEqual(unresolved, len(verdict.contact_unresolved_terminals))
                self.assertEqual([expected], codes)
                _, _, messages = reconnect((member,), walers)
                self.assertEqual([expected], [m.code for m in messages])


if __name__ == "__main__":
    unittest.main()
