import copy
from dataclasses import replace
import unittest

from bracing_optimizer.application.engineering_constraints import (
    AuxiliarySourceFact, ConstraintContribution, ConstraintFieldFact, EngineeringConstraintSources,
    validate_constraint_sources, materialized_constraint,
)
from bracing_optimizer.application.project_data import ProjectDataModel


def source(key='beam:A'):
    return AuxiliarySourceFact(key, 'beam', 0, ((0., -1000.), (0., 1000.)))


def automatic(key, value):
    return ConstraintContribution('dxf', key, status='active', values=(value,))


class EngineeringConstraintSourceTests(unittest.TestCase):
    def test_legacy_scalar_values_need_no_metadata_or_auxiliary_elevation(self):
        model = ProjectDataModel(struts=[{'StrutID': 'S1', 'BeamPositions': '0,1200',
                                          'FromBraceToWalerEndLen': 800}])
        before = copy.deepcopy(model.to_case_data())
        self.assertIsNone(model.engineering_constraint_sources)
        model.validate_engineering_constraint_sources()
        self.assertEqual(model.to_case_data(), before)

    def test_station_zero_and_multiple_sources_survive_round_trip_and_independent_removal(self):
        field = ConstraintFieldFact('strut', 'S1', 'BeamPositions', '0',
            (automatic('beam:A', 0.), automatic('beam:B', 0.),
             ConstraintContribution('manual', manual_value='0', status='active')))
        state = EngineeringConstraintSources((source('beam:A'), source('beam:B')), (field,))
        model = ProjectDataModel(struts=[{'StrutID': 'S1', 'BeamPositions': '0'}],
                                 engineering_constraint_sources=state.to_data())
        self.assertEqual(model.engineering_constraint_sources, state)
        model.validate_engineering_constraint_sources()
        self.assertEqual(materialized_constraint(replace(field, contributions=field.contributions[1:]), state.geometry_policy), '0')
        self.assertEqual(materialized_constraint(replace(field, contributions=field.contributions[2:]), state.geometry_policy), '0')

    def test_manual_raw_scalar_keeps_existing_validation_semantics(self):
        field = ConstraintFieldFact('strut', 'S1', 'BeamPositions', 'invalid draft',
                                   (ConstraintContribution('manual', manual_value='invalid draft', status='active'),))
        state = EngineeringConstraintSources(fields=(field,))
        model = ProjectDataModel(struts=[{'StrutID': 'S1', 'BeamPositions': 'invalid draft'}],
                                 engineering_constraint_sources=state.to_data())
        model.validate_engineering_constraint_sources()
        self.assertEqual(model.struts[0]['BeamPositions'], 'invalid draft')

    def test_malformed_metadata_is_rejected_without_changing_rows(self):
        field = ConstraintFieldFact('strut', 'S1', 'BeamPositions', '1000', (automatic('beam:A', 1000.),))
        original = EngineeringConstraintSources((source(),), (field,)).to_data()
        rows = {'struts': [{'StrutID': 'S1', 'BeamPositions': '1000'}], 'walers': []}
        for mutation in ('version', 'unknown', 'host', 'source', 'summary', 'contribution_summary', 'height', 'duplicate'):
            data = copy.deepcopy(original)
            with self.subTest(mutation=mutation):
                if mutation == 'version':
                    data['format_version'] = True
                elif mutation == 'unknown':
                    data['fields'][0]['unknown'] = 'keep?'
                elif mutation == 'host':
                    data['fields'][0]['host_id'] = 'MISSING'
                elif mutation == 'source':
                    data['fields'][0]['contributions'][0]['source_key'] = 'beam:MISSING'
                elif mutation == 'summary':
                    data['fields'][0]['materialized'] = '1001'
                elif mutation == 'contribution_summary':
                    data['fields'][0]['contributions'][0]['values'] = [999]
                elif mutation == 'height':
                    data['sources'][0]['elevation_mm'] = 0.0
                else:
                    data['fields'].append(copy.deepcopy(data['fields'][0]))
                with self.assertRaises(ValueError):
                    validate_constraint_sources(data, rows)
        self.assertEqual(rows['struts'][0]['BeamPositions'], '1000')

    def test_same_corner_source_cannot_claim_two_effective_scalar_outputs(self):
        corner = AuxiliarySourceFact('corner_brace:C', 'corner_brace', 0, ((0., 1000.), (1000., 0.)), kind='corner')
        value = ConstraintContribution('dxf', corner.key, status='active', values=(1000.,), score_mm=0.)
        fields = tuple(ConstraintFieldFact('strut', 'S1', field, 1000, (value,))
                       for field in ('FromBraceToWalerStartLen', 'FromBraceToWalerEndLen'))
        rows = {'struts': [{'StrutID': 'S1', **{field.field: 1000 for field in fields}}]}
        with self.assertRaisesRegex(ValueError, '同一角撐'):
            validate_constraint_sources(EngineeringConstraintSources((corner,), fields).to_data(), rows)
