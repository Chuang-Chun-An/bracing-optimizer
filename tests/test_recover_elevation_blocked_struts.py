"""recover-elevation-blocked-block-struts: elevation only gates connection.

A block Strut whose span the same-elevation Walers cannot decide uses every
Waler for its span, so it stays a formal, displayed, unconnected Strut that the
design zones can repair; Waler sides use it as evidence as before.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from bracing_optimizer.domain.member_design import MemberAssignment, MemberDesignSettings, MemberDesignZone
from dxf_import.elevation_connection_assessment import RELATION_PROBLEM_CODES
from dxf_import.importer import DXFImporter
import dxf_import.importer as importer_module
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_dxf_bim_block_recognition import (
    BRACE_LAYER, STRUT_LAYER, WALER_LAYER, _add_fragmented_strut_insert,
    _add_horizontal_strut_walers, _new_document,
)

ROLES = {STRUT_LAYER: "strut", BRACE_LAYER: "brace", WALER_LAYER: "waler"}
SPAN = "BIM_BLOCK_WALER_SPAN_INCOMPLETE"
CONTACT = "WALER_CONTACT_FACE_UNRESOLVED"
DROPS = (("strut:",), ("waler:",), ("strut:", "waler:"))


class ElevationOnlyGatesConnectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._folder = tempfile.TemporaryDirectory()
        cls.path = Path(cls._folder.name) / "bim.dxf"
        document = _new_document()
        _add_horizontal_strut_walers(document)
        cls.root = _add_fragmented_strut_insert(document).dxf.handle
        document.saveas(cls.path)
        cls.sessions = {drop: cls.recognize(drop) for drop in ((), *DROPS)}

    @classmethod
    def tearDownClass(cls):
        cls._folder.cleanup()

    @classmethod
    def recognize(cls, drop):
        session = DXFReviewWorkflow(DXFImporter(cls.path).read(), cls.path,
                                    support_design_enabled=True, support_design_version=2)
        original = DXFReviewWorkflow._new_source_values
        with patch.object(DXFReviewWorkflow, "_new_source_values",
                          lambda workflow, roles: tuple(v for v in original(workflow, roles)
                                                        if not any(v[0].startswith(p) for p in drop))):
            session.recognize(ROLES)
        return session

    def strut_problems(self, session):
        return [problem for item in session.review_items if item.role == "strut"
                for problem in item.problems if str(problem.severity).lower() in {"error", "critical"}]

    def test_complete_elevations_connect_as_before(self):
        world = self.sessions[()].world_result
        self.assertEqual([(s.from_waler, s.to_waler) for s in world.struts], [("W1", "W2")])
        self.assertFalse([m for m in world.messages if m.code in {SPAN, CONTACT}])

    def test_missing_elevation_keeps_a_formal_unconnected_strut(self):
        complete = self.sessions[()].world_result.struts[0]
        for drop in DROPS:
            with self.subTest(drop=drop):
                world = self.sessions[drop].world_result
                self.assertEqual(len(world.struts), 1)
                strut = world.struts[0]
                self.assertEqual((strut.from_waler, strut.to_waler), ("", ""))
                self.assertEqual(tuple(strut.source_handles), tuple(complete.source_handles))
                # Same axis and span between the Walers; only a connection
                # trims the ends to the contact faces.
                (sx, sy), (ex, ey) = sorted((strut.start, strut.end))
                (cx0, cy0), (cx1, cy1) = sorted((complete.start, complete.end))
                self.assertEqual((sy, ey), (cy0, cy1))
                self.assertLessEqual(sx, cx0)
                self.assertGreaterEqual(ex, cx1)
                self.assertLess(cx0 - sx, 500.0)
                self.assertLess(ex - cx1, 500.0)
                self.assertFalse([m for m in world.messages if m.code == SPAN])

    def test_strut_problems_are_connection_only(self):
        for drop in DROPS:
            with self.subTest(drop=drop):
                problems = self.strut_problems(self.sessions[drop])
                self.assertTrue(problems)
                self.assertEqual({p.code for p in problems} - RELATION_PROBLEM_CODES, set())
                self.assertFalse([m for m in self.sessions[drop].world_result.messages
                                  if m.code == CONTACT and m.role == "strut"])

    def test_strut_and_walers_are_assignable_and_walers_find_their_side(self):
        for drop in DROPS:
            with self.subTest(drop=drop):
                session = self.sessions[drop]
                entries = {(e.role, e.member_id): e.eligible for e in session.support_design_entries()}
                self.assertEqual(entries, {("waler", "W1"): True, ("waler", "W2"): True, ("strut", "S1"): True})
                self.assertEqual({w.contact_face_state for w in session.world_result.walers}, {"formal"})

    def test_missing_list_holds_the_formal_strut(self):
        self.assertEqual([(r, i) for r, i, _ in self.sessions[("strut:",)].missing_elevations()], [("strut", "S1")])
        both = self.sessions[("strut:", "waler:")].missing_elevations()
        self.assertEqual(sorted((r, i) for r, i, _ in both), [("strut", "S1"), ("waler", "W1"), ("waler", "W2")])

    def test_assigning_the_right_elevation_connects_and_a_wrong_one_stays_repairable(self):
        session = self.recognize(("strut:", "waler:"))
        entries = session.support_design_entries()
        for value, expected in ((500, ("", "")), (0, ("W1", "W2"))):
            with self.subTest(value=value):
                settings = MemberDesignSettings(
                    zones=(MemberDesignZone("A", "A", 0), MemberDesignZone("B", "B", value)),
                    assignments=tuple(MemberAssignment(e.role, e.key, "B" if e.role == "strut" else "A")
                                      for e in entries if e.role in {"strut", "waler"}))
                session.set_support_design_settings(settings, expected_revision=session.revision,
                                                    source_fingerprint=session._current_source_fingerprint())
                world = session.world_result
                self.assertEqual([(s.from_waler, s.to_waler) for s in world.struts], [expected])
                strut_entry = [e for e in session.support_design_entries() if e.role == "strut"]
                self.assertEqual([(e.member_id, e.eligible, e.zone_id) for e in strut_entry], [("S1", True, "B")])
        self.assertFalse(session.missing_elevations())


class Y1AClearedZoneTests(unittest.TestCase):
    """A cleared zone height keeps block Struts and CornerBraces; connections stay same-elevation."""

    def test_cleared_zone_keeps_members_and_connects_same_elevation_only(self):
        import logging
        from bracing_optimizer.domain.member_design import BeamDesignSetting
        from dxf_import.importer import Y1A_LAYER_MAPPING
        from tests.sample_dxf_assets import Y1A_DXF_PATH
        from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles
        if not Y1A_DXF_PATH.is_file():
            self.skipTest("Y1A DXF asset unavailable")
        session = DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
                                    support_design_enabled=True, support_design_version=2)
        roles = _internal_layer_roles(session.importer, Y1A_LAYER_MAPPING)
        with patch.object(logging.getLogger("ezdxf"), "level", logging.ERROR):
            session.recognize(roles)
        struts, corners = len(session.world_result.struts), len(session.world_result.corner_braces)
        self.assertEqual(struts, 15)
        self.assertGreater(corners, 0)
        entries = session.support_design_entries()
        settings = MemberDesignSettings(
            zones=(MemberDesignZone("A", "A", -3500), MemberDesignZone("B", "B", -3500)),
            assignments=tuple(MemberAssignment(e.role, e.key, "A" if index % 2 else "B")
                              for index, e in enumerate(entries) if e.role != "beam" and e.eligible),
            beam_settings=tuple(BeamDesignSetting(e.key, elevation_mm=0) for e in entries
                                if e.role == "beam" and e.eligible))
        cleared = replace(settings, zones=(settings.zones[0], replace(settings.zones[1], elevation_mm=None)))
        for value in (settings, cleared):
            session.set_support_design_settings(value, expected_revision=session.revision,
                                                source_fingerprint=session._current_source_fingerprint())
        world = session.world_result
        self.assertEqual((len(world.struts), len(world.corner_braces)), (struts, corners))
        self.assertFalse([m for m in world.messages if m.code == SPAN])

        def value(role, member_id):
            return session.elevation(role, member_id).value_mm

        unset = [s.id for s in world.struts if value("strut", s.id) is None]
        self.assertTrue(unset)
        self.assertTrue(all(not s.from_waler and not s.to_waler for s in world.struts if s.id in unset))
        for strut in world.struts:
            for waler in filter(None, (strut.from_waler, strut.to_waler)):
                self.assertEqual(value("strut", strut.id), value("waler", waler))
                self.assertIsNotNone(value("strut", strut.id))
        self.assertTrue(world.corner_brace_connections)
        for connection in world.corner_brace_connections:
            levels = {value("corner_brace", connection.corner_brace_id), value("waler", connection.waler_id),
                      value("strut", connection.strut_id)}
            self.assertEqual(len(levels), 1)
            self.assertIsNotNone(next(iter(levels)))


class FallbackRoutingTests(unittest.TestCase):
    """The unfiltered route runs only after an elevation-caused incomplete span."""

    def route(self, filtered, unfiltered, *, waler_context=("A", "B"), same=("A",)):
        calls = []

        def fake(group, tolerances, *, waler_context=()):
            calls.append(tuple(waler_context))
            return filtered if tuple(waler_context) == tuple(same) else unfiltered

        with patch.object(importer_module, "_route_component_like_strut_block", fake):
            outcome = importer_module._route_block_strut_with_elevation_fallback(
                object(), object(), waler_context, same)
        return outcome, calls

    @staticmethod
    def outcome(candidate, *codes):
        return SimpleNamespace(candidate=candidate, handled=True,
                               messages=tuple(SimpleNamespace(code=code) for code in codes))

    def test_filtered_success_is_kept_without_a_second_route(self):
        filtered = self.outcome("S")
        outcome, calls = self.route(filtered, self.outcome("U"))
        self.assertIs(outcome, filtered)
        self.assertEqual(calls, [("A",)])

    def test_no_removed_waler_means_no_fallback(self):
        filtered = self.outcome(None, SPAN)
        outcome, calls = self.route(filtered, self.outcome("U"), waler_context=("A",), same=("A",))
        self.assertIs(outcome, filtered)
        self.assertEqual(calls, [("A",)])

    def test_other_failures_do_not_fall_back(self):
        filtered = self.outcome(None, "BIM_BLOCK_WALER_SPAN_AMBIGUOUS")
        outcome, calls = self.route(filtered, self.outcome("U"))
        self.assertIs(outcome, filtered)
        self.assertEqual(calls, [("A",)])

    def test_unique_unfiltered_span_is_adopted(self):
        unfiltered = self.outcome("U")
        outcome, calls = self.route(self.outcome(None, SPAN), unfiltered)
        self.assertIs(outcome, unfiltered)
        self.assertEqual(calls, [("A",), ("A", "B")])

    def test_failed_unfiltered_span_keeps_the_filtered_outcome(self):
        filtered = self.outcome(None, SPAN)
        for unfiltered in (self.outcome(None, SPAN), self.outcome(None, "BIM_BLOCK_WALER_SPAN_AMBIGUOUS")):
            with self.subTest(codes=[m.code for m in unfiltered.messages]):
                outcome, _calls = self.route(filtered, unfiltered)
                self.assertIs(outcome, filtered)


class SelectedWalerTopologyTests(unittest.TestCase):
    """Only an elevation exclusion drops the selected-Waler geometry error."""

    def facts(self):
        from dxf_import.waler_contact_face import MemberGeometryFacts, WalerEnvelopeFacts
        faces = {}
        for name, x in (("LEFT", -200.0), ("RIGHT", 10200.0)):
            boundaries = (((x - 200.0, -2000.0), (x - 200.0, 2000.0)), ((x + 200.0, -2000.0), (x + 200.0, 2000.0)))
            faces[name] = WalerEnvelopeFacts(f"waler:{name}", (name,), ((x, -2000.0), (x, 2000.0)),
                                             boundaries, 400.0, boundaries)
        # Parallel to the member axis: the identity exists, no intersection.
        boundaries = (((0.0, 2800.0), (10000.0, 2800.0)), ((0.0, 3200.0), (10000.0, 3200.0)))
        faces["PARALLEL"] = WalerEnvelopeFacts("waler:PARALLEL", ("PARALLEL",), ((0.0, 3000.0), (10000.0, 3000.0)),
                                               boundaries, 400.0, boundaries)
        return MemberGeometryFacts, faces

    def issues(self, selected, eligible):
        from dxf_import.waler_contact_face import build_member_terminal_evidence
        MemberGeometryFacts, faces = self.facts()
        member = MemberGeometryFacts("strut", ("ROOT",), ((0.0, 0.0), (10000.0, 0.0)),
                                     selected_waler_source_handles=selected)
        outcome = build_member_terminal_evidence((member,), tuple(faces.values()), None,
                                                 eligible_relation=eligible)
        return [issue.code for issue in outcome.issues]

    def test_elevation_excluded_selected_waler_is_not_a_geometry_error(self):
        only_left = lambda member, waler: waler.source_handles == ("LEFT",)
        self.assertEqual(self.issues((("LEFT",), ("RIGHT",)), only_left), [])

    def test_genuine_intersection_failure_reports_whatever_the_elevation(self):
        selected = (("LEFT",), ("PARALLEL",))
        only_left = lambda member, waler: waler.source_handles == ("LEFT",)
        for eligible in (only_left, lambda member, waler: True, None):
            with self.subTest(eligible=eligible):
                self.assertEqual(self.issues(selected, eligible), [CONTACT])

    def test_unknown_selected_waler_is_still_a_geometry_error(self):
        self.assertEqual(self.issues((("LEFT",), ("MISSING",)), lambda member, waler: True), [CONTACT])
        self.assertEqual(self.issues((("LEFT",), ("MISSING",)), None), [CONTACT])


if __name__ == "__main__":
    unittest.main()
