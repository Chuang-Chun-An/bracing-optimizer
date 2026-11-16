"""Short-lived synthetic GUI for manual preview validation; never saves a Project."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tkinter as tk
from main import SupportInputApp
from tests.test_main_preview_popout import _layout_app

mode = sys.argv[1]
root = tk.Tk()
app = SupportInputApp(root)
if mode == "configured":
    fixture, surface = _layout_app("pending")
    app.project_data = fixture.project_data
    app._project_results = fixture._project_results
    surface.dispose()
    for table in ("walers", "struts", "braces"):
        app._refresh_tree(table)
    app._refresh_results_tree()
    app.update_preview()
    app._sync_preview_to_geometry_selection("walers", "waler", 0)
app._select_results_tab()
app.project_dirty = False
root.title(f"Preview Validation QA - {mode}")
root.geometry("1280x760+20+20")
root.protocol("WM_DELETE_WINDOW", root.destroy)
root.after(300000, root.destroy)
root.mainloop()
