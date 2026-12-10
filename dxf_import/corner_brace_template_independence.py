"""Conservative, operation-local separation evidence for complete body units.

Separated source regions prove the absence of cross-region graph/containment
dependencies. They never stand in for a plate polygon or an Ownership winner.
The original finite classifier remains responsible for every complete route.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .corner_brace_body_selection import _convex_source_hull, _source_raw_indices
from . import corner_brace_end_plate_geometry as finite
from .corner_brace_recognition import _canonical_terminal_cuts


@dataclass(frozen=True)
class _TemplateIndependentRegions:
    unit_leaves: tuple[tuple, ...]
    orphan_leaves: tuple[tuple, ...]
    body_memberships: tuple[tuple[str, tuple[int, ...]], ...]
    source_memberships: tuple[tuple[str, int], ...]
    cut_memberships: tuple[tuple[str, tuple[str, ...]], ...]
    dependencies: tuple


@dataclass(frozen=True)
class _BoundIndependentRegions:
    unit_keys: tuple[str, ...]
    source_memberships: tuple[tuple[str, int], ...]
    body_memberships: tuple[tuple[str, int], ...]
    cut_memberships: tuple[tuple[str, tuple[str, ...]], ...]


def _miss(reason: str):
    from .corner_brace_block_body_templates import _CornerBraceTemplateMiss
    raise _CornerBraceTemplateMiss(reason)


def _dependencies() -> tuple:
    return (_convex_source_hull, _source_raw_indices, finite.SOURCE_PRECISION_MM,
            finite.finite_junctions, finite.point_on_segment, finite.supporting_distance,
            finite.station, finite.interpolate, finite.distance, _canonical_terminal_cuts,
            _separating_gap, _check_regions, _source_regions, _body_regions,
            _cut_regions, _plan_regions, _leaf, _TemplateIndependentRegions, _BoundIndependentRegions)


def _leaf(raw) -> tuple:
    return raw.leaf.leaf_handle, raw.leaf.instance_path[1:], raw.entity_type, raw.order[1]


def _separating_gap(first: tuple, second: tuple) -> bool:
    """Exact binary64 hull separation with a conservative closure margin."""
    margin = 2 * Fraction(finite.SOURCE_PRECISION_MM)
    for polygon in (first, second):
        for start, end in zip(polygon, (*polygon[1:], polygon[0])):
            normal = end[1] - start[1], start[0] - end[0]
            norm = abs(normal[0]) + abs(normal[1])
            if not norm:
                continue
            left = tuple(sum(p[k] * normal[k] for k in (0, 1)) for p in first)
            right = tuple(sum(p[k] * normal[k] for k in (0, 1)) for p in second)
            if min(right) - max(left) > margin * norm or min(left) - max(right) > margin * norm:
                return True
    return False


def _check_regions(bundle, regions: tuple[tuple[int, ...], ...]) -> None:
    if (not regions or any(not region for region in regions)
            or sorted(i for region in regions for i in region) != list(range(len(bundle.raw)))):
        _miss('complete_disjoint_independence_partition_required')
    hulls = tuple(_convex_source_hull(tuple(p for i in region for p in bundle.raw[i].line))
                  for region in regions)
    for index, first in enumerate(regions):
        for other_index in range(index + 1, len(regions)):
            second = regions[other_index]
            if not _separating_gap(hulls[index], hulls[other_index]):
                _miss('independent_source_regions_not_strictly_separated')
            # Preserve the actual finite predicate as an independent veto.
            # In particular, a hull calculation cannot override a real junction.
            if any(finite.finite_junctions(bundle.raw[i].line, bundle.raw[j].line)
                   for i in first for j in second):
                _miss('actual_cross_region_finite_junction')


def _source_regions(sources, bundle, regions) -> dict[str, int]:
    if (len(sources) != len(bundle.supports)
            or tuple(s.line for s in sources) != tuple(s.line for s in bundle.supports)
            or len({s.id for s in sources}) != len(sources)):
        raise AssertionError('Independence sources do not match actual finite carriers')
    by_raw = {raw: index for index, region in enumerate(regions) for raw in region}
    result = {}
    for index, (source, support) in enumerate(zip(sources, bundle.supports)):
        raw = _source_raw_indices(support, bundle, index)
        if not raw or not raw <= by_raw.keys():
            raise AssertionError('Independence carrier lost its original raw provenance')
        membership = {by_raw[i] for i in raw}
        if len(membership) != 1:
            _miss('finite_carrier_crosses_independence_regions')
        result[source.id] = next(iter(membership))
    return result


def _body_regions(bodies, memberships, unit_count, cross_signatures=()):
    result = []
    for body in bodies:
        sides = []
        for track in body.rail_tracks:
            if any(fragment.id not in memberships for fragment in track.fragments):
                raise AssertionError('Independent Body contains a foreign finite source')
            regions = {memberships[fragment.id] for fragment in track.fragments}
            if len(regions) != 1:
                _miss('selected_track_crosses_independent_regions')
            sides.append(next(iter(regions)))
        regions = tuple(sorted(set(sides)))
        if not regions or max(regions) >= unit_count:
            _miss('body_in_unassigned_independence_region')
        if len(regions) != 1 and body.signature not in cross_signatures:
            _miss('unexplained_cross_region_body')
        if len(regions) == 1 and body.signature in cross_signatures:
            raise AssertionError('Cross-unit ledger contradicts actual Body supports')
        result.append((body.signature, regions))
    return tuple(result)


def _cut_regions(bodies, sources, memberships, tolerances, body_memberships):
    rows = []
    body_regions = dict(body_memberships)
    for body in bodies:
        regions = body_regions[body.signature]
        if len(regions) != 1:
            continue  # G1 cross-unit combinations are retained ledger, not hosts.
        cuts = _canonical_terminal_cuts(body, sources, tolerances)
        carriers = tuple(cut.carrier_id for cut in cuts)
        if any(memberships[identifier] != regions[0] for identifier in carriers):
            _miss('terminal_carrier_crosses_independent_regions')
        rows.append((body.signature, carriers))
    return tuple(rows)


def _plan_regions(bundle, plan):
    if not plan.proved or plan.root_key != bundle.root_key:
        _miss('complete_pure_source_unit_plan_required')
    units = tuple(tuple(unit.raw_indices) for unit in plan.units)
    assigned = {i for region in units for i in region}
    remaining = set(range(len(bundle.raw))) - assigned
    # Orphans have no authority. Splitting their actual contact components is
    # only a sufficient isolation test, never a new recognition grouping rule.
    orphans = []
    while remaining:
        seed = min(remaining)
        remaining.remove(seed)
        part, pending = {seed}, [seed]
        while pending:
            line = bundle.raw[pending.pop()].line
            neighbours = {i for i in remaining if finite.finite_junctions(line, bundle.raw[i].line)}
            remaining.difference_update(neighbours)
            part.update(neighbours)
            pending.extend(neighbours)
        orphans.append(tuple(sorted(part)))
    return units, tuple(orphans)


def _prove_template_independence(geometry, bundle, plan, tolerances) -> _TemplateIndependentRegions:
    """Inspect the complete first ledger; absence of proof is a normal miss."""
    if geometry.root_key != bundle.root_key or geometry.source_handles != bundle.source_handles:
        raise AssertionError('Independence ledger belongs to a foreign source root')
    units, orphans = _plan_regions(bundle, plan)
    regions = (*units, *orphans)
    _check_regions(bundle, regions)
    membership = _source_regions(geometry.sources, bundle, regions)
    for unit_index, unit in enumerate(plan.units):
        if set(unit.source_ids) != {identifier for identifier, region in membership.items() if region == unit_index}:
            raise AssertionError('Unit source membership contradicts complete raw partition')
    # Complete tracks, including those which produced no Body, cannot cross a
    # partition. Their later continuous support cannot acquire another owner.
    for track in geometry.tracks:
        if len({membership[f.id] for f in track.fragments}) != 1:
            _miss('complete_track_crosses_independent_regions')
    bodies = _body_regions(geometry.bodies, membership, len(units), plan.cross_unit_signatures)
    classified = {signature for unit in plan.units for signature in unit.body_signatures}
    classified.update(plan.cross_unit_signatures)
    if classified != {body.signature for body in geometry.bodies}:
        _miss('independence_does_not_cover_complete_body_ledger')
    cuts = _cut_regions(geometry.bodies, geometry.sources, membership, tolerances, bodies)
    return _TemplateIndependentRegions(
        tuple(tuple(sorted(_leaf(bundle.raw[i]) for i in region)) for region in units),
        tuple(tuple(sorted(_leaf(bundle.raw[i]) for i in region)) for region in orphans),
        bodies, tuple(sorted(membership.items())), cuts, _dependencies())


def _bind_template_independence(certificate, bundle, target_plan, sources, bodies,
                                tolerances) -> _BoundIndependentRegions:
    """Recheck actual target regions and all finite cuts without graph building."""
    if type(certificate) is not _TemplateIndependentRegions or certificate.dependencies != _dependencies():
        raise AssertionError('Corrupt or stale template independence certificate')
    units, orphans = _plan_regions(bundle, target_plan)
    unit_leaves = tuple(tuple(sorted(_leaf(bundle.raw[i]) for i in region)) for region in units)
    orphan_leaves = tuple(tuple(sorted(_leaf(bundle.raw[i]) for i in region)) for region in orphans)
    if (len(set(unit_leaves)) != len(unit_leaves)
            or set(unit_leaves) != set(certificate.unit_leaves)
            or sorted(orphan_leaves) != sorted(certificate.orphan_leaves)):
        _miss('complete_independent_leaf_partition_not_rebound')
    # Match complete definition identities, never the target plan's hash order.
    order = tuple(unit_leaves.index(leaves) for leaves in certificate.unit_leaves)
    units = tuple(units[index] for index in order)
    orphan_by_leaf = dict(zip(orphan_leaves, orphans))
    orphans = tuple(orphan_by_leaf[leaves] for leaves in certificate.orphan_leaves)
    regions = (*units, *orphans)
    _check_regions(bundle, regions)
    membership = _source_regions(sources, bundle, regions)
    body_membership = _body_regions(bodies, membership, len(units))
    cuts = _cut_regions(bodies, sources, membership, tolerances, body_membership)
    return _BoundIndependentRegions(tuple(target_plan.units[index].key for index in order),
        tuple(sorted(membership.items())), tuple((signature, regions[0]) for signature, regions in body_membership), cuts)
