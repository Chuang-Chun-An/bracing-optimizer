import copy
from unittest.mock import Mock, patch
from bracing_optimizer.application.project_results import ProjectResultModel

import unittest
from tests import test_engineering_edit_transactions as transactions
from bracing_optimizer.application.solver_operation_registry import SolverKind, CompletionDisposition


class ElevationEditTransactionsTests(unittest.TestCase):
    def setUp(self):
        fixture = transactions.EngineeringEditTransactionsTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.app, self.confirm, self.snapshot = fixture.app, fixture.confirm, fixture.snapshot
        self.app._load_member_elevation = Mock()
        self.app._refresh_project_status_display = Mock()
        self.app._update_window_title = Mock()

    def height(self, table='struts', index=0, text='0.001'):
        return self.app._commit_member_center_elevation(table,index,text)

    def test_elevation_confirmation_precedes_all_mutations_and_cancel_is_atomic(self):
        registry=self.app._ensure_solver_operation_registry()
        handle=registry.register_snapshot(SolverKind.SUPPORT)
        execution=registry.start_execution(handle)
        before=self.snapshot()
        with patch.object(ProjectResultModel, 'to_payload', side_effect=ValueError('staging failed')):
            with self.assertRaisesRegex(ValueError, 'staging failed'):
                self.height()
        self.assertEqual(self.snapshot(),before)
        self.assertFalse(execution.cancellation_token.is_cancelled)
        self.confirm.assert_not_called()

    def test_elevation_accept_clears_only_related_layouts_and_all_runtime(self):
        registry=self.app._ensure_solver_operation_registry()
        handle=registry.register_snapshot(SolverKind.SUPPORT)
        execution=registry.start_execution(handle)
        self.assertTrue(self.height())
        self.assertEqual(self.app.project_data.member_elevations['struts']['S1'],1)
        self.assertEqual({record.member_id for record in self.app._project_results.plan_records.values() if record.member_kind == 'support'}, {'S1', 'S2', 'S3'})
        self.assertEqual(self.app._project_results.current_validation['combination']['state'], 'pending')
        self.assertEqual(self.app.solver_memory,{})
        self.assertEqual(self.app.support_candidate_cache,{})
        self.assertEqual(registry.complete_execution(handle,execution.identity),CompletionDisposition.STALE)
        self.confirm.assert_not_called()

    def test_elevation_number_only_with_no_effects_preserves_results_and_runtime(self):
        before = self.app._project_results.plan_records
        selected = self.app._project_results.selected_plan_ids
        registry=self.app._ensure_solver_operation_registry()
        handle=registry.register_snapshot(SolverKind.SUPPORT)
        execution=registry.start_execution(handle)
        self.assertTrue(self.height('walers',2,'-2'))
        self.assertEqual(self.app._project_results.plan_records, before)
        self.assertEqual(self.app._project_results.selected_plan_ids, selected)
        self.assertEqual(self.app.solver_memory, {})
        self.assertEqual(self.app.support_candidate_cache, {})
        self.assertTrue(execution.cancellation_token.is_cancelled)
        self.confirm.assert_not_called()

    def test_elevation_does_not_stale_dxf_xy_binding(self):
        self.app.dxf_last_import_debug={'binding_stale':False,'source_fingerprint':'same'}
        before=copy.deepcopy(self.app.dxf_last_import_debug)
        self.assertTrue(self.height())
        self.assertEqual(self.app.dxf_last_import_debug,before)

    def test_equal_numeric_auxiliary_submission_is_a_true_noop_without_dirty_or_metadata(self):
        self.app.struts[0]['BeamPositions']='1000'
        before=self.snapshot()
        self.assertFalse(self.app._commit_engineering_row('struts',0,
            dict(self.app.struts[0],BeamPositions='1000.0')))
        self.assertEqual(self.snapshot(),before)
        self.assertIsNone(self.app.project_data.engineering_constraint_sources)
        self.confirm.assert_not_called()
