"""Structural result checks, deliberately independent of Solver legality."""

from __future__ import annotations

import math
from typing import Mapping, Sequence

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_mapper import ProjectRowMapper
from bracing_optimizer.domain.project_domain import Strut


def merge_support_pile_centers(values: Sequence[int]) -> list[int]:
    """Reuse the established rounded station union in solving and persistence."""
    from bracing_optimizer.application.solver_input_builder import SUPPORT_STATION_DEDUP_TOLERANCE_MM

    merged: list[int] = []
    for value in sorted(values):
        if not any(abs(value - existing) <= SUPPORT_STATION_DEDUP_TOLERANCE_MM for existing in merged):
            merged.append(value)
    return merged


def effective_support_pile_centers(struts: Sequence[Strut]) -> dict[str, list[int]]:
    """Project source projection, without orientation or target reachability gates."""
    result = {item.id: [int(round(value)) for value in item.column_positions] for item in struts}
    groups: dict[str, list[Strut]] = {}
    for item in struts:
        if item.shared_layout_group:
            groups.setdefault(item.shared_layout_group, []).append(item)
    for members in groups.values():
        merged = merge_support_pile_centers([value for item in members for value in result[item.id]])
        for item in members:
            result[item.id] = list(merged)
    return result


def _finite_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _validate_issue_metadata(plan: Mapping, pieces: Sequence, required_joints: Sequence = ()) -> None:
    issues = plan["validation_issues"]
    if not isinstance(issues, list):
        raise ValueError("validation_issues 必須是陣列")
    sort_keys = []
    seen = set()
    joint_slots = set()
    kinds = {"invalid_jack_length": "jack", "invalid_shim_length": "shim", "invalid_steel_length": "steel"}

    def valid_index(value: object, kind: str) -> bool:
        return type(value) is int and 0 <= value < len(pieces) and pieces[value][0] == kind

    def count(value: object) -> bool:
        return type(value) is int and value >= 0

    def finite_facts(value: object) -> bool:
        if isinstance(value, float):
            return math.isfinite(value)
        if isinstance(value, dict):
            return all(finite_facts(item) for item in value.values())
        if isinstance(value, list):
            return all(finite_facts(item) for item in value)
        return True

    for issue in issues:
        if not isinstance(issue, dict) or set(issue) != {"code", "message", "facts"}:
            raise ValueError("validation_issues 結構錯誤")
        code, facts = issue["code"], issue["facts"]
        if code not in support.SUPPORT_LAYOUT_ISSUE_ORDER or not isinstance(issue["message"], str) or not isinstance(facts, dict) or not finite_facts(facts):
            raise ValueError("未知 issue code 或錯誤 metadata 型別")
        length, index = 0, -1
        slot = -1
        if code in kinds:
            length, index = facts.get("length"), facts.get("piece_index")
            valid = valid_index(index, kinds[code]) and _finite_number(length) and length > 0
        elif code == "invalid_jack_count":
            valid = type(facts.get("expected_count")) is int and facts["expected_count"] in (1, 2) and count(facts.get("actual_count"))
        elif code == "invalid_shim_count":
            valid = count(facts.get("actual_count"))
        elif code in ("invalid_shim_placement", "invalid_jack_separation"):
            indices = facts.get("jack_indices")
            valid = isinstance(indices, list) and all(valid_index(value, "jack") for value in indices)
            if valid:
                valid = indices == sorted(set(indices))
            if code == "invalid_shim_placement":
                valid = valid and valid_index(facts.get("piece_index"), "shim")
            else:
                valid = valid and len(indices) == 2
        elif code == "invalid_gap":
            valid = _finite_number(facts.get("gap"))
        elif code in {"missing_required_joint", "invalid_required_joint_kind", "invalid_required_joint_jack_side"}:
            slot = facts.get("slot_index")
            length = facts.get("required_position")
            valid = (type(slot) is int and 0 <= slot < 3 and type(length) is int and length > 0
                     and len(required_joints) == 3 and required_joints[slot].position == length)
            if code == "invalid_required_joint_kind":
                left, right = facts.get("left_piece_index"), facts.get("right_piece_index")
                valid = valid and type(left) is int and type(right) is int and right == left+1 and 0 <= left < right < len(pieces)
                valid = valid and facts.get("left_kind") == pieces[left][0] and facts.get("right_kind") == pieces[right][0]
                valid = valid and length == sum(value for _,value in pieces[:right])
            elif code == "invalid_required_joint_jack_side":
                index = facts.get("piece_index")
                valid = valid and valid_index(index,"jack") and facts.get("side") in ("inside","outside")
                valid = valid and facts.get("side") == required_joints[slot].jack_side
                valid = valid and all(type(facts.get(name)) is int and facts[name] > 0 for name in ("cut_region","actual_region"))
                start, end = facts.get("start"), facts.get("end")
                valid = valid and type(start) is int and type(end) is int and 0 <= start < end
                if valid:
                    valid = start == sum(length for _,length in pieces[:index]) and end-start == pieces[index][1]
                    valid = valid and facts["cut_region"] == support.get_jack_region_id(length,plan["pile_centers"])
                    valid = valid and facts["actual_region"] == support.get_jack_region_id((start+end)/2,plan["pile_centers"])
        else:
            hits = facts.get("hits")
            valid = count(facts.get("count")) and isinstance(hits, list) and all(
                isinstance(hit, list) and len(hit) == 4 and all(_finite_number(value) for value in hit[:3])
                and isinstance(hit[3], str) for hit in hits
            )
        if not valid:
            raise ValueError(f"{code} 缺少必要 facts 或型別／index 錯誤")
        if code in {"missing_required_joint","invalid_required_joint_kind"}:
            if (length,slot) in joint_slots:
                raise ValueError("同一必要接點不能同時保存 missing／kind 或重複 issue。")
            joint_slots.add((length,slot))
        identity = (code, length, slot, index) if slot >= 0 else (code,index)
        if identity in seen:
            raise ValueError("issue metadata 不可重複")
        seen.add(identity)
        priority = support.SUPPORT_LAYOUT_ISSUE_ORDER.index(code)
        if code == "invalid_required_joint_kind":
            priority = support.SUPPORT_LAYOUT_ISSUE_ORDER.index("missing_required_joint")
        sort_keys.append((priority,length,slot,index))
    if sort_keys != sorted(sort_keys):
        raise ValueError("issue metadata 必須保留固定 priority 與同類順序")
    checks = plan["not_evaluable_checks"]
    if not isinstance(checks, list) or any(check not in support.SUPPORT_LAYOUT_CHECK_ORDER for check in checks):
        raise ValueError("未知 not_evaluable check code")
    if len(set(checks)) != len(checks) or checks != sorted(checks, key=support.SUPPORT_LAYOUT_CHECK_ORDER.index):
        raise ValueError("not_evaluable checks 不可重複且必須依固定順序")


def validate_support_result_contract(input_data: Mapping, results: Mapping | None) -> None:
    """Reject stale/corrupt facts, while preserving engineering-invalid verdicts."""
    if results is None:
        return
    if not isinstance(results, Mapping):
        raise ValueError("results 必須是物件或 null")
    if "format_version" in results:
        from .result_history import ResultHistory
        owners = [(kind, str(row[field])) for table, field, kind in (
            ("struts", "StrutID", "support"), ("walers", "WalerID", "waler"))
            for row in input_data.get(table, ())]
        ResultHistory.from_data(results, owners=owners)
        return
    struts = [ProjectRowMapper.strut(row) for row in input_data["struts"]]
    by_id = {item.id: item for item in struts}
    piles = effective_support_pile_centers(struts)
    source_members: dict[str, set[str]] = {}
    for source in struts:
        if source.shared_layout_group:
            source_members.setdefault(source.shared_layout_group, set()).add(source.id)
    cohort_plans: dict[str, dict[str, dict]] = {}
    for item in results.get("best_solution", {}).get("result_items", []):
        source = item.get("retained_design_source")
        cohort = None
        if "retained_design_source" in item:
            if (item.get("type") != "support" or not isinstance(source, dict)
                    or set(source) != {"format_version", "set_id"}
                    or type(source["format_version"]) is not int or source["format_version"] != 1
                    or not isinstance(source["set_id"], str) or not source["set_id"].strip()
                    or "lifecycle" not in item):
                raise ValueError("retained_design_source 格式、版本或來源引用不合法")
            cohort = cohort_plans.setdefault(source["set_id"], {})
        if item.get("type") != "support":
            continue
        solution = item["result"]
        if not isinstance(solution, dict) or not {"plans", "valid", "reason", "total_score", "single_score_total",
                                                  "jack_region_penalty", "material_ratio_penalty", "material_ratio_weight",
                                                  "material_ratio_analysis", "material_ratio_targets", "search_diagnostics",
                                                  "min_jack_distance"}.issubset(solution):
            raise ValueError("Support global result 缺少完整現行欄位")
        if not isinstance(solution["plans"], list) or type(solution["valid"]) is not bool or not isinstance(solution["reason"], str):
            raise ValueError("Support global result plans／saved verdict 型別錯誤")
        for field in ("total_score", "single_score_total", "jack_region_penalty", "material_ratio_penalty", "material_ratio_weight"):
            if not _finite_number(solution[field]):
                raise ValueError(f"Support global {field} 必須是有限數值")
        for field in ("material_ratio_analysis", "material_ratio_targets", "search_diagnostics"):
            if not isinstance(solution[field], dict):
                raise ValueError(f"Support global {field} 必須是物件")
        minimum = solution["min_jack_distance"]
        if minimum is not None and (not _finite_number(minimum) or minimum < 0):
            raise ValueError("min_jack_distance 必須是有限非負數或 null")
        seen = set()
        result_members: dict[str, set[str]] = {}
        for plan in solution["plans"]:
            required = {"support_id", "pieces", "joints", "gap", "jack_placements", "score", "valid",
                        "pile_centers", "waler_centers", "reason", "breakdown", "material_spec",
                        "shared_layout_group", "validation_issues", "not_evaluable_checks"}
            if not isinstance(plan, dict) or not required.issubset(plan) or {"jack_center", "jack_region_id"}.intersection(plan):
                raise ValueError("Support result 必須包含完整現行欄位且不得含舊 scalar Jack 欄位")
            if type(plan["valid"]) is not bool or not isinstance(plan["reason"], str) or not _finite_number(plan["score"]) or not _finite_number(plan["gap"]):
                raise ValueError("Support saved verdict／score／gap 型別錯誤")
            if not isinstance(plan["breakdown"], dict) or any(not _finite_number(value) for value in plan["breakdown"].values()):
                raise ValueError("Support breakdown 必須是有限數值物件")
            for field in ("joints", "waler_centers"):
                if not isinstance(plan[field], list) or any(not _finite_number(value) for value in plan[field]):
                    raise ValueError(f"Support {field} 必須是有限數值陣列")
            support_id = plan["support_id"]
            if support_id not in by_id or support_id in seen:
                raise ValueError("成果支撐來源缺失或重複")
            seen.add(support_id)
            if cohort is not None:
                if support_id in cohort:
                    raise ValueError("同一保留來源不得重複引用支撐布局")
                cohort[support_id] = plan
            source = by_id[support_id]
            if plan["shared_layout_group"] != source.shared_layout_group:
                raise ValueError("成果 shared_layout_group 與輸入來源不同")
            if source.shared_layout_group:
                result_members.setdefault(source.shared_layout_group, set()).add(support_id)
            snapshot = plan["pile_centers"]
            if not isinstance(snapshot, list) or any(not _finite_number(value) for value in snapshot) or snapshot != piles[support_id]:
                raise ValueError("成果 pile_centers 與輸入來源不同")
            pieces = plan["pieces"]
            if not isinstance(pieces, list) or any(
                not isinstance(piece, (list, tuple)) or len(piece) != 2
                or piece[0] not in ("steel", "jack", "shim")
                or not _finite_number(piece[1]) or piece[1] <= 0 for piece in pieces
            ):
                raise ValueError("成果 pieces 必須是已知類型及有限正長度")
            placements = plan["jack_placements"]
            expected = support.get_jack_placements(pieces, piles[support_id])
            if not isinstance(placements, list) or len(placements) != len(expected):
                raise ValueError("jack_placements 必須完整對應實際 Jack pieces")
            last_center = None
            for actual, projected in zip(placements, expected):
                if not isinstance(actual, dict) or set(actual) != {"piece_index", "center", "region_id"}:
                    raise ValueError("Jack placement 結構錯誤")
                if type(actual["piece_index"]) is not int or actual["piece_index"] != projected.piece_index:
                    raise ValueError("Jack piece_index 必須唯一、依 local 順序並指向 Jack")
                center = actual["center"]
                if not _finite_number(center) or not math.isclose(center, projected.center, rel_tol=0.0, abs_tol=support.SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM):
                    raise ValueError("Jack center 與 pieces 投影不一致")
                if last_center is not None and center <= last_center:
                    raise ValueError("Jack center 必須嚴格遞增")
                last_center = center
                if type(actual["region_id"]) is not int or actual["region_id"] != projected.region_id:
                    raise ValueError("Jack region_id 與有效 piles 投影不一致")
            _validate_issue_metadata(plan, pieces, source.required_joints)
        for group_id, members in result_members.items():
            if cohort is None and members != source_members[group_id]:
                raise ValueError("shared 成果 members 與 input 群組不一致")
    for cohort in cohort_plans.values():
        groups = {by_id[identifier].shared_layout_group for identifier in cohort} - {""}
        for group_id in groups:
            expected = source_members[group_id]
            if len(expected) != 2 or not expected <= cohort.keys():
                raise ValueError("保留來源缺少完整雙路 lanes，不可拼接其他原方案")
            first, second = (cohort[identifier] for identifier in sorted(expected))
            if tuple(map(tuple, first["pieces"])) != tuple(map(tuple, second["pieces"])):
                raise ValueError("同來源雙路的 ordered pieces 不一致")
            first_centers = [placement["center"] for placement in first["jack_placements"]]
            second_centers = [placement["center"] for placement in second["jack_placements"]]
            if len(first_centers) != len(second_centers) or any(
                    not math.isclose(a, b, rel_tol=0., abs_tol=support.SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM)
                    for a, b in zip(first_centers, second_centers)):
                raise ValueError("同來源雙路的 local Jack centers 不一致")
