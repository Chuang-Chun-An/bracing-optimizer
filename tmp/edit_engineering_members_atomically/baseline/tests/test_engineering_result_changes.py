import copy
import unittest

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.engineering_facts import support_config
from bracing_optimizer.application.engineering_input_editing import EngineeringInputEditing
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_lifecycle import assessment_view, ensure_lifecycle, set_origins, validate_lifecycles
from tests.test_engineering_input_change_impact import project, request


def results(data):
    plans = [support.evaluate_single_support(support_config(data, row['StrutID']),
              [('steel', 4000), ('shim', 300), ('jack', 600), ('steel', 5000)]) for row in data.struts]
    solution = support.GlobalSolution(plans, 321.0, True, min_jack_distance=700)
    solution.search_diagnostics = {'best_score': 321}
    return ProjectResultModel({
        'Z1': {'type': 'support', 'result': solution, 'visible': True, 'support_visibility': {'S1': False}},
        'W1-方案1': {'type': 'waler', 'visible': False, 'result': {
            'waler_id': 'W1', 'manual_modified': True, 'global_selected': True,
            'selected_plan': {'pieces': [('steel', 5000), ('steel', 5000)], 'score': 9, 'valid': True}}},
        'W2-方案1': {'type': 'waler', 'visible': True, 'result': {
            'waler_id': 'W2', 'global_selected': True,
            'selected_plan': {'pieces': [('steel', 5000), ('steel', 5000)], 'score': 8, 'valid': True}}},
    }, '2020-01-02T03:04:05')


class EngineeringResultChangesTests(unittest.TestCase):
    def setUp(self):
        self.data = project()
        self.results = results(self.data)
        self.editor = EngineeringInputEditing()

    def prepare(self, table='struts', **changes):
        return self.editor.prepare(self.data, self.results, request(self.data, table, **changes))

    def test_partial_clears_only_changed_plan_and_keeps_hidden_manual_others(self):
        set_origins(self.results.result_items['Z1'], ['S2'], 'manual', scope='Z1')
        before = copy.deepcopy(self.results.result_items['Z1']['result'].plans[1])
        prepared = self.prepare(ColumnPositions='4000,7000')
        item = prepared.project_results.result_items['Z1']
        self.assertEqual([plan.support_id for plan in item['result'].plans], ['S2', 'S3'])
        self.assertEqual(item['result'].plans[0], before)
        self.assertEqual(item['lifecycle']['support_plan_origins']['S2'], 'manual')
        self.assertEqual(assessment_view(item).missing_ids, ('S1',))
        self.assertFalse(assessment_view(item).engineering_applicable)
        self.assertEqual(prepared.project_results.last_calculated_time, self.results.last_calculated_time)
        self.assertEqual(len(self.results.result_items['Z1']['result'].plans), 3)

    def test_shared_own_fact_edit_never_leaves_an_unsaveable_half_group(self):
        for row in self.data.struts[:2]:
            row['SharedLayoutGroup'] = 'G1'
        self.results = results(self.data)
        for changes in ({'EndY': 11000}, {'BeamPositions': '5000'}, {'TargetJackRegions': [1]}):
            with self.subTest(change=changes):
                prepared = self.prepare(**changes)
                self.assertEqual([p.support_id for p in prepared.project_results.result_items['Z1']['result'].plans], ['S3'])

    def test_waler_partial_retains_other_original_global_selection(self):
        prepared = self.prepare('walers', EndX=11000)
        self.assertNotIn('W1-方案1', prepared.project_results.result_items)
        retained = prepared.project_results.result_items['W2-方案1']
        self.assertTrue(retained['result']['global_selected'])
        self.assertFalse(assessment_view(retained).optimization_applicable)
        self.assertTrue(assessment_view(retained).engineering_applicable)

    def test_strut_rename_preserves_layout_origins_visibility_elevation_and_state(self):
        item = self.results.result_items['Z1']
        set_origins(item, ['S1'], 'manual', scope='Z1')
        self.data.member_elevations['struts']['S1'] = 700
        prepared = self.prepare(StrutID='S1A')
        renamed = prepared.project_results.result_items['Z1']
        self.assertEqual(renamed['result'].plans[0].support_id, 'S1A')
        self.assertEqual(renamed['support_visibility'], {'S1A': False})
        self.assertEqual(renamed['lifecycle']['support_plan_origins']['S1A'], 'manual')
        self.assertTrue(assessment_view(renamed).engineering_applicable)
        self.assertFalse(prepared.has_result_effects)
        self.assertEqual(prepared.plan.project_data.member_elevations['struts'], {'S1A': 700, 'S2': 0, 'S3': 0})

    def test_waler_rename_transfers_results_and_all_endpoint_references(self):
        prepared = self.prepare('walers', WalerID='W1A')
        self.assertIn('W1A-方案1', prepared.project_results.result_items)
        self.assertNotIn('W1-方案1', prepared.project_results.result_items)
        self.assertTrue(prepared.project_results.result_items['W1A-方案1']['result']['manual_modified'])
        self.assertEqual({row['FromWaler'] for row in prepared.plan.project_data.struts}, {'W1A'})
        self.assertFalse(prepared.has_result_effects)

    def test_zoning_move_preserves_layout_and_invalidates_both_complete_zones(self):
        self.data.struts[2]['Zoning'] = 'Z2'
        source = self.results.result_items['Z1']
        destination = copy.deepcopy(source)
        destination['result'].plans = [source['result'].plans.pop()]
        self.results.result_items['Z2'] = destination
        prepared = self.prepare(Zoning='Z2')
        self.assertEqual([p.support_id for p in prepared.project_results.result_items['Z1']['result'].plans], ['S2'])
        target = prepared.project_results.result_items['Z2']
        self.assertEqual({p.support_id for p in target['result'].plans}, {'S1', 'S3'})
        self.assertFalse(target['support_visibility']['S1'])
        self.assertFalse(assessment_view(target).engineering_applicable)
        self.assertFalse(assessment_view(target).optimization_applicable)

    def test_unzoned_retained_container_roundtrips_without_losing_plan(self):
        prepared = self.prepare(Zoning='')
        restored = ProjectResultModel.from_payload(prepared.project_results.persisted_payload)
        matches = [item for item in restored.result_items.values()
                   if item.get('lifecycle', {}).get('scope_kind') == 'retained_unzoned']
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]['result'].plans[0].support_id, 'S1')
        validate_lifecycles(prepared.plan.project_data.to_case_data(), restored.to_payload([]))

    def test_unknown_reference_rejects_entire_rename_but_historical_text_is_kept(self):
        solution = self.results.result_items['Z1']['result']
        solution.search_diagnostics = {'main_issue_message': 'historical S1'}
        prepared = self.prepare(StrutID='S1A')
        self.assertEqual(prepared.project_results.result_items['Z1']['result'].search_diagnostics['main_issue_message'], 'historical S1')
        solution.search_diagnostics['future_reference'] = {'member': 'S1'}
        with self.assertRaisesRegex(ValueError, 'future_reference'):
            self.prepare(StrutID='S1A')
        self.assertEqual(self.data.struts[0]['StrutID'], 'S1')
        self.assertEqual(solution.plans[0].support_id, 'S1')
        solution.search_diagnostics = {'main_issue_message': {'support_id': 'S1'}}
        with self.assertRaisesRegex(ValueError, 'main_issue_message'):
            self.prepare(StrutID='S1A')

    def test_time_is_not_manufactured_by_save_and_metadata_absence_stays_absent(self):
        self.results.last_calculated_time = None
        prepared = self.prepare('walers', Remark='note')
        self.assertIsNone(prepared.project_results.persisted_payload['last_calculated_time'])
        self.assertNotIn('lifecycle', prepared.project_results.result_items['Z1'])
        self.assertFalse(prepared.has_result_effects)

    def test_confirmation_detects_new_manual_layout_but_not_unrelated_visibility(self):
        first = self.prepare(ColumnPositions='4000,7000')
        self.results.result_items['Z1']['support_visibility']['S2'] = False
        self.assertEqual(first.confirmation_token, self.prepare(ColumnPositions='4000,7000').confirmation_token)
        self.results.result_items['Z1']['result'].plans[0].score += 1
        self.assertNotEqual(first.confirmation_token, self.prepare(ColumnPositions='4000,7000').confirmation_token)

    def test_lifecycle_origin_errors_rejected_on_open(self):
        prepared = self.prepare(ColumnPositions='4000,7000')
        payload = prepared.project_results.to_payload([])
        item = next(value for value in payload['best_solution']['result_items'] if value['type'] == 'support')
        item['lifecycle']['support_plan_origins'] = {'S2': 'manual'}
        with self.assertRaises(ValueError):
            validate_lifecycles(prepared.plan.project_data.to_case_data(), payload)

    def test_projected_evidence_and_runtime_unit_ids_transfer_without_reassessment(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
        from bracing_optimizer.application.support_comparison import complete_common_result, support_comparison_view
        item = self.results.result_items['Z1']
        zone = SupportInputBuilder().build_zone(self.data, 'Z1')
        units = SupportPlanEditing._assemble_solution_units(item['result'], zone)
        SupportPlanEditing.recalculate_global_solution(item['result'], unit_candidates=units)
        complete_common_result(item['result'], units)
        item['result']._adjacency_units = units
        before_score = item['result'].total_score
        prepared = self.prepare(StrutID='S1A')
        renamed = prepared.project_results.result_items['Z1']['result']
        self.assertEqual(renamed.total_score, before_score)
        self.assertFalse(support_comparison_view('Z1', renamed).evidence_issues)
        expected_order = [tuple('S1A' if identifier == 'S1' else identifier for identifier in unit.member_ids) for unit in units]
        self.assertEqual([unit.member_ids for unit in renamed._adjacency_units], expected_order)
        raw = renamed.search_diagnostics
        self.assertEqual([tuple(record['member_ids']) for record in raw['support_common_assessment']['unit_records']], expected_order)
        self.assertTrue(all(fact.member_id != 'S1' for unit in renamed._adjacency_units for fact in unit.comparison_facts))

    def test_same_literal_shared_group_id_is_not_a_member_reference(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
        from bracing_optimizer.application.support_comparison import complete_common_result
        for group_id in ('S1', 'S1A'):
            with self.subTest(group=group_id):
                data = project()
                for row in data.struts[:2]:
                    row['SharedLayoutGroup'] = group_id
                model = results(data)
                solution = model.result_items['Z1']['result']
                units = SupportPlanEditing._assemble_solution_units(solution, SupportInputBuilder().build_zone(data, 'Z1'))
                SupportPlanEditing.recalculate_global_solution(solution, unit_candidates=units)
                complete_common_result(solution, units)
                solution._adjacency_units = units
                renamed = self.editor.prepare(data, model, request(data, StrutID='S1A')).project_results.result_items['Z1']['result']
                shared = next(unit for unit in renamed._adjacency_units if len(unit.member_ids) == 2)
                self.assertEqual(shared.unit_id, group_id)
                self.assertEqual(set(shared.member_ids), {'S1A', 'S2'})
                self.assertFalse(any(plan.support_id == 'S1' for plan in renamed.plans))

    def test_partial_and_rename_payload_pass_formal_save_open_validation(self):
        from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer, DxfWorkflowStatus
        for change in ({'ColumnPositions': '4000,7000'}, {'StrutID': 'S1A'}, {'Zoning': ''}):
            with self.subTest(change=change):
                prepared = self.prepare(**change)
                payload = ProjectService().build_project_payload(BuildProjectPayloadRequest(
                    'case', prepared.plan.project_data, prepared.project_results, DxfWorkflowStatus.NONE, None, None))
                ProjectSerializer.validate_for_load(payload)
                restored = ProjectResultModel.from_payload(payload['result'])
                self.assertEqual(restored.to_payload([])['best_solution'], prepared.project_results.to_payload([])['best_solution'])


if __name__ == '__main__':
    unittest.main()
