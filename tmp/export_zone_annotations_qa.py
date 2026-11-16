from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
import math
from dataclasses import replace
from tests.test_main_design_zone_annotations import annotation_app
from bracing_optimizer.presentation.main_preview_surface import MainPreviewSurface

out = ROOT/'tmp/zone-annotations-qa'
out.mkdir(exist_ok=True)
for case in ('aba', 'oblique', 'gap', 'single'):
    app, embedded = annotation_app()
    settings = app.project_data.support_design_settings
    app.project_data.support_design_settings = replace(settings, zones=(
        replace(settings.zones[0],name='北側第一施工分區'),replace(settings.zones[1],name='中央第二施工分區')))
    if case == 'gap':
        app.project_data.struts = [app.project_data.struts[i] for i in (0,1,4,5)]
        for row,y in zip(app.project_data.struts,(0,5000,60000,65000)):
            row['StartY']=row['EndY']=y
    elif case == 'single':
        app.project_data.struts = app.project_data.struts[:1]
    elif case == 'oblique':
        c=s=math.sqrt(.5)
        for row in app.project_data.struts:
            for prefix in ('Start','End'):
                x,y=row[prefix+'X'],row[prefix+'Y']
                row[prefix+'X'],row[prefix+'Y']=c*x-s*y,s*x+c*y
    for dpi in (100,150):
        surface=MainPreviewSurface.create_export((8,5),dpi)
        try:
            app._render_preview_surface(surface=surface, preserve_view=False)
            for ext in ('png','jpg'):
                surface.figure.savefig(out/f'export-{case}-{dpi}.{ext}',dpi=dpi)
        finally:
            surface.dispose()
    embedded.dispose()
print(out)
