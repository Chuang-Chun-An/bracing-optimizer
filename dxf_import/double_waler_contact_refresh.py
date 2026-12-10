"""Rebuild derived double-Waler contact permissions from current Review facts."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .waler_pair_permission_context import WalerPairPermissionScope

from .double_waler_contacts import resolve_double_waler_contact_permissions
from .geometry import _line_segment_intersection_point
from .models import DXFImportResult, GeometryTolerances, ValidationMessage
from .waler_contact_face import (
    MemberGeometryFacts, TerminalTopologyIssue, WalerEnvelopeFacts,
    build_member_terminal_evidence, build_planar_side_evidence, resolve_waler_contact_faces,
    WalerContactOutcome, TerminalTopologyOutcome,
)
from .waler_identity import waler_reference_identity, waler_subject_identity


def refresh_double_waler_contacts(
    result: DXFImportResult, tolerances: GeometryTolerances, *, reconnect: bool = False,
) -> DXFImportResult:
    """Existing automatic path; explicit-setting staging uses the scoped port."""
    return _derive_double_waler_contacts(result, tolerances, reconnect=reconnect).result


@dataclass(frozen=True)
class ConfiguredWalerContacts:
    result: DXFImportResult
    contact: WalerContactOutcome | None = None
    topology: TerminalTopologyOutcome | None = None


def _source_member_axis(member):
    """Use the selected source line before any contact endpoint snapping.

    Explicit manual geometry remains authoritative. A unique saved source
    candidate is recognition evidence, not a previous paired layout line.
    """
    candidates = tuple(candidate for candidate in member.line_candidates
                       if candidate.id == member.selected_candidate_id)
    if member.selection_source == 'auto' and len(candidates) == 1:
        return candidates[0].world_start, candidates[0].world_end
    return member.world_start, member.world_end


def derive_configured_double_waler_contacts(
    result: DXFImportResult, tolerances: GeometryTolerances, scope: WalerPairPermissionScope,
) -> ConfiguredWalerContacts:
    """Private operation-local port; does not change durable auto exclusions."""
    scope.require_current(result, tolerances)
    return _derive_double_waler_contacts(result, tolerances, permission_scope=scope)


def derive_source_double_waler_contacts(
    result: DXFImportResult, tolerances: GeometryTolerances,
) -> ConfiguredWalerContacts:
    """Read current own-source evidence with all paired grants disabled."""
    return _derive_double_waler_contacts(result, tolerances, source_only=True)


def _derive_double_waler_contacts(
    result: DXFImportResult, tolerances: GeometryTolerances, *, reconnect: bool = False,
    permission_scope: WalerPairPermissionScope | None = None,
    source_only: bool = False,
) -> ConfiguredWalerContacts:
    """Revoke old paired authority before deriving new own-face permissions.

    Only proven source children are changed. Existing manual contact repairs
    remain authoritative, and pending manual decisions never mean zero links.
    The caller supplies world coordinates and stages the returned result.
    """
    doubles = tuple(waler for waler in result.walers if waler.double_waler is not None)
    if not doubles:
        return ConfiguredWalerContacts(result)
    scoped_subjects = set()
    if permission_scope is not None:
        groups = {}
        for member in doubles:
            groups.setdefault(member.double_waler.assembly_key, []).append(member)
        scoped_subjects = {waler_subject_identity(member) for members in groups.values()
                           if permission_scope.allows(members) for member in members}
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
                 or (not source_only and metadata.assembly_key not in result.double_waler_state.suppressed_assemblies
                     if permission_scope is None else waler_subject_identity(waler) in scoped_subjects)))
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
                role, member.source_handles, _source_member_axis(member),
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
    if not source_only:
        contact = resolve_double_waler_contact_permissions(facts, topology, contact, result.double_waler_state, tolerances,
                                                           permission_scope=permission_scope)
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
    refreshed = replace(result, walers=walers, waler_contact_reviews=contact_reviews,
                   struts=tuple(refresh_member("strut", member) for member in result.struts),
                   braces=tuple(refresh_member("brace", member) for member in result.braces), messages=messages)
    return ConfiguredWalerContacts(refreshed, contact, topology)
