"""Reproduce unrelated source-elevation failures using pre-change UI files."""
import importlib.util
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root), str(root / "tests")]
baseline = Path(__file__).with_name("baseline")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, baseline / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


dialog = load("dxf_import._member_filter_baseline_dialog", "dialog.py")
gui = load("member_filter_baseline_gui", "test_dxf_preview_elevation_gui.py")
gui.DXFImportDialog = dialog.DXFImportDialog
suite = unittest.TestSuite(gui.ElevationPreviewGuiTests(name) for name in (
    "test_source_split_rebuilds_canvas_without_old_items_or_list_refresh",
    "test_batch_reintegration_exclusion_cancel_and_failed_edit_refresh_only_adopted_data",
))
with Path(__file__).with_name("baseline_gui.log").open("w", encoding="utf-8") as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
print(f"Baseline GUI: {result.testsRun} tests, {len(result.errors)} errors, "
      f"{len(result.failures)} failures, {len(result.skipped)} skipped")
sys.exit(not result.wasSuccessful())
