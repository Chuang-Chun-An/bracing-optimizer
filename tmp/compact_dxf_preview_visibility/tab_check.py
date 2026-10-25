"""Exercise real Tab key events on production Preview widgets, not fake widgets."""
import json
import sys
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from dxf_import.dialog import DXFImportDialog

results = []
for scale in (100, 125, 150):
    root = tk.Tk()
    root.withdraw()
    root.tk.call("tk", "scaling", scale / 100 * 96 / 72)
    with patch.object(DXFImportDialog, "_load_ui_state", return_value={}):
        dialog = DXFImportDialog(root, ROOT / "assets/sample_dxf/Y29_test.dxf")
        root.update()
        dialog.window.withdraw()
        preview = dialog.preview_window
        for width, height in ((640, 480), (1100, 800)):
            preview.geometry(f"{width}x{height}+20+20")
            root.update()
            toggle = dialog.preview_visibility_toggle_button
            toggle.focus_force()
            root.update()
            visited = []
            for _ in range(30):
                preview.focus_get().event_generate("<KeyPress-Tab>")
                root.update()
                focused = preview.focus_get()
                assert focused is not None
                assert focused not in set(dialog.preview_visibility_controls.values()) - {dialog.preview_visibility_controls["show_source"]}
                assert focused not in {dialog.preview_show_all_button, dialog.preview_hide_all_button}
                visited.append(str(focused))
            assert str(dialog.preview_visibility_controls["show_source"]) in visited
            toggle.invoke()
            root.update()
            toggle.focus_force()
            root.update()
            visited_expanded = set()
            for _ in range(40):
                preview.focus_get().event_generate("<KeyPress-Tab>")
                root.update()
                visited_expanded.add(str(preview.focus_get()))
            assert {str(widget) for widget in dialog.preview_visibility_controls.values()} <= visited_expanded
            assert {str(dialog.preview_show_all_button), str(dialog.preview_hide_all_button)} <= visited_expanded
            toggle.invoke()
            root.update()
            results.append({"scale": scale, "size": [width, height], "real_tab_events": "passed"})
        dialog.window.destroy()
    root.destroy()
Path(__file__).with_name("tab-results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
print(json.dumps(results))
