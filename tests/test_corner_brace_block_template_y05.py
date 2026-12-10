"""Actual official corpus: templates versus unchanged complete-route oracle.

No saved reference, raw DXF, golden or pre-template ledger is rewritten.
"""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from tests.current_y05_corner_brace_baseline import (
    current_y05_corner_brace_projection, original_full_y05_corner_brace_projection)
from tests.corner_brace_template_acceptance import template_difference, within_template_budget


def objects(value):
    if isinstance(value,dict):return SimpleNamespace(**{k:objects(v) for k,v in value.items()})
    if isinstance(value,list):return tuple(objects(v) for v in value)
    return value


class CurrentY05BlockTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original=_CornerBraceRecognitionOperation.record
        def capture(destination):
            def record(operation,route):
                original(operation,route)
                if route.computation is None or route.bundle is None:return
                assessment=getattr(route.computation,'assessment',None)
                geometry=route.deferred.geometry
                destination[route.root]={
                    'mode':route.template_mode,'reason':route.template_reason,
                    'body_count':len(geometry.bodies),'pair_count':len(geometry.pairs),
                    'track_count':len(geometry.tracks),
                    'raw':tuple((r.id,r.source_handle,r.order,r.binary64,r.leaf) for r in route.bundle.raw),
                    'sources':route.computation.sources,
                    'ownership_executed':assessment is not None,
                    'contours':assessment.contour_count if assessment is not None else None,
                    'coordinate_ambiguity':assessment.coordinate_ambiguity if assessment is not None else None,
                    'components':(tuple((c.status,c.reasons,len(c.body_signatures))
                        for c in assessment.components) if assessment is not None else None),
                    'suppressed_count':len(assessment.suppressed_body_signatures) if assessment is not None else None,
                    'retained_count':len(assessment.retained_bodies) if assessment is not None else None,
                    'cuts':route.computation.terminal_cuts,
                    'ranking_computed':route.body_ranking is not None,
                }
            return record
        cls.original_roots={};cls.current_roots={}
        with patch.object(_CornerBraceRecognitionOperation,'record',capture(cls.original_roots)):
            cls.original=original_full_y05_corner_brace_projection()
        with patch.object(_CornerBraceRecognitionOperation,'record',capture(cls.current_roots)):
            cls.current=current_y05_corner_brace_projection()

    def test_actual_computation_ledger_does_not_invent_the_old_hypotheses(self):
        from collections import Counter
        self.assertEqual(602,self.original['counts']['structured_bodies'])
        self.assertEqual(264,self.current['counts']['structured_bodies'])
        self.assertEqual(264,self.current['counts']['admission_evidence'])
        self.assertEqual(Counter(prototype=8,template=67,fallback=1),
            Counter(r['mode'] for r in self.current_roots.values()))
        for root,row in self.current_roots.items():
            if row['mode']=='template':
                self.assertEqual((2,0,1,False),(row['track_count'],row['pair_count'],
                    row['body_count'],row['ranking_computed']))
            else:
                self.assertTrue(row['ranking_computed'])
                self.assertEqual(self.original_roots[root]['body_count'],row['body_count'])

    def test_all_formals_have_same_sources_relationships_order_and_approved_measurement(self):
        self.assertEqual(76,self.current['counts']['formal_corner_braces'])
        self.assertEqual(76,self.current['counts']['relationship_assessments'])
        self.assertEqual(76,self.current['counts']['contact_positions'])
        old_admissions={a['body_signature']:objects(a) for a in self.original['admission_evidence']}
        new_admissions={a['body_signature']:objects(a) for a in self.current['admission_evidence']}
        for old,new in zip(self.original['formal_corner_braces'],self.current['formal_corner_braces']):
            root=new['body_geometry_evidence']['group_key']
            with self.subTest(root=root):
                self.assertEqual((old['id'],old['source_handles']),(new['id'],new['source_handles']))
                old_body=objects(old['body_geometry_evidence']);body=objects(new['body_geometry_evidence'])
                difference=template_difference(old_body,body,old_admissions[old_body.signature],
                    new_admissions[body.signature])
                self.assertTrue(within_template_budget(difference),difference)
                if self.current_roots[root]['mode']!='template':
                    self.assertEqual(old,new)

    def test_all_raw_finite_sources_and_actual_ownership_or_explicit_skip_remain(self):
        self.assertEqual(self.original_roots.keys(),self.current_roots.keys())
        for root,row in self.current_roots.items():
            with self.subTest(root=root):
                old=self.original_roots[root]
                for key in ('raw','sources'):
                    self.assertEqual(old[key],row[key],key)
                if row['ownership_executed']:
                    for key in ('contours','coordinate_ambiguity','components',
                                'suppressed_count','retained_count'):
                        self.assertEqual(old[key],row[key],key)
                else:
                    self.assertEqual('template',row['mode'])
                    for key in ('contours','coordinate_ambiguity','components',
                                'suppressed_count','retained_count'):
                        self.assertIsNone(row[key],key)
                    self.assertEqual(row['body_count'],len(row['cuts']))
        self.assertEqual(self.original['diagnostics'],self.current['diagnostics'])
        self.assertEqual([],self.current['diagnostics'])


if __name__=='__main__':unittest.main()
