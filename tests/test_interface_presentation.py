import copy
from bracing_optimizer.application.plan_editing import SupportPlanEditing, WalerPlanEditing, WalerPlanEditResult
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from tests.elevation_fixtures import same_plane_project
import inspect
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from main import SupportInputApp, SupportSolverDialog, WalerSolverDialog
from bracing_optimizer.application.optimize_waler import OptimizeWaler, OptimizeWalerRequest
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_operation_registry import (
    SnapshotState,
    SolverKind,
    SolverOperationRegistry,
)
from bracing_optimizer.application.solver_input_builder import WalerProblemInput
from bracing_optimizer.algorithms.solver_search import (
    DEFAULT_SEARCH_POLICY,
    SolverDiagnostics,
)
from bracing_optimizer.presentation.result_formatters import (
    format_waler_score_breakdown,
)


class InterfacePresentationTests(unittest.TestCase):
    def test_waler_tail_details_show_adjustment_between_steel_and_gap(self):
        text = format_waler_score_breakdown({
            "segments": [8000, 8000],
            "steel_length": 16000,
            "tail_adjustment": 300,
            "gap": 150,
            "required_length": 16450,
            "score": None,
        })

        lines = text.splitlines()
        self.assertLess(lines.index("標準鋼材總長：16000 mm"), lines.index("尾端調整塊：300 mm"))
        self.assertLess(lines.index("尾端調整塊：300 mm"), lines.index("現場處理餘量：150 mm（允許 0～150 mm）"))

    def test_waler_preview_draws_adjustment_then_gap_at_member_tail(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.walers = [{
            "WalerID": "W1",
            "StartX": 0,
            "StartY": 0,
            "EndX": 16450,
            "EndY": 0,
        }]
        app.ax = Mock()
        app._draw_segment_length_label = Mock()
        surface = SimpleNamespace(ax=app.ax, disposed=False)

        app._draw_single_waler_solution_overlay({
            "waler_id": "W1",
            "selected_plan": {
                "segments": [8000, 8000],
                "joints": [8000],
                "tail_adjustment": 300,
                "gap": 150,
            },
        }, surface=surface)

        label_lengths = [
            call.args[4]
            for call in app._draw_segment_length_label.call_args_list
        ]
        self.assertEqual(label_lengths, [8000, 8000, 300, 150])
        shim_plot = app.ax.plot.call_args_list[2]
        gap_plot = app.ax.plot.call_args_list[3]
        self.assertEqual(shim_plot.args[:2], ([16000.0, 16300.0], [0.0, 0.0]))
        self.assertEqual(gap_plot.args[:2], ([16300.0, 16450.0], [0.0, 0.0]))

    @staticmethod
    def make_global_waler_preflight_app(*, manually_modified):
        app = SupportInputApp.__new__(SupportInputApp)
        app.root = object()
        # These checks exercise legacy full-project preflight. Supply the
        # actual legacy settings contract now that the entry dispatches modes.
        app.project_data = same_plane_project()
        app._check_calculation_basics = Mock(return_value=True)
        app.show_result = Mock()
        app._check_calculation_preparation = Mock(return_value=True)
        app._complete_engineering_edits_before_solver = Mock(return_value=True)
        app.validate_data = Mock(return_value=True)
        app._show_waler_solver_busy = Mock()
        app._ensure_waler_solver_guard = Mock(
            return_value=SimpleNamespace(is_busy=False)
        )
        builder = Mock()
        builder.build_all.return_value = {
            "W1": SimpleNamespace(
                waler_id="W1",
                shared_layout_group="",
                material_spec="",
                purchasable_lengths=(),
            )
        }
        app._ensure_solver_input_builders = Mock(
            return_value=(Mock(), builder)
        )
        app._has_modified_waler_results = Mock(
            return_value=manually_modified
        )
        app._apply_waler_global_result = Mock()
        app.make_waler_global_optimizer = Mock(return_value=object())
        return app

    @staticmethod
    def make_single_waler_preflight_app(waler_inputs):
        for item in waler_inputs.values():
            if isinstance(item, SimpleNamespace):
                item.shared_layout_group = ""
        app = SupportInputApp.__new__(SupportInputApp)
        app.root = object()
        app.project_data = object()
        app._check_calculation_basics = Mock(return_value=True)
        app.show_result = Mock()
        app._check_calculation_preparation = Mock(return_value=True)
        app._complete_engineering_edits_before_solver = Mock(return_value=True)
        app.validate_data = Mock(return_value=True)
        app.show_result = Mock()
        app._show_waler_solver_busy = Mock()
        app._ensure_waler_solver_guard = Mock(
            return_value=SimpleNamespace(is_busy=False)
        )
        builder = Mock()
        builder.build_all.return_value = waler_inputs
        app._ensure_solver_input_builders = Mock(
            return_value=(Mock(), builder)
        )
        app._has_modified_waler_results = Mock(return_value=False)
        app.solver_memory = {}
        app._store_waler_result = Mock()
        app.make_waler_optimizer = Mock(return_value=object())
        return app

    def test_solver_dialogs_hide_algorithm_tuning_fields(self):
        support_source = inspect.getsource(SupportSolverDialog.__init__)
        waler_source = inspect.getsource(WalerSolverDialog.__init__)

        self.assertNotIn("max_steel_combination_count_var", support_source)
        self.assertNotIn("target_valid_candidate_count_var", support_source)
        self.assertNotIn("generations_var", waler_source)
        self.assertNotIn("population_size_var", waler_source)
        self.assertNotIn("顯示進階設定", support_source + waler_source)
        self.assertIn("搜尋策略：系統自動調整", support_source)
        self.assertIn("搜尋策略：系統自動調整", waler_source)

    def test_material_ratio_fields_remain_in_both_solver_dialogs(self):
        support_source = inspect.getsource(SupportSolverDialog.__init__)
        waler_source = inspect.getsource(WalerSolverDialog.__init__)
        for source in (support_source, waler_source):
            self.assertIn("short_ratio_var", source)
            self.assertIn("mid_ratio_var", source)
            self.assertIn("long_ratio_var", source)

    def test_solver_dialogs_use_shared_material_ratio_targets(self):
        support_source = inspect.getsource(SupportSolverDialog._run_solver)
        waler_source = inspect.getsource(WalerSolverDialog._run_solver)
        for source in (support_source, waler_source):
            self.assertIn("MaterialRatioTargets.normalized", source)
        self.assertNotIn("support.normalize_material_ratio_targets", support_source)

    def test_waler_dialog_tail_preview_uses_shared_resolver_and_150_gap(self):
        source = inspect.getsource(WalerSolverDialog.__init__)

        self.assertIn("wales.resolve_waler_tail", source)
        self.assertIn("wales.WALER_MAX_GAP", source)
        self.assertNotIn("允許 0～200 mm", source)

    def test_solver_workers_use_ui_queue_instead_of_tk_after(self):
        support_worker = inspect.getsource(SupportSolverDialog._solver_thread)
        waler_worker = inspect.getsource(WalerSolverDialog._solver_thread)
        self.assertNotIn("dialog.after", support_worker)
        self.assertNotIn("dialog.after", waler_worker)
        self.assertIn("_post_ui", support_worker)
        self.assertIn("_post_ui", waler_worker)

    def test_waler_editor_stages_draft_and_commits_only_on_confirmation(self):
        results_source = inspect.getsource(SupportInputApp._create_results_tab)
        editor_source = inspect.getsource(SupportInputApp._open_waler_plan_editor)

        self.assertNotIn("建立自訂方案", results_source)
        self.assertNotIn("刪除方案", results_source)
        for label in ("新增鋼材", "刪除鋼材", "上移", "下移"):
            self.assertIn(label, editor_source)
        self.assertIn('columns = ("segment_index", "length")', editor_source)
        self.assertNotIn('columns = ("segment_index", "kind", "length")', editor_source)
        self.assertIn("if parsed <= 0:", editor_source)
        self.assertIn("if parsed not in allowed_steel_lengths:", editor_source)
        self.assertIn("editing_service.stage_edit", editor_source)
        self.assertIn("editing_service.semantic_baseline", editor_source)
        self.assertIn("_stage_waler_plan_confirmation", editor_source)
        self.assertIn("_adopt_waler_plan_edit", editor_source)
        self.assertIn('text="確認"', editor_source)
        self.assertIn('text="取消"', editor_source)
        self.assertNotIn("_apply_waler_plan_segments", editor_source)

    def test_excel_export_action_belongs_to_result_export_tab(self):
        results_source = inspect.getsource(SupportInputApp._create_results_tab)

        self.assertIn(
            'excel_export_frame = ttk.LabelFrame(\n'
            '            export_tab,\n'
            '            text="Excel 配置材料明細",',
            results_source,
        )
        self.assertIn(
            'self.export_results_excel_button = ttk.Button(\n'
            '            excel_export_frame,',
            results_source,
        )
        self.assertNotIn("result_action_frame", results_source)
        self.assertNotIn("將「配置結果」", results_source)
        self.assertIn("將「構件總覽」中目前選用", results_source)

    def test_double_clicking_a_waler_result_opens_the_plan_editor(self):
        class Tree:
            selected = None

            @staticmethod
            def identify_region(_x, _y):
                return "tree"

            @staticmethod
            def identify_row(_y):
                return "W1-方案1"

            @classmethod
            def selection_set(cls, item_id):
                cls.selected = item_id

        app = SupportInputApp.__new__(SupportInputApp)
        app.results_tree = Tree()
        app.result_items = {
            "W1-方案1": {
                "type": "waler",
                "result": {"waler_id": "W1", "option_index": 1},
            }
        }
        app._open_waler_plan_editor = Mock()

        handled = app._on_results_tree_double_click(SimpleNamespace(x=1, y=1))

        self.assertEqual(handled, "break")
        self.assertEqual(Tree.selected, "W1-方案1")
        app._open_waler_plan_editor.assert_called_once_with("W1-方案1")

    def test_modified_waler_results_are_detected_before_solver_replacement(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.result_items = {
            "W1-方案1": {
                "type": "waler",
                "result": {"waler_id": "W1", "manual_modified": True},
            },
            "W2-方案1": {
                "type": "waler",
                "result": {"waler_id": "W2"},
            },
        }

        self.assertTrue(app._has_modified_waler_results("W1"))
        self.assertFalse(app._has_modified_waler_results("W2"))

    def test_global_waler_declined_overwrite_stops_before_dialog_and_solver(self):
        app = self.make_global_waler_preflight_app(manually_modified=True)

        with patch("main.messagebox.askyesno", return_value=False) as confirm:
            with patch("main.WalerGlobalSolverDialog") as dialog_class:
                app._open_waler_global_solver()

        confirm.assert_not_called()
        dialog_class.assert_called_once()
        app.make_waler_global_optimizer.assert_called_once()
        app._apply_waler_global_result.assert_not_called()

    def test_global_waler_accepted_overwrite_opens_solver_dialog(self):
        app = self.make_global_waler_preflight_app(manually_modified=True)

        with patch("main.messagebox.askyesno", return_value=True) as confirm:
            with patch("main.WalerGlobalSolverDialog") as dialog_class:
                app._open_waler_global_solver()

        confirm.assert_not_called()
        dialog_class.assert_called_once()
        dialog_class.return_value.open.assert_called_once_with()

    def test_global_waler_without_manual_edits_skips_overwrite_prompt(self):
        app = self.make_global_waler_preflight_app(manually_modified=False)

        with patch("main.messagebox.askyesno") as confirm:
            with patch("main.WalerGlobalSolverDialog") as dialog_class:
                app._open_waler_global_solver()

        confirm.assert_not_called()
        dialog_class.assert_called_once()
        dialog_class.return_value.open.assert_called_once_with()

    def test_single_waler_selection_excludes_rc_input(self):
        inputs = {
            "W-RC": SimpleNamespace(
                waler_id="W-RC",
                material_spec=" rc ",
                purchasable_lengths=(),
            ),
            "W1": SimpleNamespace(
                waler_id="W1",
                material_spec="H400x400",
                purchasable_lengths=(5_000,),
            ),
        }
        app = self.make_single_waler_preflight_app(inputs)

        with patch("main.WalerSelectionDialog") as selection_class:
            selection_class.return_value.open.return_value = None
            with patch("main.WalerSolverDialog") as solver_class:
                app._open_waler_solver()

        self.assertEqual(selection_class.call_args.args[1], ["W1"])
        solver_class.assert_not_called()

    def test_single_waler_snapshot_is_registered_during_selection_and_reused(self):
        inputs = {
            "W1": SimpleNamespace(
                waler_id="W1",
                material_spec="H400x400",
                purchasable_lengths=(5_000,),
            )
        }
        app = self.make_single_waler_preflight_app(inputs)
        registry = SolverOperationRegistry()
        handles = []
        real_register = registry.register_snapshot

        def register(kind):
            handle = real_register(kind)
            handles.append(handle)
            return handle

        registry.register_snapshot = Mock(side_effect=register)
        app._ensure_solver_operation_registry = Mock(return_value=registry)

        def select():
            self.assertFalse(handles)
            return "W1"

        with patch("main.WalerSelectionDialog") as selection_class:
            selection_class.return_value.open.side_effect = select
            with patch("main.WalerSolverDialog") as solver_class:
                app._open_waler_solver()

        registry.register_snapshot.assert_called_once_with(SolverKind.SINGLE_WALER)
        self.assertIs(
            solver_class.call_args.kwargs["snapshot_handle"],
            handles[0],
        )
        self.assertIs(
            solver_class.call_args.kwargs["operation_registry"],
            registry,
        )
        self.assertIsNone(registry.status(handles[0]))

    def test_single_waler_selection_cancel_closes_registered_snapshot(self):
        inputs = {
            "W1": SimpleNamespace(
                waler_id="W1",
                material_spec="",
                purchasable_lengths=(),
            )
        }
        app = self.make_single_waler_preflight_app(inputs)
        registry = SolverOperationRegistry()
        app._ensure_solver_operation_registry = Mock(return_value=registry)
        handles = []
        real_register = registry.register_snapshot
        registry.register_snapshot = Mock(
            side_effect=lambda kind: (
                handles.append(real_register(kind)) or handles[-1]
            )
        )

        with patch("main.WalerSelectionDialog") as selection_class:
            selection_class.return_value.open.return_value = None
            app._open_waler_solver()

        self.assertFalse(handles)
        registry.register_snapshot.assert_not_called()

    def test_global_waler_passes_one_registered_snapshot_to_dialog(self):
        app = self.make_global_waler_preflight_app(manually_modified=False)
        registry = SolverOperationRegistry()
        app._ensure_solver_operation_registry = Mock(return_value=registry)

        with patch("main.WalerGlobalSolverDialog") as dialog_class:
            app._open_waler_global_solver()

        handle = dialog_class.call_args.kwargs["snapshot_handle"]
        self.assertIs(dialog_class.call_args.kwargs["operation_registry"], registry)
        self.assertIsNone(registry.status(handle))

    def test_support_passes_one_registered_snapshot_to_dialog(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.root = object()
        app.project_data = same_plane_project(
            struts=[{"StrutID": "S1", "Zoning": "Z1"}]
        )
        app.validate_data = Mock(return_value=True)
        app.show_result = Mock()
        support_input = SimpleNamespace(
            zoning="Z1",
            configs=(
                SimpleNamespace(
                    support_id="S1",
                    material_spec="",
                    steel_lengths=(5_000,),
                ),
            ),
        )
        builder = Mock()
        builder.build_zone.return_value = support_input
        app._ensure_solver_input_builders = Mock(
            return_value=(builder, Mock())
        )
        app._check_calculation_basics = Mock(return_value=True)
        app._check_calculation_preparation = Mock(return_value=True)
        app._complete_engineering_edits_before_solver = Mock(return_value=True)
        app.support_candidate_cache = {}
        app.make_support_optimizer = Mock(return_value=object())
        app._store_support_solution = Mock()
        registry = SolverOperationRegistry()
        app._ensure_solver_operation_registry = Mock(return_value=registry)

        with patch("main.ZoningSelectionDialog") as selection_class:
            selection_class.return_value.open.return_value = "Z1"
            with patch("main.SupportSolverDialog") as dialog_class:
                app._open_support_solver()

        handle = dialog_class.call_args.kwargs["snapshot_handle"]
        self.assertIs(dialog_class.call_args.kwargs["operation_registry"], registry)
        self.assertIsNone(registry.status(handle))

    def test_single_waler_all_rc_returns_without_dialog_or_state_change(self):
        inputs = {
            "W-RC": SimpleNamespace(
                waler_id="W-RC",
                material_spec="RC",
                purchasable_lengths=(),
            )
        }
        app = self.make_single_waler_preflight_app(inputs)
        sentinel_results = {"old": object()}
        app._project_results = ProjectResultModel(result_items=sentinel_results.copy())

        with patch("main.WalerSelectionDialog") as selection_class:
            with patch("main.WalerSolverDialog") as solver_class:
                app._open_waler_solver()

        selection_class.assert_not_called()
        solver_class.assert_not_called()
        app.make_waler_optimizer.assert_not_called()
        self.assertEqual(app.result_items, sentinel_results)
        app.show_result.assert_called_once()

    def test_global_waler_filters_rc_before_inventory_and_overwrite_checks(self):
        app = self.make_global_waler_preflight_app(manually_modified=True)
        builder = app._ensure_solver_input_builders.return_value[1]
        builder.build_all.return_value = {
            "W-RC": SimpleNamespace(
                waler_id="W-RC",
                shared_layout_group="",
                material_spec="RC",
                purchasable_lengths=(),
            ),
            "W1": SimpleNamespace(
                waler_id="W1",
                shared_layout_group="",
                material_spec="H400x400",
                purchasable_lengths=(5_000,),
            ),
        }

        with patch("main.messagebox.askyesno", return_value=True):
            with patch("main.WalerGlobalSolverDialog") as dialog_class:
                app._open_waler_global_solver()

        self.assertEqual(
            [item.waler_id for item in dialog_class.call_args.args[1]],
            ["W1"],
        )
        app._has_modified_waler_results.assert_not_called()
        dialog_class.return_value.open.assert_called_once_with()

    def test_global_waler_all_rc_returns_without_dialog_or_state_change(self):
        app = self.make_global_waler_preflight_app(manually_modified=True)
        app.show_result = Mock()
        app._project_results = ProjectResultModel(result_items={"old": {}})
        builder = app._ensure_solver_input_builders.return_value[1]
        builder.build_all.return_value = {
            "W-RC": SimpleNamespace(
                waler_id="W-RC",
                material_spec="RC",
                purchasable_lengths=(),
            )
        }

        with patch("main.messagebox.askyesno") as confirm:
            with patch("main.WalerGlobalSolverDialog") as dialog_class:
                app._open_waler_global_solver()

        confirm.assert_not_called()
        dialog_class.assert_not_called()
        app.make_waler_global_optimizer.assert_not_called()
        app._apply_waler_global_result.assert_not_called()
        self.assertEqual(app.result_items, {"old": {}})
        app.show_result.assert_called_once()

    def test_applying_waler_segments_updates_the_selected_option_in_place(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.project_data = same_plane_project(
            walers=[{
                "WalerID": "W1",
                "StartX": 0,
                "StartY": 0,
                "EndX": 12000,
                "EndY": 0,
                "material_spec": "H400",
            }],
            inventory=[
                {
                    "ItemCode": "W-4000",
                    "Spec": "H400",
                    "Usage": "圍令",
                    "Length": 4000,
                    "Qty": 1,
                },
                {
                    "ItemCode": "W-8000",
                    "Spec": "H400",
                    "Usage": "圍令",
                    "Length": 8000,
                    "Qty": 1,
                },
            ],
        )
        app.result_items = {
            "W1-方案2": {
                "type": "waler",
                "result": {
                    "waler_id": "W1",
                    "option_index": 2,
                    "material_spec": "H400",
                    "required_length": 12000,
                    "forbidden_points": [],
                    "selected_plan": {"segments": [8000, 4000]},
                },
            }
        }
        app._mark_results_updated = Mock()

        app._project_results.enable_history()
        key = next(iter(app._project_results.plan_records))
        before_time = app.last_calculated_time
        edited = app._apply_waler_plan_segments(key, [4000, 8000])

        result = app.result_items[key]["result"]
        self.assertEqual(set(app.result_items), {key})
        self.assertEqual(edited["segments"], [4000, 8000])
        self.assertTrue(edited["legality"]["valid"])
        self.assertTrue(result["manual_modified"])
        self.assertEqual(
            app._get_result_tree_info(
                key,
                app.result_items[key],
            )["child_label"],
            "方案2 [已修改] ✅ [整體判定失效]",
        )
        self.assertTrue(app.project_dirty)
        self.assertEqual(app.last_calculated_time, before_time)
        self.assertIn("manual_modified_at", app._project_results.plan_records[key].calculation)

    def test_waler_adoption_is_no_op_or_one_formal_mutation(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.project_data = same_plane_project(walers=[{'WalerID':'W1','StartX':0,'StartY':0,'EndX':12000,'EndY':0}])
        original = {'waler_id':'W1', "selected_plan": {"segments": [8000, 4000]}}
        changed = {
            'waler_id':'W1',
            "manual_modified": True,
            "selected_plan": {
                "segments": [4000, 8000],
                "valid": False,
            },
        }
        item = {"type": "waler", "result": original}
        app._project_results = ProjectResultModel({"W1-方案1": item})
        app._project_results.enable_history()
        key = next(iter(app._project_results.plan_records))
        before_time = app.last_calculated_time
        app._mark_results_updated = Mock()
        app._refresh_results_tree = Mock()
        app.update_preview = Mock()
        app.results_tree = Mock()
        app.results_tree.exists.return_value = False

        adopted = app._adopt_waler_plan_edit(
            item,
            WalerPlanEditResult(False, changed, changed["selected_plan"]),
            key,
        )

        self.assertFalse(adopted)
        self.assertIs(item["result"], original)
        app._mark_results_updated.assert_not_called()
        app._refresh_results_tree.assert_not_called()

        adopted = app._adopt_waler_plan_edit(
            item,
            WalerPlanEditResult(True, changed, changed["selected_plan"]),
            key,
        )

        self.assertTrue(adopted)
        self.assertIs(item["result"], original)
        self.assertEqual(app._project_results.plan_records[key].pieces, (("steel", 4000), ("steel", 8000)))
        self.assertEqual(app._project_results.plan_records[key].origin, "manual")
        self.assertTrue(app.project_dirty)
        self.assertEqual(app.last_calculated_time, before_time)
        app._refresh_results_tree.assert_called_once_with(
            selected_id=key
        )
        app.update_preview.assert_called_once_with(preserve_view=True)

    def test_manual_edit_projection_failure_does_not_rollback_commit(self):
        from tests.test_engineering_input_change_impact import project
        from tests.test_engineering_result_changes import results
        from tests import test_project_state_transactions as fixtures
        for kind in ("support", "waler"):
            with self.subTest(result_type=kind):
                app = fixtures.ProjectStateTransactionFixture().build_app()
                app.project_data = project()
                app._project_results = results(app.project_data)
                app._project_results.enable_history()
                app._project_results.refresh_history_projection(app.project_data)
                record = next(record for record in app._project_results.plan_records.values()
                              if record.member == (kind, "S1" if kind == "support" else "W1"))
                key = record.batch_id if kind == "support" else record.plan_id
                item = app.result_items[key]
                before = copy.deepcopy(item)
                if kind == "support":
                    staged = SupportPlanEditing(app.project_data, SupportInputBuilder()).stage_edit(
                        item["result"], "S1", [("steel", 5000), ("shim", 300), ("jack", 600), ("steel", 4000)])
                else:
                    staged = WalerPlanEditing(app.project_data).stage_edit(item["result"], [4000, 4000])
                app._refresh_results_tree.side_effect = RuntimeError("refresh failed")
                app.results_tree = Mock()
                with self.assertRaisesRegex(RuntimeError, "refresh failed"):
                    if kind == "support":
                        app._adopt_support_plan_edit(item, staged, key, "S1")
                    else:
                        app._adopt_waler_plan_edit(item, staged, key)
                self.assertEqual(item, before)
                current = app._project_results.plan_records[record.plan_id]
                self.assertEqual(current.origin, "manual")
                self.assertNotEqual(current.pieces, record.pieces)
                self.assertTrue(app.projection_stale)
                self.assertEqual(app.projection_error, "refresh failed")
                self.assertTrue(app.project_dirty)
                self.assertEqual(app._project_results.current_validation["combination"]["state"], "pending")

    def test_waler_solver_memory_key_contains_policy_and_waler_id(self):
        request = OptimizeWalerRequest(
            input=WalerProblemInput(
                waler_id="W1",
                start_point=(0, 0),
                end_point=(20_000, 0),
                total_length=20_000,
                forbidden_points=(5_000,),
                material_spec="H400x400",
                purchasable_lengths=(8_000, 10_000),
                stock_items=(),
            ),
            material_ratio_targets=MaterialRatioTargets.normalized(20, 50, 30),
        )
        key = OptimizeWaler().build_cache_key(request)
        self.assertEqual(key[1:3], DEFAULT_SEARCH_POLICY.cache_token)
        self.assertEqual(key[3], "W1")

    def test_waler_dialog_does_not_orchestrate_search_algorithm(self):
        source = inspect.getsource(WalerSolverDialog)
        for term in (
            "wales.Config",
            "wales.evolve",
            "waler_search_stages",
            "assess_waler_stage",
            "merge_waler_results",
            "population_size",
            "generations",
        ):
            self.assertNotIn(term, source)

    def test_project_ui_does_not_orchestrate_persistence_components(self):
        save_source = inspect.getsource(SupportInputApp.save_project_case)
        load_source = inspect.getsource(SupportInputApp.load_project_case)
        relink_source = inspect.getsource(SupportInputApp._relink_dxf)
        review_relink_source = inspect.getsource(
            SupportInputApp._relink_paused_dxf_review
        )
        review_adoption_source = inspect.getsource(
            SupportInputApp._adopt_paused_review_relink
        )
        relink_presentation_source = (
            relink_source + review_relink_source + review_adoption_source
        )

        self.assertNotIn(
            "DxfAssetManager",
            save_source + load_source + relink_presentation_source,
        )
        self.assertNotIn("ProjectSerializer", load_source)
        self.assertNotIn("DxfCompatibilityChecker", relink_presentation_source)
        self.assertNotIn(".compare(", relink_presentation_source)
        self.assertNotIn(".merge_source_references(", relink_presentation_source)
        self.assertNotIn("source_file_fingerprint", relink_presentation_source)
        self.assertNotIn("review_state_matches_source", relink_presentation_source)
        self.assertNotIn(".sha256", relink_presentation_source)

    def test_project_ui_delegates_project_application_workflows(self):
        dxf_apply_source = inspect.getsource(
            SupportInputApp._complete_dxf_review
        )
        payload_build_source = inspect.getsource(
            SupportInputApp._build_project_payload
        )
        hydration_source = inspect.getsource(
            SupportInputApp._apply_project_payload
        )
        global_apply_source = inspect.getsource(
            SupportInputApp._apply_waler_global_result
        )

        self.assertNotIn(".to_project_rows(", dxf_apply_source)
        self.assertNotIn("ProjectDataModel(", dxf_apply_source)
        self.assertNotIn('"schema_version"', payload_build_source)
        self.assertNotIn('"best_solution"', hydration_source)
        self.assertNotIn("selected_id_set", global_apply_source)
        self.assertIn("stage_dxf_review_apply", dxf_apply_source)
        self.assertIn("build_project_payload", payload_build_source)
        self.assertIn("hydrate_project", hydration_source)
        self.assertIn("stage_waler_global_result", global_apply_source)

    def test_support_plan_editor_delegates_engineering_workflow(self):
        editor_source = inspect.getsource(
            SupportInputApp._open_support_plan_editor
        )
        adoption_source = inspect.getsource(
            SupportInputApp._adopt_support_plan_edit
        )
        breakdown_source = inspect.getsource(
            SupportInputApp._format_support_plan_breakdown
        )

        self.assertIn("editing_service.stage_edit", editor_source)
        self.assertIn("editing_service.semantic_baseline", editor_source)
        self.assertIn("_stage_support_plan_confirmation", editor_source)
        self.assertIn("self._adopt_support_plan_edit", editor_source)
        self.assertIn('text="確認"', editor_source)
        self.assertIn('text="取消"', editor_source)
        self.assertIn("if not staged.changed", adoption_source)
        self.assertNotIn('item["result"] =', adoption_source)
        self.assertIn('_commit_manual_result_outcome', adoption_source)
        self.assertNotIn('item["result"] =', editor_source)
        self.assertIn("SupportPlanEditing.analyze_plan", breakdown_source)
        for hidden_rule in (
            "evaluate_single_support",
            "configured_steel_lengths",
            "_normalize_pieces",
            "shared_layout_group",
            "support.JACK_LENGTH",
            "support.SHIM_LENGTHS",
            "support.TARGET_GAP",
        ):
            self.assertNotIn(
                hidden_rule,
                editor_source + adoption_source + breakdown_source,
            )

    def test_support_confirmation_restages_before_stale_check(self):
        app = SupportInputApp.__new__(SupportInputApp)
        current_solution = SimpleNamespace(plans=[], marker="saved")
        item = {"type": "support", "result": current_solution}
        app.result_items = {"Z1": item}
        staged = SimpleNamespace(changed=True)
        calls = []
        editing = Mock()
        editing.stage_edit.side_effect = lambda *args: (
            calls.append("stage") or staged
        )
        editing.semantic_baseline_matches.side_effect = lambda *args: (
            calls.append("stale") or True
        )
        app._support_plan_editing = Mock(return_value=editing)

        current_item, outcome = app._stage_support_plan_confirmation(
            "Z1",
            "S1",
            object(),
            [("steel", 5000)],
        )

        self.assertEqual(current_item, item)
        self.assertIsNot(current_item, item)
        self.assertIs(outcome, staged)
        self.assertEqual(calls, ["stage", "stale"])
        editing.stage_edit.assert_called_once_with(
            current_solution,
            "S1",
            [("steel", 5000)],
        )

    def test_support_confirmation_rejects_stale_result_without_adoption(self):
        app = SupportInputApp.__new__(SupportInputApp)
        current_solution = object()
        app.result_items = {
            "Z1": {"type": "support", "result": current_solution}
        }
        editing = Mock()
        editing.stage_edit.return_value = SimpleNamespace(changed=True)
        editing.semantic_baseline_matches.return_value = False
        app._support_plan_editing = Mock(return_value=editing)
        app._adopt_support_plan_edit = Mock()

        with self.assertRaisesRegex(ValueError, "重新開啟"):
            app._stage_support_plan_confirmation(
                "Z1",
                "S1",
                object(),
                [("steel", 5000)],
            )

        editing.stage_edit.assert_called_once()
        app._adopt_support_plan_edit.assert_not_called()

    def test_waler_confirmation_restages_before_stale_check(self):
        app = SupportInputApp.__new__(SupportInputApp)
        current_result = {"selected_plan": {"segments": [6000]}}
        item = {"type": "waler", "result": current_result}
        app.result_items = {"W1-方案1": item}
        staged = SimpleNamespace(changed=True)
        calls = []
        editing = Mock()
        editing.stage_edit.side_effect = lambda *args, **kwargs: (
            calls.append("stage") or staged
        )
        editing.semantic_baseline_matches.side_effect = lambda *args: (
            calls.append("stale") or True
        )
        app._ensure_project_data = Mock(return_value=object())

        with patch("main.WalerPlanEditing", return_value=editing):
            current_item, outcome = app._stage_waler_plan_confirmation(
                "W1-方案1",
                object(),
                [6000],
            )

        self.assertIs(current_item, item)
        self.assertIs(outcome, staged)
        self.assertEqual(calls, ["stage", "stale"])
        editing.stage_edit.assert_called_once_with(current_result, [6000], result_id="W1-方案1")

    def test_confirmation_stage_failure_never_checks_or_adopts_older_draft(self):
        cases = (
            ("support", "Z1", "_stage_support_plan_confirmation"),
            ("waler", "W1-方案1", "_stage_waler_plan_confirmation"),
        )
        for result_type, result_id, helper_name in cases:
            with self.subTest(result_type=result_type):
                app = SupportInputApp.__new__(SupportInputApp)
                app.result_items = {
                    result_id: {"type": result_type, "result": object()}
                }
                app._adopt_support_plan_edit = Mock()
                app._adopt_waler_plan_edit = Mock()
                editing = Mock()
                editing.stage_edit.side_effect = ValueError("目前輸入無效")
                editing.semantic_baseline_matches = Mock()
                if result_type == "support":
                    app._support_plan_editing = Mock(return_value=editing)
                    args = (result_id, "S1", object(), [("steel", 5000)])
                    patcher = patch("main.WalerPlanEditing")
                else:
                    app._ensure_project_data = Mock(return_value=object())
                    args = (result_id, object(), [6000])
                    patcher = patch(
                        "main.WalerPlanEditing",
                        return_value=editing,
                    )

                with patcher:
                    with self.assertRaisesRegex(ValueError, "目前輸入無效"):
                        getattr(app, helper_name)(*args)

                editing.semantic_baseline_matches.assert_not_called()
                app._adopt_support_plan_edit.assert_not_called()
                app._adopt_waler_plan_edit.assert_not_called()

    def test_waler_confirmation_rejects_stale_result_without_adoption(self):
        app = SupportInputApp.__new__(SupportInputApp)
        current_result = {"selected_plan": {"segments": [6000]}}
        app.result_items = {
            "W1-方案1": {"type": "waler", "result": current_result}
        }
        app._ensure_project_data = Mock(return_value=object())
        app._adopt_waler_plan_edit = Mock()
        editing = Mock()
        editing.stage_edit.return_value = SimpleNamespace(changed=True)
        editing.semantic_baseline_matches.return_value = False

        with patch("main.WalerPlanEditing", return_value=editing):
            with self.assertRaisesRegex(ValueError, "重新開啟"):
                app._stage_waler_plan_confirmation(
                    "W1-方案1",
                    object(),
                    [6000],
                )

        editing.stage_edit.assert_called_once()
        app._adopt_waler_plan_edit.assert_not_called()

    def test_manual_editor_discard_preserves_dirty_and_newer_committed_state(self):
        app = SupportInputApp.__new__(SupportInputApp)
        newer_result = object()
        app.result_items = {"target": {"result": newer_result}}
        app.project_dirty = True
        app.project_dirty_reason = "其他尚未儲存的修改"
        editor = Mock()

        app._discard_manual_plan_editor(editor)

        editor.destroy.assert_called_once_with()
        self.assertIs(app.result_items["target"]["result"], newer_result)
        self.assertTrue(app.project_dirty)
        self.assertEqual(
            app.project_dirty_reason,
            "其他尚未儲存的修改",
        )

    def test_support_plan_no_op_does_not_adopt_or_mutate_result_state(self):
        for initial_dirty, initial_reason in (
            (False, ""),
            (True, "其他尚未儲存的修改"),
        ):
            with self.subTest(initial_dirty=initial_dirty):
                app = SupportInputApp.__new__(SupportInputApp)
                original_solution = SimpleNamespace(plans=[], valid=True)
                replacement = SimpleNamespace(plans=[], valid=False)
                item = {"type": "support", "result": original_solution}
                persisted = {"marker": "before"}
                app._project_results = ProjectResultModel(
                    result_items={"Z1": item},
                    last_calculated_time="2000-01-01T00:00:00",
                    persisted_payload=persisted,
                )
                app.project_dirty = initial_dirty
                app.project_dirty_reason = initial_reason
                app._refresh_results_tree = Mock()
                app.update_preview = Mock()
                app.results_tree = Mock()
                staged = SimpleNamespace(
                    changed=False,
                    solution=replacement,
                )

                adopted = app._adopt_support_plan_edit(
                    item,
                    staged,
                    "Z1",
                    "S1",
                )

                self.assertFalse(adopted)
                self.assertIs(item["result"], original_solution)
                self.assertEqual(
                    app.last_calculated_time,
                    "2000-01-01T00:00:00",
                )
                self.assertIs(app.project_result, persisted)
                self.assertEqual(app.project_dirty, initial_dirty)
                self.assertEqual(app.project_dirty_reason, initial_reason)
                app._refresh_results_tree.assert_not_called()
                app.update_preview.assert_not_called()
                app.results_tree.exists.assert_not_called()

    def test_support_plan_changed_result_is_adopted_even_when_invalid(self):
        from tests.test_engineering_input_change_impact import project
        from tests.test_engineering_result_changes import results
        from tests import test_project_state_transactions as fixtures
        app = fixtures.ProjectStateTransactionFixture().build_app()
        app.project_data = project()
        app._project_results = results(app.project_data)
        app._project_results.enable_history()
        app._project_results.refresh_history_projection(app.project_data)
        original = app._project_results.plan_records
        target = next(record for record in original.values() if record.member == ("support", "S1"))
        item = app.result_items[target.batch_id]
        time = app.last_calculated_time
        staged = SupportPlanEditing(app.project_data, SupportInputBuilder()).stage_edit(
            item["result"], "S1", [("steel", 3000), ("jack", 600), ("steel", 4000)])
        self.assertFalse(staged.plan.valid)
        app.results_tree = Mock()
        self.assertTrue(app._adopt_support_plan_edit(item, staged, target.batch_id, "S1"))
        self.assertEqual(set(app._project_results.plan_records), set(original))
        self.assertEqual(app._project_results.plan_records[target.plan_id].origin, "manual")
        self.assertEqual(app._project_results.current_validation["plans"][target.plan_id]["state"], "failed")
        self.assertEqual(app.last_calculated_time, time)
        self.assertTrue(app.project_dirty)

    def test_saved_result_summary_uses_engineering_status_not_algorithm_values(self):
        diagnostics = SolverDiagnostics(
            solver_type="support",
            legal_solution_found=True,
            search_was_escalated=True,
            result_is_stable=True,
        )
        text = "\n".join(
            SupportInputApp._solver_diagnostic_summary_lines(
                diagnostics.to_dict()
            )
        )
        self.assertIn("已找到合法方案", text)
        self.assertIn("系統已自動增加計算強度", text)
        for hidden_term in (
            "Generations", "Population", "Beam Width", "Random Seed",
            "Stability Window", "Candidate Count",
        ):
            self.assertNotIn(hidden_term, text)

    def test_strut_summary_includes_double_support_group(self):
        self.assertEqual(
            SupportInputApp.STRUT_SUMMARY_COLUMNS,
            (
                "No",
                "StrutID",
                "SharedLayoutGroup",
                "FromWaler",
                "ToWaler",
                "material_spec",
                "JackCount",
                "TargetJackRegions",
                "Zoning",
            ),
        )

    def test_visible_result_scope_counts_support_children_individually(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.result_items = {
            "W1-option-1": {
                "type": "waler",
                "visible": True,
                "result": {"waler_id": "W1"},
            },
            "Z1": {
                "type": "support",
                "visible": True,
                "support_visibility": {"S1": True, "S2": False},
                "result": SimpleNamespace(
                    plans=[
                        SimpleNamespace(support_id="S1"),
                        SimpleNamespace(support_id="S2"),
                    ]
                ),
            },
        }

        counts, conflicts = app._visible_result_scope()

        self.assertEqual(counts, {"waler": 1, "support": 1})
        self.assertEqual(conflicts, ())

    def test_visible_result_scope_reports_multiple_plans_for_same_member(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.result_items = {
            "W1-option-1": {
                "type": "waler",
                "visible": True,
                "result": {"waler_id": "W1"},
            },
            "W1-option-2": {
                "type": "waler",
                "visible": True,
                "result": {"waler_id": "W1"},
            },
        }

        counts, conflicts = app._visible_result_scope()

        self.assertEqual(counts, {"waler": 2, "support": 0})
        self.assertEqual(conflicts, (("圍令", "W1", 2),))

    def test_export_actions_remain_available_without_dxf_coordinate_metadata(self):
        class Tree:
            @staticmethod
            def selection():
                return ()

        class Configurable:
            def __init__(self):
                self.options = {}

            def configure(self, **kwargs):
                self.options.update(kwargs)

        class Variable:
            def __init__(self):
                self.value = ""

            def set(self, value):
                self.value = value

        app = SupportInputApp.__new__(SupportInputApp)
        app.results_tree = Tree()
        app.result_items = {
            "W1-plan-1": {
                "type": "waler",
                "visible": True,
                "result": {"waler_id": "W1"},
            },
        }
        app.export_results_excel_button = Configurable()
        app.export_results_dxf_button = Configurable()
        app.result_scope_var = Variable()
        app.result_scope_label = Configurable()

        app._update_result_action_states()

        self.assertEqual(
            app.export_results_excel_button.options["state"],
            "normal",
        )
        self.assertEqual(app.export_results_dxf_button.options["state"], "normal")
        self.assertIn(
            "匯出目前 1 個配置成果 Excel",
            app.export_results_excel_button.options["text"],
        )
        self.assertIn("Excel 材料明細仍可匯出", app.result_scope_var.value)
        self.assertIn("Project → World 座標資訊", app.result_scope_var.value)

    def test_excel_export_callback_uses_visible_results_without_dxf(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.root = object()
        app.current_project_path = None
        app.result_items = {
            "W1-plan-1": {
                "type": "waler",
                "visible": True,
                "result": {
                    "waler_id": "W1",
                    "material_spec": "H350",
                    "selected_plan": {"pieces": [("steel", 9000)]},
                },
            },
        }
        app._build_material_summary_payload = lambda: [{
            "usage": "圍令",
            "material_spec": "H350",
            "length": 9000,
            "used_qty": 1,
            "inventory_qty": 2,
            "remaining_qty": 1,
        }]
        app.excel_result_exporter = Mock()
        app.excel_result_exporter.export.return_value = SimpleNamespace(
            output_path="C:/output.xlsx",
            detail_row_count=1,
            material_quantity=1,
            summary_row_count=1,
        )

        with (
            patch(
                "main.filedialog.asksaveasfilename",
                return_value="C:/output.xlsx",
            ),
            patch("main.messagebox.showinfo") as showinfo,
        ):
            app._export_visible_results_to_excel()

        export_call = app.excel_result_exporter.export.call_args
        self.assertEqual(export_call.args[0], "C:/output.xlsx")
        self.assertEqual(export_call.args[1][0].member_id, "W1")
        self.assertFalse(export_call.args[1][0].valid)
        self.assertEqual(
            export_call.args[1][0].reasons,
            ("未提供不合法原因",),
        )
        self.assertEqual(export_call.kwargs["project_name"], "未命名專案")
        showinfo.assert_called_once()


if __name__ == "__main__":
    unittest.main()
