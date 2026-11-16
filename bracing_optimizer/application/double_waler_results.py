"""Stage complete shared candidates against the current two formal members."""
from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from uuid import uuid4

from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from .optimize_waler_pair import (
    WalerPairCandidate, OptimizeWalerPair, OptimizeWalerPairRequest, build_waler_pair_input, _json,
)
from .project_data import ProjectDataModel
from .waler_shared_link import validate_waler_shared_link


def validate_current_waler_pair_candidate(data: ProjectDataModel, link: Mapping, plans: Sequence[Mapping], targets):
    link = validate_waler_shared_link(link)
    context = build_waler_pair_input(data, link["member_ids"][0])
    if (context is None or context.member_ids != tuple(link["member_ids"])
            or context.signature != link["input_signature"] or len(plans) != 2):
        raise ValueError("雙圍令工程／分組／方向／伙伴條件已改變，請重新計算。")
    candidate = WalerPairCandidate(context.signature, context.member_ids, _json(plans))
    if candidate.link != link:
        raise ValueError("雙圍令候選與兩支方案的對應已失效。")
    targets = targets or {"short": .2, "mid": .5, "long": .3}
    ratios = MaterialRatioTargets.normalized(*(float(targets[key]) for key in ("short", "mid", "long")))
    evaluated = OptimizeWalerPair().evaluate_order(OptimizeWalerPairRequest(context, ratios),
                                                  tuple(plans[0].get("segments", ())))
    if evaluated is None or evaluated.plans_json != candidate.plans_json:
        raise ValueError("共同候選未通過兩支目前工程條件，未套用任何成果。")
    return context, candidate


def stage_double_waler_single_result(source, data: ProjectDataModel, result: Mapping):
    from .project_results import SingleWalerApplyPlan
    from .result_history_projection import waler_layout
    selected = result.get("selected_plan")
    if not isinstance(selected, Mapping):
        raise ValueError("請先選擇完整雙圍令共同候選。")
    link = selected.get("shared_layout_candidate")
    plans = selected.get("shared_layout_plans")
    if not isinstance(plans, (list, tuple)) or len(plans) != 2 or not all(isinstance(plan, Mapping) for plan in plans):
        raise ValueError("雙圍令缺少伙伴方案，禁止只採用半組。")
    context, candidate = validate_current_waler_pair_candidate(data, link, plans, result.get("ratio_targets"))
    layouts = []
    for item, plan in zip(context.inputs, candidate.plans):
        payload = {"waler_id": item.waler_id, "selected_plan": plan,
                   "shared_layout_candidate": candidate.link, "required_length": item.total_length,
                   "material_spec": item.material_spec, "forbidden_points": list(item.forbidden_points),
                   "ratio_targets": copy.deepcopy(result.get("ratio_targets")),
                   "candidate_rank": result.get("candidate_rank", 1), "result_series": "single",
                   "joint_clearance": 300, "min_piece_length": 1000, "max_piece_length": 10000,
                   "search_diagnostics": copy.deepcopy(result.get("search_diagnostics"))}
        layouts.append(waler_layout(item.waler_id, payload))
    staged = copy.deepcopy(source)
    staged.enable_history()
    before = len(staged.batches)
    staged.adopt_batch(layouts, source="single-waler", event_id=result.get("adoption_event_id") or str(uuid4()))
    return SingleWalerApplyPlan(staged.result_items, context.member_ids[0], 2, False,
                                result.get("search_diagnostics"), staged, len(staged.batches) != before,
                                context.member_ids)


def validate_global_waler_pairs(data: ProjectDataModel, global_result) -> None:
    from .waler_group_contract import require_waler_group_contract
    selected = {candidate.waler_id: candidate for candidate in global_result.solution.selected_candidates}
    contract = require_waler_group_contract(data, target_ids=frozenset(selected))
    checked = set()
    for group in contract.groups:
        if not all(identifier in selected for identifier in group.member_ids):
            raise ValueError("全域候選缺少完整雙圍令，未套用任何成果。")
        first, second = (selected[identifier].payload for identifier in group.member_ids)
        link = first.get("shared_layout_candidate")
        if link != second.get("shared_layout_candidate") or link is None:
            raise ValueError("全域雙圍令候選 link 不一致，禁止混搭。")
        plans = tuple({key: value for key, value in payload.items() if key != "shared_layout_candidate"}
                      for payload in (first, second))
        validate_current_waler_pair_candidate(data, link, plans, global_result.diagnostics.target_ratio)
        checked.update(group.member_ids)
    if any(candidate.payload.get("shared_layout_candidate") is not None and identifier not in checked
           for identifier, candidate in selected.items()):
        raise ValueError("候選中的共同關係已與目前 Project 分組不同。")


def select_waler_shared_history(history, data: ProjectDataModel, identifier: str, plan_id: str | None) -> bool:
    """Select exact historical partners; current rows alone determine grouping."""
    from .waler_group_contract import require_waler_group_contract
    rows = [row for row in data.walers if str(row.get("WalerID", "")).strip() == identifier]
    if len(rows) != 1:
        raise ValueError("目前圍令編號無法唯一對應。")
    group_id = str(rows[0].get("SharedLayoutGroup", "") or "").strip()
    if not group_id:
        return history.select(("waler", identifier), plan_id)
    ids = {str(row.get("WalerID", "")).strip() for row in data.walers
           if str(row.get("SharedLayoutGroup", "") or "").strip() == group_id}
    if len(ids) != 2:
        raise ValueError("目前雙圍令組不完整，無法執行整組選用。")
    if plan_id is None:
        changed = False
        for member_id in sorted(ids):
            changed = history.select(("waler", member_id), None) or changed
        return changed
    require_waler_group_contract(data, target_ids=frozenset(ids))
    record = history.plan_records.get(plan_id)
    if record is None or record.member != ("waler", identifier):
        raise ValueError("所選圍令歷史方案已失效。")
    link = record.calculation.get("shared_layout_candidate")
    if link is None or set(validate_waler_shared_link(link)["member_ids"]) != ids:
        raise ValueError("舊成果沒有可追溯的共同候選對應，不能只選半組或猜配伙伴。")
    matches = [plan for plan in history.plan_records.values() if plan.batch_id == record.batch_id
               and plan.member_kind == "waler" and plan.member_id in ids
               and plan.calculation.get("shared_layout_candidate") == link]
    if len(matches) != 2 or {plan.member_id for plan in matches} != ids or matches[0].pieces != matches[1].pieces:
        raise ValueError("共同歷史伙伴缺失或排列不一致，未變更選用。")
    changed = False
    for plan in matches:
        changed = history.select(plan.member, plan.plan_id) or changed
    return changed
