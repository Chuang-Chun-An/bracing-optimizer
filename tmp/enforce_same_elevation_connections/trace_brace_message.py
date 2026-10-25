from unittest.mock import patch
import unittest
import dxf_import.elevation_relations as relations
from tests.test_dxf_review_workflow import DxfReviewWorkflowTests
original=relations.revalidate_elevation_relations
def revalidate(result,*args,**kwargs):
    print('BEFORE',[(b.id,b.from_waler,b.to_waler) for b in result.braces],[(m.code,m.member_ids) for m in result.messages if 'BRACE_AXIS' in m.code],flush=True)
    after=original(result,*args,**kwargs)
    print('AFTER',[(m.code,m.member_ids) for m in after.messages if 'BRACE_AXIS' in m.code],flush=True)
    return after
with patch.object(relations,'revalidate_elevation_relations',revalidate):
    unittest.TextTestRunner().run(unittest.TestSuite([DxfReviewWorkflowTests('test_brace_axis_extension_rebuilds_across_exclusion_restore_and_resume')]))
