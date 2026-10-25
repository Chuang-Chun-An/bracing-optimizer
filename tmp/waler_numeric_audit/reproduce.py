r"""Read-only reproductions of four Waler numeric-contract inconsistencies.

Run from the repository root:
    .\.venv\Scripts\python.exe -X utf8 tmp\waler_numeric_audit\reproduce.py

Uses isolated test fixtures; does not run GA or modify project files.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from bracing_optimizer.algorithms import wales
from bracing_optimizer.application.optimize_waler import OptimizeWaler
from bracing_optimizer.application.plan_editing import WalerPlanEditing
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_input_builder import WalerInputBuilder
from tests.elevation_fixtures import same_plane_project
from tests.test_optimize_waler import make_request
from tests.test_waler_global_apply import FakeGlobalResult, make_candidate


def project_with_offset(after: float):
    return same_plane_project(
        walers=[
            {"WalerID": identifier, "StartX": 0, "StartY": y,
             "EndX": 12000, "EndY": y, "material_spec": ""}
            for identifier, y in (("W1", 0), ("W2", 8000))
        ],
        struts=[{
            "StrutID": "S1", "StartX": 4000, "StartY": 0,
            "EndX": 4000, "EndY": 8000, "FromWaler": "W1",
            "ToWaler": "W2", "Zoning": "Z1", "material_spec": "",
            "FromBraceToWalerStartLen": 500,
            "FromBraceToWalerEndLen": after,
        }],
    )


def main() -> None:
    # 1. The real public builder produces float-valued points from integer rows.
    project = project_with_offset(500)
    source = WalerInputBuilder.build_all(project)["W1"]
    result = FakeGlobalResult((make_candidate("W1", 1, [5000, 7000]),))
    result.records["W1"].waler_input = source
    model = ProjectResultModel()
    try:
        model.stage_waler_global_result(result)
    except ValueError as exc:
        adoption_error = str(exc)
    else:
        raise AssertionError("Expected the existing adoption type rejection")
    assert adoption_error == "waler_facts 長度／禁接點型別錯誤"
    assert not model.result_items

    # 2. Use the same builder inputs and same plan for automatic/manual paths.
    project_a, project_b = project_with_offset(1700), project_with_offset(1700.4)
    input_a = WalerInputBuilder.build_all(project_a)["W1"]
    input_b = WalerInputBuilder.build_all(project_b)["W1"]
    optimizer = OptimizeWaler()
    request_a = replace(make_request(), input=input_a)
    request_b = replace(make_request(), input=input_b)

    def automatic_valid(request) -> bool:
        return wales.evaluate_waler_plan(
            [6000, 6000], [6000], optimizer._build_config(request),
            list(request.input.stock_items),
        ).valid

    context_a = {
        "waler_id": "W1", "required_length": 12000, "material_spec": "",
        "forbidden_points": list(input_a.forbidden_points),
        "selected_plan": {"segments": [6000, 6000]},
    }
    context_b = deepcopy(context_a)
    context_b["forbidden_points"] = list(input_b.forbidden_points)
    editor = WalerPlanEditing(project_b)
    manual_validation = editor.validate(
        waler_id="W1", segments=[6000, 6000], joints=[6000], result=context_b,
    )["valid"]
    manual_recalculation = editor.recalculate(
        context_b["selected_plan"], [6000, 6000],
        waler_id="W1", result_context=context_b,
    )["valid"]
    assert automatic_valid(request_a) is True
    assert automatic_valid(request_b) is False
    assert manual_validation is True and manual_recalculation is True

    # 3. The changed result context is accepted as matching the old baseline.
    baseline = editor.semantic_baseline("W1-方案1", context_a)
    baseline_matches = editor.semantic_baseline_matches("W1-方案1", context_b, baseline)
    assert input_a.forbidden_points != input_b.forbidden_points
    assert baseline_matches is True

    # 4. Distinct input geometries produce the same cache key.
    key_a = optimizer.build_cache_key(request_a)
    key_b = optimizer.build_cache_key(request_b)
    assert key_a == key_b

    print(json.dumps({
        "case_1_adoption": {
            "offset_before_mm": 500, "offset_after_mm": 500,
            "builder_points": source.forbidden_points,
            "builder_types": [type(value).__name__ for value in source.forbidden_points],
            "error": adoption_error, "original_results_preserved": not model.result_items,
            "note": "Public builder and real staging; solved candidate supplied by a test fixture.",
        },
        "case_2_automatic_vs_manual": {
            "plan_segments_mm": [6000, 6000], "joint_mm": 6000,
            "builder_points": input_b.forbidden_points,
            "distance_to_last_forbidden_mm": round(6000-input_b.forbidden_points[-1], 6),
            "automatic_valid": automatic_valid(request_b),
            "manual_validate_valid": manual_validation,
            "manual_recalculate_valid": manual_recalculation,
        },
        "case_3_edit_baseline": {
            "original_points": input_a.forbidden_points,
            "changed_points": input_b.forbidden_points,
            "baseline_matches_after_change": baseline_matches,
            "note": "Proves this comparison loses precision; does not bypass other UI guards.",
        },
        "case_4_cache_key": {
            "request_a_points": input_a.forbidden_points,
            "request_b_points": input_b.forbidden_points,
            "keys_equal": key_a == key_b,
            "request_a_automatic_valid": automatic_valid(request_a),
            "request_b_automatic_valid": automatic_valid(request_b),
            "note": "Proves key collision; actual reuse also requires an entry to survive invalidation.",
        },
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
