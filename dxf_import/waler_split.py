"""Pure, ordered eligibility and pre-mutation Waler split protection."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from typing import Any

from bracing_optimizer.domain.waler_connection import waler_connection_station
from bracing_optimizer.domain.waler_constraints import (
    WALER_JOINT_CLEARANCE_MM, waler_connection_forbidden_points, waler_joint_has_clearance,
)
from .geometry import Point
from .models import CornerBraceConnection, DXFImportResult, GeometryTolerances, Waler
from .source_exclusion import canonical_source_identity, normalize_source_handles
from .waler_identity import WalerSubjectKey, waler_reference_identity, waler_subject_identity
from .waler_split_state import WalerSplitState


def evidence_signature(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":"), allow_nan=False,
                                    default=_signature_json_default).encode("utf-8")).hexdigest()


def _signature_json_default(value: Any) -> Any:
    if isinstance(value, (set, frozenset)):
        return sorted(value)
    raise TypeError(f"Unsupported evidence type: {type(value).__name__}")


def world_line(member: Any) -> tuple[Point, Point]:
    return (member.world_start or member.start, member.world_end or member.end)


@dataclass(frozen=True)
class WalerStationRef:
    subject_key: str
    formal_line_signature: str
    station_mm: int | float


@dataclass(frozen=True)
class ProtectedForbiddenPoint:
    reference: WalerStationRef
    member_identity: str
    relationship_identity: str
    constraint_sources: tuple[str, ...] = ()
    host_member_identity: str = ""
    host_terminal_name: str = ""
    offset_mm: int | float = 0


@dataclass(frozen=True)
class ProtectedTerminalRelation:
    member_role: str
    member_identity: str
    terminal_name: str
    waler_subject: str
    point: Point
    station: WalerStationRef


@dataclass(frozen=True)
class ProtectedCornerRelation:
    corner_source_identity: str
    strut_identity: str
    terminal_name: str
    waler_subject: str
    attachment: Point
    strut_attachment: Point
    fixed_length_mm: float
    strut_hole_station_mm: float


@dataclass(frozen=True)
class CornerRelationPreservationEvidence:
    corner_source_identity: str
    strut_identity: str
    terminal_name: str
    waler_attachment: Point
    strut_attachment: Point
    fixed_length_mm: float
    strut_hole_station_mm: float


def protected_corner_relation_evidence(
    relation: ProtectedCornerRelation,
) -> CornerRelationPreservationEvidence:
    return CornerRelationPreservationEvidence(
        relation.corner_source_identity,
        relation.strut_identity,
        relation.terminal_name,
        relation.attachment,
        relation.strut_attachment,
        relation.fixed_length_mm,
        relation.strut_hole_station_mm,
    )


def staged_corner_relation_evidence(
    connection: CornerBraceConnection,
    *,
    corner_source_identity: str,
    strut_identity: str,
) -> CornerRelationPreservationEvidence:
    return CornerRelationPreservationEvidence(
        corner_source_identity,
        strut_identity,
        "start" if connection.strut_endpoint_name == "from" else "end",
        connection.baseline_waler_attachment,
        connection.baseline_strut_attachment,
        connection.fixed_length_mm,
        connection.strut_hole_station_mm,
    )


@dataclass(frozen=True)
class ProtectedDoubleSupport:
    source_pair: tuple[str, str]
    origin: str
    # Per-lane unordered exact Waler pair: reverse direction remains equivalent.
    lane_topologies: tuple[tuple[str, ...], tuple[str, ...]]
    shared_layout: bool = True
    shared_effects: tuple[str, str] = ("", "")


@dataclass(frozen=True)
class ParentEligibilityAssessment:
    subject_key: str
    reasons: tuple[str, ...]
    evidence: tuple[str, ...] = ()

    @property
    def eligible(self) -> bool:
        return not self.reasons


@dataclass(frozen=True)
class PreSplitProtectionFacts:
    assessment: ParentEligibilityAssessment
    parent_subject: str
    root_source_key: str
    parent_line: tuple[Point, Point]
    line_signature: str
    length_mm: float
    forbidden_points: tuple[ProtectedForbiddenPoint, ...]
    required_relations: tuple[ProtectedTerminalRelation, ...]
    required_corners: tuple[ProtectedCornerRelation, ...]
    double_supports: tuple[ProtectedDoubleSupport, ...]
    revision: int
    source_fingerprint: str
    parent_input_signature: str
    forbidden_evidence_signature: str
    history_signature: str


def effective_double_supports(result: DXFImportResult) -> tuple[ProtectedDoubleSupport, ...]:
    struts = {member.id: member for member in result.struts}
    walers = {member.id: member for member in result.walers}
    facts = []
    for pair in result.double_support_candidates:
        if not pair.is_formally_accepted:
            continue
        lanes = tuple(struts.get(identifier) for identifier in (pair.first_strut_id, pair.second_strut_id))
        if any(lane is None for lane in lanes):
            raise ValueError("有效雙路支撐缺少實體來源。")
        lane_facts = []
        for lane in lanes:
            targets = (walers.get(lane.from_waler), walers.get(lane.to_waler))
            if any(target is None for target in targets):
                raise ValueError("有效雙路支撐缺少完整圍令關係。")
            effects = (
                lane.beam_positions, lane.column_positions,
                lane.from_brace_to_waler_start_len, lane.from_brace_to_waler_end_len,
                lane.to_brace_to_waler_start_len, lane.to_brace_to_waler_end_len,
                tuple(sorted(canonical_source_identity("column", column.source_handles)
                    for column in result.columns if column.id in lane.associated_columns)),
                tuple(sorted(canonical_source_identity("beam", beam.source_handles)
                    for beam in result.beams if beam.id in lane.associated_beams)),
            )
            lane_facts.append((canonical_source_identity("strut", lane.source_handles),
                               tuple(sorted(waler_subject_identity(target) for target in targets)), evidence_signature(effects)))
        lane_facts.sort()
        facts.append(ProtectedDoubleSupport(tuple(item[0] for item in lane_facts), pair.origin,
                                           tuple(item[1] for item in lane_facts), True,
                                           tuple(item[2] for item in lane_facts)))
    return tuple(sorted(facts, key=lambda fact: (fact.source_pair, fact.origin)))


def _target_dependencies(result: DXFImportResult, target: Waler):
    """Committed references, including unresolved terminal competitors."""
    root_handles = normalize_source_handles(target.source_handles)
    subject = waler_subject_identity(target)
    dependencies = []
    for role, members in (("strut", result.struts), ("brace", result.braces)):
        for member in members:
            direct = target.id in {member.from_waler, member.to_waler}
            mentioned = False
            for terminal in getattr(member, "terminal_topology", ()):
                ref = getattr(terminal, "waler_subject", None)
                if ref is not None:
                    mentioned |= ref.identity == subject
                elif normalize_source_handles(terminal.waler_source_handles) == root_handles:
                    # Shared source evidence without an exact child reference
                    # is unresolved evidence, never a successful child edge.
                    mentioned = True
                mentioned |= root_handles in tuple(normalize_source_handles(h)
                    for h in terminal.competing_waler_source_handles)
            if direct or mentioned:
                dependencies.append((role, member))
    return tuple(dependencies)


def committed_split_facts(
    result: DXFImportResult, member_id: str, tolerances: GeometryTolerances,
    *, revision: int = 0, state: WalerSplitState = WalerSplitState(),
) -> PreSplitProtectionFacts:
    """Gate 0: collect all authority before any child factory can run."""
    matches = tuple(member for member in result.walers if member.id == member_id)
    if len(matches) != 1:
        raise ValueError("請選擇唯一且仍有效的圍令。")
    target = matches[0]
    subject = waler_subject_identity(target)
    root = canonical_source_identity("waler", target.source_handles)
    reasons: list[str] = []
    if not target.source_handles or sum(waler_subject_identity(w) == subject for w in result.walers) != 1:
        reasons.append("圍令來源或構件身分不唯一。")
    if target.split_subject is not None and subject not in state.active_subjects:
        reasons.append("切割子段缺少有效血緣紀錄。")
    if any(op.root_source_key == root and (op.status != "active" or op.source_fingerprint != result.source_fingerprint)
           for op in state.operations):
        reasons.append("此來源的切割紀錄尚未有效，請先取消或修正。")
    if target.split_subject is None and sum(normalize_source_handles(w.source_handles) == normalize_source_handles(target.source_handles)
                                           for w in result.walers) != 1:
        reasons.append("圍令來源由多個構件共用，無法安全保存。")
    if not result.source_fingerprint:
        reasons.append("圍令缺少來源指紋。")
    line = world_line(target)
    if (not all(math.isfinite(v) for p in line for v in p)
            or not math.isfinite(math.dist(*line)) or math.dist(*line) <= 0):
        reasons.append("圍令正式線不是有效有限線段。")
    if not target.has_formal_contact_face:
        reasons.append("請先正式化圍令工程線。")
    context = result.elevation_context
    from .member_elevations import member_group
    group = None
    try:
        group = member_group(result, "waler", target)
        if not group:
            reasons.append("請先指定圍令用途／層別。")
    except ValueError as exc:
        reasons.append(str(exc))
    if context is None or not context.reading("waler", target).is_set:
        reasons.append("請先設定圍令有效中心高程。")
    for _body_signature, position in result._corner_brace_contact_positions:
        contributor_subjects = tuple(
            waler_reference_identity(item.source_handles, item.subject)
            for item in position.contributors
        )
        if subject in contributor_subjects and len(position.contributors) != 1:
            reasons.append("同一角撐接觸位置有多個圍令 contributors，不能任選一筆轉接。")
    if context is not None and group is not None:
        key = context.identity("waler", target)
        owner_key = dict(context.source_bindings).get(key, key)
        records = tuple(record for record in context.records if record.identity == owner_key)
        if any(record.group != group or record.role != "waler" or record.source_identity != root for record in records):
            reasons.append("圍令高程的來源／用途層別不一致，請明確重設高程。")
    dependencies = _target_dependencies(result, target)
    related_ids = {target.id, *(member.id for _, member in dependencies)}
    # Only committed diagnostics explicitly involving this closure apply.
    for message in result.messages:
        mentions = (target.id in message.member_ids or
                    bool(set(message.source_handles).intersection(target.source_handles)) or
                    (set(message.member_ids).intersection(related_ids) and
                     ("AMBIGUOUS" in message.code or "TERMINAL" in message.code)))
        if mentions and (message.severity in {"error", "critical"} or "AMBIGUOUS" in message.code):
            reasons.append(f"請先處理目標連接／來源問題：{message.code}。")
    line_sig = evidence_signature(line)
    forbidden = []
    relations = []
    corners = []
    for assessment in result.corner_brace_relationship_assessments:
        if normalize_source_handles(assessment.waler_source_handles) != normalize_source_handles(target.source_handles):
            continue
        if assessment.waler_subject is not None and assessment.waler_subject != target.split_subject:
            continue
        if not assessment.hard_valid or target.split_subject is not None and assessment.waler_subject is None:
            reasons.append("目標角撐的必要有限連接或子段參照尚未有效。")
    for connection in result.corner_brace_connections:
        if connection.waler_id != target.id:
            continue
        corner_matches = tuple(corner for corner in result.corner_braces if corner.id == connection.corner_brace_id)
        strut_matches = tuple(strut for strut in result.struts if strut.id == connection.strut_id)
        if len(corner_matches) != 1 or len(strut_matches) != 1:
            reasons.append("目標角撐限制缺少唯一構件來源。")
            continue
        corner, strut = corner_matches[0], strut_matches[0]
        if context is None or not context.compatible("corner_brace", corner, "waler", target):
            reasons.append(f"{corner.id} 的必要角撐高程尚未有效。")
            continue
        if waler_connection_station(*line, connection.baseline_waler_attachment) is None:
            reasons.append(f"{corner.id} 的角撐接點不在目標有限正式線。")
            continue
        corners.append(ProtectedCornerRelation(canonical_source_identity("corner_brace", corner.source_handles),
            canonical_source_identity("strut", strut.source_handles),
            "start" if connection.strut_endpoint_name == "from" else "end",
            subject, connection.baseline_waler_attachment, connection.baseline_strut_attachment,
            connection.fixed_length_mm, connection.strut_hole_station_mm))
        # Formal constraint handoff derives these offsets from qualified
        # CornerBrace geometry as well. Use that same domain assembly even
        # when a legacy Review's cached scalar fields have not been projected.
        from bracing_optimizer.domain.auxiliary_constraints import CornerAttachmentHost, choose_corner_attachment
        attachment = choose_corner_attachment(world_line(corner), (CornerAttachmentHost(strut.id, world_line(strut),
            ((connection.strut_endpoint_name, target.id, line),)),), tolerance_mm=tolerances.connection_tolerance_mm)
        base_point = world_line(strut)[0 if connection.strut_endpoint_name == "from" else 1]
        base_station = waler_connection_station(*line, base_point)
        if attachment is None or base_station is None:
            reasons.append(f"{corner.id} 的必要角撐禁止點無法完整取得。")
        else:
            offset = -attachment.length_mm if attachment.direction == "start" else attachment.length_mm
            forbidden.append(ProtectedForbiddenPoint(WalerStationRef(subject, line_sig, base_station + offset),
                canonical_source_identity("corner_brace", corner.source_handles),
                f"{canonical_source_identity('strut', strut.source_handles)}:{connection.strut_endpoint_name}:corner",
                (canonical_source_identity("corner_brace", corner.source_handles),),
                canonical_source_identity("strut", strut.source_handles),
                "start" if connection.strut_endpoint_name == "from" else "end", offset))
    for role, member in dependencies:
        member_key = canonical_source_identity(role, member.source_handles)
        if not member.source_handles:
            reasons.append(f"{member.id} 缺少可保存的連接來源。")
        role_members = result.struts if role == "strut" else result.braces
        if sum(canonical_source_identity(role, candidate.source_handles) == member_key for candidate in role_members) != 1:
            reasons.append(f"{member.id} 的必要連接來源不唯一。")
        if context is None or not context.compatible(role, member, "waler", target):
            reasons.append(f"{member.id} 與目標圍令高程尚未有效。")
        if role == "brace" and not member.has_formal_connection:
            reasons.append(f"{member.id} 尚未有正式斜撐連接。")
        for terminal_name, identifier, point, prefix in (
            ("start", member.from_waler, world_line(member)[0], "from"),
            ("end", member.to_waler, world_line(member)[1], "to"),
        ):
            topology = tuple(t for t in getattr(member, "terminal_topology", ()) if t.terminal_name == terminal_name)
            terminal_mentions = any(normalize_source_handles(t.waler_source_handles) == normalize_source_handles(target.source_handles)
                or normalize_source_handles(target.source_handles) in t.competing_waler_source_handles for t in topology)
            if identifier != target.id:
                if terminal_mentions and any(t.reason_code or t.competing_waler_source_handles for t in topology):
                    reasons.append(f"{member.id} {terminal_name} 圍令連接有歧義。")
                continue
            station = waler_connection_station(*line, point)
            if station is None:
                reasons.append(f"{member.id} {terminal_name} 未連接目標有限正式線。")
                continue
            if getattr(member, "terminal_topology_authoritative", False):
                if len(topology) != 1 or topology[0].reason_code or topology[0].competing_waler_source_handles:
                    reasons.append(f"{member.id} {terminal_name} 缺少唯一 terminal 證據。")
                elif target.split_subject is not None and getattr(topology[0], "waler_subject", None) != target.split_subject:
                    reasons.append(f"{member.id} {terminal_name} 子段參照不一致。")
                elif normalize_source_handles(topology[0].waler_source_handles) != normalize_source_handles(target.source_handles):
                    reasons.append(f"{member.id} {terminal_name} 來源參照不一致。")
            effective = (context is not None and context.compatible(role, member, "waler", target)
                         and (role != "brace" or member.has_formal_connection))
            if getattr(member, "terminal_topology_authoritative", False):
                effective = effective and len(topology) == 1 and not topology[0].reason_code and not topology[0].competing_waler_source_handles
                if effective:
                    effective = (getattr(topology[0], "waler_subject", None) == target.split_subject
                        and normalize_source_handles(topology[0].waler_source_handles) == normalize_source_handles(target.source_handles))
            if not effective:
                continue
            ref = WalerStationRef(subject, line_sig, station)
            relations.append(ProtectedTerminalRelation(role, member_key, terminal_name, subject, point, ref))
            before = getattr(member, prefix + "_brace_to_waler_start_len", None) if role == "strut" else None
            after = getattr(member, prefix + "_brace_to_waler_end_len", None) if role == "strut" else None
            sources = tuple(sorted(canonical_source_identity("corner_brace", corner.source_handles)
                for connection in result.corner_brace_connections
                for corner in result.corner_braces if corner.id == connection.corner_brace_id
                and connection.strut_id == member.id and connection.strut_endpoint_name == ("from" if terminal_name == "start" else "to")
                and connection.waler_id == target.id))
            offsets = (0, *((-before,) if before is not None else ()), *((after,) if after is not None else ()))
            for value, offset in zip(waler_connection_forbidden_points(station, before, after), offsets):
                if isinstance(value, bool) or not math.isfinite(value):
                    reasons.append(f"{member.id} 禁止點資料無效。")
                    continue
                forbidden.append(ProtectedForbiddenPoint(WalerStationRef(subject, line_sig, value),
                    member_key, f"{member_key}:{terminal_name}", sources, member_key, terminal_name, offset))
    for corner in result.corner_braces:
        provenance = corner.repair_provenance
        if provenance is not None and provenance.target_waler_identity == subject:
            if not any(connection.corner_brace_id == corner.id and connection.waler_id == target.id
                       for connection in result.corner_brace_connections):
                reasons.append(f"{corner.id} 的必要角撐限制尚未有效。")
    try:
        pairs = effective_double_supports(result)
    except ValueError as exc:
        pairs = ()
        reasons.append(str(exc))
    assessment = ParentEligibilityAssessment(subject, tuple(dict.fromkeys(reasons)),
        (line_sig, evidence_signature(asdict(target)), evidence_signature([asdict(m) for _, m in dependencies]),
         evidence_signature(([asdict(connection) for connection in result.corner_brace_connections if connection.waler_id == target.id],
             [asdict(corner) for corner in result.corner_braces if any(c.corner_brace_id == corner.id and c.waler_id == target.id
                 for c in result.corner_brace_connections) or corner.repair_provenance is not None
                 and corner.repair_provenance.target_waler_identity == subject]))))
    return PreSplitProtectionFacts(assessment, subject, root, line, line_sig, math.dist(*line),
        tuple(forbidden), tuple(relations), tuple(corners), pairs, revision, result.source_fingerprint,
        evidence_signature((asdict(target), [asdict(r) for r in result.waler_contact_reviews if r.waler_id == target.id],
                            asdict(context) if context is not None else None)),
        evidence_signature([asdict(fact) for fact in forbidden]), evidence_signature(state.to_dict()))


def validate_split_distance(facts: PreSplitProtectionFacts, distance: Any,
                            minimum_length_mm: float) -> float:
    """Gate 1.  Ineligible parents and protected points never reach staging."""
    if not facts.assessment.eligible:
        raise ValueError("\n".join(facts.assessment.reasons))
    if isinstance(distance, bool) or not isinstance(distance, (str, int, float)):
        raise ValueError("請輸入有效的距起點距離（mm）。")
    try:
        number = float(distance)
    except (ValueError, OverflowError):
        raise ValueError("請輸入有效的距起點距離（mm）。") from None
    if not math.isfinite(number) or not 0 < number < facts.length_mm:
        raise ValueError("距離必須大於 0 且小於圍令長度。")
    if number < minimum_length_mm or facts.length_mm - number < minimum_length_mm:
        raise ValueError(f"切割後每段至少需要 {minimum_length_mm:g} mm。")
    for point in facts.forbidden_points:
        ref = point.reference
        if ref.subject_key != facts.parent_subject or ref.formal_line_signature != facts.line_signature:
            raise ValueError("禁止點 station 不是目前父段座標，不能切割。")
        if not waler_joint_has_clearance(number, ref.station_mm):
            raise ValueError(f"切點距 {point.member_identity} 禁止點不足 {WALER_JOINT_CLEARANCE_MM} mm。")
    return number


def split_point(facts: PreSplitProtectionFacts, distance_mm: float) -> Point:
    """Gate 2 geometry; callers must first pass Gate 0 and Gate 1."""
    start, end = facts.parent_line
    ratio = distance_mm / facts.length_mm
    return (start[0] + ratio * (end[0] - start[0]), start[1] + ratio * (end[1] - start[1]))
