"""Read-only DXF pair settings; formal eligibility uses the Application contract."""
from __future__ import annotations

from dataclasses import dataclass

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.waler_group_contract import build_waler_group_contract
from .models import DXFImportResult


@dataclass(frozen=True)
class DoubleWalerSetting:
    assembly_key: str
    first_waler_id: str
    second_waler_id: str
    source: str
    status: str
    reasons: tuple[str, ...]
    suppressed: bool = False


def double_waler_settings(result: DXFImportResult) -> tuple[DoubleWalerSetting, ...]:
    grouped = {}
    for member in result.walers:
        if member.double_waler is not None:
            grouped.setdefault(member.double_waler.assembly_key, []).append(member)
    rows = []
    for assembly, members in sorted(grouped.items()):
        members = sorted(members, key=lambda member: member.double_waler.slot)
        if len(members) != 2 or {member.double_waler.slot for member in members} != {0, 1}:
            continue
        suppressed = assembly in result.double_waler_state.suppressed_assemblies
        data = ProjectDataModel(walers=[{**member.to_project_row(), "SharedLayoutGroup":
                                        assembly if member in members else ""} for member in result.walers],
            struts=[member.to_project_row() for member in result.struts],
            braces=[member.to_project_row() for member in result.braces])
        if result.elevation_context is not None:
            for table, role, collection in (("walers", "waler", result.walers), ("struts", "strut", result.struts),
                                             ("braces", "brace", result.braces)):
                for member in collection:
                    height = result.elevation_context.reading(role, member).value_mm
                    if height is not None:
                        data.member_elevations[table][member.id] = height
        reasons = tuple(issue.message.split("：", 1)[-1] for issue in build_waler_group_contract(data).issues)
        if not all(member.has_available_layout_line for member in members):
            reasons = (*reasons, "工程線尚待確認；配置軸不代表實體接觸面。")
        status = "已解除，保留兩支實體" if suppressed else "幾何配對成立；待主畫面驗證" if reasons else "幾何配對成立，可共同配置"
        rows.append(DoubleWalerSetting(assembly, members[0].id, members[1].id,
                    "自動：" + "／".join(members[0].source_handles), status, reasons, suppressed))
    return tuple(rows)
