"""Prepare one atomic support replacement; session checks never enter storage."""
from __future__ import annotations

import copy
from dataclasses import dataclass

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.optimize_single_support import (
    OptimizeSingleSupportResult, check_single_support_candidate,
)
from bracing_optimizer.application.plan_editing import SupportPlanEditing
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.application.solver_input_builder import InventoryLookup, UNLIMITED_INVENTORY_QTY


@dataclass(frozen=True)
class SingleSupportAdoption:
    changed: bool
    project_results: ProjectResultModel
    changed_member_ids: tuple[str, ...] = ()
    batch_id: str | None = None


def stage_single_support_adoption(
    data: ProjectDataModel, results: ProjectResultModel,
    search: OptimizeSingleSupportResult, candidate_index: int,
) -> SingleSupportAdoption:
    """Revalidate against current state, then build all metadata before commit."""
    if not 0 <= candidate_index < len(search.candidates):
        raise ValueError("請選擇本輪有效的候選方案。")
    if any(batch.event_id == search.adoption_event_id for batch in results.batches.values()):
        return SingleSupportAdoption(False, results)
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
    from .result_history_projection import support_layout
    staged = copy.deepcopy(results)
    batch_id = staged.adopt_batch([support_layout(plan, scope=current.zoning) for plan in units[0].plans],
                                  source="single-support", event_id=search.adoption_event_id)
    staged.refresh_history_projection(data)
    summary = staged.build_material_summary(
        staged.collect_visible_material_usage(), InventoryLookup(data.inventory).quantity,
        unlimited_quantity=UNLIMITED_INVENTORY_QTY,
    )
    staged.persisted_payload = staged.to_payload(summary)
    return SingleSupportAdoption(True, staged, tuple(current.target.member_ids), batch_id)
