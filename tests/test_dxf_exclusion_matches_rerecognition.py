"""Exclusion results equal re-recognition, and Pause/Resume can reuse them."""
from __future__ import annotations

from dataclasses import replace
import unittest

from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.initial_design_settings import INITIAL_DESIGN_POLICY
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles

ROLE_COLLECTIONS = ('walers', 'struts', 'braces', 'corner_braces', 'beams', 'columns')


def _session(**kwargs) -> DXFReviewWorkflow:
    return DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
                             support_design_enabled=True, support_design_version=2, **kwargs)


def _view(session: DXFReviewWorkflow) -> dict[str, object]:
    world = session.world_result
    return {
        'problems': [(r.severity, r.code, r.component, r.description) for r in session.problem_records],
        'messages': [(m.severity, m.code, m.member_ids, m.message) for m in world.messages],
        'items': [(i.key, i.status, i.display_id) for i in session.review_items],
        'confirmations': dict(session.review_confirmations),
        'materials': [(name, m.id, m.material_spec_source, m.material_spec)
                      for name in ROLE_COLLECTIONS for m in getattr(world, name)
                      if hasattr(m, 'material_spec_source')],
    }


@unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A DXF asset unavailable')
class ExclusionMatchesRerecognitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        session = _session()
        session.recognize(_internal_layer_roles(session.importer, Y1A_LAYER_MAPPING))
        for item in tuple(session.unconfirmed_formal_review_items()):
            session.confirm(item)
        cls.target = next(item for item in session.review_items
                          if item.role == 'strut' and item.status != 'excluded')
        session.mark_source_exclusion(cls.target)
        session.commit_source_exclusion_plan(session.plan_pending_source_exclusions())
        cls.excluded = session

    def resume(self, state, world=None) -> DXFReviewWorkflow:
        session = _session(initial_state=state, initial_world_result=world, resume_review=True)
        if session.world_result is None:
            session.recognize(session.layer_roles)
        return session

    def assert_matches_rerecognition(self, live: DXFReviewWorkflow) -> DXFReviewWorkflow:
        state = live.serialize_review_state()
        recognized = self.resume(state)
        self.assertEqual(_view(live), _view(recognized))
        self.assertTrue(any(source == 'design_zone' for *_, source, _ in _view(live)['materials']))
        return recognized

    def test_exclusion_equals_rerecognition_and_resume_reuses_it(self):
        live = self.excluded
        self.assertEqual(live.world_result.initial_design_geometry_policy, INITIAL_DESIGN_POLICY)
        recognized = self.assert_matches_rerecognition(live)

        state = live.serialize_review_state()
        reused = _session(initial_state=state, initial_world_result=live.world_result, resume_review=True)
        self.assertIs(reused.world_result, live.world_result)
        self.assertEqual(_view(reused), _view(recognized))
        self.assertEqual(reused.serialize_review_state(), recognized.serialize_review_state())

    def test_restore_equals_rerecognition(self):
        live = self.resume(self.excluded.serialize_review_state(), self.excluded.world_result)
        live.commit_source_exclusion_plan(live.plan_source_exclusion_change(()))
        self.assertFalse(live.excluded_sources)
        recognized = self.assert_matches_rerecognition(live)

        reused = _session(initial_state=live.serialize_review_state(), initial_world_result=live.world_result,
                          resume_review=True)
        self.assertIs(reused.world_result, live.world_result)
        self.assertEqual(_view(reused), _view(recognized))

    def test_elevation_change_after_exclusion_is_reused_on_resume(self):
        live = self.resume(self.excluded.serialize_review_state(), self.excluded.world_result)
        settings = live.support_design_state.settings
        zone = settings.zones[0]
        live.set_support_design_settings(
            replace(settings, zones=(replace(zone, elevation_mm=zone.elevation_mm - 200), *settings.zones[1:])),
            expected_revision=live.revision, source_fingerprint=live._current_source_fingerprint())
        recognized = self.assert_matches_rerecognition(live)

        reused = _session(initial_state=live.serialize_review_state(), initial_world_result=live.world_result,
                          resume_review=True)
        self.assertIs(reused.world_result, live.world_result)
        self.assertEqual(_view(reused), _view(recognized))

    def test_result_without_current_policy_is_recognized_again(self):
        live = self.excluded
        stale = replace(live.world_result, initial_design_geometry_policy=())
        resumed = _session(initial_state=live.serialize_review_state(), initial_world_result=stale,
                           resume_review=True)
        self.assertIsNone(resumed.world_result)


if __name__ == '__main__':
    unittest.main()
