"""Contracts for the unconnected, scope-proved CornerBrace finite core."""
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction
import gc
import math
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import weakref

import ezdxf

from dxf_import.corner_brace_recognition import CornerBraceSourceSegment
from dxf_import.corner_brace_visible_support import _RawFragment, _union_supports
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import (
    _Primitive, _GeometryGroup, _corner_brace_source_rows,
    _corner_brace_visible_support_from_group, _corner_brace_candidates_from_group,
)
from dxf_import.review_workflow import DXFReviewWorkflow


def scoped_group(lines, *, nested=False):
    document = ezdxf.new('R2010')
    document.layers.add('S-BEAM', color=3, lineweight=50)
    leaf = document.blocks.new('CORE')
    for line in lines:
        leaf.add_line((*line[0], 0.0), (*line[1], 0.0), dxfattribs={'layer':'0'})
    name = 'CORE'
    if nested:
        parent = document.blocks.new('PARENT')
        parent.add_blockref('CORE', (20, 30, 2), dxfattribs={'layer':'0'})
        name = 'PARENT'
    root = document.modelspace().add_blockref(name, (1000, 2000, 5) if nested else (0, 0, 0),
        dxfattribs={'layer':'S-BEAM', 'xscale':-2 if nested else 1, 'yscale':2 if nested else 1})
    importer = DXFImporter('unused.dxf')
    importer._document = document
    importer._source_fingerprint = 'F'*64
    workflow = DXFReviewWorkflow(importer, importer.file_path)
    contexts = workflow._corner_brace_scope_context({'S-BEAM':'corner_brace'}, ElevationContext(fresh=True), (), ())
    group, = importer._geometry_groups('corner_brace', 'S-BEAM', (root,), [], [],
                                      _scope_usages={'S-BEAM':'corner_brace'})
    return group, contexts


def bundle_for(lines):
    group, contexts = scoped_group(lines)
    bundle, reasons = _corner_brace_visible_support_from_group(group, contexts)
    if reasons:
        raise AssertionError(reasons)
    return bundle


class ExactSupportTests(unittest.TestCase):
    def test_all_closed_union_representations_preserve_raw_evidence(self):
        lines = (((0.,0.),(600.,0.)), ((600.,0.),(0.,0.)), ((100.,0.),(300.,0.)),
                 ((500.,0.),(800.,0.)), ((800.,0.),(900.,0.)))
        bundle = bundle_for(lines)
        self.assertEqual((((0.,0.),(900.,0.)),), tuple(s.line for s in bundle.supports))
        self.assertEqual(lines, tuple(f.line for f in bundle.raw))
        self.assertEqual(5, len({f.id for f in bundle.raw}))
        relations = {relation for support in bundle.supports for _,_,relation in support.relations}
        self.assertEqual({'reverse_duplicate','covered'}, relations)
        self.assertTrue(all(f.leaf.leaf_handle and f.leaf.instance_path and f.leaf.transform for f in bundle.raw))

    def test_duplicate_does_not_add_computation_geometry(self):
        line = ((-15.,20.), (60.,20.))
        bundle = bundle_for((line,line))
        self.assertEqual(1,len(bundle.supports))
        self.assertEqual(2,len(bundle.raw))
        self.assertTrue(all(kind=='duplicate' for _,_,kind in bundle.supports[0].relations))

    def test_any_positive_gap_is_preserved_including_subprecision(self):
        for gap in (math.ulp(75.),1e-8,0.5,50.):
            with self.subTest(gap=gap):
                bundle = bundle_for((((0.,0.),(75.,0.)), ((75.+gap,0.),(150.,0.))))
                self.assertEqual(2,len(bundle.supports))
                self.assertGreater(bundle.supports[1].start,bundle.supports[0].end)

    def test_near_collinear_is_not_exact_union(self):
        bundle = bundle_for((((0.,0.),(600.,0.)), ((100.,1e-8),(300.,1e-8))))
        self.assertEqual(2,len(bundle.supports))
        self.assertNotEqual(bundle.supports[0].line_key,bundle.supports[1].line_key)

    def test_exact_diagonal_vertical_and_adjacent_union(self):
        for lines, expected in (
            ((((0.,0.),(75.,75.)),((75.,75.),(150.,150.))), ((0.,0.),(150.,150.))),
            ((((12.,300.),(12.,100.)),((12.,0.),(12.,100.))), ((12.,0.),(12.,300.))),
        ):
            with self.subTest(expected=expected):
                support, = bundle_for(lines).supports
                self.assertEqual(expected,support.line)
                self.assertEqual(Fraction(math.dist(*expected)**2).limit_denominator(),support.squared_length)

    def test_atomic_coverage_never_promotes_short_fragment_to_carrier(self):
        bundle = bundle_for((((0.,0.),(600.,0.)),((100.,0.),(300.,0.))))
        support, = bundle.supports
        self.assertEqual([(0,100,(0,)),(100,300,(0,1)),(300,600,(0,))],
            [(a.start,a.end,a.raw_indices) for a in support.atoms])
        self.assertEqual((0,),support.covered_by(Fraction(400),Fraction(500)))
        self.assertEqual((0,1),support.covered_by(Fraction(150),Fraction(200)))
        self.assertEqual((0,1),dict(support.endpoint_coverage)[Fraction(100)])
        self.assertEqual((0,),dict(support.endpoint_coverage)[Fraction(600)])

    def test_adjacent_handles_cover_only_their_own_interval(self):
        bundle = bundle_for((((0.,0.),(75.,0.)),((75.,0.),(150.,0.))))
        support, = bundle.supports
        self.assertEqual((0,),support.covered_by(Fraction(0),Fraction(75)))
        self.assertEqual((1,),support.covered_by(Fraction(75),Fraction(150)))
        self.assertEqual((0,1),dict(support.endpoint_coverage)[Fraction(75)])
        self.assertNotEqual(bundle.raw[0].leaf.leaf_handle,bundle.raw[1].leaf.leaf_handle)

    def test_raw_zeros_orientation_order_and_ids_are_preserved(self):
        lines=(((600.,-0.),(0.,0.)),((100.,0.),(300.,-0.)))
        group,contexts=scoped_group(lines)
        # The contract starts at existing expanded WCS primitives, not before
        # ezdxf's own transform arithmetic. Supply both zero bit patterns there.
        for primitive,line in zip(group.primitives,lines):
            primitive.points=list(line)
        bundle,reasons=_corner_brace_visible_support_from_group(group,contexts)
        self.assertEqual((),reasons)
        self.assertEqual(lines,tuple(f.line for f in bundle.raw))
        self.assertEqual('8000000000000000',bundle.raw[0].binary64[0][1])
        self.assertEqual(((0,0),(1,0)),tuple(f.order for f in bundle.raw))
        self.assertTrue(all(f.id==f'{f.source_handle}:{i}:0' for i,f in enumerate(bundle.raw)))
        self.assertEqual((((0.,0.),(600.,0.)),),tuple(s.line for s in bundle.supports))

    def test_permutation_reversal_and_covered_do_not_change_support_geometry(self):
        group,contexts=scoped_group((((0.,0.),(600.,0.)),((100.,0.),(300.,0.)),((0.,300.),(600.,300.))))
        before,_=_corner_brace_visible_support_from_group(group,contexts)
        group.primitives.reverse()
        for primitive in group.primitives:
            primitive.points.reverse()
        after,_=_corner_brace_visible_support_from_group(group,contexts)
        self.assertEqual(tuple(s.geometry_key for s in before.supports),tuple(s.geometry_key for s in after.supports))
        self.assertNotEqual(tuple(f.line for f in before.raw),tuple(f.line for f in after.raw))

    def test_branch_remains_visible_but_covered_markers_are_not_computation_edges(self):
        bundle=bundle_for((((0.,0.),(600.,0.)),((100.,0.),(300.,0.)),((250.,0.),(250.,200.))))
        self.assertEqual(2,len(bundle.supports))
        self.assertIn(((0.,0.),(600.,0.)),tuple(s.line for s in bundle.supports))
        self.assertIn(((250.,0.),(250.,200.)),tuple(s.line for s in bundle.supports))
        self.assertGreater(sum(len(s.atoms) for s in bundle.supports),len(bundle.supports))

    def test_nested_reflection_retains_real_leaf_path_transform_and_wcs_bits(self):
        group,contexts=scoped_group((((0.,0.),(600.,0.)),((100.,0.),(300.,0.))),nested=True)
        original=tuple(tuple(p.points) for p in group.primitives)
        bundle,reasons=_corner_brace_visible_support_from_group(group,contexts)
        self.assertEqual((),reasons)
        self.assertEqual(original,tuple(f.line for f in bundle.raw))
        self.assertTrue(all(len(f.leaf.instance_path)==3 and len(f.leaf.transform)==16 for f in bundle.raw))
        self.assertTrue(all(f.leaf.world_z==(7.,7.) for f in bundle.raw))

    def test_no_mutable_alias_lifetime_or_cross_operation_state(self):
        group,contexts=scoped_group((((0.,0.),(600.,0.)),))
        bundle,_=_corner_brace_visible_support_from_group(group,contexts)
        with self.assertRaises(FrozenInstanceError):
            bundle.root_key='changed'
        with self.assertRaises(TypeError):
            replace(bundle,supports=list(bundle.supports))
        before=bundle.raw[0].binary64
        group.primitives[0].points[0]=(50.,50.)
        self.assertEqual(before,bundle.raw[0].binary64)
        ref=weakref.ref(bundle)
        del bundle
        gc.collect()
        self.assertIsNone(ref())
        self.assertFalse(any(name in globals() for name in ('CACHE','_cache','_bundle_cache')))


class CoreScopeAndLegacyTests(unittest.TestCase):
    def test_proof_missing_protected_excluded_pending_unknown_and_mismatch_reject_whole_root(self):
        group,contexts=scoped_group((((0.,0.),(600.,0.)),))
        for current in (None,(),(replace(contexts[0],authority='protected'),),
                        (replace(contexts[0],authority='unknown'),),
                        (replace(contexts[0],activity='excluded'),),
                        (replace(contexts[0],target_owners=('pending',)),),
                        (replace(contexts[0],root_key='corner_brace:OTHER'),)):
            with self.subTest(current=current):
                bundle,reasons=_corner_brace_visible_support_from_group(group,current)
                self.assertIsNone(bundle)
                self.assertTrue(reasons)

    def test_one_missing_or_different_scope_leaf_prevents_partial_bundle(self):
        for field,value in (('scope_evidence',None),('style','different')):
            group,contexts=scoped_group((((0.,0.),(600.,0.)),((0.,300.),(600.,300.))))
            if field=='scope_evidence':
                group.primitives[1].scope_evidence=None
            else:
                group.primitives[1].scope_evidence=replace(group.primitives[1].scope_evidence,visible=False)
            bundle,reasons=_corner_brace_visible_support_from_group(group,contexts)
            self.assertIsNone(bundle)
            self.assertTrue(reasons)

    def test_nonfinite_zero_and_unsupported_sublegacy_edge_reject_not_partially_skip(self):
        for line in (((0.,0.),(0.,0.)),((math.inf,0.),(1.,0.)),((math.nan,0.),(1.,0.)),((0.,0.),(1e-12,0.))):
            group,contexts=scoped_group((((0.,0.),(600.,0.)),((0.,300.),(600.,300.))))
            group.primitives[1].points=list(line)
            bundle,reasons=_corner_brace_visible_support_from_group(group,contexts)
            self.assertIsNone(bundle)
            self.assertEqual(('unsupported_finite_input',),reasons)

    def test_unexpected_union_exception_is_never_converted_to_fallback(self):
        group,contexts=scoped_group((((0.,0.),(600.,0.)),))
        with patch('dxf_import.corner_brace_visible_support._union_supports',side_effect=RuntimeError('union failure')):
            with self.assertRaisesRegex(RuntimeError,'union failure'):
                _corner_brace_visible_support_from_group(group,contexts)

    def test_original_source_rows_keep_exact_ids_filter_order_and_raw_direction(self):
        primitive=_Primitive([(600.,-0.),(0.,0.),(0.,0.),(0.,300.)],True,'LWPOLYLINE','AB')
        group=_GeometryGroup('corner_brace:AB','corner_brace','S-BEAM',[primitive],{'AB'},set(),[])
        rows=_corner_brace_source_rows(group)
        self.assertEqual(('AB:0:0','AB:0:1','AB:0:2'),tuple(row[0].id for row in rows))
        self.assertEqual((((0.,0.),(600.,-0.)),((0.,0.),(0.,300.)),((0.,300.),(600.,-0.))),tuple(row[0].line for row in rows))
        self.assertEqual(((600.,-0.),(0.,0.)),rows[0][-1])
        self.assertEqual('8000000000000000',struct.pack('>d',rows[0][-1][0][1]).hex())

    def test_formal_candidate_route_does_not_call_canonical_input_builder(self):
        group,_=scoped_group((((0.,0.),(600.,0.)),))
        with (patch('dxf_import.recognition._corner_brace_visible_support_from_group',side_effect=AssertionError('activated')) as canonical,
             patch('dxf_import.recognition.build_corner_brace_body_hypotheses',return_value=()),
             patch('dxf_import.recognition.classify_corner_brace_end_plates',return_value=SimpleNamespace(retained_bodies=())),
             patch('dxf_import.recognition.select_corner_brace_body_outcome',return_value=((),False))):
            _corner_brace_candidates_from_group(group,GeometryTolerances())
        canonical.assert_not_called()


if __name__=='__main__':
    unittest.main()
