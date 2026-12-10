"""Waler tab and its nested add draft; all engineering decisions use Workflow."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from .models import DXFImportError
from .waler_pair_models import WalerPairDefinition, WalerPairState, WalerSourceReference
from .waler_pair_view import draft_rows, addition_options, WalerDetails, WalerSettingsRow, pair_status


class WalerSettingsPage:
    def __init__(self, editor: Any, unit: int) -> None:
        self.editor, self.workflow, self.tab = editor, editor.workflow, editor.waler_tab
        tk, ttk = editor.dialog.tk, editor.dialog.ttk
        self.details = WalerDetails(self.workflow)
        self.rows = {}
        self.summary = tk.StringVar()
        ttk.Label(self.tab, textvariable=self.summary, wraplength=560).pack(fill='x', padx=12, pady=6)
        toolbar = ttk.Frame(self.tab)
        toolbar.pack(side='bottom', fill='x', padx=12, pady=6)
        self.add_button = ttk.Button(toolbar, text='人工新增', command=self.open_add)
        self.add_button.pack(side='left')
        self.remove_button = ttk.Button(toolbar, text='移除人工配對', command=self.remove, state='disabled')
        self.remove_button.pack(side='left', padx=6)
        ttk.Button(toolbar, text='詳細資訊', command=self.toggle_detail).pack(side='left')
        self.detail_frame = ttk.Frame(self.tab)
        self.detail = tk.Text(self.detail_frame, height=6, width=40, wrap='word', state='disabled')
        scroll = ttk.Scrollbar(self.detail_frame, command=self.detail.yview)
        self.detail.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y');self.detail.pack(fill='both', expand=True)
        self.expanded = False
        self.body = ttk.Frame(self.tab)
        self.body.pack(fill='both', expand=True, padx=12)
        self.body.rowconfigure(0, weight=1);self.body.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(self.body, columns=('first', 'second', 'origin', 'status'),
            show='headings', selectmode='browse', height=10, style='DoubleSupport.Treeview')
        for name, label, width in (('first', '第一圍令', 14), ('second', '第二圍令', 14), ('origin', '來源', 9), ('status', '狀態', 40)):
            self.tree.heading(name, text=label)
            self.tree.column(name, width=width*unit, minwidth=8*unit, anchor='w')
        self.tree.grid(row=0, column=0, sticky='nsew')
        vertical = ttk.Scrollbar(self.body, orient='vertical', command=self.tree.yview)
        horizontal = ttk.Scrollbar(self.body, orient='horizontal', command=self.tree.xview)
        vertical.grid(row=0, column=1, sticky='ns');horizontal.grid(row=1, column=0, sticky='ew')
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.bind('<<TreeviewSelect>>', self.selected)

    def selected_row(self) -> WalerSettingsRow | None:
        selection = self.tree.selection()
        return self.rows.get(selection[0]) if selection else None

    def refresh(self) -> None:
        selected = self.selected_row()
        try:
            rows, projection = draft_rows(self.workflow, self.editor.draft)
            cached = self.details.cached(self.editor.draft)
            if cached:
                statuses = {(item.pair, item.origin): item for item in cached.resolutions}
                rows = tuple(replace(row, status=pair_status(statuses[row.pair, row.origin], assessed=True))
                             if (row.pair, row.origin) in statuses else row for row in rows)
        except (DXFImportError, ValueError) as exc:
            self.summary.set(str(exc))
            self.add_button.configure(state='disabled');self.remove_button.configure(state='disabled')
            return
        self.rows = {row.key: row for row in rows}
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert('', 'end', iid=row.key, values=(row.first, row.second,
                '人工' if row.origin == 'manual' else '自動' if row.origin == 'auto' else '資料', row.status))
        if selected and selected.key in self.rows:
            self.tree.selection_set(selected.key)
        self.add_button.configure(state='disabled' if projection.quarantine.locked else 'normal')
        self.summary.set(f'已設定 {sum(r.occupies for r in projection.resolutions)} 組；變更於套用後生效。選取一組可查看詳細資訊。')
        self.selected()

    def show_detail(self, text: str) -> None:
        self.detail.configure(state='normal');self.detail.delete('1.0', 'end')
        self.detail.insert('1.0', text);self.detail.configure(state='disabled')

    def selected(self, _event: Any = None) -> None:
        row = self.selected_row()
        self.remove_button.configure(text='排除自動配對' if row and row.origin == 'auto' else '移除人工配對',
                                     state='normal' if row and row.removable else 'disabled')
        if not self.expanded:
            return
        try:
            self.show_detail(self.details.text(self.editor.draft, row) if row else '請選取一組。')
            if row and row.pair:
                assessed = self.details.assessment(self.editor.draft, row.pair, row.origin)
                if assessed:
                    self.tree.set(row.key, 'status', pair_status(assessed, assessed=True))
        except (DXFImportError, ValueError) as exc:
            self.show_detail(str(exc))
            self.add_button.configure(state='disabled');self.remove_button.configure(state='disabled')

    def toggle_detail(self) -> None:
        self.expanded = not self.expanded
        if self.expanded:
            self.detail_frame.pack(side='bottom', before=self.body, fill='x', padx=12, pady=6)
            self.selected()
        else:
            self.detail_frame.pack_forget()

    def remove(self) -> None:
        row = self.selected_row()
        if row is None or not row.removable:
            return
        try:
            self.editor.draft = self.workflow.remove_double_waler_from_draft(self.editor.draft, row.pair, origin=row.origin)
            self.editor.refresh()
        except DXFImportError as exc:
            self.editor.warn(exc)

    def open_add(self) -> None:
        if self.editor.child is not None and self.editor.child.winfo_exists():
            self.editor.child.lift();return
        try:
            options, unavailable = addition_options(self.workflow, self.editor.draft)
        except DXFImportError as exc:
            self.editor.warn(exc);return
        row = self.selected_row()
        previous = row.pair if row and row.resolution and row.resolution.state == WalerPairState.REQUIRES_REVIEW else None
        self.add_dialog = WalerAddDialog(self, options, unavailable, previous)


class WalerAddDialog:
    def __init__(self, page: WalerSettingsPage, options: dict[str, WalerSourceReference],
                  unavailable: dict[str, str], previous: WalerPairDefinition | None) -> None:
        self.page, self.editor, self.options, self.unavailable, self.previous = page, page.editor, options, unavailable, previous
        tk, ttk = self.editor.dialog.tk, self.editor.dialog.ttk
        self.window = tk.Toplevel(self.editor.window)
        self.editor.child = self.window
        self.window.title('人工新增雙圍令' if previous is None else '明確重建待確認雙圍令')
        self.window.transient(self.editor.window)
        self.window.protocol('WM_DELETE_WINDOW', self.editor.close_child)
        self.window.bind('<Escape>', lambda _event: (self.editor.close_child(), 'break')[-1])
        footer = ttk.Frame(self.window, padding=12);footer.pack(side='bottom', fill='x')
        ttk.Button(footer, text='取消', command=self.editor.close_child).pack(side='right', padx=(6, 0))
        self.add_button = ttk.Button(footer, text='加入配對', command=self.add, state='disabled');self.add_button.pack(side='right')
        self.frame = ttk.Frame(self.window, padding=12);self.frame.pack(fill='both', expand=True)
        self.frame.columnconfigure(1, weight=1)
        self.variables = (tk.StringVar(), tk.StringVar())
        self.boxes = []
        for index, label in enumerate(('第一圍令', '第二圍令')):
            ttk.Label(self.frame, text=label).grid(row=index, column=0, sticky='w', padx=(0, 12), pady=6)
            box = ttk.Combobox(self.frame, textvariable=self.variables[index], values=tuple(options), width=36)
            box.grid(row=index, column=1, sticky='ew', pady=6)
            box.bind('<KeyRelease>', self.assess);box.bind('<<ComboboxSelected>>', self.assess)
            self.boxes.append(box)
        self.summary = tk.StringVar(value='搜尋並選擇兩支不同既有圍令。' if previous is None else '選取目前兩支重新驗證；成功套用才消解舊待確認紀錄。')
        self.summary_label = ttk.Label(self.frame, textvariable=self.summary, wraplength=480, justify='left')
        self.summary_label.grid(row=2, column=0, columnspan=2, sticky='ew', pady=8)
        ttk.Button(self.frame, text='詳細資訊', command=self.toggle_detail).grid(row=3, column=0, sticky='w')
        self.detail_frame = ttk.Frame(self.frame)
        self.detail = tk.Text(self.detail_frame, height=7, width=45, wrap='word', state='disabled')
        scroll = ttk.Scrollbar(self.detail_frame, command=self.detail.yview)
        scroll.pack(side='right', fill='y');self.detail.pack(fill='both', expand=True);self.detail.configure(yscrollcommand=scroll.set)
        self.expanded = False;self.assessment = None;self.assessed_pair = None;self.detail_draft = None
        self.window.update_idletasks()
        self.window.minsize(min(self.window.winfo_reqwidth(), self.window.winfo_screenwidth()-40), self.window.winfo_reqheight())
        self.window.bind('<Configure>', self.resize)
        self.boxes[0].focus_set()

    def resize(self, event: Any) -> None:
        if event.widget == self.window:
            self.summary_label.configure(wraplength=max(240, event.width-32))

    def definition(self) -> WalerPairDefinition | None:
        refs = tuple(self.options.get(variable.get()) for variable in self.variables)
        if not all(refs):
            return None
        try:
            return WalerPairDefinition(*refs)
        except ValueError:
            return None

    def assess(self, _event: Any = None) -> None:
        for index, box in enumerate(self.boxes):
            text = self.variables[index].get().strip().casefold()
            box.configure(values=tuple(key for key in self.options if text in key.casefold() and key != self.variables[1-index].get()))
        pair = self.definition()
        self.assessed_pair = pair;self.assessment = None;self.detail_draft = None
        try:
            if pair:
                if self.previous:
                    staged = self.page.workflow.rebuild_double_waler_in_draft(self.editor.draft, self.previous, pair)
                    self.assessment = next(item for item in self.page.workflow.waler_pair_draft_projection(staged).resolutions
                                           if item.pair == pair and item.origin == 'manual' and item.occupies)
                else:
                    self.assessment = self.page.workflow.assess_double_waler_addition(self.editor.draft, pair)
            hints = [message for key, message in self.unavailable.items() if any(v.get().strip() and v.get().casefold() in key.casefold() for v in self.variables)]
            item = self.assessment
            self.summary.set(('可加入，先加入外層草稿。' if item.current_valid else '可加入；目前共同配置待驗證。') if item and item.can_add else
                             '；'.join(issue.message for issue in item.issues) if item else '\n'.join(hints) or '請從清單選擇兩支不同圍令；任意文字不會建立構件。')
            self.add_button.configure(state='normal' if item and item.can_add else 'disabled')
        except (DXFImportError, ValueError) as exc:
            self.summary.set(str(exc));self.add_button.configure(state='disabled')
        if self.expanded:
            self.render_detail()

    def render_detail(self) -> None:
        item = self.assessment
        lines = [self.summary.get()]
        if self.assessed_pair:
            from .waler_pair_view import WalerSettingsRow
            try:
                if self.detail_draft is None:
                    self.detail_draft = self.page.workflow.rebuild_double_waler_in_draft(self.editor.draft, self.previous, self.assessed_pair) if self.previous else self.page.workflow.add_double_waler_to_draft(self.editor.draft, self.assessed_pair)
                draft = self.detail_draft
                row = WalerSettingsRow('', self.assessed_pair, 'manual', '', '', '', item)
                lines.append(self.page.details.text(draft, row))
            except (DXFImportError, ValueError) as exc:
                self.assessment = None;item = None
                self.summary.set(str(exc));self.add_button.configure(state='disabled')
                lines = [str(exc)]
        if item:
            lines += [f'{issue.layer} · {issue.code}：{issue.message}' for issue in item.issues]
        self.detail.configure(state='normal');self.detail.delete('1.0', 'end');self.detail.insert('1.0', '\n'.join(lines));self.detail.configure(state='disabled')

    def toggle_detail(self) -> None:
        self.expanded = not self.expanded
        if self.expanded:
            self.detail_frame.grid(row=4, column=0, columnspan=2, sticky='nsew', pady=6);self.frame.rowconfigure(4, weight=1)
            self.render_detail()
        else:
            self.detail_frame.grid_remove()
        self.window.update_idletasks()
        self.window.minsize(min(self.window.winfo_reqwidth(), self.window.winfo_screenwidth()-40),
                            min(self.window.winfo_reqheight(), self.window.winfo_screenheight()-100))

    def add(self) -> None:
        pair = self.definition()
        if pair is None:
            return
        try:
            # Never accept the earlier UI assessment as commit authority.
            self.editor.draft = self.page.workflow.rebuild_double_waler_in_draft(self.editor.draft, self.previous, pair) if self.previous else self.page.workflow.add_double_waler_to_draft(self.editor.draft, pair)
            self.editor.close_child();self.editor.refresh()
            key = next((key for key, row in self.page.rows.items() if row.pair == pair and row.origin == 'manual'), None)
            if key:
                self.page.tree.selection_set(key);self.page.tree.see(key);self.page.selected()
        except (DXFImportError, ValueError) as exc:
            self.summary.set(str(exc));self.add_button.configure(state='disabled')
