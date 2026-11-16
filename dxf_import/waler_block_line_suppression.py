"""Pure, numerical-only evidence for duplicate block boundary LINEs.

These facts are local to one recognition pass.  They do not own members,
elevations, exclusions, or persistence decisions.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

from .geometry import Point, _distance, _dot, _vector
from .waler_contact_face import NUMERICAL_GEOMETRY_PRECISION_MM, WalerEnvelopeFacts

Segment = tuple[Point, Point]
EPSILON = NUMERICAL_GEOMETRY_PRECISION_MM
AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY = "AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY"


def _finite(points: Sequence[Point]) -> bool:
    return all(math.isfinite(value) for point in points for value in point)


def _cross(a: Point, b: Point) -> float:
    return a[0] * b[1] - a[1] * b[0]


def _distance_to_segment(point: Point, segment: Segment) -> float:
    # Work in local vectors; projecting back into a large WCS loses precision.
    direction = _vector(*segment)
    delta = _vector(segment[0], point)
    squared = _dot(direction, direction)
    t = max(0.0, min(1.0, _dot(delta, direction) / squared)) if squared else 0.0
    return math.hypot(delta[0] - t * direction[0], delta[1] - t * direction[1])


def segments_equivalent(first: Segment, second: Segment) -> bool:
    """Compare complete finite segments, permitting reversal and only 1e-6 mm."""
    if not _finite((*first, *second)):
        return False
    endpoints = min(
        max(_distance(first[0], second[0]), _distance(first[1], second[1])),
        max(_distance(first[0], second[1]), _distance(first[1], second[0])),
    )
    return endpoints <= EPSILON and all(
        _distance_to_segment(point, other) <= EPSILON
        for segment, other in ((first, second), (second, first))
        for point in segment
    )


def _intersection_parameters(first: Segment, second: Segment) -> tuple[float, ...]:
    direction, edge = _vector(*first), _vector(*second)
    delta = _vector(first[0], second[0])
    denominator = _cross(direction, edge)
    if denominator:
        t, u = _cross(delta, edge) / denominator, _cross(delta, direction) / denominator
        return (t,) if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0 else ()
    squared = _dot(direction, direction)
    if not squared:
        return ()
    # Include projected vertices for collinear boundary overlaps as well.
    return tuple(t for point in second
                 if 0.0 <= (t := _dot(_vector(first[0], point), direction) / squared) <= 1.0)


def _edges(polygon: Sequence[Point]) -> tuple[Segment, ...]:
    return tuple(zip(polygon, (*polygon[1:], polygon[0])))


def _point_inside(point: Point, polygon: Sequence[Point]) -> bool:
    inside = False
    for start, end in _edges(polygon):
        if _distance_to_segment(point, (start, end)) <= EPSILON:
            return True
        a, b = _vector(point, start), _vector(point, end)
        if (a[1] > 0.0) != (b[1] > 0.0):
            if a[0] + (b[0] - a[0]) * (-a[1]) / (b[1] - a[1]) > 0.0:
                inside = not inside
    return inside


def contains_segment(polygon: Sequence[Point], segment: Segment) -> bool:
    """Cover the whole segment, including the boundary, even for concave regions."""
    if len(polygon) < 3 or not _finite((*polygon, *segment)):
        return False
    if not all(_point_inside(point, polygon) for point in segment):
        return False
    parameters = sorted({0.0, 1.0, *(t for edge in _edges(polygon)
                                    for t in _intersection_parameters(segment, edge))})
    direction = _vector(*segment)
    return all(_point_inside((segment[0][0] + (a + b) / 2 * direction[0],
                              segment[0][1] + (a + b) / 2 * direction[1]), polygon)
               for a, b in zip(parameters, parameters[1:]))


def _valid_polygon(polygon: Sequence[Point]) -> bool:
    if not _finite(polygon) or len(polygon) < 3:
        return False
    edges = _edges(polygon)
    if any(_distance(*edge) <= EPSILON for edge in edges):
        return False
    local = tuple(_vector(polygon[0], point) for point in polygon)
    if abs(sum(_cross(a, b) for a, b in _edges(local))) <= EPSILON ** 2:
        return False
    for i, first in enumerate(edges):
        for j, second in enumerate(edges[i + 1:], i + 1):
            if j == i + 1 or (i == 0 and j == len(edges) - 1):
                continue
            if (_cross(_vector(*first), _vector(*second))
                    and _intersection_parameters(first, second)):
                return False
            if any(_distance_to_segment(point, other) <= EPSILON
                   for segment, other in ((first, second), (second, first)) for point in segment):
                return False
    return True


def _source_covers(segment: Segment, source_segments: Sequence[Segment]) -> bool:
    """Verify an already confirmed edge has actual, gap-free source support.

    This does not create or merge edges.  In particular, topology closures and
    fragments separated by recognition tolerances cannot fill physical gaps.
    """
    direction = _vector(*segment)
    length = math.hypot(*direction)
    if length <= EPSILON:
        return False
    unit = direction[0] / length, direction[1] / length
    intervals = []
    for source in source_segments:
        if not _finite(source):
            continue
        offsets = tuple(_vector(segment[0], point) for point in source)
        if any(abs(_cross(offset, unit)) > EPSILON for offset in offsets):
            continue
        lower, upper = sorted(_dot(offset, unit) for offset in offsets)
        if upper >= -EPSILON and lower <= length + EPSILON:
            intervals.append((lower, upper))
    covered = 0.0
    for lower, upper in sorted(intervals):
        if lower > covered + EPSILON:
            break
        covered = max(covered, upper)
        if covered >= length - EPSILON:
            return True
    return False


@dataclass(frozen=True)
class WalerBlockRegion:
    component_key: str
    source_handles: tuple[str, ...]
    polygon: tuple[Point, ...]
    boundaries: tuple[Segment, ...]

    def matching_boundaries(self, line: Segment) -> tuple[Segment, ...]:
        if not contains_segment(self.polygon, line):
            return ()
        return tuple(edge for edge in self.boundaries if segments_equivalent(line, edge))

    def boundary_identity(self, boundary: Segment) -> str:
        return f"{self.component_key}:boundary:{boundary!r}"


def build_waler_block_region(
    facts: Sequence[WalerEnvelopeFacts], source_segments: Sequence[Segment],
) -> WalerBlockRegion | None:
    """Freeze one reliable source envelope; never infer width from materials."""
    if len(facts) != 1 or not facts[0].has_physical_envelope:
        return None
    fact = facts[0]
    if not math.isfinite(fact.source_width) or fact.source_width <= EPSILON:
        return None
    direction = _vector(*fact.provisional_axis)
    if not _finite(fact.provisional_axis) or math.hypot(*direction) <= EPSILON:
        return None
    faces = tuple(tuple(sorted(face, key=lambda p: _dot(_vector(fact.provisional_axis[0], p), direction)))
                  for face in fact.outer_faces)
    polygon = (faces[0][0], faces[0][1], faces[1][1], faces[1][0])
    if not _valid_polygon(polygon):
        return None
    boundaries = tuple(sorted({tuple(sorted(edge)) for edge in _edges(polygon)
                               if _source_covers(edge, source_segments)}))
    return WalerBlockRegion(fact.component_key, fact.source_handles, polygon, boundaries)
