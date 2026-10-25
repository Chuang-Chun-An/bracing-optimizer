"""Read-only review probes for the expected elevation contracts.

Run from the repository root: .venv/Scripts/python.exe tmp/elevation_review_repro.py
These probes intentionally fail while the reviewed omissions remain present.
"""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.elevation_fixtures import same_plane_project
from tests.test_dxf_member_elevations import result, workflow
from bracing_optimizer.application.engineering_facts import waler_layout_facts
from bracing_optimizer.application.engineering_input_editing import (
    EngineeringEditRequest, EngineeringInputEditing,
)
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.application.project_service import (
    ApplyDxfReviewRequest, ProjectService,
)
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
from dxf_import.models import Beam


class ElevationReviewProbes(unittest.TestCase):
    def test_waler_height_change_tracks_both_ends_of_atomic_brace(self):
        project = same_plane_project(
            walers=[
                dict(WalerID='W1', StartX=0, StartY=0, EndX=10000, EndY=0,
                     material_spec='H350x350'),
                dict(WalerID='W2', StartX=0, StartY=10000, EndX=10000, EndY=10000,
                     material_spec='H350x350'),
            ],
            braces=[dict(BraceID='B1', StartX=1000, StartY=0,
                         EndX=9000, EndY=10000, FromWaler='W1', ToWaler='W2')],
        )
        self.assertTrue(ProjectDataValidator().validate(project).valid)
        results = ProjectResultModel({'W2-plan1': {
            'type': 'waler', 'visible': True,
            'result': {'waler_id': 'W2', 'required_length': 10000,
                       'top_results': [{'segments': [5000, 5000]}],
                       'material_spec': 'H350x350'},
        }})
        row = copy.deepcopy(project.walers[0])
        prepared = EngineeringInputEditing().prepare(project, results, EngineeringEditRequest(
            'walers', 0, row, row, elevation_mm=1, expected_elevation_mm=0,
        ))
        plan = prepared.plan
        self.assertNotEqual(waler_layout_facts(project, 'W2'),
                            waler_layout_facts(plan.project_data, 'W2'))
        self.assertIn('W2', plan.affected_walers)
        self.assertNotIn('W2-plan1', prepared.project_results.result_items)
        self.assertTrue(prepared.has_result_effects)

    def test_session_only_beam_does_not_block_completed_import(self):
        beam = Beam(
            id='BM1', start=(0., 0.), end=(1000., 0.), source_layer='BEAM',
            source_handles=(), source_entity_types=('LINE',), recognition_method='line',
            centerline_computed=False, source_width=0., confidence=1.,
        )
        session = workflow(result(beams=(beam,)))
        session.set_member_elevation('beam', 'BM1', '0')
        self.assertEqual(session.missing_elevations(), ())
        self.assertTrue(session.elevation('beam', 'BM1').session_only)
        try:
            staged = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
                ProjectDataModel(), DxfWorkflowStatus.REVIEW, 'replace',
                session.result, session.serialize_review_state(),
            ))
        except ValueError as exc:
            self.fail(f'Completion rejected a valid session-only elevation: {exc}')
        self.assertEqual(staged.workflow_status, DxfWorkflowStatus.COMPLETED)
        self.assertFalse(staged.project_data.engineering_constraint_sources.sources)


if __name__ == '__main__':
    unittest.main(verbosity=2)
