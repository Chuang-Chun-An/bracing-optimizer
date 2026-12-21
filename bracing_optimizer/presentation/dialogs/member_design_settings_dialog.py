"""Three-page v2 editor; all changes remain in one isolated dialog draft."""

from __future__ import annotations

import copy
from collections.abc import Mapping
import tkinter as tk
from tkinter import ttk

from bracing_optimizer.domain.member_design import MATERIAL_USAGE_BY_ROLE, ZONE_ROLES, delete_member_form
from bracing_optimizer.domain.member_elevation import parse_elevation_m, format_elevation_m
from bracing_optimizer.domain.support_design import settings_from_data, rename_support_form
from .support_design_settings_dialog import SupportDesignSettingsDialog


class MemberDesignSettingsDialog(SupportDesignSettingsDialog):
    def __init__(self, parent, context, submit, *, on_close=None):
        self.current_beam = None
        existing = {beam['member_id']: beam for beam in context.settings.to_data()['beam_settings']}
        self.original_beam_ids = frozenset(existing)
        self.beams = {beam.member_id: copy.deepcopy(existing.get(beam.member_id, {
            'member_id': beam.member_id, 'form_id': None, 'elevation_mm': None})) for beam in context.beams}
        self.beam_members = {beam.member_id: beam for beam in context.beams}
        if set(existing) - set(self.beam_members):
            raise ValueError('設定草稿缺少托梁清冊，請重新開啟設定。')
        self.member_role = 'strut'
        self.form_role = 'strut'
        super().__init__(parent, context, submit, on_close=on_close)
        self.beam_page = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.beam_page, text='托梁')
        self._build_beam_page()
        self._load_beam(next(iter(self.beams), None))
        self.window.minsize(900, 760 if context.conversion else 660)

    def _build_conversion_notice(self):
        if self.context.conversion is None:
            return
        frame = ttk.LabelFrame(self.window, text='舊案整理草稿 — 確定前保留原專案', padding=6)
        frame.pack(fill='x', padx=12, pady=4)
        self.conversion_table = ttk.Treeview(frame, columns=('member', 'field', 'old', 'new'), show='headings', height=4)
        for key, label, width in (('member', '構件', 110), ('field', '項目', 90), ('old', '原值', 180), ('new', '目前草稿／待處理', 450)):
            self.conversion_table.heading(key, text=label)
            self.conversion_table.column(key, width=width)
        self.conversion_table.pack(fill='x')
        self.conversion_confirmed = tk.BooleanVar(self.window, False)
        self.conversion_checkbox = ttk.Checkbutton(frame, text='我已確認以上逐構件差異，採用目前設定', variable=self.conversion_confirmed)
        self.conversion_checkbox.pack(anchor='w')
        if self.context.conversion.open_paused_review is not None:
            line = ttk.Frame(frame)
            line.pack(fill='x')
            ttk.Button(line, text='整理暫停的 DXF 檢核…', command=self.context.conversion.open_paused_review).pack(side='left')
            self.conversion_paused_status = tk.StringVar(self.window, self.context.conversion.paused_status())
            ttk.Label(line, textvariable=self.conversion_paused_status).pack(side='left', padx=8)
        self._refresh_conversion_report()

    def _refresh_conversion_report(self):
        if not hasattr(self, 'conversion_table'):
            return
        from bracing_optimizer.application.design_conversion import conversion_report
        settings = settings_from_data(self._raw_settings())
        report = conversion_report(self.context.conversion.members, settings)
        if report != getattr(self, '_conversion_report', None):
            self.conversion_confirmed.set(False)
        self._conversion_report = report
        self.conversion_table.delete(*self.conversion_table.get_children())
        for difference in report.differences:
            def display(value):
                return format_elevation_m(value) + ' m' if difference.field == '高程' else value or '留白'
            self.conversion_table.insert('', 'end', values=(difference.label, difference.field,
                display(difference.old_value), display(difference.new_value)))
        for reason in report.unresolved:
            self.conversion_table.insert('', 'end', values=('', '須處理', '', reason))
        for reason in report.incomplete:
            self.conversion_table.insert('', 'end', values=('', '待完成', '', reason))
        self.conversion_checkbox.configure(state='disabled' if report.unresolved else 'normal')

    def _build_zone_page(self):
        self.zone_elevation = tk.StringVar(self.window)
        self.member_role_var = tk.StringVar(self.window, MATERIAL_USAGE_BY_ROLE[self.member_role])
        header = ttk.Frame(self.zone_page)
        header.pack(fill='x')
        ttk.Label(header, text='分區：').pack(side='left')
        self.zone_combo = ttk.Combobox(header, state='readonly', width=28)
        self.zone_combo.pack(side='left', padx=4)
        self.zone_combo.bind('<<ComboboxSelected>>', self._select_zone)
        ttk.Button(header, text='新增分區', command=self.add_zone).pack(side='left', padx=4)
        ttk.Button(header, text='刪除分區', command=self.delete_zone).pack(side='left', padx=4)
        fields = ttk.Frame(self.zone_page)
        fields.pack(fill='x', pady=8)
        ttk.Label(fields, text='名稱：').grid(row=0, column=0, sticky='w')
        self.zone_name_entry = ttk.Entry(fields, textvariable=self.zone_name, width=22)
        self.zone_name_entry.grid(row=0, column=1, sticky='ew', padx=4)
        ttk.Label(fields, text='共同中心高程（m）：').grid(row=0, column=2, sticky='e')
        self.zone_elevation_entry = ttk.Entry(fields, textvariable=self.zone_elevation, width=15)
        self.zone_elevation_entry.grid(row=0, column=3, sticky='ew', padx=4)
        fields.columnconfigure(1, weight=1)
        fields.columnconfigure(3, weight=1)
        self.zone_form_combos = {}
        for index, role in enumerate(ZONE_ROLES, 1):
            ttk.Label(fields, text=MATERIAL_USAGE_BY_ROLE[role] + '型式：').grid(row=index, column=0, sticky='w')
            combo = ttk.Combobox(fields, state='readonly')
            combo.grid(row=index, column=1, columnspan=3, sticky='ew', padx=4, pady=2)
            combo.bind('<<ComboboxSelected>>', lambda _event: self.sync_fields())
            self.zone_form_combos[role] = combo
        self.zone_material_label = ttk.Label(self.zone_page, text='', wraplength=920)
        self.zone_material_label.pack(fill='x')
        search = ttk.Frame(self.zone_page)
        search.pack(fill='x', pady=6)
        self.member_role_combo = ttk.Combobox(search, state='readonly', textvariable=self.member_role_var,
            values=tuple(MATERIAL_USAGE_BY_ROLE[r] for r in ZONE_ROLES), width=10)
        self.member_role_combo.pack(side='left', padx=(0, 8))
        self.member_role_combo.bind('<<ComboboxSelected>>', self._select_member_role)
        ttk.Label(search, text='搜尋構件：').pack(side='left')
        ttk.Entry(search, textvariable=self.search_var).pack(side='left', fill='x', expand=True)
        lists = ttk.Frame(self.zone_page)
        lists.pack(fill='both', expand=True)
        lists.columnconfigure(0, weight=1, uniform='lists')
        lists.columnconfigure(2, weight=1, uniform='lists')
        lists.rowconfigure(1, weight=1)
        ttk.Label(lists, text='未分區').grid(row=0, column=0, sticky='w')
        ttk.Label(lists, text='已加入本區').grid(row=0, column=2, sticky='w')
        self.left_list, self.right_list = self._member_list(lists, 0), self._member_list(lists, 2)
        for tree in (self.left_list, self.right_list):
            tree.heading('id', text='構件 ID')
        arrows = ttk.Frame(lists)
        arrows.grid(row=1, column=1, padx=9)
        self.move_right_button = ttk.Button(arrows, text='→', width=4, command=self.move_right)
        self.move_right_button.pack(pady=6)
        self.move_left_button = ttk.Button(arrows, text='←', width=4, command=self.move_left)
        self.move_left_button.pack(pady=6)
        self.width_var = tk.StringVar(self.window)
        self.width_label = ttk.Label(self.zone_page, textvariable=self.width_var, wraplength=920)
        self.width_label.pack(fill='x', pady=(8, 0))
        for entry in (self.zone_name_entry, self.zone_elevation_entry):
            entry.bind('<FocusOut>', lambda _event: self.sync_fields())
            entry.bind('<Return>', lambda _event: self.sync_fields())

    def _build_form_page(self):
        self.form_role_var = tk.StringVar(self.window, MATERIAL_USAGE_BY_ROLE[self.form_role])
        header = ttk.Frame(self.form_page)
        header.pack(fill='x')
        ttk.Label(header, text='型式種類：').pack(side='left')
        self.form_role_combo = ttk.Combobox(header, state='readonly', textvariable=self.form_role_var,
                                           values=tuple(MATERIAL_USAGE_BY_ROLE.values()), width=12)
        self.form_role_combo.pack(side='left')
        self.form_role_combo.bind('<<ComboboxSelected>>', self._select_form_role)
        super()._build_form_page()
        ttk.Label(self.form_page, text='型式種類固定；同一型式可被多個分區引用。型式不收納構件。').pack(anchor='w', pady=6)

    def _build_beam_page(self):
        self.beam_list = ttk.Treeview(self.beam_page, columns=('id', 'form', 'height'), show='headings', height=6)
        for key, label in (('id', '托梁'), ('form', '型式'), ('height', '中心高程（m）')):
            self.beam_list.heading(key, text=label)
        self.beam_list.pack(fill='both', expand=True)
        self.beam_list.bind('<<TreeviewSelect>>', self._select_beam)
        fields = ttk.Frame(self.beam_page)
        fields.pack(fill='x', pady=8)
        ttk.Label(fields, text='托梁型式：').grid(row=0, column=0)
        self.beam_form_combo = ttk.Combobox(fields, state='readonly', width=36)
        self.beam_form_combo.grid(row=0, column=1, padx=4)
        self.beam_form_combo.bind('<<ComboboxSelected>>', lambda _event: self.sync_fields())
        self.beam_elevation = tk.StringVar(self.window)
        ttk.Label(fields, text='中心高程（m）：').grid(row=0, column=2)
        self.beam_elevation_entry = ttk.Entry(fields, textvariable=self.beam_elevation, width=16)
        self.beam_elevation_entry.grid(row=0, column=3, padx=4)
        self.beam_elevation_entry.bind('<FocusOut>', lambda _event: self.sync_fields())
        self.beam_elevation_entry.bind('<Return>', lambda _event: self.sync_fields())
        self.beam_relations = tk.StringVar(self.window)
        ttk.Label(self.beam_page, text='實際關聯（唯讀）').pack(anchor='w')
        ttk.Label(self.beam_page, textvariable=self.beam_relations, wraplength=920, justify='left').pack(fill='x', pady=8)

    def _raw_settings(self, forms=None, zones=None, beams=None):
        return {'format_version': 2, 'forms': list((self.forms if forms is None else forms).values()),
            'zones': list((self.zones if zones is None else zones).values()),
            'assignments': [{'role': self.members[key].role, 'member_id': self.members[key].member_id or key, 'zone_id': zone}
                            for key, zone in self.assignments.items() if zone is not None],
            'beam_settings': [beam for beam in (self.beams if beams is None else beams).values()
                              if beam['member_id'] in self.original_beam_ids or beam['form_id'] is not None or beam['elevation_mm'] is not None]}

    def sync_fields(self) -> bool:
        if self._syncing or not self.window.winfo_exists():
            return False
        self._syncing = True
        try:
            forms, zones, beams = copy.deepcopy(self.forms), copy.deepcopy(self.zones), copy.deepcopy(self.beams)
            if self.current_zone in zones:
                zones[self.current_zone].update(name=self.zone_name.get().strip(), elevation_mm=parse_elevation_m(self.zone_elevation.get()),
                    form_ids={role: self._role_form_ids[role][combo.current()] if 0 <= combo.current() < len(self._role_form_ids[role]) else None
                              for role, combo in self.zone_form_combos.items()})
            if self.current_form in forms:
                forms[self.current_form]['material_spec'] = self.form_material.get().strip()
            if self.current_beam in beams:
                index = self.beam_form_combo.current()
                beams[self.current_beam].update(form_id=self._beam_form_ids[index] if 0 <= index < len(self._beam_form_ids) else None,
                                               elevation_mm=parse_elevation_m(self.beam_elevation.get()))
            settings = settings_from_data(self._raw_settings(forms, zones, beams))
            new_id = self.form_id.get().strip()
            if self.current_form in forms:
                settings = rename_support_form(settings, self.current_form, new_id)
            raw = settings.to_data()
            self.forms, self.zones = {f['id']: f for f in raw['forms']}, {z['id']: z for z in raw['zones']}
            configured_beams = {b['member_id']: b for b in raw['beam_settings']}
            self.beams = {key: configured_beams.get(key, {'member_id': key, 'form_id': None, 'elevation_mm': None}) for key in self.beams}
            if self.current_form in forms:
                self.current_form = new_id
                self.form_id.set(new_id)
                self.reserved_ids.add(new_id)
            self.error_var.set('')
            self._refresh_catalog()
            self._refresh_members()
            self._refresh_conversion_report()
            return True
        except (ValueError, KeyError) as exc:
            self.error_var.set(str(exc))
            return False
        finally:
            self._syncing = False

    def _refresh_catalog(self):
        self._zone_ids = list(self.zones)
        self.zone_combo.configure(values=tuple(f"{key} / {zone['name']}" for key, zone in self.zones.items()))
        self.zone_combo.current(self._zone_ids.index(self.current_zone)) if self.current_zone in self._zone_ids else self.zone_combo.set('')
        self._role_form_ids = {}
        for role, combo in self.zone_form_combos.items():
            ids = [None, *(key for key, form in self.forms.items() if form['role'] == role)]
            self._role_form_ids[role] = ids
            combo.configure(values=('', *(f"{key} / {self.forms[key]['material_spec'] or '材料留白'}" for key in ids[1:])))
            selected = self.zones.get(self.current_zone, {}).get('form_ids', {}).get(role)
            combo.current(ids.index(selected) if selected in ids else 0)
        self.zone_material_label.configure(text='四種類構件共用分區中心高程；沒有構件的種類可留空型式。')
        self.form_list.delete(*self.form_list.get_children())
        for key, form in self.forms.items():
            if form['role'] != self.form_role:
                continue
            references = [z['name'] for z in self.zones.values() if key in z['form_ids'].values()]
            references += [self.beam_members[b['member_id']].label for b in self.beams.values() if b['form_id'] == key]
            self.form_list.insert('', 'end', iid=key, values=(key, form['material_spec'], '、'.join(references)))
        if self.current_form and self.form_list.exists(self.current_form):
            self.form_list.selection_set(self.current_form)
        options = self.context.material_options
        values = options.get(self.form_role, ()) if isinstance(options, Mapping) else options
        self.form_material_combo.configure(values=('', *values))
        if hasattr(self, 'beam_list'):
            self._refresh_beams()

    def _load_zone(self, identifier):
        self.zone_elevation.set(format_elevation_m(self.zones.get(identifier, {}).get('elevation_mm'), unset=''))
        super()._load_zone(identifier)

    def _load_form(self, identifier):
        if self.forms.get(identifier, {}).get('role') != self.form_role:
            identifier = next((key for key, form in self.forms.items() if form['role'] == self.form_role), None)
        super()._load_form(identifier)

    def delete_zone(self):
        if not self.sync_fields() or self.current_zone is None:
            return
        if self.current_zone in self.assignments.values():
            self.error_var.set('此分區仍有構件，請先移出或改派。')
            return
        self.zones.pop(self.current_zone)
        self._load_zone(next(iter(self.zones), None))

    def _select_member_role(self, _event=None):
        role = next(r for r in ZONE_ROLES if MATERIAL_USAGE_BY_ROLE[r] == self.member_role_var.get())
        if not self.sync_fields():
            self.member_role_var.set(MATERIAL_USAGE_BY_ROLE[self.member_role])
            return
        self.member_role = role
        self._selected_member = None
        for tree in (self.left_list, self.right_list):
            tree.selection_remove(*tree.selection())
            tree.focus('')
        self._refresh_members()

    def _select_form_role(self, _event=None):
        role = next(r for r in MATERIAL_USAGE_BY_ROLE if MATERIAL_USAGE_BY_ROLE[r] == self.form_role_var.get())
        if not self.sync_fields():
            self.form_role_var.set(MATERIAL_USAGE_BY_ROLE[self.form_role])
            return
        self.form_role = role
        self._load_form(next((key for key, form in self.forms.items() if form['role'] == role), None))

    def add_zone(self):
        if not self.sync_fields():
            return
        identifier = self._allocate('Z')
        name = f'分區{len(self.zones) + 1}'
        while name.casefold() in {z['name'].casefold() for z in self.zones.values()}:
            name += '新'
        self.zones[identifier] = {'id': identifier, 'name': name, 'elevation_mm': None,
                                  'form_ids': dict.fromkeys(ZONE_ROLES)}
        self._load_zone(identifier)

    def add_form(self):
        if self.sync_fields():
            identifier = self._allocate('T')
            self.forms[identifier] = {'id': identifier, 'role': self.form_role, 'material_spec': ''}
            self._load_form(identifier)

    def delete_form(self):
        if not self.sync_fields() or self.current_form is None:
            return
        try:
            delete_member_form(settings_from_data(self._raw_settings()), self.current_form)
        except ValueError as exc:
            self.error_var.set(str(exc))
            return
        self.forms.pop(self.current_form)
        self._load_form(next((key for key, form in self.forms.items() if form['role'] == self.form_role), None))

    def _refresh_members(self):
        if not hasattr(self, 'left_list'):
            return
        for tree in (self.left_list, self.right_list):
            selection = tree.selection()
            tree.delete(*tree.get_children())
            for key, member in self.members.items():
                if member.role != self.member_role:
                    continue
                zone = self.assignments.get(key)
                name = self.zones.get(zone, {}).get('name', '')
                inside = self.current_zone is not None and zone == self.current_zone
                if tree is self.right_list and not inside or tree is self.left_list and (zone is not None or not member.eligible):
                    continue
                if self.search_var.get().casefold() not in f'{member.label} {key} {name} {member.shared_group}'.casefold():
                    continue
                tree.insert('', 'end', iid=key, values=(member.label or key, name, member.reason or member.shared_group))
            tree.selection_set(tuple(key for key in selection if tree.exists(key)))
        self._refresh_width()
        self._refresh_conversion_report()

    def _refresh_width(self):
        member = self.members.get(self._selected_member)
        if member is None:
            self.width_var.set('')
            return
        zone = self.zones.get(self.assignments.get(member.key), {})
        form_id = zone.get('form_ids', {}).get(member.role)
        form = self.forms.get(form_id, {})
        if member.role != 'strut':
            self.width_var.set(f"{member.label}｜{zone.get('name', '未分區')}／{form_id or '未選型式'}／"
                               f"{form.get('material_spec') or '材料留白'}｜{format_elevation_m(zone.get('elevation_mm'))} m")
            self.width_label.configure(foreground='#37474f')
            return
        from bracing_optimizer.domain.section_width import compare_support_width
        comparison = compare_support_width(member.source_width, form.get('material_spec', ''))
        status = '無法比較' if comparison.status == 'not_comparable' else '寬度相符' if comparison.status == 'match' else f'寬度差 {comparison.absolute_difference:g} mm'
        self.width_var.set(f"{member.label}｜{zone.get('name', '未分區')}／{form_id or '未選型式'}／{form.get('material_spec') or '材料留白'}\n"
                           f"圖面寬度 {comparison.source_width if comparison.source_width is not None else '—'} mm；"
                           f"設計寬度 {comparison.design_width if comparison.design_width is not None else '—'} mm；{status}")
        self.width_label.configure(foreground='#9a6700' if comparison.status == 'mismatch' else '#37474f')

    def _refresh_beams(self):
        self.beam_list.delete(*self.beam_list.get_children())
        for key, beam in self.beams.items():
            self.beam_list.insert('', 'end', iid=key, values=(self.beam_members[key].label, beam['form_id'] or '', format_elevation_m(beam['elevation_mm'])))
        self._beam_form_ids = [None, *(key for key, form in self.forms.items() if form['role'] == 'beam')]
        self.beam_form_combo.configure(values=('', *(str(key) for key in self._beam_form_ids[1:])))
        selected = self.beams.get(self.current_beam, {}).get('form_id')
        self.beam_form_combo.current(self._beam_form_ids.index(selected) if selected in self._beam_form_ids else 0)
        if self.current_beam is not None:
            self.beam_list.selection_set(self.current_beam)
        # The preview recomputes every connection in the drawing, so run it only
        # while its text is on screen; selecting the page syncs and lands here.
        if self.context.beam_relations_preview is not None and self.notebook.select() == str(self.beam_page):
            settings = settings_from_data(self._raw_settings())
            if settings != getattr(self, '_beam_preview_settings', None):
                self.beam_relations.set('正在更新關聯…')
                self.beam_page.update_idletasks()
                try:
                    self._beam_preview_relations = self.context.beam_relations_preview(settings)
                except Exception:
                    self.beam_relations.set('關聯無法更新，請查看錯誤訊息。')
                    raise
                self._beam_preview_settings = settings
            self.beam_relations.set('\n'.join(self._beam_preview_relations.get(self.current_beam, ())) or '目前沒有有效或可定位的關聯。')

    def _load_beam(self, identifier):
        self.current_beam = identifier
        beam = self.beams.get(identifier, {})
        self.beam_elevation.set(format_elevation_m(beam.get('elevation_mm'), unset=''))
        member = self.beam_members.get(identifier)
        self.beam_relations.set('\n'.join(member.relations) or member.reason or '目前沒有有效關聯。' if member else '')
        self._refresh_beams()
        enabled = member is not None and member.eligible
        self.beam_form_combo.configure(state='readonly' if enabled else 'disabled')
        self.beam_elevation_entry.configure(state='normal' if enabled else 'disabled')

    def _select_beam(self, _event=None):
        selected = self.beam_list.selection()
        if selected and selected[0] != self.current_beam:
            if self.sync_fields():
                self._load_beam(selected[0])
            elif self.current_beam:
                self.beam_list.selection_set(self.current_beam)

    def apply(self):
        try:
            if not self.sync_fields():
                return
            settings = settings_from_data(self._raw_settings())
            if self.context.conversion is not None:
                report = self._conversion_report
                if report.unresolved:
                    raise ValueError('舊設定尚有待處理項目，請先改派、拆區或統一設定。')
                if report.differences and not self.conversion_confirmed.get():
                    raise ValueError('請先確認逐構件的材料、高程及分區差異。')
                accepted = self.submit(settings, {}, acknowledged=report.differences)
            else:
                accepted = self.submit(settings, {})
            if accepted or self.context.conversion is None and settings == self.context.settings:
                self.close()
            else:
                self.error_var.set('修改尚未套用；可繼續編輯或取消。')
        except (ValueError, KeyError) as exc:
            self.error_var.set(str(exc))
