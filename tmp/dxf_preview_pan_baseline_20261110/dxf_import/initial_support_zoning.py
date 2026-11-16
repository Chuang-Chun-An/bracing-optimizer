"""Conservative initial membership, using existing engineering geometry facts.

This policy suggests editable membership only. It never supplies solver
qualification, changes endpoints, or infers topology from spatial proximity.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from collections import Counter

from bracing_optimizer.domain.project_domain import LineSegment, Point
from bracing_optimizer.domain.support_adjacency import (
    SupportAxisFact, build_axis_fact, project_support_units, validate_support_axes,
)
from .waler_identity import waler_reference_identity, waler_subject_identity


@dataclass(frozen=True)
class FormalWalerPair:
    """Two unique, finite, same-elevation formal Waler subjects."""
    subjects: tuple[str, str]

    def __post_init__(self) -> None:
        if len(self.subjects) != 2 or not all(self.subjects) or self.subjects[0] == self.subjects[1]:
            raise ValueError('A formal pair requires two distinct subjects')
        object.__setattr__(self, 'subjects', tuple(sorted(self.subjects)))


@dataclass(frozen=True)
class InitialSupportUnit:
    member_ids: tuple[str, ...]
    axes: tuple[SupportAxisFact, ...]
    pair: FormalWalerPair | None = None

    @property
    def position(self) -> Point:
        return Point(math.fsum(a.midpoint.x for a in self.axes) / len(self.axes),
                     math.fsum(a.midpoint.y for a in self.axes) / len(self.axes))


def _direction(units):
    from dataclasses import replace
    axes = tuple(axis for unit in units for axis in unit.axes)
    return validate_support_axes(tuple(axis if all(math.isfinite(value) for value in
        (axis.axis.start.x, axis.axis.start.y, axis.axis.end.x, axis.axis.end.y))
        else replace(axis, direction=None) for axis in axes))


def _ordered(units):
    geometry = _direction(units)
    if not geometry.is_valid or geometry.row_direction is None:
        return None
    projection = project_support_units(tuple((str(i), u.member_ids, u.position)
                                             for i, u in enumerate(units)), geometry.row_direction)
    if not projection.is_valid:
        return None
    return tuple(units[int(p.unit_id)] for p in projection.projections)


def _components(units):
    """Direction closure is a competition scope, never permission to merge."""
    remaining = set(range(len(units)))
    components = []
    while remaining:
        stack = [remaining.pop()]
        found = []
        while stack:
            index = stack.pop()
            found.append(units[index])
            neighbors = {j for j in remaining if _direction((units[index], units[j])).is_valid}
            remaining -= neighbors
            stack.extend(neighbors)
        components.append(tuple(found))
    return tuple(components)


def initial_support_groups(units: tuple[InitialSupportUnit, ...]) -> tuple[tuple[str, ...], ...]:
    """Frozen candidates; no nearest, first-fit, ID winner or chain merge."""
    anchors = []
    for pair in sorted({unit.pair for unit in units if unit.pair is not None}, key=lambda p: p.subjects):
        for component in _components(tuple(u for u in units if u.pair == pair)):
            ordered = _ordered(component)
            anchors.extend((ordered,) if ordered is not None else ((u,) for u in component))
    unknown = _components(tuple(u for u in units if u.pair is None))
    proposals = [[] for _ in anchors]
    standalone = []
    for component in unknown:
        ordered = _ordered(component)
        if ordered is None:
            standalone.extend((u,) for u in component)
            continue
        # Inspect all frozen anchors, including possible assignments of any
        # individual unit, before choosing a unique whole-component candidate.
        competing = {i for i, anchor in enumerate(anchors)
                     if any(_direction((*anchor, u)).is_valid for u in component)}
        if not competing:
            standalone.append(ordered)
        elif len(competing) == 1:
            index = next(iter(competing))
            if _ordered((*anchors[index], *component)) is not None:
                proposals[index].extend(component)
            else:
                standalone.extend((u,) for u in component)
        else:
            standalone.extend((u,) for u in component)
    groups = list(standalone)
    for anchor, proposed in zip(anchors, proposals):
        ordered = _ordered((*anchor, *proposed))
        if ordered is None:
            groups.append(anchor)
            groups.extend((u,) for u in proposed)
        else:
            groups.append(ordered)
    return tuple(tuple(identifier for u in group for identifier in u.member_ids) for group in groups)


def formal_waler_pair(result, member) -> FormalWalerPair | None:
    """Consume formal terminal facts only; side evidence has no input port."""
    if not member.terminal_topology_authoritative or result.elevation_context is None:
        return None
    resolved = []
    for terminal in ('start', 'end'):
        facts = tuple(f for f in member.terminal_topology if f.terminal_name == terminal)
        if len(facts) != 1 or facts[0].reason_code or facts[0].competing_waler_source_handles:
            return None
        fact = facts[0]
        if not fact.waler_source_handles:
            return None
        subject = waler_reference_identity(fact.waler_source_handles, fact.waler_subject)
        targets = tuple(w for w in result.walers if waler_subject_identity(w) == subject)
        if len(targets) != 1 or not targets[0].has_available_layout_line or not result.elevation_context.compatible('strut', member, 'waler', targets[0]):
            return None
        if not all(math.isfinite(float(coordinate)) for point in
                   (member.world_start, member.world_end, targets[0].world_start, targets[0].world_end)
                   for coordinate in point):
            return None
        # TerminalTopology is the recognition/revalidation finite-geometry
        # contract. A displayed From/To ID alone never qualifies this port.
        target_id = member.from_waler if terminal == 'start' else member.to_waler
        if targets[0].id != target_id:
            return None
        resolved.append(subject)
    return FormalWalerPair(tuple(resolved)) if len(set(resolved)) == 2 else None


def support_units_from_result(result) -> tuple[InitialSupportUnit, ...]:
    members = {m.id: m for m in result.struts}
    pairs = tuple(c for c in result.double_support_candidates if c.is_formally_accepted
                  and c.first_strut_id in members and c.second_strut_id in members)
    occupation = Counter(identifier for c in pairs for identifier in (c.first_strut_id, c.second_strut_id))
    groups = [(c.first_strut_id, c.second_strut_id) for c in pairs
              if occupation[c.first_strut_id] == occupation[c.second_strut_id] == 1]
    occupied = {identifier for group in groups for identifier in group}
    groups.extend((identifier,) for identifier in members if identifier not in occupied)
    units = []
    for group in groups:
        axes = tuple(build_axis_fact(identifier, LineSegment(
            Point(*members[identifier].world_start), Point(*members[identifier].world_end))) for identifier in group)
        pair_facts = tuple(formal_waler_pair(result, members[identifier]) for identifier in group)
        pair = pair_facts[0] if pair_facts and all(p == pair_facts[0] for p in pair_facts) else None
        units.append(InitialSupportUnit(group, axes, pair))
    return tuple(units)
