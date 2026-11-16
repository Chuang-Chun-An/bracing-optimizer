import sys
sys.path[:0]=['.','tests']
from test_dxf_preview_local_refresh import LocalRefreshTests
from tools.dxf_preview_pan_measurements import native_scene
c=LocalRefreshTests(); c.setUpClass(); c.setUp();d=c.d
try:
 print('initial',type(d._pan_coverage),d.selection_state)
 d.selection_controller.select_component('W2','canvas');c.case.pump()
 print('after',type(d._pan_coverage),d.performance_diagnostics.full_scene_rebuilds,d.selection_state)
 try:c.case.reference.compare()
 except AssertionError:
  print('ACTUAL',native_scene(d.canvas));print('REF',native_scene(c.case.reference.canvas))
finally:c.tearDown();c.tearDownClass()
