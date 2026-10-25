"""Read-only reproduction using the saved pre-apply Main/snapshot code."""
import ast
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
from contextlib import ExitStack
from unittest.mock import patch

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
BASE = ROOT / "tmp/add_support_design_zones_and_forms"
saved_main = BASE / "before/main.py"
module = types.ModuleType("_support_design_preapply_main")
module.__file__ = str(ROOT / "main.py")
module.__package__ = ""
sys.modules[module.__name__] = module
exec(compile(saved_main.read_text(encoding="utf-8"), str(saved_main), "exec"), module.__dict__)
module.__file__ = str(saved_main)

import main
import dxf_import.review_workflow as workflow_module

saved_workflow = BASE / "before/dxf_import/review_workflow.py"
tree = ast.parse(saved_workflow.read_text(encoding="utf-8"))
cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "DXFReviewWorkflow")
snapshot = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == "snapshot")
snapshot.decorator_list = []
namespace = dict(vars(workflow_module))
exec(compile(ast.fix_missing_locations(ast.Module(body=[snapshot], type_ignores=[])), str(saved_workflow), "exec"), namespace)

targets = [
    "tests.test_dxf_initial_zoning.ManualZoningIngressTests.test_main_unassigned_supports_show_guidance_without_opening_dialog",
    "tests.test_dxf_waler_contact_adjustment.WalerContactAdjustmentTests.test_manual_endpoint_conversion_outside_baseline_is_atomic",
    "tests.test_engineering_edit_gui.EngineeringEditGuiTests.test_partial_hidden_manual_and_running_runtime_commit_refreshes_ui",
    "tests.test_interface_presentation.InterfacePresentationTests",
    "tests.test_main_ui_layout.MainUILayoutTests",
    "tests.test_project_state_transactions.CommitSurfaceTests.test_main_commit_targets_have_no_tk_trace",
]
for problem in json.loads((BASE / "full_summary.json").read_text(encoding="utf-8"))["problems"]:
    target = problem["id"]
    if not any(target == existing or target.startswith(existing + ".") for existing in targets):
        targets.append(target)
test_modules = {name: importlib.import_module(name) for name in {
    ".".join(target.split(".")[:2]) for target in targets}}
current_main_namespace = dict(vars(main))
records = []
for variant in ("current", "preapply"):
    if variant == "preapply":
        # Use the real main namespace so existing tests' main.* patches keep
        # their original meaning. RESOURCE_DIR is evaluated against the real
        # project path; inspect reads the saved source after initialization.
        exec(compile(saved_main.read_text(encoding="utf-8"), str(saved_main), "exec"), main.__dict__)
        main.__file__ = str(saved_main)
    try:
        with ExitStack() as stack:
            if variant == "preapply":
                stack.enter_context(patch.object(workflow_module.DXFReviewWorkflow, "snapshot", property(namespace["snapshot"])))
            for test_module in test_modules.values():
                if hasattr(test_module, "SupportInputApp"):
                    stack.enter_context(patch.object(test_module, "SupportInputApp", main.SupportInputApp))
            result = unittest.TestResult()
            unittest.defaultTestLoader.loadTestsFromNames(targets).run(result)
            problems = [{"test": case.id(), "kind": kind, "detail": trace.splitlines()[-1][:350]}
                for kind, collection in (("error", result.errors), ("failure", result.failures))
                for case, trace in collection]
            records.append({"variant": variant, "run": result.testsRun,
                "errors": len(result.errors), "failures": len(result.failures), "problems": problems})
    finally:
        main.__dict__.clear()
        main.__dict__.update(current_main_namespace)
current_failures = {item["test"] for item in records[0]["problems"]}
baseline_failures = {item["test"] for item in records[1]["problems"]}
report = {"variants": records, "current_only": sorted(current_failures - baseline_failures),
          "baseline_only": sorted(baseline_failures - current_failures)}
(BASE / "baseline_comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"counts": [{key: record[key] for key in ("variant", "run", "errors", "failures")} for record in records],
                  "current_only": report["current_only"], "baseline_only": report["baseline_only"]}, ensure_ascii=False, indent=2))
