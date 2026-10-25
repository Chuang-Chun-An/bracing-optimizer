import importlib.abc
import importlib.util
from pathlib import Path
import sys
import unittest
workspace = Path.cwd()
sys.path.insert(0, str(workspace))
before = workspace / "tmp/scope_engineering_result_invalidation/before"
modules = {}
for path in before.rglob("*.py"):
    relative = path.relative_to(before)
    if relative.parts[0] != "tests":
        modules[".".join(relative.with_suffix("").parts)] = path
loaded = []
class BeforeApplyFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in modules:
            loaded.append(fullname)
            return importlib.util.spec_from_file_location(fullname, modules[fullname])
sys.meta_path.insert(0, BeforeApplyFinder())
suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_dxf_waler_contact_adjustment.WalerContactAdjustmentTests.test_manual_endpoint_conversion_outside_baseline_is_atomic")
result = unittest.TextTestRunner(verbosity=2).run(suite)
print("PRE_APPLY_OVERLAY_MODULES", loaded)
print("BASELINE_ERRORS", len(result.errors), "BASELINE_FAILURES", len(result.failures))
raise SystemExit(not result.wasSuccessful())
