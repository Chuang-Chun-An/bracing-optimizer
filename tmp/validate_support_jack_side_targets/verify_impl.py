"""Build the scoped OpenSpec evidence report without importing application code."""
import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANGE = ROOT / "openspec/changes/validate-support-jack-side-targets"
OUT = Path(__file__).parent
S = "tests/test_support_required_joints.py"
V = "tests/test_project_validation_rules.py"
M = "tests/test_main_project_validation.py"
I = "tests/test_optimize_single_support.py"

SCENARIO_TESTS = {
    "support-required-joints": [
        [(V, "test_screenshot_is_a_located_read_only_basic_error_without_search")],
        [(S, "test_single_jack_direction_table_and_screenshot")],
        [(S, "test_single_jack_direction_table_and_screenshot")],
        [(S, "test_two_jacks_use_at_least_one_match_in_both_directions"), (V, "test_two_jacks_at_least_one_match_and_repeated_targets_are_one_error")],
        [(S, "test_two_jacks_use_at_least_one_match_in_both_directions")],
        [(S, "test_slots_are_independent_and_different_targets_can_satisfy_them")],
        [(S, "test_slots_are_independent_and_different_targets_can_satisfy_them")],
        [(S, "test_single_jack_direction_table_and_screenshot")],
        [(V, "test_nonexistent_targets_remain_preparation_only_but_do_not_hide_existing_ones")],
        [(S, "test_only_existing_targets_count_and_empty_set_is_not_a_conflict")],
        [(V, "test_shared_union_owns_the_region_and_each_lane_keeps_own_slots"), (V, "test_ordinary_rounding_and_shared_union_match_formal_builder")],
        [(V, "test_shared_union_owns_the_region_and_each_lane_keeps_own_slots")],
        [(S, "test_direct_zone_direction_preflight_blocks_warm_cache_and_shared_partner"), (I, "test_direct_direction_preflight_blocks_warm_cache_for_target_and_partner")],
        [(S, "test_direct_zone_direction_preflight_blocks_warm_cache_and_shared_partner"), (I, "test_direct_direction_preflight_blocks_warm_cache_for_target_and_partner")],
        [(S, "test_direction_conflict_can_save_and_open_with_historical_result_unchanged")],
        [(S, "test_manual_side_uses_actual_region_and_does_not_enforce_target_filter"), (S, "test_other_region_and_no_actual_jack_do_not_create_side_issue")],
    ],
    "main-project-validation": [
        [(V, "test_screenshot_is_a_located_read_only_basic_error_without_search"), (M, "test_direction_error_tags_row_once_preserves_state_and_can_be_fixed")],
        [(V, "test_two_jacks_at_least_one_match_and_repeated_targets_are_one_error")],
        [(V, "test_multiple_conflicts_sort_by_row_and_slot_not_position")],
        [(V, "test_screenshot_is_a_located_read_only_basic_error_without_search")],
        [(V, "test_bad_source_does_not_guess_or_hide_other_ordinary_conflict")],
        [(M, "test_four_solver_entries_reject_same_unrelated_setting_before_snapshot")],
        [(M, "test_public_builders_enforce_full_project_rule_for_other_selected_member")],
        [(M, "test_validation_does_not_apply_jack_or_required_joint_settings"), (M, "test_direction_error_tags_row_once_preserves_state_and_can_be_fixed")],
        [(V, "test_screenshot_is_a_located_read_only_basic_error_without_search"), (M, "test_direction_error_tags_row_once_preserves_state_and_can_be_fixed")],
        [(V, "test_fixing_side_or_clearing_setting_removes_the_direction_error")],
    ],
}

IMPLEMENTATION = {
    "support-required-joints": [
        [("bracing_optimizer/domain/support_required_joints.py", "def validate_required_joint_target_directions"), ("bracing_optimizer/application/project_validation.py", "def _support_direction_contexts")],
        [("bracing_optimizer/algorithms/support.py", "direction_conflicts ="), ("bracing_optimizer/application/optimize_support_zone.py", "direction_failed ="), ("bracing_optimizer/application/optimize_single_support.py", "def preflight_single_support")],
        [("bracing_optimizer/domain/support_required_joints.py", "def evaluate_required_joints"), ("bracing_optimizer/application/project_service.py", "def save_project")],
    ],
    "main-project-validation": [
        [("bracing_optimizer/application/project_validation.py", "for row_index, member, piles")],
        [("bracing_optimizer/application/elevation_validation.py", "def require_valid_project"), ("main.py", "def _open_single_support_solver"), ("bracing_optimizer/application/solver_input_builder.py", "class WalerInputBuilder")],
        [("main.py", "def validate_data"), ("bracing_optimizer/application/project_validation.py", "for row_index, member, piles")],
    ],
}


def reference(path, marker):
    source = (ROOT / path).read_text(encoding="utf-8")
    lines = source.splitlines()
    number = next(i for i, line in enumerate(lines, 1) if marker in line)
    return {"path": path, "line": number, "symbol": marker}


def log_summary(name):
    raw = (OUT / name).read_bytes()
    source = raw.decode("utf-16" if raw.startswith(b"\xff\xfe") else "utf-8", errors="replace")
    match = re.search(r"Ran (\d+) tests? in ([\d.]+)s", source)
    if not match:
        return {"state": "running", "path": str((OUT / name).relative_to(ROOT))}
    end = source[match.end():]
    state = "failed" if "FAILED (" in end else "passed"
    unwrapped = re.sub(r"[\r\n]+", "", source)
    skipped_reasons = [m[1] for m in re.findall(r"\.\.\. skipped ([\"'])(.*?)(?:\1)", unwrapped)]
    return {"state": state, "run": int(match[1]), "seconds": float(match[2]),
            "skipped": int(m[1]) if (m := re.search(r"skipped=(\d+)", end)) else 0,
            "failures": int(m[1]) if (m := re.search(r"failures=(\d+)", end)) else 0,
            "errors": int(m[1]) if (m := re.search(r"errors=(\d+)", end)) else 0,
            "skip_reasons": sorted(set(skipped_reasons)),
            "path": str((OUT / name).relative_to(ROOT))}


report = {"change": CHANGE.name, "requirements": [], "scenarios": [], "issues": []}
for capability, tests_by_scenario in SCENARIO_TESTS.items():
    spec = CHANGE / "specs" / capability / "spec.md"
    text = spec.read_text(encoding="utf-8")
    requirements = re.findall(r"^### Requirement: (.+)$", text, flags=re.M)
    scenarios = re.findall(r"^#### Scenario: (.+)$", text, flags=re.M)
    assert len(requirements) == len(IMPLEMENTATION[capability])
    assert len(scenarios) == len(tests_by_scenario)
    for title, implementations in zip(requirements, IMPLEMENTATION[capability]):
        report["requirements"].append({"capability": capability, "requirement": title,
            "evidence": [reference(*item) for item in implementations]})
    for title, tests in zip(scenarios, tests_by_scenario):
        report["scenarios"].append({"capability": capability, "scenario": title,
            "tests": [reference(path, "def " + method) for path, method in tests]})

baseline = OUT / "before"
for path, symbol in (
    ("bracing_optimizer/domain/support_required_joints.py", "evaluate_required_joints"),
    ("bracing_optimizer/algorithms/support.py", "evaluate_single_support"),
    ("bracing_optimizer/algorithms/support.py", "validate_support_layout"),
):
    def body(file):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        return ast.dump(next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == symbol), include_attributes=False)
    assert body(ROOT / path) == body(baseline / path), (path, symbol)

tasks = (CHANGE / "tasks.md").read_text(encoding="utf-8")
report["completeness"] = {"tasks_total": len(re.findall(r"^- \[[ xX]\] ", tasks, flags=re.M)),
    "tasks_complete": len(re.findall(r"^- \[[xX]\] ", tasks, flags=re.M)),
    "requirements": len(report["requirements"]), "scenarios": len(report["scenarios"])}
report["correctness"] = {"direction": "OR over existing targets in each slot; AND across slots",
    "granularity": "One conflict per slot, preserving target multiplicity",
    "layout_evaluator_and_scoring_ast_unchanged": True}
report["coherence"] = {"D1": "One immutable Domain rule", "D2": "Shared effective-pile projection",
    "D3": "Full-project basic gate plus both automatic preflights", "D4": "No persistence/schema changes"}
report["checks"] = {name: log_summary(name) for name in ("focused-final.log", "boundaries.log", "full.log")}
comparison_logs = ("current-dxf-failure.log", "preapply-dxf-failure.log")
if all((OUT / name).exists() for name in comparison_logs):
    comparison = {name: log_summary(name) for name in comparison_logs}
    known_error = "TypeError: cannot pickle 'mappingproxy' object"
    for name in comparison_logs:
        raw = (OUT / name).read_bytes()
        text = raw.decode("utf-16" if raw.startswith(b"\xff\xfe") else "utf-8", errors="replace")
        assert known_error in text, name
        assert comparison[name]["run"] == 1 and comparison[name]["errors"] == 1
    report["preexisting_failure"] = {
        "test": "test_dxf_waler_contact_adjustment.WalerContactAdjustmentTests.test_manual_endpoint_conversion_outside_baseline_is_atomic",
        "error": known_error,
        "line": "tests/test_dxf_waler_contact_adjustment.py:908",
        "method": "Both current code and scoped preapply production-module snapshots replay the same failure; no live sources were swapped.",
        "logs": comparison,
    }
for name, check in report["checks"].items():
    if check["state"] != "passed":
        report["issues"].append({"severity": "PENDING" if check["state"] == "running" else "WARNING",
            "check": name, "detail": (
                "One unrelated pre-existing DXF mappingproxy error, reproduced using preapply modules. The whole repository suite is not green."
                if name == "full.log" and check.get("errors") == 1 and check.get("failures") == 0 and "preexisting_failure" in report else
                "Inspect test log; compare any failures to scoped preapply baseline.")})
report["environment_limit"] = "Tk initialization and unavailable pre-existing DXF fixtures cause skips; see each log's skip_reasons. No product fallback was added."
manifest = json.loads((OUT / "baseline_manifest.json").read_text(encoding="utf-8"))
report["changed_from_scoped_baseline"] = [path for path, digest in manifest.items()
    if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest]
(OUT / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"completeness": report["completeness"], "checks": report["checks"], "issues": report["issues"]}, ensure_ascii=True))
