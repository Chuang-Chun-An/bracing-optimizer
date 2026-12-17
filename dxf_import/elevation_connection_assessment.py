"""Pure, non-committing Review assessment for elevation connection repair."""

from __future__ import annotations

from dataclasses import replace
from math import isfinite
from typing import Sequence

from .brace_waler_connection import resolve_brace_waler_connection
from .models import (
    Brace,
    ElevationConnectionAssessment,
    GeometryTolerances,
    ProblemRecord,
    Strut,
    Waler,
)


RELATION_PROBLEM_CODES = frozenset({
    "BRACE_NOT_CONNECTED",
    "BRACE_ONE_END_NOT_CONNECTED",
    "STRUT_NOT_CONNECTED",
    "STRUT_ONE_END_NOT_CONNECTED",
    "ELEVATION_RELATION_REQUIRES_REVIEW",
})


def _reliable_axis(member: Strut | Brace) -> bool:
    points = (*member.start, *member.end)
    if not member.source_handles or not all(isfinite(float(value)) for value in points):
        return False
    if member.start == member.end:
        return False
    if isinstance(member, Strut) and not member.source_axis_supported:
        return False
    return bool(member.recognition_method)


def _active_elevation(context, role: str, member) -> int | None:
    if context is None:
        return None
    reading = context.reading(role, member)
    return reading.value_mm if not reading.requires_review else None


def _waler_levels(context, walers: Sequence[Waler]) -> dict[int, tuple[Waler, ...]]:
    grouped: dict[int, list[Waler]] = {}
    for waler in walers:
        value = _active_elevation(context, "waler", waler)
        if value is not None:
            grouped.setdefault(value, []).append(waler)
    return {value: tuple(items) for value, items in grouped.items()}


def _automatic_brace_probe(member: Brace, walers: Sequence[Waler], tolerances: GeometryTolerances) -> str:
    """Automatic Braces: the same recognition rule their reconnection uses.

    Change unify-brace-reconnect-rule (design D4); the over-distance probe
    lifts only the axis-extension limit, as the manual-Brace probe does.
    """
    from .brace_reconnect_terminals import formal_waler_envelope_facts, resolve_automatic_brace

    walers = tuple(waler for waler in walers if waler.engineering_line_authority != "paired_axis")
    facts = formal_waler_envelope_facts(walers)
    result = resolve_automatic_brace(member, walers, facts, tolerances)
    if result.ambiguities:
        return "ambiguous"
    if "BRACE_SAME_WALER_CONNECTION" in result.reason_codes:
        return "same_waler"
    if result.is_resolved:
        return "unique_complete"
    extended = resolve_automatic_brace(
        member, walers, facts, replace(tolerances, maximum_brace_axis_extension_mm=float("inf")))
    return "over_distance" if extended.is_resolved else "none"


def _brace_probe(member: Brace, walers: Sequence[Waler], tolerances: GeometryTolerances) -> str:
    if member.selection_source in {"auto", "unresolved"}:
        return _automatic_brace_probe(member, walers, tolerances)
    resolution = resolve_brace_waler_connection(
        member,
        walers,
        tolerances,
        allow_reliable_recognition_axis=True,
    )
    endpoints = (resolution.start, resolution.end)
    if any(endpoint.status == "ambiguous" or endpoint.competing_waler_ids for endpoint in endpoints):
        return "ambiguous"
    if resolution.same_waler:
        return "same_waler"
    if all(endpoint.status in {"direct", "axis_extension"} and endpoint.waler_id for endpoint in endpoints):
        return "unique_complete"
    extended = resolve_brace_waler_connection(
        member,
        walers,
        replace(tolerances, maximum_brace_axis_extension_mm=float("inf")),
        allow_reliable_recognition_axis=True,
    )
    extended_endpoints = (extended.start, extended.end)
    if (
        not extended.same_waler
        and all(endpoint.status in {"direct", "axis_extension"} and endpoint.waler_id
                for endpoint in extended_endpoints)
    ):
        return "over_distance"
    return "none"


def _strut_probe(member: Strut, walers: Sequence[Waler], tolerances: GeometryTolerances) -> str:
    # Reuse the existing disposable connector. Returned copies and diagnostics
    # are inspected only; neither is adopted into the staged result.
    from .candidate_points import connect_components_to_walers

    connected, _braces, messages = connect_components_to_walers(
        (member,), (), walers, tolerances
    )
    if any(message.code == "AMBIGUOUS_WALER_CONNECTION" for message in messages):
        return "ambiguous"
    candidate = connected[0]
    if candidate.from_waler and candidate.to_waler:
        return "same_waler" if candidate.from_waler == candidate.to_waler else "unique_complete"
    return "none"


def assess_elevation_connection(
    role: str,
    member,
    walers: Sequence[Waler],
    elevation_context,
    problems: Sequence[ProblemRecord],
    tolerances: GeometryTolerances | None = None,
    *,
    identity_unique: bool = True,
) -> ElevationConnectionAssessment:
    """Return Review-only facts without publishing candidate host identities."""

    tolerances = tolerances or GeometryTolerances()
    if role == "corner_brace":
        return ElevationConnectionAssessment(
            geometry_eligible=False,
            current_relation_status="unresolved",
            cross_elevation_probe_status="unsupported_role",
            design_zone_eligible=False,
            presentation_category="error",
        )
    if role not in {"strut", "brace"}:
        return ElevationConnectionAssessment()

    geometry_eligible = identity_unique and _reliable_axis(member)
    formal = bool(member.from_waler and member.to_waler and member.from_waler != member.to_waler)
    current_status = "formal" if formal else "incomplete"
    blocking = tuple(
        problem for problem in problems
        if str(problem.severity).lower() in {"error", "critical"}
    )
    other_blocker = any(problem.code not in RELATION_PROBLEM_CODES for problem in blocking)
    design_zone_eligible = geometry_eligible and not other_blocker
    if formal or not geometry_eligible or other_blocker:
        category = "normal" if formal and not other_blocker else "error"
        return ElevationConnectionAssessment(
            geometry_eligible, current_status, "not_run",
            design_zone_eligible, category,
        )

    current_elevation = _active_elevation(elevation_context, role, member)
    outcomes = []
    for value, candidates in _waler_levels(elevation_context, walers).items():
        if value == current_elevation:
            continue
        outcomes.append(
            _brace_probe(member, candidates, tolerances)
            if role == "brace"
            else _strut_probe(member, candidates, tolerances)
        )
    unique_count = outcomes.count("unique_complete")
    if unique_count == 1 and all(outcome in {"unique_complete", "none"} for outcome in outcomes):
        probe_status, category = "unique_complete", "pending"
    elif unique_count > 1 or "ambiguous" in outcomes:
        probe_status, category = "ambiguous", "error"
    elif "same_waler" in outcomes:
        probe_status, category = "same_waler", "error"
    elif "over_distance" in outcomes:
        probe_status, category = "over_distance", "error"
    else:
        probe_status, category = "none", "error"
    return ElevationConnectionAssessment(
        geometry_eligible, current_status, probe_status,
        design_zone_eligible, category,
    )


__all__ = ["RELATION_PROBLEM_CODES", "assess_elevation_connection"]
