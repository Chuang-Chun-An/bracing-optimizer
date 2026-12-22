"""Brace endpoints blocked only by elevation get an explain-only note.

Change fix-brace-initial-zone-and-elevation-messages (D2, tasks 2.1-2.3).
The note never changes connection results, codes, severity or handles.
"""
from __future__ import annotations

from dataclasses import replace
import unittest

from dxf_import.candidate_points import connect_components_to_walers
from dxf_import.elevation_relations import revalidate_elevation_relations
from dxf_import.models import Brace, DXFImportResult, GeometryTolerances, Waler
from tests.test_dxf_elevation_relations import context
from tests.sample_dxf_assets import Y29_FIRST_FLOOR_DXF_PATH

UNCONNECTED = {"BRACE_NOT_CONNECTED", "BRACE_ONE_END_NOT_CONNECTED"}


def waler(identifier, start, end):
    return Waler(identifier, start, end, "W", (f"H{identifier}",), ("LINE",),
                 "existing_centerline", False, 0., 1.)


def brace(identifier, start, end):
    return Brace(identifier, start, end, "B", (f"H{identifier}",), ("LINE",),
                 "existing_centerline", False, 0., "", "", 1.)


W1 = waler("W1", (0., -1000.), (0., 6000.))
W3 = waler("W3", (-1000., 0.), (10000., 0.))
W5 = waler("W5", (-1000., 5000.), (10000., 5000.))
BOTH = brace("B1", (2000., 0.), (5000., 5000.))
ONE = brace("B2", (0., 2000.), (4000., 5000.))
NOWHERE = brace("B3", (3000., 1500.), (6000., 3500.))


def connect(braces, walers, heights):
    return connect_components_to_walers((), braces, walers, GeometryTolerances(),
                                        atomic_brace_connections=True, elevation_context=heights)


def brace_messages(messages, member):
    return [m for m in messages if m.role == "brace" and set(member.source_handles) <= set(m.source_handles)]


class ElevationNoteTests(unittest.TestCase):
    def test_both_ends_blocked_only_by_elevation(self):
        heights = context(("brace", BOTH, 0), ("waler", W3, 100), ("waler", W5, 100), ("waler", W1, 100))
        _, braces, messages = connect((BOTH,), (W1, W3, W5), heights)
        self.assertEqual((braces[0].from_waler, braces[0].to_waler), ("", ""))
        [message] = brace_messages(messages, BOTH)
        self.assertEqual((message.severity, message.code, message.source_handles), ("error", "BRACE_NOT_CONNECTED", ("HB1",)))
        self.assertEqual(message.message,
                         "B1 兩端皆未唯一連接圍令。（起點碰到 W3、終點碰到 W5，但高程不同：斜撐 0.000 m、圍令 0.100 m）")
        # Without elevation the same code/text appears, only without the note.
        _, _, plain = connect_components_to_walers((), (BOTH,), (), GeometryTolerances(), atomic_brace_connections=True)
        self.assertEqual([(m.severity, m.code, m.source_handles, m.member_ids) for m in plain],
                         [(message.severity, message.code, message.source_handles, message.member_ids)])

    def test_one_end_same_elevation_other_end_blocked(self):
        heights = context(("brace", ONE, 0), ("waler", W1, 0), ("waler", W3, 0), ("waler", W5, 100))
        _, braces, messages = connect((ONE,), (W1, W3, W5), heights)
        self.assertEqual((braces[0].from_waler, braces[0].to_waler), ("", ""))
        [message] = brace_messages(messages, ONE)
        self.assertEqual(message.code, "BRACE_ONE_END_NOT_CONNECTED")
        self.assertTrue(message.message.endswith("（終點碰到 W5，但高程不同：斜撐 0.000 m、圍令 0.100 m）"), message.message)
        self.assertNotIn("起點碰到", message.message)

    def test_missing_elevation_reads_as_unset(self):
        heights = context(("brace", ONE, 0), ("waler", W1, 0), ("waler", W3, 0))
        _, _, messages = connect((ONE,), (W1, W3, W5), heights)
        [message] = brace_messages(messages, ONE)
        self.assertTrue(message.message.endswith("（終點碰到 W5，但高程不同：斜撐 0.000 m、圍令 未設定）"), message.message)

    def test_different_waler_levels_are_listed_per_waler(self):
        heights = context(("brace", BOTH, 0), ("waler", W3, 100), ("waler", W5, 200), ("waler", W1, 0))
        _, _, messages = connect((BOTH,), (W1, W3, W5), heights)
        [message] = brace_messages(messages, BOTH)
        self.assertTrue(message.message.endswith(
            "（起點碰到 W3、終點碰到 W5，但高程不同：斜撐 0.000 m、圍令 W3 0.100 m、W5 0.200 m）"), message.message)

    def test_no_note_without_unique_geometry(self):
        # No Waler within reach even when elevation is ignored.
        heights = context(("brace", NOWHERE, 0), ("waler", W3, 100), ("waler", W5, 100))
        _, _, messages = connect((NOWHERE,), (W3, W5), heights)
        [message] = brace_messages(messages, NOWHERE)
        self.assertEqual(message.message, "B3 兩端皆未唯一連接圍令。")
        # Two equally near other-elevation Walers compete for the end.
        low = waler("W6", (-1000., 4990.), (10000., 4990.))
        high = waler("W7", (-1000., 5010.), (10000., 5010.))
        heights = context(("brace", ONE, 0), ("waler", W1, 0), ("waler", low, 100), ("waler", high, 100))
        _, _, messages = connect((ONE,), (W1, low, high), heights)
        self.assertTrue(brace_messages(messages, ONE))
        self.assertFalse(any("高程不同" in m.message for m in messages), [m.message for m in messages])

    def test_colliding_brace_handles_get_no_note(self):
        twin = replace(ONE, id="B9", source_handles=BOTH.source_handles)
        heights = context(("brace", BOTH, 0), ("waler", W1, 0), ("waler", W3, 100), ("waler", W5, 100))
        _, _, messages = connect((BOTH, twin), (W1, W3, W5), heights)
        owned = brace_messages(messages, BOTH)
        self.assertEqual(2, len(owned))
        self.assertFalse(any("高程不同" in m.message for m in owned), [m.message for m in owned])

    def test_same_elevation_competition_is_not_an_elevation_reason(self):
        heights = context(("brace", BOTH, 0), ("waler", W1, 0), ("waler", W3, 0), ("waler", W5, 0))
        _, braces, messages = connect((BOTH,), (W1, W3, W5), heights)
        self.assertEqual((braces[0].from_waler, braces[0].to_waler), ("W3", "W5"))
        self.assertFalse(any("高程不同" in m.message for m in messages))


def result_with(braces, walers, heights, messages=()):
    return DXFImportResult(
        source_path="notes.dxf", layer_names=("W", "B"), selected_layers={}, layer_info=(),
        walers=tuple(walers), struts=(), braces=tuple(braces), columns=(), beams=(), corner_braces=(),
        entity_debug=(), messages=tuple(messages), source_entity_counts={}, elevation_context=heights)


class RevalidationNoteTests(unittest.TestCase):
    def setUp(self):
        self.heights = context(("brace", ONE, 0), ("waler", W1, 0), ("waler", W3, 0), ("waler", W5, 100))
        tolerances = GeometryTolerances()
        recognised = revalidate_elevation_relations(result_with((ONE,), (W1, W3, W5), self.heights),
                                                    tolerances, reconnect=True)
        self.recognised = recognised

    def notes(self, result):
        return [(m.code, m.message) for m in brace_messages(result.messages, ONE) if m.code in UNCONNECTED]

    def test_revalidation_without_reconnect_keeps_the_same_note(self):
        expected = self.notes(self.recognised)
        self.assertEqual(len(expected), 1)
        self.assertIn("終點碰到 W5", expected[0][1])
        again = revalidate_elevation_relations(self.recognised, GeometryTolerances())
        self.assertEqual(self.notes(again), expected)
        # A retained recognition-time reason (no member id, sorted handles)
        # gets the same note once, and only once.
        reason = replace(brace_messages(self.recognised.messages, ONE)[0], code="BRACE_ONE_END_NOT_CONNECTED",
                         message="斜撐僅一端唯一連接圍令，整支斜撐維持未解析。")
        staged = replace(self.recognised, messages=(*(m for m in self.recognised.messages
                                                     if not brace_messages((m,), ONE)), reason))
        for _ in range(2):
            staged = revalidate_elevation_relations(staged, GeometryTolerances())
            self.assertEqual(self.notes(staged), [(
                "BRACE_ONE_END_NOT_CONNECTED",
                "斜撐僅一端唯一連接圍令，整支斜撐維持未解析。（終點碰到 W5，但高程不同：斜撐 0.000 m、圍令 0.100 m）")])
            [kept] = [m for m in brace_messages(staged.messages, ONE) if m.code in UNCONNECTED]
            self.assertEqual((kept.severity, kept.role, kept.source_handles, kept.member_ids),
                             (reason.severity, reason.role, reason.source_handles, reason.member_ids))

    def test_brace_without_elevation_keeps_one_note_before_missing_suffix(self):
        from dxf_import.elevation_missing_diagnostics import MISSING_ELEVATION_SUFFIX
        heights = context(("waler", W1, 0), ("waler", W3, 0), ("waler", W5, 100))
        staged = revalidate_elevation_relations(result_with((ONE,), (W1, W3, W5), heights),
                                                GeometryTolerances(), reconnect=True)
        reason = replace(brace_messages(staged.messages, ONE)[0], code="BRACE_ONE_END_NOT_CONNECTED",
                         message="斜撐僅一端唯一連接圍令，整支斜撐維持未解析。")
        staged = replace(staged, messages=(*(m for m in staged.messages if not brace_messages((m,), ONE)), reason))
        expected = ("斜撐僅一端唯一連接圍令，整支斜撐維持未解析。"
                    "（起點碰到 W1、終點碰到 W5，但高程不同：斜撐 未設定、圍令 W1 0.000 m、W5 0.100 m）"
                    + MISSING_ELEVATION_SUFFIX)
        for _ in range(3):
            staged = revalidate_elevation_relations(staged, GeometryTolerances())
            self.assertEqual([m for _, m in self.notes(staged)], [expected])

    def test_moving_brace_to_the_waler_elevation_connects_without_note(self):
        # Every Waler at 100 mm and the Brace moved there: the ordinary rule connects it.
        heights = context(("brace", BOTH, 100), ("waler", W1, 100), ("waler", W3, 100), ("waler", W5, 100))
        before = revalidate_elevation_relations(
            result_with((BOTH,), (W1, W3, W5),
                        context(("brace", BOTH, 0), ("waler", W1, 100), ("waler", W3, 100), ("waler", W5, 100))),
            GeometryTolerances(), reconnect=True)
        self.assertTrue(any("高程不同" in m.message for m in before.messages))
        after = revalidate_elevation_relations(replace(before, elevation_context=heights),
                                               GeometryTolerances(), reconnect=True)
        self.assertEqual((after.braces[0].from_waler, after.braces[0].to_waler), ("W3", "W5"))
        self.assertFalse(any(m.code in UNCONNECTED or "高程不同" in m.message for m in after.messages))


# B21: its end lies inside W6's body, 80 mm from the far face and 320 mm
# from the contact face.  Recognition and reconnection share one endpoint
# rule (change unify-brace-reconnect-rule, user decision 2026-12-17).
Y29_B21 = ("16A016",)


class _LiftedBrace:
    """The y29 elevations with one Brace moved to another elevation."""

    def __init__(self, base, handles, value_mm):
        self.base, self.handles, self.value_mm = base, handles, value_mm

    def reading(self, role, member):
        reading = self.base.reading(role, member)
        if role == "brace" and tuple(member.source_handles) == self.handles:
            return replace(reading, value_mm=self.value_mm, requires_review=False)
        return reading

    def compatible(self, first_role, first, second_role, second):
        from dxf_import.elevation_context import same_member_elevation
        return same_member_elevation(self.reading(first_role, first), self.reading(second_role, second))


@unittest.skipUnless(Y29_FIRST_FLOOR_DXF_PATH.exists(), "y29 first-floor asset missing")
class Y29BraceElevationTests(unittest.TestCase):
    """Slow: y29 first floor, 32 connection-failed Braces at the 0 mm initial elevation."""

    @classmethod
    def setUpClass(cls):
        from dxf_import.importer import DXFImporter
        from dxf_import.review_workflow import DXFReviewWorkflow
        from tests.test_corner_brace_block_connector_lines import Y29_LAYER_ROLES
        importer = DXFImporter(str(Y29_FIRST_FLOOR_DXF_PATH)).read()
        workflow = DXFReviewWorkflow(importer, str(Y29_FIRST_FLOOR_DXF_PATH),
                                     support_design_enabled=True, support_design_version=2)
        workflow.recognize({layer: role for layer, role in Y29_LAYER_ROLES.items()
                            if layer in importer.layer_names})
        cls.workflow = workflow
        cls.recognised = workflow.world_result
        cls.reconnected = revalidate_elevation_relations(cls.recognised, importer.tolerances, reconnect=True)

    def outcome(self, result):
        return {tuple(b.source_handles): (b.from_waler, b.to_waler,
                                          sorted((m.code, m.message[m.message.find("（"):] if "（" in m.message else "")
                                                 for m in brace_messages(result.messages, b)))
                for b in result.braces}

    def test_unresolved_braces_join_the_zero_zone(self):
        settings = self.workflow.support_design_state.settings
        zones = {zone.id: zone.elevation_mm for zone in settings.zones}
        braces = [a for a in settings.assignments if a.role == "brace"]
        self.assertEqual(32, len(braces))
        self.assertEqual({0}, {zones[a.zone_id] for a in braces})
        self.assertEqual({"unresolved"}, {b.selection_source for b in self.recognised.braces})
        context = self.recognised.elevation_context
        self.assertEqual({0}, {context.reading("brace", b).value_mm for b in self.recognised.braces})
        handles = {h for b in self.recognised.braces for h in b.source_handles}
        self.assertFalse([m for m in self.recognised.messages
                          if m.code == "ELEVATION_MISSING_ROOT_CAUSE" and handles & set(m.source_handles)])

    def test_recognition_and_reconnection_give_the_same_elevation_notes(self):
        before, after = self.outcome(self.recognised), self.outcome(self.reconnected)
        self.assertEqual(before.keys(), after.keys())
        notes = lambda outcome: {key: [note for _, note in value[2]] for key, value in outcome.items()}
        self.assertEqual(notes(before), notes(after))
        # B28/B29 touch W15, whose contact face is provisional, so elevation is
        # not the sole reason (unify-manual-brace-reconnect-rule review_1
        # finding 2); both reasons are named (explain-provisional-waler-brace-
        # endpoints, user decision 2026-12-18), so 23 Braces carry a note.
        self.assertEqual(23, sum(any(note for note in value) for value in notes(before).values()))
        both = "（起點碰到 W15，但高程不同：斜撐 0.000 m、圍令 0.100 m，且 W15 接觸面未確定）"
        self.assertEqual(2, sum(both in value for value in notes(before).values()))
        self.assertEqual(before, after)
        # At 0 mm only W6 shares B21's elevation; its end inside W6 connects.
        self.assertEqual(["BRACE_ONE_END_NOT_CONNECTED"], [c for c, _ in after[Y29_B21][2]])

    def test_b21_moved_to_the_w13_elevation_connects_on_w13(self):
        b21 = next(b for b in self.recognised.braces if tuple(b.source_handles) == Y29_B21)
        walers = {w.id: w for w in self.recognised.walers}
        context = self.recognised.elevation_context
        self.assertEqual((0, 100, 100), tuple(context.reading("waler", walers[i]).value_mm for i in ("W6", "W13", "W9")))
        lifted = _LiftedBrace(context, Y29_B21, 100)
        _, [connected], messages = connect_components_to_walers(
            (), (b21,), self.recognised.walers, GeometryTolerances(), atomic_brace_connections=True,
            elevation_context=lifted)
        self.assertEqual({"W13", "W9"}, {connected.from_waler, connected.to_waler})
        on_w13 = connected.world_start if connected.from_waler == "W13" else connected.world_end
        w13 = walers["W13"]
        from dxf_import.geometry import _segment_distance
        self.assertLess(_segment_distance(on_w13, w13.world_start, w13.world_end), 1e-6)
        self.assertFalse([m for m in brace_messages(messages, b21) if m.severity in {"error", "critical"}])


if __name__ == "__main__":
    unittest.main()
