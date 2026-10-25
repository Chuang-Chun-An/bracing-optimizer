"""Immutable session inputs for reoptimizing one checked-context support unit.

Selection is application workflow. Geometry and physical spacing retain their
existing Domain/Algorithms owners; no local comparison report is persisted.
"""
from __future__ import annotations

import copy
import math
from dataclasses import asdict, dataclass

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.engineering_facts import scoped_zone_data
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_input_builder import (
    SupportInputBuilder, SupportOptimizationUnit, SupportZoneInput,
)
from bracing_optimizer.domain.support_adjacency import NUMERIC_EPSILON


class SupportSourceSelectionRequired(ValueError):
    def __init__(self, result_ids: tuple[str, ...]):
        self.result_ids = result_ids
        super().__init__("同一分區有多個成果容器，請明確選擇本次替換來源。")


def semantic_value(value):
    """Normalize session facts without retaining mutable model references."""
    if isinstance(value, dict):
        return tuple((key, semantic_value(item)) for key, item in sorted(value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(semantic_value(item) for item in value)
    return value


@dataclass(frozen=True)
class FixedSupportNeighbor:
    relation: str
    unit: support.SupportUnitCandidate | None
    sources: tuple[tuple[str, str], ...] = ()

    @property
    def member_ids(self) -> tuple[str, ...]:
        return self.unit.member_ids if self.unit is not None else ()


@dataclass(frozen=True)
class SingleSupportInput:
    zoning: str
    support_id: str
    result_id: str
    zone: SupportZoneInput
    target: SupportOptimizationUnit
    neighbors: tuple[FixedSupportNeighbor, ...]
    baseline: tuple
    source_result_id: str | None
    uses_history: bool = False
    target_has_history: bool = False
    neighbor_display_order: tuple[str, str] = ("前側", "後側")

    @property
    def is_initial(self) -> bool:
        return not self.target_has_history if self.uses_history else self.source_result_id is None


def support_neighbor_display_order(row_direction: tuple[float, float]) -> tuple[str, str]:
    """Return internal side keys in left-to-right (or bottom-to-top) display order."""
    x, y = row_direction
    if x > NUMERIC_EPSILON or (abs(x) <= NUMERIC_EPSILON and y > 0):
        return ("前側", "後側")
    return ("後側", "前側")


def _checked_plan(config: support.SupportConfig, plan: support.SupportPlan) -> support.SupportPlan:
    """Validate saved physical facts without changing its engineering verdict."""
    if plan.shared_layout_group != config.shared_layout_group:
        raise ValueError(f"支撐 {config.support_id} 的成果共同布局關係已改變。")
    for kind, length in plan.pieces:
        if (kind not in {"steel", "jack", "shim"} or isinstance(length, bool)
                or not isinstance(length, (int, float)) or not math.isfinite(length) or length <= 0):
            raise ValueError(f"支撐 {config.support_id} 的材料資料無法解析。")
    expected = support.get_jack_placements(plan.pieces, config.pile_centers)
    if len(expected) != len(plan.jack_placements):
        raise ValueError(f"支撐 {config.support_id} 的 Jack 資料不完整。")
    for actual, projected in zip(plan.jack_placements, expected):
        if (actual.piece_index != projected.piece_index or actual.region_id != projected.region_id
                or not isinstance(actual.center, (int, float)) or isinstance(actual.center, bool)
                or not math.isfinite(actual.center) or not math.isclose(
                    actual.center, projected.center, rel_tol=0,
                    abs_tol=support.SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM)):
            raise ValueError(f"支撐 {config.support_id} 的 Jack 位置與材料排列不一致。")
    return copy.deepcopy(plan)


class SingleSupportInputBuilder:
    def __init__(self, support_builder: SupportInputBuilder | None = None):
        self.support_builder = support_builder or SupportInputBuilder()

    def build(
        self, data: ProjectDataModel, results: ProjectResultModel, support_id: str,
        result_id: str | None = None,
        *, initial_result_id: str | None = None,
    ) -> SingleSupportInput:
        from .elevation_validation import require_valid_project
        require_valid_project(data)
        row = next((row for row in data.struts if row.get("StrutID") == support_id), None)
        if row is None:
            raise ValueError(f"找不到支撐 {support_id}。")
        zoning = str(row.get("Zoning", "") or "").strip()
        if not zoning:
            raise ValueError("請先指定支撐分區，再執行單支支撐配置。")
        zone = self.support_builder.build_geometry_zone(data, zoning)
        scoped = scoped_zone_data(data, zoning)
        target_index = next(i for i, unit in enumerate(zone.units) if support_id in unit.member_ids)
        target = zone.units[target_index]
        members = tuple(config.support_id for config in zone.configs)
        canonical = results._history is not None
        containers = () if canonical else results.support_result_containers(zoning, members)
        source_result_id = None if canonical else result_id
        if canonical:
            if initial_result_id is not None and initial_result_id in results.result_items:
                raise ValueError("預計新增的成果識別已被占用，請關閉後重新計算。")
            result_id = initial_result_id or self._new_result_id(results, zoning)
        elif result_id is None:
            if len(containers) > 1:
                raise SupportSourceSelectionRequired(containers)
            source_result_id = containers[0] if containers else None
            if source_result_id is None and initial_result_id in results.result_items:
                raise ValueError("預計新增的成果識別已被占用，請關閉後重新計算。")
            result_id = source_result_id or initial_result_id or self._new_result_id(results, zoning)
        elif result_id not in containers:
            raise ValueError("所選成果容器已移除或不屬於目前分區。")
        sources = results.visible_support_sources(members, project_data=data)
        conflicts = results.enable_history().legacy_selection_conflicts if canonical else {}
        neighbors = []
        for relation, indices in (
            ("前側", range(target_index - 1, -1, -1)),
            ("後側", range(target_index + 1, len(zone.units))),
        ):
            neighbor = next((zone.units[i] for i in indices
                             if any(sources[member] or ("support", member) in conflicts for member in zone.units[i].member_ids)), None)
            if neighbor is None:
                neighbors.append(FixedSupportNeighbor(relation, None))
                continue
            checked = {}
            identities = []
            for config in neighbor.configs:
                selected = sources[config.support_id]
                if ("support", config.support_id) in conflicts:
                    raise ValueError(f"鄰支 {config.support_id} 的舊檔勾選多個方案，請先保留一個。")
                if len(selected) > 1:
                    names = "、".join(source for source, _plan in selected)
                    raise ValueError(f"鄰支 {config.support_id} 勾選多個方案（{names}），請先保留一個。")
                if selected:
                    source_id, plan = selected[0]
                    checked[config.support_id] = [_checked_plan(config, plan)]
                    identities.append((source_id, config.support_id))
            assembled = support.assemble_support_unit_candidates(
                neighbor.unit_id, checked,
                require_shared_layout=neighbor.require_shared_layout and len(checked) == 2,
                common_frame=zone.adjacency_contract.common_frame,
            )
            if len(assembled) != 1:
                raise ValueError(f"鄰支雙路單位 {neighbor.unit_id} 的已勾排列不一致。")
            neighbors.append(FixedSupportNeighbor(relation, assembled[0], tuple(identities)))

        source_item = results.support_item_view(source_result_id)
        old_plans = ({member: values[0][1] for member, values in sources.items() if len(values) == 1}
                     if canonical else {plan.support_id: plan for plan in source_item["result"].plans}
                     if source_item is not None else {})
        geometry_fields = ("StrutID", "Zoning", "StartX", "StartY", "EndX", "EndY",
                           "SharedLayoutGroup", "FromWaler", "ToWaler")
        baseline = (
            zoning, support_id, result_id, source_result_id,
            tuple(semantic_value(asdict(config)) for config in target.configs),
            tuple(sorted(tuple(row.get(field) for field in geometry_fields) for row in scoped.struts)),
            tuple((member, semantic_value(old_plans[member].pieces) if member in old_plans else None)
                  for member in target.member_ids),
            tuple((member, tuple(source for source, _plan in sources[member])) for member in sorted(members)),
            tuple((neighbor.relation, neighbor.sources,
                   tuple((plan.support_id, semantic_value(plan.pieces),
                          tuple((jack.piece_index, jack.center, jack.region_id)
                                for jack in plan.jack_placements)) for plan in neighbor.unit.plans)
                   if neighbor.unit is not None else ()) for neighbor in neighbors),
        )
        return SingleSupportInput(zoning, support_id, result_id, copy.deepcopy(zone),
                                  copy.deepcopy(target), tuple(neighbors), baseline, source_result_id,
                                  canonical, any(record.member_kind == "support" and record.member_id in target.member_ids
                                                 for record in results.plan_records.values()),
                                  neighbor_display_order=support_neighbor_display_order(
                                      zone.adjacency_contract.row_direction))

    @staticmethod
    def _new_result_id(results: ProjectResultModel, zoning: str) -> str:
        candidate = zoning
        index = 1
        while candidate in results.result_items:
            candidate = f"{zoning}-單支成果{index}"
            index += 1
        return candidate
