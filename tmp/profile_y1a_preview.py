import cProfile
import faulthandler
import logging
from pathlib import Path
import pstats
import statistics
import sys
import time
import tkinter as tk
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH
from bracing_optimizer.presentation import design_zone_annotations as annotation_module
from tests.test_design_zone_annotations import ObstacleIndexRegressionTests

logging.getLogger('ezdxf').setLevel(logging.ERROR)
if '--profile' in sys.argv:
    faulthandler.dump_traceback_later(45, repeat=True)
root = tk.Tk()
root.withdraw()
errors = []
root.report_callback_exception = lambda *args: errors.append(str(args))
try:
    print('reading source', flush=True)
    importer = DXFImporter(Y1A_DXF_PATH).read()
    roles = {layer: DXFImportDialog.USE_TO_ROLE[Y1A_LAYER_MAPPING[layer]] if layer in Y1A_LAYER_MAPPING else 'ignore' for layer in importer.layer_names}
    workflow = DXFReviewWorkflow(importer, Y1A_DXF_PATH, support_design_enabled=True, support_design_version=2)
    print('recognizing', flush=True)
    workflow.recognize(roles)
    print('opening dialog', flush=True)
    with patch.object(DXFImportDialog, '_ui_state_path', return_value=Path(__file__).parent / 'y1a-profile-ui.json'):
        dialog = DXFImportDialog(root, Y1A_DXF_PATH, initial_state=workflow.serialize_review_state(),
            initial_world_result=workflow.world_result, resume_review=True,
            support_design_enabled=True, support_design_version=2)
        print('opening preview', flush=True)
        dialog._open_preview_window()
        root.update()
        print('fitting preview', flush=True)
        dialog._zoom_extents()
        root.update()
        baseline = dialog.preview_view_bounds
        def measure(label, disable_annotations=False):
            times = []
            layouts = []
            profiler = cProfile.Profile()
            annotation = dialog._rebuild_zone_annotation_layer
            if disable_annotations:
                dialog._rebuild_zone_annotation_layer = lambda: None
            try:
                dialog.preview_view_bounds = baseline
                dialog._draw_preview()
                root.update()
                dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
                if '--profile' in sys.argv:
                    profiler.enable()
                for i in range(12):
                    started = time.perf_counter()
                    dialog._drag_canvas_pan(SimpleNamespace(x=200 + i * 8, y=200 + i * 3))
                    root.update()
                    times.append((time.perf_counter() - started) * 1000)
                    layouts.append(dialog._zone_annotation_layouts)
                dialog._end_canvas_pan()
                root.update()
                profiler.disable()
            finally:
                dialog._rebuild_zone_annotation_layer = annotation
            print(label, 'median_ms', round(statistics.median(times), 2), 'max_ms', round(max(times), 2),
                'items', len(dialog.canvas.find_all()), 'errors', errors, flush=True)
            if '--profile' in sys.argv:
                pstats.Stats(profiler).strip_dirs().sort_stats('cumulative').print_stats(22)
            return layouts
        if '--profile' in sys.argv:
            measure('annotations-on')
            measure('annotations-disabled', True)
        else:
            with patch.object(annotation_module, '_ObstacleIndex', ObstacleIndexRegressionTests.LinearObstacles):
                before = measure('original-linear')
            after = measure('indexed')
            assert before == after, 'Y1A annotation layout changed'
            print('all 12 Y1A frame layouts identical', flush=True)
finally:
    root.destroy()
