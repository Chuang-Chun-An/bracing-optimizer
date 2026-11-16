import copy
from dataclasses import replace
import unittest

from bracing_optimizer.application.auxiliary_design_members import AuxiliaryDesignMember, AuxiliaryDesignMembers
from bracing_optimizer.application.beam_design_relations import beam_design_relations
from bracing_optimizer.application.engineering_constraint_projection import rebuild_traced_constraints
from bracing_optimizer.application.engineering_constraints import (
    AuxiliarySourceFact, ConstraintContribution, ConstraintFieldFact, EngineeringConstraintSources,
    mark_constraint_fields_manual,
)
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MemberAssignment, MemberDesignSettings, MemberDesignZone,
)


def cross_zone_project():
    beam = AuxiliarySourceFact('beam:B', 'beam', 0, ((1000., -1000.), (1000., 2000.)), member_id='stable-beam')
    fields = tuple(ConstraintFieldFact('strut', identifier, 'BeamPositions', '1000', (
        ConstraintContribution('dxf', beam.key, status='active', values=(1000.,)),)) for identifier in ('S1', 'S2'))
    settings = MemberDesignSettings(zones=(MemberDesignZone('A', 'A', 0), MemberDesignZone('B', 'B', 0)),
        assignments=(MemberAssignment('strut', 'S1', 'A'), MemberAssignment('strut', 'S2', 'B'),
                     MemberAssignment('brace', 'BR1', 'B'), MemberAssignment('waler', 'W1', 'B'), MemberAssignment('waler', 'W2', 'B')),
        beam_settings=(BeamDesignSetting('stable-beam', elevation_mm=0),))
    return ProjectDataModel(
        walers=[{'WalerID': identifier, 'StartX': x, 'EndX': x, 'StartY': -1000, 'EndY': 2000}
                for identifier, x in (('W1', 0), ('W2', 5000))],
        struts=[{'StrutID': identifier, 'Zoning': zone, 'StartX': 0, 'StartY': y, 'EndX': 5000,
                 'EndY': y, 'BeamPositions': '1000'} for identifier, zone, y in (('S1', 'A', 0), ('S2', 'B', 1000))],
        braces=[{'BraceID': 'BR1', 'StartX': 0, 'StartY': 0, 'EndX': 5000, 'EndY': 0,
                 'FromWaler': 'W1', 'ToWaler': 'W2'}],
        engineering_constraint_sources=EngineeringConstraintSources((beam,), fields, format_version=2).to_data(),
        support_design_settings=settings,
        auxiliary_design_members=AuxiliaryDesignMembers((AuxiliaryDesignMember('stable-beam', 'beam', 'BM1', beam.key),)),
        member_elevations={'format_version': 1, 'walers': {'W1': 0, 'W2': 0},
                           'struts': {'S1': 0, 'S2': 0}, 'braces': {'BR1': 0}},
    )


class BeamDesignRelationTests(unittest.TestCase):
    def test_one_continuous_beam_serves_perpendicular_struts_in_separate_zones(self):
        model = cross_zone_project()
        for identifier, y in (('W3', 1000), ('W4', 6000)):
            model.walers.append(dict(model.walers[0], WalerID=identifier,
                StartX=3000, EndX=5000, StartY=y, EndY=y))
        model.struts[1].update(StartX=4000, EndX=4000, StartY=1000, EndY=6000,
                               FromWaler='W3', ToWaler='W4')
        model.engineering_constraint_sources = replace(model.engineering_constraint_sources,
            sources=(replace(model.engineering_constraint_sources.sources[0],
                geometry=((1000., -1000.), (1000., 2000.), (6000., 2000.))),))
        settings = replace(model.support_design_settings, assignments=(
            *model.support_design_settings.assignments,
            MemberAssignment('waler', 'W3', 'B'), MemberAssignment('waler', 'W4', 'B')))
        from bracing_optimizer.application.member_design_projection import apply_design_projection
        apply_design_projection(model, settings)
        model.validate_support_design_settings()
        summary, = beam_design_relations(model)
        contacts = {(relation.member_id, relation.zone_name) for relation in summary.relations
                    if relation.role == 'strut' and relation.active}
        self.assertEqual(contacts, {('S1', 'A'), ('S2', 'B')})
        self.assertEqual([row['BeamPositions'] for row in model.struts], ['1000', '1000'])
        self.assertEqual(len(model.auxiliary_design_members.members), 1)

    def test_one_beam_serves_two_zones_and_brace_without_copy_or_mutation(self):
        model = cross_zone_project()
        before = copy.deepcopy(model.__dict__)
        relations = beam_design_relations(model)
        self.assertEqual(len(relations), 1)
        self.assertEqual({(r.role, r.member_id, r.zone_name) for r in relations[0].relations},
                         {('strut', 'S1', 'A'), ('strut', 'S2', 'B'), ('brace', 'BR1', 'B')})
        self.assertTrue(all(r.active for r in relations[0].relations))
        self.assertEqual(model.__dict__, before)

    def test_current_zone_elevation_withdraws_only_that_zone_and_reports_both_values(self):
        model = cross_zone_project()
        model.support_design_settings = replace(model.support_design_settings,
            zones=(replace(model.support_design_settings.zones[0], elevation_mm=-200), model.support_design_settings.zones[1]))
        rebuild_traced_constraints(model)
        self.assertEqual([row['BeamPositions'] for row in model.struts], ['', '1000'])
        summary, = beam_design_relations(model)
        first = next(r for r in summary.relations if r.member_id == 'S1')
        self.assertFalse(first.active)
        self.assertEqual((first.zone_name, first.beam_elevation_mm, first.member_elevation_mm), ('A', 0, -200))
        self.assertTrue(first.reason)
        self.assertEqual(len(model.auxiliary_design_members.members), 1)

    def test_beam_elevation_and_unset_use_resolver_and_preserve_manual_scalar(self):
        model = cross_zone_project()
        model.struts[0]['BeamPositions'] = '400'
        mark_constraint_fields_manual(model, 'S1', {'BeamPositions': '400'})
        model.support_design_settings = replace(model.support_design_settings,
            beam_settings=(BeamDesignSetting('stable-beam', elevation_mm=None),))
        rebuild_traced_constraints(model)
        self.assertEqual([row['BeamPositions'] for row in model.struts], ['400', ''])
        self.assertIsNone(model.engineering_constraint_sources.sources[0].elevation_mm)
        self.assertEqual(model.engineering_constraint_sources.fields[0].contributions[0].kind, 'manual')
        summary, = beam_design_relations(model)
        self.assertTrue(all(not relation.active for relation in summary.relations))

    def test_brace_only_contact_creates_no_strut_station_or_mutable_service_zone_list(self):
        model = cross_zone_project()
        model.struts = []
        model.engineering_constraint_sources = replace(model.engineering_constraint_sources, fields=())
        model.support_design_settings = replace(model.support_design_settings,
            assignments=tuple(a for a in model.support_design_settings.assignments if a.role != 'strut'))
        before = model.to_case_data()
        summary, = beam_design_relations(model)
        relation, = summary.relations
        self.assertEqual(relation.role, 'brace')
        self.assertTrue(relation.active)
        self.assertEqual(model.to_case_data(), before)
        self.assertEqual(model.engineering_constraint_sources.fields, ())
