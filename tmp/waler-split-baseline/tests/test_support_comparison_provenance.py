"""Saved provenance is evidence auditing, never a second engineering evaluator."""
from tests.elevation_fixtures import same_plane_project
import copy
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import ezdxf
from openpyxl import load_workbook

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel, MaterialDetailRow
from bracing_optimizer.application.support_comparison import (
    ASSESSMENT_KEY, SEMANTICS_KEY, COMMON_SEMANTICS, LEGACY_SOURCE_LABEL,
    INCONSISTENT_SOURCE_LABEL, COMMON_SOURCE_LABEL, SavedCommonAssessmentStatus as Saved,
    PROJECTED_SEMANTICS, PROJECTED_SOURCE_LABEL, PROJECTED_INCONSISTENT_SOURCE_LABEL,
    CurrentCommonAssessmentStatus as Current, complete_common_result,
    support_comparison_view, export_support_provenance, assess_common_units,
)
from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer
from bracing_optimizer.infrastructure.excel_result_export import ExcelResultExporter
from bracing_optimizer.infrastructure import dxf_result_export as dxf
from tests.support_comparison_fixtures import declared_units, make_declared_solution


def result_fixture(centers=(4300, 4800), regions=None):
    plans = [support.SupportPlan(str(index), [('steel',4000),('jack',600)], [], 0,
        (support.JackPlacement(1,center,regions[index] if regions else 1),), 0, True)
        for index,center in enumerate(centers)]
    result = make_declared_solution(plans)
    return result, result._adjacency_units


class SavedProvenanceTests(unittest.TestCase):
    def test_shared_finite_manual_overlength_layout_is_staged_as_invalid(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
        from tests.test_support_common_regions import model
        data=model({'SharedLayoutGroup':'G','EndX':10000},
                   {'SharedLayoutGroup':'G','EndX':9998})
        builder=SupportInputBuilder()
        configs=builder.build_geometry_zone(data,'Z').configs
        plans=[support.evaluate_single_support(cfg,[('steel',4000),('jack',600),('steel',5000)]) for cfg in configs]
        result=make_declared_solution(plans)
        before=copy.deepcopy(result)
        staged=SupportPlanEditing(data,builder).stage_edit(result,'S0',[('steel',9700),('jack',600)])
        self.assertTrue(staged.changed)
        self.assertFalse(staged.solution.valid)
        self.assertFalse(staged.plan.valid)
        self.assertFalse(staged.complete_assessment)
        self.assertEqual(staged.neighbor_checks, ())
        self.assertEqual(staged.solution.search_diagnostics, before.search_diagnostics)
        self.assertEqual(result,before)

    def test_local_cache_hit_reprojects_current_world_geometry(self):
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone,OptimizeSupportZoneRequest
        from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.domain.material_rules import MaterialRatioTargets
        data=same_plane_project(struts=[{'StrutID':'S1','Zoning':'Z','StartX':0,'StartY':0,
            'EndX':10000,'EndY':0,'ColumnPositions':'3000','TargetJackRegions':[2]}])
        builder=SupportInputBuilder()
        usecase=OptimizeSupportZone({})
        plan=replace(result_fixture((4300,))[0].plans[0],jack_placements=(support.JackPlacement(1,4300,2),))
        with patch.object(support,'generate_single_support_candidates',return_value=[plan]) as generate:
            first=usecase.execute(OptimizeSupportZoneRequest(builder.build_zone(data,'Z'),MaterialRatioTargets.normalized(38,40,22),0))
            usecase.adopt_candidate_cache_updates(first)
            data.struts[0].update(StartX=100000,EndX=110000)
            second=usecase.execute(OptimizeSupportZoneRequest(builder.build_zone(data,'Z'),MaterialRatioTargets.normalized(38,40,22),0))
        self.assertEqual(generate.call_count,1)
        one=first.solution.search_diagnostics[ASSESSMENT_KEY]['unit_records'][0]['jack_facts'][0]
        two=second.solution.search_diagnostics[ASSESSMENT_KEY]['unit_records'][0]['jack_facts'][0]
        self.assertEqual(one['local_center'],two['local_center'])
        self.assertEqual(two['world_point'][0]-one['world_point'][0],100000)
        self.assertEqual(support_comparison_view('Z',second.solution).saved_status,Saved.NO_PAIRS)

    def test_shared_all_physical_pairs_and_zero_or_excess_jacks_are_audited(self):
        plans=[]
        for index in range(4):
            plans.append(support.SupportPlan(str(index),[('steel',4000),('jack',600)],[],0,
                (support.JackPlacement(1,4300 if index<2 else 4800,1),),0,True,
                shared_layout_group='G1' if index<2 else 'G2'))
        result=make_declared_solution(plans)
        complete_common_result(result,result._adjacency_units)
        self.assertEqual(result.search_diagnostics[ASSESSMENT_KEY]['applicable_pair_count'],4)
        self.assertEqual(len(result.search_diagnostics[ASSESSMENT_KEY]['minimum_pair_ids']),4)
        for pieces in ([('steel',4000)], [('steel',4000),('jack',600),('steel',1000),
                                         ('jack',600),('steel',1000),('jack',600)]):
            placements=support.get_jack_placements(pieces,[])
            plan=replace(plans[0],pieces=pieces,shared_layout_group='',jack_placements=placements,valid=False,reason='count')
            result=make_declared_solution([plan])
            complete_common_result(result,result._adjacency_units)
            self.assertEqual(support_comparison_view('Z',result).saved_status,Saved.NO_PAIRS)
            self.assertFalse(result.valid)
            self.assertEqual(len(result.search_diagnostics[ASSESSMENT_KEY]['unit_records'][0]['jack_facts']),len(placements))

    def test_numeric_unresolved_discards_staged_cache_and_manual_staging(self):
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone
        from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved, ProjectedPredicateResult
        from tests.test_optimize_support_zone import OptimizeSupportZoneTests
        from tests.test_plan_editing import PlanEditingTests
        unresolved=ProjectionNumericUnresolved(ProjectedPredicateResult(None,None,None,'indeterminate',320,None))
        plan=result_fixture((4300,))[0].plans[0]
        cache={('old',):['preserved']}
        with patch.object(support,'generate_single_support_candidates',return_value=[plan]), \
             patch.object(support,'_project_support_units',side_effect=unresolved):
            outcome=OptimizeSupportZone(cache).execute(OptimizeSupportZoneTests.request())
        self.assertIsNone(outcome.solution)
        self.assertEqual(outcome.candidate_cache_updates,{})
        self.assertEqual(cache,{('old',):['preserved']})
        self.assertEqual(outcome.diagnostics.validation_issues[0]['code'],'NUMERIC_PROJECTION_UNRESOLVED')
        self.assertFalse(outcome.diagnostics.phase2_executed)
        plan=replace(plan,jack_placements=(support.JackPlacement(1,4300,2),))
        with patch.object(support,'generate_single_support_candidates',return_value=[plan]), \
             patch.object(support,'build_global_solution',side_effect=unresolved):
            outcome=OptimizeSupportZone(cache).execute(OptimizeSupportZoneTests.request())
        self.assertTrue(outcome.diagnostics.phase2_executed)
        self.assertIsNone(outcome.solution)
        self.assertEqual(outcome.candidate_cache_updates,{})
        self.assertEqual(cache,{('old',):['preserved']})
        fixtures=PlanEditingTests();cfg=fixtures.support_config()
        result=make_declared_solution([fixtures.support_plan(cfg)])
        result.search_diagnostics={'extension':{'values':[1]}}
        before=copy.deepcopy(result)
        editing=fixtures.support_editing(cfg)
        with patch.object(editing,'_assemble_solution_units',side_effect=unresolved) as assemble:
            staged = editing.stage_edit(result,'S1',[('steel',5000),('jack',600),('steel',6000)])
        assemble.assert_not_called()
        self.assertTrue(staged.changed)
        self.assertFalse(staged.complete_assessment)
        self.assertEqual(result,before)

    def test_noop_does_not_upgrade_or_rewrite_raw_extensions(self):
        from tests.test_plan_editing import PlanEditingTests
        fixtures=PlanEditingTests();cfg=fixtures.support_config()
        result=make_declared_solution([fixtures.support_plan(cfg)])
        result.search_diagnostics={SEMANTICS_KEY:False,'extension':{'values':[1]}}
        before=copy.deepcopy(result)
        editing=fixtures.support_editing(cfg)
        with patch.object(editing,'_assemble_solution_units',side_effect=AssertionError('rebuild invoked')):
            outcome=editing.stage_edit(result,'S1',result.plans[0].pieces)
        self.assertFalse(outcome.changed)
        self.assertIs(outcome.solution,result)
        self.assertEqual(result,before)

    def test_complete_applicable_and_no_pair_terminal_evidence(self):
        for centers,regions,minimum,status in [((4300,4800),None,500,Saved.APPLICABLE),
                ((4300,4800),(1,2),500,Saved.APPLICABLE),((4300,),None,None,Saved.NO_PAIRS)]:
            result,units = result_fixture(centers,regions)
            result.search_diagnostics = {'extension':{'nested':[1]}}
            complete_common_result(result,units)
            self.assertEqual(result.min_jack_distance,minimum)
            self.assertEqual(support_comparison_view('Z',result).saved_status,status)
            self.assertEqual(result.search_diagnostics['extension'],{'nested':[1]})
            self.assertEqual(assess_common_units(units).minimum_mm,minimum)
            json.dumps(result.search_diagnostics,allow_nan=False)
            evidence=result.search_diagnostics[ASSESSMENT_KEY]
            self.assertEqual(evidence['applicable_pair_count'],int(minimum is not None))
            if len(units)==1:
                self.assertEqual(evidence['boundary_records'][0]['status'],'no_neighbor')

    def test_absent_unknown_and_nested_markers_remain_legacy_without_mutation(self):
        result,_=result_fixture()
        for raw in ({},{'nested':{SEMANTICS_KEY:COMMON_SEMANTICS}},
                *({SEMANTICS_KEY:value} for value in (None,False,True,17,[],{},'future-v2'))):
            result.search_diagnostics=copy.deepcopy(raw)
            before=copy.deepcopy(result)
            with patch.object(support,'evaluate_support_unit_pair',side_effect=AssertionError('geometry invoked')):
                view=support_comparison_view('Z',result)
            self.assertEqual(view.label,LEGACY_SOURCE_LABEL)
            self.assertEqual(view.saved_status,Saved.UNASSESSED)
            self.assertEqual(result,before)
        self.assertIsNone(support_comparison_view('Z',None))
        from main import SupportInputApp
        self.assertIn('無支撐成果',SupportInputApp._format_result_details('Z',{'type':'support','result':None}))

    def test_incomplete_or_contradictory_evidence_keeps_common_identity_and_verdict(self):
        result,units=result_fixture()
        complete_common_result(result,units)
        saved=copy.deepcopy(result.search_diagnostics)
        def mutate(path,value):
            raw=copy.deepcopy(saved);target=raw
            for key in path[:-1]:target=target[key]
            target[path[-1]]=value
            return raw
        cases=[{SEMANTICS_KEY:PROJECTED_SEMANTICS},
            mutate((ASSESSMENT_KEY,),None),mutate((ASSESSMENT_KEY,'evidence_version'),1),
            mutate((ASSESSMENT_KEY,'unit_records'),[]),
            mutate((ASSESSMENT_KEY,'boundary_records',0,'comparisons'),[]),
            mutate((ASSESSMENT_KEY,'minimum_mm'),499),
            mutate((ASSESSMENT_KEY,'applicable_pair_count'),False),
            mutate((ASSESSMENT_KEY,'boundary_records',0,'comparisons',0,'distance'),float('nan'))]
        for raw in cases:
            result.search_diagnostics=raw
            with patch.object(support,'evaluate_support_unit_pair',side_effect=AssertionError('geometry invoked')):
                view=support_comparison_view('Z',result)
            self.assertEqual(view.saved_status,Saved.INCONSISTENT)
            self.assertEqual(view.label,PROJECTED_INCONSISTENT_SOURCE_LABEL)
            self.assertTrue(result.valid)
            self.assertEqual(result.min_jack_distance,500)

    def test_hydration_serialization_and_deepclone_preserve_raw_without_aliases(self):
        result,units=result_fixture()
        complete_common_result(result,units)
        for marker in ('absent',None,False,'unknown',COMMON_SEMANTICS):
            raw=copy.deepcopy(result.search_diagnostics)
            raw['extension']={'nested':[{'marker':marker}]}
            if marker=='absent':raw.pop(SEMANTICS_KEY)
            else:raw[SEMANTICS_KEY]=marker
            result.search_diagnostics=raw
            payload=ProjectResultModel.serialize_result_item('Z',{'type':'support','result':result,'visible':True})
            restored=ProjectResultModel.deserialize_result_item(payload)['result']
            self.assertEqual(restored.search_diagnostics,raw)
            restored.search_diagnostics['extension']['nested'].append(2)
            self.assertEqual(len(raw['extension']['nested']),1)
            self.assertEqual(len(payload['result']['search_diagnostics']['extension']['nested']),1)

    def test_actual_prechange_schema4_payloads_load_without_marker_upgrade(self):
        payloads=json.loads(Path('tests/fixtures/support_common_regions_legacy_projects.json').read_text(encoding='utf-8'))
        for payload in payloads.values():
            original=copy.deepcopy(payload)
            with patch.object(support,'evaluate_support_unit_pair',side_effect=AssertionError('geometry invoked')):
                ProjectSerializer.validate_for_load(payload)
                for item in (payload.get('result') or {}).get('best_solution',{}).get('result_items',[]):
                    if item['type']!='support':continue
                    restored=ProjectResultModel.deserialize_result_item(item)
                    result=restored['result']
                    self.assertEqual(support_comparison_view(item['id'],result).label,LEGACY_SOURCE_LABEL)
                    roundtrip=ProjectResultModel.serialize_result_item(item['id'],restored)
                    self.assertEqual(roundtrip['result']['search_diagnostics'],item['result'].get('search_diagnostics',{}))
            self.assertEqual(payload,original)

    def test_readonly_trial_never_upgrades_saved_marker(self):
        result,units=result_fixture()
        before=copy.deepcopy(result)
        trial=assess_common_units(units)
        view=support_comparison_view('Z',result,current_assessment=trial)
        self.assertEqual(trial.status,Current.APPLICABLE)
        self.assertEqual(view.saved_status,Saved.UNASSESSED)
        self.assertEqual(view.label,LEGACY_SOURCE_LABEL)
        self.assertEqual(result,before)
        self.assertEqual(assess_common_units([]).status,Current.GEOMETRY_UNEVALUABLE)
        from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved,ProjectedPredicateResult
        with patch.object(support,'_unit_pair_snapshots',side_effect=ProjectionNumericUnresolved(
                ProjectedPredicateResult(None,None,None,'indeterminate',320,None))):
            self.assertEqual(assess_common_units(units).status,Current.NUMERIC_UNRESOLVED)
        self.assertEqual(result,before)


class ProvenanceExportTests(unittest.TestCase):
    def test_excel_thirteenth_column_preserves_legality_quantities_and_source(self):
        result,units=result_fixture();complete_common_result(result,units)
        rows=[]
        for index,mode in enumerate(('legacy','common','inconsistent')):
            value=copy.deepcopy(result)
            if mode=='legacy':value.search_diagnostics={}
            if mode=='inconsistent':value.search_diagnostics.pop(ASSESSMENT_KEY)
            rows.append(MaterialDetailRow('Z','支撐',str(index),'Z',1,'jack','',600,
                valid=index!=2,reasons=('saved reason',) if index==2 else (),
                comparison_provenance=export_support_provenance('Z',str(index),value)))
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'results.xlsx'
            report=ExcelResultExporter().export(path,rows,[],project_name='source')
            book=load_workbook(path)
            try:
                sheet=book['材料明細']
                self.assertEqual([sheet.cell(i,13).value for i in (5,6,7)],
                    [LEGACY_SOURCE_LABEL,PROJECTED_SOURCE_LABEL,PROJECTED_INCONSISTENT_SOURCE_LABEL])
                self.assertEqual(sheet['K7'].value,'不合法')
                self.assertEqual(sheet['L7'].value,'saved reason')
                self.assertEqual(report.material_quantity,3)
                self.assertEqual(sheet.tables['MaterialDetailsTable'].ref,'A4:Q7')
            finally:book.close()

    def test_dxf_sources_are_distinct_from_engineering_warnings_and_validated_atomically(self):
        result,units=result_fixture();complete_common_result(result,units)
        for mode in dxf.DXFExportMode:
            for valid in (True,False):
                plans=[dxf.MemberExportPlan(str(i),'strut',(dxf.ExportPiece('steel',4000),),
                    result_id='Z',valid=valid,reasons=() if valid else ('reason',),
                    comparison_provenance=export_support_provenance('Z',str(i),result)) for i in range(2)]
                bindings={('strut',str(i)):dxf.MemberBinding(str(i),'strut',(0,i*1000),(5000,i*1000)) for i in range(2)}
                document=dxf._new_clean_document(dxf.DXFExportOptions(),mode,plans)
                expected=dxf._draw_support_sources(document,plans,bindings)
                dxf._validate_support_sources(document,expected)
                entities=list(document.modelspace().query('MTEXT'))
                self.assertEqual(len(entities),2)
                self.assertTrue(all(dxf._xdata_values(e)[1]=='strut' for e in entities))
                self.assertTrue(all(e.dxf.layer==dxf.RESULT_SUPPORT_LAYER for e in entities))
                self.assertEqual(len({tuple(e.dxf.insert) for e in entities}),2)
                entities[0].text='corrupt'
                with self.assertRaises(dxf.DXFExportValidationError):dxf._validate_support_sources(document,expected)

    def test_public_dxf_source_validator_failure_preserves_existing_output(self):
        from tests.test_dxf_result_export import export_basic
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'result.dxf';path.write_bytes(b'original')
            with patch.object(dxf,'_validate_support_sources',side_effect=dxf.DXFExportValidationError('source mismatch')):
                with self.assertRaises(dxf.DXFExportValidationError):export_basic(path)
            self.assertEqual(path.read_bytes(),b'original')


if __name__=='__main__':unittest.main()
