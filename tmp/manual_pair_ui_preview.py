import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
from dxf_import.double_support_settings import DoubleSupportSettingsEditor
from tests.test_dxf_manual_double_support import drawing, strut, workflow

root = tk.Tk()
root.title("DXF 配對介面驗證")
root.geometry("280x80+40+40")
ratio = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
root.tk.call("tk", "scaling", 96 / 72 * ratio)
review = workflow(drawing(strut("S1", 0.), strut("S2", 1000.), strut("S19", 3000.), strut("S36", 4280.)))
dialog = SimpleNamespace(tk=tk, ttk=ttk, window=root, review_workflow=review,
    _sync_review_workflow_state=lambda: None, _refresh_result_views=lambda **kw: None,
    _show_workflow_confirmation_invalidations=lambda mutation: None)
editor = DoubleSupportSettingsEditor(dialog)
editor.window.geometry("+140+160")
editor.open_add()
editor.child.geometry("+260+270")
editor.variables[0].set("S19")
editor.variables[1].set("S36")
editor.assess()
root.after(240000, root.destroy)
root.mainloop()
