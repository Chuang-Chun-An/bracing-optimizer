import copy
from dataclasses import replace
from types import SimpleNamespace
import unittest

from bracing_optimizer.domain.support_design import DesignZone, SupportDesignSettings, SupportForm
from dxf_import.design_zones import ReviewDesignState, design_entries
from dxf_import.models import ReviewItem
from dxf_import.review_workflow import DXFReviewWorkflow


def member(identifier="S1", handle="A", width=350.):
    return SimpleNamespace(id=identifier, source_handles=(handle,), source_width=width)


def item(identifier="S1", handle="A", status="recognized", severity=""):
    return ReviewItem(f"strut:{handle}", identifier, "strut", status, identifier,
                      (handle,), ("L",), ("LINE",), "auto", (), severity)


def workflow(members=None, items=None):
    session = DXFReviewWorkflow.__new__(DXFReviewWorkflow)
    session.result = SimpleNamespace(struts=tuple(members or [member()]))
    session.world_result = SimpleNamespace(source_fingerprint="FP")
    session.review_items = tuple(items or [item()])
    session.material_specs = [{"Usage": "支撐", "Spec": "甲"}]
    session.support_design_state = ReviewDesignState()
    session.revision = 7
    return session


class DxfReviewDesignZonesTests(unittest.TestCase):
    def setUp(self):
        self.settings = SupportDesignSettings((SupportForm("T1", "型式", "甲"),),
                                              (DesignZone("Z1", "A區", "T1"), DesignZone("Z2", "B區", "T1")))

    def commit(self, session, assignments, settings=None, revision=None, fingerprint="FP"):
        return session.set_support_design_settings(self.settings if settings is None else settings, assignments,
            expected_revision=session.revision if revision is None else revision, source_fingerprint=fingerprint)

    def test_unconfirmed_formal_member_can_join_despite_warning_or_missing_width(self):
        for severity in ("", "warning"):
            session = workflow([member(width=None)], [item(severity=severity)])
            result_before = copy.deepcopy(session.result.__dict__)
            self.assertTrue(self.commit(session, {"strut:A": "Z1"}).changed)
            self.assertEqual(session.result.__dict__, result_before)
            self.assertTrue(session.support_design_entries()[0].eligible)
            self.assertEqual(session.support_design_entries()[0].zone_id, "Z1")
            self.assertFalse(self.commit(session, {"strut:A": "Z1"}).changed)

    def test_other_members_errors_do_not_disqualify_valid_support(self):
        session = workflow([member(), member("S2", "B")], [item(), item("S2", "B", severity="error")])
        self.commit(session, {"strut:A": "Z1"})
        entries = {entry.key: entry for entry in session.support_design_entries()}
        self.assertTrue(entries["strut:A"].eligible)
        self.assertFalse(entries["strut:B"].eligible)

    def test_unrecognized_blocked_or_nonunique_members_cannot_join(self):
        sessions = [workflow(items=[item(status="ambiguous")]), workflow(items=[item(status="excluded")]),
                    workflow(items=[item(severity="error")]), workflow(items=[item(severity="critical")]),
                    workflow([member(), member("S2", "A")], [item(), item("S2", "A")]),
                    workflow([member(), member("S1", "B")], [item(), item("S1", "B")])]
        for session in sessions:
            with self.subTest(items=session.review_items), self.assertRaises(ValueError):
                self.commit(session, {"strut:A": "Z1"})
            self.assertEqual(session.support_design_state, ReviewDesignState())
            self.assertEqual(session.revision, 7)

    def test_stale_revision_or_fingerprint_has_no_side_effects(self):
        session = workflow()
        for kwargs in ({"revision": 1}, {"fingerprint": "OTHER"}):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, "已變更"):
                self.commit(session, {"strut:A": "Z1"}, **kwargs)
            self.assertEqual(session.support_design_state, ReviewDesignState())

    def test_recognition_loss_is_pending_can_be_removed_and_can_recover(self):
        session = workflow()
        self.commit(session, {"strut:A": "Z1"})
        session.result = SimpleNamespace(struts=())
        session.review_items = ()
        pending = session.support_design_entries()[0]
        self.assertFalse(pending.eligible)
        self.assertEqual(pending.zone_id, "Z1")
        with self.assertRaises(ValueError):
            self.commit(session, {"strut:A": "Z2"})
        session.result = SimpleNamespace(struts=(member("S9"),))
        session.review_items = (item("S9"),)
        self.assertTrue(session.support_design_entries()[0].eligible)
        self.assertEqual(session.support_design_entries()[0].member_id, "S9")
        self.commit(session, {})
        self.assertEqual(session.support_design_state.assignments, ())

    def test_same_display_id_with_different_source_does_not_inherit_assignment(self):
        session = workflow()
        self.commit(session, {"strut:A": "Z1"})
        session.result = SimpleNamespace(struts=(member("S1", "NEW"),))
        session.review_items = (item("S1", "NEW"),)
        entries = {entry.key: entry for entry in session.support_design_entries()}
        self.assertIsNone(entries["strut:NEW"].zone_id)
        self.assertFalse(entries["strut:A"].eligible)
        self.assertEqual(entries["strut:A"].zone_id, "Z1")

    def test_final_reference_checks_and_legacy_mode(self):
        session = workflow()
        self.commit(session, {"strut:A": "Z1"})
        with self.assertRaises(ValueError):
            self.commit(session, {"strut:A": "Z1"}, SupportDesignSettings())
        session.support_design_state = None
        with self.assertRaisesRegex(ValueError, "舊版"):
            self.commit(session, {})
        self.assertEqual(session.support_design_entries(), ())

    def test_no_result_pending_projection_does_not_drop_assignments(self):
        state = ReviewDesignState(self.settings, (("strut:A", "Z1"),))
        entries = design_entries(None, (), state)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].zone_id, "Z1")
        self.assertFalse(entries[0].eligible)


if __name__ == "__main__":
    unittest.main()
