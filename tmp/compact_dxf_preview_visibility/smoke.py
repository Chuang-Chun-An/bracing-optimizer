"""Isolated Win32 Tk verification; saves evidence only in this temporary folder."""

import json
import math
import sys
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from PIL import ImageGrab

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from dxf_import.dialog import DXFImportDialog

OUT = Path(__file__).resolve().parent
SOURCE = ROOT / "assets/sample_dxf/Y29_test.dxf"
result_path = OUT / "smoke-results.json"
checks = json.loads(result_path.read_text(encoding="utf-8")) if result_path.exists() else []


def descendants(widget):
    return [child for direct in widget.winfo_children()
            for child in [direct, *descendants(direct)]]


def screenshot(dialog, name):
    window = dialog.preview_window
    window.lift()
    window.update()
    # Capture the test window directly, avoiding virtual/physical DPI bbox drift.
    ImageGrab.grab(window=window.winfo_id()).save(OUT / name)


def viewport_pose(dialog):
    left, right, bottom, top = dialog.preview_view_bounds
    return ((left + right) / 2, (bottom + top) / 2, dialog.preview_viewport.scale)


for percent in (tuple(map(int, sys.argv[1:])) or (100, 125, 150)):
    checks = [case for case in checks if case["scale_percent"] != percent]
    root = tk.Tk()
    root.withdraw()
    root.tk.call("tk", "scaling", percent / 100 * 96 / 72)
    default_font_size = root.tk.call("font", "configure", "TkDefaultFont", "-size")
    root.tk.call("font", "configure", "TkDefaultFont", "-size", default_font_size)
    preference = {"role_visibility": {"brace": False, "auxiliary": False}, "show_source": False}
    with patch.object(DXFImportDialog, "_load_ui_state", return_value=preference), \
         patch.object(DXFImportDialog, "_ui_state_path", return_value=OUT / "ui-state.json"):
        dialog = DXFImportDialog(root, SOURCE)
        root.update()
        dialog.window.withdraw()
        dialog._convert_preview()
        root.update()
        preview = dialog.preview_window
        preview.deiconify()
        assert not dialog.preview_visibility_expanded
        assert dialog.preview_visibility_summary_var.get() == "已顯示 6/8"
        role_map = dialog._role_visibility_snapshot()

        for width, height in ((640, 480), (1100, 800)):
            preview.geometry(f"{width}x{height}+20+20")
            root.update()
            collapsed_height = dialog.canvas.winfo_height()
            screenshot(dialog, f"{percent}-{width}-collapsed.png")
            toggle = dialog.preview_visibility_toggle_button
            toggle.invoke()
            root.update()
            body = dialog.preview_visibility_body
            assert body.winfo_ismapped()
            expanded_height = dialog.canvas.winfo_height()
            assert 0 < expanded_height < collapsed_height
            clipped = []
            for widget in [toggle, dialog.preview_visibility_summary_label,
                           *dialog.preview_visibility_controls.values(),
                           dialog.preview_show_all_button, dialog.preview_hide_all_button]:
                if widget.winfo_width() < widget.winfo_reqwidth():
                    clipped.append((str(widget), widget.cget("text"), widget.winfo_width(), widget.winfo_reqwidth()))
            assert not clipped, clipped
            viewport = viewport_pose(dialog)
            for focused in (dialog.preview_visibility_controls["waler"],
                            dialog.preview_hide_all_button,
                            next(child for child in descendants(body) if child.winfo_class() == "TLabel")):
                focused.focus_force()
                root.update()
                assert preview.focus_get() is focused, (percent, width, "focus setup", str(focused), str(preview.focus_get()))
                assert dialog.preview_visibility_expanded, (percent, width, "collapse setup")
                toggle.invoke()
                root.update()
                assert preview.focus_get() is toggle, (percent, width, "collapse", str(focused), str(preview.focus_get()), dialog.preview_visibility_expanded)
                assert not body.winfo_ismapped()
                toggle.invoke()
                root.update()
                assert preview.focus_get() is toggle
            for focused in (dialog.preview_visibility_controls["show_source"], dialog.canvas):
                focused.focus_force()
                root.update()
                toggle.invoke()
                root.update()
                assert preview.focus_get() is focused
                toggle.invoke()
                root.update()
                assert preview.focus_get() is focused
            assert all(math.isclose(before, after, rel_tol=1e-9, abs_tol=1e-8)
                       for before, after in zip(viewport, viewport_pose(dialog)))

            dialog.selection_state.mode = "pick_start"
            toggle.invoke()
            root.update()
            toggle.invoke()
            root.update()
            assert dialog.selection_state.mode == "pick_start"
            dialog.canvas.focus_force()
            dialog.canvas.event_generate("<Escape>")
            root.update()
            assert dialog.selection_state.mode == "idle"
            assert dialog.preview_visibility_expanded

            before_zoom = dialog.preview_view_bounds
            dialog.canvas.event_generate("<MouseWheel>", x=40, y=30, delta=120)
            root.update()
            assert dialog.preview_view_bounds != before_zoom
            before_pan = dialog.preview_view_bounds
            dialog.canvas.event_generate("<ButtonPress-2>", x=40, y=30)
            dialog.canvas.event_generate("<B2-Motion>", x=60, y=40)
            dialog.canvas.event_generate("<ButtonRelease-2>", x=60, y=40)
            root.update()
            assert dialog.preview_view_bounds != before_pan
            assert not dialog.preview_interaction.pan_active
            eligible_clicks = [(member, (start[0]+end[0])/2, (start[1]+end[1])/2)
                               for member, start, end in dialog.canvas_member_hit_lines
                               if 0 < (start[0]+end[0])/2 < dialog.canvas.winfo_width()
                               and 0 < (start[1]+end[1])/2 < dialog.canvas.winfo_height()]
            assert eligible_clicks
            _, click_x, click_y = eligible_clicks[0]
            dialog.canvas.event_generate("<Button-1>", x=int(click_x), y=int(click_y))
            root.update()
            assert dialog.selection_state.selected_component_id or dialog.selected_review_item_key

            source = dialog.preview_visibility_controls["show_source"]
            assert preview.bind("<Escape>")
            assert not any(widget.bind("<Escape>") for widget in [toggle, body, source, *dialog.preview_visibility_controls.values()])
            key_results = {}
            for widget, key, attribute in ((toggle, "space", "preview_visibility_expanded"),
                                           (toggle, "Return", "preview_visibility_expanded"),
                                           (source, "space", "show_source_var"),
                                           (source, "Return", "show_source_var")):
                widget.focus_force()
                root.update()
                before = getattr(dialog, attribute)
                before = before.get() if attribute.endswith("_var") else before
                widget.event_generate(f"<KeyPress-{key}>")
                widget.event_generate(f"<KeyRelease-{key}>")
                root.update()
                after = getattr(dialog, attribute)
                after = after.get() if attribute.endswith("_var") else after
                binding = widget.bind_class(widget.winfo_class(), f"<Key-{key}>")
                if binding:
                    assert before != after, (widget.winfo_class(), key)
                key_results[f"{widget.winfo_class()}-{key}"] = {"native_binding": bool(binding), "activated": before != after}
            # Restore source with its own independent action; preserve role map.
            if dialog.show_source_var.get():
                source.invoke()
            if not dialog.preview_visibility_expanded:
                toggle.invoke()
                root.update()
            screenshot(dialog, f"{percent}-{width}-expanded.png")
            toggle.invoke()
            root.update()
            hidden_controls = set(descendants(body))
            current = toggle
            traversed = []
            for _ in range(24):
                current = current.tk_focusNext()
                assert current not in hidden_controls
                traversed.append(str(current))
            assert dialog._role_visibility_snapshot() == role_map
            checks.append({"scale_percent": percent, "tk_scaling": float(root.tk.call("tk", "scaling")),
                           "geometry": preview.geometry(), "collapsed_canvas_height": collapsed_height,
                           "expanded_canvas_height": expanded_height, "clipped_controls": clipped,
                           "focus_tool_escape": "passed", "hidden_tab_traversal": "passed",
                           "canvas_zoom_pan_selection": "passed", "keys": key_results})
        # Real Pause destroys the old window and saves only the existing preference format.
        root.after_idle(dialog._pause)
        outcome = dialog.show()
        assert not preview.winfo_exists()
        saved = json.loads((OUT / "ui-state.json").read_text(encoding="utf-8"))
        assert "preview_visibility_expanded" not in saved
        assert "preview_visibility_summary" not in saved
        for cached in (True, False):
            resumed = DXFImportDialog(root, SOURCE, initial_state=outcome.review_state,
                                      resume_review=True,
                                      initial_world_result=outcome.world_result if cached else None)
            root.update()
            assert not resumed.preview_visibility_expanded
            assert resumed.preview_visibility_summary_var.get() == "已顯示 6/8"
            resumed.window.destroy()
    root.destroy()

(OUT / "smoke-results.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(checks, ensure_ascii=False))
