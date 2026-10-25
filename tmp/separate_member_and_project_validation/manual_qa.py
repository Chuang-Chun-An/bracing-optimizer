"""Disposable UI fixture. Never loads/saves an actual project."""
import json
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from main import SupportInputApp
from tests.test_engineering_input_change_impact import project
from bracing_optimizer.application.project_results import ProjectResultModel

root = tk.Tk()
app = SupportInputApp(root)
root.title('Validation levels QA - memory only')
root.geometry('1400x900+10+10')
app.project_data = project()
app._project_results = ProjectResultModel()
app.project_dirty = False
for table in ('walers', 'struts', 'braces'):
    app._refresh_tree(table)
app.notebook.select(app.engineering_workspace)
app.engineering_notebook.select(app.table_tabs['struts'])
app.treeviews['struts'].selection_set('struts_0')
app._load_strut_detail(0)
app._has_modified_waler_results = lambda *args, **kwargs: False
app._confirm_engineering_impact = lambda *args: True
controls = tk.Toplevel(root)
controls.title('Validation QA controls')
controls.geometry('900x100+10+20')
row = ttk.Frame(controls, padding=8)
row.pack(fill='both', expand=True)


def fix():
    app.strut_detail_vars['ColumnPositions'].set('7000')


def readiness():
    app._cancel_engineering_draft()
    app.struts[0]['TargetJackRegions'] = [99]
    app._member_draft = app._new_member_draft('struts', 0)
    app._load_strut_detail(0)
    app._refresh_tree('struts')


def waler():
    if app._check_calculation_preparation('single_waler', 'W1'):
        from tkinter import messagebox
        messagebox.showinfo('QA W1', 'W1 通過共用計算前檢查；此測試不啟動搜尋。', parent=root)


for label, command in [('套用草稿', app._apply_engineering_draft), ('修正柱位7000', fix),
                       ('取消修改', app._cancel_engineering_draft), ('載入未就緒情境', readiness),
                       ('驗證資料', app.validate_data), ('檢查W1', waler),
                       ('檢查S1', lambda: app._check_calculation_preparation('single_support', 'S1'))]:
    ttk.Button(row, text=label, command=command).pack(side='left', padx=3)
app.strut_detail_vars['ColumnPositions'].set('12000')
state_path = Path(__file__).with_name('manual-state.json')


def record():
    state_path.write_text(json.dumps({'formal': app.struts[0], 'draft': app._member_draft.values,
        'modified': app._member_draft_modified(), 'status': app.strut_detail_status_var.get()},
        ensure_ascii=False, indent=2), encoding='utf-8')
    root.after(300, record)


root.protocol('WM_DELETE_WINDOW', root.destroy)
controls.protocol('WM_DELETE_WINDOW', root.destroy)
record()
root.mainloop()
