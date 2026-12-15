"""explain-missing-elevation-blocking: root cause and annotations for missing elevations.

Recognition results must not change; only one root-cause message is added and
messages of a member whose own elevation is missing get a fixed suffix.
recover-elevation-blocked-block-struts: a block Strut no longer vanishes when
elevations are missing; it stays a formal, unconnected Strut.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.validation import build_problem_records
from tests.test_dxf_bim_block_recognition import (
    BRACE_LAYER, STRUT_LAYER, WALER_LAYER, _add_fragmented_strut_insert,
    _add_horizontal_strut_walers, _new_document,
)

ROOT_CAUSE = "ELEVATION_MISSING_ROOT_CAUSE"
SUFFIX = "（與缺中心高程有關：請先設定高程後重新辨識。）"
SPAN = "BIM_BLOCK_WALER_SPAN_INCOMPLETE"
CONTACT = "WALER_CONTACT_FACE_UNRESOLVED"
UNCONNECTED = "STRUT_NOT_CONNECTED"
ROLES = {STRUT_LAYER: "strut", BRACE_LAYER: "brace", WALER_LAYER: "waler"}


class MissingElevationRootCauseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._folder = tempfile.TemporaryDirectory()
        cls.path = Path(cls._folder.name) / "bim.dxf"
        document = _new_document()
        _add_horizontal_strut_walers(document)
        cls.root = _add_fragmented_strut_insert(document).dxf.handle
        document.saveas(cls.path)
        cls.sessions = {drop: cls.recognize(drop) for drop in
                        ((), ("strut:",), ("waler:",), ("strut:", "waler:"))}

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

    def messages(self, drop):
        return self.sessions[drop].world_result.messages

    def by_code(self, drop, code):
        return [m for m in self.messages(drop) if m.code == code]

    # ---- complete elevations: nothing added ----
    def test_complete_elevations_add_no_root_cause_or_annotation(self):
        messages = self.messages(())
        self.assertFalse([m for m in messages if m.code == ROOT_CAUSE])
        self.assertFalse([m for m in messages if m.message.endswith(SUFFIX)])
        self.assertEqual(len(self.sessions[()].world_result.struts), 1)

    # ---- root cause ----
    def test_root_cause_is_first_critical_and_top_of_problem_list(self):
        for drop in (("strut:",), ("waler:",), ("strut:", "waler:")):
            with self.subTest(drop=drop):
                session = self.sessions[drop]
                messages = self.messages(drop)
                self.assertEqual(messages[0].code, ROOT_CAUSE)
                self.assertEqual(messages[0].severity, "critical")
                self.assertEqual(sum(m.code == ROOT_CAUSE for m in messages), 1)
                records = build_problem_records(session.result)
                self.assertEqual(records[0].code, ROOT_CAUSE)

    def test_root_cause_lists_only_members_whose_own_elevation_is_missing(self):
        strut_only = self.by_code(("strut:",), ROOT_CAUSE)[0]
        self.assertIn("有 1 個構件", strut_only.message)
        self.assertIn("S1（", strut_only.message)
        self.assertIn("請至設計分區與型式設定", strut_only.message)
        self.assertNotIn("W1（", strut_only.message)  # the Walers' own values are set
        waler_only = self.by_code(("waler:",), ROOT_CAUSE)[0]
        # The formal Strut keeps its initialization value through settings.
        self.assertIn("有 2 個構件", waler_only.message)
        self.assertIn("W1（", waler_only.message)
        self.assertIn("W2（", waler_only.message)
        self.assertNotIn("S1（", waler_only.message)
        both = self.by_code(("strut:", "waler:"), ROOT_CAUSE)[0]
        self.assertIn("有 3 個構件", both.message)
        self.assertIn("S1（", both.message)

    def test_block_strut_without_catalogue_entry_is_still_listed(self):
        # A block whose whole extent needs Walers has no catalogue member (Y05);
        # it is listed as the formal Strut it now always becomes.
        from dataclasses import replace
        from dxf_import.elevation_missing_diagnostics import explain_missing_elevations
        session = self.sessions[("strut:",)]
        bare = replace(session.world_result, source_member_catalogue=tuple(
            item for item in session.world_result.source_member_catalogue if item[0] != "strut"))
        explained = explain_missing_elevations(bare, session.importer.tolerances)
        self.assertEqual(explained.messages[0].code, ROOT_CAUSE)
        self.assertIn("有 1 個構件", explained.messages[0].message)
        self.assertIn("S1（", explained.messages[0].message)
        self.assertEqual(Counter(m.code for m in explained.messages if m.code != ROOT_CAUSE),
                         Counter(m.code for m in bare.messages if m.code != ROOT_CAUSE))

    def test_root_cause_never_changes_whether_import_is_allowed(self):
        # Missing elevation alone is a non-blocking reminder at import time.
        from dataclasses import replace
        from dxf_import.elevation_missing_diagnostics import explain_missing_elevations
        session = self.sessions[("waler:",)]
        quiet = replace(session.world_result, messages=tuple(
            m for m in session.world_result.messages if m.severity not in {"error", "critical"}))
        self.assertTrue(quiet.can_import)
        explained = explain_missing_elevations(quiet, session.importer.tolerances)
        self.assertEqual((explained.messages[0].code, explained.messages[0].severity), (ROOT_CAUSE, "warning"))
        self.assertTrue(explained.can_import)

    def test_root_cause_is_critical_when_a_non_message_blocker_prevents_import(self):
        from dataclasses import replace
        from dxf_import.elevation_missing_diagnostics import explain_missing_elevations
        session = self.sessions[("waler:",)]
        quiet = replace(session.world_result, messages=tuple(
            m for m in session.world_result.messages if m.severity not in {"error", "critical"}),
            pending_manual_overrides=(object(),))
        self.assertFalse(quiet.can_import)
        explained = explain_missing_elevations(quiet, session.importer.tolerances)
        self.assertEqual((explained.messages[0].code, explained.messages[0].severity), (ROOT_CAUSE, "critical"))
        self.assertEqual(build_problem_records(explained)[0].code, ROOT_CAUSE)

    def test_root_cause_is_not_bound_to_members(self):
        # Bound handles would turn it into every member's own Review problem.
        for drop in (("strut:",), ("waler:",), ("strut:", "waler:")):
            with self.subTest(drop=drop):
                message = self.by_code(drop, ROOT_CAUSE)[0]
                self.assertEqual((message.role, message.source_handles, message.member_ids), ("", (), ()))
                session = self.sessions[drop]
                self.assertFalse([item for item in session.review_items
                                  if any(problem.code == ROOT_CAUSE for problem in item.problems)])

    def test_root_cause_truncates_after_ten_members(self):
        from dataclasses import replace
        from types import SimpleNamespace
        import dxf_import.elevation_missing_diagnostics as diagnostics
        result = self.sessions[("waler:",)].world_result
        walers = tuple(SimpleNamespace(id=f"W{index}", source_handles=(f"H{index}",)) for index in range(12))
        missing = [("waler", member, "未設定中心高程。") for member in walers]
        message = diagnostics._root_cause(replace(result, walers=walers), missing)
        self.assertIn("有 12 個構件", message.message)
        self.assertIn("W9（", message.message)
        self.assertNotIn("W10（", message.message)
        self.assertIn("等 12 個", message.message)

    def test_missing_list_includes_block_strut_with_missing_own_value(self):
        strut_only = self.sessions[("strut:",)].missing_elevations()
        self.assertEqual([(role, member) for role, member, _ in strut_only], [("strut", "S1")])
        waler_only = self.sessions[("waler:",)].missing_elevations()
        self.assertEqual(sorted(role for role, *_ in waler_only), ["waler", "waler"])
        both = self.sessions[("strut:", "waler:")].missing_elevations()
        self.assertEqual(sorted(role for role, *_ in both), ["strut", "waler", "waler"])

    # ---- annotations ----
    def test_strut_connection_error_is_annotated_only_for_its_own_missing_value(self):
        for drop, annotated in ((("strut:",), True), (("waler:",), False), (("strut:", "waler:"), True)):
            with self.subTest(drop=drop):
                self.assertFalse(self.by_code(drop, SPAN))
                self.assertFalse(self.by_code(drop, CONTACT))
                unconnected = self.by_code(drop, UNCONNECTED)
                self.assertEqual(len(unconnected), 1)
                self.assertEqual(unconnected[0].message.endswith(SUFFIX), annotated)
                self.assertEqual(unconnected[0].severity, "error")
                self.assertEqual(unconnected[0].source_handles, (self.root,))

    def test_unprovable_messages_keep_original_text(self):
        for drop in (("strut:",), ("waler:",), ("strut:", "waler:")):
            with self.subTest(drop=drop):
                for message in self.messages(drop):
                    if message.code in {"STRUT_RECOGNITION_FAILED", "BRACE_RECOGNITION_FAILED"}:
                        self.assertFalse(message.message.endswith(SUFFIX))

    def test_only_one_message_added_and_codes_severities_unchanged(self):
        expected = Counter({(UNCONNECTED, "error"): 1,
                            ("BRACE_RECOGNITION_FAILED", "critical"): 1})
        for drop in (("strut:",), ("waler:",), ("strut:", "waler:")):
            with self.subTest(drop=drop):
                actual = Counter((m.code, m.severity) for m in self.messages(drop) if m.code != ROOT_CAUSE)
                self.assertEqual(actual, expected)

    def test_recognition_results_are_unchanged_by_diagnostics(self):
        from dxf_import.elevation_missing_diagnostics import explain_missing_elevations
        for drop in (("strut:",), ("waler:",), ("strut:", "waler:")):
            with self.subTest(drop=drop):
                world = self.sessions[drop].world_result
                self.assertEqual([(s.id, s.from_waler, s.to_waler) for s in world.struts], [("S1", "", "")])
                self.assertEqual({w.contact_face_state for w in world.walers}, {"formal"})
                explained = explain_missing_elevations(world, self.sessions[drop].importer.tolerances)
                self.assertEqual((explained.struts, explained.walers), (world.struts, world.walers))

    # ---- idempotence and recovery ----
    def test_explaining_twice_is_idempotent(self):
        from dxf_import.elevation_missing_diagnostics import explain_missing_elevations
        session = self.sessions[("strut:", "waler:")]
        once = session.world_result
        twice = explain_missing_elevations(once, session.importer.tolerances)
        self.assertEqual(twice.messages, once.messages)


class MissingElevationFillTests(unittest.TestCase):
    """LINE Struts keep their Walers formal, so design settings can fill them."""

    def setUp(self):
        from tests.test_dxf_initial_design_settings import two_level_source
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "line.dxf"
        self.roles = two_level_source(self.path)

    def recognize(self, drop):
        session = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
                                    support_design_enabled=True, support_design_version=2)
        original = DXFReviewWorkflow._new_source_values
        with patch.object(DXFReviewWorkflow, "_new_source_values",
                          lambda workflow, roles: tuple(v for v in original(workflow, roles)
                                                        if not v[0].startswith(drop))):
            session.recognize(self.roles)
        return session

    def test_own_member_errors_are_annotated_and_root_cause_lists_them(self):
        session = self.recognize("strut:")
        messages = session.world_result.messages
        self.assertEqual(messages[0].code, ROOT_CAUSE)
        self.assertIn("有 1 個構件", messages[0].message)
        self.assertIn("S1（", messages[0].message)
        unconnected = [m for m in messages if m.code == "STRUT_NOT_CONNECTED"]
        self.assertEqual(len(unconnected), 1)
        self.assertTrue(unconnected[0].message.endswith(SUFFIX))
        self.assertEqual(unconnected[0].severity, "error")

    def test_messages_disappear_once_values_are_present(self):
        from dataclasses import replace
        from bracing_optimizer.domain.member_design import MemberAssignment
        session = self.recognize("waler:")
        messages = session.world_result.messages
        self.assertEqual(messages[0].code, ROOT_CAUSE)
        self.assertIn("有 4 個構件", messages[0].message)
        self.assertEqual(len(session.missing_elevations()), 4)
        settings = session.support_design_state.settings
        primary, secondary = ({"waler:32", "waler:33"}, {"waler:34", "waler:35"})
        zone_of = {zone.elevation_mm: zone.id for zone in settings.zones}
        self.assertIn(0, zone_of)  # the Strut's 0 mm zone exists
        from bracing_optimizer.domain.member_design import MemberDesignZone
        second = MemberDesignZone("L2", "L2", 100)
        settings = replace(settings, zones=(*settings.zones, second), assignments=(
            *settings.assignments,
            *(MemberAssignment("waler", key, zone_of[0]) for key in sorted(primary)),
            *(MemberAssignment("waler", key, second.id) for key in sorted(secondary))))
        session.set_support_design_settings(settings, expected_revision=session.revision,
                                            source_fingerprint=session._current_source_fingerprint())
        messages = session.world_result.messages
        self.assertFalse([m for m in messages if m.code == ROOT_CAUSE])
        self.assertFalse([m for m in messages if m.message.endswith(SUFFIX)])
        self.assertFalse(session.missing_elevations())
        self.assertEqual([(s.from_waler, s.to_waler) for s in session.world_result.struts], [("W1", "W2")])

if __name__ == "__main__":
    unittest.main()
