from __future__ import annotations

import copy
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.presentation import MainPreviewSurface, PreviewTargetKey
from bracing_optimizer.presentation.widgets.preview_toolbar import PreviewNavigationToolbar
from main import SupportInputApp
from tests.elevation_fixtures import same_plane_project


class _Toolbar:
    def __init__(self, *_args, **kwargs):
        self.export_callback = kwargs.get("export_callback")
        self.zoom_getter = kwargs.get("zoom_getter")
        self.open_window_callback = kwargs.get("open_window_callback")
        self.update_count = 0
        self.push_count = 0
        self.zoom = None
        self.message = ""
        self._nav_stack = []
        self.destroyed = False

    def update(self):
        self.update_count += 1

    def push_current(self):
        self.push_count += 1
        self._nav_stack.append("view")

    def set_zoom_percent(self, value):
        self.zoom = value

    def sync_zoom_display(self):
        if self.zoom_getter is not None:
            self.zoom = self.zoom_getter()

    def set_message(self, value):
        self.message = value

    def pack(self, **_kwargs):
        pass

    def cancel_preview_callbacks(self):
        pass

    def destroy(self):
        self.destroyed = True


class _Widget:
    def __init__(self, *_args, **_kwargs):
        self.bindings = {}
        self.destroyed = False
        self.packed = False

    def pack(self, **_kwargs):
        self.packed = True

    def pack_forget(self):
        self.packed = False

    def bind(self, sequence, callback, add=None):
        binding_id = f"binding-{len(self.bindings) + 1}"
        self.bindings[(sequence, binding_id)] = (callback, add)
        return binding_id

    def unbind(self, sequence, binding_id):
        self.bindings.pop((sequence, binding_id), None)

    def configure(self, **_kwargs):
        pass

    def destroy(self):
        self.destroyed = True


class _Control(_Widget):
    def __init__(self, parent=None, **kwargs):
        super().__init__()
        self.parent = parent
        self.command = kwargs.get("command")
        self.text = kwargs.get("text")


class _Frame(_Widget):
    def __init__(self, parent=None, **_kwargs):
        super().__init__()
        self.parent = parent


class _AggTkCanvas(FigureCanvasAgg):
    def __init__(self, figure, master=None):
        super().__init__(figure)
        self.master = master
        self.widget = _Widget()

    def get_tk_widget(self):
        return self.widget


class _Window(_Widget):
    def __init__(self):
        super().__init__()
        self.exists = True
        self.protocols = {}
        self.after_ids = {}
        self.calls = []

    def title(self, value): self.calls.append(("title", value))
    def transient(self, parent): self.calls.append(("transient", parent))
    def protocol(self, name, callback): self.protocols[name] = callback
    def update_idletasks(self): pass
    def withdraw(self): self.calls.append(("withdraw",))
    def deiconify(self): self.calls.append(("deiconify",))
    def lift(self): self.calls.append(("lift",))
    def focus_force(self): self.calls.append(("focus_force",))
    def winfo_exists(self): return self.exists

    def destroy(self):
        super().destroy()
        self.exists = False
        self.calls.append(("destroy",))

    def after(self, _delay, callback):
        after_id = f"after-{len(self.after_ids) + 1}"
        self.after_ids[after_id] = callback
        return after_id

    def after_cancel(self, after_id):
        self.after_ids.pop(after_id, None)


def _surface(figsize=(8, 4), *, interactive=True, owner=None):
    surface = MainPreviewSurface.create_export(figsize, 100)
    surface.interactive = interactive
    surface.owner = owner
    surface.container = _Frame()
    surface.toolbar = _Toolbar(zoom_getter=surface.zoom_percent)
    return surface


def _app():
    app = SupportInputApp.__new__(SupportInputApp)
    app.project_data = ProjectDataModel(walers=[{
        "WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 1000, "EndY": 0,
    }])
    app._project_results = ProjectResultModel()
    app._preview_project_scope = 1
    app._preview_selected_key = None
    app._preview_host_mode = app.PREVIEW_EMBEDDED_ACTIVE
    app._preview_transition_generation = 0
    app._preview_projection_generation = 0
    app._preview_pending_refresh = False
    app._preview_last_committed_snapshot = None
    app._preview_failure_reported_generation = None
    app._preview_staged_surface = None
    app._preview_staged_window = None
    app._preview_popout_window = None
    app._preview_popout_surface = None
    app._preview_placeholder = None
    app._preview_host = _Frame()
    app.treeviews = {}
    app.root = _Window()
    embedded = _surface(owner=app.root)
    app._embedded_preview_surface = embedded
    app._active_preview_surface = embedded
    app._bind_preview_aliases(embedded)
    return app, embedded


def _patched_ui(windows=None):
    stack = ExitStack()
    windows = windows if windows is not None else [_Window()]
    stack.enter_context(patch("main.tk.Toplevel", side_effect=windows))
    stack.enter_context(patch("main.ttk.Frame", _Frame))
    stack.enter_context(patch("main.ttk.Label", _Control))
    stack.enter_context(patch("main.ttk.Button", _Control))
    stack.enter_context(patch("main.FigureCanvasTkAgg", _AggTkCanvas))
    stack.enter_context(patch("main.PreviewNavigationToolbar", _Toolbar))
    stack.enter_context(patch("main.configure_responsive_dialog"))
    return stack


def _layout_app(state="pending"):
    app, surface = _app()
    app.project_data = same_plane_project(
        walers=[dict(WalerID="W1", StartX=0, StartY=0, EndX=12000, EndY=0,
                     material_spec="H350")],
        struts=[dict(StrutID="S1", StartX=0, StartY=3000, EndX=11900, EndY=3000,
                     Zoning="A", material_spec="H350")],
        braces=[dict(BraceID="B1", StartX=0, StartY=0, EndX=1000, EndY=3000)],
    )
    results = app._project_results
    results.adopt_batch([
        dict(member_kind="waler", member_id="W1", pieces=[("steel", 6000), ("steel", 6000)],
             calculation={"waler_plan": {"valid": True}}),
        dict(member_kind="support", member_id="S1",
             pieces=[("steel", 4000), ("jack", 600), ("shim", 300), ("steel", 7000)]),
    ], source="zone-support", event_id="preview")
    verdict = dict(state=state, reason="測試原因不應出現在工程圖內", issues=[])
    single = {**verdict, "state": "passed" if state == "incomplete" else state}
    history = results.enable_history()
    history.replace_validation(dict(plans={key: copy.deepcopy(single) for key in results.plan_records},
                                    combination=verdict))
    results.refresh_history_projection(app.project_data)
    app.project_dirty = False
    return app, surface


class MainPreviewSurfaceTests(unittest.TestCase):
    def test_toolbar_adds_open_button_only_when_callback_is_supplied(self):
        callback = Mock()
        with patch(
            "bracing_optimizer.presentation.widgets.preview_toolbar.NavigationToolbar2Tk.__init__",
            return_value=None,
        ):
            embedded = PreviewNavigationToolbar(object(), open_window_callback=callback)
            popout = PreviewNavigationToolbar(object())
        self.assertIn("另開視窗", {item[0] for item in embedded.toolitems})
        self.assertNotIn("另開視窗", {item[0] for item in popout.toolitems})
        embedded.open_window()
        callback.assert_called_once_with()

    def test_surface_dispose_is_complete_independent_and_idempotent(self):
        owner = _Window()
        first = _surface(owner=owner)
        second = _surface((4, 8), owner=owner)
        first.selection_targets.append({"key": "one"})
        first.connect("draw_event", lambda _event: None)
        first.schedule_after("scroll", 10, lambda: None)
        first_toolbar = first.toolbar
        first.dispose()
        first.dispose()
        self.assertFalse(first.active)
        self.assertTrue(first.disposed)
        self.assertEqual(first.connection_ids, [])
        self.assertEqual(first.after_ids, {})
        self.assertEqual(first.selection_targets, [])
        self.assertIsNone(first.figure)
        self.assertIsNone(first.ax)
        self.assertIsNone(first.canvas)
        self.assertIsNone(first.toolbar)
        self.assertIsNone(first.owner)
        self.assertIsNone(first.interaction)
        self.assertTrue(first_toolbar.destroyed)
        self.assertTrue(second.active)

    def test_preview_target_key_has_project_and_engineering_context(self):
        first = PreviewTargetKey(1, "jack", "S1", zoning="A")
        self.assertEqual(first, PreviewTargetKey(1, "jack", "S1", zoning="A"))
        self.assertNotEqual(first, PreviewTargetKey(2, "jack", "S1", zoning="A"))
        self.assertNotEqual(first, PreviewTargetKey(1, "jack", "S1", zoning="B"))


class MainPreviewRenderingTests(unittest.TestCase):
    def assert_engineering_content_without_validation(self, surface):
        texts = [text.get_text() for text in surface.ax.texts]
        self.assertTrue({"W1", "S1", "B1", "6000", "4000", "600", "300", "7000"} <= set(texts), texts)
        self.assertTrue(any(text.startswith("★") for text in texts), texts)
        self.assertIn("圍令：1\n支撐：1\n斜撐：1", texts)
        self.assertFalse(any("驗證" in text or "測試原因" in text or "目前組合" in text for text in texts))
        self.assertTrue(any(line.get_linewidth() == 6 for line in surface.ax.lines))
        self.assertTrue(any(line.get_color() == "#d62728" for line in surface.ax.lines))
        self.assertTrue(any(target["kind"] == "jack" for target in surface.selection_targets))
        self.assertEqual(len(surface.selection_overlay), 1)
        self.assertFalse(surface.figure.texts)

    def test_interactive_previews_preserve_engineering_content_in_every_validation_state(self):
        for state in ("pending", "passed", "failed", "incomplete", "not_evaluable"):
            with self.subTest(state=state):
                app, embedded = _layout_app(state)
                self.addCleanup(embedded.dispose)
                before = copy.deepcopy(app._project_results.to_payload([]))
                with patch("bracing_optimizer.application.result_validation.ValidateProjectResults.evaluate",
                           side_effect=AssertionError("preview evaluated")):
                    app.update_preview(preserve_view=False)
                    app._select_preview_target(embedded.selection_targets[0], embedded)
                    self.assert_engineering_content_without_validation(embedded)
                    with _patched_ui([_Window()]):
                        app._open_preview_popout()
                    popout = app._preview_popout_surface
                    self.addCleanup(popout.dispose)
                    self.assert_engineering_content_without_validation(popout)
                self.assertEqual(app._project_results.to_payload([]), before)
                self.assertFalse(app.project_dirty)

    def test_empty_geometry_only_and_unselected_previews_have_no_validation_text(self):
        for mode in ("empty", "geometry-only", "unselected"):
            with self.subTest(mode=mode):
                app, embedded = _layout_app()
                self.addCleanup(embedded.dispose)
                if mode == "empty":
                    app.project_data = ProjectDataModel()
                if mode != "unselected":
                    app._project_results = ProjectResultModel()
                    app._project_results.enable_history()
                else:
                    for (kind, member), _key in app._project_results.selected_plan_ids.items():
                        app._project_results.select_plan(kind, member, None)
                app.update_preview(preserve_view=False)
                texts = [text.get_text() for text in embedded.ax.texts]
                self.assertFalse(any("驗證" in text or "目前組合" in text for text in texts))
                self.assertIsNotNone(embedded.counts_text)
                with _patched_ui([_Window()]):
                    app._open_preview_popout()
                popout = app._preview_popout_surface
                self.addCleanup(popout.dispose)
                for surface in (embedded, popout):
                    if surface.disposed:
                        continue
                    texts = [text.get_text() for text in surface.ax.texts]
                    self.assertFalse(any("驗證" in text or "目前組合" in text for text in texts))
                    self.assertIsNotNone(surface.counts_text)
                    self.assertFalse(surface.figure.texts)

    def test_update_renders_only_committed_active_surface(self):
        app, embedded = _app()
        app.update_preview(preserve_view=False)
        render = Mock(wraps=app._render_preview_surface)
        app._render_preview_surface = render
        app.update_preview(preserve_view=True)
        render.assert_called_once_with(embedded, preserve_view=True, clear_missing=True)
        self.assertEqual(app._active_preview_surfaces(), (embedded,))

    def test_staging_refresh_marks_pending_without_rendering(self):
        app, embedded = _app()
        staged = _surface((4, 8), owner=app.root)
        staged.active = False
        staged.staged = True
        app._preview_staged_surface = staged
        app._preview_host_mode = app.PREVIEW_POPOUT_STAGING
        app._render_preview_surface = Mock()
        app.update_preview(preserve_view=False)
        app.update_preview(preserve_view=True)
        app._render_preview_surface.assert_not_called()
        self.assertTrue(app._preview_pending_refresh)
        self.assertIs(app._resolve_preview_surface(), embedded)

    def test_popout_refresh_updates_only_the_committed_popout(self):
        app, embedded = _app()
        with _patched_ui([_Window()]):
            app._open_preview_popout()
        popout = app._preview_popout_surface
        app.walers.append({
            "WalerID": "W2", "StartX": 9000, "StartY": 0,
            "EndX": 10000, "EndY": 0,
        })
        app.update_preview(preserve_view=False)
        self.assertTrue(embedded.disposed)
        self.assertIsNone(app._embedded_preview_surface)
        self.assertIn("W2", {target["identifier"] for target in popout.selection_targets})
        self.assertEqual(app._active_preview_surfaces(), (popout,))

    def test_preserve_false_refits_and_preserve_true_keeps_current(self):
        app, surface = _app()
        app.update_preview(preserve_view=False)
        old_home = surface.home_viewport
        surface.set_viewport(((100, 400), (-100, 100)))
        current = surface.current_viewport()
        history = surface.toolbar.push_count
        app.walers.append({
            "WalerID": "W2", "StartX": 9000, "StartY": 3000,
            "EndX": 10000, "EndY": 3000,
        })
        app.update_preview(preserve_view=True)
        self.assertEqual(surface.current_viewport(), current)
        self.assertGreaterEqual(surface.home_xlim[1], 10000)
        self.assertNotEqual(surface.home_viewport, old_home)
        self.assertEqual(surface.toolbar.push_count, history)
        app.update_preview(preserve_view=False)
        xlim, ylim = surface.current_viewport()
        self.assertEqual(surface.current_viewport(), surface.home_viewport)
        self.assertLessEqual(xlim[0], 9000)
        self.assertGreaterEqual(xlim[1], 10000)
        self.assertLessEqual(ylim[0], 3000)
        self.assertGreaterEqual(ylim[1], 3000)

    def test_selection_only_preserves_view_home_zoom_history_and_render_count(self):
        app, surface = _app()
        app.update_preview(preserve_view=False)
        surface.set_viewport(((100, 400), (-100, 100)))
        target = surface.selection_targets[0]
        before = (surface.current_viewport(), surface.home_viewport, surface.toolbar.zoom,
                  surface.toolbar.update_count, surface.toolbar.push_count)
        render = Mock(wraps=app._render_preview_surface)
        app._render_preview_surface = render
        app._select_preview_target(target, surface)
        app._sync_preview_to_geometry_selection("walers", "waler", 0)
        after = (surface.current_viewport(), surface.home_viewport, surface.toolbar.zoom,
                 surface.toolbar.update_count, surface.toolbar.push_count)
        self.assertEqual(app._preview_selected_key, target["key"])
        self.assertEqual(len(surface.selection_overlay), 1)
        self.assertEqual(before, after)
        render.assert_not_called()

    def test_export_is_disposable_and_side_effect_free(self):
        app, surface = _layout_app()
        app.update_preview(preserve_view=False)
        app._select_preview_target(surface.selection_targets[0], surface)
        surface.set_viewport(((100, 400), (-100, 100)))
        before = (surface.current_viewport(), surface.home_viewport,
                  tuple(surface.selection_targets), surface.toolbar.push_count,
                  app._preview_last_committed_snapshot,
                  copy.deepcopy(app._project_results.to_payload([])), app.project_dirty,
                  app._preview_selected_key, tuple(surface.selection_overlay), surface.toolbar.zoom)
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "preview.png"
            app._ask_export_scale = Mock(return_value=100)
            with (patch("main.filedialog.asksaveasfilename", return_value=str(destination)),
                  patch("main.messagebox.showinfo"),
                  patch("main.messagebox.showerror") as showerror):
                app._export_preview_image(surface)
            self.assertTrue(destination.is_file())
            showerror.assert_not_called()
        after = (surface.current_viewport(), surface.home_viewport,
                 tuple(surface.selection_targets), surface.toolbar.push_count,
                 app._preview_last_committed_snapshot,
                 app._project_results.to_payload([]), app.project_dirty,
                 app._preview_selected_key, tuple(surface.selection_overlay), surface.toolbar.zoom)
        self.assertEqual(before, after)

    def test_recovery_export_uses_root_without_committing_surface(self):
        app, embedded = _app()
        embedded.dispose()
        app._active_preview_surface = None
        app._embedded_preview_surface = None
        app._preview_host_mode = app.PREVIEW_RECOVERY_PLACEHOLDER
        app._bind_preview_aliases(None)
        app._ask_export_scale = Mock(return_value=None)
        app._export_preview_image(None)
        app._ask_export_scale.assert_called_once_with(app.root)
        self.assertIsNone(app._resolve_preview_surface())

    def test_recovery_export_success_keeps_recovery_and_formal_state(self):
        app, embedded = _layout_app()
        project_data = app.project_data
        project_results = app._project_results
        payload = copy.deepcopy(project_results.to_payload([]))
        embedded.dispose()
        app._active_preview_surface = None
        app._embedded_preview_surface = None
        app._preview_host_mode = app.PREVIEW_RECOVERY_PLACEHOLDER
        app._bind_preview_aliases(None)
        app._ask_export_scale = Mock(return_value=100)
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "recovery.png"
            with (patch("main.filedialog.asksaveasfilename", return_value=str(destination)),
                  patch("main.messagebox.showinfo"),
                  patch("main.messagebox.showerror") as showerror):
                app._export_preview_image(None)
            self.assertTrue(destination.is_file())
        showerror.assert_not_called()
        self.assertEqual(app._preview_host_mode, app.PREVIEW_RECOVERY_PLACEHOLDER)
        self.assertIsNone(app._resolve_preview_surface())
        self.assertIs(app.project_data, project_data)
        self.assertIs(app._project_results, project_results)
        self.assertEqual(project_results.to_payload([]), payload)
        self.assertFalse(app.project_dirty)

    def test_export_failure_disposes_export_only_surface(self):
        app, surface = _layout_app()
        app.update_preview(False)
        before = (copy.deepcopy(app._project_results.to_payload([])), surface.current_viewport(),
                  surface.home_viewport, app._preview_last_committed_snapshot, app.project_dirty)
        created = []
        original = MainPreviewSurface.create_export

        def capture_export(*args, **kwargs):
            export_surface = original(*args, **kwargs)
            created.append(export_surface)
            return export_surface

        app._ask_export_scale = Mock(return_value=100)
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "failed.png"
            with (patch.object(MainPreviewSurface, "create_export", side_effect=capture_export),
                  patch("main.filedialog.asksaveasfilename", return_value=str(destination)),
                  patch("matplotlib.figure.Figure.savefig", side_effect=OSError("disk")),
                  patch("main.messagebox.showerror") as showerror):
                app._export_preview_image(surface)
        showerror.assert_called_once()
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].disposed)
        self.assertIs(app._resolve_preview_surface(), surface)
        self.assertEqual(before, (app._project_results.to_payload([]), surface.current_viewport(),
                                 surface.home_viewport, app._preview_last_committed_snapshot, app.project_dirty))


class MainPreviewExportStatusTests(unittest.TestCase):
    def assert_export_layout(self, app, figure, expected, scale):
        self.assertEqual([text.get_text() for text in figure.texts], [expected])
        self.assertNotIn("\n", expected)
        renderer = figure.canvas.get_renderer()
        caption = figure.texts[0].get_window_extent(renderer)
        self.assertTrue(figure.bbox.contains(caption.x0, caption.y0))
        self.assertTrue(figure.bbox.contains(caption.x1, caption.y1))
        ax = figure.axes[0]
        self.assertFalse(caption.overlaps(ax.get_tightbbox(renderer)))
        self.assertFalse(any("驗證" in text.get_text() or "測試原因" in text.get_text()
                             for text in ax.texts))
        self.assertEqual(figure.canvas.get_width_height(), (1600 * scale, 1000 * scale))
        xlim, ylim = ax.get_xlim(), ax.get_ylim()
        self.assertLessEqual(xlim[0], 0)
        self.assertGreaterEqual(xlim[1], 12000)
        self.assertLessEqual(ylim[0], 0)
        self.assertGreaterEqual(ylim[1], 3000)
        self.assertFalse(app.project_dirty)

    def test_png_and_jpeg_use_current_state_only_and_preserve_formal_results(self):
        labels = {"pending": "待驗證", "passed": "通過", "failed": "不合法",
                  "incomplete": "未完成", "not_evaluable": "無法完成驗證"}
        savefig = Figure.savefig
        for state, label in labels.items():
            for suffix, image_format in (("png", "PNG"), ("jpg", "JPEG")):
                with self.subTest(state=state, format=suffix):
                    app, embedded = _layout_app(state)
                    self.addCleanup(embedded.dispose)
                    app.result_validation_var = SimpleNamespace(get=lambda: "目前組合：通過")
                    history = app._project_results.enable_history()
                    validation = history.current_validation
                    validation["combination"]["reason"] = "非常長的原因不應加入圖片" * 200
                    validation["combination"]["issues"] = [
                        {"code": "test", "message": f"問題{index}", "facts": {}} for index in range(20)]
                    history.replace_validation(validation)
                    before = copy.deepcopy(app._project_results.to_payload([]))
                    app._ask_export_scale = Mock(return_value=100)
                    calls = []

                    def checked_save(figure, path, **kwargs):
                        self.assert_export_layout(app, figure, f"組合驗證狀態：{label}", 1)
                        calls.append(figure)
                        savefig(figure, path, **kwargs)

                    with tempfile.TemporaryDirectory() as directory:
                        path = Path(directory) / f"preview.{suffix}"
                        with (patch("main.filedialog.asksaveasfilename", return_value=str(path)),
                              patch("main.messagebox.showinfo"),
                              patch("main.messagebox.showerror") as showerror,
                              patch.object(Figure, "savefig", autospec=True, side_effect=checked_save),
                              patch("bracing_optimizer.application.result_validation.ValidateProjectResults.evaluate",
                                    side_effect=AssertionError("export evaluated"))):
                            app._export_preview_image(embedded)
                        showerror.assert_not_called()
                        self.assertEqual(len(calls), 1)
                        with Image.open(path) as image:
                            self.assertEqual(image.format, image_format)
                            self.assertEqual(image.size, (1600, 1000))
                    self.assertEqual(app._project_results.to_payload([]), before)
                    self.assertFalse(embedded.figure.texts)

    def test_all_supported_scales_keep_single_status_outside_the_complete_drawing(self):
        for scale in SupportInputApp.EXPORT_SCALE_OPTIONS:
            with self.subTest(scale=scale):
                app, embedded = _layout_app("not_evaluable")
                self.addCleanup(embedded.dispose)
                app._ask_export_scale = Mock(return_value=scale)
                calls = []

                def checked_save(figure, *_args, **_kwargs):
                    self.assert_export_layout(app, figure, "組合驗證狀態：無法完成驗證", scale // 100)
                    calls.append(True)

                with (patch("main.filedialog.asksaveasfilename", return_value="preview.png"),
                      patch("main.messagebox.showinfo"),
                      patch("main.messagebox.showerror") as showerror,
                      patch.object(Figure, "savefig", autospec=True, side_effect=checked_save)):
                    app._export_preview_image(embedded)
                showerror.assert_not_called()
                self.assertEqual(calls, [True])

    def test_no_selection_uses_one_line_without_creating_or_validating_results(self):
        for mode in ("empty", "geometry-only", "unselected"):
            with self.subTest(mode=mode):
                app, embedded = _layout_app("passed")
                self.addCleanup(embedded.dispose)
                if mode == "empty":
                    app.project_data = ProjectDataModel()
                if mode != "unselected":
                    app._project_results = ProjectResultModel()
                else:
                    for kind, member in app._project_results.selected_plan_ids:
                        app._project_results.select_plan(kind, member, None)
                before = copy.deepcopy(app._project_results.to_payload([]))
                app._ask_export_scale = Mock(return_value=100)
                captions = []

                def capture(figure, *_args, **_kwargs):
                    captions.extend(text.get_text() for text in figure.texts)

                with (patch("main.filedialog.asksaveasfilename", return_value="preview.png"),
                      patch("main.messagebox.showinfo"),
                      patch("main.messagebox.showerror") as showerror,
                      patch.object(Figure, "savefig", autospec=True, side_effect=capture),
                      patch("bracing_optimizer.application.result_validation.ValidateProjectResults.evaluate",
                            side_effect=AssertionError("empty export evaluated"))):
                    app._export_preview_image(embedded)
                showerror.assert_not_called()
                self.assertEqual(captions, ["無勾選配置成果"])
                self.assertEqual(app._project_results.to_payload([]), before)
                self.assertFalse(app.project_dirty)

    def test_cancelled_export_creates_no_surface_and_keeps_the_current_view(self):
        for stage in ("scale", "path"):
            with self.subTest(stage=stage):
                app, embedded = _layout_app()
                self.addCleanup(embedded.dispose)
                app.update_preview(False)
                embedded.set_viewport(((100, 400), (-100, 100)))
                before = (embedded.current_viewport(), embedded.home_viewport,
                          copy.deepcopy(app._project_results.to_payload([])), app.project_dirty)
                app._ask_export_scale = Mock(return_value=None if stage == "scale" else 100)
                with (patch("main.filedialog.asksaveasfilename", return_value=""),
                      patch.object(MainPreviewSurface, "create_export") as create):
                    app._export_preview_image(embedded)
                create.assert_not_called()
                self.assertEqual(before, (embedded.current_viewport(), embedded.home_viewport,
                                         app._project_results.to_payload([]), app.project_dirty))


class MainPreviewLifecycleTests(unittest.TestCase):
    def test_open_commits_popout_disposes_embedded_and_preserves_view(self):
        app, embedded = _app()
        app.update_preview(preserve_view=False)
        embedded.set_viewport(((200, 800), (-100, 100)))
        source_view = embedded.current_viewport()
        window = _Window()
        with _patched_ui([window]):
            result = app._open_preview_popout()
        popout = app._preview_popout_surface
        self.assertIs(result, window)
        self.assertEqual(app._preview_host_mode, app.PREVIEW_POPOUT_ACTIVE)
        self.assertEqual(app._active_preview_surfaces(), (popout,))
        self.assertTrue(embedded.disposed)
        self.assertIsNone(app._embedded_preview_surface)
        self.assertIs(app.canvas, popout.canvas)
        self.assertIsNotNone(app._preview_placeholder)
        self.assertLessEqual(popout.current_viewport()[0][0], source_view[0][0])
        self.assertGreaterEqual(popout.current_viewport()[0][1], source_view[0][1])
        self.assertLessEqual(popout.current_viewport()[1][0], source_view[1][0])
        self.assertGreaterEqual(popout.current_viewport()[1][1], source_view[1][1])

    def test_duplicate_open_recalls_existing_window(self):
        app, _embedded = _app()
        window = _Window()
        with _patched_ui([window]):
            first = app._open_preview_popout()
            second = app._open_preview_popout()
        self.assertIs(first, second)
        self.assertEqual(window.calls.count(("deiconify",)), 2)
        self.assertEqual(len(app._active_preview_surfaces()), 1)

    def test_open_failure_rolls_back_only_target_and_can_retry(self):
        app, embedded = _app()
        windows = [_Window(), _Window()]
        original = app._render_preview_surface
        attempts = {"count": 0}

        def fail_staged(surface, **kwargs):
            if surface is not embedded:
                attempts["count"] += 1
                if attempts["count"] == 1:
                    raise RuntimeError("first failure")
            return original(surface, **kwargs)

        app._render_preview_surface = fail_staged
        with (_patched_ui(windows), patch("main.messagebox.showerror") as showerror):
            self.assertIsNone(app._open_preview_popout())
            self.assertIs(app._resolve_preview_surface(), embedded)
            self.assertTrue(embedded.active)
            self.assertIs(app._open_preview_popout(), windows[1])
        showerror.assert_called_once()
        self.assertEqual(app._preview_host_mode, app.PREVIEW_POPOUT_ACTIVE)

    def test_commit_barrier_rerenders_latest_project_before_commit(self):
        app, embedded = _app()
        original = app._render_preview_surface
        calls = []

        def mutate_after_first(surface, **kwargs):
            calls.append(surface)
            result = original(surface, **kwargs)
            if len(calls) == 1:
                app.walers.append({
                    "WalerID": "W2", "StartX": 9000, "StartY": 0,
                    "EndX": 10000, "EndY": 0,
                })
                app.update_preview(False)
                app.update_preview(True)
            return result

        app._render_preview_surface = mutate_after_first
        with _patched_ui([_Window()]):
            app._open_preview_popout()
        popout = app._preview_popout_surface
        self.assertEqual(len(calls), 2)
        self.assertTrue(embedded.disposed)
        self.assertIn("W2", {target["identifier"] for target in popout.selection_targets})

    def test_commit_barrier_uses_latest_selection(self):
        app, _embedded = _app()
        original = app._render_preview_surface
        first = {"done": False}

        def select_after_first(surface, **kwargs):
            result = original(surface, **kwargs)
            if not first["done"]:
                first["done"] = True
                app._apply_preview_selection(surface.selection_targets[0]["key"])
            return result

        app._render_preview_surface = select_after_first
        with _patched_ui([_Window()]):
            app._open_preview_popout()
        self.assertIsNotNone(app._preview_selected_key)
        self.assertEqual(len(app._preview_popout_surface.selection_overlay), 1)

    def test_commit_barrier_clears_selection_only_from_latest_target_set(self):
        app, embedded = _app()
        app.update_preview(preserve_view=False)
        app._apply_preview_selection(embedded.selection_targets[0]["key"])
        original = app._render_preview_surface
        calls = {"count": 0}

        def remove_target_after_first(surface, **kwargs):
            result = original(surface, **kwargs)
            calls["count"] += 1
            if calls["count"] == 1:
                app.walers.clear()
                app.update_preview(False)
            return result

        app._render_preview_surface = remove_target_after_first
        with _patched_ui([_Window()]):
            app._open_preview_popout()
        self.assertEqual(calls["count"], 2)
        self.assertIsNone(app._preview_selected_key)
        self.assertEqual(app._preview_popout_surface.selection_targets, [])

    def test_popout_selection_and_table_sync_preserve_view_and_history(self):
        app, _embedded = _app()
        with _patched_ui([_Window()]):
            app._open_preview_popout()
        popout = app._preview_popout_surface
        popout.set_viewport(((100, 400), (-100, 100)))
        target = popout.selection_targets[0]
        before = (
            popout.current_viewport(),
            popout.home_viewport,
            popout.toolbar.zoom,
            popout.toolbar.update_count,
            popout.toolbar.push_count,
        )
        render = Mock(wraps=app._render_preview_surface)
        app._render_preview_surface = render
        app._select_preview_target(target, popout)
        app._sync_preview_to_geometry_selection("walers", "waler", 0)
        after = (
            popout.current_viewport(),
            popout.home_viewport,
            popout.toolbar.zoom,
            popout.toolbar.update_count,
            popout.toolbar.push_count,
        )
        self.assertEqual(before, after)
        self.assertEqual(len(popout.selection_overlay), 1)
        self.assertIsNotNone(app._preview_placeholder)
        render.assert_not_called()

    def test_close_restores_embedded_and_preserves_formal_state(self):
        app, _embedded = _app()
        app.project_dirty = True
        app.current_project_path = Path("project.json")
        project_data = app.project_data
        project_results = app._project_results
        with _patched_ui([_Window()]):
            app._open_preview_popout()
            popout = app._preview_popout_surface
            app._close_preview_popout()
        self.assertEqual(app._preview_host_mode, app.PREVIEW_EMBEDDED_ACTIVE)
        self.assertIs(app._resolve_preview_surface(), app._embedded_preview_surface)
        self.assertTrue(popout.disposed)
        self.assertIs(app.project_data, project_data)
        self.assertIs(app._project_results, project_results)
        self.assertTrue(app.project_dirty)
        self.assertEqual(app.current_project_path, Path("project.json"))

    def test_restore_failure_keeps_popout_active(self):
        app, _embedded = _app()
        with _patched_ui([_Window()]):
            app._open_preview_popout()
            popout = app._preview_popout_surface
            app._render_preview_surface = Mock(side_effect=RuntimeError("restore"))
            with patch("main.messagebox.showerror") as showerror:
                self.assertIsNone(app._restore_embedded_preview())
        showerror.assert_called_once()
        self.assertEqual(app._preview_host_mode, app.PREVIEW_POPOUT_ACTIVE)
        self.assertIs(app._resolve_preview_surface(), popout)
        self.assertTrue(popout.active)

    def test_restore_reentry_does_not_create_a_second_embedded_target(self):
        app, _embedded = _app()
        with _patched_ui([_Window()]):
            app._open_preview_popout()
            popout = app._preview_popout_surface
            original_factory = app._create_preview_surface
            original_render = app._render_preview_surface
            created = []
            nested_results = []

            def track_factory(*args, **kwargs):
                surface = original_factory(*args, **kwargs)
                created.append(surface)
                return surface

            first = {"done": False}

            def reenter_during_render(surface, **kwargs):
                result = original_render(surface, **kwargs)
                if not first["done"]:
                    first["done"] = True
                    nested_results.append(app._restore_embedded_preview())
                    nested_results.append(app._open_preview_popout())
                    self.assertIs(app._resolve_preview_surface(), popout)
                return result

            app._create_preview_surface = track_factory
            app._render_preview_surface = reenter_during_render
            restored = app._restore_embedded_preview()
        self.assertEqual(len(created), 1)
        self.assertEqual(nested_results, [None, None])
        self.assertIs(restored, app._embedded_preview_surface)
        self.assertTrue(popout.disposed)

    def test_recovery_reentry_keeps_one_staged_target(self):
        app, embedded = _app()
        embedded.dispose()
        app._active_preview_surface = None
        app._embedded_preview_surface = None
        app._preview_host_mode = app.PREVIEW_RECOVERY_PLACEHOLDER
        app._bind_preview_aliases(None)
        window = _Window()
        with _patched_ui([window]):
            original_factory = app._create_preview_surface
            original_render = app._render_preview_surface
            created = []
            nested_results = []

            def track_factory(*args, **kwargs):
                surface = original_factory(*args, **kwargs)
                created.append(surface)
                return surface

            first = {"done": False}

            def reenter_during_render(surface, **kwargs):
                result = original_render(surface, **kwargs)
                if not first["done"]:
                    first["done"] = True
                    nested_results.append(app._restore_embedded_preview())
                    nested_results.append(app._open_preview_popout())
                return result

            app._create_preview_surface = track_factory
            app._render_preview_surface = reenter_during_render
            opened = app._open_preview_popout()
        self.assertIs(opened, window)
        self.assertEqual(len(created), 1)
        self.assertIsNone(nested_results[0])
        self.assertIs(nested_results[1], window)
        self.assertEqual(app._active_preview_surfaces(), (created[0],))

    def test_runtime_failure_falls_back_once_and_late_callbacks_are_inert(self):
        app, _embedded = _app()
        with _patched_ui([_Window()]):
            app._open_preview_popout()
            popout = app._preview_popout_surface
            late_generation = popout.generation
            with patch("main.messagebox.showerror") as showerror:
                app._handle_preview_popout_failure(RuntimeError("boom"), popout)
                app._handle_preview_popout_failure(RuntimeError("late"), popout)
                event = SimpleNamespace(widget=_Widget(), width=100, height=100)
                app._on_preview_surface_resize(event, popout, generation=late_generation)
        showerror.assert_called_once()
        self.assertTrue(popout.disposed)
        self.assertEqual(app._preview_host_mode, app.PREVIEW_EMBEDDED_ACTIVE)
        self.assertEqual(len(app._active_preview_surfaces()), 1)

    def test_double_failure_enters_recovery_then_retry_succeeds(self):
        app, _embedded = _app()
        with _patched_ui([_Window()]):
            app._open_preview_popout()
            popout = app._preview_popout_surface
            original_factory = app._create_preview_surface
            app._create_preview_surface = Mock(side_effect=RuntimeError("fallback"))
            with patch("main.messagebox.showerror") as showerror:
                app._handle_preview_popout_failure(RuntimeError("render"), popout)
            self.assertEqual(app._preview_host_mode, app.PREVIEW_RECOVERY_PLACEHOLDER)
            self.assertIsNone(app.figure)
            app._create_preview_surface = original_factory
            restored = app._restore_embedded_preview()
        showerror.assert_called_once()
        self.assertTrue(popout.disposed)
        self.assertIsNotNone(restored)
        self.assertEqual(app._preview_host_mode, app.PREVIEW_EMBEDDED_ACTIVE)

    def test_recovery_can_reopen_popout_and_invalid_snapshot_falls_back_to_home(self):
        app, embedded = _app()
        embedded.dispose()
        app._active_preview_surface = None
        app._embedded_preview_surface = None
        app._preview_host_mode = app.PREVIEW_RECOVERY_PLACEHOLDER
        app._preview_last_committed_snapshot = ((float("nan"), 1.0), (0.0, 1.0))
        app._bind_preview_aliases(None)
        with _patched_ui([_Window()]):
            window = app._open_preview_popout()
        popout = app._preview_popout_surface
        self.assertIsNotNone(window)
        self.assertEqual(app._preview_host_mode, app.PREVIEW_POPOUT_ACTIVE)
        self.assertEqual(popout.current_viewport(), popout.home_viewport)
        self.assertIs(app._resolve_preview_surface(), popout)

    def test_staged_popout_close_rolls_back_without_disposing_source(self):
        app, embedded = _app()
        generation = app._next_preview_transition(
            app.PREVIEW_POPOUT_STAGING,
            source=embedded,
            origin_mode=app.PREVIEW_EMBEDDED_ACTIVE,
        )
        staged = _surface((4, 8), owner=app.root)
        staged.active = False
        app._preview_staged_surface = staged
        app._preview_staged_window = _Window()
        app._cancel_staged_popout(generation)
        self.assertEqual(app._preview_host_mode, app.PREVIEW_EMBEDDED_ACTIVE)
        self.assertIs(app._resolve_preview_surface(), embedded)
        self.assertFalse(embedded.disposed)
        self.assertTrue(staged.disposed)

    def test_late_close_from_disposed_popout_cannot_affect_new_popout(self):
        app, _embedded = _app()
        windows = [_Window(), _Window()]
        with _patched_ui(windows):
            app._open_preview_popout()
            first = app._preview_popout_surface
            stale_close = windows[0].protocols["WM_DELETE_WINDOW"]
            app._restore_embedded_preview()
            app._open_preview_popout()
            second = app._preview_popout_surface
            stale_close()
        self.assertTrue(first.disposed)
        self.assertIsNot(first, second)
        self.assertIs(app._resolve_preview_surface(), second)
        self.assertEqual(app._preview_host_mode, app.PREVIEW_POPOUT_ACTIVE)
        self.assertFalse(second.disposed)

    def test_shutdown_invalidates_transition_and_disposes_all_resources(self):
        app, embedded = _app()
        staged = _surface((4, 8), owner=app.root)
        staged.active = False
        staged.staged = True
        app._preview_staged_surface = staged
        app._preview_staged_window = _Window()
        app._preview_host_mode = app.PREVIEW_POPOUT_STAGING
        generation = app._preview_transition_generation
        app._shutdown_preview_surfaces()
        app._cancel_staged_popout(generation)
        app.update_preview()
        self.assertEqual(app._preview_host_mode, app.PREVIEW_CLOSING)
        self.assertTrue(embedded.disposed)
        self.assertTrue(staged.disposed)
        self.assertEqual(app._active_preview_surfaces(), ())
        self.assertIsNone(app.figure)
        self.assertIsNone(app.canvas)


if __name__ == "__main__":
    unittest.main()
