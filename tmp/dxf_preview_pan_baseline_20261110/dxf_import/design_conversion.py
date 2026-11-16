"""Paused Review conversion from its own saved source facts, without recognition."""

from __future__ import annotations

from dataclasses import dataclass
import json

from bracing_optimizer.application.design_conversion import LegacyDesignMember, conversion_candidates, require_conversion_decisions
from bracing_optimizer.application.support_design_settings import validate_form_materials
from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from .design_zones import ReviewDesignState, review_design_from_data
from .member_elevations import ElevationRecord, MemberElevations, ROLE_COLLECTIONS
from .source_exclusion import canonical_source_identity
from .waler_identity import WalerSubjectKey


@dataclass(frozen=True)
class ReviewDesignConversion:
    original_json: str
    settings: MemberDesignSettings
    members: tuple[LegacyDesignMember, ...]
    bindings: tuple[tuple[str, int, str, str, str], ...]
    material_keys: tuple[tuple[str, str], ...]

    def stage(self, settings, acknowledged) -> dict:
        require_conversion_decisions(self.members, settings, acknowledged)
        validate_form_materials(settings, [{'Usage': usage, 'Spec': spec} for usage, spec in self.material_keys])
        state = json.loads(self.original_json)
        heights = MemberElevations(state.get('center_elevations'))
        for role, index, key, source, group in self.bindings:
            design = resolve_member_design(settings, role, key)
            owner = heights.source_bindings.get(key, key)
            old = heights.records.get(owner)
            if design.elevation_mm is None:
                heights.records.pop(owner, None)
            elif old is None or old.status == 'active':
                heights.records[owner] = ElevationRecord(owner, role, source, group, design.elevation_mm)
            if role in ('waler', 'strut'):
                row = state['converted'][ROLE_COLLECTIONS[role]][index]
                row['material_spec'] = design.material_spec
                row['material_spec_source'] = 'design_zone'
        formal_owners = {heights.source_bindings.get(key, key) for _role, _index, key, _source, _group in self.bindings}
        from dataclasses import replace
        for key, record in tuple(heights.records.items()):
            if key not in formal_owners and record.status == 'active':
                heights.records[key] = replace(record, status='requires_review', reason='原來源高程保留追溯，尚未對應新版正式構件。')
        state['support_design_settings'] = settings.to_data()
        state['center_elevations'] = heights.to_data()
        from .member_design_projection import validate_review_design_projection
        validate_review_design_projection(settings, state['center_elevations'])
        return state


def build_review_conversion(state: dict, material_specs) -> ReviewDesignConversion:
    if not isinstance(state, dict) or not isinstance(state.get('converted'), dict):
        raise ValueError('暫停 DXF 缺少原辨識構件資料，無法安全整理；請先恢復原檢核。')
    original_json = json.dumps(state, ensure_ascii=False, sort_keys=True, allow_nan=False)
    previous = review_design_from_data(state['support_design_settings']) if 'support_design_settings' in state else None
    if previous is not None and isinstance(previous.settings, MemberDesignSettings):
        raise ValueError('暫停 Review 已是新版模式，與舊 Project 不一致。')
    if 'center_elevations' in state and state['center_elevations'] is None:
        raise ValueError('暫停 DXF 的高程資料不可為 null。')
    heights = MemberElevations(state.get('center_elevations'))
    assignments = dict(previous.assignments) if previous else {}
    zones = {zone.id: zone.name for zone in previous.settings.zones} if previous else {}
    members, bindings, seen = [], [], set()
    for role, collection in ROLE_COLLECTIONS.items():
        rows = state['converted'].get(collection, [])
        if not isinstance(rows, list):
            raise ValueError(f'暫停 DXF 的 {collection} 清冊不完整。')
        for index, row in enumerate(rows):
            handles = tuple(row.get('source_handles', ()))
            source = canonical_source_identity(role, handles) if handles else ''
            key = source
            if role == 'waler' and row.get('split_subject'):
                key = WalerSubjectKey(**row['split_subject']).identity
            elif role == 'beam' and row.get('joist_assembly_key'):
                key = json.dumps([source, row['joist_assembly_key'], row.get('joist_axis_slot')], separators=(',', ':'))
            elif role == 'corner_brace':
                owners = [record.identity for record in heights.records.values() if record.role == role and record.source_identity == source]
                if len(owners) == 1:
                    key = owners[0]
                elif len(owners) > 1:
                    raise ValueError(f"角撐 {row.get('id')} 的舊來源身分有多解，請先在原 Review 處理。")
            eligible = bool(source) and (role, key) not in seen
            if not key:
                key = f'{role}:unresolved:{index}'  # UI-only; ineligible references cannot be adopted.
            seen.add((role, key))
            old = heights.records.get(heights.source_bindings.get(key, key))
            high = old.value_mm if old is not None and old.status == 'active' else None
            group = old.group if old is not None else ('primary_support' if role in ('strut', 'corner_brace') else role)
            if role == 'waler' and old is None:
                from .layer_roles import waler_groups
                groups = waler_groups(state.get('layer_classification', {}), (row.get('source_layer', ''),), legacy_waler=True)
                if len(groups) != 1:
                    eligible = False
                group = 'secondary_waler' if 2 in groups else 'primary_support'
            zone_id = assignments.get(key) if role == 'strut' else None
            members.append(LegacyDesignMember(role, key, str(row.get('id', key)),
                str(row.get('material_spec', '') or '').strip() if role in ('waler', 'strut') else '',
                high, zone_id, zones.get(zone_id, ''), eligible,
                '' if eligible else '來源缺漏、碰撞或無法唯一證明，請先處理原 Review。'))
            if eligible:
                bindings.append((role, index, key, source, group))
    missing = set(assignments) - {member.member_id for member in members}
    if missing:
        raise ValueError('暫停 Review 尚有失效分區來源，請先恢復並處理：' + '、'.join(sorted(missing)))
    settings, members = conversion_candidates(tuple(members), previous.settings if previous else None)
    return ReviewDesignConversion(original_json, settings, members, tuple(bindings),
        tuple((str(row.get('Usage', '')).strip(), str(row.get('Spec', '')).strip()) for row in material_specs))
