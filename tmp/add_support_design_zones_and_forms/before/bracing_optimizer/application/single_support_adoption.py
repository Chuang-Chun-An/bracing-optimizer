"""Prepare one atomic support replacement; session checks never enter storage."""
from __future__ import annotations

import copy
from dataclasses import dataclass

from bracing_optimizer.algorithms import support
from bracing_optimizer.application import result_lifecycle
from bracing_optimizer.application.optimize_single_support import (
    OptimizeSingleSupportResult, check_single_support_candidate,
)
from bracing_optimizer.application.plan_editing import SupportPlanEditing
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.application.solver_input_builder import InventoryLookup, UNLIMITED_INVENTORY_QTY
from bracing_optimizer.application.support_comparison import complete_common_result


@dataclass(frozen=True)
class SingleSupportAdoption:
    changed: bool
    project_results: ProjectResultModel
    changed_member_ids: tuple[str, ...] = ()


def stage_single_support_adoption(
    data: ProjectDataModel, results: ProjectResultModel,
    search: OptimizeSingleSupportResult, candidate_index: int,
) -> SingleSupportAdoption:
    """Revalidate against current state, then build all metadata before commit."""
    if not 0 <= candidate_index < len(search.candidates):
        raise ValueError("請選擇本輪有效的候選方案。")
    original = search.input
    current = SingleSupportInputBuilder().build(
        data, results, original.support_id, original.source_result_id,
        initial_result_id=original.result_id if original.is_initial else None,
    )
    if current.baseline != original.baseline:
        raise ValueError("工程輸入、成果或勾選狀態已變更，請關閉後重新計算。")
    selected = search.candidates[candidate_index]
    pieces = SupportPlanEditing._normalize_pieces(selected.plan.pieces)
    by_member = {}
    for config in current.target.configs:
        validation = SupportPlanEditing.validate_pieces(config, pieces)
        if not validation.valid:
            raise ValueError(validation.message)
        plan = support.evaluate_single_support(config, list(pieces))
        if not plan.valid or plan.reason or not support.plan_matches_jack_targets(config, plan):
            raise ValueError(f"支撐 {config.support_id} 不符合目前自動配置條件。")
        by_member[config.support_id] = [plan]
    units = support.assemble_support_unit_candidates(
        current.target.unit_id, by_member,
        require_shared_layout=current.target.require_shared_layout,
        common_frame=current.zone.adjacency_contract.common_frame,
    )
    if len(units) != 1:
        raise ValueError("共同布局無法建立唯一方案。")
    checked = check_single_support_candidate(current, units[0])
    if not all(check.valid for check in checked.checks):
        raise ValueError("候選與目前已勾鄰支的投影間距不足。")
    source = results.result_items.get(current.source_result_id)
    old = {plan.support_id: plan for plan in source["result"].plans} if source is not None else {}
    changed = tuple(identifier for identifier in current.target.member_ids
                    if identifier not in old or
                    SupportPlanEditing._normalize_pieces(old[identifier].pieces) != pieces)
    if not changed:
        return SingleSupportAdoption(False, results)

    staged = copy.deepcopy(results)
    if current.is_initial:
        staged.result_items[current.result_id] = {
            "type": "support", "result": support.GlobalSolution([], 0, False), "visible": True,
        }
    item = staged.result_items[current.result_id]
    solution = item["result"]
    replacements = {plan.support_id: plan for plan in units[0].plans}
    solution.plans = [replacements.pop(plan.support_id, plan) for plan in solution.plans]
    solution.plans.extend(replacements.values())
    visibility = item.setdefault("support_visibility", {})
    for identifier in current.target.member_ids:
        visibility[identifier] = (results.support_plan_visible(source, identifier)
                                  if identifier in old else True)
    if any(identifier not in old for identifier in current.target.member_ids):
        # A newly checked member must also enable its container. Freeze the
        # previous fallback first so hidden retained members stay hidden.
        for identifier in old:
            visibility.setdefault(identifier, results.support_plan_visible(source, identifier))
        item["visible"] = True
    all_ids = tuple(config.support_id for config in current.zone.configs)
    complete = set(all_ids) == {plan.support_id for plan in solution.plans}
    metadata = result_lifecycle.ensure_lifecycle(item, current.zoning, all_ids)
    if current.is_initial:
        metadata["evaluated_member_ids"] = []
    result_lifecycle.set_origins(item, changed, "automatic", scope=current.zoning)
    result_lifecycle.invalidate(item, current.zoning, all_ids, changed,
                                engineering=not complete, optimization=True)
    if complete:
        full_units = SupportPlanEditing._assemble_solution_units(solution, current.zone)
        SupportPlanEditing.recalculate_global_solution(solution, unit_candidates=full_units)
        complete_common_result(solution, full_units)
        metadata["engineering_assessment"] = "preserved"
        metadata["evaluated_member_ids"] = list(all_ids)
    from .elevation_rule_evidence import stamp_elevation_evidence
    stamp_elevation_evidence(data, item, current.target.member_ids)
    summary = staged.build_material_summary(
        staged.collect_visible_material_usage(), InventoryLookup(data.inventory).quantity,
        unlimited_quantity=UNLIMITED_INVENTORY_QTY,
    )
    staged.mark_updated(summary)
    return SingleSupportAdoption(True, staged, changed)
