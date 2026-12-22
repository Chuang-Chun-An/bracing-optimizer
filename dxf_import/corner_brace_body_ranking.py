"""Pure completeness proposals within already proved source units.

The original Body geometry and admission are the facts. These call-local frozen
records confer neither scope authority nor formal adoption. Terminal/Ownership
and current-relationship revalidation remain the caller's later responsibility.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import Sequence

from .corner_brace_body_selection import _CornerBraceBodyUnitPlan, _body_source_ids
from .corner_brace_recognition import (
    _CanonicalGeometry, _CornerBraceBodyAdmissionEvidence, _clipped_union,
)
from .geometry import _dot


_CORNER_BRACE_COMPLETENESS_SCORE_PRECISION_MM = 1e-6
_VisibleIntervals = tuple[tuple[tuple[float, float], ...], tuple[tuple[float, float], ...]]


@dataclass(frozen=True)
class _CornerBraceBodyCompletenessScore:
    body_signature: str
    unit_keys: tuple[str, ...]
    admitted: bool
    visible_intervals: _VisibleIntervals | None
    total_visible_mm: float | None
    common_visible_mm: float | None
    disposition: str
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class _CornerBraceBodyUnitOutcome:
    unit_key: str
    body_signatures: tuple[str, ...]
    admitted_signatures: tuple[str, ...]
    primary_frontier: tuple[str, ...]
    final_frontier: tuple[str, ...]
    proposed_signature: str | None
    reasons: tuple[str, ...] = ()

    @property
    def unique(self) -> bool:
        return self.proposed_signature is not None and not self.reasons


@dataclass(frozen=True)
class _CornerBraceBodyRanking:
    root_key: str
    scores: tuple[_CornerBraceBodyCompletenessScore, ...]
    unit_outcomes: tuple[_CornerBraceBodyUnitOutcome, ...]
    proposed_signatures: tuple[str, ...]
    active_signatures: tuple[str, ...]
    cross_unit_signatures: tuple[str, ...]
    unassigned_body_signatures: tuple[str, ...]
    reasons: tuple[str, ...] = ()

    @property
    def usable(self) -> bool:
        """Source membership is complete; individual units may still be tied."""
        return bool(self.unit_outcomes) and not self.reasons

    @property
    def ready(self) -> bool:
        """Every proved unit has one proposal, with no unknown Body scope."""
        return self.usable and all(outcome.unique for outcome in self.unit_outcomes)


def _maximum_score_frontier(values: Sequence[tuple[str, float]]) -> tuple[str, ...]:
    """Compare to the global maximum, never a pairwise tolerance chain."""
    if not values:
        return ()
    if any(not math.isfinite(value) for _signature, value in values):
        raise AssertionError("Body completeness scores must be finite")
    maximum = max(value for _signature, value in values)
    return tuple(sorted(signature for signature, value in values
                        if maximum - value <= _CORNER_BRACE_COMPLETENESS_SCORE_PRECISION_MM))


def _common_coverage_mm(left, right) -> float:
    first = second = 0
    lengths = []
    while first < len(left) and second < len(right):
        start = max(left[first][0], right[second][0])
        end = min(left[first][1], right[second][1])
        if start < end:
            lengths.append(end - start)
        if left[first][1] < right[second][1]:
            first += 1
        else:
            second += 1
    return math.fsum(lengths)


def _score_body(body, admission, unit_keys) -> _CornerBraceBodyCompletenessScore:
    if not admission.admitted:
        return _CornerBraceBodyCompletenessScore(
            body.signature, unit_keys, False, admission.visible_intervals,
            None, None, "admission_stopped", tuple(admission.rejection_reasons),
        )
    if (len(admission.relationships) != 1 or admission.finite_intersections is None
            or admission.visible_intervals is None or len(admission.visible_intervals) != 2
            or admission.expected_span_mm is None or admission.expected_span_mm <= 0.0
            or admission.finite_intersections != admission.relationships[0].finite_intersections):
        raise AssertionError("Admitted Body lacks its original unique finite span")
    if any(len(interval) != 2 or not all(math.isfinite(value) for value in interval)
           for side in admission.visible_intervals for interval in side):
        raise AssertionError("Body visible intervals must be finite")
    start, end = sorted(_dot(point, body.canonical_direction)
                        for point in admission.finite_intersections)
    if not math.isfinite(start) or not math.isfinite(end) or not start < end:
        raise AssertionError("Admitted Body finite span is invalid")
    # Reuse admission's actual common-frame intervals. No raw fragments, gaps,
    # central 300 mm clips, source votes or new physical equality are introduced.
    intervals = tuple(_clipped_union(side, start, end) for side in admission.visible_intervals)
    side_lengths = tuple(math.fsum(end - start for start, end in side) for side in intervals)
    return _CornerBraceBodyCompletenessScore(
        body.signature, unit_keys, True, intervals,
        math.fsum(side_lengths), _common_coverage_mm(*intervals), "ranked",
    )


def _body_memberships(geometry, plan):
    signatures = {body.signature for body in geometry.bodies}
    if len(signatures) != len(geometry.bodies) or geometry.root_key != plan.root_key:
        raise AssertionError("Body unit plan does not match the original root ledger")
    sources = {source.id for source in geometry.sources}
    if len({unit.key for unit in plan.units}) != len(plan.units):
        raise AssertionError("Source unit keys must be unique within the root")
    if not set(plan.cross_unit_signatures) <= signatures:
        raise AssertionError("Cross-unit Body is absent from the original ledger")
    cross = set(plan.cross_unit_signatures)
    by_body = {}
    for unit in plan.units:
        if not set(unit.source_ids) <= sources or not set(unit.body_signatures) <= signatures:
            raise AssertionError("Source unit contains an unknown original support or Body")
        for signature in unit.body_signatures:
            if signature in by_body or signature in cross:
                raise AssertionError("Body must have one unit or an explicit cross-unit binding")
            by_body[signature] = (unit.key,)
    for body in geometry.bodies:
        support_ids = _body_source_ids(body)
        if body.signature in cross:
            units = tuple(sorted(unit.key for unit in plan.units
                                 if support_ids.intersection(unit.source_ids)))
            covered = set().union(*(set(unit.source_ids) for unit in plan.units))
            if len(units) < 2 or not support_ids <= covered:
                raise AssertionError("Cross-unit Body has incomplete contributing-unit evidence")
            by_body[body.signature] = units
        elif body.signature in by_body:
            unit, = (unit for unit in plan.units if unit.key == by_body[body.signature][0])
            if not support_ids <= set(unit.source_ids):
                raise AssertionError("Body selected supports cross its declared source unit")
    return by_body


def _unit_outcome(unit, scores) -> _CornerBraceBodyUnitOutcome:
    admitted = tuple(sorted(signature for signature in unit.body_signatures
                            if scores[signature].admitted))
    if not admitted:
        return _CornerBraceBodyUnitOutcome(
            unit.key, unit.body_signatures, (), (), (), None, ("no_admitted_body",),
        )
    primary = _maximum_score_frontier(tuple((signature, scores[signature].total_visible_mm)
                                            for signature in admitted))
    final = _maximum_score_frontier(tuple((signature, scores[signature].common_visible_mm)
                                          for signature in primary))
    return _CornerBraceBodyUnitOutcome(
        unit.key, unit.body_signatures, admitted, primary, final,
        final[0] if len(final) == 1 else None,
        () if len(final) == 1 else ("body_completeness_tie",),
    )


def _rank_corner_brace_body_units(
    geometry: _CanonicalGeometry,
    unit_plan: _CornerBraceBodyUnitPlan,
    admissions: Sequence[_CornerBraceBodyAdmissionEvidence],
) -> _CornerBraceBodyRanking:
    """Propose per-unit winners while preserving the complete original ledger.

If ``usable`` is false, the caller retains its original whole-root route.
When usable but not ready, unresolved units expose all original admitted hosts
in ``active_signatures``; their tie/no-admission facts are not cleared. This
function performs no activation and cannot retry a lower-ranked Body later.
Existing canonical physical identity has already removed equivalent geometry;
two remaining final-frontier Bodies therefore remain unresolved.
"""
    memberships = _body_memberships(geometry, unit_plan)
    by_admission = {item.body_signature: item for item in admissions}
    signatures = {body.signature for body in geometry.bodies}
    if (len(by_admission) != len(admissions) or set(by_admission) != signatures
            or any(item.group_key != geometry.root_key for item in admissions)):
        raise AssertionError("Ranking requires every original Body's current admission exactly once")
    scores = {body.signature: _score_body(body, by_admission[body.signature],
                                        memberships.get(body.signature, ()))
              for body in geometry.bodies}
    unassigned = tuple(sorted(signatures - set(memberships)))
    reasons = set(unit_plan.reasons)
    if not unit_plan.proved:
        reasons.add("source_units_unproved")
    if unassigned:
        reasons.add("unassigned_body_hypothesis")
    outcomes = tuple(_unit_outcome(unit, scores) for unit in sorted(unit_plan.units, key=lambda row: row.key))
    proposed = tuple(sorted(outcome.proposed_signature for outcome in outcomes if outcome.unique))
    by_unit = {outcome.unit_key: outcome for outcome in outcomes}
    cross = set(unit_plan.cross_unit_signatures)
    for signature, score in tuple(scores.items()):
        if reasons:
            scores[signature] = replace(score, disposition="source_unproved")
        elif signature in cross:
            scores[signature] = replace(score, disposition="cross_unit", reasons=("cross_unit_interpretation",))
        elif score.admitted:
            outcome = by_unit[score.unit_keys[0]]
            if not outcome.unique:
                scores[signature] = replace(score, disposition="unit_unresolved", reasons=outcome.reasons)
            elif signature == outcome.proposed_signature:
                scores[signature] = replace(score, disposition="proposed")
            else:
                reason = ("lower_primary_score" if signature not in outcome.primary_frontier
                          else "lower_common_coverage")
                scores[signature] = replace(score, disposition="rank_lost", reasons=(reason,))
    active = (tuple(sorted(signature for signature, item in by_admission.items() if item.admitted))
              if reasons else tuple(sorted({signature for outcome in outcomes
                  for signature in ((outcome.proposed_signature,) if outcome.unique
                                    else outcome.admitted_signatures)})))
    return _CornerBraceBodyRanking(
        geometry.root_key, tuple(scores[body.signature] for body in geometry.bodies),
        outcomes, proposed, active, tuple(sorted(cross)), unassigned, tuple(sorted(reasons)),
    )
