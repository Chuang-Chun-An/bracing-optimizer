"""Completion keeps traceable constraints without persisting session-only inputs."""

import copy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_service import (
    ApplyDxfReviewRequest, BuildProjectPayloadRequest, ProjectService,
)
from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager, DxfWorkflowStatus
from dxf_import.models import Beam, Column, CornerBrace, Waler
from tests.test_dxf_elevation_relations import auxiliary, strut
from tests.test_dxf_member_elevations import result, workflow


def session_with_auxiliaries(*, beams=(), corners=()):
    walers = (auxiliary(Waler, 'W1', (0., -2000.), (0., 3000.)),
              auxiliary(Waler, 'W2', (5000., -2000.), (5000., 3000.)))
    column = auxiliary(Column, 'C1', (3500., -50.), (3500., 50.))
    session = workflow(result(walers=walers, struts=(strut(),), columns=(column,),
                              beams=beams, corner_braces=corners))
    for role, collection in (('beam', beams), ('corner_brace', corners)):
        for member in collection:
            if not member.source_handles:
                session.set_member_elevation(role, member.id, '0')
    return session


def apply_session(session, current=None):
    return ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
        current if current is not None else ProjectDataModel(), DxfWorkflowStatus.REVIEW,
        'append', session.result, session.serialize_review_state(),
    ))


class SessionOnlyAuxiliaryImportTests(unittest.TestCase):
    def test_beam_omission_preserves_overlapping_traceable_station_and_legacy_rows(self):
        beams = (replace(auxiliary(Beam, 'BM1', (900., -1000.), (1100., 1000.)), source_handles=()),
                 replace(auxiliary(Beam, 'BM2', (2000., -1000.), (2000., 1000.)), source_handles=()),
                 auxiliary(Beam, 'BM3', (1000., -1000.), (1000., 1000.)))
        session = session_with_auxiliaries(beams=beams)
        self.assertFalse(session.missing_elevations())
        self.assertEqual(session.result.struts[0].beam_positions, (1000., 2000.))
        before = session.serialize_review_state()
        original_result = session.result
        legacy = ProjectDataModel(walers=[{'WalerID': 'W1'}],
                                  struts=[{'StrutID': 'S1', 'BeamPositions': '800'}])
        legacy_before = copy.deepcopy(legacy.__dict__)
        applied = apply_session(session, legacy)
        imported = applied.project_data.struts[1]
        self.assertEqual(imported['StrutID'], 'S2')
        self.assertEqual(imported['BeamPositions'], '1000')
        self.assertEqual(imported['AssociatedBeamIDs'], 'BM3')
        self.assertEqual(imported['ColumnPositions'], '3500')
        self.assertEqual({source.key for source in applied.project_data.engineering_constraint_sources.sources},
                         {'beam:BM3'})
        self.assertEqual(applied.project_data.struts[0], legacy.struts[0])
        self.assertEqual(legacy.__dict__, legacy_before)
        self.assertIs(session.result, original_result)
        self.assertEqual(session.serialize_review_state(), before)
        applied.project_data.validate_engineering_constraint_sources()

    def test_corner_omission_reselects_traceable_contribution_instead_of_subtracting_scalar(self):
        corners = (replace(auxiliary(CornerBrace, 'CB1', (0., 1000.), (1000., 0.)), source_handles=()),
                   auxiliary(CornerBrace, 'CB2', (0., 500.), (500., 0.)))
        session = session_with_auxiliaries(corners=corners)
        self.assertEqual(session.result.struts[0].from_brace_to_waler_end_len, 1000)
        applied = apply_session(session)
        self.assertEqual(applied.project_data.struts[0]['FromBraceToWalerEndLen'], 500)
        self.assertEqual({source.key for source in applied.project_data.engineering_constraint_sources.sources},
                         {'corner_brace:CB2'})
        self.assertEqual(session.result.struts[0].from_brace_to_waler_end_len, 1000)

    def test_only_session_auxiliaries_complete_and_stay_absent_after_save_as_reload(self):
        beam = replace(auxiliary(Beam, 'BM1', (1000., -1000.), (1000., 1000.)), source_handles=())
        corner = replace(auxiliary(CornerBrace, 'CB1', (0., 1000.), (1000., 0.)), source_handles=())
        session = session_with_auxiliaries(beams=(beam,), corners=(corner,))
        applied = apply_session(session)
        self.assertEqual(applied.workflow_status, DxfWorkflowStatus.COMPLETED)
        self.assertEqual(applied.project_data.struts[0]['BeamPositions'], '')
        self.assertEqual(applied.project_data.struts[0]['FromBraceToWalerEndLen'], 0)
        service = ProjectService()
        payload = service.build_project_payload(BuildProjectPayloadRequest(
            'session-only', applied.project_data, applied.project_results,
            applied.workflow_status, applied.dxf_import_state, None,
        ))
        with tempfile.TemporaryDirectory() as folder:
            manager = DxfAssetManager()
            for relative in ('project.json', 'save-as/project.json'):
                path = Path(folder) / relative
                manager.save_project(path, payload, active_source=None, existing_asset=None)
                loaded = service.load_project(path).hydrated_project
                self.assertEqual(loaded.project_data.to_case_data(), applied.project_data.to_case_data())
                self.assertFalse(loaded.project_data.engineering_constraint_sources.sources)
                self.assertFalse(any(record['role'] in {'beam', 'corner_brace'} for record in
                    loaded.dxf_import_state['center_elevations']['assignments']))
        resumed = workflow(session.result, initial_state=session.serialize_review_state(), resume_review=True)
        self.assertTrue(resumed.elevation('beam', 'BM1').requires_review)
        self.assertTrue(resumed.elevation('corner_brace', 'CB1').requires_review)

    def test_missing_session_value_cannot_be_used_as_completion_exemption(self):
        beam = replace(auxiliary(Beam, 'BM1', (1000., -1000.), (1000., 1000.)), source_handles=())
        session = workflow(result(beams=(beam,)))
        self.assertTrue(session.missing_elevations())
        with self.assertRaisesRegex(ValueError, 'BM1'):
            apply_session(session)

    def test_traceable_identity_collision_is_not_cleared_by_omitting_session_beam(self):
        beams = (replace(auxiliary(Beam, 'BM1', (1000., -1000.), (1000., 1000.)), source_handles=('SAME',)),
                 replace(auxiliary(Beam, 'BM2', (2000., -1000.), (2000., 1000.)), source_handles=('SAME',)),
                 replace(auxiliary(Beam, 'BM3', (3000., -1000.), (3000., 1000.)), source_handles=()))
        session = session_with_auxiliaries(beams=beams)
        before = session.serialize_review_state()
        with self.assertRaisesRegex(ValueError, '來源高程'):
            apply_session(session)
        self.assertEqual(session.serialize_review_state(), before)

    def test_pair_with_untraceable_slot_is_not_downgraded_to_single_beam(self):
        beams = (replace(auxiliary(Beam, 'BM1', (1000., -1000.), (1000., 1000.)), source_handles=()),
                 auxiliary(Beam, 'BM2', (1518., -1000.), (1518., 1000.)))
        session = session_with_auxiliaries(beams=beams)
        # Isolate the import boundary with already established slot/crossing facts.
        session.result = replace(session.result, beams=tuple(
            replace(member, joist_assembly_key='PAIR', joist_axis_slot=slot)
            for slot, member in enumerate(session.result.beams)))
        applied = apply_session(session)
        self.assertFalse(applied.imported_rows['beams'])
        self.assertFalse(applied.project_data.engineering_constraint_sources.sources)
        self.assertTrue(any('BM2' in message for message in session.result.project_import_warnings()))

    def test_completion_warning_is_combined_and_cancel_keeps_the_review(self):
        from tests.test_dxf_review_confirmation import ImportCompletionGateTests
        beam = replace(auxiliary(Beam, 'BM1', (1000., -1000.), (1000., 1000.)), source_handles=())
        session = session_with_auxiliaries(beams=(beam,))
        dialog, destroyed = ImportCompletionGateTests._dialog(session.result)
        dialog.review_workflow = session
        dialog._close_waler_formalization = Mock()
        before = session.serialize_review_state()
        with patch('tkinter.messagebox.askyesno', return_value=False) as ask:
            dialog._apply()
        prompt = ask.call_args.args[1]
        self.assertIn('BM1', prompt)
        self.assertIn('不帶入', prompt)
        self.assertIn('高程', prompt)
        self.assertIn('衍生限制', prompt)
        self.assertEqual(destroyed, [])
        self.assertEqual(session.serialize_review_state(), before)
        with patch('tkinter.messagebox.askyesno', return_value=True) as ask:
            dialog._apply()
        ask.assert_called_once()
        self.assertEqual(dialog.dialog_action, 'complete')
        self.assertEqual(destroyed, [True])
