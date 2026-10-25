"""Disposable real Windows-DPI visual fixture; never writes a project file."""
import ctypes
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import tkinter as tk
from unittest.mock import patch
from main import SupportInputApp
from bracing_optimizer.application.project_results import ProjectResultModel
from tests.test_engineering_input_change_impact import project

log = Path(__file__).with_name("dpi-visual-runtime.json")
root = tk.Tk()
with patch.object(SupportInputApp, "_load_main_ui_state", return_value={}):
    app = SupportInputApp(root)
app.project_data = project()
app._project_results = ProjectResultModel()
app.project_dirty = False
app.project_dirty_reason = ""
identifier = "S5-長支撐編號視覺驗收-" * 5
app.struts[0].update(StrutID=identifier, ColumnPositions="2000,4000,6000")
app.project_data.member_elevations["struts"].pop("S1", None)
app.project_data.member_elevations["struts"][identifier] = 0
app.struts[0]["RequiredJoints"] = [
    {"position": 4500, "jack_side": "any"},
    {"position": 6000, "jack_side": "any"},
    {"position": 7000, "jack_side": "any"},
]
for table in ("walers", "struts", "braces"):
    app._refresh_tree(table)
app.notebook.select(app.engineering_workspace)
app.engineering_notebook.select(app.table_tabs["struts"])
tree = app.treeviews["struts"]
tree.selection_set("struts_0")
app._load_strut_detail(0)
root.title("Engineering Draft DPI QA - memory fixture")
root.state("zoomed")

def observe():
    dpi = ctypes.windll.user32.GetDpiForWindow(root.winfo_id())
    draft = getattr(app, "_member_draft", None)
    log.write_text(json.dumps({
        "dpi": dpi, "tk_scaling": root.tk.call("tk", "scaling"),
        "window_size": [root.winfo_width(), root.winfo_height()],
        "formal": app.struts[0],
        "draft": None if draft is None else draft.values,
        "dirty": app.project_dirty,
    }, ensure_ascii=False, indent=2), encoding="utf8")
    root.after(500, observe)

root.protocol("WM_DELETE_WINDOW", root.destroy)
observe()
root.mainloop()
