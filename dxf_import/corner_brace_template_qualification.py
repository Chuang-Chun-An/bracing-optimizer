"""Conservative geometry certificates for operation-local block body reuse.

The first complete ledger supplies all windows and pair dispositions. Binding
checks those predicates against current finite carriers; it does not enumerate
new windows, rank bodies, classify plates or grant source authority. Unknown
geometry is a normal template miss. Corrupt certificates remain errors.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction
import math

from . import corner_brace_recognition as core
from .corner_brace_body_selection import (
    _CornerBraceBodyUnit, _CornerBraceBodyUnitPlan, _complete_geometry_ledger,
    _permanently_short_body, _source_raw_indices,
)
from .models import (CornerBraceBodyGeometryEvidence, CornerBraceRailFragmentEvidence,
                     CornerBraceRailTrackEvidence, GeometryTolerances)
from .corner_brace_visible_support import _supports_for_lines


_GEOMETRY_BUDGET_MM = Fraction(1, 2)
_BODY_LENGTH_BUDGET_MM = Fraction(12)
_PAIR_REASONS = frozenset(('existing_track_direction_gate',
                          'existing_width_gate_after_approved_D3',
                          'retained_body_hypothesis'))


@dataclass(frozen=True)
class _TemplatePairGuard:
    bands: tuple[int, int]
    reason: str
    body_signature: str


@dataclass(frozen=True)
class _TemplateBodyGuard:
    signature: str
    bands: tuple[int, int]
    unit_index: int | None
    permanently_short: bool
    canonical_direction: tuple[float, float]


@dataclass(frozen=True)
class _TemplateQualifiedUnit:
    key: str
    prototype_signature: str
    leaves: tuple
    principal_leaves: tuple
    selected_bands: tuple[int, int]
    local_midline: tuple
    width: float


@dataclass(frozen=True)
class _TemplateBodyQualification:
    content_key: tuple
    prototype_root: str
    leaves: tuple
    bands: tuple[tuple, ...]
    orphan_leaves: tuple
    seed_classes: tuple[tuple[int, ...], ...]
    pairs: tuple[_TemplatePairGuard, ...]
    body_guards: tuple[_TemplateBodyGuard, ...]
    units: tuple[_TemplateQualifiedUnit, ...]
    tolerances: GeometryTolerances
    dependencies: tuple


@dataclass(frozen=True)
class _TemplateBodyBinding:
    qualification: _TemplateBodyQualification
    sources: tuple
    bodies: tuple[CornerBraceBodyGeometryEvidence, ...]
    selected_measurements: tuple[CornerBraceBodyGeometryEvidence, ...]
    unit_plan: _CornerBraceBodyUnitPlan
    # (prototype unit key, prototype selected signature, current signature).
    unit_selected_signatures: tuple[tuple[str, str, str], ...]
    source_band_memberships: tuple[tuple[str, int | None], ...]


@dataclass(frozen=True)
class _TemplateRelationshipGuard:
    body_signature: str
    relationships: tuple
    local_stop: bool


def _miss(reason: str):
    # Local import avoids a templates -> qualification -> templates cycle.
    from .corner_brace_block_body_templates import _CornerBraceTemplateMiss
    raise _CornerBraceTemplateMiss(reason)


def _dependencies() -> tuple:
    return (_permanently_short_body, _source_raw_indices, _complete_geometry_ledger,
            core.canonical_direction, core.canonical_normal, core._angle_difference_deg,
            core._dot, core._finite_weighted_offset, core._canonical_world_line,
            core._canonical_project_track, core._selected_body_measurement,
            core._canonical_body_measurement_projection, core._finite_member_from_candidate,
            core._probe_corner_brace_finite_relationships, _stable_bands, _check_pairs,
            _supports_for_lines, _measurement_representatives,
            _measurement_within_budget, _relationship_identity, _leaf, _point,
            _own_sources, _band_members, _validate_certificate, _squared_length,
            _track, _body, _qualify_template_bodies, _bind_template_bodies,
            _validate_bound_template_relationships, core._stable_hash,
            core._ordered_line, core._merged_intervals,
            core.CORNER_BRACE_VISIBLE_LENGTH_TOTAL_END_ALLOWANCE_MM,
            _GEOMETRY_BUDGET_MM, _BODY_LENGTH_BUDGET_MM)


def _leaf(raw) -> tuple:
    return raw.leaf.leaf_handle, raw.leaf.instance_path[1:], raw.entity_type, raw.order[1]


def _point(matrix, point) -> tuple[float, float]:
    result = matrix.transform((*point, 0.0))
    return float(result.x), float(result.y)


def _own_sources(bundle, projection=None):
    """Use the audited projection's direct aliases, without projecting again."""
    physical = tuple(bundle.supports)
    if projection is not None and (tuple(projection.supports) != physical
                                   or tuple(projection.raw) != tuple(bundle.raw)):
        raise AssertionError('Audited template projection belongs to different finite carriers')
    ordered = sorted(enumerate(physical), key=lambda item: item[1].geometry_key)
    sources, memberships, lengths = [], {}, {}
    for ordinal, (index, support) in enumerate(ordered):
        identifier = f'GEOMETRY:{ordinal:08d}'
        if projection is None:
            raw = _source_raw_indices(support, bundle, index)
        else:
            representative = projection.representative_indices[index]
            raw = frozenset(item.raw_index for item in projection.raw_projections
                            if item.representative_index == representative)
        if not raw or any(i < 0 or i >= len(bundle.raw) for i in raw):
            raise AssertionError('Finite template carrier lost its original aliases')
        source = core.CornerBraceSourceSegment(identifier, bundle.source_handles[0], support.line)
        sources.append(source)
        memberships[identifier] = frozenset(_leaf(bundle.raw[i]) for i in raw)
        lengths[identifier] = support.squared_length
    leaves = tuple(_leaf(raw) for raw in bundle.raw)
    if len(set(leaves)) != len(leaves):
        _miss('unique_complete_definition_leaf_required')
    return tuple(sources), memberships, lengths, tuple(sorted(leaves))


def _band_members(sources, memberships, bands, orphan_leaves):
    by_band = [[] for _ in bands]
    orphan = frozenset(orphan_leaves)
    bands = tuple(frozenset(band) for band in bands)
    for source in sources:
        leaves = memberships[source.id]
        matches = tuple(i for i, band in enumerate(bands) if leaves <= band)
        if len(matches) == 1:
            by_band[matches[0]].append(source.id)
        elif not matches and leaves <= orphan:
            continue
        else:
            _miss('finite_carrier_crosses_saved_leaf_bands')
    for band, identifiers in zip(bands, by_band):
        if not identifiers or frozenset().union(*(memberships[i] for i in identifiers)) != band:
            _miss('complete_current_band_leaf_coverage_required')
    return tuple(tuple(ids) for ids in by_band)


def _stable_bands(sources, lengths, by_band, tolerances, expected_classes=None):
    """Prove all seed classes and their complete, separated finite windows.

    Exact dot products of stored binary64 values and actual core dot outputs
    jointly enclose the boundary. Strict margins deliberately miss exact25.
    Support counts and representative IDs may change within a leaf band.
    """
    lines = {source.id: source.line for source in sources}
    eligible = {identifier for identifier, length in lengths.items()
                if length >= Fraction(tolerances.minimum_component_length_mm) ** 2}
    aligned, classes = {}, set()
    angle_limit = tolerances.parallel_angle_tolerance_deg + 1e-9
    for identifier in sorted(eligible):
        members = {other for other, line in lines.items()
                   if core._angle_difference_deg(lines[identifier], line) <= angle_limit}
        labels = tuple(i for i, ids in enumerate(by_band) if set(ids) <= members)
        if set().union(*(set(by_band[i]) for i in labels)) != members:
            _miss('new_or_partial_seed_direction_class')
        classes.add(labels)
        aligned[identifier] = members
        normal = core.canonical_normal(core.canonical_direction(lines[identifier]))
        spans = []
        for index in labels:
            values = tuple(value for key in by_band[index] for point in lines[key] for value in (
                sum(Fraction(point[k]) * Fraction(normal[k]) for k in (0, 1)),
                Fraction(core._dot(point, normal))))
            lo, hi = min(values), max(values)
            if hi - lo >= Fraction(tolerances.collinear_tolerance_mm):
                _miss('saved_band_endpoint_spread_not_strictly_stable')
            spans.append((lo, hi))
        spans.sort()
        if any(right[0] - left[1] <= Fraction(tolerances.collinear_tolerance_mm)
               for left, right in zip(spans, spans[1:])):
            _miss('saved_window_bands_not_strictly_separated')
    classes = tuple(sorted(classes))
    if not classes or (expected_classes is not None and classes != expected_classes):
        _miss('complete_seed_direction_classes_changed')
    representatives = []
    for ids in by_band:
        candidates = tuple(i for i in sorted(eligible) if set(ids) <= aligned[i])
        if not candidates:
            _miss('saved_band_has_no_eligible_direction')
        longest = max(lengths[i] for i in candidates)
        representatives.append(tuple(i for i in candidates if lengths[i] == longest))
    return tuple(representatives), classes


def _check_pairs(guards, sources, by_band, representatives, tolerances):
    """Validate saved negative predicates, without searching for track pairs."""
    lines = {source.id: source.line for source in sources}
    offsets, support_lines = {}, {}

    def line_offset(index, representative_line):
        key = index, representative_line
        if key not in offsets:
            normal = core.canonical_normal(core.canonical_direction(representative_line))
            offsets[key] = core._finite_weighted_offset(tuple(lines[i] for i in by_band[index]), normal)
        return offsets[key]

    def offset(index, representative):
        return line_offset(index, lines[representative])

    def supporting(index, representative):
        key = index, representative
        if key not in support_lines:
            direction = core.canonical_direction(lines[representative])
            normal = core.canonical_normal(direction)
            values = tuple(core._dot(point, direction) for i in by_band[index] for point in lines[i])
            support_lines[key] = core._canonical_world_line(direction, normal,
                offset(index, representative), min(values), max(values))
        return support_lines[key]

    for guard in guards:
        first, second = guard.bands
        if guard.reason == 'existing_track_direction_gate':
            if any(core._angle_difference_deg(supporting(first, a), supporting(second, b))
                   <= tolerances.parallel_angle_tolerance_deg + 1e-9
                   for a in representatives[first] for b in representatives[second]):
                _miss('saved_negative_pair_direction_changed')
        elif guard.reason == 'existing_width_gate_after_approved_D3':
            members = (*by_band[first], *by_band[second])
            # Body representative uses actual finite endpoint geometry, rather
            # than the projection's exact pre-rounding length used by seeds.
            for representative in _measurement_representatives(tuple(lines[i] for i in members)):
                width = abs(line_offset(first, representative) - line_offset(second, representative))
                if (tolerances.minimum_corner_brace_rail_separation_mm < width
                        <= tolerances.maximum_corner_brace_rail_separation_mm):
                    _miss('saved_negative_pair_width_changed')
        elif guard.reason != 'retained_body_hypothesis':
            raise AssertionError('Unknown saved template pair disposition')


def _validate_certificate(qualification):
    bands = tuple(frozenset(band) for band in qualification.bands)
    leaves = frozenset(qualification.leaves)
    if (not bands or any(not band for band in bands)
            or any(first & second for i, first in enumerate(bands) for second in bands[i + 1:])
            or set().union(*bands, set(qualification.orphan_leaves)) != leaves
            or set(qualification.orphan_leaves) & set().union(*bands)):
        raise AssertionError('Corrupt complete template leaf-band partition')
    expected = {(i, j) for i in range(len(bands)) for j in range(i + 1, len(bands))}
    pairs = [tuple(sorted(pair.bands)) for pair in qualification.pairs]
    if len(pairs) != len(set(pairs)) or set(pairs) != expected:
        raise AssertionError('Saved template pair ledger is not complete')
    retained = {pair.body_signature for pair in qualification.pairs
                if pair.reason == 'retained_body_hypothesis'}
    if retained != {guard.signature for guard in qualification.body_guards}:
        raise AssertionError('Saved template Body ledger contradicts its pairs')
    unit_leaves = [set(unit.leaves) for unit in qualification.units]
    if any(not part or not part <= leaves for part in unit_leaves) or any(
            first & second for i, first in enumerate(unit_leaves) for second in unit_leaves[i + 1:]):
        raise AssertionError('Corrupt template unit leaf partition')
    for index, unit in enumerate(qualification.units):
        possible = [guard for guard in qualification.body_guards
                    if guard.unit_index == index and not guard.permanently_short]
        if (len(possible) != 1 or possible[0].signature != unit.prototype_signature
                or possible[0].bands != unit.selected_bands
                or not set(unit.principal_leaves) <= set(unit.leaves)):
            raise AssertionError('Saved unique possible Body contradicts its source unit')


def _squared_length(line) -> Fraction:
    return sum((Fraction(b) - Fraction(a)) ** 2 for a, b in zip(*line))


def _measurement_representatives(lines):
    """Only the existing scalar representative normalization, never Body search."""
    supports = _supports_for_lines(tuple(lines))
    longest = max(support.squared_length for support in supports)
    return tuple(support.line for support in supports if support.squared_length == longest)


def _measurement_within_budget(reused, measured) -> bool:
    """Exact comparisons of the actual binary64 outputs, inclusive at limits."""
    if abs(Fraction(reused.rail_separation_mm) - Fraction(measured.rail_separation_mm)) > _GEOMETRY_BUDGET_MM:
        return False
    first, second = _squared_length(reused.midline), _squared_length(measured.midline)
    if not first or not second:
        return False
    remainder = first + second - _BODY_LENGTH_BUDGET_MM ** 2
    if remainder > 0 and remainder ** 2 > 4 * first * second:
        return False
    vector = tuple(Fraction(b) - Fraction(a) for a, b in zip(*reused.midline))
    normal, origin = (-vector[1], vector[0]), reused.midline[0]
    return all(sum((Fraction(point[k]) - Fraction(origin[k])) * normal[k]
                   for k in (0, 1)) ** 2 <= _GEOMETRY_BUDGET_MM ** 2 * first
               for point in measured.midline)


def _track(index, sources, by_band, representatives, tolerances, *, root_key):
    by_id = {source.id: source for source in sources}
    # All longest ties have already passed the scalar pair guards. The core
    # deterministic tie-break remains source ID, not the prototype's old ID.
    representative = by_id[representatives[index][0]]
    direction = core.canonical_direction(representative.line)
    normal = core.canonical_normal(direction)
    fragments = tuple(CornerBraceRailFragmentEvidence(identifier, by_id[identifier].source_handle,
        by_id[identifier].line, math.fsum(core._dot(p, normal) for p in by_id[identifier].line) / 2,
        tuple(sorted(core._dot(p, direction) for p in by_id[identifier].line)))
        for identifier in by_band[index])
    identity = 'TEMPLATE-TRACK:' + core._stable_hash((root_key, by_band[index]))
    values = tuple(value for fragment in fragments for value in fragment.interval)
    offset = core._finite_weighted_offset(tuple(f.line for f in fragments), normal)
    return CornerBraceRailTrackEvidence(identity, fragments,
        core._canonical_world_line(direction, normal, offset, min(values), max(values)),
        direction, normal, tuple(sorted(f.normal_offset_mm for f in fragments)),
        core._merged_intervals(tuple(f.interval for f in fragments), tolerances.corner_brace_track_seam_mm))


def _body(root, handles, tracks, midline, width):
    direction = core.canonical_direction(midline)
    if direction is None or not math.isfinite(width):
        raise AssertionError('Corrupt saved template body geometry')
    normal = core.canonical_normal(direction)
    tracks = tuple(sorted(tracks, key=lambda track: math.fsum(
        core._dot(point, normal) for point in track.supporting_line) / 2))
    signature = 'TEMPLATE-BODY:' + core._stable_hash((root, tuple(t.id for t in tracks),
        tuple(tuple(float(v).hex() for v in point) for point in midline), float(width).hex()))
    return CornerBraceBodyGeometryEvidence(signature, root, handles,
        tuple(f for track in tracks for f in track.fragments), tracks,
        tuple(t.id for t in tracks), tuple(t.id for t in tracks), direction, normal,
        midline, width, tuple(t.merged_intervals for t in tracks))


def _qualify_template_bodies(source, geometry, bundle, pure_plan, tolerances,
                             *, projection=None) -> _TemplateBodyQualification:
    """Certify the complete first geometry, independently of local admission."""
    if (type(geometry) is not core._CanonicalGeometry or geometry.root_key != bundle.root_key
            or source.root != bundle.root_key or geometry.source_handles != bundle.source_handles):
        raise AssertionError('Template qualification requires its own complete root ledger')
    _complete_geometry_ledger(geometry)
    if not pure_plan.proved or pure_plan.root_key != bundle.root_key:
        _miss('complete_pure_geometry_unit_plan_required')
    sources, membership, lengths, leaves = _own_sources(bundle, projection)
    if sources != geometry.sources:
        raise AssertionError('Template ledger does not match its actual finite supports')
    band_ids = tuple(frozenset(f.id for f in track.fragments) for track in geometry.tracks)
    if (not band_ids or len(set(band_ids)) != len(band_ids)
            or any(first & second for i, first in enumerate(band_ids) for second in band_ids[i + 1:])):
        _miss('complete_disjoint_window_bands_required')
    bands = tuple(tuple(sorted(frozenset().union(*(membership[i] for i in ids)))) for ids in band_ids)
    if any(set(first) & set(second) for i, first in enumerate(bands) for second in bands[i + 1:]):
        _miss('raw_definition_alias_crosses_window_bands')
    orphans = tuple(sorted(set(leaves) - set().union(*(set(band) for band in bands))))
    by_band = _band_members(sources, membership, bands, orphans)
    representatives, classes = _stable_bands(sources, lengths, by_band, tolerances)
    track_band = {track.id: index for index, track in enumerate(geometry.tracks)}
    physical = {core._canonical_track_lines(track): index for index, track in enumerate(geometry.tracks)}
    pairs = []
    for pair in geometry.pairs:
        if pair.reason not in _PAIR_REASONS:
            _miss('overlapping_or_unknown_complete_pair_disposition')
        sides = tuple(physical[tuple(side)] for side in pair.physical_support[1])
        pairs.append(_TemplatePairGuard(sides, pair.reason, pair.body_signature))
    _check_pairs(pairs, sources, by_band, representatives, tolerances)
    unit_for_signature = {signature: index for index, unit in enumerate(pure_plan.units)
                          for signature in unit.body_signatures}
    if set(unit_for_signature) | set(pure_plan.cross_unit_signatures) != {b.signature for b in geometry.bodies}:
        _miss('pure_unit_plan_does_not_cover_complete_body_ledger')
    guards, possible = [], [[] for _ in pure_plan.units]
    for body in geometry.bodies:
        unit_index = unit_for_signature.get(body.signature)
        short = _permanently_short_body(body, tolerances)
        labels = tuple(track_band[track.id] for track in body.rail_tracks)
        guards.append(_TemplateBodyGuard(body.signature, labels, unit_index, short, body.canonical_direction))
        if unit_index is not None and not short:
            possible[unit_index].append(body)
    if any(len(bodies) != 1 for bodies in possible):
        _miss('one_intrinsically_possible_body_per_complete_unit_required')
    inverse = source.insert.matrix44().copy()
    inverse.inverse()
    units = []
    for unit, (body,) in zip(pure_plan.units, possible):
        principals = frozenset().union(*(membership[i] for i in unit.principal_support_ids))
        units.append(_TemplateQualifiedUnit(unit.key, body.signature,
            tuple(sorted(_leaf(bundle.raw[i]) for i in unit.raw_indices)), tuple(sorted(principals)),
            tuple(track_band[t.id] for t in body.rail_tracks),
            tuple(_point(inverse, point) for point in body.midline), body.rail_separation_mm))
    return _TemplateBodyQualification(source.lookup_key, source.root, leaves, bands, orphans,
        classes, tuple(pairs), tuple(guards), tuple(units), tolerances, _dependencies())


def _bind_template_bodies(qualification, source, bundle, tolerances,
                          *, projection=None) -> _TemplateBodyBinding:
    """Rebind known bands; the live source/scope/audit grant stays with caller."""
    if type(qualification) is not _TemplateBodyQualification:
        raise TypeError('Expected the actual private body qualification certificate')
    if qualification.dependencies != _dependencies():
        raise AssertionError('Template qualification dependencies changed')
    _validate_certificate(qualification)
    if qualification.content_key != source.lookup_key or qualification.tolerances != tolerances:
        _miss('current_definition_and_geometry_policy_required')
    if source.root != bundle.root_key:
        raise AssertionError('Template binding has a foreign source root')
    if (not qualification.units or any(not math.isfinite(unit.width)
            or not tolerances.minimum_corner_brace_rail_separation_mm < unit.width
                <= tolerances.maximum_corner_brace_rail_separation_mm
            or any(not math.isfinite(v) for point in unit.local_midline for v in point)
            for unit in qualification.units)):
        raise AssertionError('Corrupt saved template unit geometry')
    sources, membership, lengths, leaves = _own_sources(bundle, projection)
    if leaves != qualification.leaves:
        _miss('complete_definition_leaf_set_changed')
    by_band = _band_members(sources, membership, qualification.bands, qualification.orphan_leaves)
    representatives, _classes = _stable_bands(sources, lengths, by_band, tolerances, qualification.seed_classes)
    _check_pairs(qualification.pairs, sources, by_band, representatives, tolerances)
    tracks = {}

    def selected(index):
        if index not in tracks:
            tracks[index] = _track(index, sources, by_band, representatives, tolerances,
                root_key=bundle.root_key)
        return tracks[index]

    # Recheck every excluded Body on actual finite pieces, including the core's
    # current projection arithmetic. A short-side counterexample is a miss.
    for guard in qualification.body_guards:
        if guard.permanently_short:
            sides = tuple(selected(i) for i in guard.bands)
            measurement_reps = _measurement_representatives(tuple(f.line for t in sides for f in t.fragments))
            for representative in measurement_reps:
                view = _body(bundle.root_key, bundle.source_handles, sides,
                    representative, math.nextafter(250.0, math.inf))
                if not _permanently_short_body(view, tolerances):
                    _miss('previously_short_body_no_longer_provably_short')
    bodies, measurements, units, signature_map = [], [], [], []
    raw_by_leaf = {_leaf(raw): index for index, raw in enumerate(bundle.raw)}
    for unit in qualification.units:
        sides = tuple(selected(index) for index in unit.selected_bands)
        midline = core._ordered_line(*tuple(_point(source.insert.matrix44(), point) for point in unit.local_midline))
        body = _body(bundle.root_key, bundle.source_handles, sides, midline, unit.width)
        measured = core._selected_body_measurement(*sides, tolerances)
        actual = replace(body, midline=measured.midline, canonical_direction=measured.direction,
            canonical_normal=measured.normal, rail_separation_mm=measured.width,
            rail_tracks=measured.tracks, fragments=tuple(f for t in measured.tracks for f in t.fragments),
            merged_source_intervals=tuple(t.merged_intervals for t in measured.tracks))
        if (not tolerances.minimum_corner_brace_rail_separation_mm < actual.rail_separation_mm
                <= tolerances.maximum_corner_brace_rail_separation_mm
                or not _measurement_within_budget(body, actual)):
            _miss('selected_body_total_geometry_budget_exceeded')
        raw = frozenset(unit.leaves)
        source_ids = tuple(s.id for s in sources if membership[s.id] <= raw)
        if any(membership[s.id] & raw and not membership[s.id] <= raw for s in sources):
            _miss('current_finite_source_crosses_unit_boundary')
        principal = frozenset(unit.principal_leaves)
        principal_ids = tuple(s.id for s in sources if membership[s.id] <= principal)
        key = 'BODY-UNIT:' + core._stable_hash((bundle.root_key, tuple(s.line for s in sources if s.id in source_ids)))
        units.append(_CornerBraceBodyUnit(key, source_ids, (body.signature,),
            tuple(sorted(raw_by_leaf[leaf] for leaf in unit.leaves)), principal_ids, 'bound-complete-template'))
        bodies.append(body)
        measurements.append(actual)
        signature_map.append((unit.key, unit.prototype_signature, body.signature))
    assigned = {identifier for unit in units for identifier in unit.source_ids}
    plan = _CornerBraceBodyUnitPlan(bundle.root_key, tuple(units),
        tuple(s.id for s in sources if s.id not in assigned))
    labels = {identifier: index for index, ids in enumerate(by_band) for identifier in ids}
    return _TemplateBodyBinding(qualification, sources, tuple(bodies), tuple(measurements), plan,
        tuple(signature_map), tuple((s.id, labels.get(s.id)) for s in sources))


def _relationship_identity(relationship) -> tuple:
    position = relationship.waler_contact_position
    if position is None:
        raise AssertionError('Finite relationship lost its current Waler position')
    return (position.scope_key, tuple((c.scope_key,
        c.subject.identity if c.subject is not None else '', c.source_handles,
        core._ordered_line(*c.line)) for c in position.contributors),
        relationship.strut_source_handles)


def _validate_bound_template_relationships(binding, roles, tolerances) -> tuple[_TemplateRelationshipGuard, ...]:
    """Compare the known body with its selected-only measurement, never retry.

    Zero/multiple relationships of the reused geometry are local engineering
    stop facts. They do not invalidate reliable geometry or trigger full search.
    """
    if type(binding) is not _TemplateBodyBinding:
        raise TypeError('Expected the actual private body binding')
    if binding.qualification.dependencies != _dependencies():
        raise AssertionError('Template relationship dependencies changed')
    if tolerances != binding.qualification.tolerances or len(binding.bodies) != len(binding.selected_measurements):
        raise AssertionError('Bound template geometry policy or collection changed')
    walers = tuple(core._finite_member_from_candidate('waler', member) for member in roles.get('waler', ()))
    struts = tuple(core._finite_member_from_candidate('strut', member) for member in roles.get('strut', ()))
    rows = []
    for body, actual in zip(binding.bodies, binding.selected_measurements):
        reused = core._probe_corner_brace_finite_relationships(
            core._canonical_body_measurement_projection(body, tolerances), walers, struts, tolerances)
        if len(reused) != 1:
            rows.append(_TemplateRelationshipGuard(body.signature, reused, True))
            continue
        measured = core._probe_corner_brace_finite_relationships(
            core._canonical_body_measurement_projection(actual, tolerances), walers, struts, tolerances)
        if len(measured) != 1 or _relationship_identity(reused[0]) != _relationship_identity(measured[0]):
            _miss('current_finite_relationship_identity_not_stable')
        first, second = reused[0], measured[0]
        if (abs(Fraction(first.expected_span_mm) - Fraction(second.expected_span_mm)) > _GEOMETRY_BUDGET_MM
                or any(sum((Fraction(a) - Fraction(b)) ** 2 for a, b in zip(p, q)) > _GEOMETRY_BUDGET_MM ** 2
                       for p, q in zip(first.finite_intersections, second.finite_intersections))):
            _miss('current_finite_relationship_total_geometry_budget_exceeded')
        rows.append(_TemplateRelationshipGuard(body.signature, reused, False))
    return tuple(rows)
