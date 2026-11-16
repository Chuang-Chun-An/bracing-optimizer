"""Project elevation metadata contract and staged edits; input rows stay unchanged."""

from __future__ import annotations

import copy
from collections import Counter
from typing import Any, Mapping

from bracing_optimizer.domain.member_elevation import MemberElevation, parse_elevation_m, validate_elevation_mm
from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design


ID_FIELDS = {"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}


def empty_member_elevations() -> dict[str, Any]:
    return {"format_version": 1, **{table: {} for table in ID_FIELDS}}


def validate_member_elevations(raw: object, input_data: Mapping[str, Any]) -> dict[str, Any]:
    """Reject bad or dangling references, without repairing or deleting anything."""
    if not isinstance(raw, Mapping) or set(raw) != {"format_version", *ID_FIELDS}:
        raise ValueError("member_elevations 必須包含版本及三類構件對照表。")
    if type(raw["format_version"]) is not int or raw["format_version"] != 1:
        raise ValueError("不支援的 member_elevations 格式版本。")
    result = empty_member_elevations()
    for table, field in ID_FIELDS.items():
        values = raw[table]
        if not isinstance(values, Mapping):
            raise ValueError(f"member_elevations.{table} 必須是物件。")
        counts = Counter(str(row.get(field, "")).strip() for row in input_data.get(table, ()))
        for identifier, value in values.items():
            if not isinstance(identifier, str) or not identifier.strip() or counts[identifier] != 1:
                raise ValueError(f"高程引用無法唯一對應：{table}/{identifier}。已拒絕保存，不會自動刪除。")
            result[table][identifier] = validate_elevation_mm(value)
    return result


def stage_member_elevation_edit(project: Any, table: str, identifier: str, text: str) -> tuple[Any, bool]:
    """Return a complete staged aggregate, preserving runtime-only data/results."""
    if table not in ID_FIELDS:
        raise ValueError("此構件不提供正式高程欄位。")
    if isinstance(project.support_design_settings, MemberDesignSettings):
        raise ValueError("此構件的中心高程由設計分區統一設定。")
    value = parse_elevation_m(text)
    if value is None:
        return project, False
    field = ID_FIELDS[table]
    if sum(str(row.get(field, "")).strip() == identifier for row in project.rows(table)) != 1 or not identifier:
        raise ValueError(f"請先指定唯一有效的 {field}。")
    if project.member_elevations[table].get(identifier) == value:
        return project, False
    staged = copy.deepcopy(project)
    staged.member_elevations[table][identifier] = value
    staged.validate_member_elevations()
    from .engineering_constraint_projection import rebuild_traced_constraints
    rebuild_traced_constraints(staged)
    return staged, True


def project_member_elevation(project: Any, table: str, identifier: str) -> MemberElevation:
    if table not in ID_FIELDS:
        raise ValueError("此構件不提供正式高程欄位。")
    if isinstance(project.support_design_settings, MemberDesignSettings):
        role = {"walers": "waler", "struts": "strut", "braces": "brace"}[table]
        if not identifier:
            return MemberElevation(None)
        return MemberElevation(resolve_member_design(project.support_design_settings, role, identifier).elevation_mm)
    return MemberElevation(project.member_elevations[table].get(identifier))


