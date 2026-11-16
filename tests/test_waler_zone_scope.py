import copy
from dataclasses import replace
import unittest
from unittest.mock import patch

from bracing_optimizer.application.member_design_projection import apply_design_projection
from bracing_optimizer.application.project_checks import check_project
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_solver_readiness import CalculationOperation
from bracing_optimizer.application.solver_input_builder import WalerInputBuilder, SolverInputBuildError
from bracing_optimizer.application.waler_solve_scope import (
    resolve_waler_scope, waler_scope_choices, uses_waler_design_zones,
)
from bracing_optimizer.domain.member_design import (
    ZoneForms, MemberForm, MemberDesignSettings, MemberDesignZone, MemberAssignment, assign_member_zone,
)
from bracing_optimizer.domain.support_design import SupportDesignSettings
from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from bracing_optimizer.application.optimize_waler_global import OptimizeWalerGlobal, OptimizeWalerGlobalRequest
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_history import ResultHistory
from tests.test_optimize_waler_global import FakeWalerOptimizer
from tests.test_member_design_readiness import design_project


def two_zone_project():
    data = design_project()
    for row in data.walers:
        row['EndY'] = 5000
    settings = assign_member_zone(data.support_design_settings, 'waler', 'W2', 'B')
    settings = replace(settings, zones=tuple(
        replace(zone, form_ids=ZoneForms(strut='s', waler='w')) if zone.id == 'B' else zone
        for zone in settings.zones))
    apply_design_projection(data, settings)
    return data


def solve_zone(data, zone_id='W'):
    inputs = tuple(WalerInputBuilder.build_zone(data, zone_id).values())
    calls = []
    plans = {item.waler_id: [{'valid': True, 'segments': [item.total_length],
                            'joints': [], 'score': 10}] for item in inputs}
    result = OptimizeWalerGlobal(lambda: FakeWalerOptimizer(plans, calls)).execute(
        OptimizeWalerGlobalRequest(inputs, MaterialRatioTargets.normalized(20, 50, 30),
                                  solve_scope=resolve_waler_scope(data, zone_id)))
    return result, calls


class WalerZoneScopeTests(unittest.TestCase):
    def test_scope_uses_own_assignment_not_connected_support_zone(self):
        data = two_zone_project()
        before = copy.deepcopy(data.to_case_data())
        self.assertEqual(resolve_waler_scope(data, 'W').eligible_ids, ('W1',))
        self.assertEqual(resolve_waler_scope(data, 'B').eligible_ids, ('W2',))
        self.assertEqual(resolve_waler_scope(data, 'A').owned_ids, ())
        self.assertEqual(len(waler_scope_choices(data)), 3)
        self.assertEqual(data.to_case_data(), before)

    def test_legacy_and_invalid_mode_do_not_guess_zones(self):
        data = ProjectDataModel()
        for settings in (None, SupportDesignSettings()):
            data.support_design_settings = settings
            self.assertFalse(uses_waler_design_zones(data))
            self.assertEqual(waler_scope_choices(data), ())
            with self.assertRaises(ValueError):
                resolve_waler_scope(data, 'A')
        data.support_design_settings = {'format_version': 999}
        with self.assertRaises(ValueError):
            uses_waler_design_zones(data)

    def test_missing_zone_is_rejected(self):
        with self.assertRaises(ValueError):
            resolve_waler_scope(two_zone_project(), 'deleted')

    def test_scoped_input_keeps_cross_zone_forbidden_points(self):
        data = two_zone_project()
        all_inputs = WalerInputBuilder.build_all(data)
        scoped = WalerInputBuilder.build_zone(data, 'W')
        self.assertEqual(tuple(scoped), ('W1',))
        self.assertEqual(scoped['W1'], all_inputs['W1'])
        self.assertTrue(scoped['W1'].forbidden_points)

    def test_other_zone_missing_form_does_not_block_target(self):
        data = two_zone_project()
        settings = replace(data.support_design_settings, zones=tuple(
            replace(zone, form_ids=ZoneForms()) if zone.id == 'B' else zone
            for zone in data.support_design_settings.zones))
        apply_design_projection(data, settings)
        report = check_project(data)
        self.assertTrue(report.basic_valid)
        self.assertTrue(report.can_execute(CalculationOperation.WALER_ZONE, 'W'))
        self.assertFalse(report.can_execute(CalculationOperation.WALER_ZONE, 'B'))
        self.assertFalse(report.can_execute(CalculationOperation.GLOBAL_WALER))
        self.assertEqual(tuple(WalerInputBuilder.build_zone(data, 'W')), ('W1',))
        with self.assertRaisesRegex(SolverInputBuildError, '型式'):
            WalerInputBuilder.build_zone(data, 'B')

    def test_other_zone_missing_elevation_still_blocks(self):
        data = two_zone_project()
        apply_design_projection(data, replace(data.support_design_settings, zones=tuple(
            replace(zone, elevation_mm=None) if zone.id == 'B' else zone
            for zone in data.support_design_settings.zones)))
        self.assertFalse(check_project(data).can_execute(CalculationOperation.WALER_ZONE, 'W'))
        with self.assertRaises(SolverInputBuildError):
            WalerInputBuilder.build_zone(data, 'W')

    def test_empty_zone_never_builds_an_operation(self):
        data = two_zone_project()
        with self.assertRaises(SolverInputBuildError):
            WalerInputBuilder.build_zone(data, 'A')

    def test_rc_classification_and_missing_lengths_are_local(self):
        data = two_zone_project()
        data.material_specs.append({'Usage': '圍令', 'Spec': 'Unavailable'})
        settings = replace(data.support_design_settings,
            forms=(*data.support_design_settings.forms, MemberForm('rc', 'waler', 'RC'),
                   MemberForm('bad', 'waler', 'Unavailable')),
            zones=tuple(replace(z, form_ids=ZoneForms(waler='bad', strut='s')) if z.id == 'B' else z
                        for z in data.support_design_settings.zones))
        apply_design_projection(data, settings)
        self.assertEqual(tuple(WalerInputBuilder.build_zone(data, 'W')), ('W1',))
        with self.assertRaisesRegex(SolverInputBuildError, '料長'):
            WalerInputBuilder.build_zone(data, 'B')
        apply_design_projection(data, replace(settings, zones=tuple(
            replace(z, form_ids=ZoneForms(waler='rc', strut='s')) if z.id == 'B' else z for z in settings.zones)))
        self.assertEqual(resolve_waler_scope(data, 'B').rc_ids, ('W2',))
        with self.assertRaises(SolverInputBuildError):
            WalerInputBuilder.build_zone(data, 'B')

    def test_zero_inventory_is_purchasable_not_a_gate(self):
        data = two_zone_project()
        data.material_specs.append({'Usage': '圍令', 'Spec': 'M'})
        data.inventory.append({'ItemCode': 'M-6000', 'Usage': '圍令', 'Spec': 'M', 'Length': 6000, 'Qty': 0})
        apply_design_projection(data, replace(data.support_design_settings, forms=tuple(
            replace(f, material_spec='M') if f.id == 'w' else f for f in data.support_design_settings.forms)))
        inputs = WalerInputBuilder.build_zone(data, 'W')
        self.assertEqual(inputs['W1'].purchasable_lengths, (6000,))

    def test_shared_unit_crossing_zone_is_rejected_without_changing_membership(self):
        data = two_zone_project()
        data.struts.clear()
        apply_design_projection(data, replace(data.support_design_settings, assignments=tuple(
            a for a in data.support_design_settings.assignments if a.role == 'waler')))
        for row in data.walers:
            row['SharedLayoutGroup'] = 'G'
        report = check_project(data)
        self.assertTrue(report.basic_valid)
        self.assertFalse(report.can_execute(CalculationOperation.WALER_ZONE, 'W'))
        self.assertTrue(report.can_execute(CalculationOperation.GLOBAL_WALER))
        self.assertTrue(report.can_execute(CalculationOperation.SINGLE_WALER, 'W1'))
        with self.assertRaisesRegex(ValueError, '跨區'):
            WalerInputBuilder.build_zone(data, 'W')
        self.assertEqual(resolve_waler_scope(data, 'B').eligible_ids, ('W2',))

    def test_solver_only_receives_zone_and_adoption_preserves_other_selections(self):
        data = two_zone_project()
        result, calls = solve_zone(data)
        self.assertEqual(calls, ['W1'])
        self.assertFalse(result.diagnostics.shared_inventory_optimized)
        model = ProjectResultModel()
        model.adopt_batch([{'member_kind': 'waler', 'member_id': 'W2',
                            'pieces': [('steel', 3000)], 'calculation': {}}],
                          source='single-waler', event_id='other')
        selected = model.selected_plan_ids[('waler', 'W2')]
        staged = model.stage_waler_global_result(result, project_data=data)
        adopted = staged.project_results
        self.assertEqual(adopted.selected_plan_ids[('waler', 'W2')], selected)
        self.assertEqual(len(adopted.batches), 2)
        batch = max(adopted.batches.values(), key=lambda b: b.sequence)
        self.assertEqual(batch.provenance['waler_solve_scope']['zone_name_at_calculation'], 'W')
        self.assertFalse(adopted.stage_waler_global_result(result, project_data=data).changed)

    def test_scope_request_cannot_drop_or_add_members(self):
        data = two_zone_project()
        inputs = tuple(WalerInputBuilder.build_all(data).values())
        optimizer = OptimizeWalerGlobal(lambda: self.fail('must not search'))
        with self.assertRaisesRegex(ValueError, '集合'):
            optimizer.execute(OptimizeWalerGlobalRequest(
                inputs, MaterialRatioTargets.normalized(20, 50, 30),
                solve_scope=resolve_waler_scope(data, 'W')))

    def test_complete_shared_pair_inside_zone_is_searched_and_adopted_together(self):
        from tests.test_double_waler_groups import paired_project
        from bracing_optimizer.application.optimize_waler_pair import build_waler_pair_input
        data = paired_project()
        apply_design_projection(data, MemberDesignSettings(
            forms=(MemberForm('w', 'waler'),), zones=(MemberDesignZone('Z', 'Z', 0, ZoneForms(waler='w')),),
            assignments=(MemberAssignment('waler', 'W1', 'Z'), MemberAssignment('waler', 'W2', 'Z'))))
        inputs = tuple(WalerInputBuilder.build_zone(data, 'Z').values())
        pair = build_waler_pair_input(data, 'W1')

        def evolve(*args, diagnostics_out, **kwargs):
            diagnostics_out.update(best_score_history=[1.] * 10, valid_candidate_count=1, unique_valid_solution_count=1)
            self.assertTrue(kwargs['retain_all_final_results'])
            return [{'segments': [6000, 6000, 8000], 'joints': [6000, 12000], 'valid': True,
                     'score': 1., 'gap': 0, 'tail_adjustment': 0}]

        with patch('bracing_optimizer.application.optimize_waler.wales.evolve', side_effect=evolve) as search:
            result = OptimizeWalerGlobal().execute(OptimizeWalerGlobalRequest(
                inputs, MaterialRatioTargets.normalized(20, 50, 30), (pair,), resolve_waler_scope(data, 'Z')))
        self.assertTrue(result.solution.valid, result.solution.reason)
        self.assertEqual(search.call_count, len(result.local_results[0].result.diagnostics.stage_records))
        adopted = ProjectResultModel().stage_waler_global_result(result, project_data=data).project_results
        self.assertEqual(set(adopted.selected_plan_ids), {('waler', 'W1'), ('waler', 'W2')})
        self.assertEqual(len(adopted.batches), 1)

    def test_late_completion_rejects_membership_material_or_deleted_zone(self):
        data = two_zone_project()
        result, _ = solve_zone(data)
        model = ProjectResultModel()
        before = copy.deepcopy(model)
        moved = copy.deepcopy(data)
        apply_design_projection(moved, assign_member_zone(moved.support_design_settings, 'waler', 'W1', 'B'))
        with self.assertRaisesRegex(ValueError, '變更'):
            model.stage_waler_global_result(result, project_data=moved)
        altered = copy.deepcopy(data)
        altered.walers[0]['EndY'] += 100
        with self.assertRaisesRegex(ValueError, '變更'):
            model.stage_waler_global_result(result, project_data=altered)
        self.assertEqual(model, before)

    def test_output_cannot_omit_add_or_duplicate_members(self):
        data = two_zone_project()
        result, _ = solve_zone(data)
        candidate = result.solution.selected_candidates[0]
        for candidates in ((), (candidate, candidate), (replace(candidate, waler_id='W2'),)):
            damaged = replace(result, solution=replace(result.solution, selected_candidates=candidates))
            with self.assertRaisesRegex(ValueError, '集合'):
                ProjectResultModel().stage_waler_global_result(damaged, project_data=data)
        with self.assertRaisesRegex(ValueError, '比例'):
            ProjectResultModel().stage_waler_global_result(
                replace(result, request_ratio_targets=MaterialRatioTargets.normalized(1, 0, 0)), project_data=data)

    def test_zone_provenance_roundtrips_and_does_not_follow_current_name(self):
        data = two_zone_project()
        result, _ = solve_zone(data)
        adopted = ProjectResultModel().stage_waler_global_result(result, project_data=data).project_results
        payload = adopted.to_payload([])
        loaded = ProjectResultModel.from_payload(payload)
        self.assertEqual(loaded.selected_plan_ids, adopted.selected_plan_ids)
        self.assertEqual(loaded.batches, adopted.batches)
        renamed = replace(data.support_design_settings, zones=tuple(
            replace(zone, name='Renamed') if zone.id == 'W' else zone for zone in data.support_design_settings.zones))
        apply_design_projection(data, renamed)
        self.assertEqual(next(iter(loaded.batches.values())).provenance['waler_solve_scope']['zone_name_at_calculation'], 'W')
        raw = loaded._history.to_data()
        # A malformed new marker cannot silently fall back to legacy history.
        next(iter(raw['batches'].values()))['provenance']['waler_solve_scope']['version'] = 99
        with self.assertRaisesRegex(ValueError, '來源'):
            ResultHistory.from_data(raw)


if __name__ == '__main__':
    unittest.main()
