import copy
from dataclasses import replace
import unittest

from bracing_optimizer.application.engineering_constraint_projection import rebuild_traced_constraints
from bracing_optimizer.application.engineering_constraints import (
    AuxiliarySourceFact, ConstraintContribution, ConstraintFieldFact, EngineeringConstraintSources,
)
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest


def project():
    beam = AuxiliarySourceFact('beam:B', 'beam', 0, ((1000., -1000.), (1000., 1000.)))
    field = ConstraintFieldFact('strut', 'S1', 'BeamPositions', '1000', (
        ConstraintContribution('dxf', beam.key, status='active', values=(1000.,)),))
    model = ProjectDataModel(struts=[{'StrutID': 'S1', 'StartX': 0, 'StartY': 0,
        'EndX': 5000, 'EndY': 0, 'BeamPositions': '1000'}],
        engineering_constraint_sources=EngineeringConstraintSources((beam,), (field,)).to_data())
    model.member_elevations['struts']['S1'] = 0
    return model


class ConstraintProjectionTests(unittest.TestCase):
    def test_plane_withdrawal_and_restoration_preserve_source_and_station(self):
        model = project()
        model.member_elevations['struts']['S1'] = -1000
        self.assertTrue(rebuild_traced_constraints(model))
        self.assertEqual(model.struts[0]['BeamPositions'], '')
        self.assertEqual(model.engineering_constraint_sources.fields[0].contributions[0].status, 'inactive')
        model.member_elevations['struts']['S1'] = 0
        rebuild_traced_constraints(model)
        self.assertEqual(model.struts[0]['BeamPositions'], '1000')

    def test_explicit_scalar_edit_supersedes_auto_and_equal_submission_does_not(self):
        model = project()
        state = model.engineering_constraint_sources
        model.replace_row('struts', 0, dict(model.struts[0], BeamPositions='1000.0'))
        self.assertEqual(model.engineering_constraint_sources, state)
        model.replace_row('struts', 0, dict(model.struts[0], BeamPositions='2000'))
        model.member_elevations['struts']['S1'] = 99
        rebuild_traced_constraints(model)
        self.assertEqual(model.struts[0]['BeamPositions'], '2000')
        self.assertEqual(model.engineering_constraint_sources.fields[0].contributions[0].kind, 'manual')

    def test_current_geometry_and_formal_rename_delete_are_authoritative(self):
        model = project()
        model.replace_row('struts', 0, dict(model.struts[0], StrutID='S9', StartX=-1000))
        rebuild_traced_constraints(model)
        self.assertEqual(model.struts[0]['BeamPositions'], '2000')
        model.validate_engineering_constraint_sources()
        model.replace_table('struts', [])
        model.validate_engineering_constraint_sources()
        self.assertEqual(model.engineering_constraint_sources.fields, ())

    def test_naming_a_new_blank_row_does_not_retarget_unrelated_auxiliary_sources(self):
        model=project()
        model.replace_table('walers',[{'WalerID':''}])
        sources=model.engineering_constraint_sources.sources
        model.initialize_new_member_elevation('walers',model.walers[0])
        model.replace_row('walers',0,dict(model.walers[0],WalerID='NEW'))
        self.assertEqual(model.engineering_constraint_sources.sources,sources)
        model.validate_engineering_constraint_sources()

    def test_untracked_scalar_corruption_is_rejected_atomically(self):
        model = project()
        model.struts[0]['BeamPositions'] = '3000'
        before = copy.deepcopy(model.__dict__)
        with self.assertRaises(ValueError):
            rebuild_traced_constraints(model)
        self.assertEqual(model.__dict__, before)

    def test_legacy_conditions_stay_exactly_usable(self):
        model = ProjectDataModel(struts=[{'StrutID': 'S1', 'BeamPositions': '0,800',
                                         'FromBraceToWalerEndLen': 900}])
        before = model.to_case_data()
        self.assertFalse(rebuild_traced_constraints(model))
        self.assertEqual(model.to_case_data(), before)

    def test_persistence_round_trip_checks_sources_without_geometric_recomputation(self):
        from unittest.mock import patch
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus, ProjectSerializer, ProjectPersistenceError
        model = project()
        service = ProjectService()
        with patch('bracing_optimizer.application.engineering_constraint_projection.project_traced_constraints',
                   side_effect=AssertionError('Save/Open must not reproject')):
            payload = service.build_project_payload(BuildProjectPayloadRequest(
                'test', model, ProjectResultModel(), DxfWorkflowStatus.NONE, None, None))
            ProjectSerializer.validate_elevations(payload)
            loaded = service.hydrate_project(payload).project_data
        self.assertEqual(loaded.engineering_constraint_sources, model.engineering_constraint_sources)
        self.assertEqual(loaded.to_case_data(), model.to_case_data())
        corrupt = copy.deepcopy(payload)
        corrupt['engineering_constraint_sources']['fields'][0]['host_id'] = 'missing'
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate_elevations(corrupt)
        self.assertEqual(model.struts[0]['BeamPositions'], '1000')

    def test_save_as_round_trip_and_corrupt_pre_save_leave_existing_file_untouched(self):
        import json
        from pathlib import Path
        import tempfile
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager, DxfWorkflowStatus, ProjectPersistenceError
        model=project()
        service=ProjectService()
        payload=service.build_project_payload(BuildProjectPayloadRequest(
            'test',model,ProjectResultModel(),DxfWorkflowStatus.NONE,None,None))
        with tempfile.TemporaryDirectory() as folder:
            first,second=(Path(folder)/name for name in ('first.json','second.json'))
            manager=DxfAssetManager()
            manager.save_project(first,payload,active_source=None,existing_asset=None)
            manager.save_project(second,payload,active_source=None,existing_asset=None)
            loaded=service.hydrate_project(json.loads(second.read_text(encoding='utf-8'))).project_data
            self.assertEqual(loaded.engineering_constraint_sources,model.engineering_constraint_sources)
            before=first.read_bytes()
            corrupt=copy.deepcopy(payload)
            corrupt['engineering_constraint_sources']['format_version']=9
            with self.assertRaises(ProjectPersistenceError):
                manager.save_project(first,corrupt,active_source=None,existing_asset=None)
            self.assertEqual(first.read_bytes(),before)

    def test_bim_pair_preserves_global_proof_for_partial_host_even_after_manual_override(self):
        import json
        sources = tuple(AuxiliarySourceFact(json.dumps(['beam:A','pair',slot]), 'beam', 0,
            ((x,-1000.),(x,1000. if slot==0 else 500.)), kind='bim_pair', assembly_key='pair', axis_slot=slot,
            qualification_host_ids=('S1','S2')) for slot,x in enumerate((2000.,2518.)))
        fields = tuple(ConstraintFieldFact('strut',host,'BeamPositions',values,
            tuple(ConstraintContribution('dxf',source.key,status='inactive',reason='pending') for source in sources))
            for host,values in (('S1',''),('S2','')))
        model = ProjectDataModel(struts=[{'StrutID':host,'StartX':0,'StartY':y,'EndX':5000,'EndY':y,
            'ColumnPositions':'2259' if host=='S1' else '', 'BeamPositions':''} for host,y in (('S1',0),('S2',1000))],
            engineering_constraint_sources=EngineeringConstraintSources(sources,fields).to_data())
        model.member_elevations['struts'].update(S1=0,S2=0)
        rebuild_traced_constraints(model)
        self.assertEqual([row['BeamPositions'] for row in model.struts],['2000,2518','2000'])
        model.replace_row('struts',0,dict(model.struts[0],BeamPositions='3000'))
        rebuild_traced_constraints(model)
        self.assertEqual([row['BeamPositions'] for row in model.struts],['3000','2000'])
        model.replace_row('struts',0,dict(model.struts[0],ColumnPositions='2300'))
        rebuild_traced_constraints(model)
        self.assertEqual([row['BeamPositions'] for row in model.struts],['3000',''])
        self.assertTrue(model.engineering_constraint_sources.fields[1].contributions[0].reason)
        model.replace_row('struts',0,dict(model.struts[0],ColumnPositions='2259'))
        rebuild_traced_constraints(model)
        self.assertEqual(model.struts[1]['BeamPositions'],'2000')
        from bracing_optimizer.application.engineering_constraint_projection import stage_member_deletion
        staged=stage_member_deletion(model,'struts',0)
        self.assertEqual(staged.struts[0]['StrutID'],'S2')
        self.assertEqual(staged.struts[0]['BeamPositions'],'')
        self.assertEqual(model.struts[1]['BeamPositions'],'2000')

    def test_cad_explicit_station_write_and_geometry_corner_reset_never_revive_auto_sources(self):
        from tests.test_cad_builder_integration import CADBuilderIntegrationTests
        from bracing_optimizer.application.engineering_constraints import CONSTRAINT_FIELDS, validate_constraint_sources
        fixture=CADBuilderIntegrationTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        walers,row=fixture.project_geometry()
        app=fixture.main_app_for_cad_import(walers=walers)
        app.struts=[row]
        beam=AuxiliarySourceFact('beam:B','beam',0,((0.,100.),(200.,100.)))
        fields=tuple(ConstraintFieldFact('strut','S5',field,row[field],(
            ConstraintContribution('manual',manual_value=row[field],status='active'),)) for field in CONSTRAINT_FIELDS)
        fields=(replace(fields[0],contributions=(ConstraintContribution('dxf',beam.key,status='active',values=(100.,900.)),)),*fields[1:])
        app.project_data.engineering_constraint_sources=validate_constraint_sources(
            EngineeringConstraintSources((beam,),fields).to_data(),app.project_data.geometry_rows())
        staged,_,_,_=app._stage_cad_event(fixture.update_event(start=(200,0),end=(200,1000),beams='100,900'))
        model=staged.runtime_state.project_data
        self.assertEqual(model.struts[0]['BeamPositions'],'100,900')
        self.assertTrue(all(record.contributions[0].kind=='manual' for record in model.engineering_constraint_sources.fields))
        self.assertEqual([model.struts[0][field] for field in CONSTRAINT_FIELDS[1:]],[0,0,0,0])
        model.member_elevations['struts']['S5']=999
        rebuild_traced_constraints(model)
        self.assertEqual(model.struts[0]['BeamPositions'],'100,900')

    def test_deleted_explicit_corner_target_stays_disabled_after_same_id_recreation(self):
        from bracing_optimizer.application.engineering_constraints import CORNER_FIELDS
        corner=AuxiliarySourceFact('corner_brace:C','corner_brace',0,((0.,1000.),(1000.,0.)),kind='corner',
                                   target_strut_id='S1',target_waler_id='W1')
        fields=tuple(ConstraintFieldFact('strut','S1',field,1000 if field=='FromBraceToWalerEndLen' else 0,(
            ConstraintContribution('dxf',corner.key,status='active',values=(1000,),score_mm=0) if field=='FromBraceToWalerEndLen'
            else ConstraintContribution('dxf',corner.key,status='inactive',reason='not selected'),)) for field in CORNER_FIELDS)
        waler={'WalerID':'W1','StartX':0,'EndX':0,'StartY':-1000,'EndY':2000}
        model=ProjectDataModel(walers=[waler],struts=[{'StrutID':'S1','StartX':0,'EndX':5000,'StartY':0,'EndY':0,
            'FromWaler':'W1',**{record.field:record.materialized for record in fields}}],
            engineering_constraint_sources=EngineeringConstraintSources((corner,),fields).to_data())
        model.member_elevations['walers']['W1']=0
        model.member_elevations['struts']['S1']=0
        rebuild_traced_constraints(model)
        self.assertEqual(model.struts[0]['FromBraceToWalerEndLen'],1000)
        model.replace_table('walers',[])
        self.assertEqual(model.struts[0]['FromBraceToWalerEndLen'],0)
        model.replace_table('walers',[waler])
        model.initialize_new_member_elevation('walers',model.walers[0])
        rebuild_traced_constraints(model)
        self.assertEqual(model.struts[0]['FromBraceToWalerEndLen'],0)
        self.assertTrue(model.engineering_constraint_sources.sources[0].disabled_reason)
