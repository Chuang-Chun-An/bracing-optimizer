import sys
sys.path[:0]=['.','tests']
from test_dxf_preview_local_refresh import LocalWorkflowTests
c=LocalWorkflowTests();c.setUp()
original=c.d._preview_local_base_signature
def signature():
 value=original()
 stamp=getattr(c.d,'_preview_local_stamp',None)
 if stamp and getattr(c.d,'_preview_local_pending',False) and value!=stamp[0]:
  print('DIFF',[(i,a,b) for i,(a,b) in enumerate(zip(stamp[0],value)) if a!=b])
 return value
c.d._preview_local_base_signature=signature
try:
 try:c.test_canvas_click_and_list_event_keep_once_only_detail()
 except Exception:
  print('FALLBACK',getattr(c.d,'_preview_local_fallback',None));raise
finally:c.doCleanups()
