"""Operation-local source units; never a new root, authority or body geometry.

These conservative sufficient witnesses inspect the complete original ledger.
A failed witness preserves the old caller route. Scoring and formal adoption
are separate from source partition evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from typing import TYPE_CHECKING, Sequence

from .corner_brace_end_plate_geometry import finite_junctions
from .corner_brace_recognition import (
    _CanonicalGeometry, _CornerBraceBodyAdmissionEvidence,
    _build_canonical_geometry, _dot, _stable_hash, canonical_direction,
)
from .geometry import Point
from .models import CornerBraceBodyGeometryEvidence, GeometryTolerances

if TYPE_CHECKING:
    from .corner_brace_scope import _CornerBraceOperationScope
    from .corner_brace_visible_support import _SupportBundle
    from .corner_brace_tolerant_support import _TolerantSupportBundle


@dataclass(frozen=True)
class _CornerBraceBodyUnit:
    """One proved source extent with an explicit full-ledger membership."""

    key: str
    source_ids: tuple[str, ...]
    body_signatures: tuple[str, ...]
    raw_indices: tuple[int, ...]
    principal_support_ids: tuple[str, ...]
    proof_kind: str


@dataclass(frozen=True)
class _CornerBraceBodyUnitPlan:
    root_key: str
    units: tuple[_CornerBraceBodyUnit, ...] = ()
    unassigned_source_ids: tuple[str, ...] = ()
    cross_unit_signatures: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()

    @property
    def proved(self) -> bool:
        return bool(self.units) and not self.reasons


def _raw_contact_components(lines: Sequence[tuple[Point, Point]]) -> tuple[tuple[int, ...], ...]:
    """Contact only proposes a partition; it does not prove body independence."""
    remaining = set(range(len(lines)))
    parts = []
    while remaining:
        stack = [min(remaining)]
        remaining.remove(stack[0])
        part = []
        while stack:
            index = stack.pop()
            part.append(index)
            neighbours = {
                other for other in remaining
                if finite_junctions(lines[index], lines[other])
            }
            remaining.difference_update(neighbours)
            stack.extend(sorted(neighbours, reverse=True))
        parts.append(tuple(sorted(part)))
    return tuple(sorted(parts, key=lambda part: (-len(part), part)))


def _body_physical_key(body: CornerBraceBodyGeometryEvidence) -> tuple:
    return tuple(sorted(
        tuple(sorted(tuple(sorted(fragment.line)) for fragment in track.fragments))
        for track in body.rail_tracks
    ))


def _body_source_ids(body: CornerBraceBodyGeometryEvidence) -> frozenset[str]:
    return frozenset(fragment.id for track in body.rail_tracks for fragment in track.fragments)


_PERMANENT_SHORT_MINIMUM_WIDTH_MM = 250.0
_PERMANENT_SHORT_MINIMUM_SLENDERNESS = 3.0
_PERMANENT_SHORT_SIDE_LIMIT_MM = Fraction(75)


def _permanently_short_body(
    body: CornerBraceBodyGeometryEvidence,
    tolerances: GeometryTolerances | None = None,
) -> bool:
    """Prove both sides cannot reach the existing visible-length admission.

    Width >250, slenderness >=3 and visible >0.5*(D-600) require visible >75.
    Bound actual binary64 projected intervals, including every exact longest
    representative tie and the current body frame. Geometric lengths alone
    do not bound cancellation in large WCS dot products. This proof never
    removes a Body, changes admission, fills a gap, or supplies authority.
    """
    if (not math.isfinite(body.rail_separation_mm)
            or body.rail_separation_mm <= _PERMANENT_SHORT_MINIMUM_WIDTH_MM
            or len(body.rail_tracks) != 2
            or (tolerances is not None
                and tolerances.minimum_corner_brace_expected_slenderness_ratio
                < _PERMANENT_SHORT_MINIMUM_SLENDERNESS)):
        return False
    sides = tuple(tuple(fragment.line for fragment in track.fragments)
                  for track in body.rail_tracks)
    if any(not side for side in sides):
        return False
    lines = tuple(line for side in sides for line in side)
    if any(not math.isfinite(value) for line in lines for point in line for value in point):
        return False
    lengths = {line: sum((Fraction(b) - Fraction(a)) ** 2 for a, b in zip(*line))
               for line in lines}
    longest = max(lengths.values())
    if not longest:
        return False
    directions = {canonical_direction(line) for line, length in lengths.items()
                  if length == longest}
    directions.add(body.canonical_direction)
    # A successful side bound is <=75; all nonnegative partial sums then stay
    # below150. One full ULP per interval subtraction plus final fsum is an
    # outward arithmetic bound, not an engineering tolerance.
    rounding_unit = Fraction(math.ulp(float(2 * _PERMANENT_SHORT_SIDE_LIMIT_MM)))
    for direction in directions:
        if direction is None or any(not math.isfinite(value) for value in direction):
            return False
        for side in sides:
            total = Fraction(0)
            for line in side:
                values = tuple(_dot(point, direction) for point in line)
                if any(not math.isfinite(value) for value in values):
                    return False
                total += abs(Fraction(values[1]) - Fraction(values[0]))
            if total + (len(side) + 1) * rounding_unit > _PERMANENT_SHORT_SIDE_LIMIT_MM:
                return False
    return True


def _convex_source_hull(points: Sequence[Point]) -> tuple:
    """Exact hull of binary64 source coordinates, used only to veto a split."""
    points = sorted(set(tuple(Fraction(value) for value in point) for point in points))
    if len(points) <= 1:
        return tuple(points)

    def cross(first, second, third):
        return ((second[0] - first[0]) * (third[1] - first[1])
                - (second[1] - first[1]) * (third[0] - first[0]))

    lower, upper = [], []
    for point in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    for point in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    return tuple(lower[:-1] + upper[:-1])


def _source_hulls_disjoint(first: tuple, second: tuple) -> bool:
    for polygon in (first, second):
        for start, end in zip(polygon, (*polygon[1:], polygon[0])):
            normal = (end[1] - start[1], start[0] - end[0])
            left = tuple(x * normal[0] + y * normal[1] for x, y in first)
            right = tuple(x * normal[0] + y * normal[1] for x, y in second)
            if max(left) < min(right) or max(right) < min(left):
                return True
    return False


def _parallel_corridors_overlap(first, second, first_points, second_points, tolerances) -> bool:
    cosine = abs(sum(a * b for a, b in zip(first.canonical_direction, second.canonical_direction)))
    angle = math.degrees(math.acos(min(1.0, max(-1.0, cosine))))
    if angle > tolerances.parallel_angle_tolerance_deg:
        return False
    for direction in (first.canonical_direction, second.canonical_direction):
        normal = tuple(Fraction(value) for value in (-direction[1], direction[0]))
        left = tuple(sum(Fraction(v) * n for v, n in zip(point, normal)) for point in first_points)
        right = tuple(sum(Fraction(v) * n for v, n in zip(point, normal)) for point in second_points)
        if max(min(left), min(right)) <= min(max(left), max(right)):
            return True
    return False


def _source_raw_indices(support, bundle=None, support_index=None) -> frozenset[int]:
    indices = {index for atom in support.atoms for index in atom.raw_indices}
    if bundle is not None and hasattr(bundle, "projection"):
        projection = bundle.projection
        representative = projection.representative_indices[support_index]
        indices.update(item.raw_index for item in projection.raw_projections
                       if item.representative_index == representative)
    return frozenset(indices)


def _unit(geometry, source_ids, raw_indices, signatures, principals, kind):
    sources = {source.id: source.line for source in geometry.sources}
    source_ids = tuple(sorted(source_ids))
    # This is a call-local audit key, never a persistent target or owner.
    key = "BODY-UNIT:" + _stable_hash((
        geometry.root_key, tuple(sources[identifier] for identifier in source_ids),
    ))
    return _CornerBraceBodyUnit(
        key, source_ids, tuple(sorted(signatures)), tuple(sorted(raw_indices)),
        tuple(sorted(principals)), kind,
    )


def _independent_source_units(geometry, bundle, admissions, tolerances, parts, source_parts,
                              *, _check_potential=False):
    # The strict template entry accounts for every potential body. The original
    # general G2 route is kept unchanged while its wider principal-family proof
    # remains a separate unresolved design issue.
    if len(parts) < 2:
        return None
    originals = {}
    for body in geometry.bodies:
        originals.setdefault(_body_physical_key(body), []).append(body)
    local = {}
    for index in range(len(parts)):
        supports = tuple(
            support for support, source in zip(bundle.supports, geometry.sources)
            if source_parts[source.id] == frozenset((index,))
        )
        if supports:
            local[index] = _build_canonical_geometry(
                geometry.root_key, geometry.source_handles, supports, tolerances,
            )
    seeds = tuple(index for index, value in local.items() if len(value.bodies) == 1)
    if len(seeds) < 2:
        return None
    # A complete selected track must belong to a single source region. A pair
    # of complete tracks from different proved regions remains ledger evidence
    # but is explicitly a cross-unit combination, not a third body unit.
    if any(
        len(set().union(*(source_parts[f.id] for f in track.fragments))) != 1
        for body in geometry.bodies for track in body.rail_tracks
    ):
        return None
    points = {index: tuple(point for raw_index in parts[index] for point in bundle.raw[raw_index].line)
              for index in seeds}
    hulls = {index: _convex_source_hull(points[index]) for index in seeds}
    for offset, first in enumerate(seeds):
        for second in seeds[offset + 1:]:
            if (not _source_hulls_disjoint(hulls[first], hulls[second])
                    or _parallel_corridors_overlap(
                        local[first].bodies[0], local[second].bodies[0],
                        points[first], points[second], tolerances)):
                return None
    units = []
    assigned = set()
    for index in seeds:
        seed = local[index].bodies[0]
        matches = originals.get(_body_physical_key(seed), ())
        if len(matches) != 1:
            return None
        original = matches[0]
        if (seed.midline != original.midline
                or seed.rail_separation_mm != original.rail_separation_mm):
            return None
        source_ids = {identifier for identifier, membership in source_parts.items()
                      if membership == frozenset((index,))}
        signatures = tuple(body.signature for body in geometry.bodies
                           if _body_source_ids(body) <= source_ids)
        assigned.update(source_ids)
        units.append(_unit(
            geometry, source_ids, parts[index], signatures,
            _body_source_ids(original), "independent_source_component",
        ))
    cross_unit = []
    admitted = {item.body_signature for item in admissions if item.admitted}
    for body in geometry.bodies:
        members = _body_source_ids(body)
        if any(members <= set(unit.source_ids) for unit in units):
            continue
        if members <= assigned:
            cross_unit.append(body.signature)
        elif ((_check_potential and not _permanently_short_body(body, tolerances))
              or (not _check_potential and body.signature in admitted)):
            return None
    return _CornerBraceBodyUnitPlan(
        geometry.root_key, tuple(sorted(units, key=lambda unit: unit.key)),
        tuple(sorted(set(source_parts) - assigned)), tuple(sorted(cross_unit)),
    )


def _principal_source_unit(geometry, bundle, admissions, tolerances, parts, source_parts):
    by_admission = {item.body_signature: item for item in admissions}
    admitted = tuple(body for body in geometry.bodies if by_admission[body.signature].admitted)
    pairs = []
    for body in admitted:
        evidence = by_admission[body.signature]
        if min(evidence.visible_lengths_mm) <= evidence.visible_threshold_mm:
            continue
        start, end = sorted(sum(a * b for a, b in zip(point, body.canonical_direction))
                            for point in evidence.finite_intersections)
        witnesses = []
        for track in body.rail_tracks:
            members = []
            for fragment in track.fragments:
                low, high = sorted(sum(a * b for a, b in zip(point, body.canonical_direction))
                                   for point in fragment.line)
                if max(0.0, min(high, end) - max(low, start)) > evidence.visible_threshold_mm:
                    members.append(fragment.id)
            witnesses.append(members)
        if all(len(members) == 1 for members in witnesses):
            pairs.append((tuple(sorted(members[0] for members in witnesses)), body))
    principal_pairs = {pair for pair, _body in pairs}
    if len(principal_pairs) != 1:
        return None
    principal = next(iter(principal_pairs))
    if any(not set(principal).intersection(_body_source_ids(body)) for body in admitted):
        return None
    relationship_keys = {
        tuple((rel.waler_source_handles, rel.strut_source_handles, rel.waler_subject)
              for rel in by_admission[body.signature].relationships)
        for body in admitted
    }
    if len(relationship_keys) != 1:
        return None
    representative = next(body for pair, body in pairs if pair == principal)
    sources = {source.id: source for source in geometry.sources}
    axis, normal = representative.canonical_direction, representative.canonical_normal
    intervals = tuple(sorted(sum(a * b for a, b in zip(point, axis)) for point in sources[sid].line)
                      for sid in principal)
    low, high = max(row[0] for row in intervals), min(row[1] for row in intervals)
    if not low < high:
        return None
    station = (low + high) / 2.0
    section = []
    for source in geometry.sources:
        start, end = source.line
        positions = tuple(sum(a * b for a, b in zip(point, axis)) for point in source.line)
        if not min(positions) < station < max(positions):
            continue
        direction = canonical_direction(source.line)
        cosine = abs(sum(a * b for a, b in zip(axis, direction)))
        angle = math.degrees(math.acos(min(1.0, max(-1.0, cosine))))
        if angle > tolerances.parallel_angle_tolerance_deg:
            continue
        fraction = (station - positions[0]) / (positions[1] - positions[0])
        point = tuple(start[k] + fraction * (end[k] - start[k]) for k in (0, 1))
        section.append((source.id, sum(a * b for a, b in zip(point, normal))))
    valid_pairs = {
        tuple(sorted((first[0], second[0])))
        for index, first in enumerate(section) for second in section[index + 1:]
        if tolerances.minimum_corner_brace_rail_separation_mm < abs(first[1] - second[1])
        <= tolerances.maximum_corner_brace_rail_separation_mm
    }
    if valid_pairs != {principal}:
        return None
    principal_parts = set().union(*(source_parts[sid] for sid in principal))
    # The principal witness alone cannot annex an unrelated failed subsystem.
    # Every body-bearing component must be inside the proved source unit;
    # raw contact is used only together with all preceding finite witnesses.
    source_ids = {sid for sid, membership in source_parts.items() if membership <= principal_parts}
    if any(not _body_source_ids(body) <= source_ids for body in geometry.bodies):
        return None
    raw_indices = set().union(*(set(parts[index]) for index in principal_parts))
    unit = _unit(
        geometry, source_ids, raw_indices,
        (body.signature for body in geometry.bodies), principal, "single_principal_body_core",
    )
    return _CornerBraceBodyUnitPlan(
        geometry.root_key, (unit,), tuple(sorted(set(source_parts) - source_ids)),
    )


def _source_unit_scope_failure(
    geometry: _CanonicalGeometry,
    bundle: _SupportBundle | _TolerantSupportBundle,
    context: _CornerBraceOperationScope,
    *, _support_evidence=None,
) -> str | None:
    """Share the original root-local checks without admission or ranking."""
    from .corner_brace_scope import _assess_corner_brace_scope
    from .corner_brace_tolerant_support import _TolerantSupportBundle, _tolerant_bundle_valid

    if (context is None or bundle is None
            or context.root_key != geometry.root_key
            or context.source_handles != geometry.source_handles
            or bundle.root_key != geometry.root_key
            or bundle.source_handles != geometry.source_handles):
        return "original_source_geometry_scope_mismatch"
    if type(bundle) is _TolerantSupportBundle:
        if not _tolerant_bundle_valid(bundle, context=context, _support_evidence=_support_evidence):
            return "original_scope_proof_mismatch"
    elif not bundle.proof.geometry_proved or _assess_corner_brace_scope(
        bundle.root_key, bundle.source_handles,
        tuple(raw.leaf for raw in bundle.raw), (context,),
    ) != bundle.proof:
        return "original_scope_proof_mismatch"
    if type(bundle) is not _TolerantSupportBundle and _support_evidence is not None:
        from .corner_brace_support_audit import _CornerBraceSupportEvidence
        if (type(_support_evidence) is not _CornerBraceSupportEvidence
                or not _support_evidence.valid_for(bundle, context=context)):
            return "original_scope_proof_mismatch"
    if tuple(source.line for source in geometry.sources) != tuple(support.line for support in bundle.supports):
        raise AssertionError("Source unit geometry does not match the original complete root ledger")
    return None


def _source_partition(geometry, bundle):
    parts = _raw_contact_components(tuple(raw.line for raw in bundle.raw))
    raw_part = {raw_index: index for index, part in enumerate(parts) for raw_index in part}
    source_parts = {
        source.id: frozenset(raw_part[index] for index in _source_raw_indices(support, bundle, support_index))
        for support_index, (source, support) in enumerate(zip(geometry.sources, bundle.supports))
    }
    return parts, source_parts


def _complete_geometry_ledger(geometry: _CanonicalGeometry) -> None:
    """Reject truncated or foreign geometry rather than certifying its subset."""
    if type(geometry) is not _CanonicalGeometry:
        raise AssertionError("Geometry grouping requires the original complete canonical ledger")
    sources = {source.id: source.line for source in geometry.sources}
    signatures = {body.signature for body in geometry.bodies}
    if (len(sources) != len(geometry.sources) or len(signatures) != len(geometry.bodies)
            or len(geometry.pairs) != len(geometry.tracks) * (len(geometry.tracks) - 1) // 2
            or {pair.body_signature for pair in geometry.pairs if pair.body_signature} != signatures
            or any(pair.root_key != geometry.root_key for pair in geometry.pairs)):
        raise AssertionError("Geometry grouping requires every original track, pair and Body")
    for track in geometry.tracks:
        if any(sources.get(fragment.id) != fragment.line for fragment in track.fragments):
            raise AssertionError("Geometry track does not match its original finite sources")
    for body in geometry.bodies:
        if (body.group_key != geometry.root_key or body.source_handles != geometry.source_handles
                or len(body.rail_tracks) != 2
                or any(track not in geometry.tracks for track in body.rail_tracks)
                or body.selected_track_ids != tuple(track.id for track in body.rail_tracks)):
            raise AssertionError("Geometry Body differs from the original root track ledger")


def _single_possible_geometry_unit(geometry, bundle, parts, source_parts, tolerances):
    possible = tuple(body for body in geometry.bodies if not _permanently_short_body(body, tolerances))
    if len(possible) != 1:
        return None
    body, = possible
    principals = _body_source_ids(body)
    principal_parts = set().union(*(source_parts[sid] for sid in principals))
    source_ids = {sid for sid, membership in source_parts.items() if membership <= principal_parts}
    if not principals <= source_ids:
        return None
    raw_indices = set().union(*(set(parts[index]) for index in principal_parts))
    unit = _unit(geometry, source_ids, raw_indices,
                 (item.signature for item in geometry.bodies if _body_source_ids(item) <= source_ids),
                 principals, "single_possible_geometry_body")
    return _CornerBraceBodyUnitPlan(geometry.root_key, (unit,),
                                    tuple(sorted(set(source_parts) - source_ids)))


def _prove_corner_brace_geometry_units(
    geometry: _CanonicalGeometry,
    bundle: _SupportBundle | _TolerantSupportBundle,
    context: _CornerBraceOperationScope,
    tolerances: GeometryTolerances,
    *, _support_evidence=None,
) -> _CornerBraceBodyUnitPlan:
    """Prove geometry-only source units, independently of local connections.

    This deliberately narrow entry is for complete template qualification.
    A plan is neither a winner nor an independence/Ownership certificate.
    Unknown geometry keeps its full original ledger and normal complete route.
    The general admission-first G2 family/ranking entry remains separate.
    """
    reason = _source_unit_scope_failure(geometry, bundle, context,
                                        _support_evidence=_support_evidence)
    if reason:
        return _CornerBraceBodyUnitPlan(geometry.root_key, reasons=(reason,))
    _complete_geometry_ledger(geometry)
    if not geometry.bodies:
        return _CornerBraceBodyUnitPlan(geometry.root_key, reasons=("no_geometry_body",))
    parts, source_parts = _source_partition(geometry, bundle)
    independent = _independent_source_units(geometry, bundle, (), tolerances, parts, source_parts,
                                             _check_potential=True)
    if independent is not None:
        return independent
    single = _single_possible_geometry_unit(geometry, bundle, parts, source_parts, tolerances)
    return single if single is not None else _CornerBraceBodyUnitPlan(
        geometry.root_key, reasons=("geometry_body_units_not_proved",))


def _prove_corner_brace_body_units(
    geometry: _CanonicalGeometry,
    bundle: _SupportBundle | _TolerantSupportBundle,
    context: _CornerBraceOperationScope,
    admissions: Sequence[_CornerBraceBodyAdmissionEvidence],
    tolerances: GeometryTolerances,
    *, _support_evidence=None,
) -> _CornerBraceBodyUnitPlan:
    """Return general G2 units; geometry-only template proof is separate."""
    def unproved(reason):
        return _CornerBraceBodyUnitPlan(geometry.root_key, reasons=(reason,))

    reason = _source_unit_scope_failure(geometry, bundle, context,
                                        _support_evidence=_support_evidence)
    if reason:
        return unproved(reason)
    if ({item.body_signature for item in admissions} != {body.signature for body in geometry.bodies}
            or len(admissions) != len(geometry.bodies)
            or any(item.group_key != geometry.root_key for item in admissions)):
        raise AssertionError("Source unit evidence does not match the original complete root ledger")
    if not any(item.admitted for item in admissions):
        return unproved("no_admitted_body")
    parts, source_parts = _source_partition(geometry, bundle)
    independent = _independent_source_units(
        geometry, bundle, admissions, tolerances, parts, source_parts,
    )
    if independent is not None:
        return independent
    principal = _principal_source_unit(
        geometry, bundle, admissions, tolerances, parts, source_parts,
    )
    return principal if principal is not None else unproved("single_body_unit_not_proved")

