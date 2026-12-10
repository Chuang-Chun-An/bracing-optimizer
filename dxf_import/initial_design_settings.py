"""Pure, source-bound defaults for new v2 DXF subjects only.

The bootstrap is a transaction input. Published engineering values continue
to come exclusively from ordinary zones and independent Beam settings.
"""
from __future__ import annotations

from dataclasses import replace
from collections import Counter
from math import isfinite
from typing import Iterable, Mapping

from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MemberAssignment, MemberDesignSettings, MemberDesignZone,
    MemberForm, ZoneForms,
)
from .member_elevations import ROLE_COLLECTIONS, elevation_identity, member_group
from .source_exclusion import canonical_source_identity


INITIAL_DESIGN_POLICY = ('dxf_initial_design', 2, 0, 100)
SECONDARY_WALER_ELEVATION_MM = 100


def initial_source_values(
    sources: Iterable[tuple[str, str]],
    usages: Mapping[str, str],
    known_sources: frozenset[str],
) -> tuple[tuple[str, int], ...]:
    """Map exact new top-level sources; names and CAD Z never infer height."""
    known_handles: set[str] = set()
    for source in known_sources:
        _role, _, handles = source.partition(':')
        known_handles.update(handles.split('|'))
    values = {}
    for handle, layer in sources:
        usage = usages.get(layer, 'ignore')
        role = 'waler' if usage == 'waler_secondary' else usage
        if role not in ROLE_COLLECTIONS or handle.upper() in known_handles:
            continue
        key = canonical_source_identity(role, (handle,))
        values[key] = SECONDARY_WALER_ELEVATION_MM if usage == 'waler_secondary' else 0
    return tuple(sorted(values.items()))


def _allocate(prefix: str, occupied: set[str], *, casefold: bool = False) -> str:
    index = 1
    value = f'{prefix}{index}'
    while (value.casefold() if casefold else value) in occupied:
        index += 1
        value = f'{prefix}{index}'
    occupied.add(value.casefold() if casefold else value)
    return value


def initialize_design_settings(
    result,
    settings: MemberDesignSettings,
    eligible_sources: frozenset[str],
    *,
    support_groups: tuple[tuple[str, ...], ...] = (),
    reserved_form_ids: frozenset[str] = frozenset(),
    reserved_zone_names: frozenset[str] = frozenset(),
) -> MemberDesignSettings:
    """Assign only new reliable subjects; existing assignments never change."""
    members = []
    assigned = {(a.role, a.member_id) for a in settings.assignments}
    assigned.update(('beam', b.member_id) for b in settings.beam_settings)
    formal = tuple((role, member) for role, collection in ROLE_COLLECTIONS.items()
                   for member in getattr(result, collection))
    formal_keys = {(role, elevation_identity(role, member)) for role, member in formal}
    # Catalogue entries are qualified source geometry, not formal adoption.
    # Do not count the catalogue copy of a formal subject as another member;
    # competing catalogue-only identities still fail the ordinary count gate.
    sources = (*formal, *((role, member) for role, member in result.source_member_catalogue
                         if role == 'waler' and (role, elevation_identity(role, member)) not in formal_keys))
    identities = Counter((role, elevation_identity(role, member)) for role, member in sources)
    excluded = frozenset(source.identity for source in result.excluded_sources)
    for role, member in sources:
        key = elevation_identity(role, member)
        roots = {canonical_source_identity(role, (handle,)) for handle in member.source_handles}
        if key is None or not roots or not roots.issubset(eligible_sources) or (role, key) in assigned:
            continue
        if identities[(role, key)] != 1:
            continue
        if getattr(member, 'selection_source', 'auto') != 'auto':
            continue
        if ((role, key) not in formal_keys
                and (not member.recognition_method or member.start == member.end
                     or not all(isfinite(value) for value in (*member.start, *member.end)))):
            continue
        if (role, key) not in formal_keys:
            try:
                member_group(result, role, member)
            except ValueError:
                continue
            if (canonical_source_identity(role, member.source_handles) in excluded
                    or result.elevation_context.bound_owner_is_excluded(role, member, excluded)):
                continue
        if result.elevation_context.reading(role, member).value_mm is None:
            continue
        members.append((role, key, member))
    if not members:
        return settings
    forms = list(settings.forms)
    form_ids = set(reserved_form_ids) | {form.id for form in forms}
    default_forms = {}
    for role in sorted({role for role, _, _ in members}):
        identifier = _allocate({'waler': 'W-T', 'strut': 'S-T', 'brace': 'B-T',
                                'corner_brace': 'C-T', 'beam': 'BM-T'}[role], form_ids)
        forms.append(MemberForm(identifier, role, ''))
        default_forms[role] = identifier
    zones = list(settings.zones)
    assignments = list(settings.assignments)
    beams = list(settings.beam_settings)
    zone_ids = {zone.id for zone in zones}
    zone_names = {name.strip().casefold() for name in reserved_zone_names} | {zone.name.casefold() for zone in zones}
    grouped = {identifier: index for index, group in enumerate(support_groups) for identifier in group}
    buckets = {}
    for role, key, member in members:
        if role == 'beam':
            beams.append(BeamDesignSetting(key, default_forms[role], 0))
            continue
        value = result.elevation_context.reading(role, member).value_mm
        if value is None:
            continue  # Protection/recovery is never repaired by initialization.
        bucket = ('strut', grouped.get(member.id, ('single', key)), value) if role == 'strut' else ('general', value)
        buckets.setdefault(bucket, []).append((role, key))
    for bucket, entries in sorted(buckets.items(), key=lambda item: repr(item[0])):
        elevation = bucket[-1]
        zone_id = _allocate('DZ', zone_ids)
        prefix = '支撐分區' if bucket[0] == 'strut' else ('第二層圍令分區' if elevation == 100 else '一般構件分區')
        name = _allocate(prefix, zone_names, casefold=True)
        slots = {role: default_forms[role] for role, _ in entries}
        zones.append(MemberDesignZone(zone_id, name, elevation, ZoneForms(**slots)))
        assignments.extend(MemberAssignment(role, key, zone_id) for role, key in entries)
    return replace(settings, forms=tuple(forms), zones=tuple(zones),
                   assignments=tuple(assignments), beam_settings=tuple(beams))
