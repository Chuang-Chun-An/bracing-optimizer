"""One two-page draft editor, with owner-specific data and submit callbacks."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk

from bracing_optimizer.domain.section_width import compare_support_width
from bracing_optimizer.domain.support_design import SupportDesignSettings, settings_from_data
from window_layout import configure_responsive_dialog


@dataclass(frozen=True)
class DesignDialogMember:
    key: str
    label: str
    zone_id: str | None = None
    eligible: bool = True
    reason: str = ""
    source_width: float | None = None
    shared_group: str = ""


@dataclass(frozen=True)
class DesignDialogContext:
    settings: SupportDesignSettings
    members: tuple[DesignDialogMember, ...]
    material_options: tuple[str, ...]
    owner_label: str


class SupportDesignSettingsDialog:
    def __init__(
        self, parent, context: DesignDialogContext,
        submit: Callable[[SupportDesignSettings, Mapping[str, str | None]], bool],
        *, on_close: Callable[[], None] | None = None,
    ):
        self.context, self.submit, self.on_close = context, submit, on_close
        self.members = {member.key: member for member in context.members}
        if len(self.members) != len(context.members):
            raise ValueError("支撐來源不唯一，請先修正識別問題。")
        raw = context.settings.to_data()
        self.forms = {item["id"]: item for item in raw["forms"]}
        self.zones = {item["id"]: item for item in raw["zones"]}
        self.assignments = {member.key: member.zone_id for member in context.members if member.zone_id is not None}
        self.reserved_ids = set(self.forms) | set(self.zones)
        self.current_zone = None
        self.current_form = None
        self._selected_member = None
        self._closed = False
        self.previous_grab = parent.grab_current()
        self.window = tk.Toplevel(parent)
        self.window.title(f"設計分區與型式 — {context.owner_label}")
        self.window.transient(parent)
        configure_responsive_dialog(self.window, parent, preferred_width=1040, preferred_height=760,
                                    minimum_width=820, minimum_height=560)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _event: self.close())
        self.window.bind("<Destroy>", self._destroyed, add="+")
        self.error_var = tk.StringVar(self.window, "")
        self.zone_name = tk.StringVar(self.window)
        self.form_name = tk.StringVar(self.window)
        self.form_material = tk.StringVar(self.window)
        self.search_var = tk.StringVar(self.window)
        self.notebook = ttk.Notebook(self.window)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(12, 4))
        self.zone_page, self.form_page = ttk.Frame(self.notebook, padding=10), ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.zone_page, text="設計分區")
        self.notebook.add(self.form_page, text="支撐型式")
        self._build_zone_page()
        self._build_form_page()
        ttk.Label(self.window, textvariable=self.error_var, foreground="#b71c1c", wraplength=950).pack(fill="x", padx=14)
        footer = ttk.Frame(self.window, padding=10)
        footer.pack(fill="x")
        self.cancel_button = ttk.Button(footer, text="取消", command=self.close)
        self.cancel_button.pack(side="right", padx=6)
        self.apply_button = ttk.Button(footer, text="確定", command=self.apply)
        self.apply_button.pack(side="right", padx=6)
        self._refresh_catalog()
        self._load_zone(next(iter(self.zones), None))
        self._load_form(next(iter(self.forms), None))
        self.search_var.trace_add("write", lambda *_: self._refresh_members())
        self.notebook.bind("<<NotebookTabChanged>>", lambda _event: self.sync_fields())
        self.window.grab_set()

    def _build_zone_page(self):
        page = self.zone_page
        header = ttk.Frame(page)
        header.pack(fill="x")
        ttk.Label(header, text="分區：").pack(side="left")
        self.zone_combo = ttk.Combobox(header, state="readonly", width=30)
        self.zone_combo.pack(side="left", padx=4)
        self.zone_combo.bind("<<ComboboxSelected>>", self._select_zone)
        ttk.Button(header, text="新增分區", command=self.add_zone).pack(side="left", padx=4)
        ttk.Button(header, text="刪除分區", command=self.delete_zone).pack(side="left", padx=4)
        fields = ttk.Frame(page)
        fields.pack(fill="x", pady=8)
        ttk.Label(fields, text="名稱：").grid(row=0, column=0)
        self.zone_name_entry = ttk.Entry(fields, textvariable=self.zone_name, width=24)
        self.zone_name_entry.grid(row=0, column=1, padx=4, sticky="ew")
        ttk.Label(fields, text="型式：").grid(row=0, column=2)
        self.zone_form_combo = ttk.Combobox(fields, state="readonly", width=42)
        self.zone_form_combo.grid(row=0, column=3, padx=4, sticky="ew")
        self.zone_form_combo.bind("<<ComboboxSelected>>", lambda _event: self.sync_fields())
        fields.columnconfigure(3, weight=1)
        self.zone_material_label = ttk.Label(page, text="材料：—")
        self.zone_material_label.pack(anchor="w")
        search = ttk.Frame(page)
        search.pack(fill="x", pady=6)
        ttk.Label(search, text="搜尋支撐：").pack(side="left")
        ttk.Entry(search, textvariable=self.search_var).pack(side="left", fill="x", expand=True)
        lists = ttk.Frame(page)
        lists.pack(fill="both", expand=True)
        lists.columnconfigure(0, weight=1, uniform="lists")
        lists.columnconfigure(2, weight=1, uniform="lists")
        lists.rowconfigure(1, weight=1)
        ttk.Label(lists, text="未加入本區").grid(row=0, column=0, sticky="w")
        ttk.Label(lists, text="已加入本區").grid(row=0, column=2, sticky="w")
        self.left_list = self._member_list(lists, 0)
        self.right_list = self._member_list(lists, 2)
        arrows = ttk.Frame(lists)
        arrows.grid(row=1, column=1, padx=9)
        self.move_right_button = ttk.Button(arrows, text="→", width=4, command=self.move_right)
        self.move_right_button.pack(pady=6)
        self.move_left_button = ttk.Button(arrows, text="←", width=4, command=self.move_left)
        self.move_left_button.pack(pady=6)
        self.width_var = tk.StringVar(self.window, "選取支撐以查看材料及寬度。")
        self.width_label = ttk.Label(page, textvariable=self.width_var, wraplength=930)
        self.width_label.pack(fill="x", pady=(10, 0))
        for entry in (self.zone_name_entry,):
            entry.bind("<FocusOut>", lambda _event: self.sync_fields())
            entry.bind("<Return>", lambda _event: self.sync_fields())

    def _member_list(self, parent, column):
        host = ttk.Frame(parent)
        host.grid(row=1, column=column, sticky="nsew")
        tree = ttk.Treeview(host, columns=("id", "zone", "detail"), show="headings", selectmode="extended", height=10)
        for key, text, width in (("id", "支撐 ID", 95), ("zone", "目前分區", 100), ("detail", "雙路／待處理原因", 160)):
            tree.heading(key, text=text)
            tree.column(key, width=width, minwidth=60, stretch=True)
        scroll = ttk.Scrollbar(host, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        tree.bind("<<TreeviewSelect>>", lambda _event: self._select_member(tree))
        return tree

    def _build_form_page(self):
        page = self.form_page
        buttons = ttk.Frame(page)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="新增型式", command=self.add_form).pack(side="left", padx=4)
        ttk.Button(buttons, text="刪除型式", command=self.delete_form).pack(side="left", padx=4)
        self.form_list = ttk.Treeview(page, columns=("id", "name", "material", "zones"), show="headings", selectmode="browse")
        for key, label in (("id", "識別碼"), ("name", "名稱"), ("material", "材料規格"), ("zones", "引用分區")):
            self.form_list.heading(key, text=label)
            self.form_list.column(key, width=150, minwidth=80)
        self.form_list.pack(fill="both", expand=True, pady=8)
        self.form_list.bind("<<TreeviewSelect>>", self._select_form)
        fields = ttk.Frame(page)
        fields.pack(fill="x")
        ttk.Label(fields, text="名稱：").grid(row=0, column=0)
        self.form_name_entry = ttk.Entry(fields, textvariable=self.form_name)
        self.form_name_entry.grid(row=0, column=1, padx=4, sticky="ew")
        ttk.Label(fields, text="材料：").grid(row=0, column=2)
        self.form_material_combo = ttk.Combobox(fields, textvariable=self.form_material, state="readonly",
                                               values=("", *self.context.material_options))
        self.form_material_combo.grid(row=0, column=3, padx=4, sticky="ew")
        fields.columnconfigure(1, weight=1)
        fields.columnconfigure(3, weight=1)
        self.form_name_entry.bind("<FocusOut>", lambda _event: self.sync_fields())
        self.form_name_entry.bind("<Return>", lambda _event: self.sync_fields())
        self.form_material_combo.bind("<<ComboboxSelected>>", lambda _event: self.sync_fields())

    def _save_zone(self):
        if self.current_zone in self.zones:
            self.zones[self.current_zone]["name"] = self.zone_name.get().strip()
            index = self.zone_form_combo.current()
            self.zones[self.current_zone]["form_id"] = self._form_ids[index] if 0 <= index < len(self._form_ids) else None

    def _save_form(self):
        if self.current_form in self.forms:
            self.forms[self.current_form].update(name=self.form_name.get().strip(), material_spec=self.form_material.get().strip())

    def sync_fields(self):
        self._save_zone()
        self._save_form()
        self._refresh_catalog()
        self._refresh_members()

    def _refresh_catalog(self):
        self._zone_ids = list(self.zones)
        self.zone_combo.configure(values=tuple(f"{key} / {value['name']}" for key, value in self.zones.items()))
        if self.current_zone in self._zone_ids:
            self.zone_combo.current(self._zone_ids.index(self.current_zone))
        else:
            self.zone_combo.set("")
        self._form_ids = [None, *self.forms]
        self.zone_form_combo.configure(values=("", *(f"{key} / {value['name']} / {value['material_spec']}" for key, value in self.forms.items())))
        form_id = self.zones.get(self.current_zone, {}).get("form_id")
        self.zone_form_combo.current(self._form_ids.index(form_id) if form_id in self._form_ids else 0)
        self.zone_material_label.configure(text="材料：" + (self.forms.get(form_id, {}).get("material_spec") or "—（空白）"))
        self.form_list.delete(*self.form_list.get_children())
        for key, value in self.forms.items():
            used = "、".join(zone["name"] for zone in self.zones.values() if zone["form_id"] == key)
            self.form_list.insert("", "end", iid=key, values=(key, value["name"], value["material_spec"], used))
        if self.current_form in self.forms:
            self.form_list.selection_set(self.current_form)

    def _load_zone(self, identifier):
        self.current_zone = identifier
        self.zone_name.set(self.zones.get(identifier, {}).get("name", ""))
        self._refresh_catalog()
        self._refresh_members()

    def _load_form(self, identifier):
        self.current_form = identifier
        value = self.forms.get(identifier, {})
        self.form_name.set(value.get("name", ""))
        self.form_material.set(value.get("material_spec", ""))
        self._refresh_catalog()

    def _select_zone(self, _event=None):
        index = self.zone_combo.current()
        selected = self._zone_ids[index] if 0 <= index < len(self._zone_ids) else None
        if selected != self.current_zone:
            self._save_zone()
            self._save_form()
            self._load_zone(selected)

    def _select_form(self, _event=None):
        selection = self.form_list.selection()
        selected = selection[0] if selection else None
        if selected is not None and selected != self.current_form:
            self._save_form()
            self._save_zone()
            self._load_form(selected)

    def _allocate(self, prefix):
        index = 1
        while f"{prefix}{index:02d}" in self.reserved_ids:
            index += 1
        identifier = f"{prefix}{index:02d}"
        self.reserved_ids.add(identifier)
        return identifier

    def add_zone(self):
        self.sync_fields()
        identifier = self._allocate("Z")
        name = f"分區{len(self.zones) + 1}"
        while name.casefold() in {zone["name"].casefold() for zone in self.zones.values()}:
            name += "新"
        self.zones[identifier] = {"id": identifier, "name": name, "form_id": None}
        self._load_zone(identifier)

    def delete_zone(self):
        if self.current_zone is None:
            return
        if self.current_zone in self.assignments.values():
            self.error_var.set("此分區仍有支撐，請先移出或改派。")
            return
        self.zones.pop(self.current_zone, None)
        self._load_zone(next(iter(self.zones), None))

    def add_form(self):
        self.sync_fields()
        identifier = self._allocate("T")
        self.forms[identifier] = {"id": identifier, "name": f"型式{len(self.forms) + 1}", "material_spec": ""}
        self._load_form(identifier)

    def delete_form(self):
        if self.current_form is None:
            return
        if any(zone["form_id"] == self.current_form for zone in self.zones.values()):
            self.error_var.set("此型式仍被分區引用，請先改用其他型式或留白。")
            return
        self.forms.pop(self.current_form, None)
        self._load_form(next(iter(self.forms), None))

    def _refresh_members(self):
        if not hasattr(self, "left_list"):
            return
        for tree in (self.left_list, self.right_list):
            selected = tree.selection()
            tree.delete(*tree.get_children())
            for key, member in self.members.items():
                zone_id = self.assignments.get(key)
                name = self.zones.get(zone_id, {}).get("name", "")
                inside = self.current_zone is not None and zone_id == self.current_zone
                if tree is self.right_list and not inside or tree is self.left_list and (inside or not member.eligible):
                    continue
                if self.search_var.get().casefold() not in f"{member.label} {key} {name} {member.shared_group}".casefold():
                    continue
                tree.insert("", "end", iid=key, values=(member.label or key, name, member.reason or member.shared_group))
            tree.selection_set(tuple(key for key in selected if tree.exists(key)))
        self._refresh_width()

    def move_right(self):
        if self.current_zone is None:
            self.error_var.set("請先建立或選擇設計分區。")
            return
        self._save_zone()
        for key in self.left_list.selection():
            self.assignments[key] = self.current_zone
        self._refresh_members()

    def move_left(self):
        for key in self.right_list.selection():
            self.assignments.pop(key, None)
        self._refresh_members()

    def _select_member(self, tree):
        selected = tree.selection()
        if selected:
            self._selected_member = selected[0]
            self._refresh_width()

    def _refresh_width(self):
        member = self.members.get(self._selected_member)
        if member is None:
            return
        zone = self.zones.get(self.assignments.get(member.key), {})
        form = self.forms.get(zone.get("form_id"), {})
        comparison = compare_support_width(member.source_width, form.get("material_spec", ""))
        source = "—" if comparison.source_width is None else f"{comparison.source_width:g} mm"
        design = "—" if comparison.design_width is None else f"{comparison.design_width:g} mm"
        status = ("無法比較" if comparison.status == "not_comparable" else
                  f"差異 {comparison.absolute_difference:g} mm" if comparison.status == "mismatch" else "寬度相符")
        self.width_var.set(f"{member.label or member.key}｜DXF 資訊：程式辨識寬度 {source}\n"
                           f"工程資訊：{zone.get('name', '未分區')}／{form.get('name', '')}／{form.get('material_spec', '')}；"
                           f"設計寬度 {design}；{status}")
        self.width_label.configure(foreground="#9a6700" if comparison.status == "mismatch" else "#37474f")

    def apply(self):
        try:
            self.sync_fields()
            settings = settings_from_data({"format_version": 1, "forms": list(self.forms.values()), "zones": list(self.zones.values())})
            assignments = {key: self.assignments.get(key) for key in self.members}
            original = {member.key: member.zone_id for member in self.context.members}
            accepted = self.submit(settings, assignments)
            if accepted or settings == self.context.settings and assignments == original:
                self.close()
            else:
                self.error_var.set("修改尚未套用；可繼續編輯或取消。")
        except (ValueError, KeyError) as exc:
            self.error_var.set(str(exc))

    def close(self):
        if self.window.winfo_exists():
            self.window.destroy()

    def _destroyed(self, event):
        if event.widget is not self.window or self._closed:
            return
        self._closed = True
        try:
            if self.previous_grab is not None and self.previous_grab.winfo_exists():
                self.previous_grab.grab_set()
        except tk.TclError:
            pass
        if self.on_close is not None:
            self.on_close()
