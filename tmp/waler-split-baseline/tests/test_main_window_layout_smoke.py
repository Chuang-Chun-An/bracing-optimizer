from __future__ import annotations

import tkinter as tk
from tkinter import ttk
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from bracing_optimizer.infrastructure.project_persistence import DxfStatus
from main import SupportInputApp


class MainWindowLayoutSmokeTests(unittest.TestCase):
    def make_app(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

        def cleanup():
            for identifier in root.tk.call("after", "info"):
                root.after_cancel(identifier)
            root.destroy()

        self.addCleanup(cleanup)
        app = SupportInputApp(root)
        root.update()
        root.state("normal")
        root.geometry("1024x768")
        root.update()
        return root, app

    def test_analysis_pages_are_direct_siblings_with_default_and_explicit_navigation(self):
        root, app = self.make_app()
        tabs = app.analysis_notebook.tabs()
        self.assertEqual(tuple(app.analysis_notebook.tab(tab, "text") for tab in tabs),
                         ("構件總覽", "計算紀錄", "材料統計", "Solver 診斷", "成果匯出"))
        self.assertEqual(app.analysis_notebook.select(), str(app.member_results_tab))

        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        for tab in tabs:
            page = root.nametowidget(tab)
            self.assertIs(page.master, app.analysis_notebook)
            self.assertFalse(any(isinstance(child, ttk.Notebook) for child in descendants(page)))
        self.assertIs(app.results_tree, app.history_panel.members)
        for tab in tabs:
            app.notebook.select(app.results_tab)
            app.analysis_notebook.select(tab)
            root.update()
            app.notebook.select(app.engineering_workspace)
            root.update()
            app.notebook.select(app.results_tab)
            root.update()
            self.assertEqual(app.analysis_notebook.select(), tab)
            label = app.analysis_notebook.tab(tab, "text")
            self.assertEqual(app.context_toolbar_context_var.get(), f"目前區域：分析結果／{label}")
            self.assertIsNone(app.current_table)
            self.assertFalse(any(button.winfo_ismapped() for button in app.context_toolbar_buttons.values()))
            app._select_results_tab()
            root.update()
            self.assertEqual(app.notebook.select(), str(app.results_tab))
            self.assertEqual(app.analysis_notebook.select(), str(app.member_results_tab))

    def test_history_pages_share_verification_controls_and_other_pages_hide_them(self):
        with patch.object(SupportInputApp, "_validate_current_results") as validate, \
             patch.object(SupportInputApp, "_show_current_validation_details") as details:
            root, app = self.make_app()
            app.notebook.select(app.results_tab)
            app.result_validation_var.set("目前組合：待驗證")
            app.result_scope_var.set("目前選用兩個方案")
            app.result_scope_label.configure(foreground="#c62828")
            for tab in (app.member_results_tab, app.batch_results_tab):
                app.analysis_notebook.select(tab)
                root.update()
                self.assertTrue(app.results_footer.winfo_viewable())
                self.assertTrue(app.result_validate_button.winfo_viewable())
                self.assertTrue(app.result_details_button.winfo_viewable())
                self.assertEqual(app.result_validation_var.get(), "目前組合：待驗證")
                self.assertEqual(app.result_scope_var.get(), "目前選用兩個方案")
                self.assertEqual(str(app.result_scope_label.cget("foreground")), "#c62828")
                app.result_validate_button.invoke()
                app.result_details_button.invoke()
            self.assertEqual(validate.call_count, 2)
            self.assertEqual(details.call_count, 2)
            for tab in (app.material_results_tab, app.solver_diagnostics_tab, app.result_export_tab):
                app.analysis_notebook.select(tab)
                root.update()
                self.assertFalse(app.results_footer.winfo_ismapped())
            self.assertEqual(validate.call_count, 2)
            self.assertEqual(details.call_count, 2)

    def test_all_analysis_tabs_can_be_clicked_and_history_content_fits_supported_sizes(self):
        root, app = self.make_app()
        app.notebook.select(app.results_tab)
        sizes = ("900x600", "1024x768", "zoomed")
        for size in sizes:
            with self.subTest(size=size):
                if size == "zoomed":
                    root.state("zoomed")
                else:
                    root.state("normal")
                    root.geometry(size)
                root.update()
                notebook = app.analysis_notebook
                # Locate real tab hit regions rather than selecting hidden tabs by ID.
                targets = {}
                for x in range(notebook.winfo_width()):
                    try:
                        index = notebook.index(f"@{x},12")
                    except tk.TclError:
                        continue
                    targets.setdefault(index, x)
                self.assertEqual(set(targets), set(range(5)))
                for index, tab in enumerate(notebook.tabs()):
                    x = targets[index] + 3
                    notebook.event_generate("<ButtonPress-1>", x=x, y=12)
                    notebook.event_generate("<ButtonRelease-1>", x=x, y=12)
                    root.update()
                    self.assertEqual(notebook.select(), tab)
                    if index >= 2:
                        self.assertFalse(app.results_footer.winfo_ismapped())
                        continue
                    panel = app.history_panel if index == 0 else app.batch_history_panel
                    for widget in (panel.source_tree, panel.plans, panel.canvas, panel.details,
                                   panel.toggle_button, panel.edit_button):
                        self.assertTrue(widget.winfo_viewable(), (size, panel.view, widget))
                        self.assertGreater(widget.winfo_height(), 20)
                        self.assertLessEqual(widget.winfo_rooty() + widget.winfo_height(),
                                             panel.winfo_rooty() + panel.winfo_height())
                    for tree in (panel.source_tree, panel.plans):
                        self.assertTrue(tree.cget("yscrollcommand"))
                        self.assertTrue(tree.cget("xscrollcommand"))
                    self.assertTrue(app.result_validate_button.winfo_viewable())
                    self.assertTrue(app.result_details_button.winfo_viewable())
                    self.assertLessEqual(app.results_footer.winfo_rooty() + app.results_footer.winfo_height(),
                                         app.results_tab.winfo_rooty() + app.results_tab.winfo_height())

    def test_supported_window_sizes_keep_workspace_and_retained_toolbars_visible(self):
        root, app = self.make_app()

        self.assertFalse(hasattr(app, "project_case_selector"))
        self.assertFalse(hasattr(app, "project_quick_status_var"))
        self.assertTrue(hasattr(app, "context_toolbar"))
        self.assertTrue(hasattr(app, "preview_toolbar"))
        self.assertIn("另開視窗", app.preview_toolbar._buttons)
        self.assertEqual(
            tuple(app.workspace_tab_labels.values()),
            ("工程配置", "材料設定", "分析結果"),
        )
        self.assertEqual(
            tuple(app.table_tab_labels.values()),
            ("圍令", "支撐", "斜撐", "機料庫存", "材料規格"),
        )

        def menu_labels():
            return tuple(
                app.menu_bar.entrycget(index, "label")
                for index in range(int(app.menu_bar.index("end")) + 1)
            )

        self.assertEqual(menu_labels(), ("檔案", "專案", "說明"))
        app.dxf_asset_status_report = SimpleNamespace(
            status=DxfStatus.RUNTIME_READY
        )
        app._sync_main_menu_projection()
        self.assertEqual(menu_labels(), ("檔案", "專案 待儲存", "說明"))
        app.dxf_asset_status_report = SimpleNamespace(status=DxfStatus.MISSING)
        app._sync_main_menu_projection()
        self.assertEqual(menu_labels(), ("檔案", "專案 ⚠", "說明"))

        for notebook in (
            app.notebook,
            app.engineering_notebook,
            app.materials_notebook,
            app.analysis_notebook,
        ):
            self.assertEqual(notebook.cget("style"), "")

        for geometry in ("900x600", "1024x768"):
            with self.subTest(geometry=geometry):
                root.geometry(geometry)
                root.update()
                self.assertGreater(app.main_paned.winfo_height(), 1)
                self.assertTrue(app.context_toolbar.winfo_ismapped())

        try:
            root.state("zoomed")
            root.update()
        except tk.TclError:
            root.attributes("-zoomed", True)
            root.update()
        self.assertGreater(app.main_paned.winfo_height(), 1)
        self.assertTrue(app.context_toolbar.winfo_ismapped())


if __name__ == "__main__":
    unittest.main()
