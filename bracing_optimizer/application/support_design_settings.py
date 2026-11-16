"""Resolve and validate the Project's support material projection."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any
import math
from dataclasses import replace

from bracing_optimizer.domain.project_domain import ProjectDomainModel
from bracing_optimizer.domain.member_design import (
    MATERIAL_USAGE_BY_ROLE, MemberDesignSettings, resolve_member_design,
)

from bracing_optimizer.domain.support_design import (
    DesignZone, ResolvedSupportDesign, SupportDesignSettings, SupportForm,
    resolve_design, settings_from_data,
)


def validate_form_materials(
    settings: SupportDesignSettings | MemberDesignSettings,
    material_specs: Sequence[Mapping[str, Any]],
) -> None:
    available = {(str(row.get("Usage", "")).strip().casefold(), str(row.get("Spec", "")).strip().casefold())
                 for row in material_specs}
    for form in settings.forms:
        usage = MATERIAL_USAGE_BY_ROLE[form.role] if isinstance(settings, MemberDesignSettings) else "支撐"
        if form.material_spec and (usage.casefold(), form.material_spec.casefold()) not in available:
            raise ValueError(f"型式 {form.id} 引用未知{usage}材料：{form.material_spec}")


def validate_settings_projection(
    settings: SupportDesignSettings | MemberDesignSettings,
    struts: Sequence[Mapping[str, Any]],
    material_specs: Sequence[Mapping[str, Any]],
) -> None:
    validate_form_materials(settings, material_specs)
    for row in struts:
        if isinstance(settings, MemberDesignSettings):
            design = resolve_member_design(settings, "strut", str(row.get("StrutID", "") or ""))
            if str(row.get("Zoning", "") or "").strip() != design.zone_name:
                raise ValueError(f"支撐 {row.get('StrutID', '')} 的分區投影與設計分區不一致。")
        else:
            design = resolve_design(settings, str(row.get("Zoning", "") or ""))
        if str(row.get("material_spec", "") or "").strip() != design.material_spec:
            raise ValueError(f"支撐 {row.get('StrutID', '')} 的材料投影與設計分區不一致。")


def source_width_for_strut(dxf_state: Mapping[str, Any] | None, identifier: str) -> float | None:
    """Read only an explicit, current Project binding; never match display IDs."""
    if not isinstance(dxf_state, Mapping) or dxf_state.get("project_binding_stale"):
        return None
    converted = dxf_state.get("converted")
    rows = converted.get("struts") if isinstance(converted, Mapping) else None
    if not isinstance(rows, list):
        return None
    matches = [row for row in rows if isinstance(row, Mapping) and row.get("project_id") == identifier]
    if len(matches) != 1 or not matches[0].get("source_handles"):
        return None
    width = matches[0].get("source_width")
    return float(width) if type(width) in (int, float) and math.isfinite(width) and width > 0 else None


def design_readiness_issues(project_data, rows: Sequence[Mapping[str, Any]]) -> tuple[str, ...]:
    """Scoped calculation prerequisites; a selected form may have no material."""
    settings = project_data.support_design_settings
    if settings is None:
        return ()
    issues = []
    for row in rows:
        try:
            design = (resolve_member_design(settings, "strut", str(row.get("StrutID", "") or ""))
                      if isinstance(settings, MemberDesignSettings)
                      else resolve_design(settings, str(row.get("Zoning", "") or "")))
            reason = design.readiness_reason
        except ValueError as exc:
            reason = str(exc)
        if reason:
            issues.append(f"支撐 {row.get('StrutID', '')}：{reason}；請回設計分區與型式設定。")
        if isinstance(settings, MemberDesignSettings):
            for field in ("FromWaler", "ToWaler"):
                identifier = str(row.get(field, "") or "").strip()
                if identifier:
                    waler = resolve_member_design(settings, "waler", identifier)
                    if waler.form_id is None:
                        issues.append(f"支撐 {row.get('StrutID', '')} 的端點圍令 {identifier} 尚未指定圍令型式；"
                                      "無法判定 RC／Steel 類型，請回設計分區與型式設定。")
    return tuple(issues)


def persisted_design_domain_issues(project: ProjectDomainModel) -> tuple[str, ...]:
    """Defer only temporary v1 cross-zone design conflicts at the file boundary.

    The original aggregate remains invalid for calculation. A transient structural
    projection keeps its complete lanes, directions and other domain invariants;
    result-source completeness and piles are validated separately on original data.
    """
    replacements = {}
    by_id = {strut.id: strut for strut in project.struts}
    for group in project.support_groups:
        if len(group.member_ids) != 2:
            continue
        first, second = (by_id.get(identifier) for identifier in group.member_ids)
        if first is not None and second is not None and first.zoning != second.zoning:
            replacements[second.id] = replace(second, zoning=first.zoning, material_spec=first.material_spec)
    structural = replace(project, struts=tuple(replacements.get(strut.id, strut) for strut in project.struts))
    return structural.validation_issues()


__all__ = ["DesignZone", "ResolvedSupportDesign", "SupportDesignSettings", "SupportForm",
           "resolve_design", "settings_from_data", "validate_settings_projection", "source_width_for_strut"]
