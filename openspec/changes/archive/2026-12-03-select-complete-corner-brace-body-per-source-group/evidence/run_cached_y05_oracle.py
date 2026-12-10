"""Run exact test assertions against the already captured real-pipeline output.

This avoids a second costly DXF workflow. It is an assertion-check run, not a
replacement for the formal repository suite's fresh setUpClass execution.
"""
from pathlib import Path
import gzip
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tests.test_corner_brace_canonical_diagnostics import CurrentY05ThirdFloorDiagnosticBaselineTests
from tests.current_y05_corner_brace_baseline import load_current_y05_corner_brace_baseline

case = CurrentY05ThirdFloorDiagnosticBaselineTests
with gzip.open(EVIDENCE / "after/y05-third-projection.json.gz", "rt", encoding="utf-8") as stream:
    case.actual = json.load(stream)
case.expected = load_current_y05_corner_brace_baseline()
target = EVIDENCE / "tests/stage-g-y05-oracle-cached.txt"
with target.open("w", encoding="utf-8") as stream, patch.object(case, "setUpClass"):
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(case))
summary = {"kind": "cached-real-pipeline-assertion-run", "tests": result.testsRun,
           "failures": len(result.failures), "errors": len(result.errors),
           "skipped": len(result.skipped), "fresh_workflow_rerun": False,
           "passed": result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)}
(EVIDENCE / "tests/stage-g-y05-oracle-cached-summary.json").write_text(
    json.dumps(summary, indent=2) + "\n", encoding="utf-8")
print(json.dumps(summary))
boundary = subprocess.run([sys.executable, "-B", "-m", "unittest",
                           "tests.test_dxf_module_boundaries", "-v"],
                          cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
(EVIDENCE / "tests/stage-g-boundary-rerun.txt").write_bytes(boundary.stdout)
print(json.dumps({"boundary_exit_code": boundary.returncode}))
if not result.wasSuccessful() or boundary.returncode:
    raise SystemExit(1)
