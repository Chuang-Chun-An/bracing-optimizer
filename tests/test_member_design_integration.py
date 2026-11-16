"""Four-role zones and one independent Beam through edit and persistence."""

from dataclasses import replace
import unittest
from unittest.mock import patch

from bracing_optimizer.application.auxiliary_design_members import AuxiliaryDesignMember
from bracing_optimizer.application.beam_design_relations import beam_design_relations
from bracing_optimizer.application.engineering_constraints import AuxiliarySourceFact
from bracing_optimizer.application.member_design_projection import apply_design_projection
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import BuildProjectPayloadRequest, ProjectService
from bracing_optimizer.application.support_design_editing import (
    SupportDesignEditing, SupportDesignEditRequest, support_design_baseline,
)
from bracing_optimizer.domain.member_design import (
    MemberAssignment, MemberForm, ZoneForms, resolve_member_design, MATERIAL_USAGE_BY_ROLE,
)
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus, ProjectSerializer
from tests.test_beam_design_relations import cross_zone_project


class MemberDesignIntegrationTests(unittest.TestCase):
    def test_four_zone_roles_shared_forms_and_cross_zone_beam_remain_one_truth_after_roundtrip(self):
        data = cross_zone_project()
        corner = AuxiliarySourceFact('corner_brace:C', 'corner_brace', 0, ((0., 0.), (1000., 1000.)),
                                     kind='corner', member_id='stable-corner')
        data.engineering_constraint_sources = replace(data.engineering_constraint_sources,
            sources=(*data.engineering_constraint_sources.sources, corner))
        data.auxiliary_design_members = replace(data.auxiliary_design_members,
            members=(*data.auxiliary_design_members.members,
                     AuxiliaryDesignMember('stable-corner', 'corner_brace', 'CB1', corner.key)))
        forms = tuple(MemberForm('F-' + role, role, 'Spec-' + role) for role in MATERIAL_USAGE_BY_ROLE)
        data.material_specs.extend({'Usage': MATERIAL_USAGE_BY_ROLE[form.role], 'Spec': form.material_spec}
                                   for form in forms)
        slots = ZoneForms(**{role: 'F-' + role for role in ('waler', 'strut', 'brace', 'corner_brace')})
        settings = replace(data.support_design_settings, forms=forms,
            zones=tuple(replace(zone, form_ids=slots) for zone in data.support_design_settings.zones),
            assignments=(*data.support_design_settings.assignments,
                         MemberAssignment('corner_brace', 'stable-corner', 'A')),
            beam_settings=(replace(data.support_design_settings.beam_settings[0], form_id='F-beam'),))
        apply_design_projection(data, settings)
        data.validate_support_design_settings()
        identities = {'waler': 'W1', 'strut': 'S1', 'brace': 'BR1',
                      'corner_brace': 'stable-corner', 'beam': 'stable-beam'}
        for role, identifier in identities.items():
            resolved = resolve_member_design(settings, role, identifier)
            self.assertEqual((resolved.material_spec, resolved.elevation_mm), ('Spec-' + role, 0))
        beam, = beam_design_relations(data)
        self.assertEqual({relation.zone_name for relation in beam.relations}, {'A', 'B'})
        self.assertTrue(all(relation.active for relation in beam.relations))
        results = ProjectResultModel()
        changed = replace(settings, zones=(replace(settings.zones[0], elevation_mm=-3500), settings.zones[1]))
        with patch('dxf_import.importer.DXFImporter.convert', side_effect=AssertionError('Main re-recognized DXF')):
            prepared = SupportDesignEditing().prepare(data, results,
                SupportDesignEditRequest(support_design_baseline(data, results), changed))
            staged = prepared.project_data
            self.assertEqual([row['BeamPositions'] for row in staged.struts], ['', '1000'])
            self.assertEqual(resolve_member_design(changed, 'beam', 'stable-beam').elevation_mm, 0)
            self.assertEqual({source.member_id: source.elevation_mm for source in staged.engineering_constraint_sources.sources},
                             {'stable-beam': 0, 'stable-corner': -3500})
            service = ProjectService()
            payload = service.build_project_payload(BuildProjectPayloadRequest(
                'matrix', staged, prepared.project_results, DxfWorkflowStatus.NONE, None, None))
            ProjectSerializer.validate(payload)
            restored = service.hydrate_project(payload).project_data
        self.assertEqual(restored.support_design_settings, changed)
        self.assertEqual(restored.auxiliary_design_members, data.auxiliary_design_members)
        self.assertEqual(len(restored.auxiliary_design_members.members), 2)
        self.assertEqual(restored.member_elevations, staged.member_elevations)
        self.assertEqual(restored.engineering_constraint_sources, staged.engineering_constraint_sources)
        self.assertEqual(data.support_design_settings, settings)
        self.assertEqual([row['BeamPositions'] for row in data.struts], ['1000', '1000'])


if __name__ == '__main__':
    unittest.main()
