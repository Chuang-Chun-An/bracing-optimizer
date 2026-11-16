from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from dataclasses import replace
from tests.test_member_design_preview_gui import MemberDesignPreviewTests
from tests.sample_dxf_assets import Y1A_DXF_PATH
from dxf_import.importer import DXFImporter,Y1A_LAYER_MAPPING
from dxf_import.dialog import DXFImportDialog

case = MemberDesignPreviewTests()
case.setUp()
try:
    importer = DXFImporter(Y1A_DXF_PATH).read()
    roles = {layer: DXFImportDialog.USE_TO_ROLE[label] for layer,label in Y1A_LAYER_MAPPING.items()
             if layer in importer.layer_names}
    dialog=case.open_dialog(Y1A_DXF_PATH,roles)
    settings=case.settings(dialog)
    settings=replace(settings,zones=(replace(settings.zones[0],name='北側第一施工分區'),
                                    replace(settings.zones[1],name='中央第二施工分區')))
    case.commit(dialog,settings)
    dialog.preview_window.title('Zone Annotation QA - Actual Y1A Review')
    dialog.preview_window.geometry('1000x750+20+20')
    dialog.preview_view_bounds=None
    dialog.preview_fit_all=True
    dialog._rebuild_preview_scene()
    case.root.update()
    assert dialog.preview_scene.zone_annotation_items
    assert not set(dialog.preview_scene.zone_annotation_items) & set(dialog.preview_scene.item_to_component)
    print('Actual Y1A labels:',[layout.text for layout in dialog._zone_annotation_layouts],flush=True)
    case.root.after(180000,case.root.quit)
    case.root.mainloop()
finally:
    case.doCleanups()
