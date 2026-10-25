import json
import os
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
os.chdir(root)
sys.path.insert(0, str(root))
os.environ['TCL_LIBRARY'] = 'tmp/add_support_design_zones_and_forms/tk_runtime/tcl8.6'
os.environ['TK_LIBRARY'] = 'tmp/add_support_design_zones_and_forms/tk_runtime/tk8.6'
import tkinter as tk
from types import SimpleNamespace
from PIL import ImageGrab
from window_capture import capture_client
from tests.test_single_waler_dialog import SingleWalerDialogTests

evidence = []
for scale in (1.0, 1.25):
    test = SingleWalerDialogTests()
    test.ui_scale = scale
    test.setUp()
    dialog = test.dialog
    dialog.dialog.geometry('1000x780+40+40')
    candidates = [dict(score=53333.333, gap=100, required_length=22200, steel_length=22000,
                       segments=list(segments), pieces=[('steel', v) for v in segments] + [('shim', 100)],
                       tail_adjustment=100, joints=[segments[0], sum(segments[:2])])
                  for segments in ((5500,8000,8500),(5500,8500,8000),(8000,8500,5500),
                                   (8500,5500,8000),(8500,8000,5500))]
    diag = SimpleNamespace(legal_solution_found=True, search_was_escalated=False,
                           result_is_stable=True, search_limit_reached=False, main_issue_message='')
    dialog._display_results(candidates, diagnostics=diag)
    test.root.update()

    def capture(name):
        test.root.update()
        bounds = (dialog.dialog.winfo_rootx(), dialog.dialog.winfo_rooty(),
                  dialog.dialog.winfo_rootx()+dialog.dialog.winfo_width(),
                  dialog.dialog.winfo_rooty()+dialog.dialog.winfo_height())
        path = Path('tmp/simplify_single_member_solver_dialogs') / name
        try:
            ImageGrab.grab(bbox=bounds).save(path)
            capture_error = None
            capture_method = 'desktop'
        except OSError as exc:
            try:
                capture_client(dialog.dialog.winfo_id(),dialog.dialog.winfo_width(),
                               dialog.dialog.winfo_height()).save(path)
                capture_error = None
                capture_method = 'PrintWindow owned Tk client'
            except OSError as client_error:
                capture_error = str(exc) + '; ' + str(client_error)
                capture_method = None
        evidence.append(dict(image=str(path), scale=scale, details_height=dialog.details.winfo_height(),
                             status_height=dialog.status_label.winfo_height(),
                             capture_error=capture_error,
                             capture_method=capture_method,
                             details_visible=bool(dialog.details.winfo_viewable()),
                             details_y=dialog.details.winfo_rooty()-dialog.dialog.winfo_rooty(),
                             dialog_height=dialog.dialog.winfo_height(),
                             apply_visible=bool(dialog.apply_button.winfo_viewable())))

    capture(f'waler_{int(scale*100)}.png')
    dialog.dialog.geometry('900x650+40+40')
    capture(f'waler_min_{int(scale*100)}.png')
    dialog._show_log()
    test.root.update()
    dialog._close_log()
    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)
    input_button = next(widget for widget in descendants(dialog.dialog)
                        if 'text' in widget.keys() and widget.cget('text') == '顯示輸入條件')
    input_button.invoke()
    test.root.update()
    print('input button',str(input_button.cget('text')).encode('unicode_escape'),
          'info',[(w.winfo_height(), w.winfo_manager()) for w in descendants(dialog.dialog)
                   if w.winfo_class()=='TLabelframe'])
    capture(f'waler_inputs_{int(scale*100)}.png')
    test.cleanup()
Path('tmp/simplify_single_member_solver_dialogs/visual.json').write_text(
    json.dumps(evidence, indent=2), encoding='utf-8')
print(json.dumps(evidence, indent=2))
