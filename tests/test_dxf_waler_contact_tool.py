"""Presentation contract for the dedicated Waler contact adjustment tool."""

from dataclasses import replace
import copy
import inspect
from types import SimpleNamespace
import unittest

from dxf_import.dialog import DXFImportDialog
from dxf_import.models import DXFImportError, ReviewItem, WalerContactReviewState
from tests.test_dxf_review_layout import _Variable, _result, _waler


def _review(member_id: str = "W1") -> WalerContactReviewState:
    return WalerContactReviewState(
        waler_id=member_id,
        baseline_contact_start=(0.0, 0.0),
        baseline_contact_end=(1000.0, 0.0),
        support_normal_world=(0.0, 1.0),
        original_backfill_mm=100.0,
        adopted_backfill_mm=100.0,
        original_waler_width_mm=350.0,
        adopted_waler_width_mm=400.0,
    )


def _item(*, role: str = "waler", status: str = "recognized") -> ReviewItem:
    return ReviewItem(
        key="member:waler:W1",
        display_id="W1",
        role=role,
        status=status,
        member_id="W1" if status == "recognized" else None,
        source_handles=("A1",),
        source_layers=("WALER",),
        source_entity_types=("LINE",),
        selection_source="auto",
        problems=(),
        highest_severity="success",
    )


class WalerContactToolTests(unittest.TestCase):
    def test_editor_is_only_built_by_the_modification_tool(self):
        engineering_source = inspect.getsource(DXFImportDialog._build_engineering_review)
        tool_source = inspect.getsource(DXFImportDialog._build_phase3_modification_tools)
        open_source = inspect.getsource(DXFImportDialog._open_waler_contact_adjustment)

        self.assertNotIn("_build_phase3_waler_contact_editor", engineering_source)
        self.assertIn('text="圍令接觸位置調整"', tool_source)
        self.assertIn("_build_phase3_waler_contact_editor", open_source)
        for action in (
            DXFImportDialog._preview_waler_contact_adjustment,
            DXFImportDialog._apply_waler_contact_adjustment,
        ):
            source = inspect.getsource(action)
            self.assertIn("_current_waler_contact_target", source)
            self.assertNotIn("_selected_member", source)

    def test_only_formal_waler_with_contact_review_is_eligible(self):
        member = replace(_waler(), source_handles=("A1",))
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog._selected_review_item = lambda: _item()
        dialog.review_workflow = SimpleNamespace(
            world_result=SimpleNamespace(
                walers=(member,),
                waler_contact_reviews=(_review(),),
            )
        )
        self.assertEqual(dialog._selected_waler_contact_adjustment_target(), ("W1", ""))

        dialog.review_workflow.world_result = SimpleNamespace(
            walers=(replace(member, contact_face_state="provisional"),),
            waler_contact_reviews=(_review(),),
        )
        self.assertIn("正式接觸面", dialog._selected_waler_contact_adjustment_target()[1])

        dialog.review_workflow.world_result = SimpleNamespace(
            walers=(member,),
            waler_contact_reviews=(),
        )
        self.assertIn("接觸位置檢核資料", dialog._selected_waler_contact_adjustment_target()[1])

        dialog._selected_review_item = lambda: _item(role="strut")
        self.assertEqual(dialog._selected_waler_contact_adjustment_target()[0], "")

    def test_fixed_target_does_not_follow_main_selection_and_rejects_replacement(self):
        member = replace(_waler(), source_handles=("A1",))
        review = _review()
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_workflow = SimpleNamespace(
            world_result=SimpleNamespace(walers=(member,), waler_contact_reviews=(review,))
        )
        dialog._waler_contact_target_id = "W1"
        dialog._waler_contact_target_signature = dialog._waler_contact_signature(member, review)
        dialog.selection_state = SimpleNamespace(selected_component_id="W2")

        self.assertEqual(dialog._current_waler_contact_target(), (member, review))

        replacement = replace(member, source_handles=("REPLACED",))
        dialog.review_workflow.world_result = SimpleNamespace(
            walers=(replacement,), waler_contact_reviews=(review,)
        )
        with self.assertRaisesRegex(DXFImportError, "變更"):
            dialog._current_waler_contact_target()

    def test_loading_saved_values_and_closing_tool_do_not_mutate_review_state(self):
        member = replace(_waler(), source_handles=("A1",))
        review = _review()
        world = SimpleNamespace(walers=(member,), waler_contact_reviews=(review,))
        before = copy.deepcopy(world)
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_workflow = SimpleNamespace(world_result=world)
        dialog.waler_contact_title_var = _Variable()
        dialog.waler_contact_status_var = _Variable()
        dialog.waler_contact_value_vars = {
            key: _Variable()
            for key in (
                "original_backfill_mm",
                "adopted_backfill_mm",
                "original_waler_width_mm",
                "adopted_waler_width_mm",
            )
        }
        refreshed = []
        dialog._refresh_waler_contact_width_warnings = lambda value=None: refreshed.append(value)

        dialog._load_waler_contact_values(member, review)
        self.assertEqual(dialog.waler_contact_value_vars["adopted_waler_width_mm"].get(), "400")
        self.assertEqual(refreshed, [member])

        class Window:
            destroyed = False

            def destroy(self):
                self.destroyed = True

        window = Window()
        dialog.waler_contact_window = window
        dialog.waler_contact_preview_window = None
        dialog._waler_contact_target_id = "W1"
        dialog._waler_contact_target_signature = dialog._waler_contact_signature(member, review)
        dialog.waler_adjustment_preview_plan = SimpleNamespace(waler_id="W1")
        dialog._waler_adjustment_overlay_items = []
        dialog.canvas = None
        dialog._close_waler_contact_adjustment()

        self.assertTrue(window.destroyed)
        self.assertEqual(dialog._waler_contact_target_id, "")
        self.assertEqual(world, before)

    def test_two_warnings_share_drawing_width_as_the_baseline(self):
        member = replace(
            _waler(),
            source_width=350.0,
            source_width_state="unique",
        )
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.waler_contact_adopted_warning_var = _Variable()
        dialog.waler_contact_design_warning_var = _Variable()
        dialog.waler_contact_value_vars = {
            "adopted_waler_width_mm": _Variable("400.0")
        }
        dialog._current_waler_contact_target = lambda: (member, _review())
        dialog._support_design_for_member = lambda _member: SimpleNamespace(
            material_spec="H400x408"
        )

        before = copy.deepcopy((member, dialog.waler_contact_value_vars["adopted_waler_width_mm"].get()))
        dialog._refresh_waler_contact_width_warnings()

        self.assertIn("差異 50", dialog.waler_contact_adopted_warning_var.get())
        self.assertIn("差異 58", dialog.waler_contact_design_warning_var.get())
        self.assertNotIn("差異 8", dialog.waler_contact_design_warning_var.get())
        self.assertEqual(
            before,
            (member, dialog.waler_contact_value_vars["adopted_waler_width_mm"].get()),
        )

    def test_warning_boundary_and_unreliable_source(self):
        member = replace(_waler(), source_width=350.0, source_width_state="unique")
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.waler_contact_adopted_warning_var = _Variable()
        dialog.waler_contact_design_warning_var = _Variable()
        adopted = _Variable("351.0")
        dialog.waler_contact_value_vars = {"adopted_waler_width_mm": adopted}
        dialog._current_waler_contact_target = lambda: (member, _review())
        dialog._support_design_for_member = lambda _member: SimpleNamespace(
            material_spec="H400x351"
        )

        dialog._refresh_waler_contact_width_warnings()
        self.assertEqual(dialog.waler_contact_adopted_warning_var.get(), "")
        self.assertEqual(dialog.waler_contact_design_warning_var.get(), "")

        adopted.set("351.1")
        dialog._refresh_waler_contact_width_warnings()
        self.assertIn("差異 1.1", dialog.waler_contact_adopted_warning_var.get())

        unknown = replace(member, source_width_state="ambiguous")
        dialog._current_waler_contact_target = lambda: (unknown, _review())
        dialog._refresh_waler_contact_width_warnings()
        self.assertEqual(
            dialog.waler_contact_adopted_warning_var.get(),
            "圖面 vs. 採用：無法比較",
        )
        self.assertEqual(
            dialog.waler_contact_design_warning_var.get(),
            "圖面 vs. 設計型式：無法比較",
        )

    def test_engineering_rows_use_only_reliable_waler_source_width(self):
        member = replace(_waler(), source_width=350.0, source_width_state="unique")
        result = _result(walers=(member,))
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.result = result
        dialog.review_workflow = SimpleNamespace(
            world_result=result,
            elevation=lambda _role, _member_id: SimpleNamespace(value_mm=0),
        )
        dialog._support_design_for_member = lambda _member: SimpleNamespace(
            role="waler",
            zone_name="A區",
            form_id="W01",
            material_spec="H400x408",
        )

        rows = dict(dialog._engineering_data_rows(member))
        self.assertEqual(rows["圖面寬度（mm）"], "350.000")
        self.assertEqual(rows["設計寬度（mm）"], "408.000")
        self.assertIn("差異 58", rows["寬度比較"])
        self.assertEqual(result, dialog.result)

        ambiguous = replace(member, source_width_state="ambiguous")
        result = _result(walers=(ambiguous,))
        dialog.result = result
        dialog.review_workflow.world_result = result
        rows = dict(dialog._engineering_data_rows(ambiguous))
        self.assertEqual(rows["圖面寬度（mm）"], "—")
        self.assertEqual(rows["寬度比較"], "無法比較")


if __name__ == "__main__":
    unittest.main()
