"""Y29: corner braces revealed by excluding overlapping Walers join zone DZ1."""
from __future__ import annotations

from collections import Counter
import unittest

from dxf_import.importer import DXFImporter, Y29_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y29_DXF_PATH
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles

# The exclusions the user saved in the Y29 project (overlapping Walers etc.).
EXCLUSIONS = (('beam', '6EF'), ('brace', '642'), ('brace', '72F'), ('column', '53B'), ('column', '53C'),
              ('waler', '232'), ('waler', '25E'), ('waler', '43F'), ('waler', '69F'), ('waler', '721'))


def _session(**kwargs) -> DXFReviewWorkflow:
    return DXFReviewWorkflow(DXFImporter(Y29_DXF_PATH).read(), Y29_DXF_PATH,
                             support_design_enabled=True, support_design_version=2, **kwargs)


def _members(world) -> list:
    """Formal geometry, Waler ends and material source of every member."""
    return [(name, m.id, m.source_handles, m.start, m.end, getattr(m, 'from_waler', None),
             getattr(m, 'to_waler', None), getattr(m, 'material_spec_source', None))
            for name in ('walers', 'struts', 'braces', 'corner_braces', 'beams')
            for m in getattr(world, name)]


def _zones(session) -> Counter:
    return Counter((a.role, a.zone_id) for a in session.support_design_state.settings.assignments)


@unittest.skipUnless(Y29_DXF_PATH.is_file(), 'Y29 project DXF unavailable')
class Y29LateCornerBraceZoneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        session = _session()
        session.recognize(_internal_layer_roles(session.importer, Y29_LAYER_MAPPING))
        cls.first = _zones(session)
        for role, handle in EXCLUSIONS:
            session.mark_source_exclusion(next(i for i in session.review_items
                                               if i.role == role and tuple(i.source_handles) == (handle,)))
        cls.plan = session.plan_pending_source_exclusions()
        session.commit_source_exclusion_plan(cls.plan)
        cls.session = session

    def test_first_recognition_is_unchanged(self):
        self.assertEqual(self.first, Counter({('corner_brace', 'DZ1'): 52, ('strut', 'DZ1'): 40,
                                              ('brace', 'DZ1'): 32, ('waler', 'DZ1'): 20}))

    def test_revealed_corner_braces_join_dz1_and_preview_equals_commit(self):
        self.assertEqual(len(self.session.world_result.corner_braces), 82)
        self.assertEqual(_zones(self.session)[('corner_brace', 'DZ1')], 82)
        self.assertEqual(self.plan.support_design_state, self.session.support_design_state)
        self.assertFalse(any(entry.zone_id is None for entry in self.session.support_design_entries()
                             if entry.role != 'beam'))
        self.assertFalse(any('尚未指定設計分區' in record.description
                             for record in self.session.problem_records))

    def test_resume_reuses_the_result_and_equals_rerecognition(self):
        state = self.session.serialize_review_state()
        reused = _session(initial_state=state, initial_world_result=self.session.world_result,
                          resume_review=True)
        self.assertIs(reused.world_result, self.session.world_result)
        recognized = _session(initial_state=state, resume_review=True)
        self.assertIsNone(recognized.world_result)
        recognized.recognize(recognized.layer_roles)
        view = lambda s: ([(r.severity, r.code, r.description) for r in s.problem_records],
                          s.serialize_review_state(), _zones(s))
        self.assertEqual(view(reused), view(recognized))
        self.assertEqual(_members(reused.world_result), _members(recognized.world_result))
        self.assertTrue(reused.world_result.corner_brace_connections
                        == recognized.world_result.corner_brace_connections)
        self.assertEqual(_zones(recognized)[('corner_brace', 'DZ1')], 82)


if __name__ == '__main__':
    unittest.main()
