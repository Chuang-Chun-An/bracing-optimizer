"""Existing same-role planar duplicate policy, shared by DXF and Project."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class MemberDuplicatePolicy:
    parallel_angle_tolerance_deg: float = 2.0
    duplicate_tolerance_mm: float = 50.0
    endpoint_tolerance_mm: float = 50.0


DEFAULT_MEMBER_DUPLICATE_POLICY = MemberDuplicatePolicy()
Point = tuple[float, float]
Segment = tuple[Point, Point]


def lines_duplicate(first: Segment, second: Segment,
                    policy: MemberDuplicatePolicy = DEFAULT_MEMBER_DUPLICATE_POLICY) -> bool:
    def distance(first_point: Point, second_point: Point) -> float:
        return math.hypot(first_point[0] - second_point[0], first_point[1] - second_point[1])

    lengths = tuple(distance(*line) for line in (first, second))
    if min(lengths) <= 1e-12:
        return False
    axes = tuple(tuple((line[1][i] - line[0][i]) / length for i in (0, 1))
                 for line, length in zip((first, second), lengths))
    dot = lambda a, b: a[0] * b[0] + a[1] * b[1]
    angle = math.degrees(math.acos(max(-1., min(1., abs(dot(*axes))))))
    if angle > policy.parallel_angle_tolerance_deg:
        return False
    direct = max(distance(first[0], second[0]), distance(first[1], second[1]))
    reverse = max(distance(first[0], second[1]), distance(first[1], second[0]))
    if min(direct, reverse) <= policy.duplicate_tolerance_mm:
        return True

    def segment_distance(point: Point, line: Segment) -> float:
        direction = (line[1][0] - line[0][0], line[1][1] - line[0][1])
        length_sq = dot(direction, direction)
        if length_sq <= 1e-20:
            return distance(point, line[0])
        ratio = dot((point[0] - line[0][0], point[1] - line[0][1]), direction) / length_sq
        ratio = max(0., min(1., ratio))
        nearest = (line[0][0] + ratio * direction[0], line[0][1] + ratio * direction[1])
        return distance(point, nearest)

    # Preserve the original finite projection arithmetic and addition order.
    separation = (segment_distance(second[0], first) + segment_distance(second[1], first)
                  + segment_distance(first[0], second) + segment_distance(first[1], second)) / 4
    ranges = tuple(sorted(dot(point, axes[0]) for point in line) for line in (first, second))
    overlap = max(0., min(ranges[0][1], ranges[1][1]) - max(ranges[0][0], ranges[1][0]))
    ratio = overlap / max(min(values[1] - values[0] for values in ranges), 1e-12)
    return (separation <= policy.duplicate_tolerance_mm and ratio >= .95
            and abs(lengths[0] - lengths[1]) <= max(policy.endpoint_tolerance_mm, max(lengths) * .05))
