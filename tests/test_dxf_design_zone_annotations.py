import copy
from dataclasses import replace
import math
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.presentation.cad_view_interaction import CADViewport
from dxf_import.design_zones import ReviewDesignState
from dxf_import.dialog import DXFImportDialog
from dxf_import.preview import PreviewRenderer, PreviewScene
from dxf_import.zone_annotation_rendering import fit_canvas_annotation_viewport
from tests.test_dxf_preview_visibility import _Canvas
from tests.zone_annotation_fixtures import equivalent_owners


class AnnotationCanvas(_Canvas):
    def find_all(self):
        return tuple(self.items)

    def itemcget(self, item, key):
        return self.items[item].get(key, "")

    def type(self, item):
        return self.items[item]["kind"]

    def coords(self, item, *coordinates):
        if coordinates:
            self.items[item]["coordinates"] = tuple(coordinates)
        return self.items[item]["coordinates"]

    def bbox(self, item):
        value = self.items[item]
        coords = value["coordinates"]
        if value["kind"] == "text":
            x, y = coords
            width, height = len(value["text"]) * 12, 16
            angle = math.radians(value.get("angle", 0))
            w = abs(width*math.cos(angle)) + abs(height*math.sin(angle))
            h = abs(width*math.sin(angle)) + abs(height*math.cos(angle))
            return x-w/2, y-h/2, x+w/2, y+h/2
        return min(coords[::2])-1, min(coords[1::2])-1, max(coords[::2])+1, max(coords[1::2])+1


def annotation_dialog():
    _, result, settings = equivalent_owners()
    dialog = DXFImportDialog.__new__(DXFImportDialog)
    dialog.result = result
    dialog.review_workflow = SimpleNamespace(support_design_state=ReviewDesignState(settings), revision=1)
    dialog.canvas = AnnotationCanvas()
    dialog.preview_scene = PreviewScene()
    dialog.preview_renderer = PreviewRenderer(dialog.canvas, dialog.preview_scene)
    dialog.preview_viewport = CADViewport()
    dialog.preview_viewport.configure(640, 480, 24)
    dialog.preview_viewport.fit((0, 20000, 0, 25000))
    dialog.preview_transform = dialog.preview_viewport.legacy_transform
    dialog._member_is_base_visible = lambda member: True
    return dialog


class DxfDesignZoneAnnotationTests(unittest.TestCase):
    def setUp(self):
        for target in (
            'dxf_import.dialog.DXFImportDialog._zone_annotation_world_blocks',
            'dxf_import.zone_annotation_rendering.draw_canvas_zone_annotations',
            'dxf_import.zone_annotation_rendering.fit_canvas_annotation_viewport',
        ):
            self.enterContext(patch(target, side_effect=AssertionError('preview invoked dormant annotation core')))

    def texts(self, dialog):
        return [value["text"] for value in dialog.canvas.items.values() if value["kind"] == "text"]

    def test_dedicated_layer_is_cleared_without_changing_other_layers_or_hit_identity(self):
        dialog = annotation_dialog()
        member = dialog.preview_renderer.create_line("engineering_members", 0, 0, 100, 100, component_id="S")
        source = dialog.preview_renderer.create_text("source_geometry", 20, 20, text="A區")
        old = dialog.preview_renderer.create_text("zone_annotations", 0, 0, text="A區")
        dialog._zone_annotation_facts = ('old',)
        dialog._zone_annotation_blocks = ('old',)
        dialog._zone_annotation_layouts = ('old',)
        dialog._rebuild_zone_annotation_layer()
        self.assertEqual(self.texts(dialog), ["A區"])
        self.assertIn(source, dialog.canvas.items)
        self.assertNotIn(old, dialog.canvas.items)
        self.assertIsNone(dialog._zone_annotation_facts)
        self.assertEqual(dialog._zone_annotation_blocks, ())
        self.assertEqual(dialog._zone_annotation_layouts, ())
        self.assertFalse(dialog.preview_scene.zone_annotation_items)
        self.assertEqual(dialog.preview_scene.item_to_component, {member: "S"})
        self.assertFalse(dialog.preview_scene.item_to_candidate_point)
        self.assertFalse(dialog.preview_scene.source_handle_items)
        dialog.preview_renderer.delete_layer("zone_annotations")
        self.assertFalse(dialog.preview_scene.zone_annotation_items)
        self.assertIn(member, dialog.canvas.items)
        dialog.preview_renderer.clear()
        self.assertFalse(dialog.canvas.items)

    def test_visibility_and_focus_do_not_restore_any_zone_label(self):
        dialog = annotation_dialog()
        dialog._member_is_base_visible = lambda member: member.id not in {"display-2", "display-3"}
        before = copy.deepcopy(dialog.review_workflow.support_design_state)
        dialog.selection_state = SimpleNamespace(selected_component_id="display-2")
        dialog._rebuild_zone_annotation_layer()
        self.assertFalse(self.texts(dialog))
        self.assertEqual(dialog._zone_annotation_blocks, ())
        dialog._member_is_base_visible = lambda member: False
        dialog._rebuild_zone_annotation_layer()
        self.assertFalse(dialog.preview_scene.zone_annotation_items)
        self.assertEqual(dialog.review_workflow.support_design_state, before)

    def test_rename_reassign_stale_source_and_geometry_update_do_not_restore_graphics(self):
        dialog = annotation_dialog()
        dialog._rebuild_zone_annotation_layer()
        old_items = set(dialog.preview_scene.zone_annotation_items)
        settings = dialog.review_workflow.support_design_state.settings
        settings = replace(settings, zones=(replace(settings.zones[0], name="北區"), settings.zones[1]))
        dialog.review_workflow.support_design_state = ReviewDesignState(settings)
        dialog._rebuild_zone_annotation_layer()
        self.assertFalse(self.texts(dialog))
        self.assertFalse(old_items & set(dialog.canvas.items))
        changed = replace(settings, assignments=tuple(replace(a, zone_id="A") for a in settings.assignments))
        dialog.review_workflow.support_design_state = ReviewDesignState(changed)
        dialog._rebuild_zone_annotation_layer()
        self.assertFalse(self.texts(dialog))
        for member in dialog.result.struts:
            member.source_handles = ("new-" + member.id,)
        dialog._rebuild_zone_annotation_layer()
        self.assertFalse(self.texts(dialog))

    def test_zoom_resize_and_reopen_remain_disabled_without_mutation_or_list_refresh(self):
        dialog = annotation_dialog()
        dialog._refresh_result_views = Mock(side_effect=AssertionError("annotation refreshed lists"))
        dialog._rebuild_zone_annotation_layer()
        state = copy.deepcopy(dialog.review_workflow.support_design_state)
        for bounds in ((-10000, 30000, -10000, 40000), (0, 20000, 0, 25000)):
            dialog.preview_viewport.set_view_bounds(bounds)
            preserved = dialog.preview_viewport.view_bounds
            dialog._rebuild_zone_annotation_layer()
            self.assertEqual(dialog._zone_annotation_blocks, ())
            self.assertEqual(dialog.preview_viewport.view_bounds, preserved)
        dialog.preview_renderer.clear()
        dialog._rebuild_zone_annotation_layer()
        self.assertFalse(self.texts(dialog))
        self.assertEqual(dialog.review_workflow.support_design_state, state)
        dialog._refresh_result_views.assert_not_called()

    def test_cleanup_without_transform_or_renderer_is_safe_and_idempotent(self):
        dialog = annotation_dialog()
        dialog.preview_transform = None
        old = dialog.preview_renderer.create_text("zone_annotations", 0, 0, text="old")
        dialog._rebuild_zone_annotation_layer()
        self.assertNotIn(old, dialog.canvas.items)
        dialog.preview_renderer = None
        dialog._rebuild_zone_annotation_layer()
        self.assertEqual(dialog._zone_annotation_layouts, ())


class DormantCanvasAnnotationTests(unittest.TestCase):
    def test_fit_is_explicit_and_starts_from_fresh_geometry_bounds(self):
        dialog = annotation_dialog()
        blocks = dialog._zone_annotation_world_blocks()
        base = (0, 20000, 0, 25000)
        views = []
        for _ in range(2):
            dialog.preview_viewport.fit(base)
            fit_canvas_annotation_viewport(dialog.canvas, dialog.preview_viewport, blocks, ())
            views.append(dialog.preview_viewport.view_bounds)
        self.assertEqual(views[0], views[1])


if __name__ == "__main__":
    unittest.main()
