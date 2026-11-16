"""Disposable native Y1A preview harness. It never saves a Project."""
from pathlib import Path
import sys
import json
import pickle
import tkinter as tk
from tkinter import ttk

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from tests.test_member_design_preview_gui import MemberDesignPreviewTests
from tests.test_main_preview_popout import _app
from tests.sample_dxf_assets import Y1A_DXF_PATH
from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from bracing_optimizer.application.project_service import ProjectService, ApplyDxfReviewRequest
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.domain.member_design import MemberDesignSettings
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
from bracing_optimizer.presentation.main_preview_surface import MainPreviewSurface

OUT = Path(__file__).resolve().parent
sys.stderr = (OUT / 'qa-errors.log').open('w', encoding='utf-8', buffering=1)
case = MemberDesignPreviewTests()
case.setUp()
importer = DXFImporter(Y1A_DXF_PATH).read()
roles = {layer: DXFImportDialog.USE_TO_ROLE[label] for layer, label in Y1A_LAYER_MAPPING.items()
         if layer in importer.layer_names}
cache = OUT / 'review-cache.pickle'
if cache.exists():
    state, cached = pickle.loads(cache.read_bytes())
    dialog = case.open_dialog(Y1A_DXF_PATH, roles, state=state, cached=cached)
else:
    dialog = case.open_dialog(Y1A_DXF_PATH, roles)
    cache.write_bytes(pickle.dumps((dialog._build_review_state(), dialog.world_result)))
dialog.preview_window.title('Zone Suspend QA - Y1A Review')
dialog.preview_window.geometry('1100x720+40+40')
dialog.preview_view_bounds = None
dialog.preview_fit_all = True
dialog._rebuild_preview_scene()
case.root.update()

applied = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
    current_project_data=ProjectDataModel(support_design_settings=MemberDesignSettings()),
    current_workflow_status=DxfWorkflowStatus.REVIEW, import_mode='replace',
    review_result=dialog.result, review_state=dialog.review_workflow.serialize_review_state()))
app, old = _app()
old.dispose()
app.project_data = applied.project_data
main_window = tk.Toplevel(case.root)
main_window.title('Zone Suspend QA - Y1A Main embedded')
main_window.geometry('1100x720+80+60')
app.root = main_window
controls = ttk.Frame(main_window)
controls.pack(fill='x')
app._build_preview(main_window)
case.root.update()
app.update_preview()

def metadata():
    surface = app._active_preview_surface
    info = dict(
        tk_scaling=float(case.root.tk.call('tk', 'scaling')),
        dpi=float(case.root.winfo_fpixels('1i')),
        review_size=[dialog.canvas.winfo_width(), dialog.canvas.winfo_height()],
        review_zone_items=len(dialog.preview_scene.zone_annotation_items),
        review_view=dialog.preview_view_bounds,
        main_size=list(surface.canvas.get_width_height()),
        main_view=surface.current_viewport(),
        main_content=surface.content_viewport,
        main_zone_artist=surface.zone_annotation_artist is not None,
        counts=dict(walers=len(app.project_data.walers), struts=len(app.project_data.struts),
                    braces=len(app.project_data.braces)),
        errors=[str(error) for error in case.errors],
    )
    (OUT / 'qa-metrics.json').write_text(json.dumps(info, indent=2), encoding='utf-8')

def export():
    for extension in ('png', 'jpg'):
        surface = MainPreviewSurface.create_export((11, 7.2), 120)
        try:
            app._render_preview_surface(surface, preserve_view=False, clear_missing=False)
            assert surface.zone_annotation_artist is None
            surface.figure.savefig(OUT / ('y1a.' + extension))
        finally:
            surface.dispose()
    metadata()

def popout():
    app._open_preview_popout()
    case.root.update()
    app._preview_popout_window.title('Zone Suspend QA - Y1A Main popout')
    metadata()

def review():
    dialog.preview_window.deiconify()
    dialog.preview_window.lift()

ttk.Button(controls, text='Review', command=review).pack(side='left')
ttk.Button(controls, text='Popout', command=popout).pack(side='left')
ttk.Button(controls, text='Export', command=export).pack(side='left')
ttk.Button(controls, text='Finish QA', command=case.root.quit).pack(side='left')
export()
case.root.after(1200000, case.root.quit)
try:
    case.root.mainloop()
finally:
    app._shutdown_preview_surfaces()
    case.doCleanups()
