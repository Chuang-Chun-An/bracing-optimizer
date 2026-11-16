from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import patch

from dxf_import.elevation_context import ElevationContext
from dxf_import.models import DXFImportError, ManualDoubleSupportPair
from tests import test_double_waler_state as sources
from tests.test_dxf_manual_double_support import workflow


class DoubleWalerSettingsTests(unittest.TestCase):
    def setUp(self):
        self.fixture = sources.DoubleWalerParentLifecycleTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        result = self.fixture.workflow.world_result
        first = result.struts[0]
        second = replace(first, id="S2", source_handles=("OTHER-S2",),
                         start=(6280., -10000.), end=(6280., 0.), world_start=(6280., -10000.), world_end=(6280., 0.))
        self.workflow = workflow(replace(result, struts=(first, second), elevation_context=ElevationContext(fresh=True)))
        self.assembly = self.fixture.children(result)[0].double_waler.assembly_key
        self.support = ManualDoubleSupportPair(first.source_handles, second.source_handles)

    def test_two_pages_share_one_draft_and_commit_once_with_two_physical_children_retained(self):
        session = self.workflow
        before = session.world_result
        draft = session.double_support_settings_draft()
        draft = session.add_double_support_to_draft(draft, self.support)
        draft = session.unpair_double_waler_in_draft(draft, self.assembly)
        self.assertEqual(session.world_result, before)
        self.assertEqual(session.manual_double_support_data.definitions, ())
        mutation = session.commit_double_support_settings(draft)
        self.assertTrue(mutation.changed)
        self.assertEqual(session.manual_double_support_data.definitions, (self.support,))
        self.assertIn(self.assembly, session.world_result.double_waler_state.suppressed_assemblies)
        self.assertEqual(len(self.fixture.children(session.world_result)), 2)
        near, far = sorted(self.fixture.children(session.world_result), key=lambda member: member.start[1])
        self.assertTrue(near.has_formal_contact_face)
        self.assertFalse(far.has_available_layout_line)
        self.assertEqual([member.material_spec for member in session.world_result.walers],
                         [member.material_spec for member in before.walers])

    def test_any_page_failure_or_stale_baseline_commits_neither_page(self):
        session = self.workflow
        draft = session.unpair_double_waler_in_draft(session.double_support_settings_draft(), self.assembly)
        draft = replace(draft, manual_pairs=(ManualDoubleSupportPair(("missing-a",), ("missing-b",)),))
        before = deepcopy((session.world_result, session.revision, session.review_confirmations,
                           session.manual_double_support_data))
        with self.assertRaises(DXFImportError):
            session.commit_double_support_settings(draft)
        self.assertEqual((session.world_result, session.revision, session.review_confirmations,
                          session.manual_double_support_data), before)
        with self.assertRaises(DXFImportError):
            session.commit_double_support_settings(replace(draft, revision=draft.revision-1))
        valid = session.unpair_double_waler_in_draft(session.double_support_settings_draft(), self.assembly)
        with patch.object(type(session), "_rebuild_derived_state", side_effect=RuntimeError("late staging failure")):
            with self.assertRaises(RuntimeError):
                session.commit_double_support_settings(valid)
        self.assertEqual((session.world_result, session.revision, session.review_confirmations,
                          session.manual_double_support_data), before)

    def test_unpair_intent_survives_fresh_recognition_and_disk_resume(self):
        session = self.fixture.workflow
        session.commit_double_support_settings(session.unpair_double_waler_in_draft(
            session.double_support_settings_draft(), self.assembly))
        session.recognize({"WALER": "waler", "STRUT": "strut"})
        self.assertIn(self.assembly, session.world_result.double_waler_state.suppressed_assemblies)
        self.assertEqual(len(self.fixture.children(session.world_result)), 2)
        saved = session.serialize_review_state()
        resumed = sources.DXFReviewWorkflow(self.fixture.importer, self.fixture.path,
                                            initial_state=saved, resume_review=True)
        resumed.recognize({"WALER": "waler", "STRUT": "strut"})
        self.assertIn(self.assembly, resumed.world_result.double_waler_state.suppressed_assemblies)
        self.assertEqual(len(self.fixture.children(resumed.world_result)), 2)

    def test_projection_keeps_geometric_pair_when_specs_differ_and_defers_fix_to_main(self):
        session = self.workflow
        members = list(session.world_result.walers)
        indices = [index for index, member in enumerate(members) if member.double_waler is not None]
        members[indices[0]] = replace(members[indices[0]], material_spec="H400")
        members[indices[1]] = replace(members[indices[1]], material_spec="H350")
        session.world_result = replace(session.world_result, walers=tuple(members))
        settings = session.double_waler_draft_settings(session.double_support_settings_draft())
        self.assertEqual(len(settings), 1)
        self.assertIn("幾何配對成立", settings[0].status)
        self.assertTrue(any("材料規格" in reason for reason in settings[0].reasons))
        self.assertEqual([session.world_result.walers[index].material_spec for index in indices], ["H400", "H350"])


if __name__ == "__main__":
    unittest.main()
