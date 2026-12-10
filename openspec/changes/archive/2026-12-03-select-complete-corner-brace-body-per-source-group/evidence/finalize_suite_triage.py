"""Derive the final, evidence-backed A/B/C/D ledger without running tests."""
from __future__ import annotations

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

from triage_formal_suite import ARCHIVE, blocks, identity, read_text

E = Path(__file__).resolve().parent
ROOT = E.parents[3]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def key(case):
    return identity(case["test"]), identity(case.get("subtest", ""))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def last_point(trace):
    frames = re.findall(r'File "([^"]+)", line (\d+), in ([^\n]+)', trace)
    filename, line, function = frames[-1]
    return {"file": filename.replace("\\", "/").split("/support_distribution_uv/")[-1],
            "line": int(line), "function": function}


def exception_tail(trace):
    matches = list(re.finditer(r"^[A-Za-z_][\w.]*(?:Error|Exception|Failure|Warning)(?::|$)", trace, re.MULTILINE))
    assert matches
    return trace[matches[-1].start():].strip()


def main():
    full = load(E / "tests/full-suite-formal-summary.json")
    failed = [c for c in full["cases"] if c["result"] in ("failure", "error")]
    control = load(E / "tests/remaining-pre-b2-control-summary.json")
    isolated = load(E / "tests/remaining-pre-b2-control-isolation.json")
    control_by_key = {key(c): c for c in control["cases"] if c["result"] in ("failure", "error")}
    assert len(control_by_key) == 21 and isolated["source_unchanged_during_run"]
    with (E / "tests/formal-suite-triage/remaining-failures-comparison.csv").open(encoding="utf-8", newline="") as f:
        historical = list(csv.DictReader(f))
    assert len(failed) == len(historical) == 41
    current_blocks = blocks(read_text(E / "tests/full-suite-formal.txt"))
    old_blocks = blocks(read_text(ARCHIVE / "full-suite-formal-environment.txt"))
    assert len(current_blocks) == 41 and len(old_blocks) == 40
    historical_by_key = {(r["kind"], r["test_identity"], r["subtest"]): r for r in historical}
    current_by_key = {(r["kind"], r["test_identity"], r["subtest"]): r for r in current_blocks}
    manifest = load(E / "before/source-asset-reference-manifest.json")["files"]
    source_checks = {}
    for name in ("main.py", "tests/test_support_jack_settings_gui.py",
                 "tests/test_engineering_input_change_impact.py", "tests/test_engineering_result_changes.py"):
        source_checks[name] = {"before": manifest[name]["sha256"], "current": digest(ROOT / name)}
        assert source_checks[name]["before"] == source_checks[name]["current"]
    backups = {name: {"before": value["sha256"], "current": digest(ROOT / name)}
               for name, value in manifest.items() if name.startswith("assets/sample_dxf/") and name.endswith(".bak")}
    assert len(backups) == 2 and all(v["before"] == v["current"] for v in backups.values())
    results, comparisons = [], []
    for index, case in enumerate(failed, 1):
        test, subtest = key(case)
        short_subtest = subtest.removeprefix(test).strip()
        lookup = ("FAIL" if case["result"] == "failure" else "ERROR", test, short_subtest)
        hist, block = historical_by_key[lookup], current_by_key[lookup]
        assert test == hist["test_identity"] == block["test_identity"]
        point = last_point(case["traceback"])
        current_key = key(case)
        match = control_by_key.get(current_key)
        exact_control = bool(match and case["traceback"] == match["traceback"])
        calls = sum(isolated["body_selection_calls_by_test"].get("tests." + test, {}).values())
        category, status = "B", "existing_non_B2_failure"
        evidence = "tests/formal-suite-triage/remaining-failures-comparison.csv; " + str(ARCHIVE.relative_to(ROOT) / "full-suite-formal-environment.txt")
        reason = "Archived formal-GUI test/subtest, project failure file/line/function, exception type and complete exception tail are identical."
        if "ReplaySubjectIsolationTests.test_dispositions_are_immutable" in test:
            category, status = "D", "approved_contract_oracle_corrected_and_rerun"
            evidence = "replay-oracle-contract-review.md; tests/replay-oracle-final-summary.json"
            rerun = load(E / "tests/replay-oracle-final-summary.json")
            assert rerun["tests_run"] == 17 and rerun["successful"]
            reason = "G4 explicitly permits the private inert Body-disposition runtime field; the old generic substring prohibition conflicted with that contract. Precise Replay non-persistence and actual serializer assertions were strengthened; 17/17 formal GUI rerun passed. The original suite failure remains recorded."
        elif "test_w3_exclusion_and_restore" in test:
            evidence = "tests/w3-pre-b2-control-comparison.json; tests/w3-pre-b2-control-lifecycle.json.gz; independent-w3-control-review.md"
            w3 = load(E / "tests/w3-pre-b2-control-comparison.json")
            assert w3["same_complete_traceback"] and w3["proved_same_non_b2_failure"]
            reason = "B2-off real-GUI execution reaches the same restore assertion and reproduces the entire traceback byte-for-byte. Removed 2 / added 40 BODY_UNRESOLVED facts (38 additional protected roots); original source/authority/routes and producer payloads are retained in the lifecycle ledger. Historical same ID alone was not used."
        elif "test_sample_dxf_sources_are_an_exact_readable_allowlist" in test:
            category, status = "C", "preexisting_asset_directory_state"
            assert match and calls == 0
            assert last_point(match["traceback"]) == point
            evidence = "tests/remaining-pre-b2-control-summary.json; tests/remaining-pre-b2-control-isolation.json; before/source-asset-reference-manifest.json; independent-triage-review.md"
            reason = "The same 5-expected / 7-actual allowlist assertion fails with B2 disabled and zero Body-selection calls. The independent review verifies the entire actual file set and hashes equal Before (including two .dxf.bak files and the fourth-floor asset; expected Y29_test.dxf is absent). Set repr order varies with the fresh process hash seed, so the full traceback is not claimed identical."
        elif "test_fourth_asset_without_waler_inserts_keeps_all_existing_results" in test:
            category, status = "C", "preexisting_asset_layer_mapping_mismatch"
            assert exact_control and calls == 0
            evidence = "tests/remaining-pre-b2-control-summary.json; tests/remaining-pre-b2-control-isolation.json; before/source-asset-reference-manifest.json"
            reason = "The actual fourth DXF exists, but the test supplies ES-DW in its role map while that layer is absent from that asset. Importer's strict selected-layer guard rejects it before Body selection; B2-off reproduces the complete traceback with zero calls. This is not a missing-file or Tcl initialization failure."
        elif "test_narrow_detail_keeps_pending_summary_and_bottom_actions_reachable" in test:
            assert match and calls == 0
            assert point["line"] == 154 and "509 not less than or equal to 458" in case["traceback"]
            prior = next(c for c in old_blocks if c["test_identity"] == test)
            assert prior["first_project_failure_point"] == point
            assert "AssertionError: 509 not less than or equal to 458" in prior["body"]
            assert "line 166" in match["traceback"] and "0 is not true" in match["traceback"]
            evidence = "tests/remaining-pre-b2-control-summary.json; tests/remaining-pre-b2-control-isolation.json; tests/final-failure-control-comparison.json; independent-triage-review.md; " + str(ARCHIVE.relative_to(ROOT) / "full-suite-formal-environment.txt")
            reason = "The archived raw formal-GUI log has the exact current first assertion L154 / 509<=458. The independent B2-off GUI rerun instead reaches L166 and finds a widget unmapped, not an identical payload. This fixture builds real Tk from in-memory project/results without DXF recognition; all relevant GUI/fixture files have identical Before/current hashes and Body-selection calls are zero. It is a preexisting GUI layout/timing failure, not a Tk initialization error."
        elif exact_control:
            evidence = "tests/remaining-pre-b2-control-summary.json; tests/remaining-pre-b2-control-isolation.json"
            reason = "The real-GUI B2-off isolation reproduces the complete traceback byte-for-byte, including subtest, assertion/exception payload and first failure point. Body-selection calls in this case: " + str(calls) + ". Source files were unchanged during the run."
        else:
            assert hist["classification"] == "historical_same_failure_point_and_exception", (test, subtest)
        if match:
            comparisons.append({"test": test, "subtest": subtest, "full_traceback_exact": exact_control,
                                "full_suite_first_point": point, "control_first_point": last_point(match["traceback"]),
                                "body_selection_calls": calls, "classification": category})
        results.append({"block": index, "kind": case["result"], "test_identity": test,
                        "subtest": subtest, "classification": category, "status": status,
                        "first_failure_point": json.dumps(point, ensure_ascii=False, sort_keys=True),
                        "exception_tail": exception_tail(case["traceback"]),
                        "complete_traceback_sha256": hashlib.sha256(case["traceback"].encode()).hexdigest(),
                        "b2_off_complete_traceback_exact": exact_control if match else "not_this_control",
                        "reason": reason, "evidence": evidence,
                        "original_suite_failure_preserved": True})
    counts = Counter(r["classification"] for r in results)
    unique = {c: len({r["test_identity"] for r in results if r["classification"] == c}) for c in "ABCD"}
    assert counts == {"B": 38, "C": 2, "D": 1} and unique == {"A": 0, "B": 31, "C": 2, "D": 1}
    assert len(comparisons) == 21 and sum(c["full_traceback_exact"] for c in comparisons) == 19
    out = E / "tests"
    with (out / "remaining-failures-triage.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    control_summary = {"control_methods": control["tests_run"], "control_failure_blocks": control["failure_blocks"],
                       "control_error_blocks": control["error_blocks"], "compared_blocks": len(comparisons),
                       "complete_traceback_exact_blocks": 19, "nonexact_blocks": 2,
                       "real_gui": control["gui"], "source_unchanged_during_control": True,
                       "gui_source_before_current_sha256": source_checks, "existing_asset_backups_sha256": backups,
                       "comparisons": comparisons, "does_not_rewrite_formal_suite_results": True}
    (out / "final-failure-control-comparison.json").write_text(json.dumps(control_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {"full_suite_tests": full["tests_run"], "full_suite_result_counts": full["result_counts"],
               "full_suite_failure_blocks": full["failure_blocks"], "full_suite_error_blocks": full["error_blocks"],
               "raw_block_count": len(results), "unique_failed_error_methods": len({r["test_identity"] for r in results}),
               "classifications_by_block": {c: counts[c] for c in "ABCD"}, "classifications_by_unique_method": unique,
               "B2_new_regressions": 0, "remaining_unclassified_blocks": 0,
               "D_oracle_rerun_passed": 17, "full_suite_all_green": False,
               "full_suite_source_boundary": "Pre-G4 shared-source-audit metadata and pre-Replay oracle correction. The narrow post-suite metadata/oracle checks are separate evidence, not a full-suite rerun.",
               "evidence": ["tests/full-suite-formal-summary.json", "tests/final-failure-control-comparison.json",
                            "tests/w3-pre-b2-control-comparison.json", "replay-oracle-contract-review.md",
                            "tests/required-focused-final-projection.json"],
               "input_sha256": {str(p.relative_to(E)): digest(p) for p in (E / "tests/full-suite-formal-summary.json", E / "tests/remaining-pre-b2-control-summary.json", E / "tests/remaining-pre-b2-control-isolation.json")}}
    (out / "remaining-failures-triage-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "input_sha256"}, ensure_ascii=True))


if __name__ == "__main__":
    main()
