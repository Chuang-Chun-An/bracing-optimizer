"""Reproduce this maintenance change's test evidence from the repo root."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
sys.dont_write_bytecode = True


def main() -> int:
    group, *names = sys.argv[1:]
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        suite = unittest.defaultTestLoader.loadTestsFromNames(names)
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    (OUT / f"{group}.log").write_text(stream.getvalue(), encoding="utf-8")
    summary = {
        "command": [sys.executable, "-B", str(Path(__file__).resolve()), group, *names],
        "test_names": names,
        "tests_run": result.testsRun,
        "passed": result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped),
        "failures": [case.id() for case, _ in result.failures],
        "errors": [case.id() for case, _ in result.errors],
        "skipped": [{"test": case.id(), "reason": reason} for case, reason in result.skipped],
        "returncode": 0 if result.wasSuccessful() else 1,
    }
    (OUT / f"{group}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=True))
    return summary["returncode"]


if __name__ == "__main__":
    raise SystemExit(main())
