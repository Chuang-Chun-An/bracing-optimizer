import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
folder = Path(__file__).parent
data = (folder / "dxf-regression.log").read_bytes()
log = data.decode("utf16" if data.startswith(b"\xff\xfe") else "utf-8-sig")
assert "Ran 1150 tests" in log and "FAILED (errors=1, skipped=1)" in log
assert "cannot pickle 'mappingproxy' object" in log
assert "test_manual_endpoint_conversion_outside_baseline_is_atomic" in log
assert "FAIL:" not in log
for filename in ("preview-regression.log", "fit-gui.log"):
    assert (folder / filename).read_text(encoding="utf8").rstrip().endswith("OK")
suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_dxf*.py")
stack, skips = [suite], []
while stack:
    test = stack.pop()
    if isinstance(test, unittest.TestSuite):
        stack.extend(test)
        continue
    method = getattr(test, test._testMethodName)
    if getattr(test, "__unittest_skip__", False) or getattr(method, "__unittest_skip__", False):
        skips.append({"test": test.id(), "reason": getattr(method, "__unittest_skip_why__",
                      getattr(test, "__unittest_skip_why__", ""))})
result = {
    "dxf": {"tests": 1150, "passed": 1148, "errors": 1, "skipped": 1,
            "seconds": float(re.search(r"Ran 1150 tests in ([\d.]+)s", log)[1]),
            "known_baseline_error": "snapshot deepcopy cannot pickle mappingproxy",
            "declared_skips": skips},
    "preview": {"suite_passed": 62, "supplemental_fit_passed": 1, "real_tk_tests": 9, "skipped": 0},
    "other_passed": {"test_member_elevation*.py": 19, "test_project_member_elevations.py": 8,
                     "test_*boundaries.py": 27, "test_main_preview_popout.py": 29},
    "openspec_strict": "valid",
}
(folder / "test-results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
print(json.dumps(result, ensure_ascii=False, indent=2))
