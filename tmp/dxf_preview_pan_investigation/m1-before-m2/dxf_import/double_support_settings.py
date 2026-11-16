"""Presentation for configured double-support pairs and one nested add draft."""

from __future__ import annotations

from typing import Any

from .models import DXFImportError, DoubleSupportSetting, ManualDoubleSupportPair


class DoubleSupportSettingsEditor:
    def __init__(self, dialog: Any) -> None:
        self.dialog = dialog
        self.workflow = dialog.review_workflow
        self.draft = self.workflow.double_support_settings_draft()
        self.baseline = frozenset(self.draft.manual_pairs)
        self.child = None
        self.rows = {}
        tk, ttk = dialog.tk, dialog.ttk
        self.window = tk.Toplevel(dialog.window)
        dialog.double_support_settings_window = self.window
        self.window.title("雙路支撐／雙圍令設定")
        self.window.transient(dialog.window)
        self.window.minsize(560, 320)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _event: self.close())
        self.notebook = ttk.Notebook(self.window)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)
        self.support_tab = ttk.Frame(self.notebook)
        self.waler_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.support_tab, text="支撐")
        self.notebook.add(self.waler_tab, text="圍令")
        self.summary = tk.StringVar()
        ttk.Label(self.support_tab, textvariable=self.summary).pack(fill="x", padx=12, pady=(12, 6))
        body = ttk.Frame(self.support_tab)
        self.support_body = body
        body.pack(fill="both", expand=True, padx=12)
        unit = int(self.window.tk.call("font", "measure", "TkDefaultFont", "0"))
        line_height = int(self.window.tk.call("font", "metrics", "TkDefaultFont", "-linespace"))
        ttk.Style(self.window).configure("DoubleSupport.Treeview", rowheight=line_height + 8)
        self.tree = ttk.Treeview(body, columns=("first", "second", "origin", "status"),
                                 show="headings", selectmode="browse", height=10, style="DoubleSupport.Treeview")
        for name, label, width in (("first", "第一支撐", 14), ("second", "第二支撐", 14),
                                    ("origin", "來源", 9), ("status", "狀態", 40)):
            self.tree.heading(name, text=label)
            self.tree.column(name, width=width * unit, minwidth=8 * unit, stretch=True, anchor="w")
        scroll = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(body, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll.set, xscrollcommand=horizontal.set)
        horizontal.pack(side="bottom", fill="x")
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.selected)
        self.detail_var = tk.StringVar()
        self.detail = ttk.Label(self.support_tab, textvariable=self.detail_var, wraplength=640, justify="left")
        self.expanded = False
        toolbar = ttk.Frame(self.support_tab)
        body.pack_forget()
        toolbar.pack(side="bottom", fill="x", padx=12, pady=6)
        body.pack(fill="both", expand=True, padx=12)
        ttk.Button(toolbar, text="人工新增", command=self.open_add).pack(side="left")
        self.remove_button = ttk.Button(toolbar, text="移除人工配對", command=self.remove, state="disabled")
        self.remove_button.pack(side="left", padx=6)
        ttk.Button(toolbar, text="詳細資訊", command=self.toggle_detail).pack(side="left")
        self.waler_summary = tk.StringVar()
        ttk.Label(self.waler_tab, textvariable=self.waler_summary).pack(fill="x", padx=12, pady=6)
        waler_body = ttk.Frame(self.waler_tab)
        waler_body.pack(fill="both", expand=True, padx=12)
        waler_body.rowconfigure(0, weight=1)
        waler_body.columnconfigure(0, weight=1)
        self.waler_tree = ttk.Treeview(waler_body, columns=("first", "second", "origin", "status"),
            show="headings", selectmode="browse", height=10, style="DoubleSupport.Treeview")
        for name, label, width in (("first", "第一圍令", 14), ("second", "第二圍令", 14),
                                    ("origin", "來源", 16), ("status", "狀態", 40)):
            self.waler_tree.heading(name, text=label)
            self.waler_tree.column(name, width=width * unit, minwidth=8 * unit, stretch=True, anchor="w")
        self.waler_tree.grid(row=0, column=0, sticky="nsew")
        waler_scroll = ttk.Scrollbar(waler_body, orient="vertical", command=self.waler_tree.yview)
        waler_scroll.grid(row=0, column=1, sticky="ns")
        waler_horizontal = ttk.Scrollbar(waler_body, orient="horizontal", command=self.waler_tree.xview)
        waler_horizontal.grid(row=1, column=0, sticky="ew")
        self.waler_tree.configure(yscrollcommand=waler_scroll.set, xscrollcommand=waler_horizontal.set)
        self.waler_detail_var = tk.StringVar(value="選取一組查看雙圍令來源與驗證狀態。")
        self.waler_detail = ttk.Label(self.waler_tab, textvariable=self.waler_detail_var, wraplength=640, justify="left")
        self.waler_tree.bind("<<TreeviewSelect>>", self.selected_waler)
        self.unpair_waler_button = ttk.Button(self.waler_tab, text="解除配對", command=self.unpair_waler, state="disabled")
        waler_body.pack_forget()
        self.unpair_waler_button.pack(side="bottom", anchor="w", padx=12, pady=6)
        self.waler_detail.pack(side="bottom", fill="x", padx=12, pady=6)
        waler_body.pack(fill="both", expand=True, padx=12)
        footer = ttk.Frame(self.window)
        self.notebook.pack_forget()
        footer.pack(side="bottom", fill="x", padx=12, pady=(0, 12))
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(footer, text="取消", command=self.close).pack(side="right", padx=(6, 0))
        ttk.Button(footer, text="套用", command=self.apply).pack(side="right")
        self.window.bind("<Configure>", self.resize)
        self.refresh()
        self.window.focus_set()

    def resize(self, event: Any) -> None:
        if event.widget == self.window:
            self.detail.configure(wraplength=max(300, event.width - 32))
            self.waler_detail.configure(wraplength=max(300, event.width - 32))

    def close_child(self) -> None:
        if self.child is not None:
            self.child.destroy()
            self.child = None
        self.window.focus_set()

    def close(self) -> None:
        if self.child is not None:
            self.child.destroy()
            self.child = None
        self.window.destroy()
        self.dialog.double_support_settings_window = None
        self.dialog.double_support_settings_editor = None

    def warn(self, error: Exception) -> None:
        self.dialog._show_double_support_settings_error(error, parent=self.window)

    def refresh(self) -> None:
        try:
            settings = self.workflow.double_support_draft_settings(self.draft)
        except DXFImportError as exc:
            self.summary.set(str(exc))
            return
        selection = self.tree.selection()
        selected_key = self.rows[str(selection[0])].identity if selection else None
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        baseline = self.baseline
        for index, item in enumerate(settings):
            iid = str(index)
            self.rows[iid] = item
            self.tree.insert("", "end", iid=iid, values=(
                item.first_strut_id or "來源缺失：" + "／".join(item.identity[0]),
                item.second_strut_id or "來源缺失：" + "／".join(item.identity[1]),
                "人工" if item.origin == "manual" else "自動",
                "待套用" if item.origin == "manual" and item.definition not in baseline else item.status))
            if item.identity == selected_key:
                self.tree.selection_set(iid)
        valid = sum(item.valid for item in settings)
        self.summary.set(f"已設定 {len(settings)} 組 · 有效 {valid} 組 · 失效 {len(settings)-valid} 組。變更於套用後生效。")
        self.selected()
        self.refresh_walers()

    def refresh_walers(self) -> None:
        settings = self.workflow.double_waler_draft_settings(self.draft)
        selection = self.waler_tree.selection()
        selected = str(selection[0]) if selection else None
        self.waler_tree.delete(*self.waler_tree.get_children())
        self.waler_rows = {item.assembly_key: item for item in settings}
        for item in settings:
            pending = item.assembly_key in self.draft.unpair_double_walers
            self.waler_tree.insert("", "end", iid=item.assembly_key, values=(item.first_waler_id,
                item.second_waler_id, item.source, "待套用：解除配對" if pending else item.status))
        if selected in self.waler_rows:
            self.waler_tree.selection_set(selected)
        self.waler_summary.set(f"辨識 {len(settings)} 組雙圍令；各支規格仍可分別設定，於主畫面驗證。")
        self.selected_waler()

    def selected_waler(self, _event: Any = None) -> None:
        selection = self.waler_tree.selection()
        item = self.waler_rows.get(str(selection[0])) if selection else None
        self.unpair_waler_button.configure(state="normal" if item and not item.suppressed else "disabled")
        self.waler_detail_var.set("\n".join((item.source, item.status, *item.reasons)) if item else
                                  "選取一組查看雙圍令來源與驗證狀態。")

    def unpair_waler(self) -> None:
        selection = self.waler_tree.selection()
        if not selection:
            return
        try:
            self.draft = self.workflow.unpair_double_waler_in_draft(self.draft, str(selection[0]))
            self.refresh()
        except DXFImportError as exc:
            self.warn(exc)

    def selected_row(self) -> DoubleSupportSetting | None:
        selection = self.tree.selection()
        return self.rows.get(str(selection[0])) if selection else None

    def selected(self, _event: Any = None) -> None:
        item = self.selected_row()
        self.remove_button.configure(text="排除自動配對" if item and item.origin == "auto" else "移除人工配對",
                                     state="normal" if item else "disabled")
        self.detail_var.set(self.workflow.double_support_setting_detail(item) if item else "選取一組查看詳細資訊。")

    def toggle_detail(self) -> None:
        self.expanded = not self.expanded
        if self.expanded:
            self.detail.pack(side="bottom", before=self.support_body, fill="x", padx=12, pady=6)
        else:
            self.detail.pack_forget()

    def remove(self) -> None:
        item = self.selected_row()
        if item is None:
            return
        try:
            self.draft = self.workflow.remove_double_support_from_draft(self.draft, item.definition, origin=item.origin)
        except DXFImportError as exc:
            self.warn(exc)
            return
        self.refresh()

    def open_add(self) -> None:
        if self.child is not None and self.child.winfo_exists():
            self.child.lift()
            self.child.focus_force()
            return
        try:
            members, unavailable = self.workflow.double_support_addition_options(self.draft)
        except DXFImportError as exc:
            self.warn(exc)
            return
        tk, ttk = self.dialog.tk, self.dialog.ttk
        self.child = tk.Toplevel(self.window)
        self.child.title("人工新增雙路支撐")
        self.child.transient(self.window)
        self.child.protocol("WM_DELETE_WINDOW", self.close_child)
        self.child.bind("<Escape>", lambda _event: self.close_child())
        frame = ttk.Frame(self.child, padding=12)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        self.options = {member.id: member for member in members}
        self.unavailable = unavailable
        self.variables = (tk.StringVar(), tk.StringVar())
        boxes = []
        for row, label in enumerate(("第一支撐", "第二支撐")):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
            box = ttk.Combobox(frame, textvariable=self.variables[row], values=tuple(self.options), width=36)
            box.grid(row=row, column=1, sticky="ew", pady=6)
            box.bind("<KeyRelease>", self.assess)
            box.bind("<<ComboboxSelected>>", self.assess)
            boxes.append(box)
        self.boxes = tuple(boxes)
        self.add_summary = tk.StringVar(value="搜尋並選擇兩支支撐。")
        ttk.Label(frame, textvariable=self.add_summary, wraplength=480, justify="left").grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=8)
        self.add_detail_var = tk.StringVar()
        detail = ttk.Label(frame, textvariable=self.add_detail_var, wraplength=480, justify="left")
        expanded = [False]
        def toggle():
            expanded[0] = not expanded[0]
            if expanded[0]:
                detail.grid(row=4, column=0, columnspan=2, sticky="ew", pady=6)
            else:
                detail.grid_remove()
            self.child.update_idletasks()
            self.child.minsize(self.child.winfo_reqwidth(), self.child.winfo_reqheight())
        ttk.Button(frame, text="詳細資訊", command=toggle).grid(row=3, column=0, sticky="w")
        footer = ttk.Frame(frame)
        footer.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(footer, text="取消", command=self.close_child).pack(side="right", padx=(6, 0))
        self.add_button = ttk.Button(footer, text="加入", command=self.add, state="disabled")
        self.add_button.pack(side="right")
        self.child.update_idletasks()
        self.child.minsize(self.child.winfo_reqwidth(), self.child.winfo_reqheight())
        self.boxes[0].focus_set()

    def definition(self) -> ManualDoubleSupportPair | None:
        members = [self.options.get(variable.get()) for variable in self.variables]
        if any(member is None for member in members):
            return None
        try:
            return ManualDoubleSupportPair(*(member.source_handles for member in members))
        except ValueError:
            return None

    def assess(self, _event: Any = None) -> None:
        for index, box in enumerate(self.boxes):
            text = self.variables[index].get().strip().casefold()
            box.configure(values=tuple(identifier for identifier in self.options
                                       if text in identifier.casefold() and identifier != self.variables[1-index].get()))
        try:
            pair = self.definition()
            assessment = self.workflow.assess_double_support_addition(self.draft, pair) if pair else None
            hints = [message for identifier, message in self.unavailable.items()
                     if any(variable.get().strip() and variable.get().strip().casefold() in identifier.casefold()
                            for variable in self.variables)]
            self.add_summary.set(("可加入，將先加入外層草稿。" if assessment.valid else "；".join(assessment.reasons))
                                 if assessment else ("\n".join(hints) or "請從清單選擇兩支不同支撐，任意文字不會建立構件。"))
            self.add_detail_var.set(self.workflow.double_support_assessment_detail(assessment) if assessment else "")
            self.add_button.configure(state="normal" if assessment and assessment.valid else "disabled")
        except DXFImportError as exc:
            self.add_summary.set(str(exc))
            self.add_button.configure(state="disabled")

    def add(self) -> None:
        try:
            pair = self.definition()
            if pair is None:
                return
            self.draft = self.workflow.add_double_support_to_draft(self.draft, pair)
        except DXFImportError as exc:
            self.add_summary.set(str(exc))
            self.add_button.configure(state="disabled")
            return
        self.close_child()
        self.refresh()

    def apply(self) -> None:
        try:
            mutation = self.workflow.commit_double_support_settings(self.draft)
        except Exception as exc:
            self.warn(exc)
            return
        self.close()
        if mutation.changed:
            self.dialog._sync_review_workflow_state()
            self.dialog._refresh_result_views(rebuild_candidate_tree=False)
            self.dialog._show_workflow_confirmation_invalidations(mutation)
