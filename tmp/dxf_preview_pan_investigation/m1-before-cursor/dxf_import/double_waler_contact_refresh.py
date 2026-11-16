"""Rebuild derived double-Waler contact permissions from current Review facts."""
from __future__ import annotations

from dataclasses import replace

from .double_waler_contacts import resolve_double_waler_contact_permissions
from .geometry import _line_segment_intersection_point
from .models import DXFImportResult, GeometryTolerances, ValidationMessage
from .waler_contact_face import (
    MemberGeometryFacts, TerminalTopologyIssue, WalerEnvelopeFacts,
    build_member_terminal_evidence, build_planar_side_evidence, resolve_waler_contact_faces,
)
from .waler_identity import waler_reference_identity, waler_subject_identity


def refresh_double_waler_contacts(
    result: DXFImportResult, tolerances: GeometryTolerances, *, reconnect: bool = False,
) -> DXFImportResult:
    """Revoke old paired authority before deriving new own-face permissions.

    Only proven source children are changed. Existing manual contact repairs
    remain authoritative, and pending manual decisions never mean zero links.
    The caller supplies world coordinates and stages the returned result.
    """
    doubles = tuple(waler for waler in result.walers if waler.double_waler is not None)
    if not doubles:
        return result
    by_id = {waler.id: waler for waler in result.walers}
    reviews = {review.waler_id: review for review in result.waler_contact_reviews}
    facts = []
    for waler in result.walers:
        line = waler.world_start, waler.world_end
        metadata = waler.double_waler
        review = reviews.get(waler.id)
        adopted = (review is not None and waler.has_formal_contact_face and (
            review.adopted_backfill_mm != review.original_backfill_mm
            or review.adopted_waler_width_mm != review.original_waler_width_mm)
            and (waler.engineering_line_authority != "paired_face"
                 or metadata.assembly_key not in result.double_waler_state.suppressed_assemblies))
        physical = metadata is not None and waler.engineering_line_authority != "manual_repair" and not adopted
        facts.append(WalerEnvelopeFacts(
            waler_subject_identity(waler), waler.source_handles,
            metadata.source_axis if physical else line,
            metadata.outer_faces if physical else (line,),
            waler.source_width if physical else 0.,
            metadata.outer_faces if physical else (line,),
            split_subject=waler.split_subject, double_waler=metadata,
        ))
    members = []
    blocked_handles = {tuple(override.source_handles) for override in result.pending_manual_overrides}
    for role, collection in (("strut", result.struts), ("brace", result.braces)):
        for member in collection:
            if tuple(member.source_handles) in blocked_handles:
                continue
            targets = tuple(by_id[identifier] for identifier in (member.from_waler, member.to_waler)
                            if identifier in by_id)
            members.append(MemberGeometryFacts(
                role, member.source_handles, (member.world_start, member.world_end),
                selected_waler_source_handles=(() if reconnect else tuple(
                    waler.source_handles for waler in targets if waler.split_subject is None)),
                selected_waler_subjects=(() if reconnect else tuple(
                    waler.split_subject for waler in targets if waler.split_subject is not None)),
            ))
    topology = build_member_terminal_evidence(
        members, facts, tolerances,
        eligible_relation=(None if result.elevation_context is None else lambda member, waler:
                           result.elevation_context.compatible(member.role, member, "waler", waler)),
    )
    pending_roots = {waler.source_handles for waler in doubles
                     if waler.source_handles in blocked_handles}
    # A pending relation to an explicit target is still a relation to review.
    pending_members = tuple(member for member in (*result.struts, *result.braces)
                            if tuple(member.source_handles) in blocked_handles)
    pending_roots.update(waler.source_handles for waler in doubles if any(
        waler.id in (member.from_waler, member.to_waler) for member in pending_members))
    pending_axes = tuple(MemberGeometryFacts(override.role, override.source_handles,
                        (override.world_start, override.world_end))
                         for override in result.pending_manual_overrides
                         if override.role in {"strut", "brace"}
                         and override.world_start is not None and override.world_end is not None)
    if pending_axes:
        pending_topology = build_member_terminal_evidence(pending_axes, facts, tolerances)
        pending_roots.update(item.waler_source_handles for item in pending_topology.evidence)
        pending_roots.update(handles for issue in pending_topology.issues
                             for handles in issue.competing_waler_source_handles)
    pending_roots.update(tuple(message.source_handles) for message in result.messages
                         if message.code == "ELEVATION_RELATION_REQUIRES_REVIEW")
    effective_corners = {connection.corner_brace_id for connection in result.corner_brace_connections}
    pending_roots.update(waler.source_handles for waler in doubles for corner in result.corner_braces
                         if corner.repair_provenance is not None and corner.id not in effective_corners
                         and corner.repair_provenance.target_waler_identity == waler_subject_identity(waler))
    from .source_exclusion import canonical_source_identity
    pending_roots.update(waler.source_handles for waler in doubles for override in result.pending_manual_overrides
                         if override.corner_brace_repair is not None
                         and override.corner_brace_repair.target_waler_identity in {
                             waler_subject_identity(waler), canonical_source_identity("waler", waler.source_handles)})
    if pending_roots:
        topology = replace(topology, issues=(*topology.issues, TerminalTopologyIssue(
            "error", "DOUBLE_WALER_CONTACT_REQUIRES_REVIEW", "雙圍令尚有待確認連接。", "waler", (),
            tuple(sorted(pending_roots)),
        )))
    planar = build_planar_side_evidence(members, facts, topology, tolerances,
        eligible_relation=(None if result.elevation_context is None else lambda member, waler:
                           result.elevation_context.compatible(member.role, member, 'waler', waler)))
    contact = resolve_waler_contact_faces(facts, planar.evidence, tolerances)
    contact = resolve_double_waler_contact_permissions(facts, topology, contact, result.double_waler_state, tolerances)
    resolved = {waler_reference_identity(item.source_handles, item.waler_subject): item
                for item in contact.resolutions}
    updated = {}
    for waler in doubles:
        if waler.engineering_line_authority == "manual_repair":
            continue
        resolution = resolved.get(waler_subject_identity(waler))
        line = resolution.selected_face if resolution is not None else waler.double_waler.source_axis
        updated[waler.id] = replace(waler, start=line[0], end=line[1], world_start=line[0], world_end=line[1],
            local_start=line[0], local_end=line[1],
            contact_face_state=resolution.contact_face_state if resolution else "provisional",
            engineering_line_authority=resolution.engineering_line_authority if resolution else "automatic")
    walers = tuple(updated.get(waler.id, waler) for waler in result.walers)
    own_targets = {waler_subject_identity(waler): waler for waler in walers if waler.has_formal_contact_face}
    evidence = {(item.member_role, item.member_source_handles, item.terminal_name): item
                for item in topology.unique_evidence}

    def refresh_member(role, member):
        points = [member.world_start, member.world_end]
        identifiers = [member.from_waler, member.to_waler]
        for index, terminal in enumerate(("start", "end")):
            item = evidence.get((role, member.source_handles, terminal))
            target = own_targets.get(waler_reference_identity(item.waler_source_handles, item.waler_subject)) if item else None
            if target is not None and target.double_waler is not None:
                point = _line_segment_intersection_point((member.world_start, member.world_end),
                                                         (target.world_start, target.world_end),
                                                         tolerances.endpoint_tolerance_mm)
                if point is not None:
                    identifiers[index], points[index] = target.id, point
            elif identifiers[index] in updated and not updated[identifiers[index]].has_formal_contact_face:
                identifiers[index] = ""
        if role == "brace" and not all(identifiers):
            identifiers = ["", ""]
            points = [member.world_start, member.world_end]
        return replace(member, start=points[0], end=points[1], world_start=points[0], world_end=points[1],
                       local_start=points[0], local_end=points[1], from_waler=identifiers[0], to_waler=identifiers[1])

    roots = {waler.source_handles for waler in doubles}
    codes = {"WALER_CONTACT_FACE_UNRESOLVED", "WALER_CONTACT_FACE_AMBIGUOUS"}
    messages = tuple(message for message in result.messages
                     if not (message.source_handles in roots and message.code in codes))
    messages += tuple(ValidationMessage(issue.severity, issue.code, issue.message, "waler", issue.source_handles)
                      for issue in contact.issues if issue.source_handles in roots)
    contact_reviews = tuple(replace(review, support_normal_world=None,
                                   baseline_contact_start=updated[review.waler_id].world_start,
                                   baseline_contact_end=updated[review.waler_id].world_end)
                            if review.waler_id in updated and not updated[review.waler_id].has_formal_contact_face
                            else review for review in result.waler_contact_reviews)
    return replace(result, walers=walers, waler_contact_reviews=contact_reviews,
                   struts=tuple(refresh_member("strut", member) for member in result.struts),
                   braces=tuple(refresh_member("brace", member) for member in result.braces), messages=messages)
