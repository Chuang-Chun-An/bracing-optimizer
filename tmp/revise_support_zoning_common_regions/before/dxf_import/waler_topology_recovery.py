"""Pure, source-scoped Waler envelope topology recovery.

The types in this module describe runtime recognition evidence only.  They do
not modify DXF geometry, choose a contact side, or create a formal Waler.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from itertools import product
from typing import Iterable, Sequence

from .geometry import (
    Point,
    _angle_difference_deg,
    _distance,
    _dot,
    _length,
    _midpoint,
    _ordered_line,
    _projection_overlap_ratio,
    _projection_range,
    _segment_intersection_point,
    _supporting_line_separation,
    _unit,
)
from .models import GeometryTolerances


Segment = tuple[Point, Point]
NUMERICAL_GEOMETRY_PRECISION_MM = 1e-6


class WalerTopologyRecoveryStatus(str, Enum):
    """Outcome of evaluating one exact Waler source scope."""

    NOT_APPLICABLE = "not_applicable"
    RECOGNIZED = "recognized"
    AMBIGUOUS = "ambiguous"


@dataclass(frozen=True)
class WalerVirtualClosure:
    """One topology-only join between existing source boundary endpoints."""

    start: Point
    end: Point
    distance_mm: float
    terminal_side: str


@dataclass(frozen=True)
class WalerTopologyInterpretation:
    """One complete source-supported envelope interpretation."""

    outer_faces: tuple[Segment, Segment]
    provisional_axis: Segment
    source_width: float
    terminal_evidence_indices: tuple[int, ...]
    evidence_indices: tuple[int, ...]
    evidence_segments: tuple[Segment, ...] = ()
    virtual_closures: tuple[WalerVirtualClosure, ...] = ()


@dataclass(frozen=True)
class WalerTopologyRecoveryOutcome:
    """Deterministic recovery result for one exact source scope."""

    status: WalerTopologyRecoveryStatus
    interpretations: tuple[WalerTopologyInterpretation, ...] = ()


@dataclass(frozen=True)
class _ConnectorOption:
    evidence_indices: tuple[int, ...]
    closures: tuple[WalerVirtualClosure, ...]


def _normalized_segment(segment: Segment) -> Segment:
    return _ordered_line(
        (float(segment[0][0]), float(segment[0][1])),
        (float(segment[1][0]), float(segment[1][1])),
    )


def _segments_equivalent(first: Segment, second: Segment) -> bool:
    return (
        max(_distance(first[0], second[0]), _distance(first[1], second[1]))
        <= NUMERICAL_GEOMETRY_PRECISION_MM
        or max(_distance(first[0], second[1]), _distance(first[1], second[0]))
        <= NUMERICAL_GEOMETRY_PRECISION_MM
    )


def _normalize_segments(segments: Iterable[Segment]) -> tuple[Segment, ...]:
    normalized: list[Segment] = []
    for raw in segments:
        segment = _normalized_segment(raw)
        if _length(*segment) <= NUMERICAL_GEOMETRY_PRECISION_MM:
            continue
        if any(_segments_equivalent(segment, item) for item in normalized):
            continue
        normalized.append(segment)
    return tuple(sorted(normalized))


def _node_for_point(nodes: list[Point], point: Point) -> int:
    for index, existing in enumerate(nodes):
        if _distance(existing, point) <= NUMERICAL_GEOMETRY_PRECISION_MM:
            return index
    nodes.append(point)
    return len(nodes) - 1


def _aligned_endpoints(
    first: Segment,
    second: Segment,
) -> tuple[Point, Point, Point, Point]:
    axis = _unit(*first)
    assert axis is not None
    first_ordered = tuple(sorted(first, key=lambda point: _dot(point, axis)))
    second_ordered = tuple(sorted(second, key=lambda point: _dot(point, axis)))
    return first_ordered[0], first_ordered[1], second_ordered[0], second_ordered[1]


def _canonical_pair(
    first: Segment,
    second: Segment,
) -> tuple[tuple[Segment, Segment], Segment, float]:
    first_low, first_high, second_low, second_high = _aligned_endpoints(
        first,
        second,
    )
    provisional_axis = _ordered_line(
        _midpoint(first_low, second_low),
        _midpoint(first_high, second_high),
    )
    axis = _unit(*provisional_axis)
    assert axis is not None
    normal = -axis[1], axis[0]
    faces = tuple(
        sorted(
            (_ordered_line(*first), _ordered_line(*second)),
            key=lambda line: (_dot(_midpoint(*line), normal), line),
        )
    )
    return (faces[0], faces[1]), provisional_axis, _supporting_line_separation(
        first,
        second,
    )


def _component_self_intersects(
    component_edges: Sequence[tuple[int, int, int]],
    segments: Sequence[Segment],
) -> bool:
    for position, (first_index, first_start, first_end) in enumerate(component_edges):
        for second_index, second_start, second_end in component_edges[position + 1 :]:
            if {first_start, first_end} & {second_start, second_end}:
                continue
            if (
                _segment_intersection_point(
                    segments[first_index],
                    segments[second_index],
                )
                is not None
            ):
                return True
    return False


def _component_intersects_other_connector(
    component_edge_positions: set[int],
    edges: Sequence[tuple[int, int, int]],
    segments: Sequence[Segment],
    rail_indices: frozenset[int],
) -> bool:
    """Reject unsplit branch/crossing geometry touching a boundary path."""

    for edge_position in component_edge_positions:
        segment_index = edges[edge_position][0]
        for other_index, other_segment in enumerate(segments):
            if other_index in rail_indices or other_index in {
                edges[position][0] for position in component_edge_positions
            }:
                continue
            if (
                _segment_intersection_point(
                    segments[segment_index],
                    other_segment,
                )
                is not None
            ):
                return True
    return False


def _virtual_closure(
    rail_endpoint: Point,
    connector_endpoint: Point,
    terminal_side: str,
) -> WalerVirtualClosure | None:
    distance = _distance(rail_endpoint, connector_endpoint)
    if distance <= NUMERICAL_GEOMETRY_PRECISION_MM:
        return None
    return WalerVirtualClosure(
        start=rail_endpoint,
        end=connector_endpoint,
        distance_mm=distance,
        terminal_side=terminal_side,
    )


def _connector_options(
    first_rail_endpoint: Point,
    second_rail_endpoint: Point,
    segments: Sequence[Segment],
    rail: Segment,
    tolerances: GeometryTolerances,
    terminal_side: str,
    rail_indices: frozenset[int],
) -> tuple[_ConnectorOption, ...]:
    """Return simple exact connector paths with endpoint-only rail closures."""

    nodes: list[Point] = []
    edges: list[tuple[int, int, int]] = []
    adjacency: dict[int, list[int]] = {}
    for index, segment in enumerate(segments):
        if (
            _angle_difference_deg(segment, rail)
            <= tolerances.parallel_angle_tolerance_deg
        ):
            continue
        start = _node_for_point(nodes, segment[0])
        end = _node_for_point(nodes, segment[1])
        edge_position = len(edges)
        edges.append((index, start, end))
        adjacency.setdefault(start, []).append(edge_position)
        adjacency.setdefault(end, []).append(edge_position)

    options: list[_ConnectorOption] = []
    visited_nodes: set[int] = set()
    for seed in sorted(adjacency):
        if seed in visited_nodes:
            continue
        pending = [seed]
        component_nodes: set[int] = set()
        component_edge_positions: set[int] = set()
        while pending:
            node = pending.pop()
            if node in component_nodes:
                continue
            component_nodes.add(node)
            visited_nodes.add(node)
            for edge_position in adjacency.get(node, ()):
                component_edge_positions.add(edge_position)
                _, start, end = edges[edge_position]
                pending.append(end if start == node else start)

        degrees = {
            node: sum(
                1
                for edge_position in component_edge_positions
                if node in edges[edge_position][1:]
            )
            for node in component_nodes
        }
        endpoints = tuple(sorted(node for node, degree in degrees.items() if degree == 1))
        if len(endpoints) != 2 or any(degree > 2 for degree in degrees.values()):
            continue
        component_edges = tuple(
            edges[position] for position in sorted(component_edge_positions)
        )
        if _component_self_intersects(component_edges, segments):
            continue
        if _component_intersects_other_connector(
            component_edge_positions,
            edges,
            segments,
            rail_indices,
        ):
            continue

        for first_node, second_node in (
            (endpoints[0], endpoints[1]),
            (endpoints[1], endpoints[0]),
        ):
            first_gap = _distance(nodes[first_node], first_rail_endpoint)
            second_gap = _distance(nodes[second_node], second_rail_endpoint)
            if (
                first_gap > tolerances.waler_topology_recovery_gap_mm
                or second_gap > tolerances.waler_topology_recovery_gap_mm
            ):
                continue
            closures = tuple(
                closure
                for closure in (
                    _virtual_closure(
                        first_rail_endpoint,
                        nodes[first_node],
                        terminal_side,
                    ),
                    _virtual_closure(
                        second_rail_endpoint,
                        nodes[second_node],
                        terminal_side,
                    ),
                )
                if closure is not None
            )
            options.append(
                _ConnectorOption(
                    evidence_indices=tuple(
                        sorted(edge[0] for edge in component_edges)
                    ),
                    closures=closures,
                )
            )
            break
    return tuple(
        sorted(
            options,
            key=lambda item: (
                item.evidence_indices,
                tuple(
                    (closure.terminal_side, closure.start, closure.end)
                    for closure in item.closures
                ),
            ),
        )
    )


def _rail_pair_qualifies(
    first: Segment,
    second: Segment,
    tolerances: GeometryTolerances,
) -> bool:
    if (
        _length(*first) < tolerances.minimum_component_length_mm
        or _length(*second) < tolerances.minimum_component_length_mm
        or _angle_difference_deg(first, second)
        > tolerances.parallel_angle_tolerance_deg
        or _projection_overlap_ratio(first, second)
        < tolerances.minimum_projection_overlap_ratio
    ):
        return False
    separation = _supporting_line_separation(first, second)
    if not (
        tolerances.collinear_tolerance_mm
        < separation
        <= tolerances.maximum_component_width_mm
    ):
        return False
    overlap_start = max(
        _projection_range(first, _unit(*first))[0],
        _projection_range(second, _unit(*first))[0],
    )
    overlap_end = min(
        _projection_range(first, _unit(*first))[1],
        _projection_range(second, _unit(*first))[1],
    )
    return (
        overlap_end - overlap_start
        >= separation * tolerances.minimum_slenderness_ratio
    )


def recover_waler_source_topology(
    segments: Sequence[Segment],
    tolerances: GeometryTolerances | None = None,
) -> WalerTopologyRecoveryOutcome:
    """Recover unique complete envelopes without modifying source geometry."""

    tolerances = tolerances or GeometryTolerances()
    normalized = _normalize_segments(segments)
    interpretations: list[WalerTopologyInterpretation] = []
    for first_index, first in enumerate(normalized):
        for second_index in range(first_index + 1, len(normalized)):
            second = normalized[second_index]
            if not _rail_pair_qualifies(first, second, tolerances):
                continue
            first_low, first_high, second_low, second_high = _aligned_endpoints(
                first,
                second,
            )
            low_options = _connector_options(
                first_low,
                second_low,
                normalized,
                first,
                tolerances,
                "low",
                frozenset((first_index, second_index)),
            )
            high_options = _connector_options(
                first_high,
                second_high,
                normalized,
                first,
                tolerances,
                "high",
                frozenset((first_index, second_index)),
            )
            for low, high in product(low_options, high_options):
                if set(low.evidence_indices) & set(high.evidence_indices):
                    continue
                closures = tuple(
                    sorted(
                        (*low.closures, *high.closures),
                        key=lambda closure: (
                            closure.terminal_side,
                            closure.start,
                            closure.end,
                        ),
                    )
                )
                # Exact envelopes remain the responsibility of the existing
                # higher-authority contour extractor.  This service only
                # contributes when at least one topology-only join is needed.
                if not closures:
                    continue
                faces, axis, width = _canonical_pair(first, second)
                evidence_indices = tuple(
                    sorted(
                        {
                            first_index,
                            second_index,
                            *low.evidence_indices,
                            *high.evidence_indices,
                        }
                    )
                )
                interpretations.append(
                    WalerTopologyInterpretation(
                        outer_faces=faces,
                        provisional_axis=axis,
                        source_width=width,
                        evidence_segments=tuple(
                            normalized[index] for index in evidence_indices
                        ),
                        terminal_evidence_indices=tuple(
                            sorted(
                                {
                                    *low.evidence_indices,
                                    *high.evidence_indices,
                                }
                            )
                        ),
                        evidence_indices=evidence_indices,
                        virtual_closures=closures,
                    )
                )

    unique = tuple(
        dict.fromkeys(
            sorted(
                interpretations,
                key=lambda item: (
                    item.outer_faces,
                    item.terminal_evidence_indices,
                    tuple(
                        (
                            closure.terminal_side,
                            closure.start,
                            closure.end,
                            closure.distance_mm,
                        )
                        for closure in item.virtual_closures
                    ),
                ),
            )
        )
    )
    if not unique:
        return WalerTopologyRecoveryOutcome(
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )
    if len(unique) == 1:
        return WalerTopologyRecoveryOutcome(
            WalerTopologyRecoveryStatus.RECOGNIZED,
            unique,
        )
    return WalerTopologyRecoveryOutcome(
        WalerTopologyRecoveryStatus.AMBIGUOUS,
        unique,
    )


__all__ = [
    "WalerTopologyInterpretation",
    "WalerTopologyRecoveryOutcome",
    "WalerTopologyRecoveryStatus",
    "WalerVirtualClosure",
    "recover_waler_source_topology",
]
