"""Source-faithful finite polygons for CornerBrace end-plate evidence.

This module has no recognition tolerances: equality is numerical only.  All
graph edges keep their original finite segment provenance.  General cycles
are geometry indexes, never plate candidates until terminal anchoring.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import struct
from typing import Callable, Sequence

from .geometry import Point
from .corner_brace_recognition import CornerBraceSourceSegment


SOURCE_PRECISION_MM = 1e-6
# Negative prefilter only: two finite segments whose XY boxes are farther apart
# than this cannot share a point within SOURCE_PRECISION_MM (1e-6 mm), even with
# binary64 rounding at ~1e6 mm coordinates (< 1e-9 mm). Skipped pairs are exactly
# those for which finite_junctions/point_on_segment would find nothing. Derived
# from SOURCE_PRECISION_MM; not tuned from any drawing or measurement.
_JUNCTION_PREFILTER_MARGIN_MM = 1.0
Line = tuple[Point, Point]
JunctionQuery = Callable[[Line, Line], tuple[Point, ...]]


def distance(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def station(point: Point, line: Line) -> float:
    a, b = line
    dx, dy = b[0] - a[0], b[1] - a[1]
    squared = dx * dx + dy * dy
    return ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / squared if squared else 0.0


def interpolate(line: Line, value: float) -> Point:
    a, b = line
    return a[0] + (b[0] - a[0]) * value, a[1] + (b[1] - a[1]) * value


def point_on_segment(point: Point, line: Line) -> bool:
    return distance(point, interpolate(line, min(1.0, max(0.0, station(point, line))))) <= SOURCE_PRECISION_MM


def supporting_distance(point: Point, line: Line) -> float:
    return distance(point, interpolate(line, station(point, line)))


def finite_junctions(first: Line, second: Line) -> tuple[Point, ...]:
    """Finite intersections, overlaps and numerically equal source endpoints."""

    found = {p for p in (*first, *second) if point_on_segment(p, first) and point_on_segment(p, second)}
    a, b = first
    c, d = second
    rx, ry = b[0] - a[0], b[1] - a[1]
    sx, sy = d[0] - c[0], d[1] - c[1]
    denominator = rx * sy - ry * sx
    if denominator:
        t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / denominator
        u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / denominator
        # Infinite-line intersections outside either finite interval confer no
        # authority. Near-equal endpoints were handled above, without extension.
        if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
            point = interpolate(first, t)
            if point_on_segment(point, second):
                found.add(point)
    return tuple(sorted(found))


# Immutable code bindings, not computed evidence or a persistent cache.
_JUNCTION_DEPENDENCIES = (finite_junctions, point_on_segment, distance, station, interpolate, math.hypot)


class _RootJunctionMemo:
    """Private, synchronous evidence owned by one ownership assessment.

    Only built-in finite binary64 tuples enter the table. Caller evidence and
    provenance never enter it; all other inputs keep the original semantics.
    """

    def __init__(self, ownership_alias: Callable[[], JunctionQuery]) -> None:
        self._ownership_alias = ownership_alias
        self._precision = SOURCE_PRECISION_MM
        self._entries: dict[bytes, tuple[Point, ...]] = {}
        self._enabled = type(self._precision) is float and math.isfinite(self._precision)
        self._enabled = self._enabled and self._context_valid()

    def _context_valid(self) -> bool:
        return (
            (finite_junctions, point_on_segment, distance, station, interpolate, math.hypot) == _JUNCTION_DEPENDENCIES
            and self._ownership_alias() is _JUNCTION_DEPENDENCIES[0]
            and type(SOURCE_PRECISION_MM) is float
            and struct.pack('>d', SOURCE_PRECISION_MM) == struct.pack('>d', self._precision)
        )

    def __enter__(self) -> _RootJunctionMemo:
        return self

    def __exit__(self, *_exception: object) -> None:
        self._entries.clear()
        self._enabled = False

    def __call__(self, first: Line, second: Line) -> tuple[Point, ...]:
        return self._query(first, second, finite_junctions)

    def ownership(self, first: Line, second: Line) -> tuple[Point, ...]:
        return self._query(first, second, self._ownership_alias())

    def _query(self, first: Line, second: Line, original: JunctionQuery) -> tuple[Point, ...]:
        if not self._enabled:
            return original(first, second)
        if not self._context_valid():
            self.__exit__()
            return original(first, second)
        for line in (first, second):
            if type(line) is not tuple or len(line) != 2:
                self.__exit__()
                return original(first, second)
            for point in line:
                if (type(point) is not tuple or len(point) != 2
                        or any(type(v) is not float or not math.isfinite(v) for v in point)):
                    self.__exit__()
                    return original(first, second)
        key = struct.pack('>9d', self._precision, *first[0], *first[1], *second[0], *second[1])
        result = self._entries.get(key)
        if result is not None:  # Empty tuple is a successful hit, too.
            return result
        result = original(first, second)  # Exceptions propagate and never enter the table.
        if self._context_valid():
            self._entries[key] = result
        else:
            self.__exit__()
        return result


def polygon_edges(polygon: tuple[Point, ...]) -> tuple[Line, ...]:
    return tuple(zip(polygon, (*polygon[1:], polygon[0])))


def point_in_polygon(point: Point, polygon: tuple[Point, ...]) -> bool:
    """Closed polygonal region, including its numerically equal boundary."""

    edges = polygon_edges(polygon)
    if any(point_on_segment(point, edge) for edge in edges):
        return True
    return _point_in_interior(point, edges)


def _point_in_interior(point: Point, edges: tuple[Line, ...]) -> bool:
    x, y = point
    inside = False
    for (ax, ay), (bx, by) in edges:
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
    return inside


def polygon_line_parts(
    line: Line, polygon: tuple[Point, ...], *, junction_query: JunctionQuery | None = None,
) -> tuple[tuple[Line, bool], ...]:
    """Classify every interval cut by actual finite boundary intersections.

    Testing a midpoint is sufficient *within each resulting open interval*;
    neither endpoints-only nor a single midpoint can prove whole containment.
    """

    query = finite_junctions if junction_query is None else junction_query
    values = {0.0, 1.0}
    for edge in polygon_edges(polygon):
        values.update(min(1.0, max(0.0, station(p, line))) for p in query(line, edge))
    ordered = sorted(values)
    return tuple(
        (
            (interpolate(line, a), interpolate(line, b)),
            any(all(point_on_segment(interpolate(line, t), edge) for t in (a, b)) for edge in polygon_edges(polygon))
            or _point_in_interior(interpolate(line, (a + b) / 2.0), polygon_edges(polygon)),
        )
        for a, b in zip(ordered, ordered[1:]) if b > a
    )


def polygon_contains_line(
    polygon: tuple[Point, ...], line: Line, *, junction_query: JunctionQuery | None = None,
) -> bool:
    return (
        all(point_in_polygon(p, polygon) for p in line)
        and all(inside for _part, inside in polygon_line_parts(line, polygon, junction_query=junction_query))
    )


def _canonical_polygon(points: tuple[Point, ...]) -> tuple[Point, ...]:
    simplified = list(points)
    changed = True
    while changed and len(simplified) > 3:
        changed = False
        for i, point in enumerate(simplified):
            if point_on_segment(point, (simplified[i - 1], simplified[(i + 1) % len(simplified)])):
                del simplified[i]
                changed = True
                break
    variants = []
    for direction in (simplified, list(reversed(simplified))):
        index = min(range(len(direction)), key=direction.__getitem__)
        variants.append(tuple(direction[index:] + direction[:index]))
    return min(variants)


def _simple_polygon(polygon: tuple[Point, ...], *, junction_query: JunctionQuery | None = None) -> bool:
    query = finite_junctions if junction_query is None else junction_query
    edges = polygon_edges(polygon)
    for i, first in enumerate(edges):
        for j in range(i + 1, len(edges)):
            if j == i + 1 or (i == 0 and j == len(edges) - 1):
                continue
            if query(first, edges[j]):
                return False
    return True


@dataclass(frozen=True)
class FiniteEdgeSupport:
    line: Line
    segment_ids: tuple[str, ...]


@dataclass(frozen=True)
class SourceContour:
    polygon: tuple[Point, ...]
    edge_support: tuple[FiniteEdgeSupport, ...]


@dataclass(frozen=True)
class FiniteSourceGraph:
    nodes: tuple[Point, ...]
    edges: tuple[FiniteEdgeSupport, ...]
    contours: tuple[SourceContour, ...]
    ambiguous_coordinates: tuple[Point, ...] = ()


def _numerical_nodes(points: set[Point]) -> tuple[tuple[Point, ...], dict[Point, int], set[int]]:
    """Only merge complete numerical equivalence components; never chain gaps."""

    remaining = set(points)
    nodes: list[Point] = []
    mapping: dict[Point, int] = {}
    unsafe: set[int] = set()
    while remaining:
        seed = min(remaining)
        remaining.remove(seed)
        cluster = {seed}
        pending = [seed]
        while pending:
            current = pending.pop()
            close = {p for p in remaining if distance(p, current) <= SOURCE_PRECISION_MM}
            remaining.difference_update(close)
            cluster.update(close)
            pending.extend(sorted(close))
        if any(distance(a, b) > SOURCE_PRECISION_MM for a in cluster for b in cluster):
            # No arbitrary partition can turn a non-transitive proximity chain
            # into equality. Cycles through it remain unproved.
            for point in sorted(cluster):
                mapping[point] = len(nodes)
                unsafe.add(len(nodes))
                nodes.append(point)
        else:
            index = len(nodes)
            nodes.append(min(cluster))
            mapping.update((point, index) for point in cluster)
    return tuple(nodes), mapping, unsafe


def _cycle_blocks(adjacency: dict[int, set[int]]) -> tuple[dict[int, set[int]], ...]:
    """Biconnected blocks: every simple cycle lies wholly in one block."""

    discovery: dict[int, int] = {}
    low: dict[int, int] = {}
    parent: dict[int, int] = {}
    edge_stack: list[tuple[int, int]] = []
    blocks = []
    for seed in sorted(adjacency):
        if seed in discovery:
            continue
        discovery[seed] = low[seed] = len(discovery)
        stack = [(seed, iter(sorted(adjacency[seed])))]
        while stack:
            node, neighbours = stack[-1]
            other = next(neighbours, None)
            if other is None:
                stack.pop()
                if node not in parent:
                    continue
                previous = parent[node]
                low[previous] = min(low[previous], low[node])
                if low[node] >= discovery[previous]:
                    edges = []
                    while edge_stack:
                        edge = edge_stack.pop()
                        edges.append(edge)
                        if edge == (previous, node):
                            break
                    if len(edges) >= 3:
                        block: dict[int, set[int]] = {}
                        for a, b in edges:
                            block.setdefault(a, set()).add(b)
                            block.setdefault(b, set()).add(a)
                        blocks.append(block)
            elif other not in discovery:
                parent[other] = node
                discovery[other] = low[other] = len(discovery)
                edge_stack.append((node, other))
                stack.append((other, iter(sorted(adjacency[other]))))
            elif other != parent.get(node) and discovery[other] < discovery[node]:
                low[node] = min(low[node], discovery[other])
                edge_stack.append((node, other))
    return tuple(blocks)


def _prefilter_box(line: Line) -> tuple[float, float, float, float]:
    (x1, y1), (x2, y2) = line
    return min(x1, x2), max(x1, x2), min(y1, y2), max(y1, y2)


def _boxes_separated(first: tuple[float, float, float, float],
                     second: tuple[float, float, float, float]) -> bool:
    """True only when the boxes are certainly farther apart than the margin.

    NaN comparisons are False, so non-finite input is never skipped here.
    """
    margin = _JUNCTION_PREFILTER_MARGIN_MM
    return (first[1] + margin < second[0] or second[1] + margin < first[0]
            or first[3] + margin < second[2] or second[3] + margin < first[2])


def _point_near_box(point: Point, box: tuple[float, float, float, float]) -> bool:
    """False only when the point is certainly outside the margin-expanded box."""
    margin = _JUNCTION_PREFILTER_MARGIN_MM
    x, y = point
    return not (x < box[0] - margin or x > box[1] + margin
                or y < box[2] - margin or y > box[3] + margin)


def build_finite_source_graph(
    sources: Sequence[CornerBraceSourceSegment], *, junction_query: JunctionQuery | None = None,
) -> FiniteSourceGraph:
    """Enumerate all simple bounded source cycles, retaining edge coverage.

    Duplicates are normalized before intersection work. The undirected 2-core
    prunes dangling lines only from cycle traversal, never from raw geometry.
    No candidate cap, face-size rule, or shape template is used.
    """

    query = finite_junctions if junction_query is None else junction_query
    grouped: dict[Line, set[str]] = {}
    for source in sources:
        if distance(*source.line) > SOURCE_PRECISION_MM:
            grouped.setdefault(tuple(sorted(source.line)), set()).add(source.id)
    lines = tuple(sorted(grouped))
    split_points = [set(line) for line in lines]
    boxes = tuple(_prefilter_box(line) for line in lines)
    for i, first in enumerate(lines):
        for j in range(i + 1, len(lines)):
            if _boxes_separated(boxes[i], boxes[j]):
                continue
            junctions = query(first, lines[j])
            split_points[i].update(junctions)
            split_points[j].update(junctions)
    all_points = set().union(*split_points) if split_points else set()
    nodes, mapping, unsafe = _numerical_nodes(all_points)
    supports: dict[tuple[int, int], set[str]] = {}
    for line, points, box in zip(lines, split_points, boxes):
        # Split *every* overlapping source at the same canonical nodes. Without
        # this, numerically duplicate LINEs can leave overlapping long/short
        # graph chords and exponentially many representations of one boundary.
        indices = sorted(
            {mapping[p] for p in points} | {i for i, point in enumerate(nodes)
                                             if _point_near_box(point, box) and point_on_segment(point, line)},
            key=lambda i: station(nodes[i], line),
        )
        for a, b in zip(indices, indices[1:]):
            if a != b and distance(nodes[a], nodes[b]) > SOURCE_PRECISION_MM:
                supports.setdefault(tuple(sorted((a, b))), set()).update(grouped[line])
    edge_map = {
        pair: FiniteEdgeSupport((nodes[pair[0]], nodes[pair[1]]), tuple(sorted(ids)))
        for pair, ids in supports.items()
    }
    adjacency: dict[int, set[int]] = {}
    for a, b in edge_map:
        if a not in unsafe and b not in unsafe:
            adjacency.setdefault(a, set()).add(b)
            adjacency.setdefault(b, set()).add(a)
    pending = [i for i, neighbours in adjacency.items() if len(neighbours) < 2]
    while pending:
        vertex = pending.pop()
        for neighbour in adjacency.pop(vertex, set()):
            adjacency[neighbour].discard(vertex)
            if len(adjacency[neighbour]) < 2:
                pending.append(neighbour)
    contours: dict[tuple[Point, ...], SourceContour] = {}
    for block in _cycle_blocks(adjacency):
        for seed in sorted(block):
            # Iterative traversal avoids a recursion limit on long polylines.
            stack = [(seed, (seed,), frozenset({seed}))]
            while stack:
                current, path, occupied = stack.pop()
                for other in sorted(block[current]):
                    if other == seed and len(path) >= 3:
                        if path[1] > path[-1]:
                            continue  # Same unoriented cycle, opposite traversal.
                        polygon = _canonical_polygon(tuple(nodes[i] for i in path))
                        if not _simple_polygon(polygon, junction_query=junction_query):
                            continue
                        origin = polygon[0]
                        area = abs(sum(
                            (a[0] - origin[0]) * (b[1] - origin[1])
                            - (b[0] - origin[0]) * (a[1] - origin[1])
                            for a, b in polygon_edges(polygon)
                        )) / 2.0
                        if area <= SOURCE_PRECISION_MM ** 2:
                            continue
                        edges = tuple(edge_map[tuple(sorted(pair))] for pair in zip(path, (*path[1:], seed)))
                        contours[polygon] = SourceContour(polygon, tuple(sorted(edges, key=lambda e: e.line)))
                    elif other > seed and other not in occupied:
                        stack.append((other, (*path, other), occupied | {other}))
    return FiniteSourceGraph(
        nodes, tuple(edge_map[p] for p in sorted(edge_map)),
        tuple(contours[p] for p in sorted(contours)), tuple(nodes[i] for i in sorted(unsafe)),
    )
