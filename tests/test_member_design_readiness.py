import copy
from dataclasses import replace
import unittest

from bracing_optimizer.application.member_design_projection import apply_design_projection
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_solver_readiness import CalculationOperation, ProjectSolverReadiness
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.application.solver_input_builder import SolverInputBuildError, SupportInputBuilder
from bracing_optimizer.application.support_design_editing import SupportDesignEditing, SupportDesignEditRequest, support_design_baseline
from bracing_optimizer.domain.member_design import MemberAssignment, MemberDesignSettings, MemberDesignZone, MemberForm, ZoneForms, assign_member_zone


def design_project():
    data = ProjectDataModel(
        walers=[{'WalerID': identifier, 'StartX': x, 'StartY': -1000, 'EndX': x, 'EndY': 2000}
                for identifier, x in (('W1', 0), ('W2', 10000))],
        struts=[{'StrutID': identifier, 'StartX': 0, 'StartY': y, 'EndX': 10000, 'EndY': y,
                 'FromWaler': 'W1', 'ToWaler': 'W2', 'ColumnPositions': '5000'} for identifier, y in (('S1', 0), ('S2', 1000))])
    settings = MemberDesignSettings(forms=(MemberForm('s', 'strut'), MemberForm('w', 'waler')),
        zones=(MemberDesignZone('A', 'A', 0, ZoneForms(strut='s')), MemberDesignZone('B', 'B', 0, ZoneForms(strut='s')),
               MemberDesignZone('W', 'W', 0, ZoneForms(waler='w'))),
        assignments=(MemberAssignment('strut', 'S1', 'A'), MemberAssignment('strut', 'S2', 'A'),
                     MemberAssignment('waler', 'W1', 'W'), MemberAssignment('waler', 'W2', 'W')))
    apply_design_projection(data, settings)
    return data


class MemberDesignReadinessTests(unittest.TestCase):
    def prepare(self, data, settings):
        results = ProjectResultModel()
        return SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(support_design_baseline(data, results), settings)).project_data

    def test_same_group_cross_zone_is_savable_state_but_current_gate_rejects_until_corrected(self):
        data = design_project()
        for row in data.struts:
            row['SharedLayoutGroup'] = 'G'
        baseline = copy.deepcopy(data.to_case_data())
        self.assertTrue(ProjectDataValidator().validate(data).valid)
        self.assertEqual(len(SupportInputBuilder().build_zone(data, 'A').configs), 2)
        moved = self.prepare(data, assign_member_zone(data.support_design_settings, 'strut', 'S1', 'B'))
        moved.validate_support_design_settings()
        self.assertTrue(any('相同分區' in issue.message for issue in ProjectDataValidator().validate(moved).errors))
        with self.assertRaisesRegex(SolverInputBuildError, '相同分區'):
            SupportInputBuilder().build_zone(moved, 'B')
        self.assertEqual([row['SharedLayoutGroup'] for row in moved.struts], ['G', 'G'])
        restored = self.prepare(moved, assign_member_zone(moved.support_design_settings, 'strut', 'S1', 'A'))
        self.assertTrue(ProjectDataValidator().validate(restored).valid)
        self.assertEqual(len(SupportInputBuilder().build_zone(restored, 'A').configs), 2)
        self.assertEqual(data.to_case_data(), baseline)

    def test_cross_zone_general_connections_stay_valid_and_missing_endpoint_form_is_scoped(self):
        data = design_project()
        self.assertTrue(ProjectDataValidator().validate(data).valid)
        self.assertFalse(ProjectSolverReadiness().check(data))
        settings = replace(data.support_design_settings,
            zones=tuple(replace(zone, form_ids=ZoneForms()) if zone.id == 'W' else zone for zone in data.support_design_settings.zones))
        data = self.prepare(data, settings)
        self.assertTrue(ProjectDataValidator().validate(data).valid)
        with self.assertRaisesRegex(SolverInputBuildError, '端點圍令 W1.*尚未指定圍令型式'):
            SupportInputBuilder().build_one(data, 'S1')
        issues = ProjectSolverReadiness().scoped_check(data)
        self.assertTrue(any(issue.blocks(CalculationOperation.SINGLE_WALER, ('W1',), '') for issue in issues))
        self.assertTrue(any(issue.blocks(CalculationOperation.SUPPORT_ZONE, (), 'A') for issue in issues))

    def test_missing_form_elsewhere_does_not_block_target_but_missing_elevation_still_blocks_whole_project(self):
        data = design_project()
        data = self.prepare(data, assign_member_zone(data.support_design_settings, 'strut', 'S2', 'B'))
        settings = replace(data.support_design_settings,
            zones=tuple(replace(zone, form_ids=ZoneForms()) if zone.id == 'B' else zone for zone in data.support_design_settings.zones))
        data = self.prepare(data, settings)
        self.assertTrue(ProjectDataValidator().validate(data).valid)
        self.assertEqual(len(SupportInputBuilder().build_zone(data, 'A').configs), 1)
        with self.assertRaisesRegex(SolverInputBuildError, '型式'):
            SupportInputBuilder().build_zone(data, 'B')
        settings = replace(settings, zones=tuple(replace(zone, elevation_mm=None) if zone.id == 'B' else zone for zone in settings.zones))
        data = self.prepare(data, settings)
        with self.assertRaisesRegex(SolverInputBuildError, 'S2.*缺少有效'):
            SupportInputBuilder().build_zone(data, 'A')

    def test_cross_zone_elevation_mismatch_is_located_without_moving_waler_owner(self):
        data = design_project()
        settings = replace(data.support_design_settings,
            zones=tuple(replace(zone, elevation_mm=-3500) if zone.id == 'A' else zone for zone in data.support_design_settings.zones))
        moved = self.prepare(data, settings)
        messages = '；'.join(issue.message for issue in ProjectDataValidator().validate(moved).errors)
        for text in ('S1／A -3.500', 'W1／W 0.000'):
            self.assertIn(text, messages)
        self.assertEqual(moved.member_elevations['walers'], {'W1': 0, 'W2': 0})

    def test_explicit_result_validation_still_evaluates_unaffected_zone_and_preserves_history(self):
        from bracing_optimizer.algorithms.support import SupportPlan, GlobalSolution
        from bracing_optimizer.application.result_validation import ValidateProjectResults
        data = design_project()
        data = self.prepare(data, assign_member_zone(data.support_design_settings, 'strut', 'S2', 'B'))
        plans = [SupportPlan(identifier, [('Steel', 9400), ('Jack', 600)], [9400], 0, (), 1., True)
                 for identifier in ('S1', 'S2')]
        results = ProjectResultModel({'old': {'type': 'support', 'result': GlobalSolution(plans, 2., True)}},
                                     last_calculated_time='original')
        records = copy.deepcopy(results.enable_history().to_data()['plan_records'])
        settings = replace(data.support_design_settings,
            zones=tuple(replace(zone, elevation_mm=-3500) if zone.id == 'A' else zone for zone in data.support_design_settings.zones))
        changed = SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(support_design_baseline(data, results), settings))
        ValidateProjectResults().run(changed.project_data, changed.project_results)
        verdicts = {record.member_id: changed.project_results.current_validation['plans'][key]
                    for key, record in changed.project_results.plan_records.items()}
        self.assertEqual(verdicts['S1']['state'], 'not_evaluable')
        self.assertIn(verdicts['S2']['state'], ('passed', 'failed'))
        self.assertEqual(changed.project_results.enable_history().to_data()['plan_records'], records)
        self.assertEqual(changed.project_results.last_calculated_time, 'original')
