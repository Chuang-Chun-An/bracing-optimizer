"""Project adapter for the single v2 settings authority and legacy row projections."""

from __future__ import annotations

from collections import Counter
import copy
from dataclasses import replace
from typing import TYPE_CHECKING

from bracing_optimizer.domain.member_design import MemberDesignSettings, assign_member_zone, resolve_member_design
from .member_elevations import ID_FIELDS, empty_member_elevations
from .support_design_settings import validate_form_materials

if TYPE_CHECKING:
    from .project_data import ProjectDataModel

TABLE_ROLES = {"walers": "waler", "struts": "strut", "braces": "brace"}


def validate_design_references(data: ProjectDataModel, settings: MemberDesignSettings) -> None:
    """Validate final typed ownership against actual rows and proven auxiliaries."""
    validate_form_materials(settings, data.material_specs)
    counts = {TABLE_ROLES[table]: Counter(str(row.get(field, "") or "").strip() for row in data.rows(table))
              for table, field in ID_FIELDS.items()}
    for role in ("beam", "corner_brace"):
        counts[role] = Counter(member.id for member in data.auxiliary_design_members.members if member.role == role)
    for role, members in counts.items():
        if any(identifier and count != 1 for identifier, count in members.items()):
            raise ValueError(f"正式構件 {role} ID 重複，無法安全指派設計分區。")
    for assignment in settings.assignments:
        if counts[assignment.role][assignment.member_id] != 1:
            raise ValueError(f"設計分區引用不存在或不唯一的正式構件：{assignment.role}/{assignment.member_id}")
    for beam in settings.beam_settings:
        if counts["beam"][beam.member_id] != 1:
            raise ValueError(f"托梁設定引用不存在的正式身分：{beam.member_id}")
    data.validate_auxiliary_design_members()


def effective_elevation_projection(data: ProjectDataModel, settings: MemberDesignSettings) -> dict:
    elevations = empty_member_elevations()
    for table, field in ID_FIELDS.items():
        for row in data.rows(table):
            identifier = str(row.get(field, "") or "").strip()
            if identifier:
                value = resolve_member_design(settings, TABLE_ROLES[table], identifier).elevation_mm
                if value is not None:
                    elevations[table][identifier] = value
    return elevations


def apply_design_projection(data: ProjectDataModel, settings: MemberDesignSettings) -> None:
    """Adopt only into a private staging aggregate, never during hydration/save."""
    validate_design_references(data, settings)
    data.support_design_settings = settings
    for table, field in ID_FIELDS.items():
        for row in data.rows(table):
            identifier = str(row.get(field, "") or "").strip()
            design = resolve_member_design(settings, TABLE_ROLES[table], identifier) if identifier else None
            if table in ("walers", "struts"):
                row["material_spec"] = design.material_spec if design else ""
            if table == "struts":
                row["Zoning"] = design.zone_name if design else ""
    data.member_elevations = effective_elevation_projection(data, settings)
    from .engineering_constraint_projection import rebuild_traced_constraints
    rebuild_traced_constraints(data)


def validate_design_projection(data: ProjectDataModel) -> None:
    settings = data.support_design_settings
    if not isinstance(settings, MemberDesignSettings):
        return
    validate_design_references(data, settings)
    for table, field in ID_FIELDS.items():
        for row in data.rows(table):
            identifier = str(row.get(field, "") or "").strip()
            design = resolve_member_design(settings, TABLE_ROLES[table], identifier) if identifier else None
            if table in ("walers", "struts") and str(row.get("material_spec", "") or "").strip() != (design.material_spec if design else ""):
                raise ValueError(f"構件 {identifier} 的材料投影與設計分區不一致。")
            if table == "struts" and str(row.get("Zoning", "") or "").strip() != (design.zone_name if design else ""):
                raise ValueError(f"支撐 {identifier} 的分區投影與設計分區不一致。")
    data.validate_member_elevations()
    if data.member_elevations != effective_elevation_projection(data, settings):
        raise ValueError("中心高程投影與設計分區不一致。")
    state = data.engineering_constraint_sources
    if state is not None:
        for source in state.sources:
            if source.elevation_mm != resolve_member_design(settings, source.role, source.member_id).elevation_mm:
                raise ValueError(f"輔助構件 {source.member_id} 的來源高程投影與設定不一致。")


def sync_design_member_reference(data: ProjectDataModel, table: str, old_id: str, new_id: str = "") -> None:
    settings = data.support_design_settings
    if not isinstance(settings, MemberDesignSettings) or not old_id:
        return
    role = TABLE_ROLES[table]
    if new_id and any((a.role, a.member_id) == (role, new_id) for a in settings.assignments):
        raise ValueError(f"設計分區已有無法安全覆蓋的構件引用：{role}/{new_id}")
    data.support_design_settings = replace(settings, assignments=tuple(
        replace(a, member_id=new_id) if (a.role, a.member_id) == (role, old_id) else a
        for a in settings.assignments if new_id or (a.role, a.member_id) != (role, old_id)))


def shared_design_zone_valid(data: ProjectDataModel, member_ids: tuple[str, ...]) -> bool:
    settings = data.support_design_settings
    if not isinstance(settings, MemberDesignSettings):
        return True
    zones = tuple(resolve_member_design(settings, "strut", identifier).zone_id for identifier in member_ids)
    return len(zones) == 2 and zones[0] is not None and zones[0] == zones[1]


def stage_design_row_replace(data: ProjectDataModel, table: str, index: int, row: dict) -> ProjectDataModel:
    """Validate and stage a row edit, canonical membership and all derived facts."""
    data.validate_support_design_settings()
    staged = copy.deepcopy(data)
    old = staged.rows(table)[index]
    field, role = ID_FIELDS[table], TABLE_ROLES[table]
    old_id, new_id = str(old[field]).strip(), str(row[field]).strip()
    settings = staged.support_design_settings
    if table == "struts" and row["Zoning"] != old["Zoning"]:
        name = str(row["Zoning"] or "").strip()
        zone = next((z for z in settings.zones if z.name == name), None)
        if name and zone is None:
            raise ValueError(f"未知設計分區：{name}")
        settings = assign_member_zone(settings, "strut", old_id or new_id, zone.id if zone else None)
    expected = resolve_member_design(settings, role, old_id or new_id) if (old_id or new_id) else None
    if table in ("walers", "struts") and row["material_spec"] not in {
        old["material_spec"], expected.material_spec if expected else "",
    }:
        raise ValueError("構件材料由設計分區的型式指定，不可逐支覆寫。")
    staged.support_design_settings = settings
    if old_id != new_id:
        staged.rename_elevation_id(table, old_id, new_id)
        if table == "walers":
            for dependent in staged.struts + staged.braces:
                for endpoint in ("FromWaler", "ToWaler"):
                    if dependent.get(endpoint) == old_id:
                        dependent[endpoint] = new_id
    staged.rows(table)[index] = row
    if table == "struts":
        from .engineering_constraints import CONSTRAINT_FIELDS, mark_constraint_fields_manual
        mark_constraint_fields_manual(staged, new_id, {key: row[key] for key in CONSTRAINT_FIELDS})
    apply_design_projection(staged, staged.support_design_settings)
    staged.validate_support_design_settings()
    return staged
