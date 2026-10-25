"""Freeze schema 3 fixtures using the original serializer, never current defaults."""
import ast
import copy
from datetime import datetime
import hashlib
import gzip
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace


COMMIT = subprocess.check_output(["git", "rev-parse", "c95d333"]).decode().strip()
DEST = Path("tests/fixtures/schema3_projects")
DEST.mkdir(parents=True, exist_ok=True)


def original(path):
    return subprocess.check_output(["git", "show", f"{COMMIT}:{path}"])


paths = subprocess.check_output([
    "git", "ls-tree", "-r", "-z", "--name-only", COMMIT, "assets/project_cases"
]).decode("utf-8").split("\0")
manifest = {"commit": COMMIT, "original_files": {}}
for path in paths:
    if path.endswith("/project.json"):
        name = "y05.json.gz" if "/Y05" in path else "y29.json.gz"
        raw = original(path)
        (DEST / name).write_bytes(gzip.compress(raw, mtime=0))
        manifest["original_files"][name] = {
            "path": path, "sha256": hashlib.sha256(raw).hexdigest()
        }

data_tree = ast.parse(original("bracing_optimizer/application/project_data.py"))
specs = next(ast.literal_eval(node.value) for node in data_tree.body
             if isinstance(node, ast.Assign) and any(
                 isinstance(target, ast.Name) and target.id == "TABLE_SPECS" for target in node.targets))
result_tree = ast.parse(original("bracing_optimizer/application/project_results.py"))
old_class = next(node for node in result_tree.body if isinstance(node, ast.ClassDef)
                 and node.name == "ProjectResultModel")
methods = [node for node in old_class.body if isinstance(node, ast.FunctionDef)
           and node.name in {"serialize_support_plan", "serialize_result_item", "to_payload"}]
frozen_class = ast.ClassDef(name="OriginalSerializer", bases=[], keywords=[], body=methods,
                            decorator_list=[], type_params=[])
algorithm_tree = ast.parse(original("bracing_optimizer/algorithms/support.py"))
geometry = [node for node in algorithm_tree.body if isinstance(node, ast.FunctionDef)
            and node.name in {"get_jack_center", "get_jack_region_id"}]
module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0),
                         *geometry, frozen_class], type_ignores=[])
original_weight = next(ast.literal_eval(node.value) for node in algorithm_tree.body
                       if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name)
                           and target.id == "SUPPORT_MATERIAL_RATIO_WEIGHT" for target in node.targets))
namespace = {"copy": copy, "datetime": datetime,
             "support": SimpleNamespace(SUPPORT_MATERIAL_RATIO_WEIGHT=original_weight)}
exec(compile(ast.fix_missing_locations(module), f"schema3@{COMMIT}", "exec"), namespace)


def row(table, **values):
    result = {key: copy.deepcopy(specs[table]["defaults"].get(key, ""))
              for key in specs[table]["columns"]}
    result.update(values)
    return result


def plan(identifier, pieces, piles, group=""):
    center = namespace["get_jack_center"](pieces)
    return SimpleNamespace(
        support_id=identifier, pieces=pieces,
        joints=[sum(length for _, length in pieces[:index]) for index in range(1, len(pieces))],
        gap=100, jack_center=center, jack_region_id=namespace["get_jack_region_id"](center, piles),
        score=12.5, valid=True, pile_centers=piles, waler_centers=[1000], reason="",
        breakdown={"joint": 12.5}, material_spec="H400x400", shared_layout_group=group,
    )


walers = [row("walers", WalerID=key, StartX=x, StartY=0, EndX=x, EndY=6000,
              material_spec="H400x400") for key, x in (("W1", 0), ("W2", 10000))]
struts = [row("struts", StrutID=key, FromWaler="W1", ToWaler="W2", StartX=0, StartY=y,
              EndX=10000, EndY=y, material_spec="H400x400", Zoning="original-zone",
              SharedLayoutGroup="G1" if key in {"S2", "S3"} else "", ColumnPositions="3000,7000",
              BeamPositions="1000", TargetJackRegion=4, FromBraceToWalerStartLen=500)
          for key, y in (("S1", 1000), ("S2", 2000), ("S3", 2500), ("S0", 3500), ("SM", 4500))]
pieces = [("steel", 4000), ("jack", 600), ("steel", 5000), ("shim", 300)]
plans = [plan(key, pieces, [3000, 7000], "G1" if key in {"S2", "S3"} else "")
         for key in ("S1", "S2", "S3")]
plans += [plan("S0", [("steel", 9900)], [3000, 7000]),
          plan("SM", [("steel", 3000), ("jack", 700), ("steel", 3000), ("jack", 600),
                       ("steel", 2600)], [3000, 7000])]
solution = SimpleNamespace(plans=plans, total_score=62.5, valid=True, reason="",
                           single_score_total=62.5, min_jack_distance=None)
items = {"old-zone": {"type": "support", "visible": True, "result": solution,
                       "support_visibility": {"S3": False}}}
for index in range(5):
    items[f"W1-方案{index+1}"] = {"type": "waler", "visible": index == 1, "result": {
        "waler_id": "W1", "manual_modified": index == 1, "material_spec": "H400x400",
        "required_length": 6000, "selected_plan": {"segments": [3000, 2500],
        "tail_adjustment": 400, "gap": 100, "steel_length": 5500, "score": 3.5 + index,
        "pieces": [["steel", 3000], ["steel", 2500], ["shim", 400]], "valid": True}}}
serializer = namespace["OriginalSerializer"]()
serializer.result_items = items
serializer.last_calculated_time = "2026-09-28T09:00:00"
payload = {"schema_version": 3, "dxf_asset": None, "dxf_import_state": None,
           "dxf_workflow_status": "NONE", "project_information": {"project_name": "schema3 fixture"},
           "input_data": {"walers": walers, "struts": struts, "braces": [],
                          "inventory": [], "material_specs": [row("material_specs", Usage="圍令", Spec="RC"),
                             row("material_specs", Usage="支撐", Spec="H400x400"),
                             row("material_specs", Usage="圍令", Spec="H400x400")]},
           "result": serializer.to_payload([])}
(DEST / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
conflicts = copy.deepcopy(payload)
next(entry for entry in conflicts["result"]["best_solution"]["result_items"]
     if entry["id"] == "W1-方案1")["visible"] = True
(DEST / "conflicts.json").write_text(json.dumps(conflicts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
manifest["generated_files"] = {name: hashlib.sha256((DEST/name).read_bytes()).hexdigest()
                               for name in ("results.json", "conflicts.json")}
(DEST / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Frozen original projects and original-serializer result fixtures:", COMMIT)
