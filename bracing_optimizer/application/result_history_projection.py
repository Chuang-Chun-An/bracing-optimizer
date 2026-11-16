"""Read-only compatibility projections and legacy-container normalization.

These adapters do not evaluate engineering, resolve tails, or mutate input.
The schema-4 loader must validate its original contract before normalization.
"""

from __future__ import annotations

import copy
from collections import defaultdict
from typing import Mapping

from bracing_optimizer.algorithms import support
from .result_history import ResultHistory


_LAYOUT_FIELDS = {"pieces", "segments", "assignments", "tail_adjustment", "joints", "jack_placements", "gap", "steel_length", "shared_layout_plans"}
_VERDICT_FIELDS = {"valid", "reason", "legality", "validation_issues", "not_evaluable_checks", "details", "errors", "warnings", "manual_modified"}


def calculation_data(value: Mapping) -> dict:
    """Keep calculation facts without a second layout or a verdict journal."""
    return {key: copy.deepcopy(item) for key, item in value.items()
            if key not in _LAYOUT_FIELDS | _VERDICT_FIELDS | {"selected_plan", "retained_design_source"}}


def support_layout(plan, *, origin: str = "automatic", scope: str = "") -> dict:
    from .project_results import ProjectResultModel
    metadata = calculation_data(ProjectResultModel.serialize_support_plan(plan))
    metadata["scope"] = scope
    return {"member_kind": "support", "member_id": plan.support_id, "pieces": [(str(kind).strip().lower(), length) for kind, length in plan.pieces],
            "origin": origin, "calculation": metadata}


def waler_layout(identifier: str, result: Mapping, *, origin: str = "automatic") -> dict:
    from .project_results import ProjectResultModel
    plan = result.get("selected_plan")
    if not isinstance(plan, Mapping):
        raise ValueError(f"圍令 {identifier} 缺完整材料方案。")
    metadata = calculation_data(result)
    metadata["waler_plan"] = calculation_data(plan)
    link = result.get("shared_layout_candidate", plan.get("shared_layout_candidate"))
    if link is not None:
        from .waler_shared_link import validate_waler_shared_link
        metadata["shared_layout_candidate"] = validate_waler_shared_link(link, member_id=identifier)
        metadata["waler_plan"].pop("shared_layout_candidate", None)
    return {"member_kind": "waler", "member_id": identifier,
            "pieces": [(str(kind).strip().lower(), length) for kind, length in ProjectResultModel._waler_material_pieces(plan)], "origin": origin,
            "calculation": metadata}


def import_legacy_items(items: Mapping, calculated_at: str | None = None) -> ResultHistory:
    """Group all retained containers by exact set_id, across every scope."""
    from .project_results import ProjectResultModel
    from .support_design_sources import source_key
    groups = defaultdict(list)
    checked = defaultdict(list)
    provenance = {}
    for key, item in items.items():
        if item.get("type") == "support":
            retained = source_key(item)
            token = ("retained", retained) if retained is not None else ("container", key)
            original = item["result"]
            provenance.setdefault(token, {"support_calculations": []})["support_calculations"].append({
                "source_label": key, "total_score": getattr(original, "total_score", 0),
                "search_diagnostics": copy.deepcopy(getattr(original, "search_diagnostics", {}) or {})})
            identifiers = {plan.support_id for plan in original.plans}
            visibility = item.get("support_visibility", {})
            if not isinstance(visibility, dict) or not set(visibility) <= identifiers:
                raise ValueError("舊成果顯示引用包含未知支撐。")
            origins = item.get("lifecycle", {}).get("support_plan_origins", {})
            for plan in item["result"].plans:
                layout = support_layout(plan, origin=origins.get(plan.support_id, "unknown"),
                                        scope=item.get("lifecycle", {}).get("scope_key", key))
                visible = bool(item.get("visible", True)) and bool(item.get("support_visibility", {}).get(plan.support_id, True))
                groups[token].append((layout, visible))
        elif item.get("type") == "waler":
            identifier = ProjectResultModel.waler_result_identity(key, item)
            selection = item.get("lifecycle", {}).get("global_selection_provenance")
            token = ("global", selection["selection_id"]) if isinstance(selection, dict) and selection.get("selection_id") else ("container", key)
            if selection:
                provenance[token] = {"global_selection": copy.deepcopy(selection)}
            layout = waler_layout(identifier, item["result"], origin="manual" if item["result"].get("manual_modified") else "unknown")
            groups[token].append((layout, bool(item.get("visible", True))))
        else:
            raise ValueError("未知舊成果種類。")
    history = ResultHistory()
    for token, layouts in groups.items():
        batch_id = history.adopt([value for value, _ in layouts], source="legacy-import",
                                 event_id="legacy:" + str(token), calculated_at=None,
                                 provenance={"legacy_source": list(token), **provenance.get(token, {})})
        for plan_id, (_, visible) in zip(history.batches[batch_id].plan_ids, layouts):
            if visible:
                checked[history.plan_records[plan_id].member].append(plan_id)
    # Adoption selects newly calculated plans. Import restores exact effective
    # old selection instead; unresolved old duplicates are retained explicitly.
    data = history.to_data()
    data["selected_plan_ids"] = [{"member_kind": kind, "member_id": identifier, "plan_id": ids[0]}
                                 for (kind, identifier), ids in checked.items() if len(ids) == 1]
    data["legacy_selection_conflicts"] = [{"member_kind": kind, "member_id": identifier, "plan_ids": ids}
                                         for (kind, identifier), ids in checked.items() if len(ids) > 1]
    return ResultHistory.from_data(data)


def project_items(history: ResultHistory, context: Mapping | None = None) -> dict:
    """Return detached old-shaped data; all editing returns to history APIs."""
    from .result_lifecycle import ensure_lifecycle
    context = context or {}
    records, selected, verdicts = history.plan_records, history.selected_plan_ids, history.current_validation
    projected = {}
    for batch in history.batches.values():
        support_plans, support_ids, visibility, origins, states = [], {}, {}, {}, {}
        for plan_id in batch.plan_ids:
            record = records[plan_id]
            meta = record.calculation
            current = context.get(record.member, {})
            verdict = verdicts["plans"][plan_id]
            reason = verdict.get("reason", "")
            checked = selected.get(record.member) == plan_id
            if record.member_kind == "support":
                piles = list(current.get("pile_centers", meta.get("pile_centers", [])))
                pieces = list(record.pieces)
                required = current.get("total_length")
                plan = support.SupportPlan(record.member_id, pieces, support.get_joint_positions(pieces),
                    required - sum(value for _, value in pieces) if required is not None else 0,
                    support.get_jack_placements(pieces, piles), meta.get("score", 0), verdict["state"] == "passed",
                    pile_centers=piles, waler_centers=list(current.get("waler_centers", meta.get("waler_centers", []))),
                    reason=reason, breakdown=meta.get("breakdown", {}),
                    material_spec=current.get("material_spec", meta.get("material_spec", "")),
                    shared_layout_group=current.get("shared_layout_group", meta.get("shared_layout_group", "")))
                support_plans.append(plan)
                support_ids[record.member_id] = plan_id
                visibility[record.member_id] = checked
                origins[record.member_id] = record.origin
                states[record.member_id] = copy.deepcopy(verdict)
            else:
                pieces = list(record.pieces)
                plan = {**meta.get("waler_plan", {}), "pieces": pieces,
                        "segments": [length for kind, length in pieces if kind == "steel"],
                        "tail_adjustment": sum(length for kind, length in pieces if kind == "shim"),
                        "valid": verdict["state"] == "passed", "reason": reason,
                        "legality": {"valid": verdict["state"] == "passed", "summary": reason}}
                segments = plan["segments"]
                plan["joints"] = [sum(segments[:index]) for index in range(1, len(segments))]
                if current.get("total_length") is not None:
                    plan["gap"] = current["total_length"] - sum(length for _, length in pieces)
                result = {key: value for key, value in meta.items() if key != "waler_plan"}
                result.update(waler_id=record.member_id, selected_plan=plan, manual_modified=record.origin == "manual")
                if "diagnostics" in batch.provenance:
                    result["global_search_diagnostics"] = batch.provenance["diagnostics"]
                if "material_spec" in current:
                    result["material_spec"] = current["material_spec"]
                if "total_length" in current:
                    result["required_length"] = current["total_length"]
                if "forbidden_points" in current:
                    result["forbidden_points"] = list(current["forbidden_points"])
                for name in ("min_piece_length", "max_piece_length", "joint_clearance", "max_gap"):
                    if name in current:
                        result[name] = current[name]
                projected[plan_id] = {"type": "waler", "result": result, "visible": checked,
                                      "plan_id": plan_id, "batch_id": batch.batch_id, "current_validation": verdict}
                lifecycle = ensure_lifecycle(projected[plan_id], record.member_id, [record.member_id])
                lifecycle["engineering_assessment"] = "preserved" if verdict["state"] == "passed" else "invalidated"
                lifecycle["optimization_assessment"] = "invalidated"
        if support_plans:
            combination = verdicts["combination"]
            item = {"type": "support", "result": support.GlobalSolution(support_plans, 0, combination["state"] == "passed", reason=combination.get("reason", "")),
                    "visible": True, "support_visibility": visibility, "plan_ids": support_ids,
                    "batch_id": batch.batch_id, "current_validation": states}
            scopes = {context.get(records[key].member, {}).get("scope", records[key].calculation.get("scope", ""))
                      for key in batch.plan_ids if records[key].member_kind == "support"}
            scope = next(iter(scopes)) if len(scopes) == 1 else ""
            current_ids = sorted(identifier for (kind, identifier), value in context.items()
                                 if kind == "support" and value.get("scope") == scope) or list(support_ids)
            lifecycle = ensure_lifecycle(item, scope, current_ids)
            lifecycle.update(support_plan_origins=origins, evaluated_member_ids=[],
                             engineering_assessment="invalidated", optimization_assessment="invalidated")
            projected[batch.batch_id] = item
    return projected


def current_projection_context(data, history: ResultHistory) -> dict:
    """Resolve display facts once per physical member, without layout evaluation."""
    from .result_validation_context import CurrentResultContext, ResultContextUnavailable
    from .project_mapper import ProjectRowMapper
    resolver = CurrentResultContext(data)
    contexts = {(kind, str(row.get(field, ""))): {"material_spec": row.get("material_spec", ""),
                "scope": row.get("Zoning", ""), "shared_layout_group": row.get("SharedLayoutGroup", "")}
                for table, field, kind in (("struts", "StrutID", "support"), ("walers", "WalerID", "waler"))
                for row in data.rows(table)}
    resolved = set()
    for record in history.plan_records.values():
        if record.member in resolved:
            continue
        resolved.add(record.member)
        table, field = ("struts", "StrutID") if record.member_kind == "support" else ("walers", "WalerID")
        row = next((item for item in data.rows(table) if item.get(field) == record.member_id), {})
        facts = {"material_spec": row.get("material_spec", ""), "scope": row.get("Zoning", ""),
                 "shared_layout_group": row.get("SharedLayoutGroup", "")}
        axis = ProjectRowMapper.waler(row).axis
        if axis is not None and axis.length > 0:
            facts["total_length"] = int(round(axis.length))
        try:
            current = resolver.support(record.member_id) if record.member_kind == "support" else resolver.waler(record.member_id)
            facts.update(total_length=current.total_length, material_spec=current.material_spec)
            if record.member_kind == "support":
                facts.update(pile_centers=list(current.pile_centers), waler_centers=list(current.waler_centers))
            else:
                from bracing_optimizer.algorithms import wales
                options = wales.Config(total_length=current.total_length, support_points=list(current.forbidden_points))
                facts.update(forbidden_points=list(current.forbidden_points),
                             min_piece_length=options.min_piece_length, max_piece_length=options.max_piece_length,
                             joint_clearance=options.joint_clearance_to_support, max_gap=options.max_gap)
        except ResultContextUnavailable:
            pass
        contexts[record.member] = facts
    return contexts
