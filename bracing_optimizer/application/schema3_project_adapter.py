"""Pure, explicitly versioned schema 3 input adaptation.

The frozen input contract comes from c95d333. No IO, evaluation or UI defaults
belong here; downstream models consume only the current canonical contract.
"""
from __future__ import annotations

import copy
import json
import math
from collections.abc import Mapping
from typing import Any

from .project_data import TABLE_COLUMNS
from .project_results import ProjectResultModel
from .result_history import ResultHistory, normalize_pieces
from .result_history_projection import calculation_data, import_legacy_items
from bracing_optimizer.algorithms import support
from bracing_optimizer.domain.support_required_joints import empty_required_joint_data


SCHEMA3_TABLE_COLUMNS = {
    "walers": ("WalerID", "StartX", "StartY", "EndX", "EndY", "material_spec", "Remark"),
    "struts": (
        "StrutID", "SharedLayoutGroup", "FromWaler", "ToWaler", "StartX", "StartY", "EndX", "EndY",
        "material_spec", "BeamPositions", "ColumnPositions", "AssociatedColumnIDs", "AssociatedBeamIDs",
        "FromBraceToWalerStartLen", "FromBraceToWalerEndLen", "ToBraceToWalerStartLen",
        "ToBraceToWalerEndLen", "TargetJackRegion", "Zoning",
    ),
    "braces": ("BraceID", "FromWaler", "ToWaler", "StartX", "StartY", "EndX", "EndY"),
    "inventory": ("ItemCode", "Spec", "Usage", "Length", "Qty"),
    "material_specs": ("Usage", "Spec"),
}

SCHEMA3_PLAN_FIELDS = frozenset({
    "support_id", "pieces", "joints", "gap", "jack_center", "jack_region_id", "score", "valid",
    "pile_centers", "waler_centers", "reason", "breakdown", "material_spec", "shared_layout_group",
})


def _number(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _check_finite(value: Any, location: str = "schema 3") -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{location} 必須為有限數值。")
    if isinstance(value, dict):
        for key, item in value.items():
            _check_finite(item, f"{location}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value, 1):
            _check_finite(item, f"{location}[{index}]")


def _support_plan(value: Any) -> support.SupportPlan:
    """Read original scalar geometry without applying today's engineering rules."""
    if not isinstance(value, dict) or set(value) != SCHEMA3_PLAN_FIELDS:
        raise ValueError("支撐方案缺少原版必要欄位或混合新舊格式。")
    if any(not isinstance(value[key], str) for key in (
        "support_id", "reason", "material_spec", "shared_layout_group"
    )) or not value["support_id"].strip():
        raise ValueError("support_id／文字欄位型別錯誤。")
    if not isinstance(value["breakdown"], dict) or type(value["valid"]) is not bool:
        raise ValueError("breakdown／valid 型別錯誤。")
    if any(not _number(value[key]) for key in ("gap", "score", "jack_center")):
        raise ValueError("gap／score／jack_center 必須為有限數值。")
    if type(value["jack_region_id"]) is not int:
        raise ValueError("jack_region_id 必須為整數。")
    for field in ("joints", "pile_centers", "waler_centers"):
        if not isinstance(value[field], list) or not all(_number(item) for item in value[field]):
            raise ValueError(f"{field} 必須為有限數值陣列。")
    pieces = list(normalize_pieces(value["pieces"], "support"))
    joints = support.get_joint_positions(pieces)
    tolerance = support.SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM
    if len(joints) != len(value["joints"]) or any(
        not math.isclose(a, b, rel_tol=0, abs_tol=tolerance) for a, b in zip(joints, value["joints"])
    ):
        raise ValueError("joints 與原 pieces 自相矛盾。")
    placements = support.get_jack_placements(pieces, value["pile_centers"])
    if placements:
        first = placements[0]
        if (not math.isclose(first.center, value["jack_center"], rel_tol=0, abs_tol=tolerance)
                or first.region_id != value["jack_region_id"]):
            raise ValueError("jack_center／jack_region_id 與原 pieces／pile_centers 自相矛盾。")
    elif (value["jack_center"], value["jack_region_id"]) not in {(-1, -1), (0, 0), (0, 1)}:
        raise ValueError("沒有 Jack 的 scalar 不是原版 sentinel／serializer 占位。")
    return support.SupportPlan(
        support_id=value["support_id"], pieces=pieces, joints=joints, gap=value["gap"],
        jack_placements=placements, score=value["score"], valid=value["valid"],
        pile_centers=value["pile_centers"], waler_centers=value["waler_centers"],
        reason=value["reason"], breakdown=value["breakdown"], material_spec=value["material_spec"],
        shared_layout_group=value["shared_layout_group"],
    )


def _original_item(entry: dict[str, Any], input_data: dict[str, Any]) -> dict[str, Any]:
    """Validate an old container before its identity can enter a dictionary."""
    if type(entry.get("visible", True)) is not bool:
        raise ValueError("visible 必須為布林值。")
    value = entry.get("result")
    if not isinstance(value, dict):
        raise ValueError("result 必須為物件。")
    if entry.get("type") == "support":
        plans = value.get("plans")
        if not isinstance(plans, list):
            raise ValueError("plans 必須為陣列。")
        if all(isinstance(plan, dict) and "jack_placements" in plan for plan in plans):
            # The whole cohort was validated before parsing; retained shared
            # lanes can span several containers and cannot be checked singly.
            return ProjectResultModel.deserialize_result_item(entry)
        if "retained_design_source" in entry:
            raise ValueError("scalar 舊成果不支援混合 retained_design_source。")
        parsed = []
        owners = {str(row["StrutID"]) for row in input_data["struts"]}
        for index, plan in enumerate(plans, 1):
            try:
                converted = _support_plan(plan)
                if converted.support_id not in owners:
                    raise ValueError(f"未知 support_id：{converted.support_id}")
                parsed.append(converted)
            except (ValueError, TypeError, KeyError) as exc:
                raise ValueError(f"plans[{index}] {plan.get('support_id', '') if isinstance(plan, dict) else ''}：{exc}") from exc
        for key in ("total_score", "single_score_total", "jack_region_penalty",
                    "material_ratio_penalty", "material_ratio_weight"):
            if key in value and not _number(value[key]):
                raise ValueError(f"{key} 必須為有限數值。")
        if type(value.get("valid")) is not bool:
            raise ValueError("valid 必須為布林值。")
        if not isinstance(value.get("reason", ""), str):
            raise ValueError("reason 必須為字串。")
        for key in ("material_ratio_analysis", "material_ratio_targets", "search_diagnostics"):
            if key in value and not isinstance(value[key], dict):
                raise ValueError(f"{key} 必須為物件。")
        if value.get("min_jack_distance") is not None and not _number(value["min_jack_distance"]):
            raise ValueError("min_jack_distance 必須為有限數值或 null。")
        result = support.GlobalSolution(
            plans=parsed, total_score=value["total_score"], valid=value["valid"],
            reason=value.get("reason", ""), single_score_total=value.get("single_score_total", 0),
            jack_region_penalty=value.get("jack_region_penalty", 0),
            material_ratio_penalty=value.get("material_ratio_penalty", 0),
            material_ratio_analysis=copy.deepcopy(value.get("material_ratio_analysis", {})),
            material_ratio_targets=copy.deepcopy(value.get("material_ratio_targets", {})),
            material_ratio_weight=value.get("material_ratio_weight", support.SUPPORT_MATERIAL_RATIO_WEIGHT),
            min_jack_distance=value.get("min_jack_distance"),
            search_diagnostics=copy.deepcopy(value.get("search_diagnostics", {})),
        )
        item = {key: copy.deepcopy(item) for key, item in entry.items() if key not in {"id", "result"}}
        item["result"] = result
        visibility = item.get("support_visibility", {})
        if not isinstance(visibility, dict) or any(type(flag) is not bool for flag in visibility.values()):
            raise ValueError("support_visibility 必須為布林值 map。")
        return item
    if entry.get("type") != "waler":
        raise ValueError("未知成果 type。")
    plan = value.get("selected_plan")
    if not isinstance(plan, dict):
        raise ValueError("selected_plan 必須為完整物件。")
    if "manual_modified" in value and type(value["manual_modified"]) is not bool:
        raise ValueError("manual_modified 必須為布林值。")
    if plan.get("pieces"):
        normalize_pieces(plan["pieces"], "waler")
    else:
        segments = plan.get("segments")
        tail = plan.get("tail_adjustment", 0)
        if (not isinstance(segments, list) or not segments
                or any(not _number(length) or length <= 0 for length in segments)
                or not _number(tail) or tail < 0):
            raise ValueError("segments／tail_adjustment 不是可解析有限材料長度。")
    item = ProjectResultModel.deserialize_result_item(entry)
    identifier = ProjectResultModel.waler_result_identity(entry["id"], item)
    if identifier not in {str(row["WalerID"]) for row in input_data["walers"]}:
        raise ValueError(f"未知 waler_id：{identifier}")
    return item


def _adapt_results(payload: dict[str, Any]) -> None:
    raw = payload.get("result")
    if raw is None:
        payload["schema_version"] = 5
        return
    if not isinstance(raw, dict):
        raise ValueError("schema 3 result 必須為物件或 null。")
    if "format_version" in raw:
        # Complete newer data with an old label already had a compatibility path.
        payload["schema_version"] = 5
        return
    timestamp = raw.get("last_calculated_time")
    if timestamp is not None and not isinstance(timestamp, str):
        raise ValueError("schema 3 result.last_calculated_time 型別錯誤。")
    best = raw.get("best_solution", {})
    if not isinstance(best, dict) or not isinstance(best.get("result_items", []), list):
        raise ValueError("schema 3 result.best_solution.result_items 必須為陣列。")
    modern = [entry for entry in best.get("result_items", [])
              if isinstance(entry, dict) and entry.get("type") == "support"
              and isinstance(entry.get("result"), dict)
              and isinstance(entry["result"].get("plans"), list)
              and all(isinstance(plan, dict) and "jack_placements" in plan
                      for plan in entry["result"]["plans"])]
    if modern:
        from .support_result_contract import validate_support_result_contract
        validate_support_result_contract(payload["input_data"], {"best_solution": {"result_items": modern}})
    items = {}
    for index, entry in enumerate(best.get("result_items", []), 1):
        location = f"schema 3 result.best_solution.result_items[{index}]"
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not entry["id"].strip():
            raise ValueError(f"{location} 缺合法 id。")
        if entry["id"] in items:
            raise ValueError(f"{location} 重複 result id：{entry['id']}")
        try:
            items[entry["id"]] = _original_item(entry, payload["input_data"])
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise ValueError(f"{location} {entry['id']}：{exc}") from exc
    from .result_lifecycle import validate_lifecycles
    validate_lifecycles(payload["input_data"], raw)
    for entry in best.get("result_items", []):
        if "elevation_rule_evidence" in entry:
            from .elevation_rule_evidence import validate_item_evidence
            validate_item_evidence(entry["elevation_rule_evidence"], items[entry["id"]])
    history = import_legacy_items(items, timestamp)
    history_data = history.to_data()
    # Keep original aggregate calculation facts, without a second layout or
    # an obsolete verdict journal. This is not a new calculation event.
    by_id = {entry["id"]: entry for entry in best.get("result_items", [])}
    for batch in history_data["batches"].values():
        token = batch["provenance"].get("legacy_source", [])
        if len(token) == 2 and token[0] == "container":
            original = by_id.get(token[1], {})
            if original.get("type") == "support":
                facts = calculation_data(original["result"])
                facts.pop("plans", None)
                batch["provenance"]["original_calculation"] = facts
    owners = [(kind, str(row[field])) for table, field, kind in (
        ("struts", "StrutID", "support"), ("walers", "WalerID", "waler")
    ) for row in payload["input_data"][table]]
    ResultHistory.from_data(history_data, owners=owners)
    payload["result"] = {**history_data, "last_calculated_time": timestamp}
    payload["schema_version"] = 5


def adapt_schema3_project(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Copy and adapt a schema 3 payload without touching the source object."""
    if type(payload.get("schema_version")) is not int or payload["schema_version"] != 3:
        raise ValueError("schema 3 adapter 只接受明確整數版本 3。")
    prepared = copy.deepcopy(dict(payload))
    # Reject non-finite source data even if a compatibility helper would omit it.
    _check_finite(prepared)
    json.dumps(prepared, allow_nan=False)
    data = prepared.get("input_data")
    if not isinstance(data, dict):
        raise ValueError("schema 3 input_data 必須是物件。")
    if missing := {"walers", "struts", "braces"} - set(data):
        raise ValueError(f"schema 3 input_data 缺必要 tables：{sorted(missing)}")
    if extra := set(data) - set(SCHEMA3_TABLE_COLUMNS):
        raise ValueError(f"schema 3 input_data 未知 tables：{sorted(extra)}")
    for table, rows in data.items():
        if not isinstance(rows, list):
            raise ValueError(f"schema 3 input_data.{table} 必須是陣列。")
        for index, row in enumerate(rows, 1):
            location = f"schema 3 input_data.{table}[{index}]"
            if not isinstance(row, dict):
                raise ValueError(f"{location} 必須是物件。")
            fields = set(row)
            if fields == set(TABLE_COLUMNS[table]):
                continue
            expected = set(SCHEMA3_TABLE_COLUMNS[table])
            if fields != expected:
                raise ValueError(f"{location} 缺少欄位 {sorted(expected-fields)}；"
                                 f"不支援欄位 {sorted(fields-expected)}")
            if table == "struts":
                target = row["TargetJackRegion"]
                if type(target) is not int or target <= 0:
                    raise ValueError(f"{location}.TargetJackRegion 必須為正整數。")
                row.pop("TargetJackRegion")
                row.update(JackCount=1, TargetJackRegions=[target], RequiredJoints=empty_required_joint_data())
    _adapt_results(prepared)
    return prepared
