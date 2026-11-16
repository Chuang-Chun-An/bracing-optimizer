from pathlib import Path
import sys
import json
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import ezdxf
from tests.test_member_design_preview_gui import MemberDesignPreviewTests
from tests.test_dxf_constraint_sources import DxfConstraintSourcePortTests

out = Path(__file__).resolve().parent
sys.stderr = (out / 'same-name-errors.log').open('w', encoding='utf-8', buffering=1)
fixture = DxfConstraintSourcePortTests()
fixture.setUp()
case = MemberDesignPreviewTests()
case.setUp()
document = ezdxf.readfile(fixture.path)
document.layers.new('NOTES')
document.modelspace().add_text('一般構件分區1', dxfattribs={
    'layer': 'NOTES', 'height': 200, 'insert': (1000, 6200)})
path = out / 'same-name-source.dxf'
document.saveas(path)
dialog = case.open_dialog(path, {'WALE': 'waler', 'SUPPORT': 'strut', 'BEAM': 'beam', 'NOTES': 'auxiliary'})
dialog.preview_window.title('Zone Suspend QA - Same-name source')
dialog.preview_window.geometry('900x650+100+80')
case.root.update()
dialog.preview_view_bounds = None
dialog.preview_fit_all = True
dialog._rebuild_preview_scene()
case.root.update()
metrics = dict(
    source_texts=[dict(text=t.text, position=t.position, role=t.role,
                      projected=dialog.result.coordinate_system.transform(t.position))
                  for t in dialog.result.source_texts],
    canvas_texts=[dict(text=dialog.canvas.itemcget(item, 'text'), coords=dialog.canvas.coords(item),
                       state=dialog.canvas.itemcget(item, 'state'))
                  for item in dialog.canvas.find_all() if dialog.canvas.type(item) == 'text'],
    bounds=dialog.preview_view_bounds, filters=repr(dialog.preview_elevation_filter),
    canvas_size=[dialog.canvas.winfo_width(), dialog.canvas.winfo_height()],
    dpi=float(case.root.winfo_fpixels('1i')),
    roles=dialog._role_visibility_snapshot(), zone_items=len(dialog.preview_scene.zone_annotation_items),
)
(out / 'same-name-metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
assert not dialog.preview_scene.zone_annotation_items
assert any(dialog.canvas.itemcget(item, 'text') == '一般構件分區1'
           for item in dialog.canvas.find_all() if dialog.canvas.type(item) == 'text')
dialog.preview_window.protocol('WM_DELETE_WINDOW', case.root.quit)
case.root.after(240000, case.root.quit)
try:
    case.root.mainloop()
finally:
    case.doCleanups()
    fixture.doCleanups()
