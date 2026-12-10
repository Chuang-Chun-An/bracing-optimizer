"""One two-page draft editor, with owner-specific data and submit callbacks."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import copy
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk

from bracing_optimizer.domain.section_width import compare_support_width
from bracing_optimizer.domain.support_design import SupportDesignSettings, rename_support_form, settings_from_data
from bracing_optimizer.domain.member_design import MemberDesignSettings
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
    role: str = "strut"
    member_id: str = ""


@dataclass(frozen=True)
class DesignDialogBeam:
    member_id: str
    label: str
    relations: tuple[str, ...] = ()
    eligible: bool = True
    reason: str = ""


@dataclass(frozen=True)
class DesignConversionContext:
    members: tuple
    open_paused_review: Callable[[], None] | None = None
    paused_status: Callable[[], str] | None = None


@dataclass(frozen=True)
class DesignDialogContext:
    settings: SupportDesignSettings | MemberDesignSettings
    members: tuple[DesignDialogMember, ...]
    material_options: tuple[str, ...] | Mapping[str, tuple[str, ...]]
    owner_label: str
    beams: tuple[DesignDialogBeam, ...] = ()
    conversion: object | None = None
    beam_relations_preview: Callable[[MemberDesignSettings], Mapping[str, tuple[str, ...]]] | None = None


class SupportDesignSettingsDialog:
    def __new__(cls, parent, context, *args, **kwargs):
        if cls is SupportDesignSettingsDialog and isinstance(context.settings, MemberDesignSettings):
            from .member_design_settings_dialog import MemberDesignSettingsDialog
            return object.__new__(MemberDesignSettingsDialog)
        return object.__new__(cls)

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
        self._syncing = False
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
        self.form_id = tk.StringVar(self.window)
        self.form_material = tk.StringVar(self.window)
        self.search_var = tk.StringVar(self.window)
        self.notebook = ttk.Notebook(self.window)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(12, 4))
        self.zone_page, self.form_page = ttk.Frame(self.notebook, padding=10), ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.zone_page, text="設計分區")
        self.notebook.add(self.form_page, text="構件型式" if isinstance(context.settings, MemberDesignSettings) else "支撐型式")
        self._build_zone_page()
        self._build_form_page()
        self._build_conversion_notice()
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
        self._current_page = self.notebook.select()
        self.notebook.bind("<<NotebookTabChanged>>", self._select_page)
        self.window.grab_set()

    def _build_conversion_notice(self):
        pass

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
        ttk.Label(lists, text="未分區").grid(row=0, column=0, sticky="w")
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
        self.form_list = ttk.Treeview(page, columns=("id", "material", "zones"), show="headings", selectmode="browse")
        for key, label in (("id", "識別碼"), ("material", "材料規格"), ("zones", "引用分區")):
            self.form_list.heading(key, text=label)
            self.form_list.column(key, width=150, minwidth=80)
        self.form_list.pack(fill="both", expand=True, pady=8)
        self.form_list.bind("<<TreeviewSelect>>", self._select_form)
        fields = ttk.Frame(page)
        fields.pack(fill="x")
        ttk.Label(fields, text="識別碼：").grid(row=0, column=0)
        self.form_id_entry = ttk.Entry(fields, textvariable=self.form_id)
        self.form_id_entry.grid(row=0, column=1, padx=4, sticky="ew")
        ttk.Label(fields, text="材料：").grid(row=0, column=2)
        self.form_material_combo = ttk.Combobox(fields, textvariable=self.form_material, state="readonly",
                                               values=("", *self.context.material_options))
        self.form_material_combo.grid(row=0, column=3, padx=4, sticky="ew")
        fields.columnconfigure(1, weight=1)
        fields.columnconfigure(3, weight=1)
        self.form_id_entry.bind("<FocusOut>", lambda _event: self.sync_fields())
        self.form_id_entry.bind("<Return>", lambda _event: self.sync_fields())
        self.form_material_combo.bind("<<ComboboxSelected>>", lambda _event: self.sync_fields())

    def sync_fields(self) -> bool:
        """Adopt a complete valid draft; keep invalid text available for correction."""
        if self._syncing or not self.window.winfo_exists():
            return False
        self._syncing = True
        try:
            forms, zones = copy.deepcopy(self.forms), copy.deepcopy(self.zones)
            if self.current_zone in zones:
                index = self.zone_form_combo.current()
                zones[self.current_zone].update(name=self.zone_name.get().strip(),
                    form_id=self._form_ids[index] if 0 <= index < len(self._form_ids) else None)
            if self.current_form in forms:
                forms[self.current_form]["material_spec"] = self.form_material.get().strip()
            settings = settings_from_data({"format_version": 1, "forms": list(forms.values()), "zones": list(zones.values())})
            new_id = self.form_id.get().strip()
            if self.current_form in forms:
                settings = rename_support_form(settings, self.current_form, new_id)
            raw = settings.to_data()
            self.forms = {item["id"]: item for item in raw["forms"]}
            self.zones = {item["id"]: item for item in raw["zones"]}
            if self.current_form in forms:
                self.current_form = new_id
                self.form_id.set(new_id)
                self.reserved_ids.add(new_id)
            self.error_var.set("")
            self._refresh_catalog()
            self._refresh_members()
            return True
        except (ValueError, KeyError) as exc:
            self.error_var.set(str(exc))
            return False
        finally:
            self._syncing = False

    def _select_page(self, _event=None):
        selected = self.notebook.select()
        if selected == self._current_page:
            return
        if self.sync_fields():
            self._current_page = selected
        else:
            self.notebook.select(self._current_page)

    def _refresh_catalog(self):
        self._zone_ids = list(self.zones)
        self.zone_combo.configure(values=tuple(f"{key} / {value['name']}" for key, value in self.zones.items()))
        if self.current_zone in self._zone_ids:
            self.zone_combo.current(self._zone_ids.index(self.current_zone))
        else:
            self.zone_combo.set("")
        self._form_ids = [None, *self.forms]
        self.zone_form_combo.configure(values=("", *(f"{key} / {value['material_spec']}" for key, value in self.forms.items())))
        form_id = self.zones.get(self.current_zone, {}).get("form_id")
        self.zone_form_combo.current(self._form_ids.index(form_id) if form_id in self._form_ids else 0)
        self.zone_material_label.configure(text="材料：" + (self.forms.get(form_id, {}).get("material_spec") or "—（空白）"))
        self.form_list.delete(*self.form_list.get_children())
        for key, value in self.forms.items():
            used = "、".join(zone["name"] for zone in self.zones.values() if zone["form_id"] == key)
            self.form_list.insert("", "end", iid=key, values=(key, value["material_spec"], used))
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
        self.form_id.set(identifier or "")
        self.form_material.set(value.get("material_spec", ""))
        self._refresh_catalog()

    def _select_zone(self, _event=None):
        index = self.zone_combo.current()
        selected = self._zone_ids[index] if 0 <= index < len(self._zone_ids) else None
        if selected != self.current_zone:
            if self.sync_fields():
                self._load_zone(selected)
            else:
                self.zone_combo.current(self._zone_ids.index(self.current_zone))

    def _select_form(self, _event=None):
        selection = self.form_list.selection()
        selected = selection[0] if selection else None
        if selected is not None and selected != self.current_form:
            if self.sync_fields():
                self._load_form(selected)
            elif self.current_form in self.forms:
                self.form_list.selection_set(self.current_form)

    def _allocate(self, prefix):
        index = 1
        while f"{prefix}{index:02d}" in self.reserved_ids:
            index += 1
        identifier = f"{prefix}{index:02d}"
        self.reserved_ids.add(identifier)
        return identifier

    def add_zone(self):
        if not self.sync_fields():
            return
        identifier = self._allocate("Z")
        name = f"分區{len(self.zones) + 1}"
        while name.casefold() in {zone["name"].casefold() for zone in self.zones.values()}:
            name += "新"
        self.zones[identifier] = {"id": identifier, "name": name, "form_id": None}
        self._load_zone(identifier)

    def delete_zone(self):
        if not self.sync_fields():
            return
        if self.current_zone is None:
            return
        if self.current_zone in self.assignments.values():
            self.error_var.set("此分區仍有支撐，請先移出或改派。")
            return
        self.zones.pop(self.current_zone, None)
        self._load_zone(next(iter(self.zones), None))

    def add_form(self):
        if not self.sync_fields():
            return
        identifier = self._allocate("T")
        self.forms[identifier] = {"id": identifier, "name": identifier, "material_spec": ""}
        self._load_form(identifier)

    def delete_form(self):
        if not self.sync_fields():
            return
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
                if tree is self.right_list and not inside or tree is self.left_list and (zone_id is not None or not member.eligible):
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
        self._move_members(self.left_list, self.right_list, self.current_zone)

    def move_left(self):
        self._move_members(self.right_list, self.left_list, None)

    def _move_members(self, source, destination, zone_id: str | None) -> None:
        order = source.get_children()
        selected = set(source.selection()).intersection(order)
        if not selected:
            return
        if not self.sync_fields():
            return
        if zone_id is not None:
            selected = {key for key in selected if self.assignments.get(key) is None}
            if not selected:
                return
        first = next(index for index, key in enumerate(order) if key in selected)
        following = [key for key in order[first + 1:] if key not in selected]
        preceding = [key for key in reversed(order[:first]) if key not in selected]
        for key in selected:
            if zone_id is None:
                self.assignments.pop(key, None)
            else:
                self.assignments[key] = zone_id
        self._refresh_members()
        destination.selection_remove(*destination.selection())
        destination.focus("")
        source.selection_remove(*source.selection())
        next_key = next((key for key in (*following, *preceding) if source.exists(key)), None)
        source.focus(next_key or "")
        if next_key is not None:
            source.selection_set(next_key)
            source.see(next_key)
        self._selected_member = next_key
        self._refresh_width()
        source.focus_set()

    def _select_member(self, tree):
        selected = tree.selection()
        if selected:
            self._selected_member = selected[0]
            self._refresh_width()

    def _refresh_width(self):
        member = self.members.get(self._selected_member)
        if member is None:
            self.width_var.set("")
            self.width_label.configure(foreground="#37474f")
            return
        zone = self.zones.get(self.assignments.get(member.key), {})
        form = self.forms.get(zone.get("form_id"), {})
        comparison = compare_support_width(member.source_width, form.get("material_spec", ""))
        source = "—" if comparison.source_width is None else f"{comparison.source_width:g} mm"
        design = "—" if comparison.design_width is None else f"{comparison.design_width:g} mm"
        status = ("無法比較" if comparison.status == "not_comparable" else
                  f"差異 {comparison.absolute_difference:g} mm" if comparison.status == "mismatch" else "寬度相符")
        self.width_var.set(f"{member.label or member.key}｜DXF 資訊：程式辨識寬度 {source}\n"
                           f"工程資訊：{zone.get('name', '未分區')}／{form.get('id', '')}／{form.get('material_spec', '')}；"
                           f"設計寬度 {design}；{status}")
        self.width_label.configure(foreground="#9a6700" if comparison.status == "mismatch" else "#37474f")

    def apply(self):
        try:
            if not self.sync_fields():
                return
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
