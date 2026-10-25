import copy
import unittest
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.elevation_rule_evidence import (
    elevation_status, stamp_elevation_evidence, validate_result_evidence, prune_elevation_evidence,
    UNVERIFIED_ELEVATION_LABEL,
)
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus, ProjectSerializer, ProjectPersistenceError
from bracing_optimizer.application.member_result_rename import rename_result_items
from tests.test_engineering_input_change_impact import project


def item():
    plans = [support.SupportPlan(support_id=identifier, pieces=[('steel',5000)], joints=[], gap=0, jack_placements=(),
        score=123, valid=True, pile_centers=[], waler_centers=[], reason='', breakdown={},
        material_spec='', shared_layout_group='') for identifier in ('S1','S2')]
    return {'type':'support', 'result':support.GlobalSolution(plans,246,True), 'visible':True}


class ElevationEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data = project()
        self.item = item()

    def test_legacy_read_validate_save_does_not_upgrade_or_recalculate(self):
        results = ProjectResultModel({'Z1':self.item}, '2026-01-01T00:00:00')
        before = copy.deepcopy(ProjectResultModel.serialize_result_item('Z1', self.item))
        service = ProjectService()
        with patch('bracing_optimizer.algorithms.support.evaluate_single_support', side_effect=AssertionError('no recompute')):
            from bracing_optimizer.application.elevation_validation import require_valid_project
            require_valid_project(self.data)
            payload = service.build_project_payload(BuildProjectPayloadRequest(
                'test',self.data,results,DxfWorkflowStatus.NONE,None,None))
            loaded = service.hydrate_project(payload).project_results
        self.assertEqual(ProjectResultModel.serialize_result_item('Z1', results.result_items['Z1']), before)
        self.assertEqual(loaded.last_calculated_time, results.last_calculated_time)
        self.assertEqual(len(loaded.plan_records), 2)
        self.assertTrue(all(record.calculation['score'] == 123 for record in loaded.plan_records.values()))
        legality = loaded.collect_visible_export_legality()
        self.assertTrue(all(row.validation_state == 'pending' for row in legality))
        self.assertTrue(all(verdict['state'] == 'pending' for verdict in loaded.current_validation['plans'].values()))

    def test_only_actually_adopted_lane_gets_evidence_and_round_trips(self):
        stamp_elevation_evidence(self.data, self.item, ['S1'])
        self.assertEqual(elevation_status(self.item,'S1'), '')
        self.assertEqual(elevation_status(self.item,'S2'), UNVERIFIED_ELEVATION_LABEL)
        self.assertEqual(elevation_status(self.item), UNVERIFIED_ELEVATION_LABEL)
        payload = ProjectResultModel({'Z1':self.item}).to_payload([])
        validate_result_evidence(self.data.to_case_data(),payload)
        loaded = ProjectResultModel.from_payload(payload)
        self.assertEqual(loaded.result_items['Z1']['elevation_rule_evidence'], self.item['elevation_rule_evidence'])

    def test_unknown_version_bad_signature_or_outside_scope_reject_without_downgrading(self):
        stamp_elevation_evidence(self.data,self.item,['S1'])
        payload = ProjectResultModel({'Z1':self.item}).to_payload([])
        for field, value in (('format_version',True),('rule_version',2),('members',[])):
            corrupt=copy.deepcopy(payload)
            corrupt['best_solution']['result_items'][0]['elevation_rule_evidence'][field]=value
            with self.assertRaises(ValueError):
                validate_result_evidence(self.data.to_case_data(),corrupt)
        for field,value in (('member_id','S9'),('input_signature','invalid')):
            corrupt=copy.deepcopy(payload)
            corrupt['best_solution']['result_items'][0]['elevation_rule_evidence']['members'][0][field]=value
            with self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_elevations({'input_data':self.data.to_case_data(),'result':corrupt})
        self.assertEqual(elevation_status(self.item,'S1'),'')

    def test_explicit_rename_transfers_evidence_without_manufacturing_new_proof(self):
        stamp_elevation_evidence(self.data,self.item,['S1'])
        signature=self.item['elevation_rule_evidence']['members'][0]['input_signature']
        renamed=rename_result_items({'Z1':self.item},'struts','S1','S9')['Z1']
        self.assertEqual(renamed['elevation_rule_evidence']['members'][0],
            {'role':'support','member_id':'S9','input_signature':signature})
        self.assertEqual(elevation_status(renamed,'S2'),UNVERIFIED_ELEVATION_LABEL)
        renamed['result'].plans=[plan for plan in renamed['result'].plans if plan.support_id!='S9']
        prune_elevation_evidence(renamed)
        self.assertNotIn('elevation_rule_evidence',renamed)

    def test_failed_gate_does_not_stamp_or_mutate_legacy_results(self):
        self.data.member_elevations['struts'].pop('S3')
        before=copy.deepcopy(ProjectResultModel.serialize_result_item('Z1',self.item))
        with self.assertRaises(ValueError):
            stamp_elevation_evidence(self.data,self.item,['S1'])
        self.assertEqual(ProjectResultModel.serialize_result_item('Z1',self.item),before)
