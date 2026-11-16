"""Read-only geometry facts for design-zone display; no display policy lives here."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Iterable

from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design

if TYPE_CHECKING:
    from .project_data import ProjectDataModel

Point = tuple[float, float]
MemberKey = tuple[str, str]
ZONE_GEOMETRY_ROLES = ("waler", "strut", "brace", "corner_brace")


@dataclass(frozen=True)
class ZoneGeometryFact:
    owner_scope: str
    zone_id: str
    zone_name: str
    member_key: MemberKey
    points: tuple[Point, ...]
    elevation_mm: int | None = None
    base_visible: bool = True

    @property
    def role(self) -> str:
        return self.member_key[0]


def finite_path(points: Iterable[Iterable[object]]) -> tuple[Point, ...]:
    """Invalid geometry contributes nothing; never repair or modify its owner."""
    try:
        path = tuple((float(x), float(y)) for x, y in points)
    except (TypeError, ValueError, OverflowError):
        return ()
    return path if len(path) >= 2 and all(math.isfinite(v) for p in path for v in p) else ()


def project_zone_geometry(
    data: ProjectDataModel, *, owner_scope: str = "project",
    base_visible_keys: frozenset[MemberKey] | None = None,
) -> tuple[ZoneGeometryFact, ...]:
    """Consume current Project authority, including uniquely bound corner facts."""
    settings = data.support_design_settings
    if not isinstance(settings, MemberDesignSettings):
        return ()
    geometries: dict[MemberKey, list[tuple[Point, ...]]] = {}
    for table, role, field in (("walers", "waler", "WalerID"), ("struts", "strut", "StrutID"),
                               ("braces", "brace", "BraceID")):
        for row in getattr(data, table):
            key = (role, str(row.get(field, "") or "").strip())
            path = finite_path(((row.get("StartX"), row.get("StartY")),
                                (row.get("EndX"), row.get("EndY"))))
            geometries.setdefault(key, []).append(path)
    sources = getattr(data, "engineering_constraint_sources", None)
    registry = getattr(data, "auxiliary_design_members", None)
    if sources is not None and registry is not None:
        source_counts = Counter(source.key for source in sources.sources)
        for member in registry.members:
            if member.role != "corner_brace" or source_counts[member.source_key] != 1:
                continue
            source = next(s for s in sources.sources if s.key == member.source_key)
            if (source.role, source.member_id) == (member.role, member.id) and not source.disabled_reason:
                geometries.setdefault((member.role, member.id), []).append(finite_path(source.geometry))
    facts = []
    for assignment in settings.assignments:
        key = (assignment.role, assignment.member_id)
        paths = geometries.get(key, ())
        if len(paths) != 1 or not paths[0]:
            continue
        resolved = resolve_member_design(settings, *key)
        facts.append(ZoneGeometryFact(owner_scope, resolved.zone_id, resolved.zone_name, key,
            paths[0], resolved.elevation_mm, base_visible_keys is None or key in base_visible_keys))
    return tuple(facts)
