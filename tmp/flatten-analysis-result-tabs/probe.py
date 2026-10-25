import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import tkinter as tk
from main import SupportInputApp
from tests.test_result_history_ui import ResultHistoryUITests
from PIL import ImageGrab

root = tk.Tk()
case = ResultHistoryUITests()
case.root = root
app, batch, first, second = case.full_app()
app.history_panel.plans.selection_set(second)
app.batch_history_panel.plans.selection_set(first)
root.update()
root.state('normal')
for size in ('900x600', '1024x768'):
    root.geometry(size)
    app.notebook.select(app.results_tab)
    root.update()
    for tab, panel in ((app.member_results_tab, app.history_panel), (app.batch_results_tab, app.batch_history_panel)):
        app.analysis_notebook.select(tab)
        root.update()
        print(size, panel.view, 'root', root.winfo_geometry(), 'notebook', app.analysis_notebook.winfo_geometry())
        for name, widget in (('source', panel.source_tree), ('hint', panel.selection_hint), ('plans', panel.plans), ('toggle', panel.toggle_button), ('canvas', panel.canvas), ('details', panel.details), ('footer', app.results_footer)):
            print(name, widget.winfo_geometry(), widget.winfo_viewable())
        root.lift()
        root.update()
        ImageGrab.grab(window=root.winfo_id()).save(Path(__file__).parent / f'{size}-{panel.view}.png')
for identifier in root.tk.call('after', 'info'):
    root.after_cancel(identifier)
root.destroy()
