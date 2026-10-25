"""Index the reviewed spec scenarios to actual implementation/tests."""
import ast
import json
from pathlib import Path

root = Path.cwd()
change = root / "openspec/changes/add-single-support-reoptimization"
prefix = "bracing_optimizer/"
input_path = prefix + "application/single_support_input.py"
search_path = prefix + "application/optimize_single_support.py"
adopt_path = prefix + "application/single_support_adoption.py"
dialog_path = prefix + "presentation/dialogs/single_support_solver_dialog.py"
registry_path = prefix + "application/solver_operation_registry.py"

def test(module, name):
    return f"tests/test_{module}.py::test_{name}"

def I(name): return test("single_support_input", name)
def S(name): return test("optimize_single_support", name)
def A(name): return test("single_support_adoption", name)
def D(name): return test("single_support_dialog", name)

coverage = [
    (["main.py", input_path, dialog_path], [
        D("existing_group_entry_then_partial_reoptimization_save_open_and_exports"),
        D("toolbar_only_in_engineering_struts"),
        D("entry_requires_container_choice_and_rejects_duplicate_checked_neighbor"),
        A("missing_target_is_added_checked_and_partial_stays_unavailable"),
        I("target_can_be_missing_or_unchecked_and_other_zone_is_excluded"),
        D("shared_unit_preview_and_adoption_preserve_each_lane_visibility"),
        I("row_reordering_does_not_change_context_and_no_result_is_rejected")]),
    ([search_path, prefix + "application/support_candidate_pool.py"], [
        S("retention_precedes_neighbor_filter_and_does_not_read_candidate_101"),
        S("required_preflight_and_cancelled_operation_never_commit_cache"),
        S("shared_intersection_and_anchor_lane_score")]),
    ([search_path, prefix + "algorithms/support.py", prefix + "domain/support_projection_numeric.py"], [
        S("certified_threshold_and_all_physical_pairs_without_region_filter"),
        I("two_sides_and_no_external_checked_units"),
        S("certified_threshold_and_all_physical_pairs_without_region_filter"),
        S("numeric_unresolved_is_an_operation_failure_not_zero_options")]),
    ([search_path], [S("ordering_deduplicates_full_order_and_accepts_original"),
                    S("ordering_deduplicates_full_order_and_accepts_original"),
                    S("shared_intersection_and_anchor_lane_score")]),
    ([search_path, dialog_path], [S("exactly_zero_one_three_and_five_options_without_expansion"),
                                S("retention_precedes_neighbor_filter_and_does_not_read_candidate_101")]),
    ([dialog_path, "main.py"], [D("real_worker_preview_and_apply_updates_once"),
                              D("cancel_discards_draft_and_preserves_all_formal_state")]),
    ([input_path, adopt_path, registry_path, "main.py"], [
        A("semantic_changes_reject_and_original_is_unchanged"),
        A("semantic_changes_reject_and_original_is_unchanged"),
        A("atomic_adoption_preserves_unrelated_and_visibility_and_saves_only_full_evidence"),
        D("existing_group_entry_then_partial_reoptimization_save_open_and_exports")]),
    ([adopt_path, "main.py"], [
        A("atomic_adoption_preserves_unrelated_and_visibility_and_saves_only_full_evidence"),
        A("both_missing_shared_members_are_added_in_one_staged_outcome"),
        A("main_noop_keeps_owner_time_dirty_cache_and_skips_projection"),
        D("projection_failure_keeps_complete_commit_and_sets_guard")]),
    ([adopt_path, "main.py"], [A("hidden_intermediate_full_violation_does_not_reject_local_pass"),
                             A("missing_target_is_added_checked_and_partial_stays_unavailable")]),
    ([adopt_path, prefix + "application/project_results.py", "main.py"], [
        A("save_open_preserves_only_adopted_layout_without_evaluating"),
        A("save_open_preserves_only_adopted_layout_without_evaluating"),
        "tests/test_support_projected_spacing.py::test_real_v1_snapshots_audit_and_roundtrip_without_new_geometry",
        D("existing_group_entry_then_partial_reoptimization_save_open_and_exports")]),
    ([input_path], [I("hidden_unit_is_skipped_and_only_nearest_checked_unit_is_selected"),
                   I("two_sides_and_no_external_checked_units"),
                   I("two_sides_and_no_external_checked_units"),
                   I("target_can_be_missing_or_unchecked_and_other_zone_is_excluded"),
                   I("hidden_unit_is_skipped_and_only_nearest_checked_unit_is_selected")]),
    ([input_path, prefix + "application/project_results.py"], [
        I("nearest_duplicate_checked_sources_block_but_far_duplicates_do_not"),
        I("nearest_duplicate_checked_sources_block_but_far_duplicates_do_not")]),
    ([input_path, search_path], [
        I("shared_target_is_whole_but_neighbor_only_projects_checked_lane"),
        I("inconsistent_checked_shared_layout_is_rejected"),
        I("zero_jack_stops_at_nearest_checked_unit_and_bad_facts_are_rejected"),
        I("zero_jack_stops_at_nearest_checked_unit_and_bad_facts_are_rejected")]),
]

requirements = []
for path in sorted((change / "specs").glob("*/spec.md")):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### Requirement: "):
            requirements.append({"spec": str(path.relative_to(root)), "requirement": line.split(": ", 1)[1],
                                 "scenarios": []})
        elif line.startswith("#### Scenario: "):
            requirements[-1]["scenarios"].append({"scenario": line.split(": ", 1)[1]})
assert len(requirements) == len(coverage)
for requirement, (paths, tests) in zip(requirements, coverage):
    assert len(requirement["scenarios"]) == len(tests), requirement["requirement"]
    requirement["implementation"] = paths
    for path in paths:
        assert (root / path).is_file(), path
    for scenario, reference in zip(requirement["scenarios"], tests):
        path, name = reference.split("::")
        tree = ast.parse((root / path).read_text(encoding="utf-8"))
        node = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name)
        scenario.update(test=reference, line=node.lineno, reviewed=True)
report = {"change": change.name, "requirements": len(requirements),
          "scenarios": sum(len(r["scenarios"]) for r in requirements),
          "coverage": requirements,
          "coherence": {"D1": "Checked selection layered on original full geometry contract",
                        "D2": "Unchanged shared Phase1 helper; retained pool then certified pairs and Top5",
                        "D3": "Runtime-only handles, execution identity, all-cancel predecessor policy",
                        "D4": "Current-state staging, canonical no-op, plain commit then guarded projection",
                        "D5": "Full-zone re-evaluation only for complete coverage; no global search claim",
                        "D6": "No local storage key, schema, export field, migration or rename contract"},
          "acceptance": ["tmp/add_single_support_reoptimization/y1a_acceptance.json",
                         "tmp/add_single_support_reoptimization/y1a_h1_acceptance.json"]}
(change.parent.parent.parent / "tmp/add_single_support_reoptimization/verification.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"requirements": report["requirements"], "scenarios": report["scenarios"]}))
