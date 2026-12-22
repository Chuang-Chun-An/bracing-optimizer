"""Narrow contact permissions for two independently proven Waler components."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
import math
from typing import Sequence, TYPE_CHECKING

if TYPE_CHECKING:
    from .waler_pair_permission_context import WalerPairPermissionScope

from .double_waler_models import DoubleWalerState
from .geometry import Point, _align_line_direction, _dot, _line_segment_intersection_point, _midpoint, _unit, _vector
from .models import GeometryTolerances
from .waler_contact_face import (
    NUMERICAL_GEOMETRY_PRECISION_MM, MemberTerminalEvidence, TerminalIdentityState,
    TerminalTopologyOutcome, WalerContactOutcome, WalerContactResolution,
    WalerEnvelopeFacts, WalerTerminalRelation,
)
from .waler_identity import waler_reference_identity, waler_subject_identity


RankedTerminal = tuple[float, tuple[str, ...], WalerTerminalRelation, Point]


def first_double_waler_contacts(
    ranked: Sequence[RankedTerminal], axis: tuple[Point, Point], terminal_name: str,
    tolerances: GeometryTolerances,
) -> tuple[RankedTerminal, ...]:
    """Resolve only sibling choice after all existing relation qualifications.

    Other Waler competitors remain in the original ranked collection. Equal or
    unmeasurable first surfaces retain the original conservative ambiguity.
    """
    body = axis[1] if terminal_name == "start" else axis[0]
    terminal = axis[0] if terminal_name == "start" else axis[1]
    direction = _unit(body, terminal)
    if direction is None:
        return tuple(ranked)
    groups: dict[str, list[RankedTerminal]] = defaultdict(list)
    for item in ranked:
        if item[2].double_waler is not None:
            groups[item[2].double_waler.assembly_key].append(item)
    excluded: set[str] = set()
    for members in groups.values():
        if len(members) != 2 or {item[2].double_waler.slot for item in members} != {0, 1}:
            continue
        first_hits = []
        for item in members:
            depths = [depth for face in item[2].distance_segments
                      if (point := _line_segment_intersection_point((body, terminal), face,
                                                                     tolerances.endpoint_tolerance_mm)) is not None
                      if (depth := _dot(_vector(body, point), direction)) >= -NUMERICAL_GEOMETRY_PRECISION_MM]
            if not depths:
                break
            first_hits.append((min(depths), item))
        if len(first_hits) != 2:
            continue
        first_hits.sort(key=lambda item: item[0])
        if first_hits[1][0] - first_hits[0][0] > NUMERICAL_GEOMETRY_PRECISION_MM:
            excluded.add(waler_subject_identity(first_hits[1][1][2]))
    return tuple(item for item in ranked if waler_subject_identity(item[2]) not in excluded)


def resolve_double_waler_contact_permissions(
    facts: Sequence[WalerEnvelopeFacts], topology: TerminalTopologyOutcome,
    contact: WalerContactOutcome, state: DoubleWalerState = DoubleWalerState(),
    tolerances: GeometryTolerances | None = None,
    *, permission_scope: WalerPairPermissionScope | None = None,
) -> WalerContactOutcome:
    """Grant own paired faces or own layout axes without inventing relations."""
    tolerances = tolerances or GeometryTolerances()
    groups: dict[str, list[WalerEnvelopeFacts]] = defaultdict(list)
    for fact in facts:
        if fact.double_waler is not None:
            groups[fact.double_waler.assembly_key].append(fact)
    by_subject: dict[str, list[MemberTerminalEvidence]] = defaultdict(list)
    for item in topology.evidence:
        by_subject[waler_reference_identity(item.waler_source_handles, item.waler_subject)].append(item)
    resolutions = {waler_reference_identity(item.source_handles, item.waler_subject): item
                   for item in contact.resolutions}
    completed_roots = set()
    for assembly, members in groups.items():
        if len(members) != 2:
            continue
        if (assembly in state.suppressed_assemblies if permission_scope is None
                else not permission_scope.allows(members)):
            continue
        if {member.double_waler.slot for member in members} != {0, 1}:
            continue
        keys = [waler_subject_identity(member) for member in members]
        related = [by_subject.get(key, ()) for key in keys]
        pending = any(tuple(members[0].source_handles) in issue.competing_waler_source_handles
                      for issue in topology.issues)
        if permission_scope is not None:
            pending = pending or any(assessment.completion_blocked
                and set(assessment.subjects) == set(keys) for assessment in permission_scope.relationships)
        if not any(related) and not pending:
            for member, key in zip(members, keys):
                if key in resolutions:
                    continue  # A proven planar face stays a face, without granting a connection.
                resolutions[key] = WalerContactResolution(
                    member.source_handles, member.provisional_axis, member.provisional_axis, 0,
                    waler_subject=member.split_subject, contact_face_state="not_applicable",
                    engineering_line_authority="paired_axis",
                )
        else:
            owners = [index for index, evidence in enumerate(related)
                      if any(item.identity_state is TerminalIdentityState.UNIQUE for item in evidence)]
            if len(owners) == 1:
                owner_index = owners[0]
                partner_index = 1 - owner_index
                owner = resolutions.get(keys[owner_index])
                partner_pending_excluded = (permission_scope is not None
                    and permission_scope.excludes_pending(keys[partner_index]))
                if owner is not None and not related[partner_index] and (not pending or partner_pending_excluded):
                    owner_axis = _unit(*owner.provisional_axis)
                    partner = members[partner_index]
                    if owner_axis is not None:
                        side_sign = owner.side_sign
                        if not side_sign:
                            left = (-owner_axis[1], owner_axis[0])
                            signs = {1 if value > 0 else -1 for item in related[owner_index]
                                     if (direction := _unit(item.provisional_intersection, item.body_point)) is not None
                                     if abs(value := _dot(direction, left)) > math.sin(math.radians(
                                         tolerances.parallel_angle_tolerance_deg))}
                            if len(signs) != 1:
                                continue
                            side_sign = signs.pop()
                        normal = (-owner_axis[1] * side_sign, owner_axis[0] * side_sign)
                        selected = max(partner.outer_faces,
                                       key=lambda face: _dot(_midpoint(*face), normal))
                        partner_axis = _unit(*partner.provisional_axis)
                        assert partner_axis is not None
                        sign = 1 if _dot((-partner_axis[1], partner_axis[0]), normal) > 0 else -1
                        resolutions[keys[partner_index]] = WalerContactResolution(
                            partner.source_handles, _align_line_direction(selected, partner.provisional_axis), partner.provisional_axis, sign,
                            waler_subject=partner.split_subject, engineering_line_authority="paired_face",
                        )
        if all(key in resolutions for key in keys):
            completed_roots.add(tuple(members[0].source_handles))
    issues = tuple(issue for issue in contact.issues if not (
        issue.source_handles in completed_roots
        and issue.code in {"WALER_CONTACT_FACE_UNRESOLVED", "WALER_CONTACT_FACE_AMBIGUOUS"}))
    return replace(contact, resolutions=tuple(resolutions.values()), issues=issues)
