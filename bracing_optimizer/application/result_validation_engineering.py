"""Evaluate fixed pieces using current contexts and existing engineering rules."""

from __future__ import annotations

from dataclasses import asdict

from bracing_optimizer.algorithms import support, wales
from bracing_optimizer.domain.support_common_regions import project_jack_fact
from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved
from .result_validation_context import CurrentResultContext, ResultContextUnavailable


def _issue(code: str, message: str, **facts) -> dict:
    return {"code": code, "message": message, "facts": facts}


def _verdict(issues=(), *, unavailable=(), **facts) -> dict:
    issues = list(issues)
    unavailable = list(unavailable)
    state = "failed" if issues else "not_evaluable" if unavailable else "passed"
    return {"state": state, "issues": issues, "not_evaluable_reasons": unavailable,
            "reason": "；".join([item["message"] for item in issues] + unavailable), **facts}


def validate_plan(data, record) -> dict:
    context = CurrentResultContext(data)
    try:
        if record.member_kind == "support":
            config = context.support(record.member_id)
            plan = support.evaluate_single_support(config, list(record.pieces))
            return _verdict([asdict(issue) for issue in plan.validation_issues],
                unavailable=[f"無法評估 {code}" for code in plan.not_evaluable_checks],
                material_spec=config.material_spec, joints=list(plan.joints), gap=plan.gap,
                jack_placements=support.placement_details(plan))
        waler = context.waler(record.member_id)
        if support.normalize_waler_type(waler.material_spec) == "RC":
            return _verdict([_issue("rc_configuration_not_applicable", "RC 圍令不適用鋼材配置。", member_id=record.member_id)])
        pieces = list(record.pieces)
        segments = [length for kind, length in pieces if kind == "steel"]
        joints, station = [], 0
        for segment in segments[:-1]:
            station += segment
            joints.append(station)
        config = wales.Config(total_length=waler.total_length, support_points=list(waler.forbidden_points),
                              candidate_joint_points=joints, purchasable_lengths=list(waler.purchasable_lengths))
        evaluated = wales.evaluate_waler_plan(segments, joints, config, list(waler.stock_items), required_length=waler.total_length)
        issues = [_issue(issue.code, wales.format_automatic_waler_issue(issue), **dict(issue.facts))
                  for issue in evaluated.issues]
        # The evaluator may report the canonical tail. Only its shared material /
        # joint predicates are consumed; the saved actual tail is never replaced.
        adjustments = [(index, length) for index, (kind, length) in enumerate(pieces) if kind == "shim"]
        if (len(adjustments) > 1 or any(index != len(pieces) - 1 or length not in wales.WALER_TAIL_ADJUSTMENTS
                                      for index, length in adjustments)):
            issues.append(_issue("invalid_actual_tail", "實際尾端調整塊的數量、位置或尺寸不合法。", member_id=record.member_id))
        gap = waler.total_length - sum(length for _, length in pieces)
        if not 0 <= gap <= config.max_gap:
            issues.append(_issue("invalid_actual_gap", f"原排列 Gap {gap:g} mm 不在 0～{config.max_gap:g} mm。",
                                 member_id=record.member_id, gap=gap, max_gap=config.max_gap))
        return _verdict(issues, material_spec=waler.material_spec, joints=joints, gap=gap)
    except ResultContextUnavailable as exc:
        # These are expected current-input/context problems. Unexpected software
        # failures propagate to the coordinator, which publishes no partial green.
        return _verdict(unavailable=[f"{record.member_id}：{exc}"])


def _selected_support(data, record, verdict):
    config = CurrentResultContext(data).support(record.member_id)
    pieces = list(record.pieces)
    return support.SupportPlan(record.member_id, pieces, support.get_joint_positions(pieces),
        config.total_length - sum(length for _, length in pieces), support.get_jack_placements(pieces, config.pile_centers),
        0, verdict["state"] == "passed", pile_centers=list(config.pile_centers),
        waler_centers=list(config.waler_centers), reason=verdict.get("reason", ""),
        material_spec=config.material_spec, shared_layout_group=config.shared_layout_group)


def _state(issues, unavailable, missing) -> str:
    return "failed" if issues else "not_evaluable" if unavailable else "incomplete" if missing else "passed"


def validate_combination(data, history, plan_verdicts) -> dict:
    records, selected = history.plan_records, history.selected_plan_ids
    context = CurrentResultContext(data)
    missing, violations, unavailable, scopes = [], [], [], []
    from .waler_group_contract import build_waler_group_contract
    waler_groups = build_waler_group_contract(data)
    violations.extend(_issue("waler_shared_qualification", issue.message,
                             group_id=issue.group_id, member_ids=list(issue.member_ids)) for issue in waler_groups.issues)
    for group in waler_groups.groups:
        keys = tuple(selected.get(("waler", identifier)) for identifier in group.member_ids)
        if not all(keys):
            continue
        pair = tuple(records[key] for key in keys)
        links = tuple(record.calculation.get("shared_layout_candidate") for record in pair)
        if pair[0].pieces != pair[1].pieces or (any(links) and (
                links[0] != links[1] or set(links[0]["member_ids"]) != set(group.member_ids))):
            violations.append(_issue("waler_shared_layout_mismatch",
                f"雙圍令 {group.group_id} 的選用成果排列或共同候選對應不一致；保留原成果待修正。",
                group_id=group.group_id, member_ids=list(group.member_ids)))
    for table, field, kind in ((data.walers, "WalerID", "waler"), (data.struts, "StrutID", "support")):
        for row in table:
            identifier = str(row.get(field, "") or "").strip()
            if kind == "waler" and support.normalize_waler_type(row.get("material_spec")) == "RC" and (kind, identifier) not in selected:
                continue
            key = selected.get((kind, identifier))
            if key is None:
                missing.append({"member_kind": kind, "member_id": identifier})
            else:
                verdict = plan_verdicts[key]
                if kind == "waler":
                    violations.extend(verdict["issues"])
                    unavailable.extend(verdict.get("not_evaluable_reasons", []))
    conflicts = [{"member_kind": kind, "member_id": identifier, "plan_ids": list(ids)}
                 for (kind, identifier), ids in history.legacy_selection_conflicts.items()]
    for conflict in conflicts:
        if not any(item["member_kind"] == conflict["member_kind"] and item["member_id"] == conflict["member_id"] for item in missing):
            missing.append({"member_kind": conflict["member_kind"], "member_id": conflict["member_id"]})

    zones = sorted({str(row.get("Zoning", "") or "").strip() for row in data.struts})
    all_groups = {}
    for row in data.struts:
        group = str(row.get("SharedLayoutGroup", "") or "").strip()
        if group:
            all_groups.setdefault(group, []).append(row)
    for group, members in all_groups.items():
        member_zones = {str(row.get("Zoning", "") or "").strip() for row in members}
        if len(members) != 2 or len(member_zones) != 1:
            violations.append(_issue("shared_membership_invalid", f"雙路 {group} 必須有兩支且位於同一分區。", group_id=group))
    for zone in zones:
        members = {str(row.get("StrutID", "") or "").strip() for row in data.struts if str(row.get("Zoning", "") or "").strip() == zone}
        zone_missing = sorted(identifier for identifier in members if ("support", identifier) not in selected)
        zone_issues, zone_unavailable, boundaries = [], [], []
        for identifier in sorted(members):
            key = selected.get(("support", identifier))
            if key is not None:
                zone_issues.extend(plan_verdicts[key]["issues"])
                zone_unavailable.extend(plan_verdicts[key].get("not_evaluable_reasons", []))
        if not zone:
            zone_unavailable.append("未分區支撐沒有可完成的分區組合判定。")
        else:
            try:
                contract = context.zone(zone)
                units = {}
                complete_units = {}
                for unit in contract.ordered_units:
                    plans = []
                    complete_units[unit.unit_id] = all(("support", identifier) in selected for identifier in unit.member_ids)
                    for identifier in unit.member_ids:
                        key = selected.get(("support", identifier))
                        if key is None:
                            continue
                        try:
                            plans.append(_selected_support(data, records[key], plan_verdicts[key]))
                        except ResultContextUnavailable as exc:
                            zone_unavailable.append(f"{identifier}：{exc}")
                            complete_units[unit.unit_id] = False
                    if unit.require_shared_layout and len(plans) == 2 and tuple(plans[0].pieces) != tuple(plans[1].pieces):
                        zone_issues.append(_issue("shared_layout_mismatch", f"雙路 {unit.unit_id} 的實際共同排列不同。", member_ids=list(unit.member_ids)))
                    if plans:
                        facts = tuple(project_jack_fact(contract.common_frame, unit.unit_id, plan.support_id,
                                                       placement.piece_index, placement.center, placement.region_id)
                                      for plan in plans for placement in plan.jack_placements)
                        units[unit.unit_id] = support.SupportUnitCandidate(unit.unit_id, unit.member_ids, tuple(plans),
                            tuple(plans[0].jack_placements), unit.unit_id if unit.require_shared_layout else "", facts, True)
                for first, second in zip(contract.ordered_units, contract.ordered_units[1:]):
                    first_unit, second_unit = units.get(first.unit_id), units.get(second.unit_id)
                    complete = complete_units[first.unit_id] and complete_units[second.unit_id]
                    boundary = {"first_unit_id": first.unit_id, "second_unit_id": second.unit_id,
                                "complete": complete, "status": "incomplete", "comparisons": [], "minimum_mm": None}
                    if first_unit is not None and second_unit is not None:
                        try:
                            assessed = support.evaluate_support_unit_pair(first_unit, second_unit)
                        except (support.SupportUnitAssemblyError, ProjectionNumericUnresolved) as exc:
                            # One unresolved boundary must not hide independent,
                            # certifiable problems elsewhere in the same zone.
                            message = f"{first.unit_id}／{second.unit_id}：{exc}"
                            zone_unavailable.append(message)
                            boundary.update(status="not_evaluable", reason=message)
                            boundaries.append(boundary)
                            continue
                        boundary.update(status=assessed.status if complete else "incomplete",
                                        minimum_mm=assessed.distance if complete else None,
                                        comparisons=[{"first_member_id": pair.first_member_id, "second_member_id": pair.second_member_id,
                                            "first_piece_index": pair.first_piece_index, "second_piece_index": pair.second_piece_index,
                                            "distance": pair.distance, "valid": pair.valid} for pair in assessed.comparisons])
                        for pair in assessed.comparisons:
                            if not pair.valid:
                                zone_issues.append(_issue("jack_spacing", f"{pair.first_member_id}／{pair.second_member_id} Jack 間距 {pair.distance:g} mm 小於 {support.MIN_JACK_DISTANCE_BETWEEN_SUPPORTS} mm。",
                                    first_member_id=pair.first_member_id, second_member_id=pair.second_member_id,
                                    first_piece_index=pair.first_piece_index, second_piece_index=pair.second_piece_index, distance=pair.distance))
                    boundaries.append(boundary)
                if len(contract.ordered_units) == 1:
                    boundaries.append({"first_unit_id": contract.ordered_units[0].unit_id, "second_unit_id": None,
                                       "complete": not zone_missing, "status": "no_neighbor" if not zone_missing else "incomplete",
                                       "comparisons": [], "minimum_mm": None})
            except (ResultContextUnavailable, support.SupportUnitAssemblyError, ProjectionNumericUnresolved) as exc:
                zone_unavailable.append(f"分區 {zone}：{exc}")
        scope_state = _state(zone_issues, zone_unavailable, zone_missing)
        minima = [boundary["minimum_mm"] for boundary in boundaries if boundary["minimum_mm"] is not None]
        scopes.append({"zoning": zone, "state": scope_state, "missing_members": zone_missing,
                       "issues": zone_issues, "not_evaluable_reasons": zone_unavailable, "boundaries": boundaries,
                       "minimum_mm": min(minima) if minima and not zone_missing and not zone_unavailable else None})
        violations.extend(zone_issues)
        unavailable.extend(zone_unavailable)
    # Stable de-duplication preserves scope-local issues and complete known failures.
    unavailable = list(dict.fromkeys(unavailable))
    from .project_validation import ProjectDataValidator
    input_report = ProjectDataValidator().validate(data)
    return {"state": _state(violations, unavailable, missing), "issues": violations,
            "reason": "；".join([issue["message"] for issue in violations] + unavailable
                                + (["未完成：" + "、".join(item["member_id"] for item in missing)] if missing else [])),
            "complete": not missing and not unavailable, "missing_members": missing,
            "selection_conflicts": conflicts, "not_evaluable_reasons": unavailable, "scopes": scopes,
            "input_issues": [{"table": issue.table, "row_index": issue.row_index, "message": issue.message}
                             for issue in input_report.errors]}
