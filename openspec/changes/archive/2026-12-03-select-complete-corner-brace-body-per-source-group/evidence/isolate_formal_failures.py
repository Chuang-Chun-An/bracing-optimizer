"""Fresh-process focused failure reproduction with optional B2-off isolation.

Uses the real formal GUI unittest runner. The only isolation is the already
documented unproved-unit route; it does not change source, tests, admissions,
finite geometry, ownership rules or environment initialization.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict, is_dataclass
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def main(args):
    tests = [line.strip() for line in Path(args.tests_file).read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if not tests or any(not name.startswith("tests.test_") for name in tests):
        raise SystemExit("An explicit non-empty tests.test_* identity list is required.")
    runner = module("formal_failure_unittest_runner", EVIDENCE / "run_unittest_verification.py")
    performance = module("formal_failure_isolation_control", EVIDENCE / "measure_performance.py")
    from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
    calls = Counter()
    calls_by_test = {}
    current_test = [None]
    lifecycle = {"operations": [], "captures": []}
    operations = []

    def plain(value):
        if is_dataclass(value):
            return plain(asdict(value))
        if isinstance(value, dict):
            return {str(key): plain(item) for key, item in value.items()}
        if isinstance(value, (tuple, list)):
            return [plain(item) for item in value]
        if isinstance(value, (set, frozenset)):
            return [plain(item) for item in sorted(value, key=repr)]
        return value

    code_files = sorted((ROOT / "dxf_import").glob("*.py"))
    snapshot = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in code_files}
    with ExitStack() as stack:
        stack.enter_context(performance.candidate_pre_b2_control(args.mode == "b2-off"))
        selection = Operation._body_selection

        def observed_selection(deferred, admissions, tolerances):
            calls[deferred.root] += 1
            calls_by_test.setdefault(current_test[0] or "<class setup/teardown>", Counter())[deferred.root] += 1
            return selection(deferred, admissions, tolerances)

        stack.enter_context(patch.object(Operation, "_body_selection", staticmethod(observed_selection)))
        start_test, stop_test = runner.RecordedResult.startTest, runner.RecordedResult.stopTest

        def observed_start(result, test):
            current_test[0] = test.id()
            calls_by_test.setdefault(test.id(), Counter())
            return start_test(result, test)

        def observed_stop(result, test):
            try:
                return stop_test(result, test)
            finally:
                current_test[0] = None

        stack.enter_context(patch.object(runner.RecordedResult, "startTest", observed_start))
        stack.enter_context(patch.object(runner.RecordedResult, "stopTest", observed_stop))
        if args.lifecycle_ledger:
            from tests.corner_brace_diagnostic_comparison import DiagnosticRecorder
            record = Operation.record
            capture = DiagnosticRecorder.capture

            def observed_record(operation, route):
                record(operation, route)
                index = next((i for i, old in enumerate(operations) if old is operation), None)
                if index is None:
                    index = len(operations)
                    operations.append(operation)
                    lifecycle["operations"].append({"operation_index": index, "routes": {}})
                rank = route.body_ranking
                lifecycle["operations"][index]["routes"][route.root] = {
                    "route": route.route, "reasons": plain(route.reasons),
                    "context": plain(route.context), "proof": plain(route.proof),
                    "body_ranking": None if rank is None else {
                        "usable": rank.usable, "ready": rank.ready,
                        "reasons": plain(rank.reasons),
                        "proposed_signatures": plain(rank.proposed_signatures),
                        "active_signatures": plain(rank.active_signatures),
                    },
                    "admissions": len(route.admissions),
                    "formal_host_views": len(route.views),
                }

            def observed_capture(recorder, result):
                item = {"capture_index": len(lifecycle["captures"]),
                        "latest_operation_index": len(operations) - 1,
                        "messages": plain(result.messages),
                        "formal_corner_braces": len(result.corner_braces),
                        "relationships": len(result.corner_brace_relationship_assessments)}
                lifecycle["captures"].append(item)
                try:
                    facts = capture(recorder, result)
                except BaseException as exc:
                    item["capture_error"] = type(exc).__name__ + ": " + str(exc)
                    raise
                item["facts"] = plain(facts)
                return facts

            stack.enter_context(patch.object(Operation, "record", observed_record))
            stack.enter_context(patch.object(DiagnosticRecorder, "capture", observed_capture))
        stack.enter_context(patch.object(sys, "argv", [str(EVIDENCE / "run_unittest_verification.py"),
                                                      args.label, *tests]))
        code = runner.main()
    manifest = {
        "mode": args.mode, "tests": tests, "body_selection_calls_by_root": dict(calls),
        "body_selection_calls_by_test": {key: dict(value) for key, value in calls_by_test.items()},
        "source_files_sha256": snapshot,
        "source_unchanged_during_run": snapshot == {
            str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in code_files},
        "is_historical_source_checkout": False,
        "control_contract": "Only Operation._body_selection supplies an unproved unit plan; original admitted hosts/ownership route are retained. Geometry/admission/terminal/winner rules and real Tk initialization are unchanged.",
        "exit_code": code,
    }
    (EVIDENCE / "tests" / (args.label + "-isolation.json")).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if args.lifecycle_ledger:
        import gzip
        with gzip.open(EVIDENCE / "tests" / (args.label + "-lifecycle.json.gz"), "wt", encoding="utf-8") as stream:
            json.dump(lifecycle, stream, ensure_ascii=True)
    return code


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("current", "b2-off"), required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--tests-file", required=True)
    parser.add_argument("--lifecycle-ledger", action="store_true")
    raise SystemExit(main(parser.parse_args()))
