from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.infrastructure.cad_builder import (
    CadRepairRequestStore, TempEventWatcher,
)
from dxf_import.dialog import DXFImportDialog
from dxf_import.models import (
    ExcludedSource,
    GeometryTolerances,
    ReviewItem,
    SelectionState,
)
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_dxf_waler_source_repair import result, split_state, waler
from tests.test_dxf_source_engineering_line_repair import (
    brace as common_brace,
    result as common_result,
    strut as common_strut,
)


class WalerSourceRepairUiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        directory = Path(self.temporary.name)
        self.event_path = directory / "event.json"
        initial = result(source_member_catalogue=(("waler", waler("T")),))
        importer = SimpleNamespace(source_fingerprint="FACE",
                                   tolerances=GeometryTolerances(),
                                   layer_names=("WALER",))
        workflow = DXFReviewWorkflow(importer, "drawing.dxf", initial_world_result=initial)
        item = next(item for item in workflow.review_items if item.status == "unresolved")
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_workflow = workflow
        dialog._review_snapshot = workflow.snapshot
        dialog.review_item_by_key = {item.key: item}
        dialog.selected_review_item_key = item.key
        dialog.selection_state = SelectionState()
        dialog.cad_event_watcher = TempEventWatcher(self.event_path)
        dialog.cad_repair_request_store = CadRepairRequestStore(directory / "request.json")
        dialog.cad_temp_status_var = Mock()
        dialog.window = Mock()
        dialog._refresh_result_views = Mock()
        dialog._show_workflow_confirmation_invalidations = Mock()
        dialog._sync_review_workflow_state = lambda: setattr(
            dialog, "_review_snapshot", workflow.snapshot)
        self.dialog = dialog

    def tearDown(self):
        self.temporary.cleanup()

    def common_dialog(self, role, current=None, *, member_id=None, status="unresolved"):
        current = current or common_result()
        current = replace(
            current,
            layer_names=(role.upper(),),
            selected_layers={role: (role.upper(),)},
        )
        importer = SimpleNamespace(
            source_fingerprint="FACE",
            tolerances=GeometryTolerances(),
            layer_names=(role.upper(),),
        )
        workflow = DXFReviewWorkflow(
            importer, "drawing.dxf", initial_world_result=current,
        )
        if workflow.world_result is None:
            workflow.world_result = current
            workflow._rebuild_derived_state()
        item = ReviewItem(
            key=f"source:{role}:A",
            display_id=member_id or f"待修-{role}",
            role=role,
            status=status,
            member_id=member_id,
            source_handles=("A",),
            source_layers=(role.upper(),),
            source_entity_types=("INSERT",),
            selection_source="auto" if member_id else "",
            problems=(),
            highest_severity="error" if status == "unresolved" else "success",
        )
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_workflow = workflow
        dialog._review_snapshot = workflow.snapshot
        dialog.review_item_by_key = {item.key: item}
        dialog.selected_review_item_key = item.key
        dialog.selection_state = SelectionState()
        dialog.cad_event_watcher = TempEventWatcher(self.event_path)
        dialog.cad_repair_request_store = self.dialog.cad_repair_request_store
        dialog.cad_repair_request_store.clear()
        dialog.cad_temp_status_var = Mock()
        dialog.window = Mock()
        dialog._refresh_result_views = Mock()
        dialog._show_workflow_confirmation_invalidations = Mock()
        dialog._sync_review_workflow_state = lambda: setattr(
            dialog, "_review_snapshot", workflow.snapshot,
        )
        return dialog

    @staticmethod
    def write_event(path, request, role, *, event_id="EVENT-COMMON", y=100):
        path.write_text(json.dumps({
            **request.to_dict(),
            "event_id": event_id,
            "type": role,
            "operation": "add",
            "coordinate_space": "WCS",
            "data": {"StartX": 0, "StartY": y, "EndX": 1000, "EndY": y},
        }), encoding="utf-8")

    def test_same_entry_starts_bound_request_without_creating_member(self):
        self.dialog._read_cad_engineering_line()

        request = self.dialog.cad_repair_request_store.read()
        self.assertIsNotNone(request)
        self.assertEqual(request.expected_type, "waler")
        self.assertEqual(self.dialog.review_workflow.world_result.walers, ())
        self.assertIn("ADDWALER", self.dialog.cad_temp_status_var.set.call_args.args[0])

    def test_matching_event_requires_explicit_confirmation_then_commits(self):
        self.dialog._read_cad_engineering_line()
        request = self.dialog.active_source_cad_request
        self.event_path.write_text(json.dumps({
            **request.to_dict(),
            "event_id": "EVENT-1",
            "type": "waler",
            "operation": "add",
            "coordinate_space": "WCS",
            "data": {"StartX": 0, "StartY": 100, "EndX": 1000, "EndY": 100},
        }), encoding="utf-8")

        with patch("tkinter.messagebox.askyesno", return_value=True):
            self.dialog._read_cad_engineering_line()

        members = self.dialog.review_workflow.world_result.walers
        self.assertEqual(len(members), 1)
        self.assertEqual(members[0].engineering_line_authority, "manual_repair")
        self.assertFalse(self.event_path.exists())
        self.assertIsNone(self.dialog.cad_repair_request_store.read())
        self.assertIn("重新計算", self.dialog.cad_temp_status_var.set.call_args.args[0])

    def test_selection_change_invalidates_request_and_does_not_rebind(self):
        self.dialog._read_cad_engineering_line()
        request = self.dialog.active_source_cad_request
        self.dialog.selected_review_item_key = "missing"
        self.event_path.write_text(json.dumps({
            **request.to_dict(),
            "event_id": "EVENT-STALE",
            "type": "waler",
            "operation": "add",
            "coordinate_space": "WCS",
            "data": {"StartX": 0, "StartY": 100, "EndX": 1000, "EndY": 100},
        }), encoding="utf-8")

        self.dialog._read_cad_engineering_line()

        self.assertEqual(self.dialog.review_workflow.world_result.walers, ())
        self.assertTrue(self.event_path.exists())
        self.assertIsNone(self.dialog.active_source_cad_target)
        self.assertIsNone(self.dialog.cad_repair_request_store.read())

    def test_stale_or_duplicate_event_cannot_revive_an_old_generation(self):
        dialog = self.common_dialog("strut")
        with patch("tkinter.messagebox.showerror"):
            dialog._read_cad_engineering_line()
        stale = dialog.active_source_cad_request
        dialog._revoke_source_engineering_line_cad_request()
        dialog._read_cad_engineering_line()
        current = dialog.active_source_cad_request
        self.assertGreater(current.generation, stale.generation)
        self.write_event(self.event_path, stale, "strut", event_id="STALE")

        with patch("tkinter.messagebox.showerror"):
            dialog._read_cad_engineering_line()

        self.assertEqual(dialog.review_workflow.world_result.struts, ())
        self.assertFalse(self.event_path.exists())
        self.assertEqual(dialog.active_source_cad_request, current)

    def test_role_change_revokes_old_request_before_starting_new_target(self):
        dialog = self.common_dialog("brace")
        dialog._read_cad_engineering_line()
        old_request = dialog.cad_repair_request_store.read()

        item = dialog._selected_review_item()
        dialog.review_item_by_key[item.key] = replace(item, role="strut")
        dialog._read_cad_engineering_line()

        new_request = dialog.cad_repair_request_store.read()
        self.assertNotEqual(new_request, old_request)
        self.assertEqual(new_request.expected_type, "strut")
        self.assertGreater(new_request.generation, old_request.generation)

    def test_common_entry_creates_one_member_for_all_three_roles(self):
        for role, collection in (("waler", "walers"), ("strut", "struts"), ("brace", "braces")):
            with self.subTest(role=role):
                dialog = self.common_dialog(role)
                dialog._read_cad_engineering_line()
                request = dialog.active_source_cad_request
                self.assertEqual(request.expected_type, role)
                self.assertEqual(request.source_fingerprint, "FACE")
                self.assertEqual(request.base_revision, 0)
                self.write_event(self.event_path, request, role)

                with patch("tkinter.messagebox.askyesno", return_value=True):
                    dialog._read_cad_engineering_line()

                members = getattr(dialog.review_workflow.world_result, collection)
                self.assertEqual(len(members), 1)
                self.assertEqual(members[0].source_handles, ("A",))
                self.assertEqual(members[0].selection_source, "cad_manual")
                self.assertIn(
                    "ELEVATION_RELATION_REQUIRES_REVIEW",
                    {message.code for message in dialog.review_workflow.world_result.messages},
                )
                self.assertEqual(dialog.selection_state.selected_component_id, members[0].id)
                self.assertFalse(self.event_path.exists())
                self.assertIsNone(dialog.cad_repair_request_store.read())
                self.assertIsNone(dialog.active_source_cad_target)
                dialog._refresh_result_views.assert_called_once()
                dialog._show_workflow_confirmation_invalidations.assert_called_once()

    def test_common_entry_updates_exact_member_without_creating_another(self):
        cases = (
            ("waler", "walers", result(walers=(waler("W1"),)), "W1"),
            ("strut", "struts", common_result(struts=(common_strut("S1"),)), "S1"),
            ("brace", "braces", common_result(braces=(common_brace("B1"),)), "B1"),
        )
        for role, collection, current, member_id in cases:
            with self.subTest(role=role):
                dialog = self.common_dialog(
                    role, current, member_id=member_id, status="recognized",
                )
                dialog._read_cad_engineering_line()
                request = dialog.active_source_cad_request
                self.write_event(self.event_path, request, role, y=200)

                with patch("tkinter.messagebox.askyesno", return_value=True):
                    dialog._read_cad_engineering_line()

                members = getattr(dialog.review_workflow.world_result, collection)
                self.assertEqual(len(members), 1)
                self.assertEqual(members[0].id, member_id)
                self.assertEqual(members[0].world_start, (0.0, 200.0))

    def test_active_request_is_revoked_when_source_becomes_excluded(self):
        dialog = self.common_dialog("brace")
        dialog._read_cad_engineering_line()
        self.assertIsNotNone(dialog.active_source_cad_request)
        item = dialog._selected_review_item()
        dialog.review_item_by_key[item.key] = replace(item, status="excluded")
        dialog._review_snapshot = replace(
            dialog._review_snapshot,
            world_result=replace(
                dialog.world_result,
                excluded_sources=(ExcludedSource("brace", ("A",)),),
            ),
        )

        dialog._read_cad_engineering_line()

        self.assertIsNone(dialog.active_source_cad_target)
        self.assertIsNone(dialog.cad_repair_request_store.read())
        self.assertIn("先按復原", dialog.cad_temp_status_var.set.call_args.args[0])

    def test_corner_brace_never_enters_common_source_repair(self):
        dialog = self.common_dialog("brace")
        item = dialog._selected_review_item()
        dialog.review_item_by_key[item.key] = replace(item, role="corner_brace")

        target, reason = dialog._selected_source_engineering_line_target()

        self.assertIsNone(target)
        self.assertTrue(reason)

    def test_excluded_source_requires_restore_before_cad_repair(self):
        item = self.dialog._selected_review_item()
        self.dialog.review_item_by_key[item.key] = replace(item, status="excluded")
        excluded = replace(
            self.dialog.world_result,
            excluded_sources=(ExcludedSource("waler", ("A",)),),
        )
        self.dialog._review_snapshot = replace(
            self.dialog._review_snapshot, world_result=excluded,
        )

        target, reason = self.dialog._selected_waler_cad_target()

        self.assertIsNone(target)
        self.assertIn("先按復原", reason)

    def test_hidden_split_and_incomplete_baseline_show_specific_disable_reason(self):
        hidden = replace(self.dialog.world_result, waler_splits=split_state())
        self.dialog._review_snapshot = replace(
            self.dialog._review_snapshot, world_result=hidden,
        )
        target, reason = self.dialog._selected_waler_cad_target()
        self.assertIsNone(target)
        self.assertIn("split", reason.lower())

        incomplete = result(
            source_member_catalogue=(("waler", waler("T")),),
            elevation_context=None,
        )
        self.dialog._review_snapshot = replace(
            self.dialog._review_snapshot, world_result=incomplete,
        )
        target, reason = self.dialog._selected_waler_cad_target()
        self.assertIsNotNone(target)
        self.assertEqual(reason, "")


if __name__ == "__main__":
    unittest.main()
