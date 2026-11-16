from pathlib import Path
import json,sys,time,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
modules=['test_dxf_preview_interaction_refresh','test_dxf_preview_visibility','test_dxf_preview_elevation_filter','test_dxf_preview_elevation_gui','test_dxf_preview_pan','test_dxf_preview_pan_gui','test_dxf_preview_pan_prepared','test_dxf_preview_pan_invariants','test_dxf_preview_local_refresh','test_dxf_review_layout','test_dxf_review_workflow','test_dxf_waler_contact_adjustment','test_dxf_corner_brace_repair','test_dxf_module_boundaries','test_dxf_input.DXFSelectionArchitectureTests']
counts={}
class Result(unittest.TextTestResult):
 def addSuccess(self,test):
  key=test.__class__.__module__;counts.setdefault(key,dict(passed=0,failed=0,skipped=0))['passed']+=1;super().addSuccess(test)
 def addFailure(self,test,err):
  key=test.__class__.__module__;counts.setdefault(key,dict(passed=0,failed=0,skipped=0))['failed']+=1;super().addFailure(test,err)
 def addError(self,test,err):
  key=test.__class__.__module__;counts.setdefault(key,dict(passed=0,failed=0,skipped=0))['failed']+=1;super().addError(test,err)
 def addSkip(self,test,reason):
  key=test.__class__.__module__;counts.setdefault(key,dict(passed=0,failed=0,skipped=0))['skipped']+=1;super().addSkip(test,reason)
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in modules)
started=time.perf_counter()
with (Path(__file__).parent/'regression.log').open('w',encoding='utf-8') as log:
 result=unittest.TextTestRunner(stream=log,verbosity=2,resultclass=Result).run(suite)
report=dict(modules=modules,tests_run=result.testsRun,duration_seconds=time.perf_counter()-started,successful=result.wasSuccessful(),counts=counts,failures=[(str(t),detail) for t,detail in result.failures+result.errors],skipped=[(str(t),reason) for t,reason in result.skipped])
(Path(__file__).parent/'final-regression.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
sys.exit(0 if result.wasSuccessful() else 1)
