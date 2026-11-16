import copy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image

from bracing_optimizer.presentation.main_preview_surface import MainPreviewSurface
from bracing_optimizer.presentation.zone_annotation_matplotlib import ZoneAnnotationArtist
from tests.test_main_preview_popout import _app, _patched_ui, _Window
from tests.zone_annotation_fixtures import equivalent_owners


def annotation_app():
    app, surface = _app()
    app.project_data, _, _ = equivalent_owners()
    app.project_dirty = False
    return app, surface


class MainDesignZoneAnnotationTests(unittest.TestCase):
    def setUp(self):
        for target in (
            'bracing_optimizer.application.design_zone_annotation_projection.project_zone_geometry',
            'bracing_optimizer.presentation.zone_annotation_matplotlib.install_main_zone_annotations',
            'bracing_optimizer.presentation.zone_annotation_matplotlib.ZoneAnnotationArtist.compute_layout',
        ):
            self.enterContext(patch(target, side_effect=AssertionError('preview invoked dormant annotation core')))

    def assert_no_annotations(self, surface):
        self.assertIsNone(surface.zone_annotation_artist)
        self.assertFalse(any(isinstance(artist, ZoneAnnotationArtist) or artist.get_gid() == 'zone-annotation'
                             for artist in surface.ax.get_children()))

    def test_vertical_long_names_do_not_change_geometry_fit_or_legend(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        for row in app.project_data.struts:
            for prefix in ('Start', 'End'):
                row[prefix+'X'],row[prefix+'Y'] = row[prefix+'Y'],row[prefix+'X']
        surface.figure.set_dpi(150)
        surface.figure.set_size_inches(6,4)
        app.update_preview()
        home = surface.home_viewport
        settings = app.project_data.support_design_settings
        app.project_data.support_design_settings = replace(settings, zones=tuple(
            replace(z, name='北側第一施工分區' if z.id == 'A' else '中央第二施工分區') for z in settings.zones))
        app.update_preview()
        self.assertEqual(surface.home_viewport, home)
        self.assertEqual(surface.content_viewport, ((-1250., 26250.), (-1000., 21000.)))
        self.assertIsNotNone(surface.ax.get_legend())
        self.assert_no_annotations(surface)

    def test_formal_geometry_remains_selectable_without_annotations_or_state_changes(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        baseline = copy.deepcopy(app.project_data.__dict__)
        app.update_preview()
        self.assert_no_annotations(surface)
        self.assertEqual(len(surface.selection_targets), 6)
        self.assertEqual({text.get_text() for text in surface.ax.texts if text.get_text().startswith('project-')},
                         {f'project-{i}' for i in range(6)})
        self.assertNotIn("A區", surface.ax.get_legend_handles_labels()[1])
        self.assertEqual(app.project_data.__dict__, baseline)
        self.assertFalse(app.project_dirty)

    def test_rename_reassign_geometry_and_project_replace_keep_annotations_disabled(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        app.update_preview()
        settings = app.project_data.support_design_settings
        app.project_data.support_design_settings = replace(settings,
            zones=(replace(settings.zones[0], name="北側完整分區名稱"), settings.zones[1]),
            assignments=tuple(replace(a, zone_id="A") for a in settings.assignments))
        view = surface.current_viewport()
        app.update_preview(preserve_view=True)
        self.assert_no_annotations(surface)
        self.assertEqual(surface.current_viewport(), view)
        app.project_data.struts[0]["StartY"] = -20000
        app.project_data.struts[0]["EndY"] = -20000
        app.update_preview(preserve_view=True)
        self.assertEqual(surface.current_viewport(), view)
        self.assert_no_annotations(surface)
        app.project_data, _, _ = equivalent_owners()
        app._preview_project_scope += 1
        app.project_data.support_design_settings = None
        app.update_preview(preserve_view=True)
        self.assertIsNone(surface.zone_annotation_artist)

    def test_native_draw_home_resize_zoom_and_dpi_do_not_restore_annotations(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        app.update_preview()
        home = surface.home_viewport
        surface.ax.set_xlim(-50000, 90000)
        surface.ax.set_ylim(-30000, 60000)
        surface.canvas.draw()
        self.assert_no_annotations(surface)
        surface.figure.set_dpi(150)
        surface.figure.set_size_inches(10, 6)
        surface.canvas.draw()
        self.assert_no_annotations(surface)
        surface.set_viewport(home)
        surface.canvas.draw()
        self.assert_no_annotations(surface)

    def test_stale_artist_is_disposed_removed_and_not_recreated_on_repeated_render(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        old = ZoneAnnotationArtist(surface, (), ())
        surface.ax.add_artist(old)
        surface.zone_annotation_artist = old
        app.update_preview()
        self.assertIsNone(old.surface)
        self.assertFalse(old.drawn_artists)
        self.assertNotIn(old, surface.ax.get_children())
        targets = list(surface.selection_targets)
        app.update_preview(preserve_view=True)
        self.assert_no_annotations(surface)
        self.assertEqual(surface.selection_targets, targets)

    def test_member_label_matching_zone_name_is_not_removed(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        app.project_data.struts[0]['StrutID'] = 'A區'
        settings = app.project_data.support_design_settings
        app.project_data.support_design_settings = replace(settings, assignments=tuple(
            replace(a, member_id='A區') if a.member_id == 'project-0' else a for a in settings.assignments))
        app.update_preview()
        self.assertIn('A區', [text.get_text() for text in surface.ax.texts])
        self.assertEqual(len(surface.selection_targets), 6)
        self.assert_no_annotations(surface)

    def test_full_extent_repeated_does_not_accumulate_padding(self):
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        views = []
        for _ in range(3):
            app.update_preview()
            views.append(surface.home_viewport)
        self.assertEqual(views[0], views[1])
        self.assertEqual(views[1], views[2])
        content = ((-1000., 21000.), (-1250., 26250.))
        self.assertEqual(surface.content_viewport, content)
        self.assertEqual(surface.home_viewport, surface.aspect_fit_viewport(content))
        self.assert_no_annotations(surface)

    def test_popout_stage_commit_return_and_disposal_keep_annotations_disabled(self):
        app, embedded = annotation_app()
        self.addCleanup(lambda: app._shutdown_preview_surfaces())
        app.update_preview()
        selected = embedded.selection_targets[0]['key']
        app._preview_selected_key = selected
        with _patched_ui([_Window()]):
            app._open_preview_popout()
        popout = app._preview_popout_surface
        self.assert_no_annotations(popout)
        self.assertEqual(app._preview_selected_key, selected)
        self.assertTrue(embedded.disposed)
        with _patched_ui():
            app._restore_embedded_preview()
        restored = app._active_preview_surface
        self.assertTrue(popout.disposed)
        self.assert_no_annotations(restored)
        self.assertEqual(app._preview_selected_key, selected)

    def test_export_only_surfaces_omit_annotations_and_leave_active_state(self):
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
                self.assert_no_annotations(export)
                path = Path(directory) / ("preview." + extension)
                export.figure.savefig(path)
                self.assertGreater(path.stat().st_size, 1000)
                with Image.open(path) as saved:
                    self.assertEqual(saved.size, (1500, 900))
                export.dispose()
                self.assertTrue(export.disposed)
        self.assertEqual((active.current_viewport(), app._preview_selected_key, app.project_dirty, app.project_data.__dict__), snapshot)

    def test_recovery_export_omits_annotations_without_committing_a_preview(self):
        app, embedded = annotation_app()
        embedded.dispose()
        app._active_preview_surface = None
        app._embedded_preview_surface = None
        app._preview_host_mode = app.PREVIEW_RECOVERY_PLACEHOLDER
        app._bind_preview_aliases(None)
        app._ask_export_scale = Mock(return_value=100)
        before = copy.deepcopy((app.project_data.__dict__, app._project_results.to_payload([]),
                                app.project_dirty, app._preview_selected_key))
        created = []
        render = app._render_preview_surface

        def checked_render(surface, **kwargs):
            render(surface, **kwargs)
            self.assert_no_annotations(surface)
            self.assertEqual(len(surface.selection_targets), 6)
            created.append(surface)

        with tempfile.TemporaryDirectory() as directory:
            for extension in ('png', 'jpg'):
                path = Path(directory) / ('recovery.' + extension)
                with (patch.object(app, '_render_preview_surface', side_effect=checked_render),
                      patch('main.filedialog.asksaveasfilename', return_value=str(path)),
                      patch('main.messagebox.showinfo'),
                      patch('main.messagebox.showerror') as error):
                    app._export_preview_image(None)
                error.assert_not_called()
                with Image.open(path) as saved:
                    saved.verify()
        self.assertEqual(len(created), 2)
        self.assertTrue(all(surface.disposed for surface in created))
        self.assertIsNone(app._resolve_preview_surface())
        self.assertEqual(app._preview_host_mode, app.PREVIEW_RECOVERY_PLACEHOLDER)
        self.assertEqual((app.project_data.__dict__, app._project_results.to_payload([]),
                          app.project_dirty, app._preview_selected_key), before)

    def test_legacy_and_v1_do_not_require_conversion_or_display_settings(self):
        from bracing_optimizer.domain.support_design import SupportDesignSettings
        app, surface = annotation_app()
        self.addCleanup(surface.dispose)
        for settings in (None, SupportDesignSettings()):
            app.project_data.support_design_settings = settings
            before = copy.deepcopy(app.project_data.__dict__)
            app.update_preview()
            self.assert_no_annotations(surface)
            self.assertEqual(len(surface.selection_targets), 6)
            self.assertEqual(app.project_data.__dict__, before)


if __name__ == "__main__":
    unittest.main()
