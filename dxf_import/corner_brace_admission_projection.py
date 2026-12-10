"""Read-only text projection for current-operation CornerBrace admission facts."""

from __future__ import annotations

from typing import Sequence


_REASON_LABELS = {
    "zero_finite_relationships": "找不到合格的有限圍令／支撐關係",
    "multiple_finite_relationships": "存在多組有限圍令／支撐關係",
    "expected_span_not_positive": "圍令至支撐的有限距離無效",
    "expected_slenderness_below_minimum": "預期細長比不足",
    "waler_end_extension_above_maximum": "圍令端連接外延超過 600 mm",
    "strut_end_extension_above_maximum": "支撐端連接外延超過 600 mm",
    "visible_length_below_minimum": "可見本體長度不足",
}


def _measurement(value: float | None) -> str:
    return "不可取得" if value is None else f"{value:.1f} mm"


def format_corner_brace_admission_evidence(evidences: Sequence[object]) -> str:
    """Format typed evidence without recomputing geometry or parsing diagnostics."""

    rows = []
    for index, evidence in enumerate(evidences, 1):
        reasons = tuple(getattr(evidence, "rejection_reasons", ()))
        labels = "、".join(_REASON_LABELS.get(reason, reason) for reason in reasons)
        relationships = tuple(getattr(evidence, "relationships", ()))
        competitors = "；".join(
            "圍令位置[{:.3f}, {:.3f}] contributors[{}]／支撐[{}]".format(
                relationship.waler_contact_position.point[0],
                relationship.waler_contact_position.point[1],
                ",".join(
                    "|".join(contributor.source_handles)
                    + (f"@{contributor.subject.identity}" if contributor.subject is not None else "")
                    for contributor in relationship.waler_contact_position.contributors
                ),
                "|".join(relationship.strut_source_handles),
            )
            if relationship.waler_contact_position is not None
            else "圍令[{}]／支撐[{}]".format(
                "|".join(relationship.waler_source_handles),
                "|".join(relationship.strut_source_handles),
            )
            for relationship in relationships
        )
        visible = getattr(evidence, "visible_lengths_mm", None)
        detail = (
            f"D={_measurement(getattr(evidence, 'expected_span_mm', None))}；"
            f"門檻={_measurement(getattr(evidence, 'visible_threshold_mm', None))}；"
            f"左側={_measurement(visible[0] if visible is not None else None)}；"
            f"右側={_measurement(visible[1] if visible is not None else None)}"
        )
        if competitors:
            detail += f"；候選關係：{competitors}（未預選）"
        rows.append(f"Body {index}：{labels or '准入未通過'}；{detail}")
    return "；".join(rows) + "。請檢查角撐線、圍令或支撐來源，並使用既有修補工具重新處理。"

