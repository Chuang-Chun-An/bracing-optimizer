import copy
import dataclasses
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from bracing_optimizer.application.engineering_input_editing import EngineeringInputEditing
from bracing_optimizer.application.plan_editing import SupportPlanEditing
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_lifecycle import assessment_view, validate_lifecycles
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from tests import test_main_project_editing as main_fixture
from tests.test_engineering_input_change_impact import project, request
from tests.test_engineering_result_changes import results
from tests.test_waler_global_persistence import GlobalResult


class EngineeringResultLifecycleTests(unittest.TestCase):
    def test_partial_manual_edit_uses_target_only_and_preserves_other_origins(self):
        data = project()
        original = results(data)
        editing = SupportPlanEditing(data, SupportInputBuilder())
        baseline = editing.semantic_baseline(original.result_items['Z1']['result'], 'S1')
        prepared = EngineeringInputEditing().prepare(data, original, request(data, index=1, ColumnPositions='4000,7000'))
        item = prepared.project_results.result_items['Z1']
        editing = SupportPlanEditing(prepared.plan.project_data, SupportInputBuilder())
        self.assertTrue(editing.semantic_baseline_matches(item['result'], baseline))
        before = copy.deepcopy(item['result'])
        with patch.object(editing, '_assemble_solution_units', side_effect=AssertionError('partial zone assembled')):
            staged = editing.stage_edit(item['result'], 'S1', [('steel', 5000), ('shim', 300), ('jack', 600), ('steel', 4000)])
        self.assertTrue(staged.changed)
        self.assertFalse(staged.complete_assessment)
        self.assertEqual(staged.updated_support_ids, ('S1',))
        self.assertEqual(staged.solution.total_score, before.total_score)
        self.assertEqual(item['result'], before)
        app = main_fixture.MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data = prepared.plan.project_data
        app._project_results = prepared.project_results
        app._project_after_commit = Mock()
        self.assertTrue(app._adopt_support_plan_edit(item, staged, 'Z1', 'S1'))
        current = app.result_items['Z1']
        self.assertEqual(dict(assessment_view(current).origins), {'S1': 'manual', 'S3': 'unknown'})
        self.assertFalse(assessment_view(current).engineering_applicable)
        self.assertFalse(assessment_view(current).optimization_applicable)
        # A no-op adoption cannot manufacture another manual event or timestamp.
        noop = editing.stage_edit(current['result'], 'S1', staged.plan.pieces)
        snapshot = copy.deepcopy(app._project_results.to_payload([]))
        self.assertFalse(app._adopt_support_plan_edit(current, noop, 'Z1', 'S1'))
        self.assertEqual(snapshot, app._project_results.to_payload([]))

    def test_new_solver_adoption_replaces_manual_origins_with_automatic(self):
        model = results(project())
        model.result_items['Z1']['lifecycle'] = {'support_plan_origins': {'S1': 'manual'}}
        model.store_item('Z1', 'support', copy.deepcopy(model.result_items['Z1']['result']))
        self.assertEqual(dict(assessment_view(model.result_items['Z1']).origins),
                         {'S1': 'automatic', 'S2': 'automatic', 'S3': 'automatic'})

    def test_unzoned_retained_layout_edit_does_not_claim_complete_zone(self):
        data = project()
        prepared = EngineeringInputEditing().prepare(data, results(data), request(data, Zoning=''))
        item = next(item for item in prepared.project_results.result_items.values()
                    if item.get('lifecycle', {}).get('scope_kind') == 'retained_unzoned')
        editing = SupportPlanEditing(prepared.plan.project_data, SupportInputBuilder())
        staged = editing.stage_edit(item['result'], 'S1',
                                    [('steel', 5000), ('shim', 300), ('jack', 600), ('steel', 4000)])
        self.assertTrue(staged.changed)
        self.assertFalse(staged.complete_assessment)
        self.assertFalse(editing.stage_edit(staged.solution, 'S1', staged.plan.pieces).changed)

    def test_shared_manual_adoption_marks_only_both_updated_members(self):
        data = project()
        for row in data.struts[:2]:
            row['SharedLayoutGroup'] = 'G1'
        model = results(data)
        editing = SupportPlanEditing(data, SupportInputBuilder())
        staged = editing.stage_edit(model.result_items['Z1']['result'], 'S1',
                                    [('steel', 5000), ('shim', 300), ('jack', 600), ('steel', 4000)])
        self.assertEqual(set(staged.updated_support_ids), {'S1', 'S2'})
        app = main_fixture.MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data, app._project_results = data, model
        app._project_after_commit = Mock()
        app._adopt_support_plan_edit(model.result_items['Z1'], staged, 'Z1', 'S1')
        self.assertEqual(dict(assessment_view(app.result_items['Z1']).origins),
                         {'S1': 'manual', 'S2': 'manual', 'S3': 'unknown'})

    def test_manual_retained_global_edit_never_restores_global_optimization(self):
        data = project()
        model = self.global_model()
        partial = EngineeringInputEditing().prepare(data, model, request(data, 'walers', EndX=11000))
        app = main_fixture.MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data, app._project_results = partial.plan.project_data, partial.project_results
        key, item = next(iter(app.result_items.items()))
        changed = copy.deepcopy(item['result'])
        changed['selected_plan']['segments'] = [5000, 9000]
        changed['manual_modified'] = True
        self.assertTrue(app._adopt_waler_plan_edit(item, SimpleNamespace(changed=True, result=changed), key, refresh=False))
        self.assertFalse(assessment_view(app.result_items[key]).optimization_applicable)
        snapshot = copy.deepcopy(app._project_results.to_payload([]))
        self.assertFalse(app._adopt_waler_plan_edit(app.result_items[key], SimpleNamespace(changed=False), key, refresh=False))
        self.assertEqual(snapshot, app._project_results.to_payload([]))

    def global_model(self):
        model = ProjectResultModel()
        model.result_items = model.stage_waler_global_result(GlobalResult()).result_items
        return model

    def test_global_provenance_all_copies_rename_then_partial_retention_and_roundtrip(self):
        data = project()
        model = self.global_model()
        before = copy.deepcopy(next(iter(model.result_items.values()))['lifecycle']['global_selection_provenance'])
        renamed = EngineeringInputEditing().prepare(data, model, request(data, 'walers', WalerID='W1A'))
        self.assertFalse(renamed.has_result_effects)
        for item in renamed.project_results.result_items.values():
            provenance = item['lifecycle']['global_selection_provenance']
            self.assertEqual(provenance['selection_id'], before['selection_id'])
            self.assertEqual(provenance['participant_ids'], ['W1A', 'W2'])
            self.assertEqual(provenance['input_signature']['waler_facts']['W1A'], before['input_signature']['waler_facts']['W1'])
        changed = EngineeringInputEditing().prepare(renamed.plan.project_data, renamed.project_results,
                                                    request(renamed.plan.project_data, 'walers', EndX=11000))
        self.assertEqual(len(changed.project_results.result_items), 1)
        retained = next(iter(changed.project_results.result_items.values()))
        self.assertTrue(retained['result']['global_selected'])
        self.assertTrue(assessment_view(retained).engineering_applicable)
        self.assertFalse(assessment_view(retained).optimization_applicable)
        payload = changed.project_results.to_payload([])
        validate_lifecycles(changed.plan.project_data.to_case_data(), payload)
        self.assertEqual(ProjectResultModel.from_payload(payload).to_payload([]), payload)

    def test_present_null_origins_or_provenance_and_malformed_copies_rejected(self):
        data = project()
        model = self.global_model()
        payload = model.to_payload([])
        for mutate in (
            lambda item: item['lifecycle'].__setitem__('global_selection_provenance', None),
            lambda item: item['lifecycle']['global_selection_provenance'].__setitem__('participant_ids', ['W1', 'W1']),
            lambda item: item['lifecycle']['global_selection_provenance']['input_signature']['global_ratio_targets'].__setitem__('short', 'bad'),
            lambda item: item['lifecycle']['global_selection_provenance']['input_signature']['waler_facts']['W1'].__setitem__('total_length', True),
        ):
            broken = copy.deepcopy(payload)
            mutate(broken['best_solution']['result_items'][0])
            with self.assertRaises(ValueError):
                validate_lifecycles(data.to_case_data(), broken)
        partial = EngineeringInputEditing().prepare(data, results(data), request(data, ColumnPositions='4000,7000'))
        payload = partial.project_results.to_payload([])
        next(item for item in payload['best_solution']['result_items'] if item['type'] == 'support')['lifecycle']['support_plan_origins'] = None
        with self.assertRaises(ValueError):
            validate_lifecycles(partial.plan.project_data.to_case_data(), payload)

    def test_preserved_assessment_requires_current_evaluated_coverage(self):
        data = project()
        payload = self.global_model().to_payload([])
        item = payload['best_solution']['result_items'][0]
        item['lifecycle']['evaluated_member_ids'] = ['old-member']
        with self.assertRaises(ValueError):
            validate_lifecycles(data.to_case_data(), payload)
        partial = EngineeringInputEditing().prepare(data, results(data), request(data, ColumnPositions='4000,7000'))
        payload = partial.project_results.to_payload([])
        item = next(item for item in payload['best_solution']['result_items'] if item['type'] == 'support')
        item['lifecycle']['optimization_assessment'] = 'preserved'
        with self.assertRaises(ValueError):
            validate_lifecycles(partial.plan.project_data.to_case_data(), payload)

    def test_malformed_global_producer_never_becomes_adoptable(self):
        global_result = GlobalResult()
        global_result.diagnostics = dataclasses.replace(global_result.diagnostics, target_ratio={})
        with self.assertRaises(ValueError):
            ProjectResultModel().stage_waler_global_result(global_result)


if __name__ == '__main__':
    unittest.main()
