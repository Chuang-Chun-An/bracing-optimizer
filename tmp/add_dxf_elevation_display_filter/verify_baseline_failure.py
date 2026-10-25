"""Reproduce the unrelated snapshot deepcopy failure with the pre-apply dialog."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import dxf_import  # Initialize package before replacing the dialog module.

spec = importlib.util.spec_from_file_location(
    "dxf_import.dialog", Path(__file__).parent / "baseline/dxf_import/dialog.py")
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
suite = unittest.defaultTestLoader.loadTestsFromName(
    "test_dxf_waler_contact_adjustment.WalerContactAdjustmentTests."
    "test_manual_endpoint_conversion_outside_baseline_is_atomic")
with (Path(__file__).parent / "baseline-known-failure.log").open("w", encoding="utf8") as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
expected = result.testsRun == 1 and not result.failures and len(result.errors) == 1 and (
    "cannot pickle 'mappingproxy' object" in result.errors[0][1])
print("Pre-apply mappingproxy failure reproduced:", expected)
sys.exit(0 if expected else 1)
