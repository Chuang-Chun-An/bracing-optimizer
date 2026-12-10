import copy
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from bracing_optimizer.domain.member_elevation import MemberElevation
from dxf_import.candidate_points import CandidatePointStore
from dxf_import.preview_visibility import ElevationFilter, build_elevation_projection
from dxf_import.models import Beam, Column, CoordinateSystem, SelectionState, SourceGeometry, SourceText, Strut, Waler
from dxf_import.preview import RenderDirty, RenderScheduler
import test_dxf_preview_visibility as visibility_fixtures
from test_dxf_preview_visibility import _Variable, _member_arguments


def subject(identifier, *handles):
    return SimpleNamespace(id=identifier, source_handles=handles)


def result(**kwargs):
    return SimpleNamespace(**kwargs)


class ElevationProjectionTests(unittest.TestCase):
    def test_real_changed_source_recovery_is_unset_without_initializing_or_reusing_history(self):
        from dataclasses import replace
        from dxf_import.models import GeometryTolerances
        from dxf_import.review_recovery import ReviewRecoveryStatus
        from dxf_import.review_recovery_planner import ReviewRecoveryPlanner
        from dxf_import.review_workflow import DXFReviewWorkflow
        import test_dxf_member_elevations as fixtures
        workflow = fixtures.workflow(fixtures.result(walers=(fixtures.waler(),),
            layer_classification={"WALER": "waler"}))
        workflow.set_elevation_groups({"primary_support": "-3.5"})
        saved = workflow.serialize_review_state()
        candidate = replace(workflow.world_result, source_fingerprint="NEW")
        importer = SimpleNamespace(source_fingerprint="NEW", layer_names=("WALER",),
            tolerances=GeometryTolerances(), convert=lambda **kwargs: candidate)
        importer.read = lambda: importer
        planner = ReviewRecoveryPlanner(geometry_tolerance_mm=1., ambiguity_tolerance_mm=1.,
            importer_factory=lambda path: importer, workflow_factory=DXFReviewWorkflow)
        recovery = planner.plan("candidate.dxf", "NEW", saved, "BASE")
        self.assertEqual(recovery.status, ReviewRecoveryStatus.COMPATIBLE_RECOVERY_AVAILABLE)
        restored = fixtures.workflow(candidate, initial_state=recovery.plan.stage.recovered_state,
                                     resume_review=True)
        before = restored.serialize_review_state()
        projection = build_elevation_projection(restored.result, restored.snapshot.elevation_values)
        self.assertTrue(projection.member_matches("waler", "W1", ElevationFilter("unset")))
        self.assertFalse(projection.source_matches("waler", "HW", ElevationFilter("exact", -3500)))
        self.assertEqual(projection.values_mm, ())
        self.assertEqual(restored.serialize_review_state(), before)

    def test_exact_options_are_sorted_unique_and_zero_is_not_unset(self):
        members = tuple(subject(str(n), str(n)) for n in range(5))
        readings = {("strut", str(n)): MemberElevation(value)
                    for n, value in enumerate((-3500, -3500, 0, 1200, None))}
        projection = build_elevation_projection(result(struts=members), readings)
        self.assertEqual([x.label for x in projection.options(ElevationFilter())],
                         ["全部", "未設定", "-3.500 m", "0.000 m", "1.200 m"])
        self.assertTrue(projection.member_matches("strut", "2", ElevationFilter("exact", 0)))
        self.assertFalse(projection.member_matches("strut", "4", ElevationFilter("exact", 0)))
        self.assertTrue(projection.member_matches("strut", "4", ElevationFilter("unset")))
        self.assertFalse(projection.member_matches("strut", "2", ElevationFilter("unset")))

    def test_review_value_is_unset_and_history_does_not_supply_a_value(self):
        data = result(walers=(subject("W", "A"),), elevation_group_values_mm={"first": -3500})
        projection = build_elevation_projection(data, {("waler", "W"): MemberElevation(-3500, True)})
        self.assertEqual(projection.values_mm, ())
        self.assertTrue(projection.source_matches("waler", "A", ElevationFilter("unset")))
        self.assertFalse(projection.source_matches("waler", "A", ElevationFilter("exact", -3500)))

    def test_current_individual_values_and_missing_restored_values_are_read_only(self):
        data = result(struts=(subject("S1", "A"), subject("S2", "B")))
        readings = {("strut", "S1"): MemberElevation(-3700), ("strut", "S2"): MemberElevation(None)}
        before = copy.deepcopy((data, readings))
        projection = build_elevation_projection(data, readings)
        self.assertFalse(projection.member_matches("strut", "S1", ElevationFilter("exact", -3500)))
        self.assertEqual(projection.values_mm, (-3700,))
        self.assertEqual((data, readings), before)
        with self.assertRaises(TypeError):
            projection.members[("strut", "S1")] = 0

    def test_catalogue_only_source_supplies_options_without_formal_members(self):
        data = result(source_member_catalogue=(("waler", subject("source-a", "A")),))
        projection = build_elevation_projection(data, {("waler", "source-a"): MemberElevation(-4000)})
        self.assertEqual(projection.values_mm, (-4000,))
        self.assertTrue(projection.source_matches("waler", "a", ElevationFilter("exact", -4000)))
        self.assertFalse(projection.source_matches("waler", "A", ElevationFilter("unset")))

    def test_unavailable_catalogue_source_cannot_borrow_canonical_value(self):
        data = result(walers=(subject("W", "A", "B"),),
                      source_member_catalogue=(("waler", subject("source-a", "A")),))
        projection = build_elevation_projection(data, {("waler", "W"): MemberElevation(-3500),
            ("waler", "source-a"): MemberElevation(-3500, True)})
        self.assertFalse(projection.source_matches("waler", "A", ElevationFilter("exact", -3500)))
        self.assertTrue(projection.source_matches("waler", "B", ElevationFilter("exact", -3500)))
        self.assertTrue(projection.source_matches("waler", "A", ElevationFilter("unset")))

    def test_shared_root_uses_union_without_showing_other_member(self):
        data = result(beams=(subject("B1", "ROOT"), subject("B2", "ROOT")))
        projection = build_elevation_projection(data, {("beam", "B1"): MemberElevation(-3500),
                                                      ("beam", "B2"): MemberElevation(-6000)})
        choice = ElevationFilter("exact", -3500)
        self.assertTrue(projection.source_matches("beam", "ROOT", choice))
        self.assertTrue(projection.member_matches("beam", "B1", choice))
        self.assertFalse(projection.member_matches("beam", "B2", choice))

    def test_catalogue_identity_already_formal_uses_the_single_exposed_reading(self):
        data = result(walers=(subject("W", "A"),),
                      source_member_catalogue=(("waler", subject("source-a", "A")),))
        projection = build_elevation_projection(data, {("waler", "W"): MemberElevation(-3500)})
        self.assertTrue(projection.source_matches("waler", "A", ElevationFilter("exact", -3500)))

    def test_excluded_and_absent_history_do_not_create_options(self):
        data = result(walers=(subject("W", "A"),),
                      excluded_sources=(SimpleNamespace(role="waler", source_handles=("A",)),))
        projection = build_elevation_projection(data, {("waler", "W"): MemberElevation(-3500),
                                                      ("waler", "gone"): MemberElevation(-9000)})
        self.assertEqual(projection.values_mm, ())
        self.assertFalse(projection.source_matches("waler", "unknown", ElevationFilter("exact", 0)))
        self.assertTrue(projection.source_matches("waler", "unknown", ElevationFilter("unset")))

    def test_reference_roles_are_not_elevation_filtered(self):
        projection = build_elevation_projection(None, {})
        for choice in (ElevationFilter("unset"), ElevationFilter("exact", -3500)):
            for role in ("column", "continuous_wall", "auxiliary"):
                self.assertTrue(projection.member_matches(role, "C", choice))
                self.assertTrue(projection.source_matches(role, "C", choice))

    def test_vanished_selection_is_retained_and_exact_is_integer_only(self):
        projection = build_elevation_projection(None, {})
        choice = ElevationFilter("exact", -3500)
        self.assertEqual(projection.options(choice)[-1], choice)
        for value in (True, 0.0, None):
            with self.assertRaises(ValueError):
                ElevationFilter("exact", value)
        with self.assertRaises(ValueError):
            ElevationFilter("all", 0)


class ElevationPreviewTests(unittest.TestCase):
    def make_dialog(self):
        dialog, canvas, scene = visibility_fixtures.DXFPreviewRoleVisibilityTests()._dialog_with_canvas()
        first = Waler(**_member_arguments("W1", (0., 0.), (10., 0.)))
        second = Waler(**_member_arguments("W2", (0., 4.), (10., 4.)))
        dialog.result = SimpleNamespace(
            walers=(first, second), struts=(), braces=(), beams=(), columns=(), corner_braces=(),
            coordinate_system=CoordinateSystem(), excluded_sources=(), layer_classification={},
            source_geometry=tuple(SourceGeometry("waler", member.source_handles[0],
                (member.start, member.end), False) for member in (first, second)),
            source_texts=(SourceText("waler", "H_W2", "second", (5., 4.), 1.),),
        )
        dialog._review_snapshot = SimpleNamespace(elevation_values={
            ("waler", "W1"): MemberElevation(-3500), ("waler", "W2"): MemberElevation(-6000),
        })
        dialog.preview_elevation_filter = ElevationFilter()
        dialog.preview_elevation_var = _Variable("全部")
        dialog.render_scheduler = Mock()
        return dialog, canvas, scene

    def prepare_overlay(self, dialog, selected, others=()):
        dialog.selection_state = SelectionState(selected_component_id=selected.id)
        members = {member.id: member for member in (selected, *others)}
        dialog._selected_member = lambda: selected
        dialog._member_by_id = members.get
        dialog.candidate_point_store = SimpleNamespace(get=lambda *_: None)
        dialog._ensure_preview_overlay_items = Mock()
        dialog._set_overlay_line = Mock()
        dialog._set_overlay_marker = Mock()
        dialog.performance_diagnostics = SimpleNamespace(
            record=Mock(), selection_overlay_updates=0, engineering_member_rebuilds=0,
        )

    def test_control_is_single_readonly_separate_from_roles_and_defaults_all(self):
        dialog = visibility_fixtures.DXFPreviewRoleVisibilityTests()._dialog_with_controls()
        control = dialog.preview_elevation_control
        self.assertEqual(control.options["state"], "readonly")
        self.assertEqual(control.options["values"], ("全部", "未設定"))
        self.assertNotIn(control, dialog.preview_visibility_controls.values())
        self.assertFalse(dialog.preview_visibility_body.mapped)
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter())
        self.assertEqual(tuple(control.options["bindings"]), ("<<ComboboxSelected>>",))

    def test_filter_updates_members_labels_sources_text_and_hits_together(self):
        dialog, canvas, scene = self.make_dialog()
        dialog._draw_source_geometry_layer(dialog.result.source_geometry)
        dialog._draw_source_text_layer(dialog.result.source_texts)
        dialog._set_preview_elevation_filter(ElevationFilter("exact", -3500))
        dialog._draw_engineering_members()
        self.assertEqual(set(scene.component_items), {"W1"})
        self.assertEqual({x[0] for x in dialog.canvas_member_hit_lines}, {"W1"})
        self.assertTrue(all(canvas.items[item]["state"] == "hidden"
                            for item in scene.source_handle_items["H_W2"]))
        self.assertTrue(all(canvas.items[item]["state"] == "normal"
                            for item in scene.source_handle_items["H_W1"]))
        options = dialog._preview_elevation_source_options()
        visible = dialog._visible_preview_source_geometry(dialog.result, show_source=True, **options)
        self.assertEqual([item.source_handle for item in visible], ["H_W1"])
        self.assertEqual(dialog._visible_preview_source_texts(dialog.result.source_texts,
                         show_source=True, **options), ())
        dialog.show_source_var.set(False)
        dialog._update_source_layer_visibility()
        self.assertIn("W1", scene.component_items)
        self.assertTrue(all(canvas.items[item]["state"] == "hidden"
                            for item in scene.source_handle_items["H_W1"]))
        dialog.show_source_var.set(True)
        dialog._set_preview_elevation_filter(ElevationFilter())
        dialog._draw_engineering_members()
        self.assertEqual(set(scene.component_items), {"W1", "W2"})
        self.assertTrue(all(canvas.items[item]["state"] == "normal"
                            for items in scene.source_handle_items.values() for item in items))

    def test_role_switch_does_not_reset_filter_or_its_available_options(self):
        dialog, _, _ = self.make_dialog()
        dialog._set_preview_elevation_filter(ElevationFilter("exact", -3500))
        dialog._set_preview_roles_visible(False)
        self.assertEqual(dialog.preview_elevation_filter, ElevationFilter("exact", -3500))
        self.assertEqual([x.label for x in dialog._preview_elevation_options],
                         ["全部", "未設定", "-6.000 m", "-3.500 m"])
        self.assertFalse(dialog._member_is_base_visible(dialog.result.walers[0]))
        dialog._set_preview_roles_visible(True)
        self.assertFalse(dialog._member_is_base_visible(dialog.result.walers[1]))

    def test_focus_only_reveals_the_existing_requested_source(self):
        dialog, canvas, scene = self.make_dialog()
        dialog._draw_source_geometry_layer(dialog.result.source_geometry)
        dialog._set_preview_elevation_filter(ElevationFilter("exact", -3500))
        dialog.focus_handles = {"H_W2"}
        dialog._update_source_layer_visibility()
        self.assertEqual(canvas.items[scene.source_handle_items["H_W2"][0]]["state"], "normal")
        dialog.focus_handles.clear()
        dialog._update_source_layer_visibility()
        self.assertEqual(canvas.items[scene.source_handle_items["H_W2"][0]]["state"], "hidden")
        self.assertEqual(dialog.preview_elevation_filter.value_mm, -3500)

    def test_vanished_exact_and_unset_values_update_without_automatic_switch(self):
        dialog, _, _ = self.make_dialog()
        dialog._set_preview_elevation_filter(ElevationFilter("exact", -3500))
        dialog.review_workflow = SimpleNamespace(candidate_point_store=CandidatePointStore(.01), snapshot=SimpleNamespace(
            elevation_values={("waler", "W1"): MemberElevation(-3700),
                              ("waler", "W2"): MemberElevation(-6000)}))
        dialog._refresh_pending_source_exclusion_controls = Mock()
        dialog._sync_review_workflow_state()
        self.assertEqual(dialog.preview_elevation_filter.value_mm, -3500)
        self.assertEqual([x.value_mm for x in dialog._preview_elevation_options[2:]],
                         [-6000, -3700, -3500])
        self.assertFalse(dialog._member_is_base_visible(dialog.result.walers[0]))
        dialog.render_scheduler.request.assert_called_with(RenderDirty.FULL_SCENE)

    def test_real_canonical_edit_and_legacy_separation_use_resolved_workflow_values(self):
        from test_dxf_elevation_sources import ElevationSourcePipelineTests
        fixture = ElevationSourcePipelineTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        workflow = fixture.session
        dialog, _, _ = visibility_fixtures.DXFPreviewRoleVisibilityTests()._dialog_with_canvas()
        dialog.review_workflow = workflow
        dialog._review_snapshot = workflow.snapshot
        dialog.preview_elevation_filter = ElevationFilter("exact", -1000)
        dialog.render_scheduler = Mock()
        dialog._refresh_pending_source_exclusion_controls = Mock()
        combined = next(x for x in workflow.result.walers if len(x.source_handles) == 2)
        workflow.set_member_elevation("waler", combined.id, "-1")
        dialog._sync_review_workflow_state()
        projection = dialog._preview_elevation_projection()
        self.assertTrue(projection.source_matches("waler", fixture.first, dialog.preview_elevation_filter))
        self.assertTrue(projection.source_matches("waler", fixture.second, dialog.preview_elevation_filter))
        fixture.restore_legacy_source_elevation(fixture.first, "-2")
        dialog.review_workflow = fixture.session
        dialog._sync_review_workflow_state()
        projection = dialog._preview_elevation_projection()
        self.assertFalse(projection.source_matches("waler", fixture.first, dialog.preview_elevation_filter))
        self.assertTrue(projection.source_matches("waler", fixture.second, dialog.preview_elevation_filter))
        self.assertEqual(dialog.preview_elevation_filter.value_mm, -1000)
        dialog.render_scheduler.request.assert_called_with(RenderDirty.FULL_SCENE)

    def test_hidden_selected_member_stays_selected_but_stale_hover_tooltip_disappears(self):
        dialog, canvas, scene = self.make_dialog()
        selected = dialog.result.walers[1]
        self.prepare_overlay(dialog, selected)
        dialog.selection_state.hovered_component_id = selected.id
        dialog.preview_elevation_filter = ElevationFilter("exact", -3500)
        for key in ("component_tooltip_bg", "component_tooltip"):
            scene.selection_items[key] = canvas.create_text(0, 0, state="normal")
        dialog._update_preview_selection_overlay(update_associations=True)
        dialog._set_overlay_line.assert_any_call("selected_component", selected)
        dialog._set_overlay_line.assert_any_call("hovered_component", None)
        self.assertEqual(dialog.selection_state.hovered_component_id, "W2")
        for key in ("component_tooltip_bg", "component_tooltip"):
            self.assertEqual(canvas.items[scene.selection_items[key]]["state"], "hidden")

    def test_cross_elevation_associations_do_not_inherit_selection_exception(self):
        dialog, _, scene = self.make_dialog()
        support = Strut(**_member_arguments("S", (0., 0.), (10., 0.)),
                        from_waler="W1", to_waler="W2", associated_beams=("B",), associated_columns=("C",))
        beam = Beam(**_member_arguments("B", (1., 0.), (1., 10.)))
        column = Column(**_member_arguments("C", (5., 0.), (5., 10.)))
        dialog.result.struts = (support,)
        dialog.result.beams = (beam,)
        dialog.result.columns = (column,)
        dialog._review_snapshot.elevation_values[("beam", "B")] = MemberElevation(-6000)
        self.prepare_overlay(dialog, support, (beam, column))
        dialog.preview_elevation_filter = ElevationFilter("exact", -3500)
        dialog._update_preview_selection_overlay(update_associations=True)
        self.assertIn("associated::Column::C", scene.selection_items)
        self.assertNotIn("associated::Beam::B", scene.selection_items)
        dialog.preview_elevation_filter = ElevationFilter()
        dialog._update_preview_selection_overlay(update_associations=True)
        self.assertIn("associated::Beam::B", scene.selection_items)
        dialog.preview_elevation_filter = ElevationFilter("exact", -3500)
        dialog._update_preview_selection_overlay(update_associations=True)
        self.assertNotIn("associated::Beam::B", scene.selection_items)

    def test_error_source_hits_follow_elevation_focus_and_same_result_new_snapshot(self):
        # A lazy hit query now adopts pending visibility through the real
        # scheduler, rather than certifying a Mock's never-rendered scene.
        from test_dxf_preview_pan import make_dialog
        dialog, _, _ = make_dialog()
        dialog.review_items = tuple(SimpleNamespace(key=member.id, status="unresolved",
            highest_severity="error", source_handles=member.source_handles) for member in dialog.result.walers)
        point = dialog._project_preview_point((5., 4.))
        self.assertIn("W2", dialog._error_source_hits(point))
        dialog._set_preview_elevation_filter(ElevationFilter("exact", -3500))
        self.assertNotIn("W2", dialog._error_source_hits(point))
        dialog.focus_handles.add("H_W2")
        self.assertIn("W2", dialog._error_source_hits(point))
        dialog.focus_handles.clear()
        before = dialog._current_error_source_hit_index_stamp()
        dialog._review_snapshot = SimpleNamespace(elevation_values={
            ("waler", "W1"): MemberElevation(-6000), ("waler", "W2"): MemberElevation(-3500),
        })
        self.assertNotEqual(before, dialog._current_error_source_hit_index_stamp())
        self.assertIn("W2", dialog._error_source_hits(point))

    def test_idle_flush_only_redraws_preview_and_keeps_real_selection_events(self):
        dialog, _, _ = self.make_dialog()
        self.prepare_overlay(dialog, dialog.result.walers[0])
        dialog.review_workflow = SimpleNamespace(revision=1)
        protected = ("_rebuild_candidate_tree", "_update_candidate_tree_rows",
            "_sync_tree_selections_from_state", "_sync_candidate_tree_hover",
            "_update_selected_member_panel", "_update_candidate_detail_panel")
        for name in protected:
            setattr(dialog, name, Mock())
        dialog._update_preview_candidate_action_state = Mock()
        dialog._update_performance_diagnostics_display = Mock()
        dialog._update_temporary_line_overlay = Mock()
        pending = []
        dialog.render_scheduler = RenderScheduler(lambda cb: (pending.append(cb), len(pending))[1],
                                                  dialog._flush_render_updates)
        before = (dialog.preview_view_bounds, copy.deepcopy(dialog.selection_state))
        dialog._set_preview_elevation_filter(ElevationFilter("exact", -3500))
        self.assertEqual(len(pending), 1)
        dialog.render_scheduler.flush()
        for name in protected:
            getattr(dialog, name).assert_not_called()
        self.assertEqual((dialog.preview_view_bounds, dialog.selection_state), before)
        dialog.render_scheduler.request(RenderDirty.COMPONENT_SELECTION)
        dialog._set_preview_elevation_filter(ElevationFilter())
        dialog.render_scheduler.flush()
        dialog._update_selected_member_panel.assert_called_once_with(rebuild_candidates=False)
        for name in protected:
            if name != "_update_selected_member_panel":
                getattr(dialog, name).assert_not_called()

    def test_explicit_fit_ignores_hidden_sources_and_empty_filter_keeps_view(self):
        dialog, _, _ = self.make_dialog()
        dialog.result.source_geometry = ()
        dialog.result.source_texts = ()
        dialog.preview_elevation_filter = ElevationFilter("exact", -9000)
        dialog._selected_member = lambda: None
        dialog._draw_preview = Mock()
        before = dialog.preview_view_bounds
        dialog._zoom_extents()
        self.assertEqual(dialog.preview_view_bounds, before)
        dialog._draw_preview.assert_not_called()
        dialog.preview_elevation_filter = ElevationFilter("exact", -3500)
        dialog._zoom_extents()
        dialog._draw_preview.assert_called_once()
        self.assertIsNone(dialog.preview_view_bounds)


if __name__ == "__main__":
    unittest.main()
