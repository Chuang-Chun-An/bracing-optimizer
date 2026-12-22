"""Rebuild exact current Waler subjects through the canonical terminal core."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from bracing_optimizer.domain.waler_connection import waler_connection_station
from .models import DXFImportResult, GeometryTolerances, StrutTerminalTopology
from .source_exclusion import canonical_source_identity
from .waler_contact_face import (
    CanonicalWalerContactLine, MemberGeometryFacts, build_manual_member_terminal_evidence,
    build_brace_terminal_verdicts_from_contact_lines,
)
from .waler_identity import waler_reference_identity, waler_subject_identity
from .waler_split import (
    ProtectedCornerRelation, ProtectedDoubleSupport, ProtectedTerminalRelation, effective_double_supports,
    protected_corner_relation_evidence, staged_corner_relation_evidence, world_line,
)


@dataclass(frozen=True)
class RelationTransfer:
    member_identity: str
    terminal_name: str
    old_subject: str
    new_subject: str


def rebuild_split_relations(
    baseline: DXFImportResult, stage: DXFImportResult, removed_subjects: frozenset[str],
    replacement_subjects: frozenset[str], tolerances: GeometryTolerances,
) -> tuple[DXFImportResult, tuple[RelationTransfer, ...]]:
    """No source recognition or face selection; no affected edge may vanish."""
    old_walers = {member.id: member for member in baseline.walers}
    new_walers = {waler_subject_identity(member): member for member in stage.walers}
    lines = tuple(CanonicalWalerContactLine(member.source_handles, world_line(member), member.split_subject)
                  for member in stage.walers if member.has_formal_contact_face)
    affected = {(role, member.id) for role, members in (("strut", baseline.struts), ("brace", baseline.braces))
                for member in members if any(identifier in old_walers and
                    waler_subject_identity(old_walers[identifier]) in removed_subjects
                    for identifier in (member.from_waler, member.to_waler))}
    facts = tuple(MemberGeometryFacts(role, member.source_handles, world_line(member), allow_axis_extension=False)
                  for role, members in (("strut", baseline.struts), ("brace", baseline.braces))
                  for member in members if (role, member.id) in affected)
    topology = build_manual_member_terminal_evidence(facts, lines, tolerances,
        eligible_relation=(None if stage.elevation_context is None else lambda member, waler:
                           stage.elevation_context.compatible(member.role, member, "waler", waler)))
    verdicts = build_brace_terminal_verdicts_from_contact_lines(facts, topology, lines, tolerances)
    verdict_by_source = {verdict.member_source_handles: verdict for verdict in verdicts}
    transfers: list[RelationTransfer] = []

    def rebuild(role, member):
        if (role, member.id) not in affected:
            return member
        resolved = tuple(item for item in topology.unique_evidence if item.member_role == role
                         and item.member_source_handles == tuple(sorted(member.source_handles)))
        if any(issue.role == role and issue.source_handles == tuple(sorted(member.source_handles))
               for issue in topology.issues):
            raise ValueError(f"{member.id} 切割後無法唯一連接有限子段。")
        if role == "brace":
            verdict = verdict_by_source.get(tuple(sorted(member.source_handles)))
            if verdict is None or not verdict.is_resolved:
                raise ValueError(f"{member.id} 切割後失去正式斜撐連接。")
        start, end = world_line(member)
        reverse = start > end  # The canonical core normalizes its terminal order.
        identifiers, rows = [], []
        for name, old_identifier, point in (("start", member.from_waler, start), ("end", member.to_waler, end)):
            canonical_name = ("end" if name == "start" else "start") if reverse else name
            terminal = tuple(item for item in resolved if item.terminal_name == canonical_name)
            old_waler = old_walers.get(old_identifier)
            old_subject = waler_subject_identity(old_waler) if old_waler is not None else ""
            if old_subject not in removed_subjects:
                # Other terminals remain exact committed decisions. An absent
                # unrelated connection must not be opportunistically created.
                identifiers.append(old_identifier)
                rows.extend(row for row in getattr(member, "terminal_topology", ()) if row.terminal_name == name)
                if role == "strut" and not member.terminal_topology_authoritative and old_waler is not None:
                    rows.append(StrutTerminalTopology(name, old_waler.source_handles, waler_subject=old_waler.split_subject))
                continue
            if len(terminal) != 1:
                raise ValueError(f"{member.id} {name} 既有連接無法唯一轉接。")
            evidence = terminal[0]
            subject = waler_reference_identity(evidence.waler_source_handles, evidence.waler_subject)
            target = new_walers.get(subject)
            if subject not in replacement_subjects or target is None or waler_connection_station(*world_line(target), point) is None:
                raise ValueError(f"{member.id} {name} 既有連接被改指其他圍令。")
            identifiers.append(target.id)
            rows.append(StrutTerminalTopology(name, target.source_handles, waler_subject=target.split_subject))
            transfers.append(RelationTransfer(canonical_source_identity(role, member.source_handles), name, old_subject, subject))
        changes = {"from_waler": identifiers[0], "to_waler": identifiers[1]}
        if role == "strut":
            changes.update(terminal_topology=tuple(rows), terminal_topology_authoritative=True)
        return replace(member, **changes)

    struts = tuple(rebuild("strut", member) for member in stage.struts)
    braces = tuple(rebuild("brace", member) for member in stage.braces)
    corners = []
    runtime_positions = dict(stage._corner_brace_contact_positions)

    def transfer_position(body_signature):
        position = runtime_positions.get(body_signature)
        if position is None:
            return None
        affected = tuple(
            contributor
            for contributor in position.contributors
            if waler_reference_identity(contributor.source_handles, contributor.subject)
            in removed_subjects
        )
        if not affected:
            return position
        if len(position.contributors) != 1:
            raise ValueError("角撐接觸位置有多個 contributors，不能任選一筆轉接。")
        options = tuple(
            member for key, member in new_walers.items()
            if key in replacement_subjects
            and waler_connection_station(*world_line(member), position.point) is not None
        )
        if len(options) != 1:
            raise ValueError("角撐有限交點無法唯一轉接子段。")
        contributor = replace(
            position.contributors[0],
            source_handles=options[0].source_handles,
            subject=options[0].split_subject,
            line=world_line(options[0]),
        )
        return replace(position, contributors=(contributor,))

    def transfer_assessment(assessment):
        if assessment is None:
            return None
        transfer_position(assessment.body_signature)
        old_subject = waler_reference_identity(assessment.waler_source_handles, assessment.waler_subject)
        if old_subject not in removed_subjects:
            return assessment
        point = assessment.finite_intersections[0]
        options = tuple(member for key, member in new_walers.items() if key in replacement_subjects
                        and waler_connection_station(*world_line(member), point) is not None)
        if len(options) != 1:
            raise ValueError("角撐有限交點無法唯一轉接子段。")
        return replace(assessment, waler_subject=options[0].split_subject)
    for corner in stage.corner_braces:
        provenance = corner.repair_provenance
        if provenance is not None and provenance.target_waler_identity in removed_subjects:
            old_connections = tuple(c for c in baseline.corner_brace_connections if c.corner_brace_id == corner.id)
            candidates = tuple(w for key, w in new_walers.items() if key in replacement_subjects and
                any(waler_connection_station(*world_line(w), c.baseline_waler_attachment) is not None for c in old_connections))
            if len(candidates) != 1:
                raise ValueError(f"{corner.id} 的人工角撐目標無法唯一轉接。")
            corner = replace(corner, repair_provenance=replace(provenance,
                target_waler_identity=waler_subject_identity(candidates[0])))
        corners.append(replace(corner, relationship_assessment=transfer_assessment(corner.relationship_assessment)))
    brace_by_id = {member.id: member for member in braces}
    baselines = tuple(replace(item, from_waler_id=brace_by_id[item.brace_id].from_waler,
        to_waler_id=brace_by_id[item.brace_id].to_waler) if item.brace_id in brace_by_id else item
        for item in stage.brace_adjustment_baselines)
    stage = replace(stage, struts=struts, braces=braces, corner_braces=tuple(corners), brace_adjustment_baselines=baselines,
                    corner_brace_relationship_assessments=tuple(map(transfer_assessment, stage.corner_brace_relationship_assessments)),
                    _corner_brace_contact_positions=tuple(
                        (body_signature, transfer_position(body_signature))
                        for body_signature, _position in stage._corner_brace_contact_positions
                    ))
    from .elevation_relations import revalidate_elevation_relations
    stage = revalidate_elevation_relations(stage, tolerances)
    # Existing source-bound Strut distances are inputs too. Rebuilding derived
    # corner scalars must not silently clear an otherwise valid legacy input.
    old_struts = {canonical_source_identity("strut", member.source_handles): member for member in baseline.struts}
    old_by_id = {member.id: member for member in baseline.walers}
    new_by_id = {member.id: member for member in stage.walers}
    def retain_distances(member):
        identity = canonical_source_identity("strut", member.source_handles)
        original = old_struts.get(identity)
        if original is None:
            return member
        changes = {}
        for transfer in transfers:
            if transfer.member_identity != identity:
                continue
            prefix = "from" if transfer.terminal_name == "start" else "to"
            if any(connection.strut_id == member.id and connection.strut_endpoint_name == prefix
                   for connection in (*baseline.corner_brace_connections, *stage.corner_brace_connections)):
                continue
            old_target = old_by_id.get(original.from_waler if prefix == "from" else original.to_waler)
            new_target = new_by_id.get(member.from_waler if prefix == "from" else member.to_waler)
            if old_target is None or new_target is None:
                continue
            a, b = world_line(old_target)
            c, d = world_line(new_target)
            reverse = (b[0]-a[0])*(d[0]-c[0]) + (b[1]-a[1])*(d[1]-c[1]) < 0
            for direction in ("start", "end"):
                old_direction = ("end" if direction == "start" else "start") if reverse else direction
                changes[f"{prefix}_brace_to_waler_{direction}_len"] = getattr(original, f"{prefix}_brace_to_waler_{old_direction}_len")
        return replace(member, **changes)
    stage = replace(stage, struts=tuple(map(retain_distances, stage.struts)))
    return stage, tuple(transfers)


def validate_preserved_forbidden_points(before, after, transfers) -> None:
    for point in before:
        matches = tuple(transfer for transfer in transfers
            if transfer.member_identity == point.host_member_identity
            and transfer.terminal_name == point.host_terminal_name
            and transfer.old_subject == point.reference.subject_key)
        if len(matches) != 1:
            raise ValueError("既有禁止點缺少完整的子段轉接證據。")
        if not any(current.member_identity == point.member_identity
                   and current.host_member_identity == point.host_member_identity
                   and current.host_terminal_name == point.host_terminal_name
                   and current.offset_mm == point.offset_mm
                   and current.reference.subject_key == matches[0].new_subject
                   for current in after):
            raise ValueError("切割後遺失了既有有效禁止點或來源限制。")


def validate_preserved_relations(
    required: tuple[ProtectedTerminalRelation, ...], stage: DXFImportResult,
    transfers: tuple[RelationTransfer, ...],
) -> None:
    walers = {member.id: member for member in stage.walers}
    for relation in required:
        members = stage.struts if relation.member_role == "strut" else stage.braces
        matches = tuple(member for member in members if canonical_source_identity(relation.member_role, member.source_handles)
                        == relation.member_identity)
        mapping = tuple(t for t in transfers if t.member_identity == relation.member_identity
                        and t.terminal_name == relation.terminal_name and t.old_subject == relation.waler_subject)
        if len(matches) != 1 or len(mapping) != 1:
            raise ValueError("既有必要連接沒有完整的一對一轉接證據。")
        member = matches[0]
        identifier = member.from_waler if relation.terminal_name == "start" else member.to_waler
        target = walers.get(identifier)
        point = world_line(member)[0 if relation.terminal_name == "start" else 1]
        if (target is None or waler_subject_identity(target) != mapping[0].new_subject or point != relation.point
                or waler_connection_station(*world_line(target), point) is None):
            raise ValueError("切割後遺失或改派了既有必要連接。")


def validate_preserved_double_supports(
    before: tuple[ProtectedDoubleSupport, ...], stage: DXFImportResult,
    transfers: tuple[RelationTransfer, ...],
) -> None:
    after = {(pair.source_pair, pair.origin): pair for pair in effective_double_supports(stage)}
    for pair in before:
        current = after.get((pair.source_pair, pair.origin))
        if current is None:
            raise ValueError("切割會使既有有效雙路支撐失效，禁止切割。")
        expected = []
        for member, topology in zip(pair.source_pair, pair.lane_topologies):
            lane_transfers = {transfer.old_subject: transfer.new_subject for transfer in transfers
                              if transfer.member_identity == member}
            expected.append(tuple(sorted(lane_transfers.get(subject, subject) for subject in topology)))
        if current.lane_topologies != tuple(expected) or expected[0] != expected[1]:
            raise ValueError("切割使雙路支撐兩路改指不同子段，禁止切割。")
        if current.shared_effects != pair.shared_effects or current.shared_layout != pair.shared_layout:
            raise ValueError("切割改變了既有雙路共享限制或關聯效果，禁止切割。")


def validate_preserved_corner_relations(required: tuple[ProtectedCornerRelation, ...], stage: DXFImportResult,
                                        transfers: tuple[RelationTransfer, ...]) -> None:
    walers = {member.id: member for member in stage.walers}
    struts = {member.id: canonical_source_identity("strut", member.source_handles) for member in stage.struts}
    corners = {member.id: canonical_source_identity("corner_brace", member.source_handles) for member in stage.corner_braces}
    for relation in required:
        mappings = tuple(t for t in transfers if t.member_identity == relation.strut_identity
                         and t.terminal_name == relation.terminal_name and t.old_subject == relation.waler_subject)
        expected = protected_corner_relation_evidence(relation)
        matches = []
        for connection in stage.corner_brace_connections:
            corner_source_identity = corners.get(connection.corner_brace_id)
            strut_identity = struts.get(connection.strut_id)
            if corner_source_identity is None or strut_identity is None:
                continue
            if staged_corner_relation_evidence(
                connection,
                corner_source_identity=corner_source_identity,
                strut_identity=strut_identity,
            ) == expected:
                matches.append(connection)
        if len(mappings) != 1 or len(matches) != 1:
            raise ValueError("既有有效角撐限制無法完整轉接。")
        connection = matches[0]
        target = walers.get(connection.waler_id)
        if target is None or waler_subject_identity(target) != mappings[0].new_subject:
            raise ValueError("切割改變了既有角撐接點或有效限制。")
