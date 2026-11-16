"""One-time catalog handoff using explicit DXF-owned member mappings."""
from __future__ import annotations

from dataclasses import replace
from collections.abc import Mapping, Sequence

from bracing_optimizer.domain.support_design import SupportDesignSettings, resolve_design
from bracing_optimizer.domain.member_design import MemberAssignment, MemberDesignSettings
from .auxiliary_design_members import AuxiliaryDesignMember, AuxiliaryDesignMembers


def _allocate_ids(existing, incoming, prefix):
    occupied = {item.id for item in existing} | {item.id for item in incoming}
    existing_ids = {item.id for item in existing}
    mapping = {}
    for item in incoming:
        candidate = item.id
        if candidate in existing_ids:
            number = 1
            while f"{prefix}{number:02d}" in occupied:
                number += 1
            candidate = f"{prefix}{number:02d}"
            occupied.add(candidate)
        mapping[item.id] = candidate
    return mapping


def stage_design_import(current: SupportDesignSettings, incoming: SupportDesignSettings,
                        assignments: Mapping[str, str], member_mapping: Mapping[str, str],
                        rows: Sequence[dict], *, append: bool) -> SupportDesignSettings:
    """Mutate only the caller's new rows; retain all independent identities."""
    if append:
        existing_forms = {form.id for form in current.forms}
        form_conflicts = [form.id for form in incoming.forms if form.id in existing_forms]
        if form_conflicts:
            raise ValueError("支撐型式識別碼衝突：" + "、".join(form_conflicts)
                             + "；請回 Review 修改識別碼後重試。")
        names = {zone.name.casefold(): zone.name for zone in current.zones}
        conflicts = [zone.name for zone in incoming.zones if zone.name.casefold() in names]
        if conflicts:
            raise ValueError("設計分區名稱衝突：" + "、".join(conflicts) + "；請回 Review 改名後重試。")
        forms = {form.id: form.id for form in incoming.forms}
        zones = _allocate_ids(current.zones, incoming.zones, "Z")
        settings = SupportDesignSettings(
            current.forms + tuple(replace(form, id=forms[form.id]) for form in incoming.forms),
            current.zones + tuple(replace(zone, id=zones[zone.id],
                form_id=forms[zone.form_id] if zone.form_id else None) for zone in incoming.zones))
    else:
        settings = incoming
        zones = {zone.id: zone.id for zone in incoming.zones}
    row_by_id = {str(row.get("StrutID", "")).strip(): row for row in rows}
    if len(row_by_id) != len(rows):
        raise ValueError("正式支撐 ID mapping 不唯一。")
    mapped_assignments = {}
    for source_id, zone_id in assignments.items():
        identifier = member_mapping.get(source_id)
        if identifier not in row_by_id or identifier in mapped_assignments or zone_id not in zones:
            raise ValueError("設計分區交接的正式支撐／分區 mapping 已失效。")
        mapped_assignments[identifier] = zones[zone_id]
    zone_by_id = {zone.id: zone for zone in settings.zones}
    for identifier, row in row_by_id.items():
        zone = zone_by_id.get(mapped_assignments.get(identifier))
        design = resolve_design(settings, zone.name if zone else "")
        row["Zoning"], row["material_spec"] = design.zone_name, design.material_spec
    return settings


def stage_member_design_import(
    current: MemberDesignSettings, incoming: MemberDesignSettings,
    source_members: Mapping[str, Mapping[str, str]], role_mapping: Mapping[str, Mapping[str, str]],
    current_auxiliaries: AuxiliaryDesignMembers, *, append: bool,
) -> tuple[MemberDesignSettings, AuxiliaryDesignMembers, dict[str, str], dict[str, dict[str, str]]]:
    """Map every role in one conversion, preserving unused forms and empty zones."""
    if append:
        conflicts = {f.id for f in current.forms} & {f.id for f in incoming.forms}
        if conflicts:
            raise ValueError("構件型式識別碼衝突：" + "、".join(sorted(conflicts)) + "；請回 Review 改號。")
        names = {z.name.casefold() for z in current.zones}
        if any(z.name.casefold() in names for z in incoming.zones):
            raise ValueError("設計分區名稱衝突；請回 Review 改名。")
    zones = _allocate_ids(current.zones if append else (), incoming.zones, "Z")
    previous_aux = current_auxiliaries.members if append else ()
    occupied = {member.id for member in previous_aux}
    auxiliary_ids, auxiliary_members = {}, []
    complete_mapping = {role: dict(mapping) for role, mapping in role_mapping.items()}
    for role in ("beam", "corner_brace"):
        complete_mapping[role] = {}
        for source, display_id in source_members.get(role, {}).items():
            number = 1
            while f"AUX{number:04d}" in occupied:
                number += 1
            identifier = f"AUX{number:04d}"
            occupied.add(identifier)
            auxiliary_ids[source] = identifier
            auxiliary_members.append(AuxiliaryDesignMember(identifier, role, display_id, source))
            if display_id in complete_mapping[role]:
                raise ValueError("輔助構件的同次正式 ID mapping 不唯一。")
            complete_mapping[role][display_id] = identifier

    def mapped(role, key):
        display = source_members.get(role, {}).get(key)
        identifier = complete_mapping.get(role, {}).get(display)
        if identifier is None:
            raise ValueError(f"設計設定交接的正式構件 mapping 已失效：{role}/{key}")
        return identifier

    assignments = tuple(MemberAssignment(a.role, mapped(a.role, a.member_id), zones[a.zone_id]) for a in incoming.assignments)
    beams = tuple(replace(beam, member_id=mapped("beam", beam.member_id)) for beam in incoming.beam_settings)
    settings = MemberDesignSettings(
        (current.forms if append else ()) + incoming.forms,
        (current.zones if append else ()) + tuple(replace(zone, id=zones[zone.id]) for zone in incoming.zones),
        (current.assignments if append else ()) + assignments,
        (current.beam_settings if append else ()) + beams)
    return settings, AuxiliaryDesignMembers(previous_aux + tuple(auxiliary_members)), auxiliary_ids, complete_mapping
