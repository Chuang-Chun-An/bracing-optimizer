"""Immutable, display-only projections for DXF Review diagnostics.

The functions in this module reuse authoritative result data and existing
recognition helpers.  They never write back candidate identities, select a
winner, or change formal engineering state.
"""

from __future__ import annotations

from dataclasses import dataclass

from .candidate_points import (
    ambiguous_column_repair_options,
    column_association_options,
)
from .models import (
    AuxiliaryComponent,
    DXFImportResult,
    GeometryTolerances,
    Strut,
    ValidationMessage,
)
from .waler_contact_face import (
    MemberGeometryFacts,
    WalerEnvelopeFacts,
    extract_waler_envelope_facts,
    find_significant_waler_overlaps,
    project_member_terminal_candidates,
)


def _identity(values: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(sorted({str(value).strip().upper() for value in values if str(value).strip()}))


@dataclass(frozen=True)
class TerminalCandidateProjection:
    waler_id: str
    source_handles: tuple[str, ...]
    distance_mm: float | None = None
    projection: tuple[float, float] | None = None


@dataclass(frozen=True)
class TerminalAmbiguityProjection:
    member_id: str
    terminal_name: str
    candidates: tuple[TerminalCandidateProjection, ...]
    adopted_waler_id: str = ""
    formal_connection_exists: bool = False
    authoritative: bool = False


@dataclass(frozen=True)
class ColumnCandidateProjection:
    strut_id: str
    distance_mm: float
    station_mm: float
    projection: tuple[float, float]


@dataclass(frozen=True)
class ColumnAssociationProjection:
    column_id: str
    candidates: tuple[ColumnCandidateProjection, ...]
    adopted_strut_id: str = ""
    manually_selected: bool = False


@dataclass(frozen=True)
class WalerAuthorityProjection:
    waler_ids: tuple[str, ...]
    authorities: tuple[str, ...]
    contact_face_states: tuple[str, ...]


@dataclass(frozen=True)
class WalerOverlapProjection:
    waler_ids: tuple[str, ...]
    overlap_length_mm: float
    overlap_ratio: float


def _message_owner_by_source(
    members: tuple[object, ...],
    message: ValidationMessage,
) -> object | None:
    explicit_ids = set(message.member_ids)
    if explicit_ids:
        matches = tuple(member for member in members if getattr(member, "id", "") in explicit_ids)
        return matches[0] if len(matches) == 1 else None
    message_sources = set(_identity(message.source_handles))
    matches = tuple(
        member
        for member in members
        if set(_identity(getattr(member, "source_handles", ())))
        and set(_identity(getattr(member, "source_handles", ()))).issubset(message_sources)
    )
    return matches[0] if len(matches) == 1 else None


def _waler_facts(
    result: DXFImportResult,
    tolerances: GeometryTolerances,
) -> tuple[WalerEnvelopeFacts, ...]:
    """Adapt formal Waler lines through the canonical envelope extractor."""

    facts = []
    for waler in result.walers:
        line = (waler.world_start or waler.start, waler.world_end or waler.end)
        outcome = extract_waler_envelope_facts(
            (line,),
            tolerances,
            source_handles=waler.source_handles,
            component_key=waler.id,
            qualified_exterior_faces=(line,),
            provenance_kind="formal_current_geometry",
        )
        facts.extend(outcome.facts)
    return tuple(facts)


def project_strut_terminal_ambiguity(
    result: DXFImportResult,
    message: ValidationMessage,
    tolerances: GeometryTolerances,
) -> TerminalAmbiguityProjection | None:
    """Project one authoritative Strut ambiguity from topology plus ranking."""

    strut = _message_owner_by_source(tuple(result.struts), message)
    if not isinstance(strut, Strut):
        return None
    issues = tuple(
        item
        for item in strut.terminal_topology
        if item.reason_code == message.code and item.terminal_name
    )
    if not strut.terminal_topology_authoritative or len(issues) != 1:
        return None
    issue = issues[0]
    wanted = {_identity(identity) for identity in issue.competing_waler_source_handles}
    waler_by_identity = {
        _identity(waler.source_handles): waler
        for waler in result.walers
    }
    ranked = project_member_terminal_candidates(
        MemberGeometryFacts(
            role="strut",
            source_handles=_identity(strut.source_handles),
            axis=(strut.world_start or strut.start, strut.world_end or strut.end),
            allow_axis_extension=False,
        ),
        _waler_facts(result, tolerances),
        tolerances,
    )
    ranked_by_identity = {
        _identity(item.waler_source_handles): item
        for item in ranked
        if item.terminal_name == issue.terminal_name
    }
    candidates = []
    for identity in sorted(wanted):
        waler = waler_by_identity.get(identity)
        ranked_item = ranked_by_identity.get(identity)
        candidates.append(
            TerminalCandidateProjection(
                waler_id=waler.id if waler is not None else "",
                source_handles=identity,
                distance_mm=(ranked_item.distance_mm if ranked_item is not None else None),
                projection=(
                    ranked_item.provisional_intersection
                    if ranked_item is not None
                    else None
                ),
            )
        )
    if not candidates:
        return None
    adopted = strut.from_waler if issue.terminal_name == "start" else strut.to_waler
    return TerminalAmbiguityProjection(
        member_id=strut.id,
        terminal_name=issue.terminal_name,
        candidates=tuple(candidates),
        adopted_waler_id=adopted,
        formal_connection_exists=bool(adopted),
        authoritative=True,
    )


def project_column_association(
    result: DXFImportResult,
    message: ValidationMessage,
    tolerances: GeometryTolerances,
) -> ColumnAssociationProjection | None:
    """Rebuild current Column options through the canonical association helper."""

    column = _message_owner_by_source(tuple(result.columns), message)
    if not isinstance(column, AuxiliaryComponent):
        return None
    repair = ambiguous_column_repair_options(
        column,
        result.struts,
        tolerances,
        double_support_candidates=result.double_support_candidates,
    )
    options = repair.options or column_association_options(
        column,
        result.struts,
        tolerances,
    )
    if len(options) < 2:
        return None
    nearest = options[0][0]
    ambiguous = tuple(
        option
        for option in options
        if option[0] - nearest <= tolerances.ambiguous_connection_delta_mm
    )
    if len(ambiguous) < 2:
        return None
    return ColumnAssociationProjection(
        column_id=column.id,
        candidates=tuple(
            ColumnCandidateProjection(
                strut_id=strut_id,
                distance_mm=distance,
                station_mm=station,
                projection=projection,
            )
            for distance, strut_id, station, projection in ambiguous
        ),
        adopted_strut_id=column.associated_strut_id,
        manually_selected=column.selection_source != "auto",
    )


def project_waler_authority(
    result: DXFImportResult,
    message: ValidationMessage,
) -> WalerAuthorityProjection | None:
    """Read current Waler contact-face state without replaying competition."""

    message_sources = set(_identity(message.source_handles))
    walers = tuple(
        waler
        for waler in result.walers
        if set(_identity(waler.source_handles)).issubset(message_sources)
    )
    if not walers:
        return None
    return WalerAuthorityProjection(
        waler_ids=tuple(waler.id for waler in walers),
        authorities=tuple(waler.engineering_line_authority for waler in walers),
        contact_face_states=tuple(waler.contact_face_state for waler in walers),
    )


def project_current_waler_overlap(
    result: DXFImportResult,
    message: ValidationMessage,
    tolerances: GeometryTolerances,
) -> WalerOverlapProjection | None:
    """Project only the current active overlap represented by this diagnostic."""

    facts = _waler_facts(result, tolerances)
    by_identity = {fact.source_handles: fact.component_key for fact in facts}
    message_sources = set(_identity(message.source_handles))
    matches = tuple(
        overlap
        for overlap in find_significant_waler_overlaps(
            facts, tolerances, eligible_pair=(None if result.elevation_context is None else
                lambda first, second: result.elevation_context.compatible("waler", first, "waler", second)))
        if all(set(identity).issubset(message_sources) for identity in overlap.source_identities)
    )
    if len(matches) != 1:
        return None
    overlap = matches[0]
    return WalerOverlapProjection(
        waler_ids=tuple(by_identity.get(identity, "") for identity in overlap.source_identities),
        overlap_length_mm=overlap.overlap_length,
        overlap_ratio=overlap.overlap_ratio,
    )


__all__ = [
    "ColumnAssociationProjection",
    "ColumnCandidateProjection",
    "TerminalAmbiguityProjection",
    "TerminalCandidateProjection",
    "WalerAuthorityProjection",
    "WalerOverlapProjection",
    "project_column_association",
    "project_current_waler_overlap",
    "project_strut_terminal_ambiguity",
    "project_waler_authority",
]
