"""Read-only preparation diagnostics, separate from editable data validity."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from bracing_optimizer.algorithms.support import get_jack_region_count
from bracing_optimizer.application.optimize_waler import is_rc_waler_material
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_validation import ValidationIssue
from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from .input_issue_locations import InputIssueLocation
from bracing_optimizer.application.solver_input_builder import (
    InventoryLookup,
    SolverInputBuildError,
    SupportInputBuilder,
    format_support_input_build_error,
)


class CalculationOperation(str, Enum):
    SINGLE_WALER = "single_waler"
    GLOBAL_WALER = "global_waler"
    WALER_ZONE = "waler_zone"
    SINGLE_SUPPORT = "single_support"
    SUPPORT_ZONE = "support_zone"


WALER_OPERATIONS = (CalculationOperation.SINGLE_WALER, CalculationOperation.GLOBAL_WALER,
                    CalculationOperation.WALER_ZONE)
SUPPORT_OPERATIONS = (CalculationOperation.SINGLE_SUPPORT, CalculationOperation.SUPPORT_ZONE)


@dataclass(frozen=True)
class ScopedReadinessIssue:
    issue: ValidationIssue
    operations: tuple[CalculationOperation, ...]
    member_ids: tuple[str, ...] = ()
    zoning: str | None = None

    def blocks(self, operation: CalculationOperation, members: tuple[str, ...], zoning: str) -> bool:
        if operation not in self.operations:
            return False
        if self.zoning is not None:
            return self.zoning == zoning
        return not self.member_ids or bool(set(self.member_ids).intersection(members))

    @property
    def scope_label(self) -> str:
        family = "／".join(label for operations, label in (
            (WALER_OPERATIONS, "圍令計算"), (SUPPORT_OPERATIONS, "支撐自動計算"))
            if any(operation in self.operations for operation in operations))
        target = f"分區 {self.zoning}" if self.zoning is not None else "、".join(self.member_ids)
        return f"{family}：{target}" if target else family


class ProjectSolverReadiness:
    """Inspect a basically valid Project without running or adopting a Solver."""

    def check(self, project_data: ProjectDataModel) -> tuple[ValidationIssue, ...]:
        return tuple(item.issue for item in self.scoped_check(project_data))

    def scoped_check(self, project_data: ProjectDataModel, *, basic_checked: bool = False
                     ) -> tuple[ScopedReadinessIssue, ...]:
        issues: list[ScopedReadinessIssue] = []
        lookup = InventoryLookup(project_data.inventory)
        zone_rows: dict[str, list[tuple[int, str]]] = {}

        if not project_data.walers and not project_data.struts:
            issues.append(ScopedReadinessIssue(ValidationIssue(
                "readiness", "", 0, "尚無可供圍令或支撐求解的工程構件。",
            ), WALER_OPERATIONS + SUPPORT_OPERATIONS))

        for table, rows, id_field, usage in (
            ("walers", project_data.walers, "WalerID", "圍令"),
            ("struts", project_data.struts, "StrutID", "支撐"),
        ):
            for row_index, row in enumerate(rows, start=1):
                member_id = str(row.get(id_field, "") or "").strip()
                spec = str(row.get("material_spec", "") or "").strip()
                if isinstance(project_data.support_design_settings, MemberDesignSettings) and table == "walers" and member_id:
                    reason = resolve_member_design(project_data.support_design_settings, "waler", member_id).readiness_reason
                    if reason:
                        issues.append(ScopedReadinessIssue(ValidationIssue(
                            "readiness", table, row_index, f"圍令 {member_id}：{reason}；請回設計分區與型式設定。",
                            "material_spec"), WALER_OPERATIONS, (member_id,)))
                if spec and not (table == "walers" and is_rc_waler_material(spec)):
                    if not lookup.purchasable_lengths(spec, usage):
                        issues.append(ScopedReadinessIssue(ValidationIssue(
                            "readiness", table, row_index,
                            f"{usage} {member_id} 指定規格 {spec} 沒有可購買料長，尚不能求解。",
                            "material_spec",
                        ), WALER_OPERATIONS if table == "walers" else SUPPORT_OPERATIONS,
                            (member_id,)))
                if table == "struts":
                    zoning = str(row.get("Zoning", "") or "").strip()
                    if not zoning:
                        issues.append(ScopedReadinessIssue(ValidationIssue(
                            "readiness", table, row_index,
                            f"支撐 {member_id} 尚未指定分區，不能進行分區求解。",
                            "Zoning",
                        ), SUPPORT_OPERATIONS, (member_id,)))
                    else:
                        zone_rows.setdefault(zoning, []).append((row_index, member_id))

        if isinstance(project_data.support_design_settings, MemberDesignSettings):
            from .waler_group_contract import build_waler_group_contract
            for group in build_waler_group_contract(project_data).groups:
                zones = tuple(resolve_member_design(project_data.support_design_settings, "waler", identifier).zone_id
                              for identifier in group.member_ids)
                if zones[0] is None or zones[0] != zones[1]:
                    issues.append(ScopedReadinessIssue(ValidationIssue(
                        "readiness", "walers", 0,
                        f"雙圍令群組 {group.group_id}（{'、'.join(group.member_ids)}）跨區，"
                        "不能拆開進行分區圍令配置；請先修正分區。", "SharedLayoutGroup"),
                        (CalculationOperation.WALER_ZONE,), group.member_ids))

        builder = SupportInputBuilder()
        for zoning, members in sorted(zone_rows.items()):
            row_by_id = {member_id: index for index, member_id in members}
            try:
                # The project report already ran its basic gate. Do not call
                # back into a public builder and recursively collect reports.
                prepared = (builder._build_zone(project_data, zoning) if basic_checked
                            else builder.build_zone(project_data, zoning))
            except SolverInputBuildError as exc:
                affected = {
                    member_id
                    for issue in exc.geometry_issues
                    for member_id in issue.member_ids
                }
                for row_index, member_id in members:
                    if affected and member_id not in affected:
                        continue
                    issues.append(ScopedReadinessIssue(ValidationIssue(
                        "readiness", "struts", row_index,
                        f"支撐分區 {zoning} 尚未符合求解條件：{format_support_input_build_error(exc)}", "Zoning",
                    ), SUPPORT_OPERATIONS, zoning=zoning))
                continue
            for config in prepared.configs:
                maximum_region = get_jack_region_count(config.pile_centers)
                for ordinal, region in enumerate(config.target_jack_regions, start=1):
                    if region > maximum_region:
                        issues.append(ScopedReadinessIssue(ValidationIssue(
                            "readiness", "struts", row_by_id[config.support_id],
                            f"支撐 {config.support_id} 的目標區域 {ordinal} 設為第 {region} 區，"
                            f"但目前只有 1～{maximum_region} 區，尚不能自動求解。",
                            "TargetJackRegions",
                            (InputIssueLocation("TargetJackRegions", "struts", row_by_id[config.support_id], ordinal - 1),),
                        ), SUPPORT_OPERATIONS, (config.support_id,)))
        return tuple(issues)
