import copy
import dataclasses
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from bracing_optimizer.application.engineering_input_editing import EngineeringInputEditing
from bracing_optimizer.application.plan_editing import SupportPlanEditing, WalerPlanEditing
from bracing_optimizer.application.result_validation import ValidateProjectResults
from bracing_optimizer.application.result_history import ResultHistory
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_lifecycle import assessment_view, validate_lifecycles
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from tests import test_main_project_editing as main_fixture
from tests.test_engineering_input_change_impact import project, request
from tests.test_engineering_result_changes import results
from tests.test_waler_global_persistence import GlobalResult


class EngineeringResultLifecycleTests(unittest.TestCase):
    def canonical(self, data):
        model = results(data)
        model.enable_history()
        model.refresh_history_projection(data)
        return model

    def support_key(self, model):
        return next(record.batch_id for record in model.plan_records.values() if record.member_kind == "support")

    def app(self, data, model):
        app = main_fixture.MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data, app._project_results = data, model
        app._project_after_commit = Mock()
        app._schedule_result_validation = Mock()
        return app

    def test_partial_manual_edit_uses_target_only_and_preserves_other_origins(self):
        data = project()
        original = self.canonical(data)
        key = self.support_key(original)
        editing = SupportPlanEditing(data, SupportInputBuilder())
        baseline = editing.semantic_baseline(original.result_items[key]['result'], 'S1')
        prepared = EngineeringInputEditing().prepare(data, original, request(data, index=1, ColumnPositions='4000,7000'))
        model = prepared.project_results
        item = model.result_items[key]
        editing = SupportPlanEditing(prepared.plan.project_data, SupportInputBuilder())
        self.assertTrue(editing.semantic_baseline_matches(item['result'], baseline))
        before, selected, batches = model.plan_records, model.selected_plan_ids, model.batches
        with patch.object(editing, 'recalculate_global_solution', side_effect=AssertionError('combination evaluated')):
            staged = editing.stage_edit(item['result'], 'S1', [('steel', 5000), ('shim', 300), ('jack', 600), ('steel', 4000)])
        self.assertFalse(staged.complete_assessment)
        self.assertEqual(staged.updated_support_ids, ('S1',))
        app = self.app(prepared.plan.project_data, model)
        self.assertTrue(app._adopt_support_plan_edit(item, staged, key, 'S1'))
        self.assertEqual(set(model.plan_records), set(before))
        self.assertEqual(model.batches, batches)
        self.assertEqual(model.selected_plan_ids, selected)
        for identifier, record in before.items():
            current = model.plan_records[identifier]
            if record.member == ('support', 'S1'):
                self.assertEqual(current.origin, 'manual')
                self.assertIn('manual_modified_at', current.calculation)
            else:
                self.assertEqual(current, record)
        app._schedule_result_validation.assert_not_called()
        item = model.result_items[key]
        noop = editing.stage_edit(item['result'], 'S1', staged.plan.pieces)
        snapshot = model.to_payload([])
        self.assertFalse(app._adopt_support_plan_edit(item, noop, key, 'S1'))
        self.assertEqual(snapshot, model.to_payload([]))

    def test_new_solver_adoption_preserves_manual_history_and_adds_automatic_batch(self):
        model = results(project())
        model.result_items['Z1']['lifecycle'] = {'support_plan_origins': {'S1': 'manual'}}
        solution = copy.deepcopy(model.result_items['Z1']['result'])
        model.enable_history()
        old = model.plan_records
        model.store_item('Z1', 'support', solution)
        self.assertEqual(len(model.plan_records), len(old) + 3)
        self.assertTrue(all(model.plan_records[key] == record for key, record in old.items()))
        self.assertTrue(all(record.origin == 'automatic' for key, record in model.plan_records.items() if key not in old))

    def test_unzoned_retained_layout_edit_does_not_claim_complete_zone(self):
        data = project()
        prepared = EngineeringInputEditing().prepare(data, self.canonical(data), request(data, Zoning=''))
        model = prepared.project_results
        key = self.support_key(model)
        item = model.result_items[key]
        editing = SupportPlanEditing(prepared.plan.project_data, SupportInputBuilder())
        staged = editing.stage_edit(item['result'], 'S1', [('steel', 5000), ('shim', 300), ('jack', 600), ('steel', 4000)])
        self.assertTrue(staged.changed)
        self.assertFalse(staged.complete_assessment)
        self.assertEqual(staged.neighbor_checks, ())
        self.assertFalse(editing.stage_edit(staged.solution, 'S1', staged.plan.pieces).changed)

    def test_shared_manual_adoption_marks_only_both_updated_members(self):
        data = project()
        for row in data.struts[:2]:
            row['SharedLayoutGroup'] = 'G1'
        model = self.canonical(data)
        key = self.support_key(model)
        before, selected = model.plan_records, model.selected_plan_ids
        editor = SupportPlanEditing(data, SupportInputBuilder())
        staged = editor.stage_edit(model.result_items[key]['result'], 'S1', [('steel', 5000), ('shim', 300), ('jack', 600), ('steel', 4000)])
        self.assertEqual(set(staged.updated_support_ids), {'S1', 'S2'})
        app = self.app(data, model)
        app._adopt_support_plan_edit(model.result_items[key], staged, key, 'S1')
        self.assertEqual(set(model.plan_records), set(before))
        self.assertEqual(model.selected_plan_ids, selected)
        for key, record in model.plan_records.items():
            if record.member_kind == 'support' and record.member_id in ('S1', 'S2'):
                self.assertEqual(record.origin, 'manual')
            else:
                self.assertEqual(record, before[key])

    def test_unselected_waler_manual_overwrite_keeps_selection_batch_and_combination(self):
        data = project()
        model = self.canonical(data)
        ValidateProjectResults().run(data, model)
        key = next(key for key, record in model.plan_records.items() if record.member == ('waler', 'W1'))
        item = model.result_items[key]
        before, batches = model.plan_records, model.batches
        selection, combo, time = model.selected_plan_ids, model.current_validation['combination'], model.last_calculated_time
        staged = WalerPlanEditing(data).stage_edit(item['result'], [4000, 4000])
        self.assertTrue(staged.changed)
        app = self.app(data, model)
        with patch.object(ValidateProjectResults, 'evaluate', side_effect=AssertionError('full validation called')):
            self.assertTrue(app._adopt_waler_plan_edit(item, staged, key, refresh=False))
        self.assertEqual(set(model.plan_records), set(before))
        self.assertEqual(model.batches, batches)
        self.assertEqual(model.selected_plan_ids, selection)
        self.assertEqual(model.current_validation['combination'], combo)
        self.assertEqual(model.last_calculated_time, time)
        self.assertEqual(model.plan_records[key].origin, 'manual')
        self.assertTrue(all(record == model.plan_records[identifier] for identifier, record in before.items() if identifier != key))
        snapshot = model.to_payload([])
        noop = WalerPlanEditing(data).stage_edit(model.result_items[key]['result'], [4000, 4000])
        self.assertFalse(app._adopt_waler_plan_edit(model.result_items[key], noop, key, refresh=False))
        self.assertEqual(snapshot, model.to_payload([]))

    def global_model(self):
        return ProjectResultModel().stage_waler_global_result(GlobalResult()).project_results

    def test_global_provenance_renames_once_per_batch_and_all_history_roundtrips(self):
        data = project()
        model = self.global_model()
        batch = next(iter(model.batches.values()))
        before = batch.provenance['global_selection']
        renamed = EngineeringInputEditing().prepare(data, model, request(data, 'walers', WalerID='W1A'))
        self.assertFalse(renamed.has_result_effects)
        provenance = renamed.project_results.batches[batch.batch_id].provenance['global_selection']
        self.assertEqual(provenance['selection_id'], before['selection_id'])
        self.assertEqual(provenance['participant_ids'], ['W1A', 'W2'])
        self.assertEqual(provenance['input_signature']['waler_facts']['W1A'], before['input_signature']['waler_facts']['W1'])
        changed = EngineeringInputEditing().prepare(renamed.plan.project_data, renamed.project_results,
            request(renamed.plan.project_data, 'walers', EndX=11000))
        self.assertEqual(len(changed.project_results.plan_records), 2)
        self.assertEqual(changed.project_results.batches, renamed.project_results.batches)
        payload = changed.project_results.to_payload([])
        self.assertEqual(ProjectResultModel.from_payload(payload).to_payload([]), payload)

    def test_present_null_origins_or_malformed_global_provenance_rejected(self):
        payload = self.global_model().to_payload([])
        batch_id = next(iter(payload['batches']))
        for mutate in (
            lambda batch: batch['provenance'].__setitem__('global_selection', None),
            lambda batch: batch['provenance']['global_selection'].__setitem__('participant_ids', ['W1', 'W1']),
            lambda batch: batch['provenance']['global_selection']['input_signature']['global_ratio_targets'].__setitem__('short', 'bad'),
            lambda batch: batch['provenance']['global_selection']['input_signature']['waler_facts']['W1'].__setitem__('total_length', True),
        ):
            broken = copy.deepcopy(payload)
            mutate(broken['batches'][batch_id])
            with self.assertRaises(ValueError):
                ResultHistory.from_data(broken)
        broken = copy.deepcopy(payload)
        next(iter(broken['plan_records'].values()))['origin'] = None
        with self.assertRaises(ValueError):
            ResultHistory.from_data(broken)

    def test_current_validation_must_cover_exact_current_records(self):
        payload = self.global_model().to_payload([])
        for wrong in ('extra', 'missing'):
            broken = copy.deepcopy(payload)
            verdicts = broken['current_validation']['plans']
            if wrong == 'extra':
                verdicts['old-member'] = copy.deepcopy(next(iter(verdicts.values())))
            else:
                verdicts.pop(next(iter(verdicts)))
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                ResultHistory.from_data(broken)

    def test_malformed_global_producer_never_becomes_adoptable(self):
        global_result = GlobalResult()
        global_result.diagnostics = dataclasses.replace(global_result.diagnostics, target_ratio={})
        with self.assertRaises(ValueError):
            ProjectResultModel().stage_waler_global_result(global_result)


if __name__ == '__main__':
    unittest.main()
