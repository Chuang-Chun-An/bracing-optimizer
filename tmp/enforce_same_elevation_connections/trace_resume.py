from unittest.mock import patch
import unittest
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.member_elevations import ROLE_COLLECTIONS,elevation_identity
from tests.test_double_support import DoubleSupportDXFTests

original_init=DXFReviewWorkflow.__init__
original_recognize=DXFReviewWorkflow.recognize

def initialize(self,*args,**kwargs):
    initial=kwargs.get('initial_world_result')
    self._trace_context=initial.elevation_context if initial else None
    return original_init(self,*args,**kwargs)

def recognize(self,*args,**kwargs):
    if self._trace_context is not None and self.world_result is not None:
        import inspect
        local=inspect.currentframe().f_back.f_locals
        previous=local.get('cached_context')
        print('RECOGNIZE CALLED','context_none',previous is None,[(r,m.id,elevation_identity(r,m),elevation_identity(r,m) in local.get('owned',set()),self.world_result.elevation_context.identity(r,m),elevation_identity(r,m) in self.member_elevations.records) for r,m in local.get('members',()) if previous is not None and previous.reading(r,m)!=self.world_result.elevation_context.reading(r,m)][:5],flush=True)
        count=0
        for role,member in tuple((r,m) for r,c in ROLE_COLLECTIONS.items() for m in getattr(self.world_result,c))+self.world_result.source_member_catalogue:
            old=self._trace_context.reading(role,member)
            new=self.world_result.elevation_context.reading(role,member)
            if old!=new and (not member.id.startswith('source:') or elevation_identity(role,member) in self.member_elevations.records or elevation_identity(role,member) in self.member_elevations.source_bindings):
                print('CACHE DIFFERENCE',role,member.id,member.source_handles,old,new)
                count+=1
                if count>=30:break
    return original_recognize(self,*args,**kwargs)

with patch.object(DXFReviewWorkflow,'__init__',initialize),patch.object(DXFReviewWorkflow,'recognize',recognize):
    result=unittest.TestResult()
    DoubleSupportDXFTests('test_y29_c25_saved_decision_replays_and_invalid_geometry_requires_review').run(result)
    print('RESULT',result.testsRun,result.failures,result.errors)
