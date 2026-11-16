"""Single fresh Review open; no cached world result or prior recognition."""
from pathlib import Path
import sys,time,json,logging
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT))
import tkinter as tk
from dxf_import.dialog import DXFImportDialog as D
logging.getLogger('ezdxf').setLevel(logging.ERROR)
r={'errors':[],'kind':'unprofiled fresh open; product diagnostics are inclusive, not separately additive'}
root=tk.Tk();root.withdraw();root.report_callback_exception=lambda *args:r['errors'].append(str(args))
d=None
try:
    source=next((ROOT/'assets/sample_dxf').glob('Y1A*.dxf'))
    with patch.object(D,'_ui_state_path',return_value=OUT/'cold.ui.json'):
        start=time.perf_counter()
        d=D(root,source,support_design_enabled=True,support_design_version=2)
        constructed=time.perf_counter()
        d._open_preview_window();opened=time.perf_counter()
        root.update();empty_ready=time.perf_counter()
        # A fresh Review intentionally waits for explicit layer confirmation.
        # Use the existing conversion entry after that confirmation, no user think time.
        d._convert_preview();root.update();drained=time.perf_counter()
        r.update(constructor_ms=(constructed-start)*1000,open_handler_ms=(opened-constructed)*1000,
                 empty_preview_ready_ms=(empty_ready-start)*1000,
                 confirmed_layers_to_drawing_ms=(drained-empty_ready)*1000,
                 drain_ms=(drained-opened)*1000,first_operable_ms=(drained-start)*1000,
                 workflow_revision=d.review_workflow.revision,has_result=d.result is not None,
                 geometry=len(d.result.source_geometry) if d.result else None,
                 items=len(d.canvas.find_all()),hits=[len(d.canvas_member_hit_lines),len(d.canvas_candidate_hit_points),len(d.canvas_error_source_hit_lines)],
                 canvas=[d.canvas.winfo_width(),d.canvas.winfo_height()],scaling=root.tk.call('tk','scaling'),
                 diagnostics=d.performance_diagnostics.snapshot())
finally:
    if d:
        try:d.window.destroy();root.update()
        except tk.TclError:pass
    root.destroy();(OUT/'cold-open.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(r,ensure_ascii=False))
