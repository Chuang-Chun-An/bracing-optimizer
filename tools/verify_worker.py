"""Run one test module (or selected tests) and write per-test results as JSON.

Used as a subprocess by ``tools.verify``. It is invoked by file path so that
it works even when the test root is an exported clean checkout that does not
contain this file.

Usage::

    python tools/verify_worker.py --root <repo> --tests-dir <dir> --out <json> TARGET [TARGET ...]

Each TARGET is a module name (``test_x``), a class (``test_x.Cls``) or a test
(``test_x.Cls.test_y``). Targets are run one after another in this process.
Exit code: 0 when the JSON was written and every test passed, 1 when the JSON
was written and something failed. Any other exit (or a missing JSON) means the
worker itself crashed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
import unittest
from pathlib import Path
from typing import Any

PASSED = "passed"
FAILURE = "failure"
ERROR = "error"
SKIPPED = "skipped"
EXPECTED_FAILURE = "expected_failure"
UNEXPECTED_SUCCESS = "unexpected_success"
FAILED_OUTCOMES = frozenset({FAILURE, ERROR, UNEXPECTED_SUCCESS})

_DETAIL_LIMIT = 4000
_LOADER_FAILURE_PREFIX = "unittest.loader._FailedTest."


class _RecordingResult(unittest.TestResult):
    """TestResult that records one outcome per test id."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict[str, Any]] = []
        self._started: dict[str, float] = {}

    def startTest(self, test: unittest.TestCase) -> None:  # noqa: N802
        super().startTest(test)
        self._started[test.id()] = time.perf_counter()

    def _record(self, test: Any, outcome: str, detail: str = "") -> None:
        test_id = test.id() if hasattr(test, "id") else str(test)
        started = self._started.pop(test_id, None)
        duration = time.perf_counter() - started if started is not None else 0.0
        self.records.append(
            {
                "id": test_id,
                "outcome": outcome,
                "duration": round(duration, 3),
                "detail": detail[-_DETAIL_LIMIT:],
            }
        )

    def addSuccess(self, test: unittest.TestCase) -> None:  # noqa: N802
        super().addSuccess(test)
        self._record(test, PASSED)

    def addFailure(self, test: unittest.TestCase, err: Any) -> None:  # noqa: N802
        super().addFailure(test, err)
        self._record(test, FAILURE, self._exc_info_to_string(err, test))

    def addError(self, test: Any, err: Any) -> None:  # noqa: N802
        super().addError(test, err)
        # setUpClass/setUpModule errors arrive as _ErrorHolder whose id() is a
        # description such as "setUpClass (test_x.Cls)"; keep it verbatim.
        self._record(test, ERROR, self._exc_info_to_string(err, test))

    def addSkip(self, test: unittest.TestCase, reason: str) -> None:  # noqa: N802
        super().addSkip(test, reason)
        self._record(test, SKIPPED, reason)

    def addExpectedFailure(self, test: unittest.TestCase, err: Any) -> None:  # noqa: N802
        super().addExpectedFailure(test, err)
        self._record(test, EXPECTED_FAILURE)

    def addUnexpectedSuccess(self, test: unittest.TestCase) -> None:  # noqa: N802
        super().addUnexpectedSuccess(test)
        self._record(test, UNEXPECTED_SUCCESS)

    def addSubTest(self, test: Any, subtest: Any, err: Any) -> None:  # noqa: N802
        super().addSubTest(test, subtest, err)
        if err is not None:
            outcome = FAILURE if issubclass(err[0], test.failureException) else ERROR
            self.records.append(
                {
                    "id": test.id(),
                    "outcome": outcome,
                    "duration": 0.0,
                    "detail": (str(subtest) + "\n" + self._exc_info_to_string(err, test))[-_DETAIL_LIMIT:],
                }
            )


def _merge_subtest_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse records so each test id appears once; failed wins over passed."""
    merged: dict[str, dict[str, Any]] = {}
    for record in records:
        current = merged.get(record["id"])
        if current is None or (record["outcome"] in FAILED_OUTCOMES and current["outcome"] not in FAILED_OUTCOMES):
            if current is not None:
                record = {**record, "duration": max(record["duration"], current["duration"])}
            merged[record["id"]] = record
    return list(merged.values())


def run_targets(targets: list[str]) -> dict[str, Any]:
    """Load and run each target in order; return the JSON-ready payload."""
    loader = unittest.TestLoader()
    all_records: list[dict[str, Any]] = []
    load_errors: list[dict[str, str]] = []
    started = time.perf_counter()
    for target in targets:
        try:
            suite = loader.loadTestsFromName(target)
        except Exception:  # noqa: BLE001 - any import failure is a load error
            load_errors.append({"target": target, "detail": traceback.format_exc()[-_DETAIL_LIMIT:]})
            continue
        result = _RecordingResult()
        suite.run(result)
        for record in _merge_subtest_records(result.records):
            if record["id"].startswith(_LOADER_FAILURE_PREFIX):
                load_errors.append({"target": target, "detail": record["detail"]})
            else:
                all_records.append(record)
    return {
        "targets": targets,
        "tests": all_records,
        "load_errors": load_errors,
        "duration": round(time.perf_counter() - started, 3),
    }


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="repository (or clean export) root")
    parser.add_argument("--tests-dir", required=True, help="directory containing test_*.py")
    parser.add_argument("--out", required=True, help="path of the JSON result to write")
    parser.add_argument("targets", nargs="+")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    root = str(Path(args.root).resolve())
    tests_dir = str(Path(args.tests_dir).resolve())
    os.chdir(root)
    # Same import layout as `python -m unittest discover -s tests` from root:
    # test modules import each other both as `test_x` and as `tests.test_x`.
    for path in (root, tests_dir):
        if path in sys.path:
            sys.path.remove(path)
    sys.path[:0] = [tests_dir, root]
    payload = run_targets(args.targets)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".part")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, out)
    failed = payload["load_errors"] or any(r["outcome"] in FAILED_OUTCOMES for r in payload["tests"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
