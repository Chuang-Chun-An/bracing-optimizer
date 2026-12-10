"""Source-bound v2 settings projections for the independent Live Review owner."""

from __future__ import annotations

import copy
from dataclasses import replace

from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from bracing_optimizer.domain.member_design import assign_member_zone
from .member_elevations import ElevationRecord, MemberElevations, elevation_identity


def review_design_key(settings: MemberDesignSettings, role: str, identity: str | None,
                      bindings: tuple[tuple[str, str], ...] = ()) -> str | None:
    """Read an existing assignment through a producer-proved, unique Body owner.

    Callers use current result bindings, never a saved/local alias as geometry
    authority. This only selects a settings key; it changes no subject or zone.
    """
    if role != 'corner_brace' or identity is None:
        return identity
    assigned = {a.member_id for a in settings.assignments if a.role == role}
    candidates = ({identity} if identity in assigned else set()) | {
        source for source, owner in bindings if owner == identity and source in assigned}
    if len(candidates) > 1:
        return None
    if not candidates:
        return identity
    key, = candidates
    if key != identity and tuple(owner for source, owner in bindings if source == key) != (identity,):
        return None
    return key


def review_design_elevations(state: MemberElevations, result, settings: MemberDesignSettings,
                             *, reset_keys: frozenset[str] = frozenset()) -> MemberElevations:
    projected = copy.deepcopy(state)
    projected.reconcile(result)
    projected.group_values_mm = dict.fromkeys(projected.group_values_mm)
    projected.session_values.clear()
    for subject in projected.subjects:
        if ((subject.catalogue_only and subject.role != 'waler')
                or subject.identity is None or subject.error or subject.identity in projected.collisions):
            continue
        key = review_design_key(settings, subject.role, subject.identity, result.source_elevation_bindings)
        owner = projected.source_bindings.get(subject.identity, subject.identity)
        if subject.catalogue_only and owner != subject.identity:
            continue  # A candidate setting cannot overwrite a different owner.
        old = projected.records.get(owner)
        if key is None:
            if old is not None:
                projected.records[owner] = replace(old, status='requires_review', reason='設計分區來源無法唯一對應。')
            continue
        value = resolve_member_design(settings, subject.role, key).elevation_mm
        if value is None:
            projected.records.pop(owner, None)
            continue
        if old is not None and old.status != "active" and not {key, subject.identity}.intersection(reset_keys):
            continue  # Settings cannot launder recovery/source-protection flags.
        projected.records[owner] = ElevationRecord(owner, subject.role, subject.source_identity, subject.group, value)
    return projected


def review_design_materials(result, settings: MemberDesignSettings):
    from .member_elevations import ROLE_COLLECTIONS
    facts = dict((key, (spec, source, width)) for key, spec, source, width in result.source_material_facts)
    for role, collection in ROLE_COLLECTIONS.items():
        for member in getattr(result, collection):
            key = elevation_identity(role, member)
            if key is not None and getattr(member, 'material_spec_source', '') != 'design_zone':
                facts[key] = (getattr(member, 'material_spec', ''), getattr(member, 'material_spec_source', ''),
                              getattr(member, 'source_width', None))
    def project(role, member):
        key = review_design_key(settings, role, elevation_identity(role, member), result.source_elevation_bindings)
        spec = resolve_member_design(settings, role, key).material_spec if key is not None else ""
        return replace(member, material_spec=spec, material_spec_source="design_zone")
    source_facts = tuple((key, *value) for key, value in sorted(facts.items()))
    walers = tuple(project('waler', m) for m in result.walers)
    struts = tuple(project('strut', m) for m in result.struts)
    if source_facts == result.source_material_facts and walers == result.walers and struts == result.struts:
        return result
    return replace(result, source_material_facts=source_facts, walers=walers, struts=struts)


def split_design_state(design, previous, current):
    """Consume only explicit split operations; shared handles never identify children."""
    if design is None or not isinstance(design.settings, MemberDesignSettings):
        return design
    settings = design.settings
    old = {operation.operation_id: operation for operation in previous.operations}
    new = {operation.operation_id: operation for operation in current.operations}
    for key in new.keys() - old.keys():
        operation = new[key]
        parent = resolve_member_design(settings, "waler", operation.target_subject)
        for child in operation.children:
            settings = assign_member_zone(settings, "waler", child, parent.zone_id)
    retired = {child for key in old.keys() - new.keys() for child in old[key].children}
    settings = replace(settings, assignments=tuple(a for a in settings.assignments
                                                   if a.role != "waler" or a.member_id not in retired))
    from .design_zones import ReviewDesignState
    return ReviewDesignState(settings)


def validate_review_design_projection(settings: MemberDesignSettings, raw_elevations: object) -> None:
    state = MemberElevations(raw_elevations)
    for record in state.records.values():
        # Validation checks persisted consistency only; these bindings cannot
        # authorize a new runtime owner (the producer must reprove that).
        key = review_design_key(settings, record.role, record.identity, tuple(state.source_bindings.items()))
        if record.status == "active" and (key is None or
                record.value_mm != resolve_member_design(settings, record.role, key).elevation_mm):
            raise ValueError(f"Review 來源 {record.identity} 的高程投影與分區／托梁設定不一致。")
