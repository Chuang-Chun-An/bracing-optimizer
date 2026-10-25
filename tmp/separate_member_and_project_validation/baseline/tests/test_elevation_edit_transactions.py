import copy
from unittest.mock import Mock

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
        def decline(*args, **kwargs):
            self.assertEqual(self.snapshot(),before)
            return False
        self.confirm.side_effect=decline
        self.assertFalse(self.height())
        self.assertEqual(self.snapshot(),before)
        self.assertFalse(execution.cancellation_token.is_cancelled)

    def test_elevation_accept_clears_only_related_layouts_and_all_runtime(self):
        registry=self.app._ensure_solver_operation_registry()
        handle=registry.register_snapshot(SolverKind.SUPPORT)
        execution=registry.start_execution(handle)
        self.assertTrue(self.height())
        self.assertEqual(self.app.project_data.member_elevations['struts']['S1'],1)
        self.assertEqual([plan.support_id for plan in self.app.result_items['Z1']['result'].plans],['S2','S3'])
        self.assertEqual(self.app.solver_memory,{})
        self.assertEqual(self.app.support_candidate_cache,{})
        self.assertEqual(registry.complete_execution(handle,execution.identity),CompletionDisposition.STALE)
        self.assertEqual(self.confirm.call_count,1)

    def test_elevation_number_only_with_no_effects_preserves_results_and_runtime(self):
        self.app._project_results.result_items.pop('W3-方案1',None)
        results=self.app._project_results
        before_cache=copy.deepcopy((self.app.solver_memory,self.app.support_candidate_cache))
        registry=self.app._ensure_solver_operation_registry()
        handle=registry.register_snapshot(SolverKind.SUPPORT)
        execution=registry.start_execution(handle)
        self.assertTrue(self.height('walers',2,'-2'))
        self.assertIs(self.app._project_results,results)
        self.assertEqual((self.app.solver_memory,self.app.support_candidate_cache),before_cache)
        self.assertTrue(registry.can_adopt(handle,execution.identity))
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
