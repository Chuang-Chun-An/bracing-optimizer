from tests.elevation_fixtures import same_plane_project
import math
import json
from pathlib import Path
from dataclasses import asdict
import unittest
from decimal import Decimal
from fractions import Fraction
from unittest.mock import patch

from bracing_optimizer.domain.support_adjacency import build_axis_fact
from bracing_optimizer.domain.project_domain import LineSegment, Point
from bracing_optimizer.domain.support_common_regions import (
    build_longitudinal_frame, SupportCommonRegionError, expression_value,
)
from bracing_optimizer.domain.support_projection_numeric import (
    expression, square_root, certified_compare, compare_projected_spacing,
    classify_projected_overlap, SupportProjectionNumericPolicy,
)
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, SolverInputBuildError
from bracing_optimizer.algorithms import support


def axis(member,start,end):
    return build_axis_fact(member,LineSegment(Point(*start),Point(*end)))


class ProjectionNumericTests(unittest.TestCase):
    def test_allowed_angle_uses_actual_dot_projection_without_length_scaling(self):
        angle=math.radians(5)
        frame=build_longitudinal_frame((axis('A',(0,0),(10000,0)),
            axis('B',(0,1000),(10000*math.cos(angle),1000+10000*math.sin(angle)))))
        outcome=compare_projected_spacing(frame.axis('A').at(500),frame.axis('A').at(0))
        self.assertFalse(outcome.verdict)
        self.assertAlmostEqual(outcome.materialized_value,500*math.cos(angle/2),places=10)

    def test_engineering_boundaries_are_exact(self):
        for distance,expected in ((499.9,False),(500,True),(500.1,True)):
            self.assertEqual(compare_projected_spacing(expression(distance),expression(0)).verdict,expected)
        for length,expected in ((-1,False),(0,False),(1e-15,True)):
            self.assertEqual(classify_projected_overlap(expression(0),expression(length)).verdict,expected)

    def test_naive_normalization_roundoff_does_not_reject_exact_500(self):
        frame=build_longitudinal_frame((axis("A",(0,0),(10000,10000)),axis("B",(-1000,1000),(9000,11000))))
        scale=(1/math.hypot(1,1))**2*2
        self.assertLess(scale*500,500)
        result=compare_projected_spacing(frame.axis("A").at(500),frame.axis("A").at(0))
        self.assertTrue(result.verdict)
        self.assertEqual(result.method,"exact-identity")
        self.assertEqual(result.materialized_value,500)

    def test_full_expression_refines_and_certifies_both_sides(self):
        root=square_root(expression(2))
        for adjustment,expected in ((1,True),(-1,False)):
            exact=expression(Fraction(500)+Fraction(adjustment,10**60))
            # Algebraically equal irrational terms cancel before certification.
            result=certified_compare(root+exact-root,500)
            self.assertEqual(result.verdict,expected)
        result=certified_compare(root*expression(353.5533905932738),500)
        self.assertTrue(result.verdict)
        self.assertEqual(result.method,"refined")
        self.assertGreater(result.precision_digits,0)

    def test_stable_decimal_is_not_a_certificate(self):
        def uncertain(node,digits):
            return (Decimal('499.999999999999999999'),Decimal('500.000000000000000001')) if digits else (499.999999999,500.000000001)
        with patch('bracing_optimizer.domain.support_projection_numeric.evaluate_interval',side_effect=uncertain):
            result=SupportProjectionNumericPolicy().compare(square_root(expression(2))*expression(353.5),500)
        self.assertIsNone(result.verdict)
        self.assertEqual(result.method,"indeterminate")
        self.assertEqual(result.precision_digits,320)

    def test_source_rebasing_and_reordering_are_stable(self):
        for shift in (0,10**12):
            axes=(axis('A',(shift,shift),(shift+10000,shift)),axis('B',(shift+100,shift+1000),(shift+10100,shift+1000)))
            first=build_longitudinal_frame(axes)
            second=build_longitudinal_frame(tuple(reversed(axes)))
            self.assertEqual(first,second)
            self.assertEqual(compare_projected_spacing(first.axis('A').at(5500),first.axis('B').at(4900)).materialized_value,500)


class CommonOverlapTests(unittest.TestCase):
    def test_long_short_axes_project_without_an_overlap_contract(self):
        frame=build_longitudinal_frame((axis('A',(0,0),(12000,0)),axis('B',(4000,1000),(10000,1000))))
        self.assertFalse(hasattr(frame,'overlap_lower'))
        self.assertEqual(expression_value(frame.axis('B').at(0)),4000)
        self.assertEqual(expression_value(frame.axis('A').at(3500)),3500)

    def test_endpoint_contact_and_chain_overlap_are_projectable(self):
        for axes in ((axis('A',(0,0),(5000,0)),axis('B',(5000,1000),(10000,1000))),
                     (axis('A',(0,0),(5000,0)),axis('B',(4000,1000),(9000,1000)),axis('C',(8000,2000),(12000,2000)))):
            frame=build_longitudinal_frame(axes)
            self.assertEqual(len(frame.axes),len(axes))
            self.assertEqual(expression_value(frame.axis('B').at(0)),axes[1].axis.start.x)

    def test_mixed_direction_fails_but_all_reverse_is_allowed(self):
        with self.assertRaises(SupportCommonRegionError):
            build_longitudinal_frame((axis('A',(0,0),(10000,0)),axis('B',(10000,1000),(0,1000))))
        frame=build_longitudinal_frame((axis('A',(10000,0),(0,0)),axis('B',(10000,1000),(0,1000))))
        self.assertEqual(len(frame.axes),2)
        self.assertLess(expression_value(frame.direction[0]),0)

    def test_single_axis_does_not_need_an_overlap_predicate(self):
        frame=build_longitudinal_frame((axis('A',(0,0),(10000,0)),))
        self.assertEqual(expression_value(frame.axis('A').at(4300)),4300)
        self.assertFalse(hasattr(frame,'overlap_outcome'))


def model(*rows):
    return same_plane_project(struts=[{
        'StrutID':f'S{i}', 'Zoning':'Z', 'StartX':0,'StartY':i*1000,'EndX':12000,'EndY':i*1000,
        'JackCount':1,'TargetJackRegions':[1],**row,
    } for i,row in enumerate(rows)])


class CommonColumnAndTargetTests(unittest.TestCase):
    def test_long_local_second_and_short_local_first_are_independent_targets(self):
        data=model({'ColumnPositions':'3000,6000','TargetJackRegions':[2]},
                   {'StartX':4000,'EndX':10000,'ColumnPositions':'2000','TargetJackRegions':[1]})
        before=data.to_case_data()
        result=SupportInputBuilder().build_zone(data,'Z')
        self.assertEqual([unit.configs[0].target_jack_regions for unit in result.units],[(2,),(1,)])
        self.assertFalse(hasattr(result.adjacency_contract,'target_mappings'))
        self.assertEqual(data.to_case_data(),before)

    def test_close_columns_stay_local_without_median_or_boundary_snapping(self):
        data=model({'ColumnPositions':'3000','TargetJackRegions':[2]},
                   {'ColumnPositions':'3000.8','TargetJackRegions':[2]})
        result=SupportInputBuilder().build_zone(data,'Z')
        self.assertEqual([cfg.pile_centers for cfg in result.configs],[[3000],[3001]])
        self.assertEqual([support.get_jack_region_id(3000.2,cfg.pile_centers) for cfg in result.configs],[2,1])
        self.assertFalse(hasattr(result.adjacency_contract,'common_regions'))

    def test_one_mm_column_matching_no_longer_changes_group_admission(self):
        for delta in (.999,1,1.001):
            result=SupportInputBuilder().build_geometry_zone(model({'ColumnPositions':'3000'},
                {'ColumnPositions':str(3000+delta)}),'Z')
            self.assertEqual(len(result.units),2)
            self.assertEqual([cfg.pile_centers for cfg in result.configs],[[3000],[round(3000+delta)]])

    def test_chained_alignment_is_not_an_auto_or_manual_geometry_gate(self):
        data=model({'ColumnPositions':'3000'},{'ColumnPositions':'3000.75'},{'ColumnPositions':'3001.5'})
        for method in ('build_zone','build_geometry_zone'):
            result=getattr(SupportInputBuilder(),method)(data,'Z')
            self.assertEqual([cfg.pile_centers for cfg in result.configs],[[3000],[3001],[3002]])

    def test_internal_missing_column_keeps_local_targets_in_auto_and_manual(self):
        data=model({'ColumnPositions':'3000,6000,9000','TargetJackRegions':[2]},
                   {'ColumnPositions':'3000,9000','TargetJackRegions':[2]})
        result=SupportInputBuilder().build_zone(data,'Z')
        self.assertEqual([cfg.pile_centers for cfg in result.configs],[[3000,6000,9000],[3000,9000]])
        self.assertEqual(result,SupportInputBuilder().build_geometry_zone(data,'Z'))

    def test_shared_columns_remain_merged_locally_but_not_projected_to_virtual_points(self):
        data=model({'ColumnPositions':'3000','SharedLayoutGroup':'G','TargetJackRegions':[2],'EndX':10000},
                   {'StartX':100,'EndX':10100,'ColumnPositions':'2900','SharedLayoutGroup':'G','TargetJackRegions':[2]})
        geometry=SupportInputBuilder().build_geometry_zone(data,'Z')
        self.assertEqual([cfg.pile_centers for cfg in geometry.configs],[[2900,3000]]*2)
        self.assertEqual(geometry,SupportInputBuilder().build_zone(data,'Z'))
        frame=geometry.adjacency_contract.common_frame
        self.assertEqual([expression_value(frame.axis(member).at(4300)) for member in ('S0','S1')],[4300,4400])

    def test_merged_boundary_with_multiple_old_planes_does_not_reject_targets(self):
        data=model({'ColumnPositions':'3000','SharedLayoutGroup':'G','TargetJackRegions':[2],'EndX':10000},
                   {'StartX':100,'EndX':10100,'ColumnPositions':'3000','SharedLayoutGroup':'G','TargetJackRegions':[2]})
        geometry=SupportInputBuilder().build_geometry_zone(data,'Z')
        self.assertEqual([cfg.pile_centers for cfg in geometry.configs],[[3000]]*2)
        self.assertEqual(geometry,SupportInputBuilder().build_zone(data,'Z'))
        self.assertEqual([cfg.target_jack_regions for cfg in geometry.configs],[(2,)]*2)

    def test_shared_dedup_exactly_preserves_existing_local_policy(self):
        data=model({'ColumnPositions':'8000.1','SharedLayoutGroup':'G'},
                   {'ColumnPositions':'8000.7,8002.1','SharedLayoutGroup':'G'})
        result=SupportInputBuilder().build_geometry_zone(data,'Z')
        self.assertEqual([c.pile_centers for c in result.configs],[[8000,8002]]*2)
        self.assertEqual([row['ColumnPositions'] for row in data.struts],['8000.1','8000.7,8002.1'])
        self.assertFalse(hasattr(result.adjacency_contract,'common_regions'))

    def test_long_lane_source_does_not_require_a_short_lane_column(self):
        data=model({'EndX':10000,'ColumnPositions':'10000','SharedLayoutGroup':'G'},
                   {'EndX':9998,'SharedLayoutGroup':'G'})
        result=SupportInputBuilder().build_zone(data,'Z')
        self.assertEqual([cfg.pile_centers for cfg in result.configs],[[10000]]*2)
        self.assertEqual([cfg.total_length for cfg in result.configs],[10000,9998])

    def test_independent_targets_keep_multiplicity_without_maximum_subset_gate(self):
        for full in ([2,3],[2,2]):
            data=model({'ColumnPositions':'3000,6000','JackCount':2,'TargetJackRegions':full},
                       {'ColumnPositions':'3000,6000','TargetJackRegions':[2]})
            self.assertEqual(SupportInputBuilder().build_zone(data,'Z').units[0].configs[0].target_jack_regions,tuple(full))
        for targets in (([1],[2]),([2,2],[2,3])):
            data=model(*[{'ColumnPositions':'3000,6000','JackCount':len(t),'TargetJackRegions':t} for t in targets])
            result=SupportInputBuilder().build_zone(data,'Z')
            self.assertEqual([cfg.target_jack_regions for cfg in result.configs],[tuple(t) for t in targets])

    def test_shared_is_one_unit_and_reordering_keeps_the_contract(self):
        data=model({'SharedLayoutGroup':'G','ColumnPositions':'3000,6000','JackCount':2,'TargetJackRegions':[2,3]},
                   {'SharedLayoutGroup':'G','ColumnPositions':'3000,6000','JackCount':2,'TargetJackRegions':[2,3]},
                   {'ColumnPositions':'3000,6000','TargetJackRegions':[2]})
        first=SupportInputBuilder().build_zone(data,'Z')
        data.struts.reverse()
        second=SupportInputBuilder().build_zone(data,'Z')
        self.assertEqual(first,second)
        self.assertEqual(len(first.units),2)


class PhysicalCommonComparisonTests(unittest.TestCase):
    """Projection/spacing fixtures, not claims of complete material legality."""
    @staticmethod
    def plan(member,center,group=''):
        return support.SupportPlan(support_id=member,pieces=[('steel',4000),('jack',600)],joints=[],gap=0,
            jack_placements=(support.JackPlacement(1,center,1),),score=0,valid=True,shared_layout_group=group)

    def test_shared_B_keeps_both_actual_positions_and_real_minimum(self):
        data=model({'StrutID':'A','SharedLayoutGroup':'G','EndX':10000},
                   {'StrutID':'B','SharedLayoutGroup':'G','StartX':100,'EndX':10100},
                   {'StrutID':'C','ColumnPositions':'4350','EndX':10000})
        common=SupportInputBuilder().build_geometry_zone(data,'Z').adjacency_contract.common_frame
        shared=support.assemble_support_unit_candidates('G',{'A':[self.plan('A',4300,'G')],
            'B':[self.plan('B',4300,'G')]},require_shared_layout=True,common_frame=common)[0]
        self.assertEqual([(f.member_id,f.common_center) for f in shared.comparison_facts],
            [('A',4300),('B',4400)])
        for center,expected,valid in ((6300,1900,True),(4850,450,False)):
            other=support.assemble_support_unit_candidates('C',{'C':[self.plan('C',center)]},
                require_shared_layout=False,common_frame=common)[0]
            result=support.evaluate_support_unit_pair(shared,other)
            self.assertEqual(result.distance,expected)
            self.assertEqual(result.valid,valid)
            self.assertEqual([(p.first_member_id,p.second_member_id) for p in result.comparisons],[('A','C'),('B','C')])
            self.assertEqual(len(shared.plans),2)

    def test_shared_shared_is_one_boundary_with_four_physical_pairs(self):
        data=model({'StrutID':'A','SharedLayoutGroup':'G'}, {'StrutID':'B','SharedLayoutGroup':'G'},
                   {'StrutID':'C','SharedLayoutGroup':'H'}, {'StrutID':'D','SharedLayoutGroup':'H'})
        common=SupportInputBuilder().build_geometry_zone(data,'Z').adjacency_contract.common_frame
        units=[]
        for group,members,center in (('G',('A','B'),4300),('H',('C','D'),4800)):
            units.extend(support.assemble_support_unit_candidates(group,
                {m:[self.plan(m,center,group)] for m in members},require_shared_layout=True,common_frame=common))
        result=support.evaluate_support_unit_pair(*units)
        self.assertEqual(len(result.comparisons),4)
        self.assertEqual(result.distance,500)
        self.assertTrue(result.valid)
        self.assertEqual(result.region_penalty,0)
        self.assertEqual(len({(p.first_member_id,p.second_member_id) for p in result.comparisons}),4)

    def test_missing_common_contract_never_falls_back_to_raw_local_stations(self):
        left=support.assemble_support_unit_candidates('A',{'A':[self.plan('A',4300)]},require_shared_layout=False)[0]
        right=support.assemble_support_unit_candidates('B',{'B':[self.plan('B',4800)]},require_shared_layout=False)[0]
        with self.assertRaises(support.SupportUnitAssemblyError) as caught:
            support.evaluate_support_unit_pair(left,right)
        self.assertEqual(caught.exception.code,'COMMON_COMPARISON_CONTRACT_MISSING')

    def test_second_local_jack_invariant_still_fails_before_projection(self):
        from dataclasses import replace
        first=self.plan('A',4300,'G')
        second=self.plan('B',4300,'G')
        first.jack_placements += (support.JackPlacement(3,9000,1),)
        second.jack_placements += (support.JackPlacement(3,9001,1),)
        common=SupportInputBuilder().build_geometry_zone(model({'StrutID':'A','SharedLayoutGroup':'G'},
            {'StrutID':'B','SharedLayoutGroup':'G'}),'Z').adjacency_contract.common_frame
        with self.assertRaises(support.SupportUnitAssemblyError) as caught:
            support.assemble_support_unit_candidates('G',{'A':[first],'B':[second]},require_shared_layout=True,common_frame=common)
        self.assertEqual(caught.exception.code,'SHARED_JACK_INVARIANT_VIOLATION')

    def test_complete_legal_long_short_mixed_count_layouts_match_small_oracle(self):
        import itertools
        data=model({'StrutID':'LONG','EndX':16280,'ColumnPositions':'8000','JackCount':2,
                    'TargetJackRegions':[1,2],'material_spec':'X'},
                   {'StrutID':'SHORT','StartX':4000,'EndX':16280,'ColumnPositions':'4000',
                    'TargetJackRegions':[2],'material_spec':'X'})
        data.inventory=[{'Spec':'X','Usage':'支撐','Length':length,'Qty':99} for length in (4000,5000,5500,6000,7000)]
        data.material_specs.append({'Spec':'X','Usage':'支撐'})
        zone=SupportInputBuilder().build_zone(data,'Z')
        pieces={
            'LONG':[[('steel',4000),('jack',600),('steel',7000),('jack',600),('steel',4000)],
                    [('steel',6000),('jack',600),('steel',5000),('jack',600),('steel',4000)]],
            'SHORT':[[('steel',6000),('jack',600),('shim',100),('steel',5500)],
                     [('steel',5500),('jack',600),('shim',100),('steel',6000)]],
        }
        candidates=[]
        for unit in zone.units:
            cfg=unit.configs[0]
            plans=[support.evaluate_single_support(cfg,layout) for layout in pieces[cfg.support_id]]
            self.assertTrue(all(plan.valid for plan in plans),[plan.reason for plan in plans])
            candidates.append(support.assemble_support_unit_candidates(unit.unit_id,{cfg.support_id:plans},
                require_shared_layout=False,common_frame=zone.adjacency_contract.common_frame))
        oracle=[]
        for first,second in itertools.product(*candidates):
            # Independent actual-position oracle includes LONG's two Jacks.
            distances=[abs(placement.center-(4000+second.plans[0].jack_placements[0].center))
                       for placement in first.plans[0].jack_placements]
            self.assertEqual(len(support.evaluate_support_unit_pair(first,second).comparisons),2)
            if min(distances)>=500:
                oracle.append((sum(plan.score for unit in (first,second) for plan in unit.plans),min(distances)))
        self.assertTrue(oracle)
        solution=support.build_global_solution(candidates,beam_width=100,material_ratio_weight=0,
            material_concentration_weight=0)
        self.assertTrue(solution.valid)
        self.assertEqual(solution.total_score,min(score for score,_ in oracle))
        self.assertIn(solution.min_jack_distance,[distance for score,distance in oracle if score==solution.total_score])


class CommonLocalBaselineTests(unittest.TestCase):
    def test_empty_nonempty_single_dual_and_shared_local_candidates_are_exact(self):
        from bracing_optimizer.domain.support_required_joints import required_joints_from_data
        def config(data):
            fields=dict(data)
            fields['required_joints']=required_joints_from_data(fields['required_joints'])
            fields['required_joint_contexts']=tuple(config(item) for item in fields['required_joint_contexts'])
            return support.SupportConfig(**fields)
        cases=json.loads((Path(__file__).parent/'fixtures/support_common_regions_baseline.json').read_text(encoding='utf-8'))
        for case in cases:
            cfg=config(case['config'])
            with self.subTest(count=cfg.jack_count,shared=cfg.shared_layout_group,required=cfg.required_joints):
                candidates=support.generate_single_support_candidates(cfg)
                actual=json.loads(json.dumps([asdict(plan) for plan in candidates]))
                self.assertEqual(actual,case['candidates'])
