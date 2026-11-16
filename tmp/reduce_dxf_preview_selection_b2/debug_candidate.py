import sys
sys.path[:0]=['.','tests']
from test_dxf_preview_local_refresh import LocalRefreshTests
from tools.dxf_preview_pan_measurements import native_scene
c=LocalRefreshTests();c.setUpClass();c.setUp();d=c.d
try:
 for point in ('P1','P2','P3'):
  print(point)
  d.selection_controller.select_candidate_point(point,'canvas');c.case.pump()
  try:c.case.reference.compare()
  except AssertionError:break
 try:c.case.reference.compare()
 except AssertionError:
  print(d.selection_state)
  for name,canvas in [('ACTUAL',d.canvas),('REF',c.case.reference.canvas)]:
   print(name,[(kind,opts.get('tags'),opts.get('text',''),coords,opts.get('state')) for kind,coords,opts in native_scene(canvas)])
finally:c.tearDown();c.tearDownClass()
