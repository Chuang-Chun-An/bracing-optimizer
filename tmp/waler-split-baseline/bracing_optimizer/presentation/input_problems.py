"""Main engineering problem projection; all engineering decisions stay in Application."""
from __future__ import annotations

import copy
import tkinter as tk
from tkinter import ttk

from bracing_optimizer.application.input_problems import draft_problems, project_problems
from bracing_optimizer.application.project_checks import check_project
from bracing_optimizer.application.project_validation import ProjectDataValidator


ERROR_COLOR = "#b71c1c"
WARNING_COLOR = "#9a5b00"
PROBLEM_TAGS = ("engineering_error", "engineering_warning")


class ProblemMarker:
    """A visible sibling color strip works even with Windows native readonly themes."""

    def __init__(self, widget: ttk.Widget, severity: str) -> None:
        self.widget = widget
        self.original_style = widget.cget("style")
        color = ERROR_COLOR if severity == "error" else WARNING_COLOR
        style = ttk.Style(widget)
        base = self.original_style or widget.winfo_class()
        name = f"EngineeringInput.{severity}.{base}"
        style.configure(name, foreground=color)
        widget.configure(style=name)
        self.strip = tk.Frame(widget.master, background=color, width=3, takefocus=False)
        self.strip.place(in_=widget, x=-3, y=0, width=3, relheight=1)
        self.strip.lift()

    def clear(self) -> None:
        if self.widget.winfo_exists():
            self.widget.configure(style=self.original_style)
        self.strip.destroy()


class EngineeringProblemPresentation:
    def _problem_widgets(self, table: str):
        registry = {(name, None, None): (widget,) for name, widget in
                    (getattr(self, "strut_detail_widgets", {}) if table == "struts" else
                     getattr(self, "geometry_detail_widgets", {}).get(table, {})).items()}
        entry = getattr(self, "member_elevation_entries", {}).get(table)
        if entry is not None:
            registry[("CenterElevation", None, None)] = (entry,)
        if table == "struts":
            button = getattr(self, "strut_jack_settings_button", None)
            if button is not None:
                summary = getattr(self, "strut_jack_summary_label", None)
                targets = (button,) if summary is None else (button, summary)
                registry[("JackCount", None, None)] = targets
                registry[("TargetJackRegions", None, None)] = targets
            for slot, (position, side) in enumerate(getattr(self, "required_joint_widgets", ())):
                registry[("RequiredJoints", slot, "position")] = (position,)
                registry[("RequiredJoints", slot, "jack_side")] = (side,)
                registry[("RequiredJoints", slot, None)] = (position, side)
            registry[("RequiredJoints", None, None)] = tuple(
                widget for pair in getattr(self, "required_joint_widgets", ()) for widget in pair)
        return registry

    def _create_engineering_problem_view(self, parent, table: str, grid_row=None):
        view = ttk.Frame(parent)
        text = tk.Text(view, height=3, wrap="word", width=20, relief="flat", takefocus=True, font="TkDefaultFont")
        scroll = ttk.Scrollbar(view, command=text.yview)
        text.configure(yscrollcommand=scroll.set, state="disabled")
        text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        text.tag_configure("error", foreground=ERROR_COLOR)
        text.tag_configure("warning", foreground=WARNING_COLOR)
        text.tag_configure("readiness", foreground=WARNING_COLOR)
        if not hasattr(self, "_engineering_problem_views"):
            self._engineering_problem_views = {}
        self._engineering_problem_views[table] = (view, text, grid_row)

    def _publish_project_problems(self, report):
        if not isinstance(getattr(self, "root", None), tk.Misc):
            return
        self._input_problem_snapshot = copy.deepcopy(self._ensure_project_data().__dict__)
        self._formal_input_problems = project_problems(report)
        self._render_engineering_problems()

    def _show_draft_problems(self, parsed):
        draft = getattr(self, "_member_draft", None)
        self._draft_problem_owner = draft
        self._draft_input_problems = draft_problems(parsed.issues)
        self._draft_problems_visible = True
        self._render_engineering_problems()

    def _queue_engineering_problem_refresh(self, _event=None):
        root = getattr(self, "root", None)
        if not isinstance(root, tk.Misc) or getattr(self, "_draft_restoring", False):
            return
        pending = getattr(self, "_input_problem_idle", None)
        if pending:
            root.after_cancel(pending)
        draft = getattr(self, "_member_draft", None)
        version = draft.version if draft is not None else None

        def refresh():
            self._input_problem_idle = None
            if draft is not getattr(self, "_member_draft", None) or (draft and draft.version != version):
                return
            if draft is not None and getattr(self, "_draft_problems_visible", False):
                if getattr(self, "_draft_problem_owner", None) is draft:
                    self._draft_input_problems = draft_problems(self._parse_member_draft(draft).issues)
            self._render_engineering_problems()
        self._input_problem_idle = root.after_idle(refresh)

    def _clear_problem_markers(self):
        for marker in getattr(self, "_input_problem_markers", ()):
            try:
                marker.clear()
            except tk.TclError:
                pass
        self._input_problem_markers = []

    def _formal_problems_current(self):
        snapshot = getattr(self, "_input_problem_snapshot", None)
        if snapshot is None:
            return ()
        data = self._ensure_project_data()
        if snapshot != data.__dict__:
            # Never use this cached report to authorize a calculation.
            report = check_project(data, validator=ProjectDataValidator(field_label=self._field_label))
            self._input_problem_snapshot = copy.deepcopy(data.__dict__)
            self._formal_input_problems = project_problems(report)
        return self._formal_input_problems

    def _render_engineering_problems(self):
        if not isinstance(getattr(self, "root", None), tk.Misc) or getattr(self, "_rendering_input_problems", False):
            return
        self._rendering_input_problems = True
        try:
            self._paint_engineering_problems()
        finally:
            self._rendering_input_problems = False

    def _paint_engineering_problems(self):
        self._clear_problem_markers()
        formal = self._formal_problems_current()
        draft = getattr(self, "_member_draft", None)
        context_current = True
        if draft is not None:
            data = self._ensure_project_data()
            rows = data.rows(draft.table)
            context_current = (0 <= draft.index < len(rows) and rows[draft.index] == draft.baseline
                               and data.member_elevations[draft.table].get(draft.identifier) == draft.elevation_mm)
        draft_problems_now = ()
        if context_current and draft is getattr(self, "_draft_problem_owner", None) and getattr(self, "_draft_problems_visible", False):
            draft_problems_now = getattr(self, "_draft_input_problems", ())
        elif getattr(self, "_draft_problem_owner", None) is not draft:
            self._draft_problems_visible = False
            self._draft_input_problems = ()
        for tree in getattr(self, "treeviews", {}).values():
            tree.tag_configure(PROBLEM_TAGS[0], background="#ffdddd")
            tree.tag_configure(PROBLEM_TAGS[1], background="#fff0cb")
            for row_id in tree.get_children():
                tree.item(row_id, tags=tuple(tag for tag in tree.item(row_id, "tags") if tag not in PROBLEM_TAGS))
        row_severity = {}
        for problem in formal:
            for location in problem.locations:
                key = (location.table, location.row_index)
                severity = problem.issue.severity
                if row_severity.get(key) != "error":
                    row_severity[key] = severity
        for (table, index), severity in row_severity.items():
            tree = getattr(self, "treeviews", {}).get(table)
            row_id = f"{table}_{index - 1}"
            if tree is not None and tree.exists(row_id):
                tag = PROBLEM_TAGS[0 if severity == "error" else 1]
                tree.item(row_id, tags=(tag, *tree.item(row_id, "tags")))
        marks = {}
        self._input_problem_severities = marks
        for table, (view, text, grid_row) in getattr(self, "_engineering_problem_views", {}).items():
            lines = []
            registry = self._problem_widgets(table)
            if draft is not None and draft.table == table and not context_current:
                lines.append(("warning", "[尚待檢查] 構件資料已變更，請取消修改以重新載入；舊問題標記已撤下。"))
            if draft is not None and draft.table == table and context_current:
                modified = self._member_draft_modified()
                for problem in (*formal, *draft_problems_now):
                    locations = tuple(loc for loc in problem.locations if loc.table == table and
                                      (loc.row_index == draft.index + 1 or
                                       problem.source == "draft" and loc.row_index == 0))
                    if not locations:
                        continue
                    pending = modified and problem.source == "formal" and any(
                        (draft.elevation_text != self._format_problem_elevation(draft.elevation_mm)
                         if loc.field == "CenterElevation" else
                         draft.values.get(loc.field) != draft.baseline.get(loc.field))
                        for loc in locations if loc.field)
                    kind = {"error": "錯誤", "warning": "警告", "readiness": "計算準備"}.get(problem.issue.severity, "提示")
                    origin = "草稿問題" if problem.source == "draft" else "已套用資料問題"
                    fields = "、".join(dict.fromkeys(self._field_label(table, loc.field) for loc in locations if loc.field))
                    scope = f"（影響 {problem.scope_label}）" if problem.scope_label else ""
                    if pending:
                        lines.append(("warning", f"[尚待正式檢查] {fields} 已修改，套用後需重新檢查。"))
                        continue
                    lines.append((problem.issue.severity, f"[{origin}／{kind}] {fields}：{problem.issue.message}{scope}"))
                    for loc in locations:
                        widgets = registry.get((loc.field, loc.slot, loc.subfield),
                                               registry.get((loc.field, None, None), ()))
                        for widget in widgets:
                            if marks.get(widget) != "error":
                                marks[widget] = problem.issue.severity
            text.configure(state="normal")
            text.delete("1.0", "end")
            for severity, line in dict.fromkeys(lines):
                text.insert("end", line + "\n", severity)
            text.configure(state="disabled")
            if lines:
                if grid_row is None:
                    buttons = getattr(self, "_member_draft_buttons", {}).get(table, ())
                    view.pack(fill="x", pady=3, before=buttons[0].master if buttons else None)
                else:
                    view.grid(row=grid_row, column=0, columnspan=2, sticky="ew", pady=3)
            elif grid_row is None:
                view.pack_forget()
            else:
                view.grid_remove()
        self._input_problem_markers = [ProblemMarker(widget, severity) for widget, severity in marks.items()
                                      if widget.winfo_exists()]
        refresh_child = getattr(self, "_jack_problem_refresh", None)
        if refresh_child is not None:
            refresh_child()

    @staticmethod
    def _format_problem_elevation(value):
        from bracing_optimizer.domain.member_elevation import format_elevation_m
        return format_elevation_m(value, unset="")
