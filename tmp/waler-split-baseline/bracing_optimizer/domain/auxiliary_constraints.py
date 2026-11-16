"""Pure geometry policy shared by DXF auxiliary constraints and Project edits."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable

Point = tuple[float, float]
Segment = tuple[Point, Point]


@dataclass(frozen=True)
class AuxiliaryGeometryPolicy:
    connection_tolerance_mm: float = 250.0
    beam_crossing_tolerance_mm: float = 100.0
    parallel_angle_tolerance_deg: float = 2.0
    station_duplicate_tolerance_mm: float = 1.0
    perpendicular_tolerance_deg: float = 5.0
    joist_face_contact_tolerance_mm: float = 25.0
    joist_pair_spacing_mm: float = 518.0
    joist_pair_spacing_tolerance_mm: float = 5.0
    joist_pair_midpoint_tolerance_mm: float = 2.0

    def __post_init__(self) -> None:
        if any(isinstance(value, bool) or not isinstance(value, (int, float))
               or not math.isfinite(value) or value < 0 for value in self.__dict__.values()):
            raise ValueError("輔助構件幾何政策必須是非負有限數值。")
        fixed = ('perpendicular_tolerance_deg', 'joist_face_contact_tolerance_mm',
                 'joist_pair_spacing_mm', 'joist_pair_spacing_tolerance_mm', 'joist_pair_midpoint_tolerance_mm')
        if any(getattr(self, field) != self.__dataclass_fields__[field].default for field in fixed):
            raise ValueError('BIM 托梁既有接觸與配對門檻不可由來源 metadata 改寫。')


DEFAULT_AUXILIARY_GEOMETRY_POLICY = AuxiliaryGeometryPolicy()


def unique_auxiliary_stations(values: Iterable[float], *, tolerance_mm: float = DEFAULT_AUXILIARY_GEOMETRY_POLICY.station_duplicate_tolerance_mm) -> tuple[float, ...]:
    """Keep the existing sorted, inclusive duplicate-distance policy."""
    stations = []
    for value in sorted(values):
        if not any(abs(value - previous) <= tolerance_mm for previous in stations):
            stations.append(value)
    return tuple(stations)


def _vector(start: Point, end: Point) -> Point:
    return end[0] - start[0], end[1] - start[1]


def _dot(first: Point, second: Point) -> float:
    return first[0] * second[0] + first[1] * second[1]


def _distance(first: Point, second: Point) -> float:
    return math.hypot(*_vector(first, second))


def _unit(segment: Segment) -> Point | None:
    length = _distance(*segment)
    return None if length <= 1e-12 else tuple(value / length for value in _vector(*segment))


def _angle(first: Segment, second: Segment) -> float:
    left, right = _unit(first), _unit(second)
    return 180.0 if left is None or right is None else math.degrees(math.acos(max(-1., min(1., abs(_dot(left, right))))))


def _project(point: Point, segment: Segment) -> Point:
    vector = _vector(*segment)
    denominator = _dot(vector, vector)
    if denominator <= 1e-20:
        return segment[0]
    ratio = min(1., max(0., _dot(_vector(segment[0], point), vector) / denominator))
    return segment[0][0] + ratio * vector[0], segment[0][1] + ratio * vector[1]


def _intersection(first: Segment, second: Segment, *, first_finite: bool = True) -> Point | None:
    r, s = _vector(*first), _vector(*second)
    denominator = r[0] * s[1] - r[1] * s[0]
    if abs(denominator) <= 1e-12:
        return None
    offset = _vector(first[0], second[0])
    left = (offset[0] * s[1] - offset[1] * s[0]) / denominator
    right = (offset[0] * r[1] - offset[1] * r[0]) / denominator
    left_margin = 1e-6 / max(_distance(*first), 1e-9)
    right_margin = 1e-6 / max(_distance(*second), 1e-9)
    if first_finite and not -left_margin <= left <= 1. + left_margin:
        return None
    if not -right_margin <= right <= 1. + right_margin:
        return None
    return first[0][0] + left * r[0], first[0][1] + left * r[1]


def finite_perpendicular_contact(subject: Segment, member: Segment, *, angle_tolerance_deg: float = DEFAULT_AUXILIARY_GEOMETRY_POLICY.perpendicular_tolerance_deg) -> tuple[Point, float] | None:
    if abs(90. - _angle(subject, member)) > angle_tolerance_deg:
        return None
    point, axis = _intersection(subject, member), _unit(member)
    length = _distance(*member)
    if point is None or axis is None or length <= 1e-9:
        return None
    station = _dot(_vector(member[0], point), axis)
    return (point, min(length, max(0., station))) if -1e-6 <= station <= length + 1e-6 else None


@dataclass(frozen=True)
class AuxiliaryBeamContact:
    point: Point
    station_mm: float
    segment_index: int
    distance_mm: float
    method: str
    source_contact_point: Point


def joist_endpoint_face_contact(subject: Segment, member: Segment, width_mm: float, endpoint: int,
                                ) -> tuple[Point, Point, float] | None:
    policy = DEFAULT_AUXILIARY_GEOMETRY_POLICY
    if not math.isfinite(width_mm) or width_mm <= 0. or abs(90. - _angle(subject, member)) > policy.perpendicular_tolerance_deg:
        return None
    point, direction, member_direction = _intersection(subject, member, first_finite=False), _unit(subject), _unit(member)
    if point is None or direction is None or member_direction is None:
        return None
    station, length = _dot(_vector(subject[0], point), direction), _distance(*subject)
    if endpoint == 0 and station > 1e-6 or endpoint == 1 and station < length - 1e-6:
        return None
    distance = -station if endpoint == 0 else station - length
    if abs(distance - width_mm / 2.) > policy.joist_face_contact_tolerance_mm:
        return None
    member_station, member_length = _dot(_vector(member[0], point), member_direction), _distance(*member)
    if not -1e-6 <= member_station <= member_length + 1e-6:
        return None
    return subject[endpoint], point, min(member_length, max(0., member_station))


def beam_host_contacts(path: tuple[Point, ...], host: Segment, *, kind: str = 'generic', host_width_mm: float = 0.,
                       policy: AuxiliaryGeometryPolicy = DEFAULT_AUXILIARY_GEOMETRY_POLICY,
                       ) -> tuple[tuple[AuxiliaryBeamContact, ...], bool]:
    """Preserve generic finite/gap contacts and the stricter BIM face rule."""
    contacts = []
    overlap = False
    host_axis, host_length = _unit(host), _distance(*host)
    if host_axis is None or host_length <= 1e-9:
        return (), False
    for index, segment in enumerate(zip(path, path[1:])):
        if _distance(*segment) <= 1e-9:
            continue
        if kind != 'generic':
            direct = finite_perpendicular_contact(segment, host, angle_tolerance_deg=policy.perpendicular_tolerance_deg)
            if direct is not None:
                contacts.append(AuxiliaryBeamContact(direct[0], direct[1], index, 0., 'finite_segment_intersection', direct[0]))
                continue
            for endpoint in (0, 1):
                face = joist_endpoint_face_contact(segment, host, host_width_mm, endpoint)
                if face is not None:
                    source_point, point, host_station = face
                    contacts.append(AuxiliaryBeamContact(point, host_station, index,
                                                        _distance(source_point, point), 'endpoint_face_contact', source_point))
            continue
        point = _intersection(segment, host)
        distance = 0.
        method = 'segment_intersection'
        if point is None:
            options = tuple((point, _project(point, host)) for point in segment) + tuple(
                (_project(point, segment), point) for point in host)
            source_point, point = min(options, key=lambda pair: _distance(*pair))
            distance = _distance(source_point, point)
            if _angle(segment, host) <= policy.parallel_angle_tolerance_deg:
                axis = _unit(segment)
                low, high = sorted(_dot(_vector(segment[0], point), axis) for point in host)
                if min(_distance(*segment), high) - max(0., low) > 1e-6:
                    overlap |= distance <= policy.beam_crossing_tolerance_mm
                    continue
            if distance > policy.beam_crossing_tolerance_mm:
                continue
            method = 'gap_snapped_intersection'
        host_station = _dot(_vector(host[0], point), host_axis)
        if -1e-6 <= host_station <= host_length + 1e-6:
            contacts.append(AuxiliaryBeamContact(point, min(host_length, max(0., host_station)), index, distance, method, point))
    unique = []
    for contact in sorted(contacts, key=lambda contact: (contact.segment_index, contact.station_mm)):
        if not any(_distance(contact.point, previous.point) <= policy.station_duplicate_tolerance_mm for previous in unique):
            unique.append(contact)
    return tuple(unique), overlap


@dataclass(frozen=True)
class CornerAttachmentHost:
    id: str
    axis: Segment
    walers: tuple[tuple[str, str, Segment], ...]


@dataclass(frozen=True)
class CornerAttachment:
    host_id: str
    waler_id: str
    endpoint: str
    direction: str
    length_mm: int
    distance_error_mm: float


def choose_corner_attachment(corner: Segment, hosts: Iterable[CornerAttachmentHost], *, tolerance_mm: float = DEFAULT_AUXILIARY_GEOMETRY_POLICY.connection_tolerance_mm) -> CornerAttachment | None:
    best = None
    for host in hosts:
        for endpoint, waler_id, waler in host.walers:
            for waler_point, support_point in (corner, tuple(reversed(corner))):
                waler_distance = _distance(waler_point, _project(waler_point, waler))
                host_distance = _distance(support_point, _project(support_point, host.axis))
                if max(waler_distance, host_distance) > tolerance_mm:
                    continue
                error = waler_distance + host_distance
                if best is None or error < best[0]:
                    best = (error, host, endpoint, waler_id, waler, waler_point)
    if best is None:
        return None
    error, host, endpoint, waler_id, waler, point = best
    axis = _unit(waler)
    if axis is None:
        return None
    base = host.axis[0] if endpoint == 'from' else host.axis[1]
    delta = _dot(_vector(base, _project(point, waler)), axis)
    return CornerAttachment(host.id, waler_id, endpoint, 'start' if delta < 0 else 'end', round(abs(delta)), error)


def joist_pair_spacing_is_eligible(spacing_mm: float) -> bool:
    return abs(spacing_mm - DEFAULT_AUXILIARY_GEOMETRY_POLICY.joist_pair_spacing_mm) <= DEFAULT_AUXILIARY_GEOMETRY_POLICY.joist_pair_spacing_tolerance_mm


def joist_column_midpoint_is_eligible(first: float, second: float, column: float) -> bool:
    return abs((first + second) / 2. - column) <= DEFAULT_AUXILIARY_GEOMETRY_POLICY.joist_pair_midpoint_tolerance_mm


def qualify_joist_pair_columns(first: float, second: float, columns: Iterable[tuple[str, float]],
                               ) -> tuple[str | None, str]:
    if not joist_pair_spacing_is_eligible(abs(second - first)):
        return None, 'BIM_JOIST_PAIR_SPACING_INVALID'
    lower, upper = sorted((first, second))
    eligible = tuple(identifier for identifier, station in columns
                     if lower < station < upper and joist_column_midpoint_is_eligible(lower, upper, station))
    if not eligible:
        return None, 'BIM_JOIST_PAIR_UNPAIRED'
    if len(eligible) > 1:
        return None, 'BIM_JOIST_PAIR_AMBIGUOUS'
    return eligible[0], ''
