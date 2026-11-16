import copy
from dataclasses import replace
import unittest
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_validation import ValidateProjectResults, ensure_validation_fresh
from bracing_optimizer.application.support_design_editing import (
    StaleSupportDesignEdit, SupportDesignEditRequest, SupportDesignEditing,
    support_design_baseline, validate_prepared_design_edit,
)
from bracing_optimizer.application.engineering_input_editing import EngineeringEditRequest, EngineeringInputEditing
from bracing_optimizer.application.member_elevations import project_member_elevation, stage_member_elevation_edit
from bracing_optimizer.domain.member_design import BeamDesignSetting, MemberForm, ZoneForms
from bracing_optimizer.domain.support_design import rename_support_form
from tests.test_beam_design_relations import cross_zone_project


class MemberDesignEditingTests(unittest.TestCase):
    def setUp(self):
        self.data = cross_zone_project()
        self.data.material_specs.extend({'Usage': usage, 'Spec': material}
                                       for usage in ('支撐', '圍令', '托梁') for material in ('甲', '乙'))
        self.results = ProjectResultModel(last_calculated_time='original-time')

    def prepare(self, settings, baseline=None):
        return SupportDesignEditing().prepare(self.data, self.results, SupportDesignEditRequest(
            support_design_baseline(self.data, self.results) if baseline is None else baseline, settings))

    def test_all_pages_stage_once_and_cancel_does_not_change_any_original_fact(self):
        baseline = support_design_baseline(self.data, self.results)
        settings = replace(self.data.support_design_settings,
            forms=(MemberForm('s', 'strut', '甲'), MemberForm('w', 'waler', '乙'), MemberForm('beam', 'beam', '甲')),
            zones=tuple(replace(zone, elevation_mm=-3500, form_ids=ZoneForms(waler='w', strut='s'))
                        for zone in self.data.support_design_settings.zones),
            beam_settings=(BeamDesignSetting('stable-beam', 'beam', -3500),))
        outcome = self.prepare(settings)
        self.assertTrue(outcome.changed)
        self.assertEqual([row['material_spec'] for row in outcome.project_data.struts], ['甲', '甲'])
        self.assertEqual([row['material_spec'] for row in outcome.project_data.walers], ['乙', '乙'])
        self.assertEqual(outcome.project_data.member_elevations['struts'], {'S1': -3500, 'S2': -3500})
        self.assertEqual(outcome.project_data.engineering_constraint_sources.sources[0].elevation_mm, -3500)
        self.assertEqual([row['BeamPositions'] for row in outcome.project_data.struts], ['1000', '1000'])
        outcome.project_data.validate_support_design_settings()
        validate_prepared_design_edit(outcome, self.data, self.results)
        self.assertEqual(support_design_baseline(self.data, self.results), baseline)

    def test_invalid_dangling_member_stale_auxiliary_and_failure_leave_entire_baseline(self):
        baseline = support_design_baseline(self.data, self.results)
        bad = replace(self.data.support_design_settings, beam_settings=(BeamDesignSetting('missing'),))
        with self.assertRaisesRegex(ValueError, '不存在'):
            self.prepare(bad)
        settings = replace(self.data.support_design_settings, beam_settings=(BeamDesignSetting('stable-beam', elevation_mm=-1),))
        with patch('bracing_optimizer.application.engineering_constraint_projection.rebuild_traced_constraints',
                   side_effect=ValueError('projection failed')):
            with self.assertRaisesRegex(ValueError, 'projection failed'):
                self.prepare(settings)
        self.assertEqual(support_design_baseline(self.data, self.results), baseline)
        prepared = self.prepare(settings)
        self.data.auxiliary_design_members = replace(self.data.auxiliary_design_members, members=())
        with self.assertRaises(StaleSupportDesignEdit):
            validate_prepared_design_edit(prepared, self.data, self.results)

    def test_noop_never_reprojects_or_prepares_results(self):
        baseline = support_design_baseline(self.data, self.results)
        with patch('bracing_optimizer.application.engineering_constraint_projection.rebuild_traced_constraints',
                   side_effect=AssertionError('no-op reprojected')), \
             patch.object(SupportDesignEditing, '_prepare_results', side_effect=AssertionError('no-op results')):
            outcome = self.prepare(self.data.support_design_settings)
        self.assertFalse(outcome.changed)
        self.assertFalse(outcome.has_result_effects)
        self.assertEqual(support_design_baseline(self.data, self.results), baseline)

    def test_history_retained_pending_without_search_or_evaluation_and_rename_preserves_proof(self):
        settings = replace(self.data.support_design_settings, forms=(MemberForm('s', 'strut'),))
        self.data = self.prepare(settings).project_data
        plan = support.SupportPlan('S1', [('Steel', 3000)], [3000], 0, (), 12., True)
        self.results = ProjectResultModel({'old': {'type': 'support', 'result': support.GlobalSolution([plan], 12., True)}},
                                          last_calculated_time='original-time')
        validator = ValidateProjectResults(plan_validator=lambda *_: {'state': 'passed', 'issues': [], 'reason': ''},
            combination_validator=lambda *_: {'state': 'passed', 'issues': [], 'reason': ''})
        validator.run(self.data, self.results)
        history = copy.deepcopy(self.results.enable_history().to_data())
        with patch.object(support, 'validate_support_layout', side_effect=AssertionError('evaluated')), \
             patch.object(support, 'evaluate_single_support', side_effect=AssertionError('searched')):
            renamed = self.prepare(rename_support_form(settings, 's', 'new-id'))
            self.assertFalse(renamed.has_result_effects)
            self.assertTrue(ensure_validation_fresh(renamed.project_data, renamed.project_results))
            changed = self.prepare(replace(settings, beam_settings=(BeamDesignSetting('stable-beam', elevation_mm=-1000),)))
        self.assertTrue(changed.has_result_effects)
        self.assertEqual(changed.project_results.enable_history().to_data()['plan_records'], history['plan_records'])
        self.assertEqual(changed.project_results.enable_history().to_data()['batches'], history['batches'])
        self.assertEqual(changed.project_results.current_validation['combination']['state'], 'pending')
        self.assertEqual(changed.project_results.last_calculated_time, 'original-time')

    def test_one_strut_zone_move_preserves_partner_group_and_updates_only_selected_assignment(self):
        for row in self.data.struts:
            row['SharedLayoutGroup'] = 'G'
        row = self.data.struts[0]
        outcome = EngineeringInputEditing().prepare(self.data, self.results, EngineeringEditRequest(
            'struts', 0, copy.deepcopy(row), {**row, 'Zoning': ''}))
        staged = outcome.plan.project_data
        self.assertEqual([r['Zoning'] for r in staged.struts], ['', 'B'])
        self.assertEqual([r['SharedLayoutGroup'] for r in staged.struts], ['G', 'G'])
        self.assertIsNone(project_member_elevation(staged, 'struts', 'S1').value_mm)
        self.assertEqual(staged.member_elevations['struts'], {'S2': 0})
        self.assertEqual(self.data.struts[0]['Zoning'], 'A')

    def test_id_rename_delete_and_reuse_preserve_typed_identity_without_inherited_values(self):
        self.data.replace_row('struts', 0, {**self.data.struts[0], 'StrutID': 'new'})
        self.assertTrue(any(a.role == 'strut' and a.member_id == 'new' for a in self.data.support_design_settings.assignments))
        self.assertEqual(self.data.engineering_constraint_sources.fields[0].host_id, 'new')
        self.assertNotIn('S1', self.data.member_elevations['struts'])
        self.data.replace_table('struts', self.data.struts[1:])
        self.assertFalse(any(a.member_id == 'new' for a in self.data.support_design_settings.assignments))
        self.data.replace_table('struts', [*self.data.struts, {'StrutID': 'new'}])
        self.data.initialize_new_member_elevation('struts', self.data.struts[-1])
        self.assertIsNone(project_member_elevation(self.data, 'struts', 'new').value_mm)
        self.assertEqual(self.data.struts[-1]['Zoning'], '')
        self.data.validate_support_design_settings()

    def test_v2_rejects_individual_material_and_elevation_commands_atomically(self):
        baseline = support_design_baseline(self.data, self.results)
        for table in ('walers', 'struts'):
            with self.assertRaisesRegex(ValueError, '不可逐支覆寫'):
                self.data.replace_row(table, 0, {**self.data.rows(table)[0], 'material_spec': '甲'})
            with self.assertRaisesRegex(ValueError, '設計分區'):
                stage_member_elevation_edit(self.data, table, self.data.rows(table)[0][{'walers': 'WalerID', 'struts': 'StrutID'}[table]], '1')
        row = self.data.struts[0]
        with self.assertRaisesRegex(ValueError, '不可逐支覆寫'):
            EngineeringInputEditing().prepare(self.data, self.results,
                EngineeringEditRequest('struts', 0, copy.deepcopy(row), copy.deepcopy(row), 1000, 0))
        self.assertEqual(support_design_baseline(self.data, self.results), baseline)

    def test_new_project_and_cad_add_never_create_individual_zero_defaults(self):
        from bracing_optimizer.application.project_data import ProjectDataModel
        from tests.test_cad_builder_integration import CADBuilderIntegrationTests
        fixture = CADBuilderIntegrationTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        for role, table in (('waler', 'walers'), ('strut', 'struts'), ('brace', 'braces')):
            with self.subTest(role=role):
                app = fixture.main_app_for_cad_import(walers=[])
                app.project_data = ProjectDataModel.new_project()
                app._apply_cad_event({'event_id': 'v2-add-' + role, 'type': role, 'operation': 'add',
                    'coordinate_space': 'WCS', 'data': {'StartX': 0, 'StartY': 0, 'EndX': 2000, 'EndY': 0}})
                self.assertEqual(len(app.project_data.rows(table)), 1)
                self.assertTrue(app.project_data.uses_member_design)
                self.assertEqual(app.project_data.member_elevations[table], {})
                self.assertFalse(app.project_data.support_design_settings.assignments)
                app.project_data.validate_support_design_settings()
