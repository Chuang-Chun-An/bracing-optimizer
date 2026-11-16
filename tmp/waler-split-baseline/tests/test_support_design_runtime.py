import copy
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.solver_operation_registry import SolverKind, SnapshotState
from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone
from bracing_optimizer.application.support_design_editing import SupportDesignEditRequest, support_design_baseline
from tests import test_support_design_result_changes as material_fixtures
from tests import test_project_state_transactions as transaction_fixtures
from tests import test_optimize_support_zone as support_fixtures
from tests.support_comparison_fixtures import zone_from_configs


class SupportDesignRuntimeTests(unittest.TestCase):
    def test_material_effects_make_all_snapshots_stale_and_old_workers_cannot_adopt(self):
        fixture = material_fixtures.SupportDesignMaterialChangesTests()
        fixture.setUp()
        app = transaction_fixtures.ProjectStateTransactionFixture().build_app()
        app.project_data, app._project_results = fixture.data, fixture.results
        app._confirm_engineering_impact = Mock(return_value=True)
        registry = app._ensure_solver_operation_registry()
        handles = [registry.register_snapshot(kind) for kind in SolverKind]
        executions = [registry.start_execution(handle) for handle in handles]
        settings = replace(fixture.settings, forms=(replace(fixture.settings.forms[0], material_spec="乙"),))
        request = SupportDesignEditRequest(support_design_baseline(app.project_data, app._project_results), settings, {})
        self.assertTrue(app._commit_support_design_edit(request))
        for handle, execution in zip(handles, executions):
            self.assertEqual(registry.status(handle).state, SnapshotState.STALE)
            self.assertFalse(registry.can_adopt(handle, execution.identity))
        self.assertEqual(app.solver_memory, {})
        self.assertEqual(app.support_candidate_cache, {})
        self.assertTrue(all(plan.material_spec == "乙" for item in app.result_items.values() for plan in item["result"].plans))

    def test_unused_catalog_change_without_results_preserves_cache(self):
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.domain.support_design import SupportDesignSettings, SupportForm
        app = transaction_fixtures.ProjectStateTransactionFixture().build_app()
        app.project_data = ProjectDataModel.new_project()
        app._project_results = ProjectResultModel()
        before = copy.deepcopy((app.solver_memory, app.support_candidate_cache))
        settings = SupportDesignSettings((SupportForm("T01", "尚未使用"),))
        request = SupportDesignEditRequest(support_design_baseline(app.project_data, app._project_results), settings, {})
        self.assertTrue(app._commit_support_design_edit(request))
        self.assertEqual((app.solver_memory, app.support_candidate_cache), before)

    def test_same_engineering_cache_key_clones_current_material_instead_of_old_label(self):
        request = support_fixtures.OptimizeSupportZoneTests.request()
        config = request.input.configs[0]
        config.material_spec = "甲"
        plan = support.SupportPlan(support_id=config.support_id, pieces=[("steel", 4000), ("jack", 600), ("steel", 6000)],
            joints=[4000], gap=0, jack_placements=(support.JackPlacement(1, 4300, 2),), score=10., valid=True, material_spec="甲")
        cache = {}
        use_case = OptimizeSupportZone(cache)
        def assemble(**kwargs):
            units = [group[0] for group in kwargs["candidates_by_support"]]
            solution = support.GlobalSolution([plan for unit in units for plan in unit.plans], 10., True)
            solution._adjacency_units = units
            return solution
        with (patch.object(support, "generate_single_support_candidates", return_value=[plan]) as generate,
              patch.object(support, "build_global_solution", side_effect=assemble)):
            first = use_case.execute(request)
            use_case.adopt_candidate_cache_updates(first)
            before = copy.deepcopy(cache)
            changed = copy.deepcopy(config)
            changed.material_spec = "乙"
            second = use_case.execute(replace(request, input=zone_from_configs((changed,))))
        self.assertEqual(generate.call_count, 1)
        self.assertEqual(second.solution.plans[0].material_spec, "乙")
        self.assertEqual(second.solution.plans[0].pieces, plan.pieces)
        self.assertEqual(cache, before)
        self.assertEqual(second.candidate_cache_updates, {})


if __name__ == "__main__":
    unittest.main()
