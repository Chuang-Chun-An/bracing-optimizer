"""Run focused or full unittest checks with a UTF-8 evidence log."""
import json
from pathlib import Path
import sys
import time
import unittest

sys.path.insert(0, str(Path.cwd()))
full = "--full" in sys.argv
patterns = ["test_*.py"] if full else [
    "test_schema3_project_loading.py", "test_project_persistence.py", "test_project_service.py",
    "test_project_state_transactions.py", "test_result_history_contract.py",
    "test_result_history_legacy_fixtures.py", "test_project_member_elevations.py",
    "test_application_domain_boundaries.py", "test_dxf_module_boundaries.py",
    "test_result_history_delivery.py", "test_excel_result_export.py", "test_dxf_result_export.py",
    "test_dxf_export_validation.py", "test_project_navigation_guard.py",
]
suite = unittest.TestSuite(unittest.defaultTestLoader.discover("tests", pattern=pattern)
                           for pattern in patterns)
destination = Path("tmp/schema3_project_loading") / ("full.log" if full else "focused.log")
start = time.monotonic()
with destination.open("w", encoding="utf-8") as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
summary = {"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
           "skipped": len(result.skipped), "seconds": round(time.monotonic()-start, 3),
           "successful": result.wasSuccessful(), "log": str(destination)}
destination.with_suffix(".json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
print(json.dumps(summary))
raise SystemExit(0 if result.wasSuccessful() else 1)
