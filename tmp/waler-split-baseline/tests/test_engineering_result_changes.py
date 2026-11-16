import copy
import unittest

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.engineering_facts import support_config
from bracing_optimizer.application.engineering_input_editing import EngineeringInputEditing
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_lifecycle import assessment_view, ensure_lifecycle, set_origins, validate_lifecycles
from tests.test_engineering_input_change_impact import project, request


def results(data):
    plans = [support.evaluate_single_support(support_config(data, row['StrutID']),
              [('steel', 4000), ('shim', 300), ('jack', 600), ('steel', 5000)]) for row in data.struts]
    solution = support.GlobalSolution(plans, 321.0, True, min_jack_distance=700)
    solution.search_diagnostics = {'best_score': 321}
    return ProjectResultModel({
        'Z1': {'type': 'support', 'result': solution, 'visible': True, 'support_visibility': {'S1': False}},
        'W1-方案1': {'type': 'waler', 'visible': False, 'result': {
            'waler_id': 'W1', 'manual_modified': True, 'global_selected': True,
            'selected_plan': {'pieces': [('steel', 5000), ('steel', 5000)], 'score': 9, 'valid': True}}},
        'W2-方案1': {'type': 'waler', 'visible': True, 'result': {
            'waler_id': 'W2', 'global_selected': True,
            'selected_plan': {'pieces': [('steel', 5000), ('steel', 5000)], 'score': 8, 'valid': True}}},
    }, '2020-01-02T03:04:05')


class EngineeringResultChangesTests(unittest.TestCase):
    def setUp(self):
        self.data = project()
        self.results = results(self.data)
        self.editor = EngineeringInputEditing()

    def prepare(self, table="struts", **changes):
        return self.editor.prepare(self.data, self.results, request(self.data, table, **changes))

    def test_changes_keep_all_hidden_manual_and_unrelated_plans(self):
        set_origins(self.results.result_items["Z1"], ["S2"], "manual", scope="Z1")
        self.results.enable_history()
        before = copy.deepcopy(self.results)
        prepared = self.prepare(ColumnPositions="4000,7000")
        self.assertEqual(prepared.project_results.plan_records, before.plan_records)
        self.assertEqual(prepared.project_results.batches, before.batches)
        self.assertEqual(prepared.project_results.selected_plan_ids, before.selected_plan_ids)
        self.assertTrue(any(record.member_id == "S2" and record.origin == "manual" for record in prepared.project_results.plan_records.values()))
        self.assertEqual(prepared.project_results.last_calculated_time, before.last_calculated_time)
        self.assertEqual(self.results, before)
        self.assertTrue(prepared.has_result_effects)
        self.assertFalse(prepared.removed_plans)

    def test_shared_own_fact_edits_keep_both_lanes_and_all_other_history(self):
        for row in self.data.struts[:2]:
            row["SharedLayoutGroup"] = "G1"
        self.results = results(self.data)
        self.results.enable_history()
        for changes in ({"EndY": 11000}, {"BeamPositions": "5000"}, {"TargetJackRegions": [1]}):
            prepared = self.prepare(**changes)
            self.assertEqual(prepared.project_results.plan_records, self.results.plan_records)
            self.assertEqual(prepared.project_results.selected_plan_ids, self.results.selected_plan_ids)
            self.assertTrue(all(value["state"] == "pending" for value in prepared.project_results.current_validation["plans"].values()))

    def test_waler_change_retains_all_global_and_manual_sources_as_pending(self):
        self.results.enable_history()
        prepared = self.prepare("walers", EndX=11000)
        self.assertEqual(prepared.project_results.plan_records, self.results.plan_records)
        self.assertTrue(any(record.member_id == "W1" and record.origin == "manual" for record in prepared.project_results.plan_records.values()))
        self.assertEqual(prepared.project_results.current_validation["combination"]["state"], "pending")

    def test_strut_rename_preserves_ids_origins_selection_elevation_and_time(self):
        set_origins(self.results.result_items["Z1"], ["S1"], "manual", scope="Z1")
        self.data.member_elevations["struts"]["S1"] = 700
        self.results.enable_history()
        ids = set(self.results.plan_records)
        prepared = self.prepare(StrutID="S1A")
        self.assertEqual(set(prepared.project_results.plan_records), ids)
        renamed = next(record for record in prepared.project_results.plan_records.values() if record.member_id == "S1A")
        self.assertEqual(renamed.origin, "manual")
        self.assertNotIn(("support", "S1A"), prepared.project_results.selected_plan_ids)
        self.assertFalse(prepared.has_result_effects)
        self.assertEqual(prepared.project_results.last_calculated_time, self.results.last_calculated_time)
        self.assertEqual(prepared.plan.project_data.member_elevations["struts"], {"S1A": 700, "S2": 0, "S3": 0})

    def test_waler_rename_transfers_all_endpoint_and_history_references(self):
        self.results.enable_history()
        previous = next(record for record in self.results.plan_records.values() if record.member == ("waler", "W1"))
        prepared = self.prepare("walers", WalerID="W1A")
        current = prepared.project_results.plan_records[previous.plan_id]
        self.assertEqual(current.member, ("waler", "W1A"))
        self.assertEqual(current.origin, "manual")
        self.assertEqual(current.pieces, previous.pieces)
        self.assertEqual({row["FromWaler"] for row in prepared.plan.project_data.struts}, {"W1A"})
        self.assertFalse(prepared.has_result_effects)

    def test_zoning_move_does_not_split_move_or_merge_containers(self):
        self.data.struts[2]["Zoning"] = "Z2"
        source = self.results.result_items["Z1"]
        destination = copy.deepcopy(source)
        destination["result"].plans = [source["result"].plans.pop()]
        destination["support_visibility"] = {}
        self.results.result_items["Z2"] = destination
        self.results.enable_history()
        before = copy.deepcopy(self.results)
        prepared = self.prepare(Zoning="Z2")
        self.assertEqual(prepared.project_results.plan_records, before.plan_records)
        self.assertEqual(prepared.project_results.batches, before.batches)
        self.assertEqual(prepared.project_results.selected_plan_ids, before.selected_plan_ids)
        self.assertEqual(prepared.plan.project_data.struts[0]["Zoning"], "Z2")
        self.assertTrue(prepared.has_result_effects)

    def test_unzoned_history_roundtrips_without_recreating_containers(self):
        self.results.enable_history()
        prepared = self.prepare(Zoning="")
        restored = ProjectResultModel.from_payload(prepared.project_results.persisted_payload)
        self.assertEqual(restored.plan_records, self.results.plan_records)
        self.assertEqual(restored.selected_plan_ids, self.results.selected_plan_ids)
        self.assertEqual(prepared.plan.project_data.struts[0]["Zoning"], "")
        self.assertNotIn("retained_design_source", str(restored.to_payload([])))

    def test_unknown_reference_rejects_entire_rename_but_keeps_historical_prose(self):
        solution = self.results.result_items["Z1"]["result"]
        solution.search_diagnostics = {"main_issue_message": "historical S1"}
        prepared = self.prepare(StrutID="S1A")
        self.assertTrue(any("historical S1" in batch.provenance_json for batch in prepared.project_results.batches.values()))
        solution.search_diagnostics["future_reference"] = {"member": "S1"}
        before = copy.deepcopy(self.results)
        with self.assertRaisesRegex(ValueError, "future_reference"):
            self.prepare(StrutID="S1A")
        self.assertEqual(self.results, before)
        self.assertEqual(self.data.struts[0]["StrutID"], "S1")
        solution.search_diagnostics = {"main_issue_message": {"support_id": "S1"}}
        with self.assertRaisesRegex(ValueError, "main_issue_message"):
            self.prepare(StrutID="S1A")

    def test_no_time_or_calculation_count_is_invented_for_legacy_import_or_remark(self):
        self.results.last_calculated_time = None
        prepared = self.prepare("walers", Remark="note")
        self.assertIsNone(prepared.project_results.last_calculated_time)
        self.assertTrue(all(batch.source == "legacy-import" and batch.calculated_at is None for batch in prepared.project_results.batches.values()))
        self.assertFalse(prepared.has_result_effects)

    def test_regular_edits_never_propose_deleting_a_layout_regardless_of_selection(self):
        self.results.enable_history()
        first = self.prepare(ColumnPositions="4000,7000")
        self.results.select_plan("support", "S2", None)
        second = self.prepare(ColumnPositions="4000,7000")
        self.assertFalse(first.removed_plans)
        self.assertFalse(second.removed_plans)
        self.assertTrue(first.has_result_effects and second.has_result_effects)
        self.assertEqual(second.project_results.selected_plan_ids, self.results.selected_plan_ids)

    def test_bad_origin_is_still_rejected_by_new_history_contract(self):
        prepared = self.prepare(ColumnPositions="4000,7000")
        payload = prepared.project_results.to_payload([])
        next(iter(payload["plan_records"].values()))["origin"] = "unknown-extension"
        with self.assertRaises(ValueError):
            ProjectResultModel.from_payload(payload)

    def test_projected_source_references_transfer_without_reassessment_or_score_changes(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
        from bracing_optimizer.application.support_comparison import complete_common_result
        item = self.results.result_items["Z1"]
        units = SupportPlanEditing._assemble_solution_units(item["result"], SupportInputBuilder().build_zone(self.data, "Z1"))
        SupportPlanEditing.recalculate_global_solution(item["result"], unit_candidates=units)
        complete_common_result(item["result"], units)
        before_score = item["result"].total_score
        prepared = self.prepare(StrutID="S1A")
        calculation = next(value for batch in prepared.project_results.batches.values() for value in batch.provenance.get("support_calculations", []))
        self.assertEqual(calculation["total_score"], before_score)
        expected = [tuple("S1A" if identifier == "S1" else identifier for identifier in unit.member_ids) for unit in units]
        raw = calculation["search_diagnostics"]["support_common_assessment"]
        self.assertEqual([tuple(record["member_ids"]) for record in raw["unit_records"]], expected)
        self.assertTrue(all(fact["member_id"] != "S1" for record in raw["unit_records"] for fact in record["jack_facts"]))

    def test_same_literal_shared_group_id_is_not_renamed_as_a_member(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
        from bracing_optimizer.application.support_comparison import complete_common_result
        for group_id in ("S1", "S1A"):
            data = project()
            for row in data.struts[:2]:
                row["SharedLayoutGroup"] = group_id
            saved = results(data)
            solution = saved.result_items["Z1"]["result"]
            units = SupportPlanEditing._assemble_solution_units(solution, SupportInputBuilder().build_zone(data, "Z1"))
            SupportPlanEditing.recalculate_global_solution(solution, unit_candidates=units)
            complete_common_result(solution, units)
            renamed = self.editor.prepare(data, saved, request(data, StrutID="S1A")).project_results
            shared_records = [record for record in renamed.plan_records.values() if record.member_id in {"S1A", "S2"}]
            self.assertEqual({record.calculation["shared_layout_group"] for record in shared_records}, {group_id})
            calc = next(value for batch in renamed.batches.values() for value in batch.provenance.get("support_calculations", []))
            unit = next(record for record in calc["search_diagnostics"]["support_common_assessment"]["unit_records"] if len(record["member_ids"]) == 2)
            self.assertEqual(unit["unit_id"], group_id)
            self.assertEqual(set(unit["member_ids"]), {"S1A", "S2"})

    def test_changed_and_renamed_history_passes_formal_save_open_validation(self):
        from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer, DxfWorkflowStatus
        for change in ({"ColumnPositions": "4000,7000"}, {"StrutID": "S1A"}, {"Zoning": ""}):
            prepared = self.prepare(**change)
            payload = ProjectService().build_project_payload(BuildProjectPayloadRequest(
                "case", prepared.plan.project_data, prepared.project_results, DxfWorkflowStatus.NONE, None, None))
            ProjectSerializer.validate_for_load(payload)
            restored = ProjectResultModel.from_payload(payload["result"])
            self.assertEqual(restored.to_payload([]), prepared.project_results.to_payload([]))


if __name__ == "__main__":
    unittest.main()
