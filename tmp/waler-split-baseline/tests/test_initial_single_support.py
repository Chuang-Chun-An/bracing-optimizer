"""First support adoption uses normal layouts, transactions and persistence."""
import contextlib
import copy
import io
import unittest
import tempfile
from pathlib import Path
from collections import Counter
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.optimize_single_support import OptimizeSingleSupport
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_lifecycle import assessment_view, validate_lifecycles
from bracing_optimizer.application.single_support_adoption import stage_single_support_adoption
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from tests.test_single_support_input import model, result_model


def initial_search(data, results, identifier="S0"):
    request = SingleSupportInputBuilder().build(data, results, identifier)
    with contextlib.redirect_stdout(io.StringIO()):
        search = OptimizeSingleSupport({}).execute(request)
    return search


class InitialSingleSupportAdoptionTests(unittest.TestCase):
    def test_first_snapshot_rejects_new_sources_identity_collisions_and_input_changes(self):
        for mutation in (
            lambda d, r: r.result_items.update(result_model(d).result_items),
            lambda d, r: r.result_items.update({"hidden": result_model(d, hidden=("S0", "S1")).result_items["Z"]}),
            lambda d, r: r.result_items.update({"Z": {"type": "other", "result": {"keep": True}}}),
            lambda d, r: d.struts[0].update(EndX=12001),
            lambda d, r: d.struts[1].update(Zoning="Other"),
            lambda d, r: [row.update(SharedLayoutGroup="G") for row in d.struts],
        ):
            data = model({}, {})
            results = ProjectResultModel()
            searched = initial_search(data, results)
            mutation(data, results)
            before = copy.deepcopy(results.__dict__)
            with self.assertRaises(ValueError):
                stage_single_support_adoption(data, results, searched, 0)
            self.assertEqual(results.__dict__, before)

    def test_first_snapshot_preserves_unrelated_changes_and_original_available_destination(self):
        data = model({}, {"Zoning": "Other"})
        results = ProjectResultModel({"Z": {"type": "other", "result": {"keep": True}}})
        searched = initial_search(data, results)
        self.assertNotEqual(searched.input.result_id, "Z")
        results.result_items.pop("Z")  # Freeing a different key does not change the planned destination.
        other = result_model(model({})).result_items["Z"]
        other["result"].plans[0].support_id = "S1"
        other["support_visibility"] = {"S1": False}
        results.result_items["Other"] = other
        adopted = stage_single_support_adoption(data, results, searched, 0)
        self.assertIn(adopted.batch_id, adopted.project_results.batches)
        self.assertEqual({record.member_id for record in adopted.project_results.plan_records.values()}, {"S0", "S1"})
        retained = next(record for record in adopted.project_results.plan_records.values() if record.member_id == "S1")
        self.assertEqual(retained.pieces, tuple(other["result"].plans[0].pieces))

    def test_failed_first_staging_leaves_no_container_or_calculation_record(self):
        data = model({})
        results = ProjectResultModel()
        searched = initial_search(data, results)
        before = copy.deepcopy(results.__dict__)
        for method in ("build_material_summary", "to_payload"):
            with patch.object(ProjectResultModel, method, side_effect=RuntimeError("injected")):
                with self.assertRaisesRegex(RuntimeError, "injected"):
                    stage_single_support_adoption(data, results, searched, 0)
            self.assertEqual(results.__dict__, before)

    def test_main_first_apply_commits_cache_and_preserves_committed_state_if_projection_fails(self):
        from unittest.mock import Mock
        from tests.test_main_project_editing import MainProjectEditingTests
        from bracing_optimizer.application.solver_operation_registry import SolverKind
        for fail_projection in (False, True):
            app = MainProjectEditingTests().make_app(with_dxf=False)
            app.project_data = model({})
            app._project_results = ProjectResultModel()
            app.project_dirty = False
            app.support_candidate_cache = {"untouched": 1}
            app._project_result_adoption = Mock(side_effect=RuntimeError("projection") if fail_projection else None)
            app._project_after_commit = lambda callback: callback()
            app._schedule_result_validation = Mock()
            searched = initial_search(app.project_data, app._project_results)
            handle = app._ensure_solver_operation_registry().register_snapshot(SolverKind.SINGLE_SUPPORT)
            if fail_projection:
                with self.assertLogs(level="ERROR"):
                    message = app._apply_single_support_result(searched, 0, handle)
                self.assertIn("已完整套用", message)
            else:
                app._apply_single_support_result(searched, 0, handle)
            self.assertTrue(app.project_dirty)
            self.assertIn(("support", "S0"), app._project_results.selected_plan_ids)
            app._schedule_result_validation.assert_called_once()
            self.assertTrue(app._project_results.last_calculated_time)
            self.assertEqual(app.support_candidate_cache, {"untouched": 1, **searched.candidate_cache_updates})

    def test_first_partial_display_does_not_present_placeholder_as_historical_assessment(self):
        from main import SupportInputApp
        from tests.test_main_project_editing import MainProjectEditingTests, FakeVariable
        from unittest.mock import Mock
        data = model({}, {}, {})
        results = ProjectResultModel()
        adopted = stage_single_support_adoption(data, results, initial_search(data, results), 0)
        item = adopted.project_results.result_items[adopted.batch_id]
        for current in (adopted.project_results, ProjectResultModel.from_payload(adopted.project_results.persisted_payload)):
            current.refresh_history_projection(data)
            item = current.result_items[adopted.batch_id]
            view = assessment_view(item)
            self.assertIn("缺少 S1、S2", view.label)
            self.assertIn("完整分區工程檢核不適用", view.label)
            self.assertNotIn("已失效", view.label)
            details = SupportInputApp._format_result_details("Z", item)
            summary = SupportInputApp._describe_result_item(SupportInputApp.__new__(SupportInputApp), item)
            for text in (details, summary):
                self.assertIn("缺少 S1、S2", text)
                self.assertNotIn("總分：0", text)
                self.assertNotIn("歷史總分", text)
                self.assertNotIn("整體是否合法：否", text)
                self.assertNotIn("原整組最佳化判定已失效", text)
            app = MainProjectEditingTests().make_app(with_dxf=False)
            app.project_data, app._project_results = data, current
            app.material_assessment_var = FakeVariable()
            app.material_summary_tree = Mock()
            app.material_summary_tree.get_children.return_value = ()
            SupportInputApp._update_material_summary(app)
            self.assertIn("待驗證", app.material_assessment_var.get())

    def test_first_ordinary_and_shared_partial_adoption_preserve_formal_state(self):
        for data in (model({}, {}, {}),
                     model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"}, {})):
            with self.subTest(shared=bool(data.struts[0].get("SharedLayoutGroup"))):
                results = ProjectResultModel()
                searched = initial_search(data, results)
                results.result_items["unrelated"] = {"type": "waler", "result": {"waler_id": "W", "selected_plan": {"segments": [5000]}}, "visible": False}
                before = copy.deepcopy(results.__dict__)
                with patch.object(support, "build_global_solution", side_effect=AssertionError("Phase 2")):
                    adopted = stage_single_support_adoption(data, results, searched, 0)
                self.assertEqual(results.__dict__, before)
                self.assertTrue(adopted.changed)
                item = adopted.project_results.result_items[adopted.batch_id]
                expected_ids = searched.input.target.member_ids
                self.assertEqual(adopted.changed_member_ids, expected_ids)
                self.assertEqual(tuple(p.support_id for p in item["result"].plans), expected_ids)
                self.assertEqual(item["support_visibility"], dict.fromkeys(expected_ids, True))
                self.assertTrue(item["visible"])
                self.assertEqual(dict(assessment_view(item).origins), dict.fromkeys(expected_ids, "automatic"))
                self.assertTrue(assessment_view(item).partial)
                self.assertFalse(assessment_view(item).engineering_applicable)
                self.assertFalse(assessment_view(item).optimization_applicable)
                self.assertEqual(item["lifecycle"]["evaluated_member_ids"], [])
                self.assertEqual(item["result"].search_diagnostics, {})
                self.assertIsNone(item["result"].min_jack_distance)
                expected = Counter(("支撐", p.material_spec, length) for p in item["result"].plans
                                   for kind, length in p.pieces if kind == "steel")
                self.assertEqual(adopted.project_results.collect_visible_material_usage(), expected)
                self.assertTrue(adopted.project_results.last_calculated_time)
                self.assertTrue(adopted.project_results.persisted_payload)
                retained = next(record for record in adopted.project_results.plan_records.values() if record.member_id == "W")
                self.assertEqual(retained.pieces, (("steel", 5000),))
                self.assertNotIn(("waler", "W"), adopted.project_results.selected_plan_ids)

    def test_first_complete_ordinary_or_shared_unit_has_engineering_but_no_global_search(self):
        for data in (model({}), model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"})):
            results = ProjectResultModel()
            searched = initial_search(data, results)
            with patch.object(support, "build_global_solution", side_effect=AssertionError("Phase 2")):
                adopted = stage_single_support_adoption(data, results, searched, 0)
            item = adopted.project_results.result_items[adopted.batch_id]
            view = assessment_view(item)
            self.assertFalse(view.partial)
            self.assertFalse(view.engineering_applicable)
            self.assertFalse(view.optimization_applicable)
            self.assertEqual(view.evaluated_ids, ())
            self.assertEqual(adopted.project_results.current_validation["combination"]["state"], "pending")
            self.assertIsNone(item["result"].min_jack_distance)
            validate_lifecycles(data.to_case_data(), adopted.project_results.persisted_payload)

    def test_incremental_adoption_adds_independent_batches_and_preserves_existing_plans(self):
        data = model({}, {}, {})
        results = ProjectResultModel()
        for index in range(3):
            identifier = f"S{index}"
            before = copy.deepcopy(results.plan_records)
            searched = initial_search(data, results, identifier)
            self.assertTrue(searched.input.is_initial)
            if index:
                self.assertEqual(searched.input.neighbors[0].member_ids, (f"S{index - 1}",))
            self.assertTrue(searched.candidates)
            results = stage_single_support_adoption(data, results, searched, 0).project_results
            self.assertEqual(len(results.batches), index + 1)
            self.assertEqual(len(results.plan_records), index + 1)
            self.assertTrue(all(results.plan_records[key] == record for key, record in before.items()))
            self.assertEqual(len(results.selected_plan_ids), index + 1)
            self.assertEqual(results.current_validation["combination"]["state"], "pending")
            validate_lifecycles(data.to_case_data(), results.persisted_payload)


class InitialSingleSupportPersistenceTests(unittest.TestCase):
    def test_partial_and_complete_first_results_round_trip_without_solving_and_remain_reusable(self):
        from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest
        from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager, DxfWorkflowStatus
        for data in (model({}, {}, {}), model({}),
                     model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"})):
            results = ProjectResultModel()
            searched = initial_search(data, results)
            results = stage_single_support_adoption(data, results, searched, 0).project_results
            # Keep an explicit unchecked layout to exercise persisted visibility too.
            results.select_plan("support", "S0", None)
            summary = []
            expected = results.to_payload(summary)
            service = ProjectService()
            with tempfile.TemporaryDirectory() as folder, \
                    patch.object(support, "generate_single_support_candidates", side_effect=AssertionError("read solved")), \
                    patch.object(support, "evaluate_single_support", side_effect=AssertionError("read evaluated")), \
                    patch.object(support, "evaluate_support_unit_pair", side_effect=AssertionError("read paired")):
                payload = service.build_project_payload(BuildProjectPayloadRequest(
                    'initial', data, results, DxfWorkflowStatus.NONE, None, None))
                path = Path(folder) / "project.json"
                DxfAssetManager().save_project(path, payload, active_source=None, existing_asset=None)
                loaded = service.load_project(path).hydrated_project
                self.assertEqual(loaded.project_results.to_payload(summary), expected)
                self.assertEqual(loaded.project_results.last_calculated_time, results.last_calculated_time)
                text = path.read_text(encoding="utf-8")
                for field in ('source_result_id', 'neighbors', 'candidate_cache_updates', 'spacing_rejected_count'):
                    self.assertNotIn('"' + field + '"', text)
            request = SingleSupportInputBuilder().build(loaded.project_data, loaded.project_results,
                                                        "S1" if len(data.struts) == 3 else "S0")
            self.assertEqual(request.is_initial, len(data.struts) == 3)
            self.assertIsNone(request.source_result_id)
            validate_lifecycles(data.to_case_data(), expected)

    def test_first_partial_exports_only_adopted_visible_layouts_without_solving(self):
        from main import SupportInputApp
        from tests.test_main_project_editing import MainProjectEditingTests
        from bracing_optimizer.infrastructure.excel_result_export import ExcelResultExporter, DETAIL_HEADERS, SUMMARY_HEADERS
        from bracing_optimizer.infrastructure.dxf_result_export import export_results_to_dxf, DXFExportMode, ExportCoordinateSystem
        from openpyxl import load_workbook
        import ezdxf
        data = model({}, {}, {})
        results = ProjectResultModel()
        searched = initial_search(data, results, "S1")
        results = stage_single_support_adoption(data, results, searched, 0).project_results
        app = MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data, app._project_results = data, results
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(support, "generate_single_support_candidates", side_effect=AssertionError("export solved")), \
                patch.object(support, "evaluate_support_unit_pair", side_effect=AssertionError("export paired")):
            plans = SupportInputApp._visible_dxf_export_plans(app)
            self.assertEqual([(p.role, p.member_id) for p in plans], [("strut", "S1")])
            path = Path(folder)
            ExcelResultExporter().export(path / 'materials.xlsx', results.collect_visible_material_details(),
                                         [], project_name='initial')
            export_results_to_dxf(path / 'layout.dxf', plans, data.walers, data.struts, data.braces,
                                  ExportCoordinateSystem('world'), export_mode=DXFExportMode.RESULT_ONLY)
            workbook = load_workbook(path / 'materials.xlsx')
            try:
                all_values = [cell.value for sheet in workbook for row in sheet for cell in row if cell.value is not None]
                self.assertIn('S1', all_values)
                self.assertNotIn('S0', all_values)
                self.assertNotIn('S2', all_values)
                self.assertNotIn('局部最小間距', all_values)
                self.assertTrue(all(header in all_values for header in DETAIL_HEADERS + SUMMARY_HEADERS))
            finally:
                workbook.close()
            document = ezdxf.readfile(path / 'layout.dxf')
            self.assertEqual(list(document.audit().errors), [])
            texts = [entity.dxf.text for entity in document.modelspace().query('TEXT')]
            texts.extend(entity.plain_text() for entity in document.modelspace().query('MTEXT'))
            self.assertTrue(any('S1' in text for text in texts))
            self.assertFalse(any('S0' in text or 'S2' in text for text in texts))
