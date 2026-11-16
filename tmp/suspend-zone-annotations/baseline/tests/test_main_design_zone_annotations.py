import copy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bracing_optimizer.presentation.main_preview_surface import MainPreviewSurface
from tests.test_main_preview_popout import _app, _patched_ui, _Window
from tests.zone_annotation_fixtures import equivalent_owners


def annotation_app():
    app, surface = _app()
    app.project_data, _, _ = equivalent_owners()
    app.project_dirty = False
    return app, surface


class MainDesignZoneAnnotationTests(unittest.TestCase):
    def test_vertical_long_names_full_fit_reserves_free_space_away_from_legend(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        settings = app.project_data.support_design_settings
        app.project_data.support_design_settings = replace(settings, zones=tuple(
            replace(z, name='北側第一施工分區' if z.id == 'A' else '中央第二施工分區') for z in settings.zones))
        for row in app.project_data.struts:
            for prefix in ('Start', 'End'):
                row[prefix+'X'],row[prefix+'Y'] = row[prefix+'Y'],row[prefix+'X']
        surface.figure.set_dpi(150)
        surface.figure.set_size_inches(6,4)
        app.update_preview()
        legend = surface.ax.get_legend().get_window_extent(surface.canvas.get_renderer())
        for layout in surface.zone_annotation_artist.layouts:
            x0,y0,x1,y1=layout.text_bounds
            overlap=max(0.,min(x1,legend.x1)-max(x0,legend.x0))*max(0.,min(y1,legend.y1)-max(y0,legend.y0))
            self.assertEqual(overlap,0.)

    def test_formal_geometry_annotations_are_noninteractive_and_not_validation_or_legend_entries(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        baseline = copy.deepcopy(app.project_data.__dict__)
        app.update_preview()
        artist = surface.zone_annotation_artist
        self.assertEqual([layout.text for layout in artist.layouts], ["A區", "A區", "B區"])
        self.assertEqual(len(surface.selection_targets), 6)
        self.assertEqual(artist.contains(object()), (False, {}))
        self.assertNotIn("A區", surface.ax.get_legend_handles_labels()[1])
        self.assertEqual(app.project_data.__dict__, baseline)
        self.assertFalse(app.project_dirty)

    def test_rename_reassign_geometry_and_project_replace_remove_old_artist(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        app.update_preview()
        old = surface.zone_annotation_artist
        settings = app.project_data.support_design_settings
        app.project_data.support_design_settings = replace(settings,
            zones=(replace(settings.zones[0], name="北側完整分區名稱"), settings.zones[1]),
            assignments=tuple(replace(a, zone_id="A") for a in settings.assignments))
        view = surface.current_viewport()
        app.update_preview(preserve_view=True)
        self.assertIsNone(old.surface)
        self.assertFalse(old.drawn_artists)
        self.assertEqual([layout.text for layout in surface.zone_annotation_artist.layouts], ["北側完整分區名稱"])
        self.assertEqual(surface.current_viewport(), view)
        app.project_data.struts[0]["StartY"] = -20000
        app.project_data.struts[0]["EndY"] = -20000
        app.update_preview(preserve_view=True)
        self.assertEqual(surface.current_viewport(), view)
        app.project_data.support_design_settings = None
        app.update_preview(preserve_view=True)
        self.assertIsNone(surface.zone_annotation_artist)

    def test_native_draw_home_resize_zoom_and_dpi_preserve_blocks_and_font_size(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        app.update_preview()
        artist = surface.zone_annotation_artist
        blocks = artist.blocks
        home = surface.home_viewport
        surface.ax.set_xlim(-50000, 90000)
        surface.ax.set_ylim(-30000, 60000)
        surface.canvas.draw()
        self.assertIs(artist.blocks, blocks)
        surface.figure.set_dpi(150)
        surface.figure.set_size_inches(10, 6)
        surface.canvas.draw()
        self.assertTrue(all(text.get_fontsize() == 10 for text in artist.drawn_artists if hasattr(text, "get_fontsize")))
        self.assertIs(artist.blocks, blocks)
        surface.set_viewport(home)
        surface.canvas.draw()
        self.assertEqual([layout.text for layout in artist.layouts], ["A區", "A區", "B區"])

    def test_full_extent_repeated_does_not_accumulate_padding(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        views = []
        for _ in range(3):
            app.update_preview()
            views.append(surface.home_viewport)
        self.assertEqual(views[0], views[1])
        self.assertEqual(views[1], views[2])
        x0, y0, x1, y1 = surface.ax.bbox.extents
        for layout in surface.zone_annotation_artist.layouts:
            a, b, c, d = layout.bounds
            self.assertTrue(x0 <= a <= c <= x1 and y0 <= b <= d <= y1, (layout.bounds, surface.ax.bbox.extents))

    def test_popout_stage_commit_return_and_disposal_use_latest_annotations(self):
        app, embedded = annotation_app()
        self.addCleanup(lambda: app._shutdown_preview_surfaces())
        app.update_preview()
        previous = embedded.zone_annotation_artist
        with _patched_ui([_Window()]):
            app._open_preview_popout()
        popout = app._preview_popout_surface
        self.assertEqual([layout.text for layout in popout.zone_annotation_artist.layouts], ["A區", "A區", "B區"])
        self.assertTrue(embedded.disposed)
        self.assertIsNone(previous.surface)
        with _patched_ui():
            app._restore_embedded_preview()
        restored = app._active_preview_surface
        self.assertTrue(popout.disposed)
        self.assertEqual([layout.text for layout in restored.zone_annotation_artist.layouts], ["A區", "A區", "B區"])

    def test_export_only_surfaces_include_annotations_and_leave_active_state(self):
        app, active = annotation_app()
        self.addCleanup(active.dispose)
        app.update_preview()
        snapshot = (active.current_viewport(), app._preview_selected_key, app.project_dirty,
                    copy.deepcopy(app.project_data.__dict__))
        with tempfile.TemporaryDirectory() as directory:
            for extension in ("png", "jpg"):
                export = MainPreviewSurface.create_export((10, 6), 150)
                self.addCleanup(export.dispose)
                app._render_preview_surface(export, preserve_view=False, clear_missing=False)
                self.assertEqual([layout.text for layout in export.zone_annotation_artist.layouts], ["A區", "A區", "B區"])
                path = Path(directory) / ("preview." + extension)
                export.figure.savefig(path)
                self.assertGreater(path.stat().st_size, 1000)
                artist = export.zone_annotation_artist
                export.dispose()
                self.assertIsNone(artist.surface)
        self.assertEqual((active.current_viewport(), app._preview_selected_key, app.project_dirty, app.project_data.__dict__), snapshot)


if __name__ == "__main__":
    unittest.main()
