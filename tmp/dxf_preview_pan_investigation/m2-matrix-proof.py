import copy,json,sys
from pathlib import Path
from types import SimpleNamespace
sys.path[:0]=[str(Path.cwd()),'tests','tools']
from test_dxf_preview_pan_gui import NativePanTests
from dxf_preview_pan_prepared_probe import PreparedExperiment,NormalReference
from benchmark_dxf_preview_pan import memory_bytes
from dxf_import.preview_visibility import ElevationFilter
from dxf_import.models import SourceGeometry,SourceText
NativePanTests.setUpClass();rows=[]
try:
 for margin in (0.,.1,.25):
  variants=[(mode,choice) for mode in ('idle','pick_start','pick_end') for choice in (ElevationFilter(),ElevationFilter('exact',-3500),ElevationFilter('unset'))]+[('waler',ElevationFilter()),('corner',ElevationFilter()),('duplicates',ElevationFilter())]
  for mode,choice in variants:
   case=NativePanTests();case.setUp()
   try:
    d=case.d
    d.preview_view_bounds=(-1.,11.,-2.,10.)
    d.preview_elevation_filter=choice
    if mode in ('idle','pick_start','pick_end'):
     d.selection_state.mode=mode;d.show_source_var.set(False);d.focus_handles={'ERR'}
    elif mode=='waler':
     d.waler_adjustment_preview_plan=SimpleNamespace(new_waler=d.result.walers[0],strut_changes=(),brace_changes=(),corner_brace_changes=())
    elif mode=='corner':
     d.corner_brace_repair_plan=SimpleNamespace(residual_segments=(((0.,1.),(9.,1.)),))
     candidate=SimpleNamespace(world_start=(1.,1.),world_end=(8.,2.),positional_anchor=(1.,1.))
     d._selected_corner_brace_repair_candidate=lambda:candidate
     d._corner_brace_repair_overlay_items=[]
    else:
     d.result.source_geometry += (SourceGeometry('beam','ERR',((2.,11.),(8.,11.)),False),)
     d.result.source_texts += (SourceText('beam','ERR','same handle',(4.,11.5),1.),)
    reference=NormalReference(d,case.root)
    selected=copy.deepcopy(d.selection_state)
    with PreparedExperiment(d,margin,memory_bytes) as experiment:
     d._rebuild_preview_scene();case.pump();reference.compare()
     d._start_canvas_pan(SimpleNamespace(x=200,y=200))
     for dx,dy in ((2,1),(24,8),(80,24),(160,48),(-160,-48),(1200,300),(2,1)):
      d._drag_canvas_pan(SimpleNamespace(x=200+dx,y=200+dy));case.pump();reference.compare()
     d._end_canvas_pan();case.pump();reference.compare()
     before=d.performance_diagnostics.full_scene_rebuilds
     d._start_canvas_pan(SimpleNamespace(x=200,y=200))
     for i in range(1,51):d._drag_canvas_pan(SimpleNamespace(x=200+2*i,y=200+i))
     d._end_canvas_pan(SimpleNamespace(x=312,y=256));case.pump();reference.compare()
     assert d.performance_diagnostics.full_scene_rebuilds==before+1
     assert d.selection_state==selected
     rows.append(dict(margin=margin,mode=mode,elevation=repr(choice),step_scenes_and_hits_equal=True,burst_release_full=1))
    reference.close()
   finally:case.tearDown()
finally:NativePanTests.tearDownClass()
Path('tmp/dxf_preview_pan_investigation/m2-tools-v2/fixture-matrix.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('M2 advanced native proof:',len(rows),'scenarios, every step and burst release equal.')
