"""One-time catalog handoff using explicit DXF-owned member mappings."""
from __future__ import annotations

from dataclasses import replace
from collections.abc import Mapping, Sequence

from bracing_optimizer.domain.support_design import SupportDesignSettings, resolve_design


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
