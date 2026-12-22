"""Project required focused outcomes from the same completed formal suite.

No tests are rerun. Skips remain skips and subtest failure blocks are kept
separate from unique test-method outcomes.
"""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

EVIDENCE = Path(__file__).resolve().parent
ROOT = EVIDENCE.parents[3]
REQUIRED = (
    "test_corner_brace_recognition_evidence",
    "test_corner_brace_canonical_core",
    "test_corner_brace_visible_support_geometry",
    "test_corner_brace_visible_body_admission",
    "test_corner_brace_tolerant_support",
    "test_corner_brace_review_compatibility",
    "test_dxf_corner_brace_occluded_recognition",
    "test_dxf_corner_brace_end_plate_ownership",
    "test_corner_brace_canonical_diagnostics",
    "test_dxf_module_boundaries",
)
NEW = (
    "test_corner_brace_body_group_selection",
    "test_corner_brace_body_ranking",
    "test_corner_brace_active_body_view",
    "test_corner_brace_body_disposition",
    "test_corner_brace_body_selection_activation",
)
ADDITIONAL = ("test_corner_brace_route_activation",)
PRIORITY = {"passed": 0, "skipped": 1, "expected_failure": 2,
            "unexpected_success": 3, "failure": 4, "error": 5}


def normalized_test(value):
    # Error holders are recorded explicitly by unittest and are not methods.
    return value.removeprefix("tests.")


def module_of(value):
    value = normalized_test(value)
    holder = re.search(r"\((tests\.)?(test[^()]*)\)", value)
    if holder:
        value = holder.group(2)
    return value.split(".", 1)[0]


def main():
    source = EVIDENCE / "tests/full-suite-formal-summary.json"
    if not source.exists():
        raise SystemExit("The completed formal-suite summary is not available yet.")
    suite = json.loads(source.read_text(encoding="utf-8"))
    modules = set(REQUIRED + NEW + ADDITIONAL)
    cases = [dict(row, test=normalized_test(row["test"]))
             for row in suite["cases"] if module_of(row["test"]) in modules]
    outcomes = {}
    for row in cases:
        parent = row["test"]
        if parent not in outcomes or PRIORITY[row["result"]] > PRIORITY[outcomes[parent]]:
            outcomes[parent] = row["result"]
    per_module = {}
    for module in REQUIRED + NEW + ADDITIONAL:
        rows = [row for row in cases if module_of(row["test"]) == module]
        selected = {key: outcome for key, outcome in outcomes.items() if module_of(key) == module}
        per_module[module] = {
            "group": "required_7.2" if module in REQUIRED else "new_change" if module in NEW else "additional_compatibility",
            "unique_outcome_entries": len(selected),
            "result_counts": dict(Counter(selected.values())),
            "failure_blocks": sum(row["result"] == "failure" for row in rows),
            "error_blocks": sum(row["result"] == "error" for row in rows),
            "explicit_error_holders": [key for key in selected if key.startswith(("setUp", "tearDown"))],
            "test_outcomes": selected,
        }
    missing = [module for module in REQUIRED + NEW if not per_module[module]["unique_outcome_entries"]]
    grouped = {}
    for group in ("required_7.2", "new_change", "additional_compatibility"):
        selected = {key: outcome for key, outcome in outcomes.items()
                    if per_module[module_of(key)]["group"] == group}
        grouped[group] = {"unique_outcome_entries": len(selected),
                          "result_counts": dict(Counter(selected.values()))}
    result = {
        "evidence_kind": "projection_of_same_completed_formal_repository_suite",
        "new_test_execution": False,
        "source_summary": str(source.relative_to(ROOT)),
        "source_summary_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "suite_captured_utc": suite["captured_utc"],
        "suite_elapsed_seconds": suite["elapsed_seconds"],
        "source_snapshot": "tests/full-suite-source-snapshot.json (pre-G4-metadata snapshot)",
        "missing_required_modules": missing,
        "all_required_modules_present": not missing,
        "grouped_results": grouped,
        "modules": per_module,
        "cases": cases,
        "counting_note": "Skips are never passed. Subtest blocks retain their own evidence but share one parent outcome. Error holders are separately listed.",
    }
    target = EVIDENCE / "tests/required-focused-final-projection.json"
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (EVIDENCE / "tests/required-focused-final-test-identities.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("group", "module", "test_identity", "outcome"))
        for test, outcome in sorted(outcomes.items()):
            module = module_of(test)
            writer.writerow((per_module[module]["group"], module, "tests." + test, outcome))
    print(json.dumps({"all_required_modules_present": not missing, "grouped_results": grouped}))


if __name__ == "__main__":
    main()
