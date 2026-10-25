"""User form IDs preserve references and current history validation, not just rows."""

import copy
from dataclasses import replace
import unittest
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.result_validation import (
    ValidateProjectResults, ensure_validation_fresh, validation_proof,
)
from bracing_optimizer.application.support_design_editing import (
    SupportDesignEditing, SupportDesignEditRequest, support_design_baseline,
)
from bracing_optimizer.application.support_design_result_changes import stage_design_result_changes
from bracing_optimizer.domain.support_design import (
    DesignZone, SupportDesignSettings, SupportForm, rename_support_form,
)
from tests import test_support_design_result_changes as material_fixtures
from tests import test_project_state_transactions as transaction_fixtures


class FormIdValueTests(unittest.TestCase):
    def setUp(self):
        self.settings = SupportDesignSettings(
            (SupportForm("T1", "舊名稱", "甲"), SupportForm("T2", "舊名稱", "甲")),
            (DesignZone("Z1", "A", "T1"), DesignZone("Z2", "B", "T1"),
             DesignZone("Z3", "C", "T2"), DesignZone("Z4", "D")))

    def test_custom_id_renames_all_references_without_changing_other_data(self):
        changed = rename_support_form(self.settings, "T1", " 型式 A-1 ")
        self.assertEqual([form.id for form in changed.forms], ["型式 A-1", "T2"])
        self.assertEqual([zone.form_id for zone in changed.zones], ["型式 A-1", "型式 A-1", "T2", None])
        self.assertEqual([form.name for form in changed.forms], ["舊名稱", "舊名稱"])
        self.assertEqual([form.material_spec for form in changed.forms], ["甲", "甲"])
        self.assertEqual(self.settings.forms[0].id, "T1")

    def test_invalid_ids_do_not_mutate_and_same_id_is_no_op(self):
        for old, new in (("T1", " "), ("T1", " T2 "), ("missing", "ST-A")):
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                rename_support_form(self.settings, old, new)
        self.assertIs(rename_support_form(self.settings, "T1", " T1 "), self.settings)
        self.assertEqual(self.settings.zones[0].form_id, "T1")

    def test_unused_form_and_case_sensitive_ids_are_independent(self):
        unused = replace(self.settings, forms=(*self.settings.forms, SupportForm("ST-A", "舊名稱")))
        changed = rename_support_form(unused, "T2", "st-a")
        self.assertEqual([form.id for form in changed.forms], ["T1", "st-a", "ST-A"])
        changed = rename_support_form(changed, "ST-A", "unused-custom")
        self.assertEqual(changed.forms[-1].id, "unused-custom")
        self.assertEqual(changed.zones, rename_support_form(unused, "T2", "st-a").zones)


class FormIdHistoryTests(unittest.TestCase):
    def make(self, state="passed"):
        fixture = material_fixtures.SupportDesignMaterialChangesTests()
        fixture.setUp()
        def plan(*_args):
            return {"state": "not_evaluable" if state == "incomplete" else state,
                    "issues": [], "reason": "保留原原因"}
        def combination(*_args):
            return {"state": state, "issues": [], "reason": "保留組合原因"}
        validator = ValidateProjectResults(plan_validator=plan, combination_validator=combination)
        validator.run(fixture.data, fixture.results)
        return fixture, validator

    def request(self, fixture, settings=None):
        return SupportDesignEditRequest(support_design_baseline(fixture.data, fixture.results),
            settings or rename_support_form(fixture.data.support_design_settings, "T1", "ST-A"), {})

    def test_current_verdicts_proof_and_all_history_survive_without_evaluation(self):
        for state in ("passed", "failed", "incomplete", "pending"):
            with self.subTest(state=state):
                fixture, _validator = self.make(state)
                before = copy.deepcopy(fixture.results)
                with patch.object(support, "validate_support_layout", side_effect=AssertionError("evaluated")), \
                     patch.object(support, "evaluate_single_support", side_effect=AssertionError("searched")):
                    prepared = SupportDesignEditing().prepare(fixture.data, fixture.results, self.request(fixture))
                    self.assertTrue(ensure_validation_fresh(prepared.project_data, prepared.project_results))
                    prepared.project_results.refresh_history_projection(prepared.project_data)
                current = prepared.project_results
                self.assertTrue(prepared.changed)
                self.assertFalse(prepared.has_result_effects)
                self.assertEqual(fixture.data.struts, prepared.project_data.struts)
                self.assertEqual(current.plan_records, before.plan_records)
                self.assertEqual(current.batches, before.batches)
                self.assertEqual(current.selected_plan_ids, before.selected_plan_ids)
                self.assertEqual(current.last_calculated_time, before.last_calculated_time)
                expected = before.current_validation
                expected["proof"] = validation_proof(prepared.project_data, current.enable_history())
                self.assertEqual(current.current_validation, expected)
                self.assertEqual(fixture.results, before)

    def test_missing_or_stale_proof_never_revalidates_green(self):
        for change in ("missing", "input_signature", "plan_signatures", "selection_signature", "rule_version"):
            with self.subTest(change=change):
                fixture, _validator = self.make()
                value = fixture.results.current_validation
                if change == "missing":
                    value.pop("proof")
                elif change == "plan_signatures":
                    key = next(iter(value["proof"][change]))
                    value["proof"][change][key] = "old"
                else:
                    value["proof"][change] = "old"
                fixture.results.enable_history().replace_validation(value)
                prepared = SupportDesignEditing().prepare(fixture.data, fixture.results, self.request(fixture))
                self.assertEqual(prepared.project_results.current_validation["combination"]["state"], "pending")
                self.assertTrue(all(v["state"] == "pending" for v in prepared.project_results.current_validation["plans"].values()))

    def test_changed_material_membership_catalog_or_geometry_is_not_a_pure_rename(self):
        for mutation in ("material", "assignment", "additional_form", "geometry", "inventory", "zone_name"):
            with self.subTest(mutation=mutation):
                fixture, _validator = self.make()
                after = copy.deepcopy(fixture.data)
                settings = rename_support_form(after.support_design_settings, "T1", "ST-A")
                if mutation == "material":
                    settings = replace(settings, forms=(replace(settings.forms[0], material_spec="乙"),))
                elif mutation == "additional_form":
                    settings = replace(settings, forms=(*settings.forms, SupportForm("extra", "相容名稱", "甲")))
                elif mutation == "assignment":
                    settings = replace(settings, zones=(replace(settings.zones[0], form_id=None),))
                elif mutation == "geometry":
                    after.struts[0]["Length"] = 12000
                elif mutation == "inventory":
                    after.inventory[0]["Qty"] = 7
                elif mutation == "zone_name":
                    settings = replace(settings, zones=(replace(settings.zones[0], name="new-zone"),))
                    for row in after.struts:
                        row["Zoning"] = "new-zone"
                after.support_design_settings = settings
                if mutation in ("material", "assignment"):
                    for row in after.struts:
                        row["material_spec"] = "乙" if mutation == "material" else ""
                changed, statuses = stage_design_result_changes(fixture.data, after, fixture.results)
                self.assertTrue(statuses)
                self.assertEqual(changed.current_validation["combination"]["state"], "pending")
                self.assertEqual(changed.plan_records, fixture.results.plan_records)

    def test_same_material_reference_edge_change_is_still_pending(self):
        fixture, _validator = self.make()
        original = fixture.data.support_design_settings
        original = replace(original, forms=(*original.forms, SupportForm("T2", "同名同材料", "甲")))
        fixture.data.support_design_settings = original
        # Publish a proof for this full catalog, then change which form is referenced.
        validator = ValidateProjectResults(plan_validator=lambda *_: {"state": "passed", "issues": [], "reason": ""},
                                           combination_validator=lambda *_: {"state": "passed", "issues": [], "reason": ""})
        validator.run(fixture.data, fixture.results)
        settings = rename_support_form(original, "T1", "ST-A")
        settings = replace(settings, zones=(replace(settings.zones[0], form_id="T2"),))
        prepared = SupportDesignEditing().prepare(fixture.data, fixture.results, self.request(fixture, settings))
        self.assertTrue(prepared.has_result_effects)
        self.assertEqual(prepared.project_results.current_validation["combination"]["state"], "pending")

    def test_old_validation_worker_and_stale_design_baseline_cannot_commit(self):
        fixture, validator = self.make()
        old_outcome = validator.evaluate(validator.snapshot(fixture.data, fixture.results))
        request = self.request(fixture)
        prepared = SupportDesignEditing().prepare(fixture.data, fixture.results, request)
        before = copy.deepcopy(prepared.project_results)
        self.assertFalse(validator.commit(prepared.project_data, prepared.project_results, old_outcome))
        self.assertEqual(prepared.project_results, before)
        with self.assertRaises(ValueError):
            SupportDesignEditing().prepare(prepared.project_data, prepared.project_results, request)

    def test_main_commit_is_dirty_preserves_cache_and_does_not_schedule_validation(self):
        fixture, _validator = self.make()
        app = transaction_fixtures.ProjectStateTransactionFixture().build_app()
        app.project_data, app._project_results = fixture.data, fixture.results
        memory, candidates = app.solver_memory, app.support_candidate_cache
        self.assertTrue(app._commit_support_design_edit(self.request(fixture)))
        self.assertTrue(app.project_dirty)
        self.assertIs(app.solver_memory, memory)
        self.assertIs(app.support_candidate_cache, candidates)
        app._schedule_result_validation.assert_not_called()
        self.assertTrue(ensure_validation_fresh(app.project_data, app._project_results))

    def test_renaming_back_before_commit_is_no_op_and_preserves_dirty_and_cache(self):
        fixture, _validator = self.make()
        app = transaction_fixtures.ProjectStateTransactionFixture().build_app()
        app.project_data, app._project_results = fixture.data, fixture.results
        before = copy.deepcopy(app._project_results)
        memory, candidates = app.solver_memory, app.support_candidate_cache
        changed = rename_support_form(fixture.settings, "T1", "ST-A")
        restored = rename_support_form(changed, "ST-A", "T1")
        self.assertFalse(app._commit_support_design_edit(self.request(fixture, restored)))
        self.assertFalse(app.project_dirty)
        self.assertEqual(app._project_results, before)
        self.assertIs(app.solver_memory, memory)
        self.assertIs(app.support_candidate_cache, candidates)


if __name__ == "__main__":
    unittest.main()
