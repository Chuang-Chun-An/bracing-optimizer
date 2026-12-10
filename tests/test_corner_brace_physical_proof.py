"""Negative controls for test-only proof namespace resolution."""
from copy import deepcopy
from fractions import Fraction
import unittest

from tests.corner_brace_physical_proof import _ProofNamespace


def namespace():
    long=((0.,0.),(600.,0.));short=((100.,0.),(200.,0.))
    data={'root':'corner_brace:SYN','root_handles':['SYN'],
        'originals':[{'id':'raw-long','source_handle':'SYN','line':long},
                     {'id':'raw-short','source_handle':'SYN','line':short}],
        'computation_lines':[long]}
    sources=[{'id':'old-long','source_handle':'SYN','line':long},
             {'id':'new-long','source_handle':'SYN','line':long},
             {'id':'short','source_handle':'SYN','line':short},
             {'id':'left','source_handle':'SYN','line':((0.,0.),(50.,0.))},
             {'id':'right','source_handle':'SYN','line':((500.,0.),(600.,0.))}]
    return data,sources


class PhysicalProofNamespaceTests(unittest.TestCase):
    def test_same_coverage_different_namespace_equals_without_string_pairing(self):
        data,sources=namespace();p=_ProofNamespace(data,sources,{})
        self.assertEqual(p.source_reference('old-long','outline'),p.source_reference('new-long','outline'))
        self.assertNotEqual(p.source_reference('left','outline'),p.source_reference('right','outline'))
        self.assertNotEqual(p.source_reference('short','outline'),p.source_reference('old-long','outline'))
        self.assertNotEqual(p.source_reference('old-long','outline'),p.source_reference('old-long','terminal'))

    def test_missing_source_mapping_is_never_inferred_from_geometry(self):
        data,sources=namespace();p=_ProofNamespace(data,sources,{})
        with self.assertRaisesRegex(AssertionError,'Unknown source ID'):
            p.source_reference('unknown','outline')
        with self.assertRaisesRegex(AssertionError,'Missing original source'):
            p.walk(['missing_original_segment:unknown'],'counter_evidence')

    def test_wrong_handle_and_noncovered_finite_interval_fail_closed(self):
        data,sources=namespace()
        bad=deepcopy(sources);bad[0]['source_handle']='OTHER'
        with self.assertRaises(AssertionError):_ProofNamespace(data,bad,{})
        bad=deepcopy(sources);bad[0]['line']=((0.,0.),(601.,0.))
        with self.assertRaises(AssertionError):_ProofNamespace(data,bad,{})

    def test_short_authority_is_bounded_to_actual_atomic_coverage(self):
        data,sources=namespace();p=_ProofNamespace(data,sources,{})
        source=p.table[p.source_reference('old-long','outline')['source_ref']]
        short_atoms=[a for a in source['atomic_coverage'] if any(r['id']=='raw-short' for r in a['original_fragments'])]
        self.assertEqual(1,len(short_atoms))
        self.assertEqual(['100','200'],short_atoms[0]['interval'])
        self.assertEqual({'raw-long','raw-short'},{r['id'] for a in source['atomic_coverage'] for r in a['original_fragments']})

    def test_embedded_body_reference_requires_selected_source_table(self):
        data,sources=namespace();p=_ProofNamespace(data,sources,{'old-body':[[sources[0]['line']]],'new-body':[[sources[1]['line']]]})
        self.assertEqual(p.walk(['independent_body_counter_evidence:old-body'],'counter_evidence'),
            p.walk(['independent_body_counter_evidence:new-body'],'counter_evidence'))
        with self.assertRaisesRegex(AssertionError,'Unknown embedded body'):
            p.walk(['independent_body_counter_evidence:unknown'],'counter_evidence')

    def test_binary64_usage_points_and_original_order_remain_visible(self):
        data,sources=namespace();p=_ProofNamespace(data,sources,{})
        a=p.source_reference('old-long','outline',{'line':((0.,0.),(50.,0.))})
        b=p.source_reference('old-long','outline',{'line':((0.,0.),(51.,0.))})
        self.assertNotEqual(a,b)
        record=p.table[a['source_ref']]
        self.assertEqual(data['originals'][0]['id'],record['atomic_coverage'][0]['original_fragments'][0]['id'])


if __name__=='__main__':unittest.main()
