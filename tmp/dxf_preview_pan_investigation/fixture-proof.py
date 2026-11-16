import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
sys.path.insert(0,'tests')
sys.path.insert(0,'tools')
from test_dxf_preview_pan_gui import NativePanTests
NativePanTests.setUpClass()
rows=[]
try:
    for repeat in range(3):
        case=NativePanTests()
        case.setUp()
        try:
            d=case.d
            counts=[len(d.canvas_member_hit_lines),len(d.canvas_candidate_hit_points),len(d.canvas_error_source_hit_lines)]
            assert all(counts),counts
            d.canvas.event_generate('<ButtonPress-2>',x=200,y=200,time=1000000+repeat*1000)
            for i in range(1,22):
                before=d.performance_diagnostics.full_scene_rebuilds
                d.canvas.event_generate('<B2-Motion>',x=200+2*i,y=200+i,state=0x0200,time=1000000+repeat*1000+17*i)
                case.pump()
                assert d.performance_diagnostics.full_scene_rebuilds==before
                case.assert_normal_scene()
                assert all(len(v) for v in (d.canvas_member_hit_lines,d.canvas_candidate_hit_points,d.canvas_error_source_hit_lines))
            d._end_canvas_pan()
            case.pump()
            case.assert_normal_scene()
            rows.append(dict(round=repeat+1,steps=21,nonempty_hits=counts,each_native_scene_and_hits_equal=True,motion_full=0))
        finally:case.tearDown()
finally:NativePanTests.tearDownClass()
Path('tmp/dxf_preview_pan_investigation/native-fixture-proof.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('Three native fixture rounds, 63 steps: all three nonempty hits and visible scenes equal.')
