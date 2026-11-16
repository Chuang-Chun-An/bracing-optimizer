from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import json
import tkinter as tk
from tkinter import ttk
from dataclasses import replace
from bracing_optimizer.presentation.cad_view_interaction import CADViewport
from bracing_optimizer.application.design_zone_annotation_projection import project_zone_geometry
from bracing_optimizer.presentation.design_zone_annotations import build_zone_blocks
from dxf_import.preview import PreviewScene, PreviewRenderer
from dxf_import.zone_annotation_rendering import fit_canvas_annotation_viewport, draw_canvas_zone_annotations
from tests.test_main_design_zone_annotations import annotation_app

OUT = ROOT / 'tmp/zone-annotations-qa'
OUT.mkdir(exist_ok=True)
app, old = annotation_app()
old.dispose()
if '--vertical' in sys.argv:
    for row in app.project_data.struts:
        for prefix in ('Start','End'):
            row[prefix+'X'],row[prefix+'Y']=row[prefix+'Y'],row[prefix+'X']
settings = app.project_data.support_design_settings
app.project_data.support_design_settings = replace(settings, zones=(
    replace(settings.zones[0], name='北側第一施工分區'), replace(settings.zones[1], name='中央第二施工分區')))
root = tk.Tk()
root.title('Zone Annotation QA - Main embedded')
root.geometry('900x650+20+20')
app.root = root
controls = ttk.Frame(root)
controls.pack(fill='x')
app._build_preview(root)
root.update()
app.update_preview()
review = tk.Toplevel(root)
review.title('Zone Annotation QA - Canvas 640x480')
review.geometry('640x480+940+20')
canvas = tk.Canvas(review, background='white', highlightthickness=0)
canvas.pack(fill='both', expand=True)
scene = PreviewScene()
renderer = PreviewRenderer(canvas, scene)
viewport = CADViewport()
state = dict(dpi=100, rotation=90 if '--vertical' in sys.argv else 0)

def redraw():
    root.update_idletasks()
    facts = project_zone_geometry(app.project_data)
    blocks = build_zone_blocks(facts)
    points = tuple(p for fact in facts for p in fact.points)
    viewport.configure(canvas.winfo_width(), canvas.winfo_height(), 24)
    viewport.fit((-4000, 24000, -5000, 30000))
    fit_canvas_annotation_viewport(canvas, viewport, blocks, points)
    renderer.clear()
    for fact in facts:
        renderer.create_line('engineering_members', *(n for p in fact.points for n in viewport.data_to_screen(p)),
                             fill='#00695c' if fact.zone_id == 'A' else '#673ab7', width=2)
    layouts = draw_canvas_zone_annotations(renderer, viewport, blocks)
    app.update_preview()
    surface = app._active_preview_surface
    for fmt in ('png', 'jpg'):
        surface.figure.savefig(OUT / f'main-{state["rotation"]}-{state["dpi"]}.{fmt}', dpi=state['dpi'])
    (OUT / 'metrics.json').write_text(json.dumps(dict(state=state, tk_scaling=root.tk.call('tk','scaling'),
        canvas_size=[canvas.winfo_width(), canvas.winfo_height()],
        canvas_texts=[dict(text=x.text,bounds=x.bounds) for x in layouts]), ensure_ascii=False,indent=2),encoding='utf-8')

def dpi(value):
    state['dpi'] = value
    root.tk.call('tk', 'scaling', value/72)
    app._active_preview_surface.figure.set_dpi(value)
    widget=app._active_preview_surface.canvas.get_tk_widget()
    app._active_preview_surface.figure.set_size_inches(widget.winfo_width()/value,widget.winfo_height()/value,forward=False)
    redraw()

def rotate():
    # Test fixture transformation; no production project is loaded or saved.
    for row in app.project_data.struts:
        for prefix in ('Start','End'):
            row[prefix+'X'], row[prefix+'Y'] = row[prefix+'Y'], row[prefix+'X']
    state['rotation'] = 90-state['rotation']
    redraw()

def popout():
    app._open_preview_popout()
    root.update()
    redraw()

for label, callback in [('100% DPI',lambda:dpi(100)),('150% DPI',lambda:dpi(150)),
                         ('Rotate 90',rotate),('Popout',popout)]:
    ttk.Button(controls, text=label, command=callback).pack(side='left')
root.after(500,lambda:dpi(150 if '--150' in sys.argv else 100))
root.after(240000,root.destroy)
root.mainloop()
