"""Pure CornerBrace RailTrack, body, and relationship evidence.

The body layer is deliberately independent of Waler/Strut relationships.
Relationship-dependent coverage, gaps, extensions, and classification are
computed only by :func:`assess_corner_brace_relationship`.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction
import hashlib
import json
import math
from typing import Mapping, Sequence

from .corner_brace_projection_reuse import (
    _support_geometry_key, _support_line, _support_squared_length,
)
from .geometry import (
    Point,
    _angle_difference_deg,
    _closest_points_between_segments,
    _distance,
    _dot,
    _length,
    _line_segment_intersection_point,
    _ordered_line,
    _project_onto_segment,
    _same_point,
    _segment_distance,
    _unit,
    _vector,
)
from .models import (
    CornerBraceBodyGeometryEvidence,
    CornerBraceBodyRelationshipAssessment,
    CornerBraceGapEvidence,
    CornerBraceGapOccluderAssignment,
    CornerBraceRailFragmentEvidence,
    CornerBraceRailTrackEvidence,
    GeometryTolerances,
)
from .waler_identity import WalerSubjectKey


# Recognition policy, independent from the per-end connection extension limit.
# The value represents two assumed 300 mm end regions in the admission formula.
CORNER_BRACE_VISIBLE_LENGTH_TOTAL_END_ALLOWANCE_MM = 600.0


@dataclass(frozen=True)
class CornerBraceSourceSegment:
    """One exact source segment before it enters a RailTrack hypothesis."""

    id: str
    source_handle: str
    line: tuple[Point, Point]


@dataclass(frozen=True)
class _CornerBraceValidRailWindow:
    """One member set proved valid in its final finite direction frame."""

    members: tuple[CornerBraceSourceSegment, ...]
    representative: CornerBraceSourceSegment
    direction: Point
    normal: Point
    endpoint_offsets: tuple[float, ...]


@dataclass(frozen=True)
class _CornerBraceFiniteMember:
    """One current finite engineering member used by the cheap relationship probe."""

    source_handles: tuple[str, ...]
    line: tuple[Point, Point]
    subject: WalerSubjectKey | None = None
    scope_key: tuple[object, ...] | None = None


@dataclass(frozen=True)
class _CornerBraceWalerContactContributor:
    """One current Waler line contributing to a finite contact position."""

    source_handles: tuple[str, ...]
    subject: WalerSubjectKey | None
    line: tuple[Point, Point]
    scope_key: tuple[object, ...]


@dataclass(frozen=True)
class _CornerBraceWalerContactPosition:
    """One finite Waler position, possibly proven by overlapping lines."""

    point: Point
    station_mm: float
    scope_key: tuple[object, ...]
    contributors: tuple[_CornerBraceWalerContactContributor, ...]


@dataclass(frozen=True)
class _CornerBraceFiniteRelationship:
    """One source-identity relationship measured before Terminal or Ownership."""

    waler_source_handles: tuple[str, ...]
    strut_source_handles: tuple[str, ...]
    finite_intersections: tuple[Point, Point]
    expected_span_mm: float
    expected_slenderness_ratio: float
    per_end_extensions_mm: tuple[float, float]
    waler_contact_position: _CornerBraceWalerContactPosition | None = None
    waler_subject: WalerSubjectKey | None = None


@dataclass(frozen=True)
class _CornerBraceBodyAdmissionEvidence:
    """Call-local admission truth; it is intentionally absent from persistence models."""

    body_signature: str
    group_key: str
    selected_support_ids: tuple[str, str]
    source_handles: tuple[str, ...]
    relationships: tuple[_CornerBraceFiniteRelationship, ...]
    finite_intersections: tuple[Point, Point] | None
    expected_span_mm: float | None
    expected_slenderness_ratio: float | None
    per_end_extensions_mm: tuple[float, float] | None
    visible_intervals: tuple[
        tuple[tuple[float, float], ...],
        tuple[tuple[float, float], ...],
    ] | None
    visible_lengths_mm: tuple[float, float] | None
    visible_threshold_mm: float | None
    admitted: bool
    rejection_reasons: tuple[str, ...]


def canonical_direction(line: tuple[Point, Point]) -> Point | None:
    """Return a deterministic unoriented unit vector for a finite line."""

    direction = _unit(*line)
    if direction is None:
        return None
    x, y = direction
    if x < -1e-12 or (abs(x) <= 1e-12 and y < 0.0):
        x, y = -x, -y
    return (0.0 if abs(x) <= 1e-12 else x, 0.0 if abs(y) <= 1e-12 else y)


def canonical_normal(direction: Point) -> Point:
    """Return the sole normal implied by a canonical direction."""

    return (-direction[1], direction[0])


def _merged_intervals(
    intervals: Sequence[tuple[float, float]],
    seam_mm: float,
) -> tuple[tuple[float, float], ...]:
    ordered = sorted((min(a, b), max(a, b)) for a, b in intervals)
    merged: list[list[float]] = []
    for start, end in ordered:
        if not merged or start - merged[-1][1] > seam_mm:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)
    return tuple((item[0], item[1]) for item in merged)


def _actual_union(
    intervals: Sequence[tuple[float, float]],
) -> tuple[tuple[float, float], ...]:
    return _merged_intervals(intervals, 0.0)


def _stable_hash(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest().upper()


def _q(value: float) -> float:
    return round(float(value), 6)


def _corner_brace_finite_window_member_sets(
    aligned: Sequence[CornerBraceSourceSegment],
    normal: Point,
    tolerance_mm: float,
) -> tuple[tuple[CornerBraceSourceSegment, ...], ...]:
    """Enumerate finite-endpoint corridor memberships without a power set.

    A source can belong to a corridor only when both of its world endpoints
    fit.  Membership changes only when the corridor's lower boundary crosses
    a source's lower endpoint or its upper endpoint minus the tolerance, so at
    most ``2 * len(aligned)`` event positions need evaluation.
    """

    envelopes = tuple(
        (
            min(_dot(point, normal) for point in source.line),
            max(_dot(point, normal) for point in source.line),
            source,
        )
        for source in aligned
    )
    event_positions = tuple(
        sorted(
            {
                position
                for low, high, _source in envelopes
                for position in (low, high - tolerance_mm)
            }
        )
    )
    member_sets: dict[tuple[str, ...], tuple[CornerBraceSourceSegment, ...]] = {}
    for position in event_positions:
        members = tuple(
            sorted(
                (
                    source
                    for low, high, source in envelopes
                    if low >= position and high - position <= tolerance_mm
                ),
                key=lambda source: source.id,
            )
        )
        if members:
            member_sets[tuple(source.id for source in members)] = members
    return tuple(member_sets[key] for key in sorted(member_sets))


def _corner_brace_valid_rail_window(
    members: tuple[CornerBraceSourceSegment, ...],
    eligible: Sequence[CornerBraceSourceSegment],
    tolerances: GeometryTolerances,
    exact_lengths: Mapping[str, Fraction] | None,
) -> _CornerBraceValidRailWindow | None:
    """Prove one member set in its deterministic representative frame."""

    direction_sources = tuple(
        source
        for source in eligible
        if all(
            _angle_difference_deg(source.line, member.line)
            <= tolerances.parallel_angle_tolerance_deg + 1e-9
            for member in members
        )
    )
    if not direction_sources:
        return None
    representative = min(
        direction_sources,
        key=lambda source: (-_length(*source.line), source.id)
        if exact_lengths is None
        else (-exact_lengths[source.id], source.id),
    )
    direction = canonical_direction(representative.line)
    if direction is None:
        return None
    normal = canonical_normal(direction)
    endpoint_offsets = tuple(
        _dot(point, normal)
        for source in members
        for point in source.line
    )
    if (
        not endpoint_offsets
        or max(endpoint_offsets) - min(endpoint_offsets)
        > tolerances.collinear_tolerance_mm
    ):
        return None
    return _CornerBraceValidRailWindow(
        members=members,
        representative=representative,
        direction=direction,
        normal=normal,
        endpoint_offsets=endpoint_offsets,
    )


def build_corner_brace_rail_tracks(
    sources: Sequence[CornerBraceSourceSegment],
    tolerances: GeometryTolerances,
    *,
    _exact_lengths: Mapping[str, Fraction] | None = None,
) -> tuple[CornerBraceRailTrackEvidence, ...]:
    """Enumerate maximal, order-independent normal-offset hypotheses."""

    finite = tuple(
        source for source in sources if _length(*source.line) > 1e-9
    )
    eligible = tuple(
        source
        for source in finite
        if (_length(*source.line) >= tolerances.minimum_component_length_mm
            if _exact_lengths is None else
            _exact_lengths[source.id] >= Fraction(tolerances.minimum_component_length_mm)**2)
    )
    recovered_member_sets: dict[
        tuple[str, ...], tuple[CornerBraceSourceSegment, ...]
    ] = {}
    valid_windows: dict[
        tuple[Point, tuple[str, ...]], _CornerBraceValidRailWindow
    ] = {}
    established_window_keys: set[tuple[Point, tuple[str, ...]]] = set()
    for seed in eligible:
        direction = canonical_direction(seed.line)
        if direction is None:
            continue
        normal = canonical_normal(direction)
        aligned = tuple(
            source
            for source in finite
            if _angle_difference_deg(seed.line, source.line)
            <= tolerances.parallel_angle_tolerance_deg + 1e-9
        )
        projected = sorted(
            (
                _dot(source.line[0], normal),
                source.id,
                source,
            )
            for source in aligned
        )
        first_endpoint_windows = tuple(
            tuple(
                item[2]
                for item in projected[left:]
                if item[0] - projected[left][0]
                <= tolerances.collinear_tolerance_mm
            )
            for left in range(len(projected))
        )
        first_endpoint_maximal = tuple(
            members
            for members in first_endpoint_windows
            if members
            and not any(
                {item.id for item in members} < {item.id for item in other}
                for other in first_endpoint_windows
            )
        )
        for members in first_endpoint_maximal:
            ordered_members = tuple(sorted(members, key=lambda source: source.id))
            member_ids = tuple(source.id for source in ordered_members)
            established = _corner_brace_valid_rail_window(
                ordered_members,
                eligible,
                tolerances,
                _exact_lengths,
            )
            if established is not None:
                key = (established.direction, member_ids)
                valid_windows[key] = established
                established_window_keys.add(key)
                continue
            for recovered in _corner_brace_finite_window_member_sets(
                ordered_members,
                normal,
                tolerances.collinear_tolerance_mm,
            ):
                recovered_member_sets[
                    tuple(source.id for source in recovered)
                ] = recovered

    for member_ids, members in recovered_member_sets.items():
        recovered = _corner_brace_valid_rail_window(
            members,
            eligible,
            tolerances,
            _exact_lengths,
        )
        if recovered is not None:
            valid_windows[(recovered.direction, member_ids)] = recovered

    maximal_windows = tuple(
        window
        for key, window in valid_windows.items()
        if key in established_window_keys
        or not any(
            key[0] == other_key[0]
            and set(key[1]) < set(other_key[1])
            for other_key in valid_windows
        )
    )
    tracks: dict[str, CornerBraceRailTrackEvidence] = {}
    for window in maximal_windows:
        members = window.members
        track_direction = window.direction
        track_normal = window.normal
        offsets = window.endpoint_offsets
        mean_offset = sum(offsets) / len(offsets)
        fragments = tuple(
            sorted(
                (
                    CornerBraceRailFragmentEvidence(
                        id=source.id,
                        source_handle=source.source_handle,
                        line=_ordered_line(*source.line),
                        normal_offset_mm=(
                            _dot(source.line[0], track_normal)
                            + _dot(source.line[1], track_normal)
                        )
                        / 2.0,
                        interval=tuple(
                            sorted(
                                (
                                    _dot(source.line[0], track_direction),
                                    _dot(source.line[1], track_direction),
                                )
                            )
                        ),
                    )
                    for source in members
                ),
                key=lambda item: item.id,
            )
        )
        intervals = tuple(fragment.interval for fragment in fragments)
        merged = _merged_intervals(intervals, tolerances.corner_brace_track_seam_mm)
        start = min(value[0] for value in intervals)
        end = max(value[1] for value in intervals)
        supporting_line = _ordered_line(
            (
                track_direction[0] * start
                + track_normal[0] * mean_offset,
                track_direction[1] * start
                + track_normal[1] * mean_offset,
            ),
            (
                track_direction[0] * end
                + track_normal[0] * mean_offset,
                track_direction[1] * end
                + track_normal[1] * mean_offset,
            ),
        )
        identity = _stable_hash(
            {
                "fragments": [fragment.id for fragment in fragments],
                "direction": [_q(value) for value in track_direction],
            }
        )
        tracks[identity] = CornerBraceRailTrackEvidence(
            id=identity,
            fragments=fragments,
            supporting_line=supporting_line,
            canonical_direction=track_direction,
            canonical_normal=track_normal,
            normal_offsets_mm=tuple(
                sorted(fragment.normal_offset_mm for fragment in fragments)
            ),
            merged_intervals=merged,
        )
    return tuple(sorted(tracks.values(), key=lambda item: item.id))


def _terminal_plates(
    first: CornerBraceRailTrackEvidence,
    second: CornerBraceRailTrackEvidence,
    sources: Sequence[CornerBraceSourceSegment],
    tolerances: GeometryTolerances,
) -> tuple[tuple[Point, Point], ...]:
    selected = {
        fragment.id for track in (first, second) for fragment in track.fragments
    }
    matches: list[tuple[Point, Point]] = []
    for source in sources:
        if source.id in selected:
            continue
        if _angle_difference_deg(source.line, first.supporting_line) <= 45.0:
            continue
        endpoints = (first.supporting_line[0], first.supporting_line[1])
        other_endpoints = (second.supporting_line[0], second.supporting_line[1])
        if any(
            max(
                min(_distance(source.line[0], a), _distance(source.line[1], a)),
                min(_distance(source.line[0], b), _distance(source.line[1], b)),
            )
            <= tolerances.endpoint_tolerance_mm
            for a, b in zip(endpoints, other_endpoints)
        ):
            matches.append(_ordered_line(*source.line))
    return tuple(sorted(set(matches)))


def build_corner_brace_body_hypotheses(
    group_key: str,
    source_handles: Sequence[str],
    sources: Sequence[CornerBraceSourceSegment],
    tolerances: GeometryTolerances,
) -> tuple[CornerBraceBodyGeometryEvidence, ...]:
    """Build geometry-only two-track body hypotheses without relationship facts."""

    tracks = build_corner_brace_rail_tracks(sources, tolerances)
    bodies: dict[str, CornerBraceBodyGeometryEvidence] = {}
    for first_index, first in enumerate(tracks):
        for second in tracks[first_index + 1 :]:
            if {item.id for item in first.fragments} & {item.id for item in second.fragments}:
                continue
            if (
                _angle_difference_deg(first.supporting_line, second.supporting_line)
                > tolerances.parallel_angle_tolerance_deg + 1e-9
            ):
                continue
            first_offset = sum(first.normal_offsets_mm) / len(first.normal_offsets_mm)
            second_offset = sum(second.normal_offsets_mm) / len(second.normal_offsets_mm)
            separation = abs(second_offset - first_offset)
            if not (
                tolerances.minimum_corner_brace_rail_separation_mm < separation
                <= tolerances.maximum_corner_brace_rail_separation_mm
            ):
                continue
            direction = first.canonical_direction
            normal = first.canonical_normal
            intervals = (*first.merged_intervals, *second.merged_intervals)
            start = min(value[0] for value in intervals)
            end = max(value[1] for value in intervals)
            mid_offset = (first_offset + second_offset) / 2.0
            midline = _ordered_line(
                (
                    direction[0] * start + normal[0] * mid_offset,
                    direction[1] * start + normal[1] * mid_offset,
                ),
                (
                    direction[0] * end + normal[0] * mid_offset,
                    direction[1] * end + normal[1] * mid_offset,
                ),
            )
            ordered_tracks = tuple(
                sorted((first, second), key=lambda item: sum(item.normal_offsets_mm) / len(item.normal_offsets_mm))
            )
            signature = _stable_hash(
                {
                    "group": group_key,
                    "tracks": [item.id for item in ordered_tracks],
                    "separation": _q(separation),
                }
            )
            fragments = tuple(
                sorted(
                    (
                        fragment
                        for track in ordered_tracks
                        for fragment in track.fragments
                    ),
                    key=lambda item: item.id,
                )
            )
            bodies[signature] = CornerBraceBodyGeometryEvidence(
                signature=signature,
                group_key=group_key,
                source_handles=tuple(sorted(set(source_handles))),
                fragments=fragments,
                rail_tracks=(ordered_tracks[0], ordered_tracks[1]),
                selected_track_ids=(ordered_tracks[0].id, ordered_tracks[1].id),
                supporting_line_ids=(ordered_tracks[0].id, ordered_tracks[1].id),
                canonical_direction=direction,
                canonical_normal=normal,
                midline=midline,
                rail_separation_mm=separation,
                merged_source_intervals=(
                    ordered_tracks[0].merged_intervals,
                    ordered_tracks[1].merged_intervals,
                ),
                terminal_plate_evidence=_terminal_plates(
                    ordered_tracks[0], ordered_tracks[1], sources, tolerances
                ),
            )
    return tuple(sorted(bodies.values(), key=lambda item: item.signature))


def select_corner_brace_body_outcome(
    bodies: Sequence[CornerBraceBodyGeometryEvidence],
) -> tuple[tuple[CornerBraceBodyGeometryEvidence, ...], bool]:
    """Select a unique maximum-evidence non-overlapping body set."""

    ordered = tuple(sorted(bodies, key=lambda item: item.signature))
    fragment_sets = tuple(
        frozenset(fragment.id for fragment in body.fragments)
        for body in ordered
    )
    scores = tuple(
        sum(
            end - start
            for track in body.rail_tracks
            for start, end in _actual_union(
                tuple(fragment.interval for fragment in track.fragments)
            )
        )
        for body in ordered
    )

    # Independent conflict components are solved separately.  This preserves
    # exhaustive, order-independent selection without the former 2**N cost
    # across unrelated physical bodies in a compound INSERT.
    unseen = set(range(len(ordered)))
    components: list[tuple[int, ...]] = []
    while unseen:
        stack = [unseen.pop()]
        component: set[int] = set()
        while stack:
            index = stack.pop()
            component.add(index)
            neighbours = {
                other
                for other in tuple(unseen)
                if fragment_sets[index] & fragment_sets[other]
            }
            unseen.difference_update(neighbours)
            stack.extend(neighbours)
        components.append(tuple(sorted(component)))

    selected_indices: list[int] = []
    for component in components:
        best_count = -1
        best_score = -1.0
        best_sets: list[tuple[int, ...]] = []
        local = tuple(
            sorted(component, key=lambda index: (-scores[index], ordered[index].signature))
        )

        def search(
            position: int,
            chosen: tuple[int, ...],
            occupied: frozenset[str],
            chosen_score: float,
        ) -> None:
            nonlocal best_count, best_score, best_sets
            if len(chosen) + len(local) - position < best_count:
                return
            if position == len(local):
                normalized = tuple(sorted(chosen))
                if len(chosen) > best_count or (
                    len(chosen) == best_count
                    and chosen_score > best_score + 1e-6
                ):
                    best_count = len(chosen)
                    best_score = chosen_score
                    best_sets = [normalized]
                elif (
                    len(chosen) == best_count
                    and abs(chosen_score - best_score) <= 1e-6
                    and normalized not in best_sets
                    and len(best_sets) < 2
                ):
                    best_sets.append(normalized)
                return
            index = local[position]
            if not fragment_sets[index] & occupied:
                search(
                    position + 1,
                    (*chosen, index),
                    occupied | fragment_sets[index],
                    chosen_score + scores[index],
                )
            search(position + 1, chosen, occupied, chosen_score)

        search(0, (), frozenset(), 0.0)
        if len(best_sets) != 1 or not best_sets[0]:
            return (), bool(ordered)
        selected_indices.extend(best_sets[0])
    return tuple(ordered[index] for index in sorted(selected_indices)), False


def _clipped_union(
    intervals: Sequence[tuple[float, float]],
    start: float,
    end: float,
) -> tuple[tuple[float, float], ...]:
    clipped = (
        (max(start, a), min(end, b))
        for a, b in _actual_union(intervals)
    )
    return tuple((a, b) for a, b in clipped if b > a)


def _normalized_member_handles(handles: Sequence[str]) -> tuple[str, ...]:
    return tuple(sorted({str(handle) for handle in handles if str(handle)}))


def _finite_member_scope(role: str, member: object) -> tuple[object, ...]:
    """Project only existing current-member scope facts for this operation."""

    return (
        role,
        str(getattr(member, "waler_usage_scope", "") or getattr(member, "layer", "")),
        str(getattr(member, "waler_engineering_line_authority", "automatic")),
        tuple(sorted(str(value) for value in getattr(member, "elevation_sources", ()) if value)),
    )


def _finite_member_from_candidate(role: str, member: object) -> _CornerBraceFiniteMember:
    """Build the shared finite-member input used by admission and revalidation."""

    line = (getattr(member, "start"), getattr(member, "end"))
    return _CornerBraceFiniteMember(
        _normalized_member_handles(getattr(member, "handles", ())),
        line,
        getattr(member, "split_subject", None) if role == "waler" else None,
        _finite_member_scope(role, member),
    )


def _contact_contributor_key(
    contributor: _CornerBraceWalerContactContributor,
) -> tuple[object, ...]:
    return (
        contributor.scope_key,
        contributor.subject.identity if contributor.subject is not None else "",
        contributor.source_handles,
        _ordered_line(*contributor.line),
    )


def _contact_lines_share_position(
    first: _CornerBraceWalerContactContributor,
    second: _CornerBraceWalerContactContributor,
    first_point: Point,
    second_point: Point,
    tolerances: GeometryTolerances,
) -> bool:
    """Require one scope and pairwise finite collinear overlap."""

    if first.scope_key != second.scope_key:
        return False
    if _distance(first_point, second_point) > tolerances.endpoint_tolerance_mm:
        return False
    if (
        _angle_difference_deg(first.line, second.line)
        > tolerances.parallel_angle_tolerance_deg + 1e-9
    ):
        return False
    direction = canonical_direction(first.line)
    if direction is None:
        return False
    normal = canonical_normal(direction)
    offsets = tuple(
        _dot(point, normal)
        for line in (first.line, second.line)
        for point in line
    )
    if max(offsets) - min(offsets) > tolerances.collinear_tolerance_mm:
        return False
    first_interval = sorted(_dot(point, direction) for point in first.line)
    second_interval = sorted(_dot(point, direction) for point in second.line)
    return min(first_interval[1], second_interval[1]) > max(
        first_interval[0], second_interval[0]
    )


def _group_waler_contact_positions(
    body: CornerBraceBodyGeometryEvidence,
    contacts: Sequence[tuple[_CornerBraceFiniteMember, Point]],
    tolerances: GeometryTolerances,
) -> tuple[_CornerBraceWalerContactPosition, ...]:
    """Group pairwise-compatible contributors without transitive chain merge."""

    rows = tuple(sorted(
            ((
                _CornerBraceWalerContactContributor(
                    _normalized_member_handles(member.source_handles),
                    member.subject,
                    _ordered_line(*member.line),
                    member.scope_key,
                ),
                point,
            ) for member, point in contacts if member.scope_key is not None),
            key=lambda row: (_contact_contributor_key(row[0]), row[1]),
        ))
    missing_scope = tuple(
        (
            _CornerBraceWalerContactContributor(
                _normalized_member_handles(member.source_handles),
                member.subject,
                _ordered_line(*member.line),
                ("missing_scope", _contact_contributor_key(
                    _CornerBraceWalerContactContributor(
                        _normalized_member_handles(member.source_handles),
                        member.subject,
                        _ordered_line(*member.line),
                        (),
                    ),
                )),
            ),
            point,
        )
        for member, point in contacts
        if member.scope_key is None
    )
    groups: list[list[tuple[_CornerBraceWalerContactContributor, Point]]] = []
    for row in (*rows, *sorted(missing_scope, key=lambda item: (_contact_contributor_key(item[0]), item[1]))):
        contributor, point = row
        target = next(
            (
                group
                for group in groups
                if all(
                    _contact_lines_share_position(
                        contributor, other, point, other_point, tolerances,
                    )
                    for other, other_point in group
                )
            ),
            None,
        )
        if target is None:
            groups.append([row])
        else:
            target.append(row)
    positions = []
    for group in groups:
        contributors = tuple(item[0] for item in group)
        point = min((item[1] for item in group))
        positions.append(
            _CornerBraceWalerContactPosition(
                point=point,
                station_mm=_dot(point, body.canonical_direction),
                scope_key=contributors[0].scope_key,
                contributors=contributors,
            )
        )
    return tuple(
        sorted(
            positions,
            key=lambda position: (
                position.station_mm,
                position.point,
                tuple(_contact_contributor_key(item) for item in position.contributors),
            ),
        )
    )


def _same_waler_contact_position(
    first: _CornerBraceWalerContactPosition | None,
    second: _CornerBraceWalerContactPosition | None,
    tolerances: GeometryTolerances,
) -> bool:
    """Compare the saved position and scope without requiring one contributor."""

    return bool(
        first is not None
        and second is not None
        and first.scope_key == second.scope_key
        and _distance(first.point, second.point) <= tolerances.endpoint_tolerance_mm
        and abs(first.station_mm - second.station_mm) <= tolerances.endpoint_tolerance_mm
    )


def _relationship_extensions(
    body: CornerBraceBodyGeometryEvidence,
    waler_intersection: Point,
    strut_intersection: Point,
) -> tuple[float, float]:
    """Measure endpoint extensions in the body's current finite-support frame."""

    direction = body.canonical_direction
    waler_station = _dot(waler_intersection, direction)
    strut_station = _dot(strut_intersection, direction)
    start, end = sorted((waler_station, strut_station))
    source_stations = tuple(
        _dot(point, direction)
        for track in body.rail_tracks
        for fragment in track.fragments
        for point in fragment.line
    )
    observed_start = min(source_stations, default=start)
    observed_end = max(source_stations, default=end)
    lower_extension = max(0.0, observed_start - start)
    upper_extension = max(0.0, end - observed_end)
    return (
        (lower_extension, upper_extension)
        if waler_station <= strut_station
        else (upper_extension, lower_extension)
    )


def _relationship_measurement(
    body: CornerBraceBodyGeometryEvidence,
    waler: _CornerBraceWalerContactPosition,
    strut: _CornerBraceFiniteMember,
    waler_intersection: Point,
    strut_intersection: Point,
) -> _CornerBraceFiniteRelationship:
    direction = body.canonical_direction
    waler_station = _dot(waler_intersection, direction)
    strut_station = _dot(strut_intersection, direction)
    start, end = sorted((waler_station, strut_station))
    extensions = _relationship_extensions(
        body, waler_intersection, strut_intersection,
    )
    span = end - start
    contributor = waler.contributors[0] if len(waler.contributors) == 1 else None
    return _CornerBraceFiniteRelationship(
        waler_source_handles=(
            contributor.source_handles if contributor is not None else ()
        ),
        strut_source_handles=_normalized_member_handles(strut.source_handles),
        finite_intersections=(waler_intersection, strut_intersection),
        expected_span_mm=span,
        expected_slenderness_ratio=(
            span / max(body.rail_separation_mm, 1e-9)
        ),
        per_end_extensions_mm=extensions,
        waler_contact_position=waler,
        waler_subject=(contributor.subject if contributor is not None else None),
    )


def _probe_corner_brace_finite_relationships(
    body: CornerBraceBodyGeometryEvidence,
    walers: Sequence[_CornerBraceFiniteMember],
    struts: Sequence[_CornerBraceFiniteMember],
    tolerances: GeometryTolerances,
) -> tuple[_CornerBraceFiniteRelationship, ...]:
    """Enumerate current finite source identities without downstream evidence."""

    observed_stations = tuple(
        station
        for track in body.rail_tracks
        for fragment in track.fragments
        for station in fragment.interval
    )
    if not observed_stations:
        return ()
    plausible_start = (
        min(observed_stations) - tolerances.maximum_corner_brace_axis_extension_mm
    )
    plausible_end = (
        max(observed_stations) + tolerances.maximum_corner_brace_axis_extension_mm
    )

    def contacts(
        members: Sequence[_CornerBraceFiniteMember],
    ) -> tuple[tuple[_CornerBraceFiniteMember, Point], ...]:
        result: list[tuple[_CornerBraceFiniteMember, Point]] = []
        for member in members:
            if not member.source_handles or _length(*member.line) <= 1e-9:
                continue
            contact = _line_segment_intersection_point(
                body.midline,
                member.line,
                tolerances.endpoint_tolerance_mm,
            )
            if contact is None:
                continue
            contact = _project_onto_segment(contact, *member.line)
            station = _dot(contact, body.canonical_direction)
            if plausible_start <= station <= plausible_end:
                result.append((member, contact))
        return tuple(result)

    waler_positions = _group_waler_contact_positions(
        body, contacts(walers), tolerances,
    )
    strut_contacts = contacts(struts)
    observed_start, observed_end = min(observed_stations), max(observed_stations)
    measured: list[tuple[float, _CornerBraceFiniteRelationship]] = []
    for waler in waler_positions:
        waler_contact = waler.point
        for strut, strut_contact in strut_contacts:
            if _same_point(
                waler_contact,
                strut_contact,
                tolerances.beam_crossing_duplicate_tolerance_mm,
            ):
                continue
            relationship = _relationship_measurement(
                body,
                waler,
                strut,
                waler_contact,
                strut_contact,
            )
            strut_station = _dot(strut_contact, body.canonical_direction)
            waler_end = (
                observed_start
                if waler.station_mm <= strut_station
                else observed_end
            )
            measured.append((abs(waler.station_mm - waler_end), relationship))
    if not measured:
        return ()
    nearest = min(distance for distance, _relationship in measured)
    selected = tuple(
        relationship
        for distance, relationship in measured
        if distance - nearest <= tolerances.endpoint_tolerance_mm
    )
    relationships: dict[tuple[object, ...], _CornerBraceFiniteRelationship] = {}
    for relationship in selected:
        position = relationship.waler_contact_position
        assert position is not None
        key = (
            position.scope_key,
            position.point,
            tuple(_contact_contributor_key(item) for item in position.contributors),
            relationship.strut_source_handles,
            relationship.finite_intersections[1],
        )
        relationships[key] = relationship
    return tuple(relationships[key] for key in sorted(relationships))


def _corner_brace_visible_intervals(
    body: CornerBraceBodyGeometryEvidence,
    relationship: _CornerBraceFiniteRelationship,
) -> tuple[
    tuple[tuple[float, float], ...],
    tuple[tuple[float, float], ...],
]:
    """Return each selected support's actual union inside the finite span."""

    direction = body.canonical_direction
    start, end = sorted(
        _dot(point, direction) for point in relationship.finite_intersections
    )
    return tuple(
        _clipped_union(
            tuple(
                tuple(sorted((_dot(fragment.line[0], direction), _dot(fragment.line[1], direction))))
                for fragment in track.fragments
            ),
            start,
            end,
        )
        for track in body.rail_tracks
    )


def _evaluate_corner_brace_body_admission(
    body: CornerBraceBodyGeometryEvidence,
    relationships: Sequence[_CornerBraceFiniteRelationship],
    tolerances: GeometryTolerances,
) -> _CornerBraceBodyAdmissionEvidence:
    """Apply the ordered 0/1/many, slenderness, extension and visible gate."""

    ordered = tuple(
        sorted(
            relationships,
            key=lambda item: (
                item.waler_source_handles,
                item.strut_source_handles,
                item.finite_intersections,
            ),
        )
    )
    common = dict(
        body_signature=body.signature,
        group_key=body.group_key,
        selected_support_ids=body.selected_track_ids,
        source_handles=body.source_handles,
        relationships=ordered,
    )
    if len(ordered) != 1:
        return _CornerBraceBodyAdmissionEvidence(
            **common,
            finite_intersections=None,
            expected_span_mm=None,
            expected_slenderness_ratio=None,
            per_end_extensions_mm=None,
            visible_intervals=None,
            visible_lengths_mm=None,
            visible_threshold_mm=None,
            admitted=False,
            rejection_reasons=(
                "zero_finite_relationships"
                if not ordered
                else "multiple_finite_relationships",
            ),
        )

    relationship = ordered[0]
    reasons: list[str] = []
    if relationship.expected_span_mm <= 0.0:
        reasons.append("expected_span_not_positive")
    if (
        relationship.expected_slenderness_ratio
        < tolerances.minimum_corner_brace_expected_slenderness_ratio
    ):
        reasons.append("expected_slenderness_below_minimum")
    if (
        relationship.per_end_extensions_mm[0]
        > tolerances.maximum_corner_brace_axis_extension_mm
    ):
        reasons.append("waler_end_extension_above_maximum")
    if (
        relationship.per_end_extensions_mm[1]
        > tolerances.maximum_corner_brace_axis_extension_mm
    ):
        reasons.append("strut_end_extension_above_maximum")

    intervals = _corner_brace_visible_intervals(body, relationship)
    lengths = tuple(
        math.fsum(end - start for start, end in side)
        for side in intervals
    )
    threshold = 0.5 * (
        relationship.expected_span_mm
        - CORNER_BRACE_VISIBLE_LENGTH_TOTAL_END_ALLOWANCE_MM
    )
    if max(lengths, default=0.0) <= threshold:
        reasons.append("visible_length_below_minimum")
    return _CornerBraceBodyAdmissionEvidence(
        **common,
        finite_intersections=relationship.finite_intersections,
        expected_span_mm=relationship.expected_span_mm,
        expected_slenderness_ratio=relationship.expected_slenderness_ratio,
        per_end_extensions_mm=relationship.per_end_extensions_mm,
        visible_intervals=intervals,
        visible_lengths_mm=(lengths[0], lengths[1]),
        visible_threshold_mm=threshold,
        admitted=not reasons,
        rejection_reasons=tuple(reasons),
    )


def _admit_corner_brace_body(
    body: CornerBraceBodyGeometryEvidence,
    walers: Sequence[_CornerBraceFiniteMember],
    struts: Sequence[_CornerBraceFiniteMember],
    tolerances: GeometryTolerances,
) -> _CornerBraceBodyAdmissionEvidence:
    return _evaluate_corner_brace_body_admission(
        body,
        _probe_corner_brace_finite_relationships(body, walers, struts, tolerances),
        tolerances,
    )


def _gap_world_line(
    track: CornerBraceRailTrackEvidence,
    interval: tuple[float, float],
) -> tuple[Point, Point]:
    offset = sum(track.normal_offsets_mm) / len(track.normal_offsets_mm)
    direction = track.canonical_direction
    normal = track.canonical_normal
    return _ordered_line(
        (
            direction[0] * interval[0] + normal[0] * offset,
            direction[1] * interval[0] + normal[1] * offset,
        ),
        (
            direction[0] * interval[1] + normal[0] * offset,
            direction[1] * interval[1] + normal[1] * offset,
        ),
    )


def _track_gaps(
    track: CornerBraceRailTrackEvidence,
    start: float,
    end: float,
    seam_mm: float,
) -> tuple[CornerBraceGapEvidence, ...]:
    union = _clipped_union(
        tuple(fragment.interval for fragment in track.fragments), start, end
    )
    ranges: list[tuple[str, tuple[float, float]]] = []
    cursor = start
    for interval_start, interval_end in union:
        if interval_start - cursor > seam_mm:
            ranges.append(("terminal" if cursor == start else "internal", (cursor, interval_start)))
        cursor = max(cursor, interval_end)
    if end - cursor > seam_mm:
        ranges.append(("terminal", (cursor, end)))
    return tuple(
        CornerBraceGapEvidence(
            rail_track_id=track.id,
            kind=kind,
            interval=interval,
            world_line=_gap_world_line(track, interval),
        )
        for kind, interval in ranges
    )


def _projected_overlap_ratio(
    reference: tuple[Point, Point],
    candidate: tuple[Point, Point],
) -> float:
    direction = _unit(*reference)
    if direction is None:
        return 0.0
    origin = reference[0]
    ref_end = _dot(_vector(origin, reference[1]), direction)
    values = sorted(_dot(_vector(origin, point), direction) for point in candidate)
    overlap = max(0.0, min(ref_end, values[1]) - max(0.0, values[0]))
    return overlap / max(ref_end, 1e-9)


def _occluders_for_gap(
    gap: CornerBraceGapEvidence,
    occluding_lines: Sequence[tuple[Point, Point]],
    tolerances: GeometryTolerances,
    terminal_plate_lines: Sequence[tuple[Point, Point]] = (),
) -> tuple[tuple[Point, Point], ...]:
    matches: list[tuple[Point, Point]] = []
    ordered_terminal_plates = {
        _ordered_line(*line) for line in terminal_plate_lines
    }
    for line in occluding_lines:
        if _length(*line) <= 1e-9:
            continue
        angle = _angle_difference_deg(gap.world_line, line)
        if angle <= tolerances.parallel_angle_tolerance_deg:
            if _segment_distance(line[0], *gap.world_line) > tolerances.collinear_tolerance_mm:
                continue
            if _projected_overlap_ratio(gap.world_line, line) < tolerances.minimum_corner_brace_parallel_occluder_overlap_ratio:
                continue
        else:
            _gap_point, _line_point, distance = (
                _closest_points_between_segments(gap.world_line, line)
            )
            ordered = _ordered_line(*line)
            is_terminal_plate = (
                gap.kind == "terminal" and ordered in ordered_terminal_plates
            )
            if distance > (
                tolerances.endpoint_tolerance_mm
                if is_terminal_plate
                else tolerances.collinear_tolerance_mm
            ):
                continue
        ordered = _ordered_line(*line)
        if ordered not in matches:
            matches.append(ordered)
    return tuple(matches)


def assess_corner_brace_relationship(
    body: CornerBraceBodyGeometryEvidence,
    *,
    waler_source_handles: Sequence[str],
    strut_source_handles: Sequence[str],
    waler_intersection: Point,
    strut_intersection: Point,
    occluding_lines: Sequence[tuple[Point, Point]],
    tolerances: GeometryTolerances,
) -> CornerBraceBodyRelationshipAssessment:
    """Evaluate one finite relationship without mutating body evidence."""

    direction = body.canonical_direction
    waler_station = _dot(waler_intersection, direction)
    strut_station = _dot(strut_intersection, direction)
    endpoint_stations = sorted((waler_station, strut_station))
    start, end = endpoint_stations
    expected_span = end - start
    coverages: list[float] = []
    gaps: list[CornerBraceGapEvidence] = []
    source_intervals_by_track = tuple(
        tuple(
            tuple(sorted((_dot(fragment.line[0], direction), _dot(fragment.line[1], direction))))
            for fragment in track.fragments
        )
        for track in body.rail_tracks
    )
    body_start = min(
        interval[0]
        for intervals in source_intervals_by_track
        for interval in intervals
    )
    body_end = max(
        interval[1]
        for intervals in source_intervals_by_track
        for interval in intervals
    )
    for track, source_intervals in zip(
        body.rail_tracks, source_intervals_by_track
    ):
        clipped = _clipped_union(source_intervals, start, end)
        covered = sum(b - a for a, b in clipped)
        coverages.append(covered / expected_span if expected_span > 1e-9 else 0.0)
        gaps.extend(
            _track_gaps(
                track,
                body_start,
                body_end,
                tolerances.corner_brace_track_seam_mm,
            )
        )
    extensions = _relationship_extensions(
        body, waler_intersection, strut_intersection,
    )
    assignments = tuple(
        CornerBraceGapOccluderAssignment(
            gap=gap,
            occluder_lines=_occluders_for_gap(
                gap,
                occluding_lines,
                tolerances,
                body.terminal_plate_evidence,
            ),
        )
        for gap in gaps
    )
    slenderness = expected_span / max(body.rail_separation_mm, 1e-9)
    reasons: list[str] = []
    if expected_span <= 0.0:
        reasons.append("expected_span_not_positive")
    if slenderness < tolerances.minimum_corner_brace_expected_slenderness_ratio:
        reasons.append("expected_slenderness_below_minimum")
    for index, coverage in enumerate(coverages):
        if coverage < tolerances.minimum_corner_brace_rail_coverage_ratio:
            reasons.append(f"rail_{index + 1}_coverage_below_minimum")
    if extensions[0] > tolerances.maximum_corner_brace_axis_extension_mm:
        reasons.append("waler_end_extension_above_maximum")
    if extensions[1] > tolerances.maximum_corner_brace_axis_extension_mm:
        reasons.append("strut_end_extension_above_maximum")
    if any(not assignment.occluder_lines for assignment in assignments):
        reasons.append("gap_without_finite_occluder")
    classification = (
        "hard_invalid"
        if reasons
        else ("occluded" if gaps else "complete")
    )
    return CornerBraceBodyRelationshipAssessment(
        body_signature=body.signature,
        waler_source_handles=tuple(sorted(set(waler_source_handles))),
        strut_source_handles=tuple(sorted(set(strut_source_handles))),
        finite_intersections=(waler_intersection, strut_intersection),
        expected_span_mm=expected_span,
        expected_slenderness_ratio=slenderness,
        per_rail_union_coverage=(coverages[0], coverages[1]),
        internal_gaps=tuple(gap for gap in gaps if gap.kind == "internal"),
        terminal_gaps=tuple(gap for gap in gaps if gap.kind == "terminal"),
        gap_occluder_assignments=assignments,
        per_end_extensions_mm=extensions,
        classification=classification,
        hard_valid=not reasons,
        rejection_reasons=tuple(reasons),
    )


@dataclass(frozen=True)
class _CanonicalPair:
    root_key: str
    physical_support: tuple
    root_track_directions: tuple[Point, Point]
    reason: str
    measurement: object | None = None
    body_signature: str = ''


@dataclass(frozen=True)
class _CanonicalGeometry:
    sources: tuple[CornerBraceSourceSegment, ...]
    tracks: tuple[CornerBraceRailTrackEvidence, ...]
    bodies: tuple[CornerBraceBodyGeometryEvidence, ...]
    pairs: tuple[_CanonicalPair, ...]
    root_key: str
    source_handles: tuple[str, ...]


def _canonical_track_lines(track: CornerBraceRailTrackEvidence, *, _support_projection=None) -> tuple[tuple[Point, Point], ...]:
    from .corner_brace_visible_support import _supports_for_lines
    project = _support_projection or _supports_for_lines
    return tuple(_support_line(s, _support_projection) for s in project(tuple(f.line for f in track.fragments)))


def _finite_weighted_offset(lines: tuple[tuple[Point, Point], ...], normal: Point, *, _support_projection=None) -> float:
    from .corner_brace_visible_support import _supports_for_lines
    supports = (_support_projection or _supports_for_lines)(lines)
    lengths = tuple(math.dist(*_support_line(s, _support_projection)) for s in supports)
    return math.fsum(length*math.fsum(_dot(p, normal) for p in _support_line(s, _support_projection))/2
                     for s, length in zip(supports, lengths))/math.fsum(lengths)


def _canonical_world_line(direction: Point, normal: Point, offset: float,
                          start: float, end: float) -> tuple[Point, Point]:
    return _ordered_line(*tuple((direction[0]*value+normal[0]*offset,
                                direction[1]*value+normal[1]*offset) for value in (start, end)))


def _canonical_project_track(track: CornerBraceRailTrackEvidence, direction: Point,
                             normal: Point, tolerances: GeometryTolerances, *, _support_projection=None) -> CornerBraceRailTrackEvidence:
    fragments = tuple(replace(f, normal_offset_mm=math.fsum(_dot(p, normal) for p in f.line)/2,
        interval=tuple(sorted(_dot(p, direction) for p in f.line))) for f in track.fragments)
    intervals = tuple(f.interval for f in fragments)
    offset = _finite_weighted_offset(tuple(f.line for f in fragments), normal, _support_projection=_support_projection)
    return replace(track, fragments=fragments, canonical_direction=direction, canonical_normal=normal,
        normal_offsets_mm=tuple(sorted(f.normal_offset_mm for f in fragments)),
        supporting_line=_canonical_world_line(direction, normal, offset,
            min(a for a, _ in intervals), max(b for _, b in intervals)),
        merged_intervals=_merged_intervals(intervals, tolerances.corner_brace_track_seam_mm))


def _selected_body_measurement(first: CornerBraceRailTrackEvidence, second: CornerBraceRailTrackEvidence,
                               tolerances: GeometryTolerances, *, _support_projection=None):
    from .corner_brace_visible_support import _BodyMeasurement, _supports_for_lines
    supports = (_support_projection or _supports_for_lines)(tuple(f.line for track in (first, second) for f in track.fragments))
    representative = _support_line(min(supports, key=lambda s: (
        -_support_squared_length(s, _support_projection), _support_geometry_key(s, _support_projection))),
        _support_projection)
    direction = canonical_direction(representative)
    assert direction is not None
    normal = canonical_normal(direction)
    tracks = tuple(_canonical_project_track(track, direction, normal, tolerances,
        _support_projection=_support_projection) for track in (first, second))
    offsets = tuple(_finite_weighted_offset(_canonical_track_lines(track, _support_projection=_support_projection),
        normal, _support_projection=_support_projection) for track in tracks)
    intervals = tuple(f.interval for track in tracks for f in track.fragments)
    midline = _canonical_world_line(direction, normal, math.fsum(offsets)/2,
        min(a for a, _ in intervals), max(b for _, b in intervals))
    return _BodyMeasurement(representative, direction, normal, tracks, offsets, midline, abs(offsets[1]-offsets[0]))


def _build_canonical_geometry(root_key: str, source_handles: tuple[str, ...], supports: tuple,
                              tolerances: GeometryTolerances) -> _CanonicalGeometry:
    """Isolated B/C core over explicitly supplied finite geometry, not scope authority.

    Live-group callers must first use the proved bundle builder. No formal
    recognition entry point calls this function.
    """
    from .corner_brace_projection_reuse import _root_support_projection
    with _root_support_projection() as project:
        return _build_canonical_geometry_projected(root_key, source_handles, supports, tolerances, project)


def _build_canonical_geometry_projected(root_key, source_handles, supports, tolerances, project):
    ordered_supports = tuple(sorted(supports, key=lambda s: _support_geometry_key(s, project)))
    sources = tuple(CornerBraceSourceSegment(f'GEOMETRY:{i:08d}', source_handles[0], _support_line(s, project))
                    for i, s in enumerate(ordered_supports))
    lengths = {source.id: _support_squared_length(s, project) for source, s in zip(sources, ordered_supports)}
    tracks = tuple(_canonical_project_track(track, track.canonical_direction,
                        track.canonical_normal, tolerances, _support_projection=project)
        for track in build_corner_brace_rail_tracks(sources, tolerances, _exact_lengths=lengths))
    # All tracks remain alive for this call. Reuse only the same frozen track,
    # never an ID, representative handle, or a tolerance-based geometry match.
    track_lines = {id(track): _canonical_track_lines(track, _support_projection=project) for track in tracks}
    tracks = tuple(sorted(tracks, key=lambda track: (track_lines[id(track)], track.canonical_direction)))
    pairs = []
    bodies = []
    for index, first in enumerate(tracks):
        for second in tracks[index+1:]:
            physical = (root_key, tuple(sorted((track_lines[id(first)], track_lines[id(second)]))))
            directions = (first.canonical_direction, second.canonical_direction)
            if {f.id for f in first.fragments} & {f.id for f in second.fragments}:
                pairs.append(_CanonicalPair(root_key, physical, directions, 'shared_nonzero_canonical_support'))
                continue
            if _angle_difference_deg(first.supporting_line, second.supporting_line) > tolerances.parallel_angle_tolerance_deg+1e-9:
                pairs.append(_CanonicalPair(root_key, physical, directions, 'existing_track_direction_gate'))
                continue
            view = _selected_body_measurement(first, second, tolerances, _support_projection=project)
            if not (tolerances.minimum_corner_brace_rail_separation_mm < view.width
                    <= tolerances.maximum_corner_brace_rail_separation_mm):
                pairs.append(_CanonicalPair(root_key, physical, directions, 'existing_width_gate_after_approved_D3', view))
                continue
            ordered = tuple(sorted((first, second), key=lambda track:
                (_finite_weighted_offset(track_lines[id(track)], view.normal, _support_projection=project), track_lines[id(track)])))
            fragments = tuple(sorted((f for track in ordered for f in track.fragments), key=lambda f: f.id))
            signature = 'CORE-BODY:'+_stable_hash(physical)
            bodies.append(CornerBraceBodyGeometryEvidence(
                signature=signature, group_key=root_key, source_handles=tuple(sorted(source_handles)),
                fragments=fragments, rail_tracks=ordered, selected_track_ids=tuple(track.id for track in ordered),
                supporting_line_ids=tuple(track.id for track in ordered), canonical_direction=view.direction,
                canonical_normal=view.normal, midline=view.midline, rail_separation_mm=view.width,
                merged_source_intervals=tuple(track.merged_intervals for track in ordered)))
            pairs.append(_CanonicalPair(root_key, physical, directions, 'retained_body_hypothesis', view, signature))
    return _CanonicalGeometry(sources, tracks, tuple(sorted(bodies, key=lambda b: b.signature)), tuple(pairs),
                              root_key,tuple(sorted(source_handles)))


def _canonical_body_measurement_projection(body: CornerBraceBodyGeometryEvidence,
                                         tolerances: GeometryTolerances, *, _support_projection=None) -> CornerBraceBodyGeometryEvidence:
    """Read-only relationship view; never send this copy into root selection."""
    tracks = tuple(_canonical_project_track(track, body.canonical_direction, body.canonical_normal, tolerances,
                   _support_projection=_support_projection)
                   for track in body.rail_tracks)
    return replace(body, rail_tracks=tracks, fragments=tuple(f for track in tracks for f in track.fragments),
                   merged_source_intervals=tuple(track.merged_intervals for track in tracks))


@dataclass(frozen=True)
class _CanonicalTerminalCut:
    carrier_id: str
    carrier: tuple[Point, Point]
    terminal: int
    cut: tuple[Point, Point]
    selected_source_ids: tuple[tuple[str, ...], tuple[str, ...]]


def _canonical_terminal_cuts(
    body: CornerBraceBodyGeometryEvidence, carriers: tuple[CornerBraceSourceSegment, ...],
    tolerances: GeometryTolerances, *, _support_projection=None,
) -> tuple[_CanonicalTerminalCut, ...]:
    from .corner_brace_end_plate_geometry import finite_junctions, point_on_segment
    view = _canonical_body_measurement_projection(body, tolerances, _support_projection=_support_projection)
    first, second = view.rail_tracks
    selected = {f.line for track in view.rail_tracks for f in track.fragments}
    cuts = set()
    for carrier in carriers:
        if carrier.line in selected or _angle_difference_deg(carrier.line,first.supporting_line) <= 45.0:
            continue
        for terminal in (0,1):
            contacts = []
            for track in (first,second):
                tip = track.supporting_line[terminal]
                contacts.append(tuple(sorted({p for fragment in track.fragments
                    for p in finite_junctions(carrier.line,fragment.line)
                    if _distance(p,tip) <= tolerances.endpoint_tolerance_mm
                    and point_on_segment(p,carrier.line)})))
            for a in contacts[0]:
                for b in contacts[1]:
                    if a != b:
                        cuts.add(_CanonicalTerminalCut(carrier.id,carrier.line,terminal,_ordered_line(a,b),
                            tuple(tuple(f.id for f in track.fragments) for track in (first,second))))
    return tuple(sorted(cuts,key=lambda c:(c.cut,c.carrier,c.terminal,c.selected_source_ids)))


@dataclass(frozen=True)
class _CanonicalFiniteBodies:
    """Current finite evidence only; no Ownership decision or live authority."""

    geometry: _CanonicalGeometry
    pieces: tuple
    sources: tuple[CornerBraceSourceSegment, ...]
    bodies: tuple[CornerBraceBodyGeometryEvidence, ...]
    terminal_cuts: tuple[tuple[str, tuple[_CanonicalTerminalCut, ...]], ...]
    active_bodies: tuple[CornerBraceBodyGeometryEvidence, ...]


@dataclass(frozen=True)
class _CanonicalOwnership:
    geometry: _CanonicalGeometry
    pieces: tuple
    sources: tuple[CornerBraceSourceSegment, ...]
    bodies: tuple[CornerBraceBodyGeometryEvidence, ...]
    terminal_cuts: tuple[tuple[str, tuple[_CanonicalTerminalCut, ...]], ...]
    assessment: object
    selected_bodies: tuple[CornerBraceBodyGeometryEvidence, ...]
    ambiguous: bool


def _canonical_finite_bodies(
    geometry: _CanonicalGeometry, supports: tuple, tolerances: GeometryTolerances,
    *, bundle=None, active_signatures: tuple[str, ...] | None = None, _support_evidence=None,
) -> _CanonicalFiniteBodies:
    """Adapt actual finite sources and cuts without an Ownership assessment.

    This low-level computation grants no live authority or template eligibility.
    Bundle/provenance checks and per-Body finite coverage remain mandatory.
    """
    from .corner_brace_projection_reuse import _root_support_projection
    with _root_support_projection() as project:
        return _canonical_finite_bodies_projected(geometry, supports, tolerances,
            bundle=bundle, project=project, active_signatures=active_signatures,
            _support_evidence=_support_evidence)


def _canonical_finite_ownership(
    geometry: _CanonicalGeometry, supports: tuple, tolerances: GeometryTolerances,
    *, bundle=None, active_signatures: tuple[str, ...] | None = None, _support_evidence=None,
) -> _CanonicalOwnership:
    """Unconnected finite adapter; low-level oracle calls confer no live proof.

    Bundle callers must supply their actual proved input; lookup errors and
    predicate errors propagate. Existing ownership resolver/memo/LRU are reused.
    """
    from .corner_brace_projection_reuse import _root_support_projection
    with _root_support_projection() as project:
        return _canonical_finite_ownership_projected(geometry, supports, tolerances,
            bundle=bundle, project=project, active_signatures=active_signatures,
            _support_evidence=_support_evidence)


def _canonical_finite_bodies_projected(geometry, supports, tolerances, *, bundle, project,
                                     active_signatures=None, _support_evidence=None):
    from .corner_brace_visible_support import _partition_selected_supports, _exact_interval
    if not geometry.sources:
        raise AssertionError('Canonical geometry lacks source mapping')
    if supports != tuple(sorted(supports,key=lambda s:s.geometry_key)):
        raise AssertionError('Canonical carrier order is inconsistent')
    if tuple(s.line for s in geometry.sources) != tuple(s.line for s in supports):
        raise AssertionError('Canonical source geometry does not match carriers')
    if bundle is not None:
        from .corner_brace_tolerant_support import _TolerantSupportBundle, _tolerant_bundle_valid
        scope_valid = (_tolerant_bundle_valid(bundle, _support_evidence=_support_evidence)
                       if type(bundle) is _TolerantSupportBundle
                       else bundle.proof.geometry_proved)
        if _support_evidence is not None and type(bundle) is not _TolerantSupportBundle:
            from .corner_brace_support_audit import _CornerBraceSupportEvidence
            scope_valid = (scope_valid and type(_support_evidence) is _CornerBraceSupportEvidence
                           and _support_evidence.valid_for(bundle))
        if (not scope_valid or bundle.supports != supports
                or bundle.root_key != geometry.root_key or bundle.source_handles != geometry.source_handles):
            raise AssertionError('Canonical bundle does not match computation geometry')
    selected = tuple(f.line for body in geometry.bodies for track in body.rail_tracks for f in track.fragments)
    pieces = _partition_selected_supports(supports,selected)
    sources = []
    for piece in pieces:
        handle = geometry.sources[piece.support_index].source_handle
        if bundle is not None:
            contributors = {i for atom in piece.coverage for i in atom.raw_indices}
            handles = sorted({bundle.raw[i].source_handle for i in contributors})
            if not handles:
                raise AssertionError('Missing computation-source provenance')
            handle = handles[0]
        sources.append(CornerBraceSourceSegment(piece.id,handle,piece.line))
    byid = {s.id:s for s in sources}
    piece_intervals = tuple(_exact_interval(piece.line) for piece in pieces)
    # References to these immutable root tracks are held by geometry.bodies.
    # The original predicate and finite containment iteration stay unchanged.
    track_intervals = {}
    for body in geometry.bodies:
        for track in body.rail_tracks:
            if id(track) not in track_intervals:
                track_intervals[id(track)] = tuple(_exact_interval(f.line) for f in track.fragments)
    bodies = []
    terminals = []
    for body in geometry.bodies:
        tracks = []
        for track in body.rail_tracks:
            chosen = []
            for piece, (key,lo,hi) in zip(pieces, piece_intervals):
                if any(q[0]==key and q[1]<=lo<hi<=q[2] for q in track_intervals[id(track)]):
                    chosen.append(CornerBraceRailFragmentEvidence(piece.id,byid[piece.id].source_handle,piece.line,
                        math.fsum(_dot(p,track.canonical_normal) for p in piece.line)/2,
                        tuple(sorted(_dot(p,track.canonical_direction) for p in piece.line))))
            if not chosen:
                raise AssertionError('Selected track lost its finite sources')
            fragments = tuple(sorted(chosen,key=lambda f:f.id))
            identity = _stable_hash({'fragments':[f.id for f in fragments],
                                    'direction':[_q(v) for v in track.canonical_direction]})
            tracks.append(replace(track,id=identity,fragments=fragments))
        adapted = replace(body,rail_tracks=tuple(tracks),fragments=tuple(sorted((f for t in tracks for f in t.fragments),key=lambda f:f.id)),
            selected_track_ids=tuple(t.id for t in tracks),supporting_line_ids=tuple(t.id for t in tracks))
        cuts = _canonical_terminal_cuts(adapted,geometry.sources,tolerances, _support_projection=project)
        adapted = replace(adapted,terminal_plate_evidence=tuple(sorted({c.cut for c in cuts})))
        terminals.append((body.signature,cuts));bodies.append(adapted)
    active = tuple(bodies)
    if active_signatures is not None:
        signatures = set(active_signatures)
        if (len(signatures) != len(active_signatures)
                or not signatures <= {body.signature for body in bodies}):
            raise AssertionError('Active Body view differs from the admitted root ledger')
        active = tuple(body for body in bodies if body.signature in signatures)
    return _CanonicalFiniteBodies(geometry,pieces,tuple(sources),tuple(bodies),tuple(terminals),active)


def _canonical_finite_ownership_projected(geometry, supports, tolerances, *, bundle, project,
                                        active_signatures=None, _support_evidence=None):
    from .corner_brace_end_plate_ownership import classify_corner_brace_end_plates
    finite = _canonical_finite_bodies_projected(geometry, supports, tolerances,
        bundle=bundle, project=project, active_signatures=active_signatures,
        _support_evidence=_support_evidence)
    assessment = classify_corner_brace_end_plates(
        geometry.root_key,geometry.source_handles,finite.sources,finite.active_bodies)
    if active_signatures is None:
        selected_bodies,ambiguous = select_corner_brace_body_outcome(assessment.retained_bodies)
    else:
        # Source-unit ranking already selected these hosts. Ownership may
        # suppress them, but cannot replace the decision with a body-count vote.
        selected_bodies, ambiguous = assessment.retained_bodies, False
    return _CanonicalOwnership(geometry,finite.pieces,finite.sources,finite.bodies,
        finite.terminal_cuts,assessment,selected_bodies,ambiguous)


__all__ = [
    "CornerBraceSourceSegment",
    "assess_corner_brace_relationship",
    "build_corner_brace_body_hypotheses",
    "build_corner_brace_rail_tracks",
    "canonical_direction",
    "canonical_normal",
    "select_corner_brace_body_outcome",
]
