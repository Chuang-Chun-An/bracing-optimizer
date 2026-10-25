"""Current projected spacing, independent of local target/column region labels."""
from tests.elevation_fixtures import same_plane_project
import contextlib
import copy
import io
import json
import math
import unittest
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, SolverInputBuildError
from bracing_optimizer.domain.support_common_regions import (
    build_longitudinal_frame, project_jack_fact, expression_value,
)
from bracing_optimizer.domain.support_projection_numeric import compare_projected_spacing
from bracing_optimizer.domain.support_required_joints import required_joints_from_data
from tests.test_support_common_regions import axis, model
from tests.support_comparison_fixtures import declared_unit


class ProjectedFrameAndInputTests(unittest.TestCase):
    def test_disjoint_contact_and_chain_axes_do_not_call_overlap_or_columns(self):
        for rows in (
            ({'EndX':10000}, {'StartX':12000, 'EndX':20000}),
            ({'EndX':5000}, {'StartX':5000, 'EndX':10000}),
            ({'EndX':5000}, {'StartX':4000, 'EndX':9000}, {'StartX':8000, 'EndX':12000}),
        ):
            data = model(*rows)
            before = copy.deepcopy(data.to_case_data())
            with self.subTest(rows=rows), patch(
                'bracing_optimizer.domain.support_common_regions.classify_projected_overlap',
                side_effect=AssertionError('irrelevant overlap calculation'), create=True,
            ), patch(
                'bracing_optimizer.domain.support_common_regions.build_common_regions',
                side_effect=AssertionError('retired column mapping'), create=True,
            ):
                auto = SupportInputBuilder().build_zone(data, 'Z')
                manual = SupportInputBuilder().build_geometry_zone(data, 'Z')
                self.assertEqual(auto, manual)
                self.assertEqual(len(auto.units), len(rows))
                self.assertFalse(hasattr(auto.adjacency_contract, 'common_regions'))
                self.assertFalse(hasattr(auto.adjacency_contract.common_frame, 'overlap_lower'))
                self.assertEqual(data.to_case_data(), before)

    def test_local_targets_and_missing_columns_do_not_require_common_mapping(self):
        for rows in (
            ({'ColumnPositions':'3000,6000,9000', 'TargetJackRegions':[2]},
             {'ColumnPositions':'3000,9000', 'TargetJackRegions':[2]}),
            ({'ColumnPositions':'3000', 'TargetJackRegions':[1]},
             {'ColumnPositions':'3000.75', 'TargetJackRegions':[2]},
             {'ColumnPositions':'3001.5', 'TargetJackRegions':[1]}),
            ({'ColumnPositions':'3000,6000', 'JackCount':2, 'TargetJackRegions':[2,2]},
             {'ColumnPositions':'3000,6000', 'TargetJackRegions':[3]}),
        ):
            data = model(*rows)
            result = SupportInputBuilder().build_zone(data, 'Z')
            self.assertEqual({c.support_id:c.target_jack_regions for c in result.configs},
                             {r['StrutID']:tuple(r['TargetJackRegions']) for r in data.struts})
            self.assertTrue(all(not hasattr(u, 'mapped_target_regions') for u in result.units))

    def test_projection_uses_actual_from_and_not_lateral_distance(self):
        frame = build_longitudinal_frame((axis('A',(0,0),(10000,0)),
                                          axis('B',(2000,6000),(14000,6000))))
        first = project_jack_fact(frame, 'A', 'A', 1, 6000, 2)
        second = project_jack_fact(frame, 'B', 'B', 1, 4500, 1)
        result = compare_projected_spacing(first.station, second.station)
        self.assertEqual(result.materialized_value, 500)
        self.assertTrue(result.verdict)
        self.assertNotIn('common_region', first.to_diagnostics())
        aligned = project_jack_fact(frame, 'B', 'B', 1, 4000, 1)
        self.assertEqual(compare_projected_spacing(first.station, aligned.station).materialized_value, 0)

    def test_geometry_retains_signed_angle_transverse_and_shared_length_guards(self):
        valid = model({'EndX':20000}, {'EndX':4000})
        self.assertEqual(len(SupportInputBuilder().build_zone(valid, 'Z').units), 2)
        bads = [model({}, {'StartX':12000, 'EndX':0}),
                model({}, {'StartY':1, 'EndY':1}),
                model({'SharedLayoutGroup':'G', 'EndX':10000},
                      {'SharedLayoutGroup':'G', 'EndX':10006}),
                model({}, {'EndY':2000+12000*math.tan(math.radians(6))})]
        for data in bads:
            with self.subTest(rows=data.struts), self.assertRaises(SolverInputBuildError):
                SupportInputBuilder().build_zone(data, 'Z')

    def test_shared_merge_targets_and_required_contexts_remain_local(self):
        data = model({'SharedLayoutGroup':'G', 'ColumnPositions':'8000.1',
                      'RequiredJoints':[{'position':4000,'jack_side':'any'},
                                        {'position':None,'jack_side':'any'},
                                        {'position':None,'jack_side':'any'}]},
                     {'SharedLayoutGroup':'G', 'ColumnPositions':'8000.7,8002.1'})
        first = SupportInputBuilder().build_zone(data, 'Z')
        data.struts.reverse()
        second = SupportInputBuilder().build_zone(data, 'Z')
        self.assertEqual(first.adjacency_contract.common_frame, second.adjacency_contract.common_frame)
        self.assertEqual([u.member_ids for u in first.units], [u.member_ids for u in second.units])
        self.assertEqual([support.get_support_config_key(cfg) for cfg in first.configs],
                         [support.get_support_config_key(cfg) for cfg in second.configs])
        self.assertEqual([cfg.pile_centers for cfg in first.configs], [[8000,8002]]*2)
        self.assertEqual(len(first.units), 1)
        self.assertEqual({cfg.support_id:asdict(cfg.required_joints[0])
                          for cfg in first.configs[0].required_joint_contexts},
                         {'S0':{'position':4000,'jack_side':'any'},
                          'S1':{'position':None,'jack_side':'any'}})
        data.struts[0]['TargetJackRegions'] = [2]
        with self.assertRaises(SolverInputBuildError):
            SupportInputBuilder().build_zone(data, 'Z')

    def test_finite_manual_outside_coverage_and_reverse_direction_are_projectable(self):
        frame = build_longitudinal_frame((axis('A',(10000,0),(0,0)),
                                          axis('B',(10000,1000),(2,1000))))
        first = project_jack_fact(frame, 'G', 'A', 1, 9999, 1)
        second = project_jack_fact(frame, 'G', 'B', 1, 9999, 1)
        self.assertLess(expression_value(frame.direction[0]), 0)
        self.assertFalse(first.outside_physical_coverage)
        self.assertTrue(second.outside_physical_coverage)
        self.assertEqual(first.common_center, second.common_center)


class ProjectedLocalBaselineTests(unittest.TestCase):
    def test_eight_current_producer_local_pools_and_cache_keys_are_unchanged(self):
        def config(data):
            fields = dict(data)
            fields['required_joints'] = required_joints_from_data(fields['required_joints'])
            fields['target_jack_regions'] = tuple(fields['target_jack_regions'])
            fields['required_joint_contexts'] = tuple(config(item) for item in fields['required_joint_contexts'])
            return support.SupportConfig(**fields)
        cases = json.loads((Path(__file__).parent/'fixtures/support_projected_spacing_local_baseline.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cases), 8)
        for case in cases:
            cfg = config(case['config'])
            with self.subTest(case=case['name']), contextlib.redirect_stdout(io.StringIO()):
                plans = support.generate_single_support_candidates(cfg)
                self.assertEqual(json.loads(json.dumps([asdict(plan) for plan in plans])), case['candidates'])
                key = support.build_support_candidate_cache_key(cfg, max_length_combinations=100,
                    final_candidate_count=100, beam_width=50, max_layouts_per_combo=20)
                self.assertEqual(repr(key), case['cache_key_repr'])


class ProjectedPairTests(unittest.TestCase):
    """Physical projection fixtures do not assert unrelated material legality."""

    @staticmethod
    def unit(name, centers, *, shared=False, regions=None):
        members = (name+'-A', name+'-B') if shared else (name,)
        pieces,placements,station = [],[],0
        for index,center in enumerate(centers):
            pieces.append(('steel',center-300-station))
            placements.append(support.JackPlacement(len(pieces),center,regions[index] if regions else index+1))
            pieces.append(('jack',600))
            station=center+300
        pieces.append(('steel',1000))
        plans = tuple(support.SupportPlan(member, copy.deepcopy(pieces), [], 0,
            tuple(placements), 0, True, shared_layout_group=name if shared else '') for member in members)
        return declared_unit(support.SupportUnitCandidate(name, members, plans,
            plans[0].jack_placements, name if shared else ''))

    def test_all_products_have_exact_physical_identity_coverage(self):
        for left_count, right_count, left_shared, right_shared, expected in (
            (1,2,False,False,2), (2,2,False,False,4),
            (2,2,False,True,8), (2,2,True,True,16),
            (3,2,False,True,12),
        ):
            first = self.unit('U', [1000+i*2000 for i in range(left_count)], shared=left_shared)
            second = self.unit('V', [1600+i*2000 for i in range(right_count)], shared=right_shared)
            pair = support.evaluate_support_unit_pair(first, second)
            actual = {(r.first_member_id,r.first_piece_index,r.second_member_id,r.second_piece_index)
                      for r in pair.comparisons}
            oracle = {(a.member_id,a.piece_index,b.member_id,b.piece_index)
                      for a in first.comparison_facts for b in second.comparison_facts}
            self.assertEqual(len(pair.comparisons), expected)
            self.assertEqual(actual, oracle)
            self.assertEqual(pair.distance, 600)
            self.assertTrue(pair.valid)
            self.assertEqual(pair.region_penalty, 0)
            records = support._unit_pair_snapshots([first,second])
            self.assertNotIn('skipped_pairs', records[0])
            self.assertTrue(all('region_id' not in row for row in records[0]['comparisons']))

    def test_region_labels_do_not_change_spacing_or_threshold(self):
        first = self.unit('A', [4300,11900], regions=[1,2])
        for distance, valid in ((499.9,False),(500,True),(500.1,True)):
            second = self.unit('B', [4300+distance,15000], regions=[3,4])
            result = support.evaluate_support_unit_pair(first, second)
            self.assertEqual(len(result.comparisons), 4)
            self.assertAlmostEqual(result.distance, distance, places=9)
            self.assertEqual(result.valid, valid)
        close_second = self.unit('B', [4400,12000], regions=[3,4])
        result = support.evaluate_support_unit_pair(first, close_second)
        self.assertEqual(result.distance, 100)
        self.assertFalse(result.valid)

    def test_one_to_two_uses_both_and_actual_projection_not_raw_local(self):
        first = self.unit('A', [1000])
        second = self.unit('B', [1400,3000])
        self.assertEqual(support.evaluate_support_unit_pair(first, second).distance, 400)
        data = model({'StrutID':'A','EndX':12000},
                     {'StrutID':'B','StartX':2000,'EndX':14000})
        frame = SupportInputBuilder().build_zone(data, 'Z').adjacency_contract.common_frame
        projected = []
        for name, center in (('A',6000),('B',4500)):
            plan = self.unit(name, [center]).plans[0]
            projected.extend(support.assemble_support_unit_candidates(name,{name:[plan]},
                require_shared_layout=False, common_frame=frame))
        self.assertEqual(support.evaluate_support_unit_pair(*projected).distance, 500)

    def test_shared_actual_lanes_cannot_be_averaged(self):
        data = model({'StrutID':'A','SharedLayoutGroup':'G','EndX':10000},
                     {'StrutID':'B','SharedLayoutGroup':'G','StartX':100,'EndX':10100},
                     {'StrutID':'C','ColumnPositions':'4350','EndX':10000})
        frame = SupportInputBuilder().build_geometry_zone(data, 'Z').adjacency_contract.common_frame
        shared = self.unit('G', [4300], shared=True)
        plans = {name:[replace(plan,support_id=name)]
                 for name,plan in zip(('A','B'),shared.plans)}
        first = support.assemble_support_unit_candidates('G', plans,
            require_shared_layout=True, common_frame=frame)[0]
        other = replace(self.unit('C', [4850]).plans[0])
        second = support.assemble_support_unit_candidates('C', {'C':[other]},
            require_shared_layout=False, common_frame=frame)[0]
        result = support.evaluate_support_unit_pair(first, second)
        self.assertEqual([r.distance for r in result.comparisons], [550,450])
        self.assertEqual(result.distance, 450)
        self.assertFalse(result.valid)

    def test_only_second_shared_center_mismatch_fails_before_projection(self):
        unit=self.unit('G',[4300,7300],shared=True)
        first,second=unit.plans
        placements=second.jack_placements
        second=replace(second,jack_placements=(placements[0],replace(placements[1],center=7301)))
        with patch.object(support,'project_jack_fact',side_effect=AssertionError('projected before invariant')):
            with self.assertRaises(support.SupportUnitAssemblyError) as caught:
                support.assemble_support_unit_candidates('G',
                    {first.support_id:[first],second.support_id:[second]},require_shared_layout=True)
        self.assertEqual(caught.exception.code,'SHARED_JACK_INVARIANT_VIOLATION')
        self.assertEqual(caught.exception.placement_mismatches[0]['ordinal'],2)

    def test_zero_jacks_do_not_bridge_consecutive_units(self):
        units = [self.unit('A',[4300]), self.unit('EMPTY',[]), self.unit('C',[4400])]
        snapshots = support._unit_pair_snapshots(units)
        self.assertEqual([(r['first_unit_id'],r['second_unit_id']) for r in snapshots],
                         [('A','EMPTY'),('EMPTY','C')])
        self.assertTrue(all(r['status']=='no_actual_jack_pairs' and r['distance'] is None for r in snapshots))
        solution = support.build_global_solution([[u] for u in units], material_ratio_weight=0)
        self.assertIsNone(solution.min_jack_distance)
        self.assertEqual(support.global_spacing_status(solution), 'no_actual_jack_pairs')
        single = support.build_global_solution([[units[0]]], material_ratio_weight=0)
        self.assertEqual(support.global_spacing_status(single), 'no_neighbor')

    def test_global_and_fallback_minimum_use_identical_all_pair_outcomes(self):
        first = self.unit('A',[1000,7000], regions=[1,2])
        second = self.unit('B',[1600,7600], shared=True, regions=[3,4])
        third = self.unit('C',[5000,10000], regions=[5,6])
        expected = min(abs(a.common_center-b.common_center)
                       for u,v in zip((first,second),(second,third))
                       for a in u.comparison_facts for b in v.comparison_facts)
        for solution in (support.build_global_solution([[first],[second],[third]], material_ratio_weight=0),
                         support.fallback_global_solution([[first],[second],[third]], material_ratio_weight=0)):
            self.assertEqual(solution.min_jack_distance, expected)
            self.assertEqual(solution.jack_region_penalty, 0)

    def test_unresolved_pair_is_not_skipped_or_replaced_with_no_pairs(self):
        from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved, ProjectedPredicateResult
        first, second = self.unit('A',[1000]), self.unit('B',[1500])
        unresolved = ProjectionNumericUnresolved(ProjectedPredicateResult(None,None,None,'indeterminate',320,None))
        with patch.object(support, 'compare_projected_spacing', side_effect=unresolved):
            for operation in (
                lambda: support.evaluate_support_unit_pair(first,second),
                lambda: support.build_global_solution([[first],[second]]),
                lambda: support.fallback_global_solution([[first],[second]]),
            ):
                with self.assertRaises(ProjectionNumericUnresolved):
                    operation()


class ProjectedSavedContractTests(unittest.TestCase):
    @staticmethod
    def old_cases():
        return json.loads((Path(__file__).parent/'fixtures/support_projected_spacing_v1_results.json').read_text(encoding='utf-8'))

    @staticmethod
    def new_result(*, shared=False, zero=False):
        from bracing_optimizer.application.support_comparison import complete_common_result
        units = [ProjectedPairTests.unit('A',[] if zero else [4300],shared=shared,regions=[1]),
                 ProjectedPairTests.unit('B',[5300],shared=shared,regions=[2])]
        result = support.make_global_solution([plan for unit in units for plan in unit.plans],unit_candidates=units)
        complete_common_result(result,units)
        return result

    def test_real_v1_snapshots_audit_and_roundtrip_without_new_geometry(self):
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.support_comparison import support_comparison_view, SupportComparisonSemantics
        for case in self.old_cases():
            item = copy.deepcopy(case['result_item'])
            result = ProjectResultModel.deserialize_result_item(item)['result']
            before = copy.deepcopy(result)
            with self.subTest(case=case['name']), patch.object(support,'evaluate_support_unit_pair',
                    side_effect=AssertionError('saved audit must not evaluate current geometry')):
                view = support_comparison_view('Z',result)
                self.assertIs(view.semantics, SupportComparisonSemantics.COMMON_REGIONS_V1)
                self.assertFalse(view.evidence_issues)
                self.assertEqual(view.saved_status.value, case['saved_status'])
                self.assertEqual(result.min_jack_distance, case['minimum'])
                self.assertIsNone(view.current_assessment)
                self.assertEqual(SupportPlanEditing.global_analysis(result).spacing_status, 'historical_common_regions')
                roundtrip = ProjectResultModel.serialize_result_item('Z',{'type':'support','result':result})
                self.assertEqual(roundtrip['result']['search_diagnostics'], item['result']['search_diagnostics'])
            self.assertEqual(result,before)

    def test_v1_same_and_different_regions_are_not_reaudited_as_v2(self):
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.application.support_comparison import (
            SEMANTICS_KEY, ASSESSMENT_KEY, PROJECTED_SEMANTICS, support_comparison_view,
            SavedCommonAssessmentStatus as Saved,
        )
        case = next(item for item in self.old_cases() if item['name']=='different-regions')
        result = ProjectResultModel.deserialize_result_item(case['result_item'])['result']
        self.assertIs(support_comparison_view('Z',result).saved_status, Saved.NO_PAIRS)
        result.search_diagnostics[SEMANTICS_KEY] = PROJECTED_SEMANTICS
        result.search_diagnostics[ASSESSMENT_KEY]['evidence_version'] = 2
        before=copy.deepcopy(result)
        self.assertIs(support_comparison_view('Z',result).saved_status, Saved.INCONSISTENT)
        self.assertEqual(result,before)

    def test_v2_audit_rejects_missing_duplicate_edge_fact_and_minimum_tie(self):
        from bracing_optimizer.application.support_comparison import (
            ASSESSMENT_KEY, support_comparison_view, SavedCommonAssessmentStatus as Saved,
        )
        original = self.new_result(shared=True)
        self.assertEqual(original.search_diagnostics[ASSESSMENT_KEY]['applicable_pair_count'],4)
        mutations = [
            lambda e:e['boundary_records'][0]['comparisons'].pop(),
            lambda e:e['boundary_records'][0]['comparisons'].append(copy.deepcopy(e['boundary_records'][0]['comparisons'][0])),
            lambda e:e['boundary_records'].append(copy.deepcopy(e['boundary_records'][0])),
            lambda e:e['unit_records'][0]['jack_facts'].pop(),
            lambda e:e['minimum_pair_ids'].pop(),
            lambda e:e['boundary_records'][0].update(status='no_common_actual_region'),
            lambda e:e['boundary_records'][0].update(distance=999),
            lambda e:e['boundary_records'][0]['comparisons'][0].update(first_center=999),
            lambda e:e['boundary_records'][0]['comparisons'][0].update(first_piece_index=True),
            lambda e:e['boundary_records'][0]['comparisons'][0].update(first_local_region=True),
            lambda e:e['minimum_pair_ids'][0][0].__setitem__(2,True),
            lambda e:e['boundary_records'][0].update(skipped_pairs=[{'status':'not_applicable'}]),
            lambda e:e.update(evidence_version=True),
        ]
        for mutate in mutations:
            result = copy.deepcopy(original)
            mutate(result.search_diagnostics[ASSESSMENT_KEY])
            before = copy.deepcopy(result)
            with self.subTest(mutation=mutate):
                self.assertIs(support_comparison_view('Z',result).saved_status,Saved.INCONSISTENT)
                self.assertEqual(result,before)

    def test_marker_versions_and_unknown_raw_values_preserve_semantics(self):
        from bracing_optimizer.application.support_comparison import (
            ASSESSMENT_KEY, SEMANTICS_KEY, COMMON_SEMANTICS, PROJECTED_SEMANTICS,
            support_comparison_view, SupportComparisonSemantics as Semantics,
            SavedCommonAssessmentStatus as Saved,
        )
        result = self.new_result()
        for marker,version,semantics in (
            (COMMON_SEMANTICS,2,Semantics.COMMON_REGIONS_V1),
            (PROJECTED_SEMANTICS,1,Semantics.PROJECTED_SPACING_V1),
            (PROJECTED_SEMANTICS,99,Semantics.PROJECTED_SPACING_V1),
        ):
            current = copy.deepcopy(result)
            current.search_diagnostics[SEMANTICS_KEY]=marker
            current.search_diagnostics[ASSESSMENT_KEY]['evidence_version']=version
            view=support_comparison_view('Z',current)
            self.assertIs(view.semantics,semantics)
            self.assertIs(view.saved_status,Saved.INCONSISTENT)
        for marker in (None,True,23,{},[],['nested'],'future'):
            current=copy.deepcopy(result)
            current.search_diagnostics[SEMANTICS_KEY]=marker
            before=copy.deepcopy(current)
            view=support_comparison_view('Z',current)
            self.assertIs(view.semantics,Semantics.LEGACY_OR_UNKNOWN)
            self.assertIs(view.saved_status,Saved.UNASSESSED)
            self.assertEqual(current,before)

    def test_changed_v1_manual_edit_upgrades_whole_result_and_noop_preserves_snapshot(self):
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.support_comparison import (
            ASSESSMENT_KEY, SEMANTICS_KEY, PROJECTED_SEMANTICS, support_comparison_view,
        )
        case=next(item for item in self.old_cases() if item['name']=='different-regions')
        result=ProjectResultModel.deserialize_result_item(case['result_item'])['result']
        result.search_diagnostics['extension']={'nested':[1]}
        before=copy.deepcopy(result)
        builder=SupportInputBuilder()
        editing=SupportPlanEditing(same_plane_project(**case['input']),builder)
        with patch.object(builder,'build_geometry_zone',side_effect=AssertionError('no-op rebuilt geometry')):
            noop=editing.stage_edit(result,'S0',result.plans[0].pieces)
        self.assertFalse(noop.changed)
        self.assertIs(noop.solution,result)
        changed=editing.stage_edit(result,'S0',[('steel',5000),('jack',600),('steel',4000)])
        self.assertTrue(changed.changed)
        self.assertFalse(changed.solution.valid)
        self.assertEqual(changed.solution.min_jack_distance,0)
        raw=changed.solution.search_diagnostics
        self.assertEqual(raw[SEMANTICS_KEY],PROJECTED_SEMANTICS)
        self.assertEqual(raw[ASSESSMENT_KEY]['evidence_version'],2)
        self.assertEqual(raw[ASSESSMENT_KEY]['applicable_pair_count'],1)
        self.assertFalse(support_comparison_view('Z',changed.solution).evidence_issues)
        raw['extension']['nested'].append(2)
        self.assertEqual(result,before)

    def test_current_analysis_reads_certified_verdict_instead_of_rounded_minimum(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.support_comparison import ASSESSMENT_KEY, support_comparison_view
        result=self.new_result()
        # A below-threshold exact value can materialize to the float 500.
        evidence=result.search_diagnostics[ASSESSMENT_KEY]
        result.min_jack_distance=evidence['minimum_mm']=500.0
        boundary=evidence['boundary_records'][0]
        boundary.update(distance=500.0,valid=False)
        row=boundary['comparisons'][0]
        row.update(distance=500.0,valid=False)
        row['predicate'].update(verdict=False,method='refined',precision_digits=80,
            refined_value='499.999999999999999999999999999999999999')
        self.assertFalse(support_comparison_view('Z',result).evidence_issues)
        self.assertFalse(SupportPlanEditing.global_analysis(result).jack_distance_ok)

    def test_mixed_result_model_and_raw_diagnostics_roundtrip_do_not_alias(self):
        import tempfile
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.application.support_comparison import SEMANTICS_KEY, support_comparison_view
        from bracing_optimizer.algorithms.solver_search import SolverDiagnostics
        old=copy.deepcopy(self.old_cases()[0]['result_item'])
        legacy=copy.deepcopy(old)
        legacy['result']['search_diagnostics'].pop(SEMANTICS_KEY)
        new=ProjectResultModel.serialize_result_item('new',{'type':'support','result':self.new_result()})
        items=[legacy,old,new]
        for index,item in enumerate(items):
            item['id']=str(index)
            item['result']['search_diagnostics']['extension']={'nested':[{'index':index}]}
            item['result']['search_diagnostics'].update(solver_type='support',search_status='completed')
        payload={'last_calculated_time':'saved-time','best_solution':{'result_items':items}}
        before=copy.deepcopy(payload)
        model=ProjectResultModel.from_payload(payload)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'save-as.json'
            path.write_text(json.dumps(model.to_payload([]),ensure_ascii=False,allow_nan=False),encoding='utf-8')
            reopened=ProjectResultModel.from_payload(json.loads(path.read_text(encoding='utf-8')))
        self.assertEqual([support_comparison_view(k,v['result']).semantics.value for k,v in reopened.result_items.items()],
                         ['legacy-or-unknown','common-regions-v1','projected-spacing-v1'])
        for key,item in reopened.result_items.items():
            raw=item['result'].search_diagnostics
            SolverDiagnostics.from_dict(raw).to_dict()
            self.assertEqual(raw,before['best_solution']['result_items'][int(key)]['result']['search_diagnostics'])
            raw['extension']['nested'].append(2)
        self.assertEqual(payload,before)


class ProjectedPresentationAndExportTests(unittest.TestCase):
    def test_reopened_noop_displays_saved_pairs_without_geometry_or_solver(self):
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.support_comparison import saved_neighbor_checks
        for case in ProjectedSavedContractTests.old_cases():
            result=ProjectResultModel.deserialize_result_item(case['result_item'])['result']
            data=same_plane_project(**case['input'])
            if case['name']=='engineering-valid-v1':
                data.material_specs.append({'Usage':'支撐','Spec':'X'})
            editing=SupportPlanEditing(data,SupportInputBuilder())
            before=copy.deepcopy(result)
            with self.subTest(case=case['name']), patch.object(support,'evaluate_support_unit_pair',
                    side_effect=AssertionError('saved view invoked current evaluator')):
                outcome=editing.stage_edit(result,'S0',result.plans[0].pieces)
                self.assertFalse(outcome.changed)
                self.assertEqual(len(outcome.neighbor_checks),0 if case['name']=='single-unit' else 1)
                for row in outcome.neighbor_checks:
                    self.assertEqual(row['comparison_source'],'saved')
                    self.assertEqual(row['comparison_semantics'].value,'common-regions-v1')
                self.assertEqual(result,before)
        result=ProjectedSavedContractTests.new_result(shared=True)
        with patch.object(support,'evaluate_support_unit_pair',side_effect=AssertionError('recomputed')):
            checks=saved_neighbor_checks(result,'A-A')
        self.assertEqual(len(checks),1)
        self.assertEqual(len(checks[0]['comparisons']),4)
        self.assertEqual(checks[0]['comparison_semantics'].value,'projected-spacing-v1')

    def test_summary_distinguishes_saved_projected_v1_legacy_and_empty_pairs(self):
        from main import SupportInputApp
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.application.support_comparison import SEMANTICS_KEY
        new=ProjectedSavedContractTests.new_result()
        old=ProjectResultModel.deserialize_result_item(ProjectedSavedContractTests.old_cases()[0]['result_item'])['result']
        legacy=copy.deepcopy(old)
        legacy.search_diagnostics.pop(SEMANTICS_KEY)
        for result,is_new in ((new,True),(old,False),(legacy,False)):
            before=copy.deepcopy(result)
            text='\n'.join(SupportInputApp._format_support_global_analysis_lines(result))
            self.assertIn('不分區域' if is_new else '新投影間距規則未重算',text)
            self.assertIn('已保存判定' if is_new else '歷史保存值',text)
            self.assertEqual(result,before)
        zero=ProjectedSavedContractTests.new_result(zero=True)
        text='\n'.join(SupportInputApp._format_support_global_analysis_lines(zero))
        self.assertIn('無實際 Jack 配對',text)
        self.assertNotIn('無共同實際區域',text)

    def test_local_target_formatter_does_not_derive_a_common_region(self):
        from bracing_optimizer.application.support_comparison import format_local_targets
        data=model({'TargetJackRegions':[1]}, {'ColumnPositions':'3000','TargetJackRegions':[2]})
        contract=SupportInputBuilder().build_zone(data,'Z').adjacency_contract
        self.assertEqual(format_local_targets(contract),
            ('S0：1 支 Jack，局部目標 [1]','S1：1 支 Jack，局部目標 [2]'))

    def test_excel_and_dxf_mixed_sources_keep_existing_output_boundaries(self):
        import tempfile
        import ezdxf
        from openpyxl import load_workbook
        from bracing_optimizer.application.project_results import ProjectResultModel, MaterialDetailRow
        from bracing_optimizer.application.support_comparison import (
            export_support_provenance, SEMANTICS_KEY, ASSESSMENT_KEY,
            LEGACY_SOURCE_LABEL, COMMON_SOURCE_LABEL, PROJECTED_SOURCE_LABEL,
            PROJECTED_INCONSISTENT_SOURCE_LABEL,
        )
        from bracing_optimizer.infrastructure.excel_result_export import ExcelResultExporter
        from bracing_optimizer.infrastructure import dxf_result_export as dxf
        old=ProjectResultModel.deserialize_result_item(ProjectedSavedContractTests.old_cases()[0]['result_item'])['result']
        legacy=copy.deepcopy(old);legacy.search_diagnostics.pop(SEMANTICS_KEY)
        new=ProjectedSavedContractTests.new_result(shared=True)
        bad=copy.deepcopy(new);bad.search_diagnostics.pop(ASSESSMENT_KEY)
        sources=[legacy,old,new,bad]
        before=copy.deepcopy(sources)
        provenance=[export_support_provenance(str(i),str(i),result) for i,result in enumerate(sources)]
        labels=[LEGACY_SOURCE_LABEL,COMMON_SOURCE_LABEL,PROJECTED_SOURCE_LABEL,PROJECTED_INCONSISTENT_SOURCE_LABEL]
        rows=[MaterialDetailRow(str(i),'支撐',str(i),'Z',1,'jack','',600,
            valid=True,comparison_provenance=source) for i,source in enumerate(provenance)]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'mixed.xlsx'
            report=ExcelResultExporter().export(path,rows,[],project_name='mixed')
            book=load_workbook(path)
            try:
                sheet=book['材料明細']
                self.assertEqual([sheet.cell(i+5,13).value for i in range(4)],labels)
                self.assertTrue(all(sheet.cell(i+5,11).value=='合法' for i in range(4)))
                self.assertEqual(report.material_quantity,4)
            finally:
                book.close()
            for mode in dxf.DXFExportMode:
                plans=[dxf.MemberExportPlan(str(i),'strut',(dxf.ExportPiece('jack',600),),
                    result_id=str(i),valid=True,comparison_provenance=source) for i,source in enumerate(provenance)]
                bindings={('strut',str(i)):dxf.MemberBinding(str(i),'strut',(0,i*1000),(10000,i*1000)) for i in range(4)}
                document=dxf._new_clean_document(dxf.DXFExportOptions(),mode,plans)
                expected=dxf._draw_support_sources(document,plans,bindings)
                path=Path(folder)/(mode.value+'.dxf')
                document.saveas(path)
                reopened=ezdxf.readfile(path)
                dxf._validate_support_sources(reopened,expected)
                texts=list(reopened.modelspace().query('MTEXT'))
                self.assertEqual(len(texts),4)
                self.assertTrue(all(e.dxf.layer==dxf.RESULT_SUPPORT_LAYER for e in texts))
                self.assertTrue(all(e.dxf.style==dxf.SOURCE_TEXT_STYLE for e in texts))
                self.assertTrue(all(e.dxf.layer!=dxf.WARNING_INVALID_RESULT_LAYER for e in reopened.modelspace()))
                self.assertEqual(len(list(reopened.modelspace().query('INSERT DIMENSION'))),0)
        self.assertEqual(sources,before)
