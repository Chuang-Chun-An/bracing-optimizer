"""Source-scoped double Waler geometry; no material, UI or Project policy.

The caller owns source grouping and reliable single-component authority.  This
module only decomposes one eligible group, before local single-rail collapse.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import Final, Sequence

from .geometry import _align_line_direction, _angle_difference_deg, _ordered_line, _same_line
from .models import GeometryTolerances
from .waler_loose_line_recognition import (
    DEFAULT_WALER_LOOSE_LINE_POLICY, NUMERICAL_GEOMETRY_PRECISION_MM,
    LooseLineSource, LoosePairMeasurement, PrincipalFrame, SymmetrySupport,
    _inside_corridor, match_symmetry_support, measure_loose_line_pair,
    recognize_loose_walers,
)


Segment = tuple[tuple[float, float], tuple[float, float]]
DOUBLE_WALER_TRIGGER_WIDTH_MM: Final = 700.0
DOUBLE_WALER_MAX_GAP_MM: Final = 50.0
DOUBLE_WALER_POLICY_VERSION: Final = 1


@dataclass(frozen=True)
class DoubleWalerPolicy:
    trigger_width_mm: float = DOUBLE_WALER_TRIGGER_WIDTH_MM
    max_gap_mm: float = DOUBLE_WALER_MAX_GAP_MM
    child_width_min_mm: float = DEFAULT_WALER_LOOSE_LINE_POLICY.reasonable_width_min_mm
    child_width_max_mm: float = DEFAULT_WALER_LOOSE_LINE_POLICY.reasonable_width_max_mm


DEFAULT_DOUBLE_WALER_POLICY: Final = DoubleWalerPolicy()


@dataclass(frozen=True)
class DoubleWalerChild:
    axis: Segment
    outer_faces: tuple[Segment, Segment]
    source_width: float
    major_source_keys: tuple[str, ...]
    detail_source_keys: tuple[str, ...] = ()

    @property
    def source_keys(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.major_source_keys) | set(self.detail_source_keys)))


@dataclass(frozen=True)
class DoubleWalerOutcome:
    triggered: bool
    width_mm: float | None = None
    children: tuple[DoubleWalerChild, ...] = ()
    gap_mm: float | None = None
    symmetry_axis: Segment | None = None
    seam: Segment | None = None
    support_count: int = 0
    problem_code: str = ""
    reason: str = ""

    @property
    def accepted(self) -> bool:
        return len(self.children) == 2 and not self.problem_code


def double_waler_policy_signature() -> tuple[int, float, float, float, float]:
    policy = DEFAULT_DOUBLE_WALER_POLICY
    return (DOUBLE_WALER_POLICY_VERSION, policy.trigger_width_mm,
            policy.max_gap_mm, policy.child_width_min_mm, policy.child_width_max_mm)


def _full_rail_pairs(
    sources: tuple[LooseLineSource, ...], settings: GeometryTolerances,
) -> tuple[LoosePairMeasurement, ...]:
    pairs = []
    for index, first in enumerate(sources):
        for second in sources[index + 1:]:
            measured = measure_loose_line_pair(first, second, settings)
            # Only the single-member width gate is inapplicable to a group.
            # All source, full-length, alignment and spacing gates still hold.
            if measured.accepted or measured.reason == "reasonable_width":
                pairs.append(replace(measured, accepted=True, reason=""))
    return tuple(pairs)


def _span_width(pair: LoosePairMeasurement) -> float:
    frame = pair.frame
    assert frame is not None
    return max(abs(frame.transverse(pair.first.line, station)
                   - frame.transverse(pair.second.line, station))
               for station in (frame.start, frame.end))


def _child(
    sources: tuple[LooseLineSource, ...],
    first: LooseLineSource,
    second: LooseLineSource,
    settings: GeometryTolerances,
) -> DoubleWalerChild | None:
    pair = measure_loose_line_pair(first, second, settings)
    if not pair.accepted or pair.frame is None:
        return None
    own_sources = tuple(source for source in sources if _inside_corridor(source, pair))
    outcome = recognize_loose_walers(own_sources, settings)
    if len(outcome.walers) != 1 or outcome.problems:
        return None
    winner = outcome.walers[0]
    expected = tuple(sorted((_ordered_line(*first.line), _ordered_line(*second.line))))
    if not all(_same_line(actual, required, NUMERICAL_GEOMETRY_PRECISION_MM)
               for actual, required in zip(winner.outer_rails, expected)):
        return None
    frame = winner.pair.frame
    assert frame is not None and winner.pair.width_mm is not None
    axis = (frame.point(frame.start, winner.symmetry.axis_offset_mm),
            frame.point(frame.end, winner.symmetry.axis_offset_mm))
    return DoubleWalerChild(axis, winner.outer_rails, winner.pair.width_mm,
                            winner.major_source_keys, winner.detail_source_keys)


def _decompositions(
    sources: tuple[LooseLineSource, ...], support: SymmetrySupport,
    settings: GeometryTolerances, policy: DoubleWalerPolicy,
) -> tuple[tuple[tuple[DoubleWalerChild, DoubleWalerChild], float, Segment | None], ...]:
    pair, frame = support.pair, support.pair.frame
    assert frame is not None
    middle = (frame.start + frame.end) / 2
    lower, upper = sorted((pair.first, pair.second),
                          key=lambda source: frame.transverse(source.line, middle))
    # A seam must be a full, truly collinear source, not the symmetry band.
    inner_pairs = []
    if support.axis_indices:
        for index in support.axis_indices:
            rail = support.tracks[index].sources[0]
            inner_pairs.append((rail, rail, 0.0, support.tracks[index].line))
    else:
        for left_index, right_index, _error in support.edges:
            left = support.tracks[left_index].sources[0]
            right = support.tracks[right_index].sources[0]
            gaps = tuple(frame.transverse(right.line, station)
                         - frame.transverse(left.line, station)
                         for station in (frame.start, frame.end))
            if min(gaps) >= 0 and max(gaps) <= policy.max_gap_mm:
                inner_pairs.append((left, right, max(gaps), None))
    results = []
    for inner_lower, inner_upper, gap, seam in inner_pairs:
        first = _child(sources, lower, inner_lower, settings)
        second = _child(sources, inner_upper, upper, settings)
        if first is None or second is None:
            continue
        if not all(policy.child_width_min_mm <= child.source_width <= policy.child_width_max_mm
                   for child in (first, second)):
            continue
        common = set(first.source_keys) & set(second.source_keys)
        if any(seam is None or not _same_line(source.line, seam, NUMERICAL_GEOMETRY_PRECISION_MM)
               for source in sources if source.key in common):
            continue
        # Freeze the source-group direction once. Independent lexicographic
        # ordering can reverse one near-vertical child through floating noise.
        reference = frame.point(frame.start, support.axis_offset_mm), frame.point(frame.end, support.axis_offset_mm)
        children = tuple(replace(child,
            axis=_align_line_direction(child.axis, reference),
            outer_faces=tuple(_align_line_direction(face, reference) for face in child.outer_faces),
        ) for child in (first, second))
        results.append((children, gap, seam))
    return tuple(results)


def recognize_double_waler(
    sources: Sequence[LooseLineSource],
    tolerances: GeometryTolerances | None = None,
    *,
    policy: DoubleWalerPolicy = DEFAULT_DOUBLE_WALER_POLICY,
) -> DoubleWalerOutcome:
    """Return one whole-group decomposition, never an arbitrary local pair.

    ``sources`` must already belong to the caller's existing source group.
    Compatibility facts are still checked by the shared rail mathematics.
    No material specification or member connection participates in this API.
    """
    settings = tolerances or GeometryTolerances()
    ordered = tuple(sorted((replace(source, line=_ordered_line(*source.line)) for source in sources),
                           key=lambda source: (source.line, source.key)))
    finite = tuple(source for source in ordered
                   if all(math.isfinite(value) for point in source.line for value in point))
    if len(finite) != len(ordered):
        return DoubleWalerOutcome(False, problem_code="DOUBLE_WALER_NON_FINITE",
                                  reason="Source coordinates must be finite.")
    pairs = _full_rail_pairs(finite, settings)
    if not pairs:
        return DoubleWalerOutcome(False)
    longest = max(pair.frame.end - pair.frame.start for pair in pairs if pair.frame is not None)
    principal = tuple(pair for pair in pairs if pair.frame is not None
                      and abs(pair.frame.end - pair.frame.start - longest)
                      <= NUMERICAL_GEOMETRY_PRECISION_MM)
    # Cross/end details cannot become the principal family merely by spreading
    # far across it. Use full-length evidence, independent of source ordering.
    families = tuple(pair for pair in pairs if any(
        _angle_difference_deg(pair.first.line, main.first.line)
        <= settings.parallel_angle_tolerance_deg for main in principal))
    width = max(_span_width(pair) for pair in families)
    if width < policy.trigger_width_mm:
        return DoubleWalerOutcome(False, width)
    outer_pairs = tuple(pair for pair in families
                        if abs(_span_width(pair) - width) <= NUMERICAL_GEOMETRY_PRECISION_MM)
    hypotheses = tuple(match_symmetry_support(finite, pair, settings) for pair in outer_pairs)
    maximum = max(support.support_count for support in hypotheses)
    best = tuple(support for support in hypotheses if support.support_count == maximum)
    if any(support.pairing_ambiguous for support in best):
        return DoubleWalerOutcome(True, width, support_count=maximum,
                                  problem_code="DOUBLE_WALER_SYMMETRY_AMBIGUOUS",
                                  reason="Maximum matchings support different source geometry.")
    normalized = {}
    for support in best:
        frame = support.pair.frame
        assert frame is not None
        axis = (frame.point(frame.start, support.axis_offset_mm),
                frame.point(frame.end, support.axis_offset_mm))
        for children, gap, seam in _decompositions(finite, support, settings, policy):
            signature = tuple((child.axis, child.outer_faces, child.source_keys) for child in children)
            normalized[signature] = DoubleWalerOutcome(
                True, width, children, gap, axis, seam, maximum)
    if len(normalized) != 1:
        return DoubleWalerOutcome(
            True, width, support_count=maximum,
            problem_code=("DOUBLE_WALER_DECOMPOSITION_AMBIGUOUS" if normalized
                          else "DOUBLE_WALER_DECOMPOSITION_UNRESOLVED"),
            reason="Whole-group symmetry must prove exactly two independently qualified members.",
        )
    return next(iter(normalized.values()))
