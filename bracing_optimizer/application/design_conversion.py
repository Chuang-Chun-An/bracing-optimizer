"""Explicit, cancellable conversion of legacy facts into the v2 authority."""

from __future__ import annotations

import copy
from dataclasses import dataclass, replace
import json
from typing import Protocol

from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MATERIAL_USAGE_BY_ROLE, MemberAssignment, MemberDesignSettings,
    MemberDesignZone, MemberForm, ZoneForms, resolve_member_design,
)
from .auxiliary_design_members import AuxiliaryDesignMember, AuxiliaryDesignMembers
from .engineering_constraints import EngineeringConstraintSources


@dataclass(frozen=True)
class LegacyDesignMember:
    role: str
    member_id: str
    label: str
    material_spec: str = ''
    elevation_mm: int | None = None
    zone_id: str | None = None
    zone_name: str = ''
    eligible: bool = True
    reason: str = ''


@dataclass(frozen=True)
class ConversionDifference:
    role: str
    member_id: str
    label: str
    field: str
    old_value: str | int | None
    new_value: str | int | None


@dataclass(frozen=True)
class ConversionReport:
    differences: tuple[ConversionDifference, ...]
    unresolved: tuple[str, ...]
    incomplete: tuple[str, ...]


class PausedReviewConversion(Protocol):
    original_json: str
    settings: MemberDesignSettings
    members: tuple[LegacyDesignMember, ...]

    def stage(self, settings: MemberDesignSettings, acknowledged: tuple[ConversionDifference, ...]) -> dict: ...


@dataclass(frozen=True)
class LegacyDesignConversion:
    baseline: tuple
    settings: MemberDesignSettings
    members: tuple[LegacyDesignMember, ...]
    auxiliaries: AuxiliaryDesignMembers = AuxiliaryDesignMembers()
    sources: EngineeringConstraintSources | None = None
    paused_review: PausedReviewConversion | None = None


def conversion_report(members: tuple[LegacyDesignMember, ...], settings: MemberDesignSettings) -> ConversionReport:
    changes, unresolved, incomplete = [], [], []
    for member in members:
        design = resolve_member_design(settings, member.role, member.member_id)
        label = MATERIAL_USAGE_BY_ROLE[member.role] + ' ' + member.label
        if not member.eligible and (design.zone_id is not None or design.elevation_mm is not None):
            unresolved.append(f'{label}：{member.reason or "來源無法安全對應"}')
        for field, old, new in (('材料規格', member.material_spec, design.material_spec),
                                ('高程', member.elevation_mm, design.elevation_mm),
                                ('分區', member.zone_name, design.zone_name)):
            if old != new:
                changes.append(ConversionDifference(member.role, member.member_id, member.label, field, old, new))
            if field == '材料規格' and old and old != new and design.form_id is None:
                unresolved.append(f'{label} 原材料 {old} 尚未由相符種類型式保留或明確統一。')
            if field == '高程' and old is not None and new is None:
                unresolved.append(f'{label} 原高程 {old} mm 尚未由分區／托梁設定保留或明確統一。')
            if field == '分區' and old and not new:
                unresolved.append(f'{label} 原分區 {old} 尚未改派。')
        if reason := design.readiness_reason:
            incomplete.append(f'{label}：{reason}')
    return ConversionReport(tuple(changes), tuple(unresolved), tuple(incomplete))


def require_conversion_decisions(members, settings, acknowledged) -> ConversionReport:
    report = conversion_report(members, settings)
    if report.unresolved:
        raise ValueError('舊設定尚有待處理項目：\n' + '\n'.join(report.unresolved))
    if set(acknowledged) != set(report.differences):
        raise ValueError('請確認目前逐構件的材料／高程／分區差異；設定變更後須重新確認。')
    return report


def conversion_candidates(members: tuple[LegacyDesignMember, ...], previous=None) -> tuple[MemberDesignSettings, tuple[LegacyDesignMember, ...]]:
    forms = [MemberForm(form.id, 'strut', form.material_spec) for form in previous.forms] if previous else []
    zones = [MemberDesignZone(zone.id, zone.name, form_ids=ZoneForms(strut=zone.form_id)) for zone in previous.zones] if previous else []
    occupied = {form.id for form in forms}
    zone_ids = {zone.id for zone in zones}
    names = {zone.name.casefold() for zone in zones}
    by_name = {zone.name: zone.id for zone in zones}
    zone_names = {zone.id: zone.name for zone in zones}
    normalized = []
    for member in members:
        zone_id = member.zone_id
        if member.role == 'strut' and member.zone_name and zone_id is None:
            if member.zone_name not in by_name:
                number = 1
                while f'Z{number:02d}' in zone_ids:
                    number += 1
                zone_id = f'Z{number:02d}'
                name = member.zone_name
                while name.casefold() in names:
                    name += '（待整理）'
                zones.append(MemberDesignZone(zone_id, name))
                zone_ids.add(zone_id)
                names.add(name.casefold())
                by_name[member.zone_name] = zone_id
                zone_names[zone_id] = name
            zone_id = by_name[member.zone_name]
        normalized.append(replace(member, zone_id=zone_id))
    members = tuple(normalized)
    material_forms = {}
    for form in forms:
        material_forms.setdefault((form.role, form.material_spec), form.id)
    for member in members:
        key = member.role, member.material_spec
        if key not in material_forms and (member.material_spec or member.role == 'strut' and member.zone_id):
            number = 1
            while f'T{number:02d}' in occupied:
                number += 1
            identifier = f'T{number:02d}'
            occupied.add(identifier)
            forms.append(MemberForm(identifier, member.role, member.material_spec))
            material_forms[key] = identifier
    for index, zone in enumerate(zones):
        contained = [m for m in members if m.zone_id == zone.id and m.role != 'beam']
        heights = {m.elevation_mm for m in contained}
        elevation = next(iter(heights)) if len(heights) == 1 else None
        slots = dict(zone.form_ids)
        for role in slots:
            specs = {m.material_spec for m in contained if m.role == role}
            if slots[role] is None and len(specs) == 1:
                slots[role] = material_forms.get((role, next(iter(specs))))
        zones[index] = replace(zone, elevation_mm=elevation, form_ids=ZoneForms(**slots))
    settings = MemberDesignSettings(tuple(forms), tuple(zones),
        tuple(MemberAssignment(m.role, m.member_id, m.zone_id) for m in members if m.role != 'beam' and m.zone_id is not None),
        tuple(BeamDesignSetting(m.member_id, material_forms.get(('beam', m.material_spec)), m.elevation_mm)
              for m in members if m.role == 'beam'))
    return settings, members


def build_project_conversion(data, results, *, paused_review: PausedReviewConversion | None = None) -> LegacyDesignConversion:
    if data.uses_member_design:
        raise ValueError('此專案已使用新版設計設定。')
    data.validate_support_design_settings()
    data.validate_member_elevations()
    data.validate_engineering_constraint_sources()
    from .support_design_editing import support_design_baseline
    members = []
    previous = data.support_design_settings
    zone_by_name = {zone.name: zone.id for zone in previous.zones} if previous else {}
    for role, rows, field, table in (('waler', data.walers, 'WalerID', 'walers'),
                                    ('strut', data.struts, 'StrutID', 'struts'), ('brace', data.braces, 'BraceID', 'braces')):
        identifiers = [str(row.get(field, '') or '').strip() for row in rows]
        if len(set(identifiers)) != len(identifiers) or any(not key for key in identifiers):
            raise ValueError(f'{MATERIAL_USAGE_BY_ROLE[role]} ID 空白或重複，請先修正正式身分。')
        for row, identifier in zip(rows, identifiers):
            name = str(row.get('Zoning', '') or '').strip() if role == 'strut' else ''
            members.append(LegacyDesignMember(role, identifier, identifier, str(row.get('material_spec', '') or '').strip(),
                data.member_elevations[table].get(identifier), zone_by_name.get(name), name))
    auxiliary_members, sources = [], data.engineering_constraint_sources
    if sources is not None:
        projected_sources = []
        for index, source in enumerate(sources.sources, 1):
            identifier = f'AUX{index:04d}'
            auxiliary_members.append(AuxiliaryDesignMember(identifier, source.role, identifier, source.key))
            projected_sources.append(replace(source, member_id=identifier))
            members.append(LegacyDesignMember(source.role, identifier, identifier, elevation_mm=source.elevation_mm))
        sources = replace(sources, sources=tuple(projected_sources), format_version=2)
    settings, members = conversion_candidates(tuple(members), previous)
    return LegacyDesignConversion(support_design_baseline(data, results), settings, members,
                                  AuxiliaryDesignMembers(tuple(auxiliary_members)), sources, paused_review)


def prepare_project_conversion(data, results, request):
    from .support_design_editing import PreparedSupportDesignEdit, support_design_baseline
    from .member_design_projection import apply_design_projection
    from .history_input_changes import stage_history_input_change
    draft = request.conversion
    if draft is None or draft.baseline != support_design_baseline(data, results):
        raise ValueError('舊案整理草稿已失效，請重新開啟。')
    require_conversion_decisions(draft.members, request.settings, request.acknowledged_differences)
    staged_review = None
    if draft.paused_review is not None:
        current = json.dumps(request.current_review_state, ensure_ascii=False, sort_keys=True, allow_nan=False)
        if current != draft.paused_review.original_json:
            raise ValueError('暫停的 DXF 檢核已變更，請重新開啟整理草稿。')
        if request.paused_review_settings is None:
            raise ValueError('請先完成暫停 DXF 檢核的獨立整理，兩份設定須一起轉換。')
        staged_review = draft.paused_review.stage(request.paused_review_settings, request.paused_review_acknowledged)
    staged = copy.deepcopy(data)
    staged.auxiliary_design_members = draft.auxiliaries
    staged.engineering_constraint_sources = draft.sources
    apply_design_projection(staged, request.settings)
    staged.validate_support_design_settings()
    staged_results, statuses, _removed = stage_history_input_change(data, staged, results)
    return PreparedSupportDesignEdit(request.baseline, staged, staged_results, True, statuses,
                                     staged_review, draft.paused_review is not None)
