"""Revalidate current Review relations without owning elevation assignments."""

from __future__ import annotations

from dataclasses import replace
from typing import Mapping, Sequence

from .candidate_points import (associate_components_to_struts, attach_corner_braces_to_struts,
                               rebuild_candidate_points_for_components, connect_components_to_walers,
                               annotate_brace_elevation_blocks)
from .models import (ColumnAssociationDecision, DXFImportResult, GeometryTolerances,
                     COMPONENT_ASSOCIATION_CODES, CONNECTION_VALIDATION_CODES, ValidationMessage)
from .source_exclusion import canonical_source_identity
from .support_pairing import DoubleSupportSourceIdentity, rebuild_double_support_projection
from .validation import validate_duplicate_engineering_members
from .waler_contact_adjustment import build_corner_brace_connections


# Recognition-time reasons that explain why a terminal stayed unconnected.
SPECIFIC_CONNECTION_REASON_CODES = frozenset({
    "AMBIGUOUS_WALER_CONNECTION",
    "AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION",
    "BRACE_ONE_END_NOT_CONNECTED",
    "BRACE_SAME_WALER_CONNECTION",
})


def _retain_specific_connection_reasons(
    result: DXFImportResult, struts: Sequence, braces: Sequence,
    regenerated: Sequence[ValidationMessage],
) -> list[ValidationMessage]:
    """Keep recognition-time reasons for unchanged, still unconnected members.

    The committed reconnection only knows connected/unconnected and would
    replace a specific reason with a generic one. For each Strut/Brace whose
    committed pair is unchanged and still incomplete, and whose recognition
    messages include a specific reason, those original connection messages
    replace the regenerated ones. Changed connections always use new messages.
    """
    original = {member.id: (member.from_waler, member.to_waler)
                for member in (*result.struts, *result.braces)}

    def owned(message: ValidationMessage, role: str, member) -> bool:
        return (message.role == role and bool(member.source_handles)
                and set(member.source_handles) <= set(message.source_handles))

    kept: list[ValidationMessage] = []
    replaced: list[tuple[str, object]] = []
    for role, member in (*(("strut", item) for item in struts), *(("brace", item) for item in braces)):
        pair = (member.from_waler, member.to_waler)
        if pair != original.get(member.id) or all(pair):
            continue
        reasons = [message for message in result.messages
                   if message.code in CONNECTION_VALIDATION_CODES and owned(message, role, member)]
        if not any(message.code in SPECIFIC_CONNECTION_REASON_CODES for message in reasons):
            continue
        replaced.append((role, member))
        kept.extend(reasons)
    retained = [message for message in regenerated
                if not any(owned(message, role, member) for role, member in replaced)]
    return [*retained, *kept]


def revalidate_elevation_relations(
    result: DXFImportResult, tolerances: GeometryTolerances, *, reconnect: bool = False,
    column_decisions: Sequence[ColumnAssociationDecision] = (),
    double_support_decisions: Mapping[DoubleSupportSourceIdentity, bool] | None = None,
) -> DXFImportResult:
    """Stage relation effects; manual targets remain exact source decisions."""
    if double_support_decisions is not None:
        result = replace(result, double_support_auto_decisions=tuple(sorted(double_support_decisions.items())))
    from .double_waler_contact_refresh import refresh_double_waler_contacts
    result = refresh_double_waler_contacts(result, tolerances, reconnect=reconnect)
    if result.elevation_context is None:
        from .candidate_points import rebuild_component_associations
        # Without elevation data a non-formal contact face is still explained
        # on retained Brace messages (explain-provisional-waler-brace-endpoints D3).
        result = replace(result, messages=tuple(annotate_brace_elevation_blocks(
            result.messages, result.braces, result.walers, None, tolerances)))
        return rebuild_component_associations(result, tolerances, column_decisions=column_decisions)
    committed = None if reconnect else {
        member.id: (member.from_waler, member.to_waler) for member in (*result.struts, *result.braces)
    }
    struts, braces, connection_messages = connect_components_to_walers(
        result.struts, result.braces, result.walers, tolerances,
        committed_connections=committed, atomic_brace_connections=True, elevation_context=result.elevation_context,
        ambiguous_strut_terminals="unresolved" if reconnect else "adopt_nearest",
    )
    blocked = {(override.role, canonical_source_identity(override.role, override.source_handles))
               for override in result.pending_manual_overrides
               if override.geometry_selection_source or override.has_waler_contact_input}
    blocked_walers = {member.id for member in result.walers
                      if ("waler", canonical_source_identity("waler", member.source_handles)) in blocked}
    def withdraw(role, member):
        pair = (member.from_waler, member.to_waler)
        if (role, canonical_source_identity(role, member.source_handles)) in blocked:
            pair = ("", "")
        else:
            pair = tuple(identifier if identifier not in blocked_walers else "" for identifier in pair)
        if role == "brace" and not all(pair):
            pair = ("", "")
        changes = dict(from_waler=pair[0], to_waler=pair[1])
        if role == "strut" and pair != (member.from_waler, member.to_waler):
            changes.update(terminal_topology=(), terminal_topology_authoritative=True)
        return replace(member, **changes)
    struts = tuple(withdraw("strut", member) for member in struts)
    braces = tuple(withdraw("brace", member) for member in braces)
    if not reconnect:
        connection_messages = _retain_specific_connection_reasons(
            result, struts, braces, connection_messages)
        # Retained recognition-time reasons get the same explain-only
        # elevation note as regenerated ones (idempotent).
        connection_messages = annotate_brace_elevation_blocks(
            connection_messages, braces, result.walers, result.elevation_context, tolerances)
    stage = rebuild_double_support_projection(replace(result, struts=struts, braces=braces), tolerances)
    pairs = stage.double_support_candidates
    struts, columns, beams, associations, association_messages = associate_components_to_struts(
        struts, stage.columns, stage.beams, tolerances, braces=braces,
        double_support_candidates=pairs, column_decisions=column_decisions,
        source_fingerprint=stage.source_fingerprint, elevation_context=stage.elevation_context,
    )
    struts = attach_corner_braces_to_struts(struts, stage.walers, stage.corner_braces, tolerances,
                                          elevation_context=stage.elevation_context)
    stage = replace(stage, struts=struts, columns=columns, beams=beams,
                    double_support_candidates=pairs, component_associations=associations,
                    beam_crossings=tuple(crossing for beam in beams for crossing in beam.crossings))
    connections, corner_messages = build_corner_brace_connections(stage, tolerances)
    effective_corners = {connection.corner_brace_id for connection in connections}
    manual_corner_messages = tuple(ValidationMessage(
        "error", "ELEVATION_RELATION_REQUIRES_REVIEW",
        f"{corner.id} 的人工圍令／支撐關係未通過目前高程或幾何檢核；原指定對象保留待確認。",
        "corner_brace", corner.source_handles, (corner.id,),
    ) for corner in stage.corner_braces if corner.repair_provenance is not None and corner.id not in effective_corners)
    duplicate_messages = validate_duplicate_engineering_members(
        (stage.walers, struts, braces, columns, beams, stage.corner_braces), tolerances,
        elevation_context=stage.elevation_context,
    )
    connected_braces = {brace.id: brace for brace in braces if brace.from_waler and brace.to_waler}
    def retained_extension(message: ValidationMessage) -> bool:
        if message.code != "BRACE_AXIS_EXTENDED_TO_WALER":
            return False
        if len(message.member_ids) >= 2:
            brace = connected_braces.get(message.member_ids[0])
            return brace is not None and message.member_ids[1] in (brace.from_waler, brace.to_waler)
        # Recognition emits this evidence before formal IDs exist. Retain it
        # only while both exact sources still form an effective connection.
        handles = set(message.source_handles)
        return any(brace.source_handles and set(brace.source_handles) <= handles
                   and any(waler.source_handles and set(waler.source_handles) <= handles
                           for waler in stage.walers
                           if waler.id in (brace.from_waler, brace.to_waler))
                   for brace in connected_braces.values())

    retained = tuple(message for message in stage.messages
                     if (message.code not in COMPONENT_ASSOCIATION_CODES | CONNECTION_VALIDATION_CODES
                         or retained_extension(message))
                     and message.code not in {"DUPLICATE_ENGINEERING_COMPONENT", "CORNER_BRACE_CONNECTION_INVALID",
                                              "ELEVATION_RELATION_REQUIRES_REVIEW"}
                     and not (message.code.startswith("BIM_JOIST_") and any(
                         set(message.source_handles).intersection(beam.source_handles)
                         for beam in beams if beam.joist_assembly_key)))
    pending_messages = tuple(ValidationMessage(
        "error", "ELEVATION_RELATION_REQUIRES_REVIEW",
        "人工指定關係已失效；原決策保留待確認，不自動改選。", override.role, override.source_handles,
    ) for override in stage.pending_manual_overrides)
    stage = replace(stage, corner_brace_connections=connections,
        messages=(*retained, *connection_messages, *association_messages, *corner_messages,
                  *duplicate_messages, *pending_messages, *manual_corner_messages))
    stage = rebuild_candidate_points_for_components(stage,
        tuple(member.id for member in (*stage.walers, *stage.struts, *stage.braces,
                                        *stage.columns, *stage.beams, *stage.corner_braces)),
        tolerances, selection_source=None)
    from .elevation_missing_diagnostics import explain_missing_elevations
    return explain_missing_elevations(stage, tolerances)
