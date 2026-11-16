"""Synthetic existing-fixture probe for column repair overlay lifetime."""
from pathlib import Path
import sys,json
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_dxf_preview_pan import make_dialog
from dxf_import.models import Column
native='--native' in sys.argv
if native:
    from test_dxf_preview_pan_gui import NativePanTests
    NativePanTests.setUpClass();case=NativePanTests();case.setUp();d=case.d;c=d.canvas
else:
    d,c,q=make_dialog()
def items():return set(c.find_all()) if native else set(c.items)
col=Column(id='C-audit',start=(2.,2.),end=(2.,4.),source_layer='COLUMN',source_handles=('CA',),reference_point=(2.,3.),source_entity_types=('LINE',),recognition_method='fixture',centerline_computed=False,source_width=1.,confidence=1.)
d.review_workflow.world_result=NS(columns=(col,))
d.column_repair_plan=NS(column_id=col.id,options=((0.,'S-audit',0.,(7.,3.)),))
d._draw_column_repair_overlay(d.column_repair_plan,('S-audit',))
first=tuple(d._column_repair_overlay_items)
d._draw_column_repair_overlay(d.column_repair_plan,('S-audit',))
second=tuple(d._column_repair_overlay_items)
before_full={'drawn_ids':second,'present':[i in items() for i in second],
             'deleted_ids_still_indexed':[i for i in first if i in d.preview_scene.temporary_line_items]}
d._rebuild_preview_scene()
after={'tool_plan_still_active':d.column_repair_plan is not None,'saved_ids':d._column_repair_overlay_items,
       'saved_ids_present':[i in items() for i in d._column_repair_overlay_items]}
out={'fixture':('existing NativePanTests native Canvas' if native else 'existing make_dialog fake Canvas')+'; one synthetic column/plan, not real-source timing',
     'before_full':before_full,'after_full':after}
out['native']=native
(Path(__file__).parent/('overlay-native.json' if native else 'overlay-contract.json')).write_text(json.dumps(out,indent=2),encoding='utf-8')
if native:case.tearDown();NativePanTests.tearDownClass()
print(json.dumps(out))
