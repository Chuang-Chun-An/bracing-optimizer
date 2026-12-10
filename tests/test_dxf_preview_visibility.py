import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bracing_optimizer.presentation.cad_view_interaction import CADViewport

from dxf_import.candidate_points import CandidatePointStore
from dxf_import.dialog import DXFImportDialog
from dxf_import.models import (
    CandidatePoint,
    CoordinateSystem,
    SelectionState,
    SourceGeometry,
    SourceText,
    Strut,
    Waler,
)
from dxf_import.preview import PreviewRenderer, PreviewScene, RenderDirty


class _Variable:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class _Widget:
    def __init__(self, parent=None, **options):
        self.parent = parent
        self.master = parent
        self.options = options
        self.pack_options = None
        self.grid_options = None
        self.column_weights = {}
        self.mapped = False
        self.kind = ""

    def pack(self, **options):
        self.pack_options = options

    def grid(self, **options):
        if options:
            self.grid_options = options
        self.mapped = True

    def grid_remove(self):
        self.mapped = False

    def configure(self, **options):
        self.options.update(options)

    def bind(self, event, callback):
        self.options.setdefault("bindings", {})[event] = callback

    def current(self):
        return self.options["values"].index(self.options["textvariable"].get())

    def focus_get(self):
        return None

    def focus_set(self):
        pass

    def winfo_exists(self):
        return True

    def columnconfigure(self, column, *, weight):
        self.column_weights[column] = weight


class _Ttk:
    def __init__(self):
        self.widgets = []

    def _widget(self, kind, parent, options):
        widget = _Widget(parent, **options)
        widget.kind = kind
        self.widgets.append(widget)
        return widget

    def Frame(self, parent, **options):
        return self._widget("Frame", parent, options)

    def Label(self, parent, **options):
        return self._widget("Label", parent, options)

    def Button(self, parent, **options):
        return self._widget("Button", parent, options)

    def Separator(self, parent, **options):
        return self._widget("Separator", parent, options)

    def LabelFrame(self, parent, **options):
        return _Widget(parent, **options)

    def Checkbutton(self, parent, **options):
        return self._widget("Checkbutton", parent, options)

    def Combobox(self, parent, **options):
        return self._widget("Combobox", parent, options)


class _Canvas:
    def __init__(self):
        self.next_id = 1
        self.items = {}

    def _create(self, kind, coordinates, options):
        item_id = self.next_id
        self.next_id += 1
        self.items[item_id] = {
            "kind": kind,
            "coordinates": tuple(coordinates),
            "tags": tuple(options.get("tags", ())),
            **options,
        }
        return item_id

    def create_line(self, *coordinates, **options):
        return self._create("line", coordinates, options)

    def create_oval(self, *coordinates, **options):
        return self._create("oval", coordinates, options)

    def create_text(self, *coordinates, **options):
        return self._create("text", coordinates, options)

    def create_rectangle(self, *coordinates, **options):
        return self._create("rectangle", coordinates, options)

    def delete(self, target):
        if target == "all":
            self.items.clear()
            return
        if isinstance(target, int):
            self.items.pop(target, None)
            return
        for item_id in tuple(self.items):
            if target in self.items[item_id]["tags"]:
                del self.items[item_id]

    def itemconfigure(self, target, **options):
        if isinstance(target, int):
            targets = (target,) if target in self.items else ()
        else:
            targets = tuple(
                item_id
                for item_id, item in self.items.items()
                if target in item["tags"]
            )
        for item_id in targets:
            self.items[item_id].update(options)

    def gettags(self, item_id):
        return self.items[item_id]["tags"]

    def coords(self, item_id, *coordinates):
        self.items[item_id]["coordinates"] = tuple(coordinates)

    def tag_raise(self, _target):
        return None


def _member_arguments(identifier, start, end):
    return {
        "id": identifier,
        "start": start,
        "end": end,
        "source_layer": "SOURCE",
        "source_handles": (f"H_{identifier}",),
        "source_entity_types": ("LINE",),
        "recognition_method": "test",
        "centerline_computed": True,
        "source_width": 100.0,
        "confidence": 1.0,
    }


class DXFPreviewRoleVisibilityTests(unittest.TestCase):
    def _dialog_with_controls(self, preference=None):
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.tk = SimpleNamespace(
            BooleanVar=_Variable, StringVar=_Variable, TclError=RuntimeError
        )
        dialog.ttk = _Ttk()
        dialog.ui_state = preference or {}
        dialog._initialize_preview_visibility_state()
        dialog._build_preview_visibility_controls(_Widget())
        return dialog

    def test_new_dialog_initializes_collapsed_without_projection_or_save(self):
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.tk = SimpleNamespace(BooleanVar=_Variable, StringVar=_Variable)
        dialog.ui_state = {"show_source": False, "role_visibility": {"brace": False}}
        dialog._on_preview_visibility_changed = Mock()
        dialog._invalidate_error_source_hit_index = Mock()
        dialog.render_scheduler = Mock()
        dialog._save_ui_state = Mock()

        dialog._initialize_preview_visibility_state()

        self.assertFalse(dialog.preview_visibility_expanded)
        self.assertFalse(dialog.show_source_var.get())
        self.assertFalse(dialog.role_visibility_vars["brace"].get())
        self.assertIs(dialog.show_auxiliary_var, dialog.role_visibility_vars["auxiliary"])
        self.assertEqual(dialog.preview_visibility_summary_var.get(), "已顯示 8/9")
        dialog._on_preview_visibility_changed.assert_not_called()
        dialog._invalidate_error_source_hit_index.assert_not_called()
        dialog.render_scheduler.request.assert_not_called()
        dialog._save_ui_state.assert_not_called()

    def test_initial_summary_uses_sanitized_preferences_and_legacy_fallback(self):
        cases = (
            ({"role_visibility": {"brace": False, "auxiliary": False}}, "已顯示 7/9"),
            ({"show_auxiliary": False}, "已顯示 8/9"),
            ({"show_auxiliary": False, "role_visibility": {"auxiliary": True}}, "已顯示 9/9"),
            ({"role_visibility": "invalid", "show_auxiliary": "invalid"}, "已顯示 9/9"),
            ({"role_visibility": {"strut": "false", "unknown": False}}, "已顯示 9/9"),
        )
        for preference, expected in cases:
            with self.subTest(preference=preference):
                dialog = self._dialog_with_controls(preference)
                self.assertEqual(dialog.preview_visibility_summary_var.get(), expected)
                self.assertEqual(tuple(dialog.role_visibility_vars), DXFImportDialog.PREVIEW_ROLE_ORDER)

    def test_single_role_refreshes_summary_before_one_projection(self):
        dialog = self._dialog_with_controls()
        observed = []
        dialog._update_source_layer_visibility = lambda: observed.append(
            dialog.preview_visibility_summary_var.get()
        )
        dialog.render_scheduler = Mock()
        for role, summary in (("brace", "已顯示 8/9"), ("auxiliary", "已顯示 7/9")):
            dialog.role_visibility_vars[role].set(False)
            dialog.preview_visibility_controls[role].options["command"]()
            self.assertEqual(observed[-1], summary)
        self.assertEqual(observed, ["已顯示 8/9", "已顯示 7/9"])
        self.assertEqual(dialog.render_scheduler.request.call_count, 2)

    def test_source_and_focus_changes_do_not_affect_summary(self):
        dialog = self._dialog_with_controls({"role_visibility": {"brace": False, "auxiliary": False}})
        before = dialog._role_visibility_snapshot()
        dialog._invalidate_error_source_hit_index = Mock()
        dialog.canvas = None
        dialog.show_source_var.set(False)
        dialog.preview_visibility_controls["show_source"].options["command"]()
        dialog.selection_state = SelectionState(selected_component_id="HIDDEN")
        dialog.focus_handles = {"ERROR"}
        dialog.focus_member_ids = {"SELECTED"}
        dialog._refresh_preview_visibility_summary()
        self.assertEqual(dialog.preview_visibility_summary_var.get(), "已顯示 7/9")
        self.assertEqual(dialog._role_visibility_snapshot(), before)

    def test_hide_reopen_redraw_and_snapshot_sync_keep_expanded_state(self):
        dialog = self._dialog_with_controls()
        dialog.preview_window = Mock()
        dialog.preview_window.winfo_exists.return_value = True
        dialog.preview_window.geometry.return_value = "1100x800+80+80"
        dialog._last_preview_geometry = "1100x800+80+80"
        dialog._restore_visible_geometry = Mock(return_value=dialog._last_preview_geometry)
        dialog.render_scheduler = Mock()
        dialog._save_ui_state = Mock()
        dialog._invalidate_error_source_hit_index = Mock()
        dialog._refresh_pending_source_exclusion_controls = Mock()
        dialog.review_workflow = SimpleNamespace(snapshot=object(), candidate_point_store=CandidatePointStore(.01))
        dialog.selection_state = SelectionState(selected_component_id="W1")
        dialog.member_tree_iid_by_member_id = {"W1": "member:W1"}
        dialog.member_tree_selection = Mock()
        dialog.candidate_tree_adapter = Mock()
        dialog._build_preview_visibility_controls = Mock()
        for expanded in (True, False):
            dialog.preview_visibility_expanded = expanded
            before = dialog._role_visibility_snapshot()
            dialog._hide_preview_window()
            dialog._open_preview_window()
            dialog._draw_preview()
            dialog._sync_review_workflow_state()
            dialog._sync_tree_selections_from_state()
            self.assertEqual(dialog.preview_visibility_expanded, expanded)
            self.assertEqual(dialog._role_visibility_snapshot(), before)
            self.assertEqual(dialog.preview_visibility_summary_var.get(), "已顯示 9/9")
        dialog._build_preview_visibility_controls.assert_not_called()
        dialog._save_ui_state.assert_not_called()
        self.assertEqual(dialog.preview_window.iconify.call_count, 2)
        self.assertEqual(dialog.preview_window.deiconify.call_count, 2)

    def test_pause_saves_preferences_before_destroying_live_dialog(self):
        dialog = self._dialog_with_controls({"role_visibility": {"brace": False, "auxiliary": False}})
        dialog.preview_visibility_expanded = True
        dialog.review_workflow = SimpleNamespace(pending_mutation_disabled_reason=lambda: None)
        dialog._build_review_state = Mock(return_value={"review_state_version": 2})
        dialog._close_waler_formalization = Mock()
        ordered = Mock()
        dialog._save_ui_state = ordered.save
        dialog.window = SimpleNamespace(destroy=ordered.destroy)
        before = dialog._role_visibility_snapshot()

        dialog._pause()

        self.assertEqual([item[0] for item in ordered.mock_calls], ["save", "destroy"])
        self.assertEqual(dialog.dialog_action, "pause")
        self.assertEqual(dialog._role_visibility_snapshot(), before)
        self.assertNotIn("preview_visibility_expanded", dialog.review_state)
        self.assertNotIn("preview_visibility_summary", dialog.review_state)

    def test_batch_projects_only_final_values_once_and_preserves_source(self):
        dialog = self._dialog_with_controls()
        dialog.show_source_var.set(False)
        dialog.render_scheduler = Mock()
        dialog._save_ui_state = Mock()
        observed = []
        dialog._update_source_layer_visibility = lambda: observed.append((
            dialog._role_visibility_snapshot(), dialog.preview_visibility_summary_var.get()
        ))
        for button, target, summary in (
            (dialog.preview_hide_all_button, False, "已顯示 0/9"),
            (dialog.preview_show_all_button, True, "已顯示 9/9"),
        ):
            button.options["command"]()
            self.assertEqual(observed[-1], (
                dict.fromkeys(DXFImportDialog.PREVIEW_ROLE_ORDER, target), summary
            ))
            self.assertFalse(dialog.show_source_var.get())
        self.assertEqual(len(observed), 2)
        self.assertEqual(dialog.render_scheduler.request.call_count, 2)
        dialog._save_ui_state.assert_not_called()

    def test_batch_no_op_repairs_summary_without_callbacks_hits_render_or_save(self):
        for visible in (False, True):
            with self.subTest(visible=visible):
                dialog = self._dialog_with_controls({
                    "role_visibility": dict.fromkeys(DXFImportDialog.PREVIEW_ROLE_ORDER, visible)
                })
                dialog.preview_visibility_summary_var.set("stale")
                dialog.show_source_var.set(False)
                dialog._on_preview_visibility_changed = Mock()
                dialog._update_source_layer_visibility = Mock()
                dialog._invalidate_error_source_hit_index = Mock()
                dialog.render_scheduler = Mock()
                dialog._save_ui_state = Mock()
                before = dialog._role_visibility_snapshot()
                stamp = object()
                dialog._error_source_hit_index_stamp = stamp

                dialog._set_preview_roles_visible(visible)

                self.assertEqual(dialog.preview_visibility_summary_var.get(),
                                 "已顯示 9/9" if visible else "已顯示 0/9")
                self.assertEqual(dialog._role_visibility_snapshot(), before)
                self.assertIs(dialog._error_source_hit_index_stamp, stamp)
                self.assertFalse(dialog.show_source_var.get())
                for callback in (dialog._on_preview_visibility_changed,
                                 dialog._update_source_layer_visibility,
                                 dialog._invalidate_error_source_hit_index,
                                 dialog.render_scheduler.request, dialog._save_ui_state):
                    callback.assert_not_called()

    def test_batch_final_values_are_saved_only_at_existing_save_boundary(self):
        dialog = self._dialog_with_controls()
        dialog.preview_window = None
        dialog._last_normal_geometry = "1180x930+10+10"
        dialog._last_preview_geometry = "1100x800+80+80"
        dialog._is_maximized = lambda: False
        dialog.performance_diagnostics_enabled_var = _Variable(False)
        dialog._update_source_layer_visibility = Mock()
        dialog.render_scheduler = Mock()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "ui.json"
            with patch.object(DXFImportDialog, "_ui_state_path", return_value=path):
                dialog._set_preview_roles_visible(False)
                self.assertFalse(path.exists())
                dialog._save_ui_state()
            payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(payload["role_visibility"], dict.fromkeys(DXFImportDialog.PREVIEW_ROLE_ORDER, False))
        self.assertFalse(payload["show_auxiliary"])
        self.assertTrue(payload["show_source"])
        self.assertEqual(set(payload), {"main_geometry", "main_maximized", "preview_geometry",
                                        "role_visibility", "show_auxiliary", "show_source",
                                        "performance_diagnostics"})

    def test_batch_reuses_member_source_focus_and_hit_projection(self):
        dialog, canvas, scene = self._dialog_with_canvas()
        waler = Waler(**_member_arguments("W1", (0.0, 0.0), (10.0, 0.0)))
        raw = (
            SourceGeometry("waler", "BASE", ((0.0, 0.0), (10.0, 0.0)), False),
            SourceGeometry("waler", "FOCUS", ((0.0, 2.0), (10.0, 2.0)), False),
        )
        dialog.result = SimpleNamespace(
            walers=(waler,), struts=(), braces=(), columns=(), beams=(), corner_braces=(),
            coordinate_system=CoordinateSystem(),
            excluded_sources=(SimpleNamespace(role="waler", source_handles=("EXCLUDED",)),),
            source_geometry=raw,
        )
        dialog.selection_state = SelectionState(selected_component_id="W1", mode="pick_start")
        dialog.focus_handles = {"FOCUS"}
        dialog.preview_visibility_summary_var = _Variable("")
        dialog.render_scheduler = Mock()
        dialog._save_ui_state = Mock()
        before = (dialog.result, dialog.selection_state, dialog.preview_view_bounds, dialog.focus_handles.copy())
        dialog._draw_source_geometry_layer(raw)
        focus_items = set(scene.source_handle_items["FOCUS"])
        dialog._error_source_hit_index_stamp = object()

        dialog._set_preview_roles_visible(False)
        dialog._draw_engineering_members()

        self.assertEqual(dialog.canvas_member_hit_lines, [])
        self.assertEqual(scene.component_items, {})
        self.assertTrue(all(canvas.items[item_id]["state"] == "normal" for item_id in focus_items))
        self.assertTrue(all(canvas.items[item_id]["state"] == "hidden"
                            for item_id in scene.source_handle_items["BASE"]))
        self.assertIsNone(dialog._error_source_hit_index_stamp)
        self.assertEqual(dialog.preview_visibility_summary_var.get(), "已顯示 0/9")
        dialog._set_preview_roles_visible(True)
        dialog._draw_engineering_members()
        self.assertEqual({member_id for member_id, *_ in dialog.canvas_member_hit_lines}, {"W1"})
        self.assertNotIn("EXCLUDED", scene.source_handle_items)
        self.assertEqual((dialog.result, dialog.selection_state, dialog.preview_view_bounds, dialog.focus_handles), before)
        self.assertEqual(dialog.selection_state.mode, "pick_start")
        dialog._save_ui_state.assert_not_called()

    def test_collapse_moves_body_or_descendant_focus_before_hiding(self):
        for focus_kind in ("body", "role", "batch", "nested"):
            with self.subTest(focus_kind=focus_kind):
                dialog = self._dialog_with_controls()
                dialog._toggle_preview_visibility_panel()
                body = dialog.preview_visibility_body
                focus = {
                    "body": body,
                    "role": dialog.preview_visibility_controls["waler"],
                    "batch": dialog.preview_hide_all_button,
                    "nested": _Widget(_Widget(body)),
                }[focus_kind]
                body.focus_get = lambda: focus
                events = []
                dialog.preview_visibility_toggle_button.focus_set = lambda: events.append(
                    ("focus", body.mapped, dialog.preview_visibility_expanded)
                )
                original_remove = body.grid_remove
                def remove():
                    events.append(("hide", body.mapped, dialog.preview_visibility_expanded))
                    original_remove()
                body.grid_remove = remove

                dialog._toggle_preview_visibility_panel()

                self.assertEqual(events, [("focus", True, True), ("hide", True, True)])
                self.assertFalse(body.mapped)
                self.assertFalse(dialog.preview_visibility_expanded)
                self.assertEqual(dialog.preview_visibility_toggle_button.options["text"], "顯示項目 ▾")

    def test_collapse_handles_none_external_destroyed_and_failed_focus_safely(self):
        for focus_kind in ("none", "source", "canvas", "destroyed", "lookup_error", "query_error", "transfer_error"):
            with self.subTest(focus_kind=focus_kind):
                dialog = self._dialog_with_controls()
                dialog._toggle_preview_visibility_panel()
                body = dialog.preview_visibility_body
                toggle = dialog.preview_visibility_toggle_button
                toggle.focus_set = Mock()
                focus = None
                if focus_kind == "source":
                    focus = dialog.preview_visibility_controls["show_source"]
                elif focus_kind == "canvas":
                    focus = _Widget()
                elif focus_kind in {"destroyed", "transfer_error"}:
                    focus = _Widget(body)
                    if focus_kind == "destroyed":
                        focus.winfo_exists = lambda: False
                    else:
                        toggle.focus_set.side_effect = RuntimeError("destroyed toggle")
                body.focus_get = Mock(return_value=focus)
                if focus_kind == "lookup_error":
                    body.focus_get.side_effect = KeyError("unregistered widget")
                elif focus_kind == "query_error":
                    body.focus_get.side_effect = RuntimeError("destroyed focused window")

                dialog._toggle_preview_visibility_panel()

                self.assertFalse(body.mapped)
                self.assertFalse(dialog.preview_visibility_expanded)
                self.assertEqual(toggle.options["text"], "顯示項目 ▾")
                if focus_kind != "transfer_error":
                    toggle.focus_set.assert_not_called()

    def test_expand_restores_mapping_without_moving_focus_or_mutating_review(self):
        dialog = self._dialog_with_controls()
        dialog.preview_visibility_toggle_button.focus_set = Mock()
        dialog.selection_state = SelectionState(selected_component_id="W1", mode="pick_start")
        dialog.focus_handles = {"SOURCE"}
        dialog.preview_viewport = CADViewport(view_bounds=(-10, 20, -10, 20))
        dialog.review_workflow = SimpleNamespace(snapshot=object(), revision=9)
        dialog.render_scheduler = Mock()
        dialog._save_ui_state = Mock()
        dialog._on_preview_visibility_changed = Mock()
        dialog._cancel_active_pick = Mock()
        before = (dialog._role_visibility_snapshot(), dialog.show_source_var.get(),
                  dialog.selection_state.__dict__.copy(), dialog.preview_view_bounds,
                  dialog.focus_handles.copy(), dialog.review_workflow.snapshot)
        for expanded in (True, False, True):
            dialog.preview_visibility_toggle_button.options["command"]()
            self.assertEqual(dialog.preview_visibility_body.mapped, expanded)
            self.assertEqual(dialog.preview_visibility_expanded, expanded)
            self.assertEqual(dialog.preview_visibility_toggle_button.options["text"],
                             "顯示項目 ▴" if expanded else "顯示項目 ▾")
        self.assertEqual((dialog._role_visibility_snapshot(), dialog.show_source_var.get(),
                          dialog.selection_state.__dict__, dialog.preview_view_bounds,
                          dialog.focus_handles, dialog.review_workflow.snapshot), before)
        for callback in (dialog.preview_visibility_toggle_button.focus_set,
                         dialog.render_scheduler.request, dialog._save_ui_state,
                         dialog._on_preview_visibility_changed, dialog._cancel_active_pick):
            callback.assert_not_called()

    def _dialog_with_canvas(self):
        canvas = _Canvas()
        scene = PreviewScene()
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.tk = SimpleNamespace(TclError=Exception)
        dialog.canvas = canvas
        dialog.preview_scene = scene
        dialog.preview_renderer = PreviewRenderer(canvas, scene)
        dialog.preview_viewport = CADViewport(
            view_bounds=(-10.0, 20.0, -10.0, 20.0),
            canvas_width=100.0,
            canvas_height=100.0,
        )
        dialog.preview_transform = dialog.preview_viewport.legacy_transform
        dialog.show_source_var = _Variable(True)
        dialog.role_visibility_vars = {
            role: _Variable(True)
            for role in DXFImportDialog.PREVIEW_ROLE_ORDER
        }
        dialog.show_auxiliary_var = dialog.role_visibility_vars["auxiliary"]
        dialog.focus_handles = set()
        dialog.focus_member_ids = set()
        dialog.problem_records = ()
        dialog.review_items = ()
        dialog.canvas_member_hit_lines = []
        dialog.canvas_candidate_hit_points = []
        return dialog, canvas, scene

    def test_role_visibility_sanitizer_is_complete_and_backward_compatible(self):
        sanitized = DXFImportDialog._sanitize_role_visibility(
            {
                "waler": False,
                "strut": "false",
                "unknown": False,
            },
            legacy_show_auxiliary=False,
        )

        self.assertEqual(
            tuple(sanitized),
            DXFImportDialog.PREVIEW_ROLE_ORDER,
        )
        self.assertFalse(sanitized["waler"])
        self.assertTrue(sanitized["strut"])
        self.assertFalse(sanitized["auxiliary"])
        self.assertNotIn("unknown", sanitized)

    def test_explicit_auxiliary_role_overrides_legacy_value(self):
        sanitized = DXFImportDialog._sanitize_role_visibility(
            {"auxiliary": True},
            legacy_show_auxiliary=False,
        )

        self.assertTrue(sanitized["auxiliary"])

    def test_source_visibility_applies_role_filter_after_existing_eligibility(self):
        result = SimpleNamespace(
            source_geometry=(
                SourceGeometry(
                    "waler", "W1", ((0.0, 0.0), (1.0, 0.0)), False
                ),
                SourceGeometry(
                    "continuous_wall",
                    "CW1",
                    ((0.0, 1.0), (1.0, 1.0)),
                    False,
                ),
                SourceGeometry(
                    "auxiliary", "A1", ((0.0, 2.0), (1.0, 2.0)), False
                ),
                SourceGeometry(
                    "ignore", "I1", ((0.0, 3.0), (1.0, 3.0)), False
                ),
                SourceGeometry(
                    "future_role", "U1", ((0.0, 4.0), (1.0, 4.0)), False
                ),
            )
        )
        visibility = DXFImportDialog._sanitize_role_visibility(
            {"waler": False, "auxiliary": False}
        )

        visible = DXFImportDialog._visible_preview_source_geometry(
            result,
            show_source=False,
            role_visibility=visibility,
        )

        self.assertEqual(
            tuple(item.source_handle for item in visible),
            ("CW1",),
        )

    def test_focus_only_restores_an_existing_eligible_source(self):
        result = SimpleNamespace(
            source_geometry=(
                SourceGeometry(
                    "waler", "W1", ((0.0, 0.0), (1.0, 0.0)), False
                ),
                SourceGeometry(
                    "ignore", "I1", ((0.0, 1.0), (1.0, 1.0)), False
                ),
            )
        )
        visibility = DXFImportDialog._sanitize_role_visibility(
            {"waler": False}
        )

        visible = DXFImportDialog._visible_preview_source_geometry(
            result,
            show_source=False,
            role_visibility=visibility,
            focus_handles=("W1", "I1"),
        )

        self.assertEqual(
            tuple(item.source_handle for item in visible),
            ("W1",),
        )

    def test_ui_state_saves_complete_role_map_and_legacy_auxiliary_mirror(self):
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.preview_window = None
        dialog._last_normal_geometry = "1180x930+10+10"
        dialog._last_preview_geometry = "1100x800+80+80"
        dialog._is_maximized = lambda: False
        dialog.show_source_var = _Variable(False)
        dialog.role_visibility_vars = {
            role: _Variable(role not in {"brace", "auxiliary"})
            for role in DXFImportDialog.PREVIEW_ROLE_ORDER
        }
        dialog.show_auxiliary_var = dialog.role_visibility_vars["auxiliary"]
        dialog.performance_diagnostics_enabled_var = _Variable(True)

        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "dxf_import_ui_state.json"
            with patch.object(
                DXFImportDialog,
                "_ui_state_path",
                return_value=state_path,
            ):
                dialog._save_ui_state()
            payload = json.loads(state_path.read_text(encoding="utf-8"))

        self.assertEqual(
            tuple(payload["role_visibility"]),
            DXFImportDialog.PREVIEW_ROLE_ORDER,
        )
        self.assertFalse(payload["role_visibility"]["brace"])
        self.assertFalse(payload["role_visibility"]["auxiliary"])
        self.assertFalse(payload["show_auxiliary"])
        self.assertFalse(payload["show_source"])

    def test_visibility_registry_contains_only_ten_value_controls(self):
        dialog = self._dialog_with_controls()

        self.assertEqual(
            tuple(dialog.preview_visibility_controls),
            ("show_source", *DXFImportDialog.PREVIEW_ROLE_ORDER),
        )
        self.assertEqual(
            tuple(
                control.options["text"]
                for control in dialog.preview_visibility_controls.values()
            ),
            (
                "原始外框",
                "圍令（第一層）",
                "圍令（第二層）",
                "支撐",
                "斜撐",
                "中間柱",
                "托梁",
                "角撐",
                "連續壁",
                "輔助線",
            ),
        )
        controls = dialog.preview_visibility_controls
        self.assertTrue(all(control.kind == "Checkbutton" for control in controls.values()))
        for role in DXFImportDialog.PREVIEW_ROLE_ORDER:
            self.assertIs(controls[role].options["variable"], dialog.role_visibility_vars[role])
            self.assertIs(controls[role].parent, dialog.preview_visibility_body)
        self.assertIs(controls["show_source"].options["variable"], dialog.show_source_var)
        self.assertIsNot(controls["show_source"].parent, dialog.preview_visibility_body)
        self.assertEqual(
            {(controls[role].grid_options["row"], controls[role].grid_options["column"])
             for role in DXFImportDialog.PREVIEW_ROLE_ORDER[:6]},
            {(row, column) for row in (1, 2) for column in range(3)},
        )
        self.assertEqual(controls["continuous_wall"].grid_options["row"], 5)
        self.assertEqual(controls["auxiliary"].grid_options["row"], 5)
        self.assertFalse(dialog.preview_visibility_body.mapped)
        self.assertEqual(dialog.preview_visibility_toggle_button.options["text"], "顯示項目 ▾")
        self.assertEqual(dialog.preview_visibility_body.column_weights, {0: 1, 1: 1, 2: 1})
        labels = {widget.options.get("text") for widget in dialog.ttk.widgets}
        self.assertTrue({"工程構件", "背景參考", "原始外框：疊加工程構件的 DXF 來源外框。"} <= labels)
        self.assertEqual(
            set(controls.values()),
            {widget for widget in dialog.ttk.widgets if widget.kind == "Checkbutton"},
        )
        self.assertEqual(DXFImportDialog.PREVIEW_MIN_SIZE, (640, 480))
        self.assertEqual(
            DXFImportDialog.PREVIEW_DEFAULT_GEOMETRY,
            "1100x800+80+80",
        )

    def test_source_geometry_and_text_share_role_visibility_projection(self):
        dialog, canvas, scene = self._dialog_with_canvas()
        dialog.result = SimpleNamespace(
            coordinate_system=CoordinateSystem(),
            excluded_sources=(),
        )
        dialog.role_visibility_vars["waler"].set(False)
        dialog.role_visibility_vars["auxiliary"].set(False)
        dialog._draw_source_geometry_layer(
            (
                SourceGeometry(
                    "waler", "W1", ((0.0, 0.0), (10.0, 0.0)), False
                ),
                SourceGeometry(
                    "continuous_wall",
                    "CW1",
                    ((0.0, 5.0), (10.0, 5.0)),
                    False,
                ),
            )
        )
        dialog._draw_source_text_layer(
            (
                SourceText("auxiliary", "A1", "Axis", (5.0, 8.0), 1.0),
            )
        )

        dialog._update_source_layer_visibility()

        self.assertEqual(
            canvas.items[scene.source_handle_items["W1"][0]]["state"],
            "hidden",
        )
        self.assertEqual(
            canvas.items[scene.source_handle_items["CW1"][0]]["state"],
            "normal",
        )
        self.assertEqual(
            canvas.items[scene.source_handle_items["A1"][0]]["state"],
            "hidden",
        )
        self.assertIn(
            "preview_role_continuous_wall",
            canvas.items[scene.source_handle_items["CW1"][0]]["tags"],
        )

    def test_source_total_switch_does_not_hide_engineering_member_items(self):
        dialog, canvas, scene = self._dialog_with_canvas()
        dialog.result = SimpleNamespace(
            coordinate_system=CoordinateSystem(),
            excluded_sources=(),
        )
        dialog._draw_source_geometry_layer(
            (
                SourceGeometry(
                    "waler", "W1", ((0.0, 0.0), (10.0, 0.0)), False
                ),
            )
        )
        member_item = dialog.preview_renderer.create_line(
            "engineering_members",
            0.0,
            0.0,
            10.0,
            0.0,
            component_id="W1",
            extra_tags=(dialog._preview_role_tag("waler"),),
            state="normal",
        )
        dialog.show_source_var.set(False)

        dialog._update_source_layer_visibility()

        source_item = scene.source_handle_items["W1"][0]
        self.assertEqual(canvas.items[source_item]["state"], "hidden")
        self.assertEqual(canvas.items[member_item]["state"], "normal")

    def test_hidden_member_is_removed_from_base_hit_projection(self):
        dialog, _canvas, scene = self._dialog_with_canvas()
        waler = Waler(**_member_arguments("W1", (0.0, 0.0), (10.0, 0.0)))
        strut = Strut(
            **_member_arguments("S1", (5.0, 0.0), (5.0, 10.0)),
            from_waler="W1",
            to_waler="W2",
        )
        dialog.result = SimpleNamespace(
            walers=(waler,),
            struts=(strut,),
            braces=(),
            columns=(),
            beams=(),
            corner_braces=(),
        )
        dialog.role_visibility_vars["waler"].set(False)

        dialog._draw_engineering_members()

        self.assertNotIn("W1", scene.component_items)
        self.assertIn("S1", scene.component_items)
        self.assertEqual(
            {member_id for member_id, _start, _end in dialog.canvas_member_hit_lines},
            {"S1"},
        )

    def test_hidden_role_keeps_active_candidate_overlay_separate_from_member_hits(self):
        dialog, canvas, scene = self._dialog_with_canvas()
        candidate = CandidatePoint(
            id="P1",
            world_point=(5.0, 0.0),
            local_point=(5.0, 0.0),
            point_type="source_endpoint",
            label="P1",
            component_id="W1",
        )
        waler = Waler(
            **_member_arguments("W1", (0.0, 0.0), (10.0, 0.0)),
            candidate_points=(candidate,),
        )
        store = CandidatePointStore(0.001)
        store.register_component("W1", (candidate,))
        dialog.result = SimpleNamespace(coordinate_system=CoordinateSystem())
        dialog.candidate_point_store = store
        dialog.selection_state = SelectionState(selected_component_id="W1")
        dialog._selected_member = lambda: waler
        dialog.performance_diagnostics = SimpleNamespace(
            candidate_layer_rebuilds=0,
            record=lambda *_args: None,
        )
        dialog.role_visibility_vars["waler"].set(False)
        dialog.canvas_member_hit_lines = []
        dialog.canvas_error_source_hit_lines = []

        dialog._rebuild_candidate_overlay(update_overlays=False)

        self.assertEqual(
            [point_id for point_id, _point in dialog.canvas_candidate_hit_points],
            ["P1"],
        )
        self.assertIn("P1", scene.candidate_point_items)
        self.assertEqual(dialog.canvas_member_hit_lines, [])
        self.assertEqual(dialog.canvas_error_source_hit_lines, [])
        candidate_item = scene.candidate_point_items["P1"]
        self.assertIn(candidate_item, canvas.items)

        dialog._selected_member = lambda: None
        dialog._rebuild_candidate_overlay(update_overlays=False)

        self.assertEqual(dialog.canvas_candidate_hit_points, [])
        self.assertNotIn(candidate_item, canvas.items)

    def test_role_toggle_updates_sources_and_schedules_only_member_projection(self):
        dialog, _canvas, _scene = self._dialog_with_canvas()
        requested = []
        dialog.render_scheduler = SimpleNamespace(request=requested.append)
        dialog._invalidate_error_source_hit_index = lambda: None

        dialog._on_preview_visibility_changed()

        self.assertEqual(requested, [RenderDirty.COMPONENT_LAYER])

    def test_error_source_hit_index_uses_role_visibility_and_focus_exception(self):
        dialog, _canvas, _scene = self._dialog_with_canvas()
        geometry = SourceGeometry(
            "beam",
            "ERR1",
            ((0.0, 0.0), (10.0, 0.0)),
            False,
        )
        dialog.result = SimpleNamespace(
            source_geometry=(geometry,),
            source_fingerprint="fingerprint",
            coordinate_system=CoordinateSystem(),
        )
        dialog.review_items = (
            SimpleNamespace(
                key="review:ERR1",
                status="unresolved",
                highest_severity="error",
                source_handles=("ERR1",),
            ),
        )
        dialog._preview_render_generation = 1
        dialog._error_source_hit_index_stamp = None
        dialog.role_visibility_vars["beam"].set(False)

        self.assertEqual(dialog._error_source_hits((50.0, 66.0)), ())

        dialog.focus_handles.add("ERR1")
        self.assertEqual(
            dialog._error_source_hits((50.0, 66.0)),
            ("review:ERR1",),
        )

        dialog.focus_handles.clear()
        self.assertEqual(dialog._error_source_hits((50.0, 66.0)), ())

    def test_role_toggle_preserves_viewport_and_invalidates_source_hits(self):
        dialog, _canvas, _scene = self._dialog_with_canvas()
        original_bounds = dialog.preview_view_bounds
        dialog._error_source_hit_index_stamp = object()
        dialog.canvas_error_source_hit_lines = [
            ("review", (0.0, 0.0), (1.0, 1.0))
        ]
        requested = []
        dialog.render_scheduler = SimpleNamespace(request=requested.append)

        dialog._on_preview_visibility_changed()

        self.assertEqual(dialog.preview_view_bounds, original_bounds)
        self.assertIsNone(dialog._error_source_hit_index_stamp)
        self.assertEqual(dialog.canvas_error_source_hit_lines, [])
        self.assertEqual(requested, [RenderDirty.COMPONENT_LAYER])

    def test_zoom_extents_preserves_viewport_when_every_role_is_hidden(self):
        dialog, _canvas, _scene = self._dialog_with_canvas()
        waler = Waler(**_member_arguments("W1", (0.0, 0.0), (10.0, 0.0)))
        dialog.result = SimpleNamespace(
            walers=(waler,),
            struts=(),
            braces=(),
            columns=(),
            beams=(),
            corner_braces=(),
            source_geometry=(),
            source_texts=(),
        )
        for variable in dialog.role_visibility_vars.values():
            variable.set(False)
        dialog._selected_member = lambda: None
        dialog.preview_fit_all = False
        dialog._draw_preview = lambda: self.fail(
            "empty zoom extents must preserve the current viewport"
        )
        original_bounds = dialog.preview_view_bounds

        dialog._zoom_extents()

        self.assertEqual(dialog.preview_view_bounds, original_bounds)
        self.assertFalse(dialog.preview_fit_all)

    def test_hiding_preview_keeps_runtime_preferences_without_writing(self):
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        preview_window = SimpleNamespace(
            geometry=Mock(return_value="1100x800+80+80"),
            iconify=Mock(),
        )
        dialog.preview_window = preview_window
        dialog.tk = SimpleNamespace(TclError=Exception)
        dialog._save_ui_state = Mock()
        dialog.role_visibility_vars = {
            role: _Variable(role != "brace")
            for role in DXFImportDialog.PREVIEW_ROLE_ORDER
        }

        dialog._hide_preview_window()

        preview_window.iconify.assert_called_once_with()
        dialog._save_ui_state.assert_not_called()
        self.assertFalse(dialog.role_visibility_vars["brace"].get())

    def test_role_visibility_does_not_enter_serialized_review_state(self):
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.role_visibility_vars = {
            role: _Variable(role != "brace")
            for role in DXFImportDialog.PREVIEW_ROLE_ORDER
        }
        dialog.review_workflow = SimpleNamespace(
            serialize_review_state=lambda **_kwargs: {
                "schema_version": 2,
                "review": "formal",
            }
        )
        dialog._current_layer_roles = lambda: {"WALER": "waler"}
        dialog.mode_var = _Variable("replace")
        dialog._sync_review_workflow_state = lambda: None

        state = dialog._build_review_state()

        self.assertEqual(
            state,
            {"schema_version": 2, "review": "formal"},
        )
        self.assertNotIn("role_visibility", state)

    def test_formal_provisional_and_manual_waler_styles_survive_role_filter(self):
        dialog, _canvas, _scene = self._dialog_with_canvas()
        automatic = Waler(
            **_member_arguments("W1", (0.0, 0.0), (10.0, 0.0)),
        )
        provisional = Waler(
            **_member_arguments("W2", (0.0, 2.0), (10.0, 2.0)),
            contact_face_state="provisional",
        )
        manual = Waler(
            **_member_arguments("W3", (0.0, 4.0), (10.0, 4.0)),
            engineering_line_authority="manual_repair",
        )
        dialog.result = SimpleNamespace(
            walers=(automatic, provisional, manual),
            struts=(),
            braces=(),
            columns=(),
            beams=(),
            corner_braces=(),
        )

        styles = {
            member.id: (color, width, dash)
            for member, color, width, dash in dialog._preview_member_styles()
        }

        self.assertEqual(styles["W1"], ("#2e7d32", 4, None))
        self.assertEqual(styles["W2"], ("#ef6c00", 3, (6, 4)))
        self.assertEqual(styles["W3"], ("#1565c0", 4, None))

        dialog.role_visibility_vars["waler"].set(False)
        self.assertEqual(dialog._preview_member_styles(), [])
        self.assertEqual(automatic.contact_face_state, "formal")
        self.assertEqual(provisional.contact_face_state, "provisional")
        self.assertEqual(manual.engineering_line_authority, "manual_repair")


    def test_two_waler_display_keys_keep_draw_tags_and_hits_independent(self):
        from dataclasses import replace
        dialog, canvas, scene = self._dialog_with_canvas()
        first = Waler(**_member_arguments("W1", (0, 0), (10, 0)))
        second = replace(first, id="W2", source_layer="SECOND", source_handles=("SECOND-H",),
                         start=(0, 5), end=(10, 5))
        geometry = (SourceGeometry("waler", "FIRST-H", ((0, 0), (10, 0)), source_layer="SOURCE", closed=False),
                    SourceGeometry("waler", "SECOND-H", ((0, 5), (10, 5)), source_layer="SECOND", closed=False))
        dialog.result = SimpleNamespace(walers=(first, second), struts=(), braces=(), columns=(), beams=(),
            corner_braces=(), excluded_sources=(), source_geometry=geometry, source_fingerprint="grouped", coordinate_system=CoordinateSystem(),
            layer_classification={"SOURCE": "waler", "SECOND": "waler_secondary"})
        dialog.role_visibility_vars["waler"].set(False)
        dialog._draw_source_geometry_layer(geometry)
        dialog._draw_engineering_members()
        dialog._update_source_layer_visibility()
        self.assertEqual({key for key, _a, _b in dialog.canvas_member_hit_lines}, {"W2"})
        self.assertNotIn("W1", scene.component_items)
        self.assertEqual(canvas.items[scene.source_handle_items["FIRST-H"][0]]["state"], "hidden")
        self.assertEqual(canvas.items[scene.source_handle_items["SECOND-H"][0]]["state"], "normal")
        dialog.review_items = (SimpleNamespace(key="review:SECOND-H", status="unresolved", highest_severity="error",
                                               source_handles=("SECOND-H",)),)
        dialog._preview_render_generation = 1
        dialog._error_source_hit_index_stamp = None
        dialog._rebuild_error_source_hit_index()
        self.assertTrue(dialog.canvas_error_source_hit_lines)
        dialog.role_visibility_vars["waler_secondary"].set(False)
        dialog._invalidate_error_source_hit_index()
        dialog._rebuild_error_source_hit_index()
        self.assertFalse(dialog.canvas_error_source_hit_lines)
        dialog.focus_handles.add("SECOND-H")
        dialog._rebuild_error_source_hit_index()
        self.assertTrue(dialog.canvas_error_source_hit_lines)
        self.assertFalse(dialog.role_visibility_vars["waler_secondary"].get())

    def test_second_group_preference_and_six_item_summary(self):
        dialog = self._dialog_with_controls({"role_visibility": {
            "waler": False, "waler_secondary": True, "brace": False, "auxiliary": False}})
        self.assertEqual(dialog.preview_visibility_summary_var.get(), "已顯示 6/9")
        self.assertFalse(dialog.role_visibility_vars["waler"].get())
        self.assertTrue(dialog.role_visibility_vars["waler_secondary"].get())


if __name__ == "__main__":
    unittest.main()
