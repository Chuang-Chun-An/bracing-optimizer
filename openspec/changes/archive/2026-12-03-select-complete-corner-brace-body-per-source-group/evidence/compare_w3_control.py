"""Compare the full current W3 failure with the same real B2-off lifecycle."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent
ROOT = EVIDENCE.parents[3]


def load(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    tests = EVIDENCE / "tests"
    full = load(tests / "full-suite-formal-summary.json")
    control = load(tests / "w3-pre-b2-control-summary.json")
    lifecycle = load(tests / "w3-pre-b2-control-lifecycle.json.gz")
    isolation = load(tests / "w3-pre-b2-control-isolation.json")
    old = next(row for row in full["cases"] if "Y29FirstFloorRecoveredSourceLifecycleTests" in row["test"])
    new = next(row for row in control["cases"] if row["result"] == "failure")
    same_exception = old["traceback"].split("AssertionError", 1)[1] == new["traceback"].split("AssertionError", 1)[1]
    initial, repeated, restored = lifecycle["captures"]

    def key(fact):
        message = fact["message"]
        return json.dumps((message["code"], message["role"], fact["producer"],
                           fact["owner"], fact["physical_subject"]), sort_keys=True)

    def unrelated(capture):
        return {key(fact): fact for fact in capture["facts"]
                if "19C7DB" not in fact["message"]["source_handles"]}

    first, last = unrelated(initial), unrelated(restored)
    removed = [first[k] for k in sorted(first.keys() - last.keys())]
    added = [last[k] for k in sorted(last.keys() - first.keys())]
    added_roots = sorted({handle for fact in added for handle in fact["message"]["source_handles"]})
    removed_roots = sorted({handle for fact in removed for handle in fact["message"]["source_handles"]})
    route_rows = {}
    for handle in added_roots:
        root = "corner_brace:" + handle
        route_rows[root] = {
            "initial": lifecycle["operations"][initial["latest_operation_index"]]["routes"].get(root),
            "restored": lifecycle["operations"][restored["latest_operation_index"]]["routes"].get(root),
            "initial_messages": [fact for fact in initial["facts"] if handle in fact["message"]["source_handles"]],
            "restored_messages": [fact for fact in restored["facts"] if handle in fact["message"]["source_handles"]],
        }
    transitions = Counter()
    for row in route_rows.values():
        a, b = row["initial"], row["restored"]
        transitions[(a["route"], b["route"], a["context"]["authority"], b["context"]["authority"])] += 1
    report = {
        "classification": "B - reproduced independently with B2 source-unit selection disabled",
        "full_suite_original_outcome_preserved": old["result"],
        "control_outcome": new["result"],
        "same_complete_traceback": old["traceback"] == new["traceback"],
        "same_complete_exception_tail": same_exception,
        "first_failure_point": "tests/corner_brace_diagnostic_comparison.py:179 assert_same_engineering_diagnostics",
        "control_tests_run": control["tests_run"],
        "control_seconds": control["elapsed_seconds"],
        "real_gui": control["gui"],
        "source_unchanged_during_control": isolation["source_unchanged_during_run"],
        "b2_off_body_selection_calls": sum(isolation["body_selection_calls_by_root"].values()),
        "lifecycle_operations": len(lifecycle["operations"]),
        "capture_stages": [{"capture": item["capture_index"], "operation": item["latest_operation_index"],
                            "formal": item["formal_corner_braces"], "relationships": item["relationships"],
                            "messages": len(item["messages"])} for item in lifecycle["captures"]],
        "removed_identity_count": len(removed), "added_identity_count": len(added),
        "removed_roots": removed_roots, "added_roots": added_roots,
        "added_beyond_relocated_two": sorted(set(added_roots) - set(removed_roots)),
        "count_correction": "The earlier read-only estimate was 37 added / 35 beyond the relocated two. Actual complete facts contain 40 / 38; the full B2-on and B2-off tracebacks are byte-for-byte identical.",
        "identity_difference_codes": sorted({fact["message"]["code"] for fact in removed + added}),
        "scope_route_transitions": [{"initial_route": key[0], "restored_route": key[1],
                                     "initial_authority": key[2], "restored_authority": key[3], "roots": value}
                                    for key, value in sorted(transitions.items())],
        "per_root_full_scope_producer_owner_payload_and_order": route_rows,
        "removed_facts": removed, "added_facts": added,
        "limits": ["The test remains failed; no assertion was disabled and raw suite counts are unchanged.",
                   "This proves the newly reached W3 failure is not caused by B2 selection; it does not resolve the pre-existing lifecycle diagnostic difference.",
                   "No recognition-policy suffix, cache guard, authority, saved target or asset was altered."],
    }
    report["proved_same_non_b2_failure"] = bool(
        same_exception and report["same_complete_traceback"]
        and report["source_unchanged_during_control"]
        and report["b2_off_body_selection_calls"] > 0
        and len(lifecycle["captures"]) == 3)
    report["input_sha256"] = {
        str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (tests / "full-suite-formal-summary.json", tests / "w3-pre-b2-control-summary.json",
                     tests / "w3-pre-b2-control-lifecycle.json.gz", ROOT / "tests/corner_brace_diagnostic_comparison.py",
                     ROOT / "tests/test_dxf_source_exclusion.py")}
    (tests / "w3-pre-b2-control-comparison.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key not in
                      {"per_root_full_scope_producer_owner_payload_and_order", "removed_facts", "added_facts", "input_sha256"}}))
    if not report["proved_same_non_b2_failure"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
