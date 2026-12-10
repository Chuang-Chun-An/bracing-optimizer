"""Native Preview checks using the v2 zone/Beam elevation authority."""

import copy
from dataclasses import replace
import json
import logging
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from tests.recognition_gui_helpers import recognize_and_wait, wait_for_recognition
from types import SimpleNamespace
from unittest.mock import patch

from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MemberAssignment, MemberDesignSettings, MemberDesignZone,
    assign_member_zone,
)
from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.member_elevations import ROLE_COLLECTIONS
from dxf_import.preview_visibility import ElevationFilter
from dxf_import.review_workflow import DXFReviewWorkflow
from tests import test_dxf_constraint_sources as fixtures
from tests.sample_dxf_assets import Y1A_DXF_PATH


class MemberDesignPreviewTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.preferences = Path(folder.name) / 'ui.json'
        self.enterContext(patch.object(DXFImportDialog, '_ui_state_path', return_value=self.preferences))
        self.enterContext(patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR))
        for target in (
            'dxf_import.design_zone_annotation_projection.review_zone_geometry',
            'dxf_import.zone_annotation_rendering.draw_canvas_zone_annotations',
            'dxf_import.zone_annotation_rendering.fit_canvas_annotation_viewport',
        ):
            self.enterContext(patch(target, side_effect=AssertionError('preview invoked dormant annotation core')))

    def assert_annotations_disabled(self, dialog):
        self.assertFalse(dialog.preview_scene.zone_annotation_items)
        self.assertEqual(getattr(dialog, '_zone_annotation_layouts', ()), ())
        self.assertFalse(any('zone_annotations' in dialog.canvas.gettags(item)
                             for item in dialog.canvas.find_all()))

    def open_dialog(self, path, roles, state=None, cached=None):
        if state is None:
            importer = DXFImporter(path).read()
            roles = {layer: roles.get(layer, 'ignore') for layer in importer.layer_names}
            session = DXFReviewWorkflow(importer, path,
                support_design_enabled=True, support_design_version=2)
            session.recognize(roles)
            state, cached = session.serialize_review_state(), session.world_result
        dialog = DXFImportDialog(self.root, path, initial_state=state, initial_world_result=cached,
            resume_review=True, support_design_enabled=True, support_design_version=2)
        self.root.update()
        wait_for_recognition(dialog)
        self.assertFalse(self.errors)
        self.assert_annotations_disabled(dialog)
        self.addCleanup(self.cancel_callbacks, dialog)
        return dialog

    def cancel_callbacks(self, dialog):
        for identifier in self.root.tk.call('after', 'info'):
            self.root.after_cancel(identifier)

    def choose(self, dialog, choice):
        dialog.preview_elevation_control.current(dialog._preview_elevation_options.index(choice))
        dialog.preview_elevation_control.event_generate('<<ComboboxSelected>>')
        self.root.update()
        self.assertFalse(self.errors)
        self.assert_annotations_disabled(dialog)

    def settings(self, dialog):
        entries = dialog.review_workflow.support_design_entries()
        return MemberDesignSettings(zones=(MemberDesignZone('A', 'A', -3500), MemberDesignZone('B', 'B', -3500)),
            assignments=tuple(MemberAssignment(entry.role, entry.key, 'A' if i % 2 else 'B')
                              for i, entry in enumerate(entries) if entry.role != 'beam' and entry.eligible),
            beam_settings=tuple(BeamDesignSetting(entry.key, elevation_mm=0) for entry in entries
                                if entry.role == 'beam' and entry.eligible))

    def commit(self, dialog, settings):
        workflow = dialog.review_workflow
        workflow.set_support_design_settings(settings, expected_revision=workflow.revision,
            source_fingerprint=workflow._current_source_fingerprint())
        dialog._sync_review_workflow_state()
        self.root.update()
        self.assertFalse(self.errors)
        self.assert_annotations_disabled(dialog)

    def assert_source_and_hits(self, dialog):
        projection = dialog._preview_elevation_projection()
        checked = 0
        for role in ROLE_COLLECTIONS:
            for handle, items in dialog.preview_scene.source_handle_items.items():
                for item in items:
                    if dialog._preview_role_tag(role) in dialog.canvas.gettags(item):
                        expected = projection.source_matches(role, handle, dialog.preview_elevation_filter)
                        self.assertEqual(dialog.canvas.itemcget(item, 'state'), 'normal' if expected else 'hidden')
                        checked += 1
        self.assertGreater(checked, 0)
        for member_id, _start, _end in dialog.canvas_member_hit_lines:
            self.assertTrue(dialog._member_is_base_visible(dialog._member_by_id(member_id)))
        for member_id, items in dialog.preview_scene.component_items.items():
            if not dialog._member_is_base_visible(dialog._member_by_id(member_id)):
                self.assertTrue(all(dialog.canvas.itemcget(item, 'state') == 'hidden' for item in items))

    def exercise(self, dialog):
        self.assertEqual(dialog._preview_elevation_projection().values_mm, (0,))
        settings = self.settings(dialog)
        self.commit(dialog, settings)
        self.assertEqual(dialog._preview_elevation_projection().values_mm, (-3500, 0))
        workflow = dialog.review_workflow
        before = copy.deepcopy(dialog._build_review_state())
        revision, view = workflow.revision, dialog.preview_view_bounds
        selection = copy.deepcopy(dialog.selection_state)
        editor = dialog._open_support_design_settings()
        editor.zone_elevation.set('1.200')
        editor.beam_elevation.set('2.400')
        self.assertTrue(editor.sync_fields())
        self.root.update()
        editor.close()
        self.root.update()
        self.assertEqual(dialog._build_review_state(), before)
        self.assertEqual(dialog._preview_elevation_projection().values_mm, (-3500, 0))
        with patch.object(workflow, 'recognize', side_effect=AssertionError('filter recognized')):
            for choice in (ElevationFilter('exact', 0), ElevationFilter('exact', -3500),
                           ElevationFilter('unset'), ElevationFilter()):
                self.choose(dialog, choice)
                self.assert_source_and_hits(dialog)
                self.assertEqual(dialog._build_review_state(), before)
                self.assertEqual(workflow.revision, revision)
                self.assertEqual(dialog.preview_view_bounds, view)
                self.assertEqual(dialog.selection_state, selection)
        self.choose(dialog, ElevationFilter('exact', -3500))
        draft = replace(settings, zones=tuple(replace(zone, elevation_mm=-4000) for zone in settings.zones))
        old_items = set(dialog.canvas.find_all())
        self.commit(dialog, draft)
        self.assertFalse(old_items & set(dialog.canvas.find_all()))
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter('exact', -3500))
        self.assertEqual(dialog._preview_elevation_projection().values_mm, (-4000, 0))
        self.assert_source_and_hits(dialog)
        cleared = replace(draft, zones=(draft.zones[0], replace(draft.zones[1], elevation_mm=None)))
        self.commit(dialog, cleared)
        self.choose(dialog, ElevationFilter('unset'))
        self.assert_source_and_hits(dialog)
        eligible = {entry.key for entry in workflow.support_design_entries() if entry.eligible}
        moved_member = next(assignment for assignment in cleared.assignments
                            if assignment.zone_id == 'B' and assignment.member_id in eligible)
        moved = assign_member_zone(cleared, moved_member.role, moved_member.member_id, 'A')
        moved = replace(moved, beam_settings=tuple(replace(beam, elevation_mm=1200) for beam in moved.beam_settings))
        self.commit(dialog, moved)
        self.assertEqual(dialog._preview_elevation_projection().values_mm, (-4000, 1200))
        self.choose(dialog, ElevationFilter('exact', 1200))
        self.assert_source_and_hits(dialog)
        self.choose(dialog, ElevationFilter('unset'))
        dialog._hide_preview_window()
        dialog._open_preview_window()
        self.root.update()
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter('unset'))
        dialog._pause()
        state = json.loads(json.dumps(dialog.review_state))
        self.assertNotIn('preview_elevation_filter', state)
        self.assertNotIn('preview_elevation_filter', json.loads(self.preferences.read_text(encoding='utf8')))
        resumed = self.open_dialog(dialog.file_path, workflow.layer_roles, state=state)
        self.assertEqual(resumed.preview_elevation_filter, ElevationFilter())
        self.assertEqual(resumed.review_workflow.support_design_state.settings,
                         workflow.support_design_state.settings)

    def test_actual_dxf_zone_and_beam_values_refresh_preview_and_resume(self):
        fixture = fixtures.DxfConstraintSourcePortTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.exercise(self.open_dialog(fixture.path, {'WALE': 'waler', 'SUPPORT': 'strut', 'BEAM': 'beam'}))

    def assert_candidate_endpoint_picking(self, dialog, member_id):
        workflow = dialog.review_workflow
        self.assertIs(dialog.candidate_point_store, workflow.candidate_point_store)
        self.assertIs(dialog.selection_controller.candidate_store, workflow.candidate_point_store)
        dialog._select_member(member_id, refit=True, clear_problem=True)
        self.root.update()
        points = workflow.candidate_point_store.component_points(member_id)
        self.assertTrue(points)
        self.assertEqual(set(dialog.preview_scene.candidate_point_items), {point.id for point in points})
        self.assertEqual({key for key, _ in dialog.canvas_candidate_hit_points}, {point.id for point in points})
        before = workflow.world_result
        revision = workflow.revision
        for endpoint in ('start', 'end'):
            dialog._begin_candidate_pick('pick_' + endpoint)
            self.root.update()
            current = getattr(dialog.selection_state, 'pending_' + endpoint + '_point_id')
            eligible = [point for point in points if endpoint in point.valid_for]
            self.assertTrue(eligible)
            point = next((point for point in eligible if point.id != current), eligible[0])
            item = dialog.preview_scene.candidate_point_items[point.id]
            self.assertIn(dialog.canvas.itemcget(item, 'state'), ('', 'normal'))
            self.assertEqual(dialog.canvas.itemcget(item, 'outline'), '#f9a825')
            x, y = dialog._candidate_canvas_point(point)
            # Y1A has nearby source/contact points. Use the normal zoom tool
            # until this click identifies one point, as the UI requires.
            for _ in range(20):
                hits = dialog._preview_candidate_hits((x, y), dialog.canvas_candidate_hit_points)
                if hits == (point.id,):
                    break
                dialog._on_canvas_mousewheel(SimpleNamespace(x=x, y=y, delta=120))
                self.root.update()
                x, y = dialog._candidate_canvas_point(point)
            self.assertEqual(dialog._preview_candidate_hits((x, y), dialog.canvas_candidate_hit_points), (point.id,))
            dialog._on_canvas_click(SimpleNamespace(x=x, y=y))
            self.root.update()
            self.assertEqual(getattr(dialog.selection_state, 'pending_' + endpoint + '_point_id'), point.id)
            self.assertEqual(dialog.selection_state.selected_candidate_point_id, point.id)
            self.assertEqual(dialog.selection_state.mode, 'idle')
        self.assertIs(workflow.world_result, before)
        self.assertEqual(workflow.revision, revision)
        self.assertFalse(self.errors)

    def recognize_fresh_dialog(self, path, roles):
        dialog = DXFImportDialog(self.root, path,
            support_design_enabled=True, support_design_version=2)
        self.addCleanup(self.cancel_callbacks, dialog)
        self.root.update()
        old_store = dialog.candidate_point_store
        self.assertEqual(old_store.component_ids(), ())
        for layer, variable in dialog.layer_use_vars.items():
            variable.set(dialog.ROLE_TO_USE[roles.get(layer, 'ignore')])
        recognize_and_wait(dialog)
        self.root.update()
        self.assertIsNot(dialog.review_workflow.candidate_point_store, old_store)
        return dialog

    def test_first_v2_recognition_displays_candidates_and_picks_endpoints(self):
        fixture = fixtures.DxfConstraintSourcePortTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        dialog = self.recognize_fresh_dialog(fixture.path, {'WALE': 'waler', 'SUPPORT': 'strut', 'BEAM': 'beam'})
        self.assert_candidate_endpoint_picking(dialog, dialog.result.struts[0].id)

    def test_design_commit_rebinds_candidates_for_endpoint_picking(self):
        fixture = fixtures.DxfConstraintSourcePortTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        dialog = self.open_dialog(fixture.path, {'WALE': 'waler', 'SUPPORT': 'strut', 'BEAM': 'beam'})
        old_store = dialog.candidate_point_store
        self.commit(dialog, self.settings(dialog))
        self.assertIsNot(dialog.review_workflow.candidate_point_store, old_store)
        self.assert_candidate_endpoint_picking(dialog, dialog.result.walers[0].id)

    def test_full_scene_fits_geometry_once_and_zone_names_do_not_add_padding(self):
        fixture = fixtures.DxfConstraintSourcePortTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        dialog = self.open_dialog(fixture.path, {'WALE': 'waler', 'SUPPORT': 'strut', 'BEAM': 'beam'})

        def full_view():
            dialog.preview_view_bounds = None
            dialog.preview_fit_all = True
            with patch.object(dialog.preview_viewport, 'fit', wraps=dialog.preview_viewport.fit) as fit:
                dialog._rebuild_preview_scene()
                self.root.update()
                fit.assert_called_once()
                self.assert_annotations_disabled(dialog)
                return dialog.preview_view_bounds, fit.call_args.args[0]

        before = full_view()
        settings = dialog.review_workflow.support_design_state.settings
        renamed = replace(settings, zones=tuple(replace(zone, name='很長的中文分區名稱' + zone.id)
                                               for zone in settings.zones))
        self.commit(dialog, renamed)
        self.assertEqual(full_view(), before)
        self.assertEqual(full_view(), before)
        view = dialog.preview_view_bounds
        dialog._rebuild_preview_scene()
        for actual, expected in zip(dialog.preview_view_bounds, view):
            self.assertAlmostEqual(actual, expected, places=8)
        self.assertFalse(self.errors)

    @unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A DXF test asset unavailable')
    def test_y1a_first_recognition_displays_candidates_and_picks_endpoints(self):
        roles = {layer: DXFImportDialog.USE_TO_ROLE[label] for layer, label in Y1A_LAYER_MAPPING.items()}
        dialog = self.recognize_fresh_dialog(Y1A_DXF_PATH, roles)
        for members in (dialog.result.walers, dialog.result.struts, dialog.result.braces):
            with self.subTest(member=members[0].id):
                self.assert_candidate_endpoint_picking(dialog, members[0].id)

    @unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A DXF test asset unavailable')
    def test_y1a_real_source_outlines_labels_hits_and_unset_values(self):
        importer = DXFImporter(Y1A_DXF_PATH).read()
        roles = {layer: DXFImportDialog.USE_TO_ROLE[label] for layer, label in Y1A_LAYER_MAPPING.items()
                 if layer in importer.layer_names}
        dialog = self.open_dialog(Y1A_DXF_PATH, roles)
        self.assertEqual(len(dialog.world_result.braces), 16)
        self.exercise(dialog)


if __name__ == '__main__':
    unittest.main()
