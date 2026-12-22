"""Snapshot-only Live Review geometry projection, never recognition or qualification."""

from __future__ import annotations

from collections import Counter

from bracing_optimizer.application.design_zone_annotation_projection import (
    MemberKey, ZoneGeometryFact, ZONE_GEOMETRY_ROLES, finite_path,
)
from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from .member_elevations import ROLE_COLLECTIONS, elevation_identity
from .member_design_projection import review_design_key


def review_zone_geometry(
    result, settings, *, owner_scope: str = "review",
    base_visible_keys: frozenset[MemberKey] | None = None,
) -> tuple[ZoneGeometryFact, ...]:
    """Assignments use proven source keys; display IDs only address visibility."""
    if result is None or not isinstance(settings, MemberDesignSettings):
        return ()
    facts = []
    for role in ZONE_GEOMETRY_ROLES:
        members = getattr(result, ROLE_COLLECTIONS[role])
        keys = [(member, review_design_key(settings, role, elevation_identity(role, member),
                    getattr(result, 'source_elevation_bindings', ()))) for member in members]
        counts = Counter(key for _, key in keys)
        ids = Counter(member.id for member in members)
        for member, source_key in keys:
            if source_key is None or counts[source_key] != 1 or ids[member.id] != 1:
                continue
            resolved = resolve_member_design(settings, role, source_key)
            if resolved.zone_id is None:
                continue
            path = finite_path((member.start, member.end))
            if not path:
                continue
            facts.append(ZoneGeometryFact(owner_scope, resolved.zone_id, resolved.zone_name,
                (role, source_key), path, resolved.elevation_mm,
                base_visible_keys is None or (role, member.id) in base_visible_keys))
    return tuple(facts)
