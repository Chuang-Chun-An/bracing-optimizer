"""Pure geometry and screen layout for non-interactive design-zone annotations.

These display groups never define engineering adjacency, ownership or eligibility.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import chain
import math
from typing import Callable, Iterable

from bracing_optimizer.application.design_zone_annotation_projection import (
    MemberKey, Point, ZoneGeometryFact, finite_path,
)

DISPLAY_DIRECTION_TOLERANCE_DEG = 45.0
ANGLE_ROUNDOFF_DEG = 1e-9
ZERO_RANGE_ROUNDOFF_MM = 1e-9


def geometry_direction(member: ZoneGeometryFact) -> float | None:
    path = finite_path(member.points)
    if not path:
        return None
    start, end = sorted((path[0], path[-1]))
    dx, dy = end[0] - start[0], end[1] - start[1]
    if not all(math.isfinite(v) for v in (dx, dy)) or math.hypot(dx, dy) == 0:
        return None
    return math.degrees(math.atan2(dy, dx)) % 180.0


def angle_difference(first: float, second: float) -> float:
    diff = abs(first - second) % 180.0
    return min(diff, 180.0 - diff)


def axial_mean(angles: Iterable[float]) -> float:
    ordered = sorted(angle % 180.0 for angle in angles if math.isfinite(angle))
    if not ordered:
        raise ValueError("No finite direction")
    c = math.fsum(math.cos(math.radians(2 * angle)) for angle in ordered)
    s = math.fsum(math.sin(math.radians(2 * angle)) for angle in ordered)
    if not math.isfinite(c + s) or math.hypot(c, s) <= math.ulp(1.0):
        return ordered[0]
    result = math.degrees(math.atan2(s, c)) / 2.0 % 180.0
    return 0.0 if math.isclose(result, 180.0, abs_tol=ANGLE_ROUNDOFF_DEG) else result


def _axes(angle: float) -> tuple[Point, Point]:
    radians = math.radians(angle)
    u = (math.cos(radians), math.sin(radians))
    return u, (-u[1], u[0])


def _dot(point: Point, axis: Point) -> float:
    return point[0] * axis[0] + point[1] * axis[1]


def _interval(member: ZoneGeometryFact, axis: Point) -> tuple[float, float]:
    values = [_dot(point, axis) for point in member.points]
    return min(values), max(values)


def _geometry_key(member: ZoneGeometryFact) -> tuple:
    return tuple(sorted(member.points)), member.role


@dataclass(frozen=True)
class ZoneDisplayBlock:
    owner_scope: str
    zone_id: str
    zone_name: str
    members: tuple[ZoneGeometryFact, ...]
    supplements: tuple[ZoneGeometryFact, ...]
    order_angle: float
    representative_angle: float
    strut_group: bool

    @property
    def member_keys(self) -> tuple[MemberKey, ...]:
        return tuple(sorted(member.member_key for member in self.members))

    @property
    def key(self) -> tuple:
        return self.owner_scope, self.zone_id, self.member_keys

    @property
    def order_axes(self) -> tuple[Point, Point]:
        u, v = _axes(self.order_angle)
        return (v, u) if self.strut_group else (u, v)

    def visible_points(self) -> tuple[Point, ...]:
        """Clip supplements to the fixed run; they cannot bridge a different zone."""
        points = [p for member in self.members if member.base_visible for p in member.points]
        along, _ = self.order_axes
        low = min(_interval(member, along)[0] for member in self.members)
        high = max(_interval(member, along)[1] for member in self.members)
        for member in self.supplements:
            if not member.base_visible:
                continue
            for start, end in zip(member.points, member.points[1:]):
                points.extend(_clip_to_interval(start, end, along, low, high))
        return tuple(points)


def _clip_to_interval(start: Point, end: Point, axis: Point, low: float, high: float) -> tuple[Point, ...]:
    first, last = _dot(start, axis), _dot(end, axis)
    delta = last - first
    if delta == 0:
        return (start, end) if low <= first <= high else ()
    t0, t1 = sorted(((low - first) / delta, (high - first) / delta))
    t0, t1 = max(0.0, t0), min(1.0, t1)
    if t0 > t1:
        return ()
    return tuple((start[0] + t * (end[0] - start[0]), start[1] + t * (end[1] - start[1])) for t in (t0, t1))


def _direction_groups(members: tuple[ZoneGeometryFact, ...]) -> list[tuple[float, tuple[ZoneGeometryFact, ...]]]:
    by_angle: dict[float, list[ZoneGeometryFact]] = {}
    for member in members:
        by_angle.setdefault(geometry_direction(member), []).append(member)
    angles = sorted(by_angle)
    # The empty arc selects a canonical seam on the undirected 180-degree circle.
    _, start = min((-(angles[(i + 1) % len(angles)] + (180.0 if i == len(angles) - 1 else 0) - angle),
                    angles[(i + 1) % len(angles)]) for i, angle in enumerate(angles))
    angles.sort(key=lambda angle: (angle - start) % 180.0)
    groups: list[list[float]] = []
    for angle in angles:
        if not groups or any(angle_difference(angle, prior) > DISPLAY_DIRECTION_TOLERANCE_DEG + ANGLE_ROUNDOFF_DEG
                             for prior in groups[-1]):
            groups.append([])
        groups[-1].append(angle)
    return [(group[0], tuple(sorted((member for angle in group for member in by_angle[angle]), key=_geometry_key)))
            for group in groups]


def _has_interruption(
    first: ZoneGeometryFact, last: ZoneGeometryFact, others: tuple[ZoneGeometryFact, ...],
    along: Point, across: Point,
) -> bool:
    left = sum(_interval(first, along)) / 2.0
    right = sum(_interval(last, along)) / 2.0
    if left == right:
        return False
    lo = min(_interval(first, across)[0], _interval(last, across)[0])
    hi = max(_interval(first, across)[1], _interval(last, across)[1])
    for other in others:
        t0, t1 = _interval(other, along)
        q0, q1 = _interval(other, across)
        # A spanning boundary member is not a separate intervening row.
        if left < (t0 + t1) / 2.0 < right and left <= t0 and t1 <= right and q0 <= hi and q1 >= lo:
            return True
    return False


def build_zone_blocks(facts: Iterable[ZoneGeometryFact]) -> tuple[ZoneDisplayBlock, ...]:
    """Geometry-first partition. IDs, visibility and screen state never split runs."""
    valid = tuple(fact for fact in facts if geometry_direction(fact) is not None)
    buckets: dict[tuple[str, str], list[ZoneGeometryFact]] = {}
    for fact in valid:
        buckets.setdefault((fact.owner_scope, fact.zone_id), []).append(fact)
    blocks = []
    for (scope, zone_id), zone in sorted(buckets.items()):
        struts = tuple(member for member in zone if member.role == "strut")
        primary = struts or tuple(zone)
        supplements = tuple(member for member in zone if member.role != "strut") if struts else ()
        others = tuple(member for member in valid if member.owner_scope == scope and member.zone_id != zone_id)
        for order_angle, group in _direction_groups(primary):
            u, v = _axes(order_angle)
            along, across = (v, u) if struts else (u, v)
            ordered = sorted(group, key=lambda member: (sum(_interval(member, along)) / 2.0, _geometry_key(member)))
            runs: list[list[ZoneGeometryFact]] = [[]]
            for member in ordered:
                if runs[-1] and _has_interruption(runs[-1][-1], member, others, along, across):
                    runs.append([])
                runs[-1].append(member)
            representative = axial_mean(geometry_direction(member) for member in group)
            blocks.extend(ZoneDisplayBlock(scope, zone_id, group[0].zone_name, tuple(run), supplements,
                                           order_angle, representative, bool(struts)) for run in runs)
    return tuple(blocks)


ANNOTATION_OFFSET_PX = 24.0
ANNOTATION_LANE_STEP_PX = 20.0
ANNOTATION_LANE_COUNT = 6
ANNOTATION_TEXT_GAP_PX = 6.0
ANNOTATION_TICK_PX = 6.0
ANNOTATION_FONT_SIZE = 10.0
ANNOTATION_MIN_SPAN_PX = 12.0
Rect = tuple[float, float, float, float]
Segment = tuple[Point, Point]
OBSTACLE_INDEX_LEAF_SIZE = 16


@dataclass(frozen=True)
class ZoneAnnotationLayout:
    block_key: tuple
    text: str
    text_center: Point
    angle: float
    segments: tuple[Segment, ...]
    text_bounds: Rect
    bounds: Rect


def _bounds(points: Iterable[Point]) -> Rect:
    points = tuple(points)
    return min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)


def _area(rect: Rect) -> float:
    return max(0.0, rect[2] - rect[0]) * max(0.0, rect[3] - rect[1])


def _overlap(first: Rect, second: Rect) -> float:
    return _area((max(first[0], second[0]), max(first[1], second[1]),
                  min(first[2], second[2]), min(first[3], second[3])))


class _ObstacleIndex:
    """Per-layout rectangle tree; preserve input order when summing overlaps."""

    def __init__(self, rectangles: Iterable[Rect]) -> None:
        self._root = self._build(tuple(enumerate(rectangles)))
        self._appended: list[Rect] = []

    def append(self, rectangle: Rect) -> None:
        self._appended.append(rectangle)

    @classmethod
    def _build(cls, entries: tuple):
        if not entries:
            return None
        bounds = (min(rect[0] for _, rect in entries), min(rect[1] for _, rect in entries),
                  max(rect[2] for _, rect in entries), max(rect[3] for _, rect in entries))
        if len(entries) <= OBSTACLE_INDEX_LEAF_SIZE:
            return bounds, entries, None, None
        axis = 0 if bounds[2] - bounds[0] >= bounds[3] - bounds[1] else 1
        ordered = tuple(sorted(entries, key=lambda entry: entry[1][axis] + entry[1][axis + 2]))
        middle = len(ordered) // 2
        return bounds, (), cls._build(ordered[:middle]), cls._build(ordered[middle:])

    def overlap_area(self, rectangle: Rect) -> float:
        hits = []

        def visit(node) -> None:
            if node is None:
                return
            bounds, entries, left, right = node
            if (rectangle[2] <= bounds[0] or rectangle[0] >= bounds[2]
                    or rectangle[3] <= bounds[1] or rectangle[1] >= bounds[3]):
                return
            for index, other in entries:
                if (rectangle[2] > other[0] and rectangle[0] < other[2]
                        and rectangle[3] > other[1] and rectangle[1] < other[3]):
                    hits.append((index, other))
            visit(left)
            visit(right)

        visit(self._root)
        # Duplicate rectangles still contribute separately. Keep the original
        # accumulation order so close candidate scores retain their tie-breaks.
        ordered = (other for _, other in sorted(hits))
        return sum(_overlap(rectangle, other) for other in chain(ordered, self._appended))


def _screen_axis(transform: Callable[[Point], Point], angle: float) -> Point:
    axis, _ = _axes(angle)
    start, end = transform((0., 0.)), transform(axis)
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 0 else axis


def _candidate_layout(
    block: ZoneDisplayBlock, along: Point, low: float, high: float, outer: float,
    text_size: Point, dpi_scale: float,
) -> ZoneAnnotationLayout:
    normal = (-along[1], along[0])
    def at(t: float, q: float = outer) -> Point:
        return along[0] * t + normal[0] * q, along[1] * t + normal[1] * q
    center = (low + high) / 2.0
    half_width, half_height = text_size[0] / 2.0, text_size[1] / 2.0
    text_bounds = _bounds(at(center + t, outer + q) for t in (-half_width, half_width) for q in (-half_height, half_height))
    gap = half_width + ANNOTATION_TEXT_GAP_PX * dpi_scale
    segments: list[Segment] = []
    if low < center - gap:
        segments.append((at(low), at(center - gap)))
    if center + gap < high:
        segments.append((at(center + gap), at(high)))
    tick = ANNOTATION_TICK_PX * dpi_scale / 2.0
    segments.extend((at(t, outer - tick), at(t, outer + tick)) for t in (low, high))
    points = [p for segment in segments for p in segment]
    bounds = _bounds((*points, (text_bounds[0], text_bounds[1]), (text_bounds[2], text_bounds[3])))
    angle = (math.degrees(math.atan2(along[1], along[0])) + 90.0) % 180.0 - 90.0
    if angle == -90.0:
        angle = 90.0
    return ZoneAnnotationLayout(block.key, block.zone_name, at(center), angle, tuple(segments), text_bounds, bounds)


def layout_zone_annotations(
    blocks: Iterable[ZoneDisplayBlock], *, transform: Callable[[Point], Point], drawable: Rect,
    measure_text: Callable[[str], Point], geometry_points: Iterable[Point] = (),
    text_obstacles: Iterable[Rect] = (), geometry_obstacles: Iterable[Rect] = (), dpi_scale: float = 1.0,
) -> tuple[ZoneAnnotationLayout, ...]:
    """Arrange fixed world blocks in logical-pixel lanes; never change membership.

    Screen coordinates may be Y-up or Y-down. Native adapters translate angles.
    """
    blocks = tuple(blocks)
    world_geometry = tuple(geometry_points) or tuple(p for block in blocks for p in block.visible_points())
    if not world_geometry:
        return ()
    screen_geometry = tuple(transform(p) for p in world_geometry)
    occupied = _ObstacleIndex(text_obstacles)
    geometry_index = _ObstacleIndex(geometry_obstacles)
    layouts = []
    for block in sorted(blocks, key=lambda b: b.key):
        world_points = block.visible_points()
        if not world_points:
            continue
        angle = block.representative_angle + (90.0 if block.strut_group else 0.0)
        world_axis, _ = _axes(angle)
        world_span = [_dot(p, world_axis) for p in world_points]
        # A single row has no range across the struts. Use its own axis before
        # screen transforms, so zoom cannot change this fallback direction.
        if math.isclose(min(world_span), max(world_span), rel_tol=0., abs_tol=ZERO_RANGE_ROUNDOFF_MM):
            angle = block.representative_angle
        points = tuple(transform(p) for p in world_points)
        along = _screen_axis(transform, angle)
        normal = (-along[1], along[0])
        low, high = min(_dot(p, along) for p in points), max(_dot(p, along) for p in points)
        if high - low < ANNOTATION_MIN_SPAN_PX * dpi_scale:
            # Only the screen marker has minimum size; world geometry is untouched.
            center = (low + high) / 2.0
            low, high = center - ANNOTATION_MIN_SPAN_PX * dpi_scale / 2, center + ANNOTATION_MIN_SPAN_PX * dpi_scale / 2
        q0, q1 = min(_dot(p, normal) for p in screen_geometry), max(_dot(p, normal) for p in screen_geometry)
        text_size = measure_text(block.zone_name)
        block_q = sum(_dot(p, normal) for p in points) / len(points)
        sides = sorted((-1, 1), key=lambda side: (abs(block_q - (q0 if side < 0 else q1)), side))
        candidates = []
        for side_index, side in enumerate(sides):
            for lane in range(ANNOTATION_LANE_COUNT):
                distance = (ANNOTATION_OFFSET_PX + lane * ANNOTATION_LANE_STEP_PX) * dpi_scale
                outer = (q0 if side < 0 else q1) + side * distance
                layout = _candidate_layout(block, along, low, high, outer, text_size, dpi_scale)
                rank = (_area(layout.bounds) - _overlap(layout.bounds, drawable),
                        occupied.overlap_area(layout.text_bounds),
                        geometry_index.overlap_area(layout.bounds), distance, side_index, lane)
                candidates.append((rank, layout))
        _, chosen = min(candidates, key=lambda item: item[0])
        layouts.append(chosen)
        occupied.append(chosen.bounds)
    return tuple(layouts)


def annotation_padding(layouts: Iterable[ZoneAnnotationLayout], drawable: Rect) -> tuple[float, float, float, float]:
    """Return left/bottom/right/top overflow for a single bounded fit adjustment."""
    boxes = [layout.bounds for layout in layouts]
    if not boxes:
        return 0., 0., 0., 0.
    return (max(0., drawable[0] - min(b[0] for b in boxes)), max(0., drawable[1] - min(b[1] for b in boxes)),
            max(0., max(b[2] for b in boxes) - drawable[2]), max(0., max(b[3] for b in boxes) - drawable[3]))


def annotation_fit_drawable(drawable: Rect, blocks: Iterable[ZoneDisplayBlock],
                            measure_text: Callable[[str], Point], dpi_scale: float) -> Rect:
    """Let the first fit measure exterior candidates before imposing clipping.

    Otherwise a currently clipped free lane loses to an in-bounds collision,
    and the fit never learns that the free lane needs additional space.
    """
    text_extent = max((max(measure_text(b.zone_name)) for b in blocks), default=0.)
    padding = text_extent + (ANNOTATION_OFFSET_PX + ANNOTATION_LANE_COUNT * ANNOTATION_LANE_STEP_PX) * dpi_scale
    return drawable[0]-padding, drawable[1]-padding, drawable[2]+padding, drawable[3]+padding


def annotation_fit_bounds(
    base_bounds: Rect, drawable: Rect, layouts: Iterable[ZoneAnnotationLayout], *,
    dpi_scale: float = 1.0, y_down: bool = False,
) -> Rect:
    """One fit adjustment from geometry-only bounds, never previous annotation fit.

    Bounds are (min_x, min_y, max_x, max_y). Adapters re-layout once afterward.
    """
    padding = annotation_padding(layouts, drawable)
    if not any(padding):
        return base_bounds
    left, bottom, right, top = (p + ANNOTATION_TEXT_GAP_PX * dpi_scale for p in padding)
    # Keep both exterior sides usable. Matplotlib's automatic legend can move
    # between the two native draws as geometry is fitted; reserving only the
    # initially chosen side would leave no in-bounds alternative afterward.
    left = right = max(left, right)
    bottom = top = max(bottom, top)
    width, height = max(1., drawable[2] - drawable[0]), max(1., drawable[3] - drawable[1])
    # An arbitrarily long name may not fit; retain finite usable geometry space.
    span_x = (base_bounds[2] - base_bounds[0]) * width / max(width * .1, width - left - right)
    span_y = (base_bounds[3] - base_bounds[1]) * height / max(height * .1, height - bottom - top)
    if y_down:
        bottom, top = top, bottom
    return (base_bounds[0] - span_x * left / width, base_bounds[1] - span_y * bottom / height,
            base_bounds[2] + span_x * right / width, base_bounds[3] + span_y * top / height)
