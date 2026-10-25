"""Read-only display of complete local Jack facts (ordinals are not IDs)."""

from __future__ import annotations

from typing import Any


def format_jack_placements(plan: Any) -> str:
    return "；".join(
        f"Jack {ordinal}：{item.center:g} mm（區{item.region_id}，piece_index={item.piece_index}）"
        for ordinal, item in enumerate(plan.jack_placements, start=1)
    ) or "無實際千斤頂"


def format_support_issue_details(plan: Any) -> list[str]:
    lines = [f"[{issue.code}] {issue.message}；facts={issue.facts}"
             for issue in plan.validation_issues]
    if plan.not_evaluable_checks:
        lines.append("無法安全檢查：" + "、".join(plan.not_evaluable_checks))
    return lines
