"""Read-only preparation diagnostics, separate from editable data validity."""

from __future__ import annotations

from bracing_optimizer.algorithms.support import get_jack_region_count
from bracing_optimizer.application.optimize_waler import is_rc_waler_material
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_validation import ValidationIssue
from bracing_optimizer.application.solver_input_builder import (
    InventoryLookup,
    SolverInputBuildError,
    SupportInputBuilder,
)


class ProjectSolverReadiness:
    """Inspect a basically valid Project without running or adopting a Solver."""

    def check(self, project_data: ProjectDataModel) -> tuple[ValidationIssue, ...]:
        issues: list[ValidationIssue] = []
        lookup = InventoryLookup(project_data.inventory)
        zone_rows: dict[str, list[tuple[int, str]]] = {}

        if not project_data.walers and not project_data.struts:
            issues.append(ValidationIssue(
                "readiness", "", 0, "尚無可供圍令或支撐求解的工程構件。",
            ))

        for table, rows, id_field, usage in (
            ("walers", project_data.walers, "WalerID", "圍令"),
            ("struts", project_data.struts, "StrutID", "支撐"),
        ):
            for row_index, row in enumerate(rows, start=1):
                member_id = str(row.get(id_field, "") or "").strip()
                spec = str(row.get("material_spec", "") or "").strip()
                if spec and not (table == "walers" and is_rc_waler_material(spec)):
                    if not lookup.purchasable_lengths(spec, usage):
                        issues.append(ValidationIssue(
                            "readiness", table, row_index,
                            f"{usage} {member_id} 指定規格 {spec} 沒有可購買料長，尚不能求解。",
                            "material_spec",
                        ))
                if table == "struts":
                    zoning = str(row.get("Zoning", "") or "").strip()
                    if not zoning:
                        issues.append(ValidationIssue(
                            "readiness", table, row_index,
                            f"支撐 {member_id} 尚未指定分區，不能進行分區求解。",
                            "Zoning",
                        ))
                    else:
                        zone_rows.setdefault(zoning, []).append((row_index, member_id))

        builder = SupportInputBuilder()
        for zoning, members in sorted(zone_rows.items()):
            row_by_id = {member_id: index for index, member_id in members}
            try:
                prepared = builder.build_zone(project_data, zoning)
            except SolverInputBuildError as exc:
                affected = {
                    member_id
                    for issue in exc.geometry_issues
                    for member_id in issue.member_ids
                }
                for row_index, member_id in members:
                    if affected and member_id not in affected:
                        continue
                    issues.append(ValidationIssue(
                        "readiness", "struts", row_index,
                        f"支撐分區 {zoning} 尚未符合求解條件：{exc}", "Zoning",
                    ))
                continue
            for config in prepared.configs:
                maximum_region = get_jack_region_count(config.pile_centers)
                for ordinal, region in enumerate(config.target_jack_regions, start=1):
                    if region > maximum_region:
                        issues.append(ValidationIssue(
                            "readiness", "struts", row_by_id[config.support_id],
                            f"支撐 {config.support_id} 的目標區域 {ordinal} 設為第 {region} 區，"
                            f"但目前只有 1～{maximum_region} 區，尚不能自動求解。",
                            "TargetJackRegions",
                        ))
        return tuple(issues)
