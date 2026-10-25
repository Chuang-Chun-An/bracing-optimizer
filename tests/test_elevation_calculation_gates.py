import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.application.plan_editing import SupportPlanEditing, WalerPlanEditing
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from bracing_optimizer.application.elevation_validation import require_valid_project
from bracing_optimizer.presentation.dialogs.support_solver_dialog import SupportSolverDialog
from bracing_optimizer.presentation.dialogs.waler_solver_dialog import WalerSolverDialog
from bracing_optimizer.presentation.dialogs.waler_global_solver_dialog import WalerGlobalSolverDialog
from bracing_optimizer.presentation.dialogs.single_support_solver_dialog import SingleSupportSolverDialog
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.application.project_results import ProjectResultModel
from tests.test_engineering_input_change_impact import project


class ElevationCalculationGateTests(unittest.TestCase):
    def setUp(self):
        self.data=project()
        self.data.member_elevations['walers'].pop('W3')

    def test_manual_edit_initialization_and_single_support_check_the_entire_project(self):
        for start in (lambda: SupportPlanEditing(self.data,SupportInputBuilder()).config_by_id('S1'),
                      lambda: WalerPlanEditing(self.data),
                      lambda: SingleSupportInputBuilder().build(self.data,ProjectResultModel(),'S1')):
            with self.assertRaisesRegex(ValueError,'W3'):
                start()

    def test_all_dialogs_check_current_project_before_cache_or_worker(self):
        for cls,method in ((SupportSolverDialog,'_run_solver'),(WalerSolverDialog,'_run_solver'),
                           (WalerGlobalSolverDialog,'_run'),(SingleSupportSolverDialog,'_run_solver')):
            with self.subTest(dialog=cls.__name__):
                dialog=cls.__new__(cls)
                dialog.adoption_guard=lambda: require_valid_project(self.data)
                dialog.summary_var=Mock()
                dialog._calculation_running=False
                dialog._snapshot_stale=False
                dialog.operation_registry=Mock()
                dialog.solver_memory=Mock()
                dialog.callback=Mock()
                with patch('threading.Thread') as thread:
                    getattr(dialog,method)()
                thread.assert_not_called()
                dialog.operation_registry.start_execution.assert_not_called()
                dialog.solver_memory.get.assert_not_called()
                dialog.callback.assert_not_called()
                self.assertIn('W3',dialog.summary_var.set.call_args.args[0])

    def test_late_worker_completion_cannot_adopt_or_update_caches_after_gate_fails(self):
        from tests.test_solver_dialog_operation_gate import SolverDialogOperationGateTests as Fixture
        from bracing_optimizer.application.solver_operation_registry import SolverKind
        fixture=Fixture()
        for kind,maker in ((SolverKind.SUPPORT,fixture._support_dialog),
                           (SolverKind.SINGLE_WALER,fixture._single_dialog),
                           (SolverKind.GLOBAL_WALER,fixture._global_dialog)):
            with self.subTest(kind=kind):
                registry,handle,execution=fixture._registry_execution(kind)
                dialog=maker(registry,handle)
                dialog.adoption_guard=lambda:require_valid_project(self.data)
                if kind is SolverKind.SUPPORT:
                    dialog._finish_worker(object(),object(),None,execution=execution,operation_result=object())
                    dialog.callback.assert_not_called()
                    dialog.optimize_support_zone.adopt_candidate_cache_updates.assert_not_called()
                elif kind is SolverKind.SINGLE_WALER:
                    dialog._finish_worker([{'segments':[4000]}],object(),None,config=object(),execution=execution)
                    dialog._display_results.assert_not_called()
                    dialog._save_solver_memory.assert_not_called()
                else:
                    dialog._finish_worker(object(),None,execution=execution)
                    dialog._display_result.assert_not_called()
                    dialog._adopt_current_result.assert_not_called()

    def test_manual_zone_context_keeps_original_project_and_auxiliary_foreign_keys(self):
        from dataclasses import replace
        from tests.test_engineering_constraint_projection import project as traced_project
        from bracing_optimizer.application.engineering_constraints import validate_constraint_sources
        data=traced_project()
        data.struts[0]['Zoning']='Z1'
        data.struts.append(dict(data.struts[0],StrutID='S2',StartY=1000,EndY=1000,Zoning='Z2'))
        data.member_elevations['struts']['S2']=0
        state=data.engineering_constraint_sources
        state=replace(state,fields=(*state.fields,replace(state.fields[0],host_id='S2')))
        data.engineering_constraint_sources=validate_constraint_sources(state.to_data(),data.geometry_rows())
        require_valid_project(data)
        service=SupportPlanEditing(data,SupportInputBuilder())
        zone=service._zone_input_for_support('S1')
        self.assertEqual([config.support_id for config in zone.configs],['S1'])
