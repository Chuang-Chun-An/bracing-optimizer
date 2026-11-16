import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bracing_optimizer.application.auxiliary_design_members import AuxiliaryDesignMember, AuxiliaryDesignMembers
from bracing_optimizer.application.engineering_constraints import AuxiliarySourceFact, EngineeringConstraintSources
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import ApplyDxfReviewRequest, BuildProjectPayloadRequest, ProjectService
from bracing_optimizer.domain.member_design import MemberDesignSettings, MemberDesignZone, MemberForm
from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager, DxfWorkflowStatus, ProjectPersistenceError, ProjectSerializer
from tests import test_dxf_member_design as review_fixtures


class MemberDesignRoundtripTests(unittest.TestCase):
    def setUp(self):
        self.fixture = review_fixtures.DxfMemberDesignTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.commit(self.fixture.settings())
        self.service = ProjectService()

    def apply(self, current=None, mode='replace'):
        return self.service.stage_dxf_review_apply(ApplyDxfReviewRequest(
            current_project_data=current or ProjectDataModel(support_design_settings=MemberDesignSettings()),
            current_workflow_status=DxfWorkflowStatus.REVIEW, import_mode=mode,
            review_result=self.fixture.session.result, review_state=self.fixture.session.serialize_review_state()))

    def payload(self, data, state=None, status=DxfWorkflowStatus.NONE):
        return self.service.build_project_payload(BuildProjectPayloadRequest('new', data, ProjectResultModel(), status, state, None))

    def test_five_role_handoff_and_no_result_sources_survive_schema6_roundtrip(self):
        applied = self.apply()
        data = applied.project_data
        self.assertEqual(applied.workflow_status, DxfWorkflowStatus.COMPLETED)
        self.assertEqual(len(data.auxiliary_design_members.members), 1)
        identifier = data.auxiliary_design_members.members[0].id
        self.assertEqual(data.support_design_settings.beam_settings[0].member_id, identifier)
        self.assertEqual(data.engineering_constraint_sources.sources[0].member_id, identifier)
        self.assertEqual(applied.dxf_import_state['converted']['beams'][0]['project_id'], identifier)
        payload = self.payload(data, applied.dxf_import_state, DxfWorkflowStatus.COMPLETED)
        with patch('bracing_optimizer.application.engineering_constraint_projection.rebuild_traced_constraints',
                   side_effect=AssertionError('load/save reprojected')):
            ProjectSerializer.validate(payload)
            restored = self.service.hydrate_project(payload).project_data
        self.assertEqual(restored.support_design_settings, data.support_design_settings)
        self.assertEqual(restored.auxiliary_design_members, data.auxiliary_design_members)
        self.assertEqual(restored.engineering_constraint_sources, data.engineering_constraint_sources)

    def test_append_maps_internal_zone_auxiliary_and_geometry_ids_once(self):
        source = AuxiliarySourceFact('beam:prior', 'beam', None, ((0., 0.), (1000., 0.)), member_id='AUX0001')
        current = ProjectDataModel(walers=[{'WalerID': 'W1'}], struts=[{'StrutID': 'S1'}],
            support_design_settings=MemberDesignSettings(zones=(MemberDesignZone('A', 'old'),)),
            auxiliary_design_members=AuxiliaryDesignMembers((AuxiliaryDesignMember('AUX0001', 'beam', 'old', source.key),)),
            engineering_constraint_sources=EngineeringConstraintSources((source,), format_version=2).to_data())
        before = copy.deepcopy(current.__dict__)
        applied = self.apply(current, mode='append')
        settings = applied.project_data.support_design_settings
        self.assertEqual({a.member_id for a in settings.assignments if a.role == 'waler'}, {'W2', 'W3'})
        self.assertEqual({a.member_id for a in settings.assignments if a.role == 'strut'}, {'S2'})
        self.assertEqual(settings.zones[0].id, 'A')
        self.assertNotEqual(settings.zones[1].id, 'A')
        self.assertEqual(settings.beam_settings[0].member_id, 'AUX0002')
        self.assertEqual(current.__dict__, before)

    def test_all_form_ids_are_global_collisions_and_zone_names_casefold_collide(self):
        from bracing_optimizer.domain.member_design import ZoneForms
        settings = replace(self.fixture.settings(), forms=(MemberForm('same', 'strut'),),
                           zones=(MemberDesignZone('A', 'A', -3500, ZoneForms(strut='same')),))
        self.fixture.commit(settings)
        for current_settings, message in (
            (MemberDesignSettings(forms=(MemberForm('same', 'beam'),)), '型式識別碼衝突'),
            (MemberDesignSettings(zones=(MemberDesignZone('other', ' a '),)), '分區名稱衝突'),
        ):
            current = ProjectDataModel(support_design_settings=current_settings)
            before = copy.deepcopy(current.__dict__)
            with self.assertRaisesRegex(ValueError, message):
                self.apply(current, 'append')
            self.assertEqual(current.__dict__, before)

    def test_projection_corruption_versions_and_auxiliary_references_reject_before_save(self):
        payload = self.payload(self.apply().project_data)
        for corruption in ('material', 'height', 'auxiliary', 'source_height', 'version', 'null', 'role'):
            bad = copy.deepcopy(payload)
            if corruption == 'material':
                bad['input_data']['walers'][0]['material_spec'] = 'other'
            elif corruption == 'height':
                bad['member_elevations']['struts']['S1'] = 0
            elif corruption == 'auxiliary':
                bad['auxiliary_design_members']['members'][0]['source_key'] = 'beam:missing'
            elif corruption == 'source_height':
                bad['engineering_constraint_sources']['sources'][0]['elevation_mm'] = 0
            elif corruption == 'version':
                bad['schema_version'] = 5
            elif corruption == 'null':
                bad['auxiliary_design_members'] = None
            else:
                bad['support_design_settings']['assignments'][0]['role'] = 'beam'
            with self.subTest(corruption=corruption), self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_elevations(bad)

    def test_atomic_save_preserves_existing_file_when_projection_validation_fails(self):
        payload = self.payload(self.apply().project_data)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'project.json'
            manager = DxfAssetManager()
            manager.save_project(target, payload, active_source=None, existing_asset=None)
            before = target.read_bytes()
            corrupt = copy.deepcopy(payload)
            corrupt['member_elevations']['walers']['W1'] = True
            with self.assertRaises(ProjectPersistenceError):
                manager.save_project(target, corrupt, active_source=None, existing_asset=None)
            self.assertEqual(target.read_bytes(), before)
            restored = self.service.hydrate_project(json.loads(target.read_text(encoding='utf-8'))).project_data
            self.assertEqual(restored.auxiliary_design_members.to_data(), payload['auxiliary_design_members'])

    def test_all_five_roles_use_the_same_mapping_and_auxiliary_copies_are_not_created(self):
        from bracing_optimizer.application.support_design_import import stage_member_design_import
        from bracing_optimizer.domain.member_design import MemberAssignment, BeamDesignSetting
        roles = ('waler', 'strut', 'brace', 'corner_brace', 'beam')
        incoming = MemberDesignSettings(zones=(MemberDesignZone('A', 'A', 0),),
            assignments=tuple(MemberAssignment(role, role + ':handle', 'A') for role in roles[:-1]),
            beam_settings=(BeamDesignSetting('beam:handle', elevation_mm=0),))
        sources = {role: {role + ':handle': 'display-' + role} for role in roles}
        mapping = {role: {'display-' + role: role + '-project-id'} for role in roles[:3]}
        settings, members, source_ids, formal = stage_member_design_import(MemberDesignSettings(), incoming,
            sources, mapping, AuxiliaryDesignMembers(), append=False)
        self.assertEqual({a.member_id for a in settings.assignments if a.role != 'corner_brace'},
                         {'waler-project-id', 'strut-project-id', 'brace-project-id'})
        self.assertEqual(len(members.members), 2)
        self.assertEqual({m.source_key for m in members.members}, {'beam:handle', 'corner_brace:handle'})
        corner, = [a for a in settings.assignments if a.role == 'corner_brace']
        self.assertEqual(corner.member_id, source_ids['corner_brace:handle'])
        self.assertEqual(settings.beam_settings[0].member_id, source_ids['beam:handle'])

    def test_unset_unreferenced_auxiliary_and_paused_independent_settings_survive(self):
        from bracing_optimizer.domain.member_design import BeamDesignSetting
        source = AuxiliarySourceFact('beam:inactive', 'beam', None, ((0., 0.), (1000., 0.)), member_id='stable')
        data = ProjectDataModel(support_design_settings=MemberDesignSettings(
            forms=(MemberForm('unused', 'corner_brace'),), zones=(MemberDesignZone('empty', 'empty'),),
            beam_settings=(BeamDesignSetting('stable'),)),
            engineering_constraint_sources=EngineeringConstraintSources((source,), format_version=2).to_data(),
            auxiliary_design_members=AuxiliaryDesignMembers((AuxiliaryDesignMember('stable', 'beam', 'BM1', source.key),)))
        payload = self.payload(data)
        self.assertEqual(self.service.hydrate_project(payload).project_data.support_design_settings, data.support_design_settings)
        paused = self.payload(ProjectDataModel(support_design_settings=MemberDesignSettings()),
                              self.fixture.session.serialize_review_state(), DxfWorkflowStatus.REVIEW)
        ProjectSerializer.validate_elevations(paused)
        restored = self.service.hydrate_project(paused)
        self.assertEqual(restored.dxf_import_state['support_design_settings'], paused['dxf_import_state']['support_design_settings'])
        self.assertFalse(restored.project_data.support_design_settings.assignments)
        corrupt = copy.deepcopy(paused)
        corrupt['dxf_import_state']['center_elevations']['assignments'][0]['value_mm'] = 0
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate_elevations(corrupt)

    def test_completed_review_never_overwrites_current_project_elevation_on_reopen(self):
        from bracing_optimizer.application.support_design_editing import SupportDesignEditing, SupportDesignEditRequest, support_design_baseline
        applied = self.apply()
        data = applied.project_data
        settings = replace(data.support_design_settings, zones=(replace(data.support_design_settings.zones[0], elevation_mm=-4500),))
        results = ProjectResultModel()
        edited = SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(support_design_baseline(data, results), settings))
        payload = self.payload(edited.project_data, applied.dxf_import_state, DxfWorkflowStatus.COMPLETED)
        restored = self.service.hydrate_project(payload)
        self.assertEqual(restored.project_data.member_elevations['struts']['S1'], -4500)
        self.assertEqual(restored.dxf_import_state['support_design_settings']['zones'][0]['elevation_mm'], -3500)
