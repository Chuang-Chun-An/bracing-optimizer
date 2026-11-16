"""Main-window member draft state and explicit editing interactions."""

from __future__ import annotations

import copy
import tkinter as tk
from dataclasses import dataclass, field
from tkinter import ttk

from bracing_optimizer.application.engineering_draft import parse_engineering_draft
from bracing_optimizer.application.project_data import GEOMETRY_TABLES, TABLE_SPECS
from bracing_optimizer.domain.member_elevation import format_elevation_m
from .input_problems import EngineeringProblemPresentation


def member_source_facts(data, table: str, identifier: str) -> tuple:
    """The optional traced conditions belonging to the edited member."""
    state = data.engineering_constraint_sources
    if state is None or table != "struts":
        return ()
    records = tuple(item for item in state.fields if item.host_id == identifier)
    keys = {part.source_key for record in records for part in record.contributions if part.source_key}
    return records, tuple(item for item in state.sources if item.key in keys), state.geometry_policy


@dataclass
class MemberDraft:
    table: str
    index: int
    baseline: dict
    elevation_mm: int | None
    source_facts: tuple
    values: dict = field(default_factory=dict)
    elevation_text: str = ""
    version: int = 0

    @property
    def identifier(self) -> str:
        return str(self.baseline[TABLE_SPECS[self.table]["id_field"]]).strip()


class EngineeringMemberEditing(EngineeringProblemPresentation):
    """UI-only draft ownership; Application still validates and commits."""

    def _new_member_draft(self, table: str, index: int) -> MemberDraft:
        data = self._ensure_project_data()
        row = copy.deepcopy(data.rows(table)[index])
        identifier = str(row[TABLE_SPECS[table]["id_field"]]).strip()
        elevation = data.member_elevations[table].get(identifier)
        return MemberDraft(table, index, row, elevation, member_source_facts(data, table, identifier),
                           copy.deepcopy(row), format_elevation_m(elevation, unset=""))

    def _ensure_member_draft(self, table: str, index: int) -> MemberDraft | None:
        draft = getattr(self, "_member_draft", None)
        if draft is not None and (draft.table, draft.index) == (table, index):
            if not self._member_draft_modified():
                current = self._new_member_draft(table, index)
                if (current.baseline, current.elevation_mm, current.source_facts) != (draft.baseline, draft.elevation_mm, draft.source_facts):
                    self._member_draft = current
                    return current
            return draft
        if draft is not None and not self._resolve_pending_engineering_draft():
            return None
        self._member_draft = self._new_member_draft(table, index)
        return self._member_draft

    def _capture_member_draft(self) -> None:
        if getattr(self, "_draft_restoring", False):
            return
        draft = getattr(self, "_member_draft", None)
        if draft is None:
            return
        variables = (getattr(self, "strut_detail_vars", {}) if draft.table == "struts"
                     else getattr(self, "geometry_detail_vars", {}).get(draft.table, {}))
        for name, variable in variables.items():
            value = variable.get()
            original = draft.baseline.get(name, "")
            draft.values[name] = original if value == self._format_display_value(original) else value
        elevation = getattr(self, "member_elevation_vars", {}).get(draft.table)
        if elevation is not None:
            draft.elevation_text = elevation.get()
        if draft.table == "struts" and hasattr(self, "required_joint_vars"):
            labels = {"不限": "any", "": "any", "以內": "inside", "以外": "outside"}
            draft.values["RequiredJoints"] = [
                {"position": position.get(), "jack_side": labels.get(side.get(), side.get())}
                for position, side in self.required_joint_vars
            ]

    def _parse_member_draft(self, draft: MemberDraft):
        return parse_engineering_draft(
            self._ensure_project_data(), draft.table, draft.baseline,
            draft.values, draft.elevation_text, field_label=self._field_label,
        )

    def _member_draft_modified(self) -> bool:
        draft = getattr(self, "_member_draft", None)
        if draft is None:
            return False
        parsed = self._parse_member_draft(draft)
        baseline = parse_engineering_draft(
            self._ensure_project_data(), draft.table, draft.baseline, draft.baseline,
            format_elevation_m(draft.elevation_mm, unset=""), field_label=self._field_label,
        )
        if (parsed.row != baseline.row or parsed.errors != baseline.errors
                or parsed.elevation_mm is not None and parsed.elevation_mm != draft.elevation_mm):
            return True
        if not parsed.valid:
            # Compound parsing may retain the old row on failure. Preserve
            # malformed input differences without treating Tk string slots as
            # different from unchanged persisted numeric/blank slots.
            def value_key(value):
                if isinstance(value, dict):
                    if set(value) == {"position", "jack_side"}:
                        position = "" if value["position"] is None else str(value["position"]).strip()
                        if position.isascii() and position.isdigit():
                            position = str(int(position))
                        return (position, value["jack_side"] or "any") if position else ("", "any")
                    return tuple((key, value_key(item)) for key, item in sorted(value.items()))
                if isinstance(value, (list, tuple)):
                    return tuple(value_key(item) for item in value)
                return "" if value is None else str(value).strip()
            for field in ("JackCount", "TargetJackRegions", "RequiredJoints"):
                current, original = value_key(draft.values.get(field)), value_key(draft.baseline.get(field))
                if field == "TargetJackRegions" and isinstance(current, tuple) and isinstance(original, tuple):
                    current, original = tuple(sorted(current)), tuple(sorted(original))
                if current != original:
                    return True
        return False

    def _member_draft_status(self, message: str, *, error: bool = False) -> None:
        draft = getattr(self, "_member_draft", None)
        if draft is None:
            return
        variable = (getattr(self, "strut_detail_status_var", None) if draft.table == "struts"
                    else getattr(self, "geometry_detail_status_vars", {}).get(draft.table))
        label = (getattr(self, "strut_detail_status_label", None) if draft.table == "struts"
                 else getattr(self, "geometry_detail_status_labels", {}).get(draft.table))
        if variable is not None:
            variable.set(message)
        if label is not None:
            label.configure(foreground="#b71c1c" if error else "#555555")
            if error and draft.table in getattr(self, "_engineering_problem_views", {}):
                label.configure(textvariable="", text="尚未套用；請查看下方問題清單，可繼續修正或取消修改。")
            elif variable is not None:
                label.configure(textvariable=variable)

    def _mark_member_draft_row(self) -> None:
        """Use a textual row marker, independently of error colors."""
        for table in GEOMETRY_TABLES:
            tree = getattr(self, "treeviews", {}).get(table)
            if tree is None or not hasattr(tree, "set"):
                continue
            for row_id in tree.get_children():
                index = self._item_id_to_index(row_id)
                if index is None or "No" not in tuple(tree["columns"]):
                    continue
                draft = getattr(self, "_member_draft", None)
                pending = draft is not None and (table, index) == (draft.table, draft.index) and self._member_draft_modified()
                tree.set(row_id, "No", f"{index + 1} · 未套用" if pending else str(index + 1))

    def _member_draft_control_changed(self, table: str) -> None:
        draft = getattr(self, "_member_draft", None)
        if draft is None or draft.table != table or getattr(self, "_draft_restoring", False):
            return
        before = copy.deepcopy(draft.values), draft.elevation_text
        if table == "struts":
            self._draft_restoring = True
            try:
                projector = getattr(self, "_project_support_design_draft", None)
                if callable(projector):
                    projector()
                for position, side in getattr(self, "required_joint_vars", ()):
                    if not position.get().strip() and side.get() != "不限":
                        side.set("不限")
                if hasattr(self, "required_joint_vars"):
                    self._set_required_joint_settings_enabled(True)
            finally:
                self._draft_restoring = False
        self._capture_member_draft()
        if before != (draft.values, draft.elevation_text):
            draft.version += 1
        # Immediately withdraw any projection onto values from an older draft.
        # Revalidation itself stays on completion events, not every keystroke.
        self._render_engineering_problems()
        self._member_draft_status("尚未套用" if self._member_draft_modified() else "")
        self._mark_member_draft_row()

    def _bind_member_draft_variables(self, table: str) -> None:
        variables = (self.strut_detail_vars if table == "struts" else self.geometry_detail_vars[table])
        all_vars = list(variables.values())
        if table in getattr(self, "member_elevation_vars", {}):
            all_vars.append(self.member_elevation_vars[table])
        if table == "struts":
            all_vars.extend(value for pair in self.required_joint_vars for value in pair)
        for variable in all_vars:
            variable.trace_add("write", lambda *_args, name=table: self._member_draft_control_changed(name))
        widgets = (getattr(self, "strut_detail_widgets", {}) if table == "struts" else
                   getattr(self, "geometry_detail_widgets", {}).get(table, {}))
        targets = list(widgets.values())
        if table in getattr(self, "member_elevation_entries", {}):
            targets.append(self.member_elevation_entries[table])
        if table == "struts":
            targets.extend(widget for pair in self.required_joint_widgets for widget in pair)
        for widget in targets:
            widget.bind("<FocusOut>", self._queue_engineering_problem_refresh, add="+")
            widget.bind("<<ComboboxSelected>>", self._queue_engineering_problem_refresh, add="+")
        tree = self.treeviews.get(table)
        if tree is not None and "No" in tree["columns"]:
            tree.column("No", width=110, minwidth=95, stretch=False)

    def _prepare_member_detail_load(self, table: str, index: int) -> bool:
        if getattr(self, "_applying_member_draft", False):
            self._draft_restoring = True
            return True
        draft = self._ensure_member_draft(table, index)
        if draft is None:
            self._restore_member_selection()
            return False
        self._draft_restoring = True
        return True

    def _restore_member_draft_controls(self, table: str, index: int) -> None:
        draft = getattr(self, "_member_draft", None)
        try:
            if draft is None or (draft.table, draft.index) != (table, index):
                return
            variables = (getattr(self, "strut_detail_vars", {}) if table == "struts"
                         else getattr(self, "geometry_detail_vars", {}).get(table, {}))
            for name, variable in variables.items():
                variable.set(self._format_display_value(draft.values.get(name, "")))
            elevation = getattr(self, "member_elevation_vars", {}).get(table)
            if elevation is not None:
                elevation.set(draft.elevation_text)
            if table == "struts":
                projector = getattr(self, "_project_support_design_draft", None)
                if callable(projector):
                    projector()
                labels = {"any": "不限", "inside": "以內", "outside": "以外"}
                for (position, side), slot in zip(getattr(self, "required_joint_vars", ()), draft.values["RequiredJoints"]):
                    position.set("" if slot["position"] is None else str(slot["position"]))
                    side.set(labels.get(slot["jack_side"], slot["jack_side"]))
                self._update_strut_jack_summary(draft.values)
                if hasattr(self, "required_joint_vars"):
                    self._set_required_joint_settings_enabled(True)
        finally:
            self._draft_restoring = False
        self._member_draft_status("尚未套用" if self._member_draft_modified() else "")
        self._mark_member_draft_row()

        self._render_engineering_problems()

    def _restore_member_selection(self) -> None:
        draft = getattr(self, "_member_draft", None)
        if draft is None:
            return
        tree = self.treeviews.get(draft.table)
        row_id = f"{draft.table}_{draft.index}"
        if tree is not None and row_id in tree.get_children():
            tree.selection_set(row_id)
            tree.focus(row_id)

    def _stage_member_detail_field(self, table: str, index: int | None, field: str) -> None:
        if (index is None or getattr(self, "_pending_engineering_edit", False)
                or getattr(self, "_draft_restoring", False)):
            return
        if not 0 <= index < len(self._ensure_project_data().rows(table)):
            return
        if self._ensure_member_draft(table, index) is not None:
            self._member_draft_control_changed(table)

    def _stage_member_inline(self, table: str, index: int, column: str, raw: str) -> bool:
        draft = self._ensure_member_draft(table, index)
        if draft is None:
            return False
        self._capture_member_draft()
        draft.values[column] = raw
        draft.version += 1
        if table == "struts":
            self.selected_strut_index = index
        else:
            self.selected_geometry_indices[table] = index
        self._draft_restoring = True
        self._restore_member_draft_controls(table, index)
        self._queue_engineering_problem_refresh()
        return True

    def _create_member_draft_actions(self, parent, table: str, *, grid_row=None) -> None:
        self._create_engineering_problem_view(parent, table, grid_row)
        bar = ttk.Frame(parent)
        if grid_row is None:
            bar.pack(fill="x", pady=6)
        else:
            bar.grid(row=grid_row + 1, column=0, columnspan=2, sticky="ew", pady=6)
        apply_button = ttk.Button(bar, text="套用", command=self._apply_engineering_draft)
        apply_button.pack(side="left", padx=(0, 8))
        cancel_button = ttk.Button(bar, text="取消修改", command=self._cancel_engineering_draft)
        cancel_button.pack(side="left")
        if not hasattr(self, "_member_draft_buttons"):
            self._member_draft_buttons = {}
        self._member_draft_buttons[table] = (apply_button, cancel_button)

    def _set_member_draft_actions_enabled(self, table: str, enabled: bool) -> None:
        for button in getattr(self, "_member_draft_buttons", {}).get(table, ()):
            button.configure(state="normal" if enabled else "disabled")

    def _clear_member_selection(self, table: str) -> bool:
        draft = getattr(self, "_member_draft", None)
        if draft is not None and draft.table == table and not getattr(self, "_applying_member_draft", False):
            if not self._resolve_pending_engineering_draft():
                self._restore_member_selection()
                return False
            self._member_draft = None
        self._render_engineering_problems()
        return True

    def _apply_engineering_draft(self) -> bool:
        if not self._stage_active_member_cell():
            return False
        self._capture_member_draft()
        draft = getattr(self, "_member_draft", None)
        if draft is None:
            return True
        if not self._member_draft_modified():
            self._last_engineering_edit_status = "noop"
            self._member_draft_status("沒有變更；工程資料是否合法請執行驗證資料。")
            self._render_engineering_problems()
            return True
        parsed = self._parse_member_draft(draft)
        if not parsed.valid:
            self._member_draft_status("\n".join(parsed.errors) + "\n尚未套用；可繼續修正或取消修改。", error=True)
            self._show_draft_problems(parsed)
            return False
        self._applying_member_draft = True
        try:
            changed = self._commit_engineering_row(
                draft.table, draft.index, parsed.row,
                elevation_mm=None if self._ensure_project_data().uses_member_design else parsed.elevation_mm,
                expected_row=draft.baseline, expected_elevation_mm=draft.elevation_mm,
                expected_source_facts=draft.source_facts,
            )
            if not changed and getattr(self, "_last_engineering_edit_status", "") not in ("noop", "committed"):
                self._member_draft_status("修改尚未提交；可繼續編輯或取消修改。")
                return False
        except (ValueError, RuntimeError) as exc:
            self._member_draft_status(str(exc) + " 尚未套用；可取消修改以重新載入。", error=True)
            return False
        finally:
            self._applying_member_draft = False
        self._member_draft = self._new_member_draft(draft.table, draft.index)
        try:
            self._reload_member_draft_display(draft.table, draft.index)
        except Exception as exc:
            self._mark_projection_stale(exc)
            return False
        return True

    def _reload_member_draft_display(self, table: str, index: int) -> None:
        previous = getattr(self, "_applying_member_draft", False)
        self._applying_member_draft = True
        self._draft_restoring = True
        try:
            tree = getattr(self, "treeviews", {}).get(table)
            if tree is not None:
                self._refresh_tree(table)
            if table == "struts":
                self._load_strut_detail(index)
            else:
                self._load_geometry_detail(table, index)
            self._mark_member_draft_row()
        finally:
            self._applying_member_draft = previous
            self._draft_restoring = False

    def _cancel_engineering_draft(self) -> str:
        entry = getattr(self, "editing_entry", None)
        if entry is not None:
            self._close_cell_editor(entry)
        draft = getattr(self, "_member_draft", None)
        self._member_draft = None
        if draft is not None:
            rows = self._ensure_project_data().rows(draft.table)
            id_field = TABLE_SPECS[draft.table]["id_field"]
            index = next((i for i, row in enumerate(rows) if str(row[id_field]).strip() == draft.identifier), None)
            if index is None and 0 <= draft.index < len(rows):
                # Discarding authorizes loading the current occupant, never
                # applying the abandoned member's values to it.
                index = draft.index
            if index is not None:
                self._member_draft = self._new_member_draft(draft.table, index)
                self._reload_member_draft_display(draft.table, index)
            elif draft.table == "struts":
                self.selected_strut_index = None
                self._set_strut_detail_enabled(False)
                self.strut_detail_empty_var.set("請先從左側列表選取一支支撐。")
                for variable in self.strut_detail_vars.values():
                    variable.set("")
            elif draft.table in getattr(self, "geometry_detail_widgets", {}):
                self.selected_geometry_indices[draft.table] = None
                self._set_geometry_detail_enabled(draft.table, False)
                self.geometry_detail_headers[draft.table].set("請先從左側列表選取構件。")
                for variable in self.geometry_detail_vars[draft.table].values():
                    variable.set("")
        self._mark_member_draft_row()
        self._render_engineering_problems()
        return "break"

    def _ask_member_draft_action(self) -> str:
        dialog = tk.Toplevel(self.root)
        dialog.title("尚未套用工程修改")
        dialog.transient(self.root)
        result = {"action": "stay"}
        body = ttk.Frame(dialog, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="目前構件有尚未套用的修改，請選擇如何繼續。", wraplength=400).pack(pady=(0, 14))
        buttons = ttk.Frame(body)
        buttons.pack(fill="x")

        def choose(action):
            result["action"] = action
            dialog.destroy()
            return "break"

        apply_button = ttk.Button(buttons, text="套用後繼續", command=lambda: choose("apply"), default="active")
        apply_button.pack(side="left", padx=4)
        ttk.Button(buttons, text="放棄修改後繼續", command=lambda: choose("discard")).pack(side="left", padx=4)
        ttk.Button(buttons, text="留在編輯", command=lambda: choose("stay")).pack(side="left", padx=4)
        dialog.bind("<Return>", lambda _event: choose("apply"))
        dialog.bind("<Escape>", lambda _event: choose("stay"))
        dialog.protocol("WM_DELETE_WINDOW", lambda: choose("stay"))
        dialog.wait_visibility()
        dialog.grab_set()
        apply_button.focus_force()
        self.root.wait_window(dialog)
        return result["action"]

    def _resolve_pending_engineering_draft(self) -> bool:
        if getattr(self, "_applying_member_draft", False):
            return True
        if getattr(self, "_resolving_member_draft", False) or getattr(self, "_pending_engineering_edit", False):
            return False
        child = getattr(self, "_member_jack_dialog", None)
        if child is not None and child.winfo_exists():
            child.lift()
            return False
        if not self._stage_active_member_cell():
            return False
        self._capture_member_draft()
        if not self._member_draft_modified():
            return True
        self._resolving_member_draft = True
        try:
            action = self._ask_member_draft_action()
            if action == "apply":
                return self._apply_engineering_draft()
            if action == "discard":
                self._cancel_engineering_draft()
                return True
            return False
        finally:
            self._resolving_member_draft = False

    def _stage_active_member_cell(self) -> bool:
        """Drain the visible cell before a draft action or member navigation."""
        if getattr(self, "_staging_member_cell", False):
            return True
        entry = getattr(self, "editing_entry", None)
        if entry is None:
            return True
        context = getattr(self, "editing_context", None)
        if context is None or len(context) != 4 or context[3] is not entry:
            return False
        self._staging_member_cell = True
        try:
            return self._complete_cell_edit(*context, preserve_editor_on_failure=True)
        finally:
            self._staging_member_cell = False

    def _guard_member_notebook_change(self, notebook, attr: str) -> bool:
        current = notebook.select()
        previous = getattr(self, attr, current)
        if current != previous and not self._resolve_pending_engineering_draft():
            notebook.select(previous)
            return False
        setattr(self, attr, current)
        return True
