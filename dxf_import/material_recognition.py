"""Material-spec recognition and review updates for DXF engineering members."""

from __future__ import annotations

from dataclasses import replace
import math
from typing import Any, Mapping, Sequence

from .models import DXFImportError, DXFImportResult, Strut, Waler
from bracing_optimizer.domain.section_width import section_plan_width_mm as _section_plan_width_mm


def section_plan_width_mm(material_spec: Any) -> float | None:
    """Return the plan-view flange width B from an HxB material label."""

    return _section_plan_width_mm(material_spec)


def material_spec_options(
    material_specs: Sequence[Mapping[str, Any]],
    usage: str,
) -> tuple[str, ...]:
    """Return stable, case-insensitively unique Project material options."""

    wanted = str(usage or "").strip().casefold()
    options: list[str] = []
    seen: set[str] = set()
    for row in material_specs:
        if str(row.get("Usage", "") or "").strip().casefold() != wanted:
            continue
        spec = str(row.get("Spec", "") or "").strip()
        key = spec.casefold()
        if not spec or key in seen:
            continue
        seen.add(key)
        options.append(spec)
    return tuple(options)


def recognize_material_spec_from_width(
    source_width: Any,
    usage: str,
    material_specs: Sequence[Mapping[str, Any]],
    *,
    tolerance_mm: float = 1.0,
) -> str:
    """Return a spec only when drawing width identifies exactly one option."""

    try:
        width = float(source_width)
        tolerance = max(0.0, float(tolerance_mm))
    except (TypeError, ValueError):
        return ""
    if not math.isfinite(width) or width <= 0.0:
        return ""
    matches = tuple(
        spec
        for spec in material_spec_options(material_specs, usage)
        if (
            (candidate_width := section_plan_width_mm(spec)) is not None
            and abs(candidate_width - width) <= tolerance
        )
    )
    return matches[0] if len(matches) == 1 else ""


def recognize_result_material_specs(
    result: DXFImportResult,
    material_specs: Sequence[Mapping[str, Any]],
    *,
    tolerance_mm: float = 1.0,
) -> DXFImportResult:
    """Populate Waler/Strut specs from their recognized physical widths."""

    def recognize(member: Waler | Strut, usage: str) -> Waler | Strut:
        if member.material_spec_source in {"auto_hatch", "manual"}:
            return member
        if isinstance(member, Waler) and member.source_width_state != "unique":
            return replace(member, material_spec="", material_spec_source="")
        spec = recognize_material_spec_from_width(
            member.source_width,
            usage,
            material_specs,
            tolerance_mm=tolerance_mm,
        )
        return replace(
            member,
            material_spec=spec,
            material_spec_source="auto_width" if spec else "",
        )

    return replace(
        result,
        walers=tuple(recognize(member, "圍令") for member in result.walers),
        struts=tuple(recognize(member, "支撐") for member in result.struts),
    )


def set_member_material_spec(
    result: DXFImportResult,
    member_id: str,
    material_spec: Any,
) -> DXFImportResult:
    """Apply one STEP4 material choice without changing member geometry."""

    spec = str(material_spec or "").strip()
    found = False

    def update(member: Waler | Strut) -> Waler | Strut:
        nonlocal found
        if member.id != member_id:
            return member
        found = True
        return replace(
            member,
            material_spec=spec,
            material_spec_source="manual",
        )

    updated = replace(
        result,
        walers=tuple(update(member) for member in result.walers),
        struts=tuple(update(member) for member in result.struts),
    )
    if not found:
        raise DXFImportError(f"{member_id} 不是可設定材料規格的 Waler 或 Strut。")
    return updated


__all__ = [
    "material_spec_options",
    "recognize_material_spec_from_width",
    "recognize_result_material_specs",
    "section_plan_width_mm",
    "set_member_material_spec",
]
