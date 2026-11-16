"""Pure, source-scoped recognition of top-level Waler LINE geometry.

These policies belong to DXF recognition.  They do not alter shared geometry
tolerances, material matching, Project data or Solver rules.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Final, Sequence

from .geometry import (
    Point, _angle_difference_deg, _distance, _dot, _length, _ordered_line,
    _same_line, _supporting_line_separation, _unit, _vector,
)
from .models import GeometryTolerances


Segment = tuple[Point, Point]
WALER_LOOSE_REASONABLE_WIDTH_MIN_MM: Final = 250.0
WALER_LOOSE_REASONABLE_WIDTH_MAX_MM: Final = 467.0
WALER_LOOSE_POLICY_VERSION: Final = 1
NUMERICAL_GEOMETRY_PRECISION_MM: Final = 1e-6


@dataclass(frozen=True)
class WalerLooseLinePolicy:
    endpoint_alignment_mm: float = 5.0
    spacing_variation_mm: float = 1.0
    symmetry_error_mm: float = 1.0
    reasonable_width_min_mm: float = WALER_LOOSE_REASONABLE_WIDTH_MIN_MM
    reasonable_width_max_mm: float = WALER_LOOSE_REASONABLE_WIDTH_MAX_MM


DEFAULT_WALER_LOOSE_LINE_POLICY: Final = WalerLooseLinePolicy()


def waler_loose_policy_signature() -> tuple[int, float, float, float, float, float]:
    """Geometry policy identity, deliberately independent of Material Specs."""
    policy = DEFAULT_WALER_LOOSE_LINE_POLICY
    return (WALER_LOOSE_POLICY_VERSION, policy.endpoint_alignment_mm,
            policy.spacing_variation_mm, policy.symmetry_error_mm,
            policy.reasonable_width_min_mm, policy.reasonable_width_max_mm)


@dataclass(frozen=True)
class LooseLineSource:
    key: str
    line: Segment
    handles: tuple[str, ...]
    layer: str = "WALER"
    usage: str = "waler"
    scope: str = ""
    root_type: str = "LINE"
    allowed_with: frozenset[str] | None = None


def sources_compatible(first: LooseLineSource, second: LooseLineSource) -> bool:
    """Apply routing and the caller's existing integration eligibility facts."""
    return (
        first.root_type == second.root_type == "LINE"
        and first.usage in {"waler", "waler_secondary"}
        and first.usage == second.usage
        and first.layer == second.layer
        and first.scope == second.scope
        and (first.allowed_with is None or second.key in first.allowed_with)
        and (second.allowed_with is None or first.key in second.allowed_with)
    )


@dataclass(frozen=True)
class PrincipalFrame:
    origin: Point
    u: Point
    n: Point
    start: float
    end: float

    def interval(self, line: Segment) -> tuple[float, float]:
        values = sorted(_dot(_vector(self.origin, point), self.u) for point in line)
        return values[0], values[1]

    def transverse(self, line: Segment, station: float) -> float:
        a = _vector(self.origin, line[0])
        direction = _vector(*line)
        along = _dot(direction, self.u)
        return _dot(a, self.n) + (
            (station - _dot(a, self.u)) * _dot(direction, self.n) / along
        )

    def point(self, station: float, transverse: float) -> Point:
        return (self.origin[0] + station * self.u[0] + transverse * self.n[0],
                self.origin[1] + station * self.u[1] + transverse * self.n[1])


@dataclass(frozen=True)
class LoosePairMeasurement:
    first: LooseLineSource
    second: LooseLineSource
    accepted: bool
    reason: str
    frame: PrincipalFrame | None = None
    start_difference_mm: float | None = None
    end_difference_mm: float | None = None
    spacing_start_mm: float | None = None
    spacing_end_mm: float | None = None
    spacing_variation_mm: float | None = None
    width_mm: float | None = None


def _finite_line(line: Segment) -> bool:
    return all(math.isfinite(value) for point in line for value in point)


def measure_loose_line_pair(
    first: LooseLineSource,
    second: LooseLineSource,
    tolerances: GeometryTolerances | None = None,
) -> LoosePairMeasurement:
    """Measure one complete rail pair without snapping or extending sources."""
    settings = tolerances or GeometryTolerances()
    policy = DEFAULT_WALER_LOOSE_LINE_POLICY
    if not sources_compatible(first, second):
        return LoosePairMeasurement(first, second, False, "source_integration")
    if not all(_finite_line(source.line) for source in (first, second)):
        return LoosePairMeasurement(first, second, False, "non_finite")
    if min(_length(*first.line), _length(*second.line)) < settings.minimum_component_length_mm:
        return LoosePairMeasurement(first, second, False, "minimum_length")
    if _angle_difference_deg(first.line, second.line) > settings.parallel_angle_tolerance_deg:
        return LoosePairMeasurement(first, second, False, "direction")
    u1, u2 = _unit(*first.line), _unit(*second.line)
    if u1 is None or u2 is None:
        return LoosePairMeasurement(first, second, False, "zero_length")
    if _dot(u1, u2) < 0:
        u2 = -u2[0], -u2[1]
    summed = u1[0] + u2[0], u1[1] + u2[1]
    norm = math.hypot(*summed)
    u = summed[0] / norm, summed[1] / norm
    if u[0] < 0 or (u[0] == 0 and u[1] < 0):
        u = -u[0], -u[1]
    # A symmetric local origin avoids large WCS offsets in the measurements.
    origin = tuple(math.fsum(point[i] for line in (first.line, second.line)
                             for point in line) / 4 for i in (0, 1))
    frame = PrincipalFrame(origin, u, (-u[1], u[0]), 0.0, 0.0)
    a, b = frame.interval(first.line), frame.interval(second.line)
    start_delta, end_delta = abs(a[0] - b[0]), abs(a[1] - b[1])
    frame = PrincipalFrame(origin, u, frame.n, max(a[0], b[0]), min(a[1], b[1]))
    width = _supporting_line_separation(first.line, second.line)
    if frame.end <= frame.start:
        return LoosePairMeasurement(first, second, False, "no_common_interval", frame,
                                    start_delta, end_delta, width_mm=width)
    d0 = frame.transverse(second.line, frame.start) - frame.transverse(first.line, frame.start)
    d1 = frame.transverse(second.line, frame.end) - frame.transverse(first.line, frame.end)
    variation = abs(abs(d1) - abs(d0))
    reason = ""
    if start_delta > policy.endpoint_alignment_mm or end_delta > policy.endpoint_alignment_mm:
        reason = "endpoint_alignment"
    elif d0 * d1 <= 0:
        reason = "crossing"
    elif variation > policy.spacing_variation_mm:
        reason = "spacing_variation"
    elif not policy.reasonable_width_min_mm <= width <= policy.reasonable_width_max_mm:
        reason = "reasonable_width"
    return LoosePairMeasurement(first, second, not reason, reason, frame,
                                start_delta, end_delta, abs(d0), abs(d1), variation, width)


def eligible_loose_line_pairs(
    sources: Sequence[LooseLineSource],
    tolerances: GeometryTolerances | None = None,
) -> tuple[LoosePairMeasurement, ...]:
    """Enumerate pairwise-qualified candidates; never cluster by transitivity."""
    return tuple(measurement for index, first in enumerate(sources)
                 for second in sources[index + 1:]
                 if (measurement := measure_loose_line_pair(first, second, tolerances)).accepted)


def supporting_line_is_eligible(
    source: LooseLineSource,
    pair: LoosePairMeasurement,
    tolerances: GeometryTolerances | None = None,
) -> bool:
    """A vote must describe the candidate's full principal longitudinal range."""
    frame = pair.frame
    settings = tolerances or GeometryTolerances()
    if frame is None or not pair.accepted or not _finite_line(source.line):
        return False
    for rail in (pair.first, pair.second):
        if source.key != rail.key and not sources_compatible(source, rail):
            return False
    if _length(*source.line) < settings.minimum_component_length_mm:
        return False
    if _angle_difference_deg(source.line, (frame.origin, frame.point(1.0, 0.0))) > settings.parallel_angle_tolerance_deg:
        return False
    start, end = frame.interval(source.line)
    return (abs(start - frame.start) <= DEFAULT_WALER_LOOSE_LINE_POLICY.endpoint_alignment_mm
            and abs(end - frame.end) <= DEFAULT_WALER_LOOSE_LINE_POLICY.endpoint_alignment_mm
            and min(end, frame.end) > max(start, frame.start))


@dataclass(frozen=True)
class DistinctMajorLine:
    line: Segment
    sources: tuple[LooseLineSource, ...]

    @property
    def source_keys(self) -> tuple[str, ...]:
        return tuple(sorted(source.key for source in self.sources))


def _distinct_lines(sources: Sequence[LooseLineSource]) -> tuple[DistinctMajorLine, ...]:
    tracks: list[DistinctMajorLine] = []
    for source in sorted(sources, key=lambda item: (_ordered_line(*item.line), item.key)):
        for index, track in enumerate(tracks):
            representative = track.sources[0]
            if ((source.layer, source.usage, source.scope)
                    == (representative.layer, representative.usage, representative.scope)
                    and all(sources_compatible(source, member) for member in track.sources)
                    and _same_line(source.line, track.line, NUMERICAL_GEOMETRY_PRECISION_MM)):
                tracks[index] = DistinctMajorLine(track.line, (*track.sources, source))
                break
        else:
            tracks.append(DistinctMajorLine(_ordered_line(*source.line), (source,)))
    return tuple(tracks)


@dataclass(frozen=True)
class SymmetrySupport:
    pair: LoosePairMeasurement
    axis_offset_mm: float
    tracks: tuple[DistinctMajorLine, ...]
    eligible_indices: tuple[int, ...]
    axis_indices: tuple[int, ...]
    edges: tuple[tuple[int, int, float], ...]
    matched_pair_count: int
    supported_sets: tuple[frozenset[int], ...]

    @property
    def support_count(self) -> int:
        return 2 * self.matched_pair_count + len(self.axis_indices)

    @property
    def pairing_ambiguous(self) -> bool:
        return len(self.supported_sets) > 1

    @property
    def supported_source_keys(self) -> tuple[str, ...]:
        """Only defined for a normalized, unique supported geometric set."""
        if self.pairing_ambiguous:
            return ()
        return tuple(sorted(key for index in self.supported_sets[0]
                            for key in self.tracks[index].source_keys))


def _maximum_matching(
    adjacency: dict[int, tuple[int, ...]],
    excluded: frozenset[int] = frozenset(),
) -> tuple[int, frozenset[int]]:
    """Augment to maximum cardinality; the arbitrary edge representation is private."""
    owner: dict[int, int] = {}

    def augment(left: int, visited: set[int]) -> bool:
        for right in adjacency[left]:
            if right in excluded or right in visited:
                continue
            visited.add(right)
            if right not in owner or augment(owner[right], visited):
                owner[right] = left
                return True
        return False

    for left in adjacency:
        if left not in excluded:
            augment(left, set())
    return len(owner), frozenset((*owner.keys(), *owner.values()))


def match_symmetry_support(
    sources: Sequence[LooseLineSource],
    pair: LoosePairMeasurement,
    tolerances: GeometryTolerances | None = None,
) -> SymmetrySupport:
    """Prove maximum matchings support one set, or retain a differing witness.

    Every alternative supported set must omit a vertex from the first maximum
    matching. Removing each matched vertex therefore proves set uniqueness
    without enumerating exponentially many equivalent edge permutations.
    No downstream ownership is allowed to depend on that edge representation.
    """
    frame = pair.frame
    if not pair.accepted or frame is None:
        raise ValueError("A qualified outer-rail pair is required")
    axis = math.fsum(frame.transverse(rail.line, station)
                     for rail in (pair.first, pair.second)
                     for station in (frame.start, frame.end)) / 4
    tracks = _distinct_lines(sources)
    eligible, on_axis, left, right = [], [], [], []
    values: dict[int, tuple[float, float]] = {}
    for index, track in enumerate(tracks):
        if not all(supporting_line_is_eligible(source, pair, tolerances) for source in track.sources):
            continue
        offsets = tuple(frame.transverse(track.line, station) for station in (frame.start, frame.end))
        inside = all(min(frame.transverse(pair.first.line, station), frame.transverse(pair.second.line, station))
                     - NUMERICAL_GEOMETRY_PRECISION_MM <= value <=
                     max(frame.transverse(pair.first.line, station), frame.transverse(pair.second.line, station))
                     + NUMERICAL_GEOMETRY_PRECISION_MM
                     for value, station in zip(offsets, (frame.start, frame.end)))
        if not inside:
            continue
        eligible.append(index)
        values[index] = offsets
        if max(abs(value - axis) for value in offsets) <= NUMERICAL_GEOMETRY_PRECISION_MM:
            on_axis.append(index)
        elif max(offsets) < axis:
            left.append(index)
        elif min(offsets) > axis:
            right.append(index)
    edges = []
    for l_index in left:
        for r_index in right:
            if not all(sources_compatible(l_source, r_source)
                       for l_source in tracks[l_index].sources for r_source in tracks[r_index].sources):
                continue
            error = max(abs(a + b - 2 * axis) for a, b in zip(values[l_index], values[r_index]))
            if error <= DEFAULT_WALER_LOOSE_LINE_POLICY.symmetry_error_mm:
                edges.append((l_index, r_index, error))
    adjacency = {index: tuple(right_index for left_index, right_index, _error in edges if left_index == index)
                 for index in left}
    cardinality, matched = _maximum_matching(adjacency)
    axis_set = frozenset(on_axis)
    supported_sets = [matched | axis_set]
    for vertex in sorted(matched):
        other_cardinality, other = _maximum_matching(adjacency, frozenset((vertex,)))
        if other_cardinality == cardinality:
            supported_sets.append(other | axis_set)
            break
    return SymmetrySupport(pair, axis, tracks, tuple(eligible), tuple(on_axis), tuple(edges),
                           cardinality, tuple(supported_sets))


@dataclass(frozen=True)
class NormalizedMatchingOutcome:
    supported_lines: frozenset[Segment]
    outer_rails: tuple[Segment, Segment]
    major_ownership: tuple[tuple[str, tuple[str, ...]], ...]
    detail_ownership: tuple[tuple[str, tuple[str, ...]], ...]
    remaining_principal_lines: frozenset[Segment]
    competition_facts: tuple[tuple[str, ...], ...]


def matching_outcomes_are_equivalent(outcomes: Sequence[NormalizedMatchingOutcome]) -> bool:
    """Compare all engineering facts, never only cardinality or outer rails."""
    return bool(outcomes) and all(outcome == outcomes[0] for outcome in outcomes[1:])


@dataclass(frozen=True)
class LooseLineProblem:
    code: str
    source_keys: tuple[str, ...]
    reason: str


@dataclass(frozen=True)
class LooseWalerRecognition:
    pair: LoosePairMeasurement
    symmetry: SymmetrySupport
    method: str
    major_source_keys: tuple[str, ...]
    detail_source_keys: tuple[str, ...] = ()
    normalized_outcome: NormalizedMatchingOutcome | None = None

    @property
    def source_keys(self) -> tuple[str, ...]:
        return tuple(sorted((*self.major_source_keys, *self.detail_source_keys)))

    @property
    def outer_rails(self) -> tuple[Segment, Segment]:
        # Coincident sources share one canonical geometric representation as
        # well as one vote; their different handles never create rival rails.
        return tuple(sorted(next(track.line for track in self.symmetry.tracks
                                 if _same_line(track.line, source.line, NUMERICAL_GEOMETRY_PRECISION_MM))
                            for source in (self.pair.first, self.pair.second)))


@dataclass(frozen=True)
class LooseLineRecognitionResult:
    walers: tuple[LooseWalerRecognition, ...]
    problems: tuple[LooseLineProblem, ...]
    measurements: tuple[LoosePairMeasurement, ...]
    hypotheses: tuple[SymmetrySupport, ...]
    competition_sets: tuple[tuple[int, ...], ...]
    unassigned_source_keys: tuple[str, ...]


def _pair_source_keys(pair: LoosePairMeasurement) -> frozenset[str]:
    return frozenset((pair.first.key, pair.second.key))


def _inside_corridor(source: LooseLineSource, pair: LoosePairMeasurement) -> bool:
    frame = pair.frame
    if frame is None or not _finite_line(source.line):
        return False
    intervals = (frame.interval(pair.first.line), frame.interval(pair.second.line))
    start, end = min(item[0] for item in intervals), max(item[1] for item in intervals)
    for point in source.line:
        station = _dot(_vector(frame.origin, point), frame.u)
        value = _dot(_vector(frame.origin, point), frame.n)
        if not start - NUMERICAL_GEOMETRY_PRECISION_MM <= station <= end + NUMERICAL_GEOMETRY_PRECISION_MM:
            return False
        bounds = sorted(frame.transverse(rail.line, station) for rail in (pair.first, pair.second))
        if not bounds[0] - NUMERICAL_GEOMETRY_PRECISION_MM <= value <= bounds[1] + NUMERICAL_GEOMETRY_PRECISION_MM:
            return False
    return True


def _pairs_compete(first: LoosePairMeasurement, second: LoosePairMeasurement) -> bool:
    if _pair_source_keys(first) & _pair_source_keys(second):
        return True
    if not sources_compatible(first.first, second.first):
        return False
    if _angle_difference_deg(first.first.line, second.first.line) > GeometryTolerances().parallel_angle_tolerance_deg:
        return False
    frame = first.frame
    if frame is None:
        return False
    second_intervals = (frame.interval(second.first.line), frame.interval(second.second.line))
    start = max(frame.start, min(item[0] for item in second_intervals))
    end = min(frame.end, max(item[1] for item in second_intervals))
    if end <= start:
        return False
    station = (start + end) / 2
    first_across = sorted(frame.transverse(rail.line, station) for rail in (first.first, first.second))
    second_across = sorted(frame.transverse(rail.line, station) for rail in (second.first, second.second))
    return min(first_across[1], second_across[1]) > max(first_across[0], second_across[0])


def _competition_sets(pairs: Sequence[LoosePairMeasurement]) -> tuple[tuple[int, ...], ...]:
    adjacency = {index: set() for index in range(len(pairs))}
    for index, pair in enumerate(pairs):
        for other in range(index + 1, len(pairs)):
            if _pairs_compete(pair, pairs[other]):
                adjacency[index].add(other)
                adjacency[other].add(index)
    unseen = set(adjacency)
    components = []
    while unseen:
        pending = [min(unseen)]
        component = set()
        while pending:
            index = pending.pop()
            if index in component:
                continue
            component.add(index)
            pending.extend(adjacency[index] - component)
        unseen.difference_update(component)
        components.append(tuple(sorted(component)))
    return tuple(components)


def _select_component(
    indices: tuple[int, ...],
    pairs: Sequence[LoosePairMeasurement],
    hypotheses: Sequence[SymmetrySupport],
) -> tuple[LooseWalerRecognition | None, LooseLineProblem | None]:
    participating_keys = tuple(sorted(
        {key for index in indices for key in _pair_source_keys(pairs[index])}
        | {key for index in indices for track_index in hypotheses[index].eligible_indices
           for key in hypotheses[index].tracks[track_index].source_keys}
    ))
    reliable = [index for index in indices if hypotheses[index].support_count >= 3]
    if reliable:
        maximum = max(hypotheses[index].support_count for index in reliable)
        best = [index for index in reliable if hypotheses[index].support_count == maximum]
        if any(hypotheses[index].pairing_ambiguous for index in best):
            return None, LooseLineProblem(
                "WALER_LOOSE_SYMMETRY_PAIRING_AMBIGUOUS",
                participating_keys,
                "Maximum-cardinality matchings have different supported geometric line sets.",
            )
        method = "loose_line_symmetry"
    else:
        maximum_width = max(pairs[index].width_mm for index in indices)
        best = [index for index in indices
                if abs(pairs[index].width_mm - maximum_width) <= NUMERICAL_GEOMETRY_PRECISION_MM]
        method = "loose_line_widest"
    # Duplicate representations can yield the same rails. Their supported
    # geometry/provenance is normalized, never resolved by a handle tie-break.
    outcomes = {}
    for index in best:
        pair, support = pairs[index], hypotheses[index]
        rails = tuple(sorted((_ordered_line(*pair.first.line), _ordered_line(*pair.second.line))))
        supported = (support.supported_source_keys if method == "loose_line_symmetry"
                     else tuple(sorted(key for track_index, track in enumerate(support.tracks)
                                       if track_index in support.eligible_indices
                                       and any(_same_line(track.line, rail, NUMERICAL_GEOMETRY_PRECISION_MM)
                                              for rail in rails) for key in track.source_keys)))
        result = LooseWalerRecognition(pair, support, method, supported)
        signature = result.outer_rails, supported
        outcomes[signature] = result
    if len(outcomes) != 1:
        return None, LooseLineProblem(
            "WALER_LOOSE_SYMMETRY_AMBIGUOUS" if reliable else "WALER_LOOSE_WIDEST_AMBIGUOUS",
            participating_keys,
            "Equally supported axes." if reliable else "Equal widest pairs have different engineering geometry.",
        )
    return next(iter(outcomes.values())), None


def _assign_details(
    sources: Sequence[LooseLineSource],
    winners: Sequence[LooseWalerRecognition],
    blocked_keys: frozenset[str],
    settings: GeometryTolerances,
) -> tuple[dict[int, tuple[str, ...]], tuple[LooseLineProblem, ...]]:
    """Only after all competitions, propagate existing endpoint connectivity."""
    by_key = {source.key: source for source in sources}
    principal_keys = {key for winner in winners for key in winner.major_source_keys}
    owners: dict[str, set[int]] = {key: set() for key in by_key}
    for index, winner in enumerate(winners):
        for key in winner.major_source_keys:
            owners[key].add(index)
    changed = True
    while changed:
        changed = False
        additions: dict[str, set[int]] = {}
        for source in sources:
            if source.key in principal_keys or source.key in blocked_keys:
                continue
            possible = set()
            for index, winner in enumerate(winners):
                if index in owners[source.key] or not _inside_corridor(source, winner.pair):
                    continue
                if not all(sources_compatible(source, by_key[key]) for key in winner.major_source_keys):
                    continue
                if any(index in source_owners and any(
                    _distance(a, b) <= settings.endpoint_tolerance_mm
                    for a in source.line for b in by_key[key].line)
                    for key, source_owners in owners.items()):
                    possible.add(index)
            if possible:
                additions[source.key] = possible
        for key, possible in additions.items():
            owners[key].update(possible)
            changed = True
    details = {index: tuple(sorted(key for key, owned in owners.items()
                                  if owned == {index} and key not in principal_keys))
               for index in range(len(winners))}
    problems = tuple(LooseLineProblem("WALER_LOOSE_DETAIL_OWNERSHIP_AMBIGUOUS", (key,),
                                      "Source-direct detail evidence belongs to multiple components.")
                     for key, owned in owners.items() if len(owned) > 1)
    return details, problems


def recognize_loose_walers(
    sources: Sequence[LooseLineSource],
    tolerances: GeometryTolerances | None = None,
) -> LooseLineRecognitionResult:
    """Resolve the complete candidate graph before committing any ownership."""
    from dataclasses import replace

    settings = tolerances or GeometryTolerances()
    if len({source.key for source in sources}) != len(sources):
        raise ValueError("Loose LINE source keys must be unique")
    sources = tuple(sorted(sources, key=lambda source: (_ordered_line(*source.line), source.layer,
                                                       source.usage, source.key)))
    measurements = tuple(measure_loose_line_pair(first, second, settings)
                         for index, first in enumerate(sources) for second in sources[index + 1:])
    pairs = tuple(pair for pair in measurements if pair.accepted)
    hypotheses = tuple(match_symmetry_support(sources, pair, settings) for pair in pairs)
    competitions = _competition_sets(pairs)
    winners, problems = [], []
    for indices in competitions:
        winner, problem = _select_component(indices, pairs, hypotheses)
        if winner is not None:
            winners.append(winner)
        if problem is not None:
            problems.append(problem)
    blocked = frozenset(key for problem in problems for key in problem.source_keys)
    details, detail_problems = _assign_details(sources, winners, blocked, settings)
    problems.extend(detail_problems)
    used = {key for index, winner in enumerate(winners)
            for key in (*winner.major_source_keys, *details[index])}
    unassigned = tuple(sorted(source.key for source in sources if source.key not in used))
    principal_lines = frozenset(_ordered_line(*source.line) for source in sources
                                if any(source.key in _pair_source_keys(pair) for pair in pairs))
    competition_facts = tuple(sorted(tuple(sorted({key for index in component
                                                  for key in _pair_source_keys(pairs[index])}))
                                     for component in competitions))
    output = []
    for index, winner in enumerate(winners):
        supported = (frozenset(track.line for track_index, track in enumerate(winner.symmetry.tracks)
                              if track_index in winner.symmetry.supported_sets[0])
                     if winner.method == "loose_line_symmetry" else frozenset(winner.outer_rails))
        ownership = tuple(sorted((str(item.outer_rails), item.major_source_keys) for item in winners))
        detail_ownership = tuple(sorted((str(item.outer_rails), details[i]) for i, item in enumerate(winners)))
        normalized = NormalizedMatchingOutcome(
            supported, winner.outer_rails, ownership, detail_ownership,
            frozenset(_ordered_line(*source.line) for source in sources
                      if source.key in unassigned and _ordered_line(*source.line) in principal_lines),
            competition_facts,
        )
        output.append(replace(winner, detail_source_keys=details[index], normalized_outcome=normalized))
    already_reported = {key for problem in problems for key in problem.source_keys}
    for key in unassigned:
        if key not in already_reported:
            reasons = sorted({measurement.reason for measurement in measurements
                              if key in _pair_source_keys(measurement) and measurement.reason})
            problems.append(LooseLineProblem("WALER_LOOSE_UNPAIRED_SOURCE", (key,),
                                              ", ".join(reasons) or "No second outer rail."))
    return LooseLineRecognitionResult(tuple(sorted(output, key=lambda item: item.outer_rails)),
                                      tuple(problems), measurements, hypotheses,
                                      competitions, unassigned)
