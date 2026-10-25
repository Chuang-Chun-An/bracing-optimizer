"""Run actual Y1A Waler search in an isolated output directory."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import logging
from pathlib import Path
import pickle
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_service import (
    ApplyDxfReviewRequest, BuildProjectPayloadRequest, ProjectService,
)
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_input_builder import WalerInputBuilder
from bracing_optimizer.application.optimize_waler_global import OptimizeWalerGlobal, OptimizeWalerGlobalRequest
from bracing_optimizer.application.optimize_waler import OptimizeWaler
from bracing_optimizer.application.plan_editing import WalerPlanEditing
from bracing_optimizer.application.result_lifecycle import validate_lifecycles
from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from bracing_optimizer.infrastructure.inventory_repository import JsonInventoryRepository
from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager, DxfWorkflowStatus, ProjectSerializer
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.review_workflow import DXFReviewWorkflow

OUT = Path(__file__).resolve().parent
SOURCE = ROOT / "assets/sample_dxf/Y1A擋土支撐簡化版.dxf"


def dump(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def prepare():
    logging.getLogger("ezdxf").setLevel(logging.ERROR)
    inventory = JsonInventoryRepository(ROOT / "data/inventory.json").list_items()
    initial = ProjectDataModel(inventory=inventory)
    importer = DXFImporter(SOURCE).read()
    roles_by_label = {label: role for role, label in USAGE_LABELS.items()}
    roles = {layer: roles_by_label[label]
             for layer, label in default_layer_mapping_for_file(SOURCE).items()
             if layer in importer.layer_names}
    session = DXFReviewWorkflow(importer, SOURCE, material_specs=initial.material_specs)
    session.recognize(roles)
    # Fresh DXF recognition uses the application's default elevations; no overrides.
    if not session.result.can_import or session.missing_elevations():
        raise RuntimeError("Y1A recognition has blocking problems or missing elevations; no search started")
    # The normal UI permits completion with nonblocking warnings/unconfirmed rows.
    # Keep those facts; do not manufacture per-member manual confirmations.
    unconfirmed_count = len(session.unconfirmed_formal_review_items())
    service = ProjectService()
    applied = service.stage_dxf_review_apply(ApplyDxfReviewRequest(
        initial, DxfWorkflowStatus.REVIEW, "replace", session.result, session.serialize_review_state(),
    ))
    inputs = WalerInputBuilder.build_all(applied.project_data)
    metadata = {
        "source": str(SOURCE), "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "input_origin": "reconstructed from repository DXF; no saved user Y1A project found",
        "elevation_policy": "fresh-DXF defaults, no overrides", "inventory_source": "data/inventory.json",
        "ratio_targets": {"short": 0.2, "mid": 0.5, "long": 0.3},
        "review_warnings": dict(Counter(message.code for message in session.result.messages)),
        "unconfirmed_review_items_in_input": unconfirmed_count,
        "counts": {name: len(getattr(applied.project_data, name)) for name in ("walers", "struts", "braces")},
        "waler_inputs": [asdict(item) for item in inputs.values()],
    }
    dump("input_report.json", metadata)
    payload = service.build_project_payload(BuildProjectPayloadRequest(
        "Y1A重跑輸入", applied.project_data, applied.project_results,
        applied.workflow_status, applied.dxf_import_state, None,
    ))
    path = OUT / "input_project/project.json"
    manager = DxfAssetManager()
    dump("input_payload.json", payload)
    manager.save_project(path, payload, active_source=manager.runtime_report(SOURCE).active_source, existing_asset=None)
    print("Prepared:", metadata["counts"], flush=True)
    for item in inputs.values():
        print(item.waler_id, "length=", item.total_length, "spec=", item.material_spec,
              "forbidden_points=", len(item.forbidden_points),
              "fractional=", sum(type(value) is float for value in item.forbidden_points), flush=True)
    return applied, inputs, metadata


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--resume-input", action="store_true")
    parser.add_argument("--resume-result", action="store_true")
    args = parser.parse_args()
    started = time.monotonic()
    if args.resume_input or args.resume_result:
        applied = ProjectService().load_project(OUT / "input_project/project.json").hydrated_project
        inputs = WalerInputBuilder.build_all(applied.project_data)
        metadata = json.loads((OUT / "input_report.json").read_text(encoding="utf-8"))
        assert metadata["source_sha256"] == hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        print("Loaded unchanged DXF-derived input project:", metadata["counts"], flush=True)
    else:
        applied, inputs, metadata = prepare()
    if args.prepare_only:
        return
    with (OUT / "solver.log").open("w", encoding="utf-8", buffering=1) as stream:
        def log(*items):
            print(*items, file=stream, flush=True)

        def progress(event):
            print(event.stage, event.message, flush=True)
            dump("progress.json", {"stage": event.stage, "message": event.message,
                                   "elapsed_seconds": round(time.monotonic() - started, 2)})

        class CheckpointingOptimizer:
            def execute(self, request, **kwargs):
                # Delegate every Waler independently to the actual unchanged search.
                local_result = OptimizeWaler().execute(request, **kwargs)
                (OUT / f"local_{request.input.waler_id}.pickle").write_bytes(pickle.dumps(local_result))
                print("Saved actual local candidates:", request.input.waler_id, len(local_result.solutions), flush=True)
                return local_result

        if args.resume_result:
            # Only reads a checkpoint produced by this script in this isolated run.
            result = pickle.loads((OUT / "global_result.pickle").read_bytes())
        else:
            result = OptimizeWalerGlobal(CheckpointingOptimizer).execute(OptimizeWalerGlobalRequest(
                tuple(inputs.values()), MaterialRatioTargets.normalized(20, 50, 30),
            ), logger=log, on_progress=progress)
            (OUT / "global_result.pickle").write_bytes(pickle.dumps(result))
    diagnostics = result.diagnostics.to_dict()
    dump("global_diagnostics.json", diagnostics)
    if not result.solution.valid:
        dump("result_report.json", {"valid": False, "reason": result.solution.reason,
                                    "elapsed_seconds": time.monotonic() - started})
        raise RuntimeError(result.solution.reason)
    # Real staging followed by adopting the staged reference in the isolated model.
    model = ProjectResultModel()
    staged = model.stage_waler_global_result(result)
    model.result_items = staged.result_items
    model.mark_updated([])
    validate_lifecycles(applied.project_data.to_case_data(), model.to_payload([]))
    editor = WalerPlanEditing(applied.project_data)
    plans = []
    for item in model.result_items.values():
        context = item["result"]
        plan = context["selected_plan"]
        validation = editor.validate(waler_id=context["waler_id"], segments=plan["segments"],
                                     joints=plan["joints"], result=context)
        if not validation["valid"]:
            raise AssertionError(f"Selected plan failed manual evaluator: {context['waler_id']}")
        plans.append({"waler_id": context["waler_id"], "segments": plan["segments"],
                      "tail_adjustment": plan.get("tail_adjustment"), "gap": plan.get("gap"),
                      "score": plan["score"], "candidate_rank": context["option_index"],
                      "manual_validation_passed": True,
                      "forbidden_points": context["forbidden_points"]})
    service = ProjectService()
    payload = service.build_project_payload(BuildProjectPayloadRequest(
        "Y1A全部圍令重跑", applied.project_data, model,
        applied.workflow_status, applied.dxf_import_state, None,
    ))
    ProjectSerializer.validate(payload)
    result_path = OUT / "result_project/project.json"
    manager = DxfAssetManager()
    manager.save_project(result_path, payload, active_source=manager.runtime_report(SOURCE).active_source, existing_asset=None)
    reloaded = service.load_project(result_path).hydrated_project
    expected = json.loads(json.dumps(model.to_payload([])))
    assert reloaded.project_results.to_payload([]) == expected
    assert reloaded.project_data.to_case_data() == applied.project_data.to_case_data()
    report = {
        "valid": True, "search": "actual default production search; no solver mocks or budget changes",
        "input_origin": metadata["input_origin"], "elapsed_seconds": round(time.monotonic() - started, 2),
        "counts": metadata["counts"], "ratio_targets": metadata["ratio_targets"],
        "result_project": str(result_path), "staging_passed": True, "save_reload_equal": True,
        "total_short": result.solution.total_short, "total_mid": result.solution.total_mid,
        "total_long": result.solution.total_long, "total_out": result.solution.total_out,
        "plans": plans,
    }
    dump("result_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        (OUT / "failure.log").write_text(traceback.format_exc(), encoding="utf-8")
        raise
