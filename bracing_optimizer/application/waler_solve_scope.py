"""Read-only Waler operation scopes derived from the canonical design settings."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from bracing_optimizer.domain.support_design import SupportDesignSettings
from .optimize_waler import is_rc_waler_material, partition_waler_optimization_inputs

if TYPE_CHECKING:
    from .project_data import ProjectDataModel
    from .solver_input_builder import WalerProblemInput


@dataclass(frozen=True)
class WalerSolveScope:
    zone_id: str
    zone_name: str = field(compare=False)
    owned_ids: tuple[str, ...]
    eligible_ids: tuple[str, ...]
    rc_ids: tuple[str, ...] = ()
    issues: tuple[tuple[str, str], ...] = ()

    @property
    def label(self) -> str:
        detail = f"，設定未完成 {len(self.issues)}" if self.issues else ""
        return (f"{self.zone_name}（圍令 {len(self.owned_ids)}，"
                f"non-RC {len(self.eligible_ids)}{detail}）")

    @property
    def provenance(self) -> dict:
        return {"version": 1, "mode": "design-zone", "zone_name_at_calculation": self.zone_name}


def uses_waler_design_zones(data: ProjectDataModel) -> bool:
    settings = data.support_design_settings
    if settings is None or isinstance(settings, SupportDesignSettings):
        return False
    if not isinstance(settings, MemberDesignSettings):
        raise ValueError("無法識別設計分區設定，不能退回全部求解。")
    return True


def resolve_waler_scope(data: ProjectDataModel, zone_id: str) -> WalerSolveScope:
    if not uses_waler_design_zones(data):
        raise ValueError("目前專案尚未使用圍令設計分區。")
    data.validate_support_design_settings()
    settings = data.support_design_settings
    zone = next((zone for zone in settings.zones if zone.id == zone_id), None)
    if zone is None:
        raise ValueError("設計分區已不存在，請重新選擇。")
    owned, eligible, rc, issues = [], [], [], []
    for row in data.walers:
        identifier = str(row.get("WalerID", "") or "").strip()
        if not identifier:
            continue
        design = resolve_member_design(settings, "waler", identifier)
        if design.zone_id != zone.id:
            continue
        owned.append(identifier)
        if design.readiness_reason:
            issues.append((identifier, design.readiness_reason))
        elif is_rc_waler_material(design.material_spec):
            rc.append(identifier)
        else:
            eligible.append(identifier)
    return WalerSolveScope(zone.id, zone.name, tuple(owned), tuple(eligible), tuple(rc), tuple(issues))


def waler_scope_choices(data: ProjectDataModel) -> tuple[WalerSolveScope, ...]:
    if not uses_waler_design_zones(data):
        return ()
    return tuple(resolve_waler_scope(data, zone.id) for zone in data.support_design_settings.zones)


def require_complete_waler_units(data: ProjectDataModel, scope: WalerSolveScope) -> None:
    """Never enlarge a zone to complete an indivisible shared-layout unit."""
    from .waler_group_contract import require_waler_group_contract
    eligible = frozenset(scope.eligible_ids)
    contract = require_waler_group_contract(data, target_ids=eligible)
    for group in contract.groups:
        if not set(group.member_ids) <= eligible:
            raise ValueError(f"分區 {scope.zone_name} 的雙圍令群組 {group.group_id} 跨區："
                             + "、".join(group.member_ids) + "；請先修正分區，不能拆開求解。")


def validate_waler_scope_result(data: ProjectDataModel | None, result) -> None:
    """Compare against caller-owned scope/inputs before any result mutation."""
    scope = getattr(result, "solve_scope", None)
    baseline = tuple(getattr(result, "request_inputs", ()))
    if scope is None:
        if data is not None and uses_waler_design_zones(data):
            raise ValueError("分區圍令成果缺少本次求解範圍。")
        if not baseline:
            return  # Pre-scope legacy result adapters retain their original contract.
        baseline, _ = partition_waler_optimization_inputs(baseline)
    elif not isinstance(scope, WalerSolveScope) or data is None:
        raise ValueError("採用分區圍令成果需要目前完整 Project 與有效範圍。")
    from .solver_input_builder import WalerInputBuilder, validate_waler_forbidden_points
    for record in result.local_results:
        # Name the offending Waler field before broader set/signature checks.
        validate_waler_forbidden_points(
            record.waler_input.forbidden_points, waler_id=record.waler_input.waler_id,
        )
    if scope is not None:
        current = resolve_waler_scope(data, scope.zone_id)
        if current != scope:
            raise ValueError("圍令分區成員或設定已變更，請重新計算。")
        inputs = tuple(WalerInputBuilder.build_zone(data, scope.zone_id).values())
    elif data is not None:
        inputs, _ = partition_waler_optimization_inputs(tuple(WalerInputBuilder.build_all(data).values()))
    else:
        inputs = baseline
    if inputs != baseline:
        raise ValueError("圍令工程或材料條件已變更，請重新計算。")
    ids = tuple(candidate.waler_id for candidate in result.solution.selected_candidates)
    records = tuple(record.waler_input for record in result.local_results)
    expected_ids = scope.eligible_ids if scope is not None else tuple(item.waler_id for item in baseline)
    if (len(ids) != len(set(ids)) or set(ids) != set(expected_ids)
            or len(records) != len(baseline) or {item.waler_id: item for item in records}
            != {item.waler_id: item for item in baseline}):
        raise ValueError("分區圍令成果與本次完整參與集合不一致，未採用任何方案。")
    targets = getattr(result, "request_ratio_targets", None)
    if targets is None or dict(result.diagnostics.target_ratio) != targets.as_dict():
        raise ValueError("分區圍令成果的比例目標與本次請求不一致。")
