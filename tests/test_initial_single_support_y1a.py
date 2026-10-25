"""Y1A: reviewed DXF -> first S1 -> save/open -> append S2, without a zone solve.

Fixture decisions: existing Y1A layer mapping; all imported engineering levels
are -3500 mm; accept the existing duplicate/source warnings and optional review
reminders; explicitly place the fifteen parallel W3->W2 struts in Z1. No source,
geometry, engineering restriction, Jack target or search policy is changed.
"""
import contextlib
import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_checks import check_project
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_service import (
    ApplyDxfReviewRequest, BuildProjectPayloadRequest, ProjectService,
)
from bracing_optimizer.application.result_lifecycle import assessment_view
from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager, DxfWorkflowStatus
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles
from tests import test_validation_operation_entries as entry_tests
from tests.test_initial_single_support import initial_search
from bracing_optimizer.application.single_support_adoption import stage_single_support_adoption
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.presentation.dialogs.single_support_solver_dialog import _display_sides


@unittest.skipUnless(Y1A_DXF_PATH.is_file(), "Y1A DXF test asset unavailable")
class InitialSingleSupportY1ATests(unittest.TestCase):
    def test_reviewed_y1a_display_order_is_left_to_right_but_solver_order_is_preserved(self):
        source_hash = hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest()
        importer = DXFImporter(Y1A_DXF_PATH).read()
        session = DXFReviewWorkflow(importer, Y1A_DXF_PATH)
        session.recognize(_internal_layer_roles(importer, Y1A_LAYER_MAPPING))
        session.set_elevation_groups({'primary_support': '-3.5', 'beam': '-3.5', 'brace': '-3.5'})
        for item in session.unconfirmed_formal_review_items():
            session.confirm(item)
        staged = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
            ProjectDataModel(), DxfWorkflowStatus.REVIEW, 'replace', session.result,
            session.serialize_review_state()))
        data = staged.project_data
        for row in data.struts:
            row['Zoning'] = 'Z1'
        results = staged.project_results
        # Save fixed physical layouts using existing history APIs; no zone search is needed.
        results.adopt_batch([
            dict(member_kind='support', member_id=row['StrutID'], pieces=[
                ('steel', 10000), ('jack', 600), ('shim', 100), ('steel', 4000), ('steel', 6500)])
            for row in data.struts], source='single-support', event_id='display-fixture')
        for target, expected in (('S1', [(), ('S2',)]), ('S2', [('S1',), ('S3',)])):
            request = SingleSupportInputBuilder().build(data, results, target)
            self.assertEqual([unit.unit_id for unit in request.zone.units],
                             [f'S{i}' for i in range(15, 0, -1)])
            self.assertEqual(request.zone.adjacency_contract.row_direction, (-1.0, 0.0))
            shown = list(_display_sides(request.neighbors, request.neighbor_display_order))
            self.assertEqual([label for label, _ in shown], ['前側', '後側'])
            self.assertEqual([neighbor.member_ids for _, neighbor in shown], expected)
        self.assertEqual(hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest(), source_hash)

    def test_y1a_first_s1_and_reopened_s2_never_call_zone_solver_or_modify_source(self):
        source_hash = hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest()
        importer = DXFImporter(Y1A_DXF_PATH).read()
        session = DXFReviewWorkflow(importer, Y1A_DXF_PATH)
        session.recognize(_internal_layer_roles(importer, Y1A_LAYER_MAPPING))
        session.set_elevation_groups({'primary_support': '-3.5', 'beam': '-3.5', 'brace': '-3.5'})
        # Confirm available recognized components; remaining reminders are optional.
        for item in session.unconfirmed_formal_review_items():
            session.confirm(item)
        completion = session.completion_status()
        self.assertTrue(completion.can_import)
        self.assertEqual(completion.blocking_error_count, 0)
        self.assertFalse(completion.missing_elevations)
        service = ProjectService()
        staged = service.stage_dxf_review_apply(ApplyDxfReviewRequest(
            ProjectDataModel(), DxfWorkflowStatus.REVIEW, 'replace', session.result,
            session.serialize_review_state()))
        data = staged.project_data
        self.assertEqual(len(data.struts), 15)
        self.assertTrue(all(not row['Zoning'] for row in data.struts))
        for row in data.struts:
            self.assertEqual((row['FromWaler'], row['ToWaler']), ('W3', 'W2'))
            row['Zoning'] = 'Z1'  # Explicit test design decision, not automatic import zoning.
        report = check_project(data)
        self.assertTrue(report.basic_valid, [issue.message for issue in report.basic.errors])
        self.assertFalse(report.preparation)
        self.assertFalse(staged.project_results.result_items)

        entry = entry_tests.ValidationOperationEntryTests()
        entry.setUp()
        self.addCleanup(entry.doCleanups)
        entry.app.project_data = data
        entry.app._project_results = staged.project_results
        with patch.object(support, 'build_global_solution', side_effect=AssertionError('zone Phase 2')):
            calls, _ = entry.invoke('_open_single_support_solver', support='S1（分區 Z1）')
            calls['SingleSupportSolverDialog'].assert_called_once()
            request = calls['SingleSupportSolverDialog'].call_args.args[1]
            optimizer = calls['SingleSupportSolverDialog'].call_args.args[2]
            self.assertTrue(request.is_initial)
            self.assertTrue(all(neighbor.unit is None for neighbor in request.neighbors))
            with contextlib.redirect_stdout(io.StringIO()):
                searched = optimizer.execute(request)
            self.assertTrue(searched.candidates, searched.message)
            self.assertFalse(staged.project_results.result_items)
            self.assertIsNone(staged.project_results.last_calculated_time)
            adopted = stage_single_support_adoption(data, staged.project_results, searched, 0).project_results
            first_id = adopted.selected_plan_ids[("support", "S1")]
            first_plan = adopted.plan_records[first_id]
            self.assertEqual(len(adopted.plan_records), 1)
            self.assertEqual(len(data.struts) - len(adopted.selected_plan_ids), 14)
            payload = service.build_project_payload(BuildProjectPayloadRequest(
                'Y1A-first-single', data, adopted, staged.workflow_status, staged.dxf_import_state, None))
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'project.json'
                with patch.object(support, 'generate_single_support_candidates', side_effect=AssertionError('load solved')), \
                        patch.object(support, 'evaluate_support_unit_pair', side_effect=AssertionError('load checked')):
                    manager = DxfAssetManager()
                    manager.save_project(path, payload, active_source=manager.runtime_report(Y1A_DXF_PATH).active_source,
                                         existing_asset=None)
                    reopened = service.load_project(path).hydrated_project
                self.assertEqual(reopened.workflow_status, DxfWorkflowStatus.COMPLETED)
                self.assertTrue((path.parent / 'source' / 'source.dxf').is_file())
                continued = initial_search(reopened.project_data, reopened.project_results, 'S2')
                self.assertTrue(continued.input.is_initial)
                self.assertIsNone(continued.input.source_result_id)
                self.assertTrue(any(n.member_ids == ('S1',) for n in continued.input.neighbors))
                self.assertTrue(continued.candidates, continued.message)
                appended = stage_single_support_adoption(reopened.project_data, reopened.project_results, continued, 0)
                self.assertEqual(len(appended.project_results.batches), 2)
                self.assertEqual(len(appended.project_results.plan_records), 2)
                self.assertEqual(appended.project_results.plan_records[first_id], first_plan)
                self.assertEqual({record.member_id for record in appended.project_results.plan_records.values()}, {"S1", "S2"})
        self.assertEqual(hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest(), source_hash)
