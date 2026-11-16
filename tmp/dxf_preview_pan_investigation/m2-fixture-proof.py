import json,sys
from pathlib import Path
sys.path[:0]=[str(Path.cwd()),'tests','tools']
from test_dxf_preview_pan_gui import NativePanTests
from dxf_preview_pan_prepared_probe import PreparedExperiment,NormalReference
from benchmark_dxf_preview_pan import memory_bytes
NativePanTests.setUpClass()
rows=[]
try:
 for margin in (0.,.1,.25):
  case=NativePanTests();case.setUp()
  try:
   d=case.d;reference=NormalReference(d,case.root)
   bounds=d.preview_view_bounds
   with PreparedExperiment(d,margin,memory_bytes) as experiment:
    d._rebuild_preview_scene();case.pump();reference.compare()
    d._start_canvas_pan(type('Event',(),dict(x=200,y=200))())
    for dx,dy in ((2,1),(24,8),(80,24),(160,48),(240,72),(-160,-48),(1200,300),(-33000,200),(2,1)):
     d._drag_canvas_pan(type('Event',(),dict(x=200+dx,y=200+dy))());case.pump();reference.compare()
    d._end_canvas_pan();case.pump();reference.compare()
    rows.append(dict(margin=margin,rebuilds=experiment.rebuilds,all_scenes_and_hits_equal=True))
   reference.close()
  finally:case.tearDown()
finally:NativePanTests.tearDownClass()
Path('tmp/dxf_preview_pan_investigation/m2-fixture-proof.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('M2 prototype fixture proof passed',[(r['margin'],len(r['rebuilds'])) for r in rows])
