"""Pure, current-subject relationship evidence shared by pair consumers.

No permissions, recognition, UI, persistence or coordinator imports live here.
Missing candidates remain unknown; a stopped successful alternative is retired
only by the existing body-disposition owner.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .corner_brace_body_disposition import corner_brace_blocking_admissions
from .waler_identity import waler_reference_identity, waler_subject_identity
from .waler_pair_models import WalerPairDefinition

if TYPE_CHECKING:
    from .models import DXFImportResult, Waler
    from .waler_contact_face import TerminalTopologyOutcome
    from bracing_optimizer.application.waler_connection_facts import WalerConnectionFacts


def current_connection_facts(result: DXFImportResult) -> dict[str, WalerConnectionFacts]:
    """Read canonical relations without converting unrelated auxiliary sources.

    Recognition may call this before Beam Review elevations are finalized.
    Those are not Waler connection evidence and must not break this read.
    """
    from bracing_optimizer.application.project_data import ProjectDataModel
    from bracing_optimizer.application.waler_connection_facts import (
        WalerConnectionFacts, WalerConnectionReference, build_waler_connection_facts,
    )
    data = ProjectDataModel(walers=[m.to_project_row() for m in result.walers],
        struts=[m.to_project_row() for m in result.struts], braces=[m.to_project_row() for m in result.braces])
    context = result.elevation_context
    if context is not None:
        for role, table in (('waler','walers'), ('strut','struts'), ('brace','braces')):
            for member in getattr(result, table):
                reading = context.reading(role, member)
                if reading.is_set:
                    data.member_elevations[table][member.id] = reading.value_mm
    facts = build_waler_connection_facts(data)
    corners = {m.id:m for m in result.corner_braces}
    walers = {m.id:m for m in result.walers}
    struts = {m.id:m for m in result.struts}
    for link in result.corner_brace_connections:
        corner, waler, strut = corners.get(link.corner_brace_id), walers.get(link.waler_id), struts.get(link.strut_id)
        if corner is None or waler is None:
            continue
        eligible = (strut is not None and context is not None
            and context.compatible('corner_brace',corner,'waler',waler)
            and context.compatible('corner_brace',corner,'strut',strut)
            and (corner.relationship_assessment is None or corner.relationship_assessment.hard_valid))
        original = facts[waler.id]
        reference = WalerConnectionReference('corner_brace', corner.id, '',
            'corner_brace:' + ','.join(corner.source_handles), not eligible)
        facts[waler.id] = WalerConnectionFacts(waler.id, (*original.references, reference))
    return facts


@dataclass(frozen=True)
class WalerRelationshipTrace:
    role: str
    source_key: str
    member_id: str
    body_key: str
    unit_keys: tuple[str, ...]
    target_subjects: tuple[str, ...]
    pending: bool
    reason: str = ""
    scope_complete: bool = True
    endpoint: str = ""

    @property
    def key(self) -> tuple:
        return (self.role, self.source_key, self.member_id, self.body_key,
                self.unit_keys, self.target_subjects, self.pending, self.reason, self.scope_complete, self.endpoint)


@dataclass(frozen=True)
class WalerMemberImpact:
    kind: str
    affected_member: str
    cause_member: str
    trace: WalerRelationshipTrace
    no_direct_relationships: bool = False
    severity: str = "error"

    @property
    def code(self) -> str:
        return {"direct": "WALER_DIRECT_RELATIONSHIP_BLOCKED",
                "partner": "WALER_PAIR_PARTNER_RELATIONSHIP_BLOCKED",
                "unresolved": "WALER_PAIR_RELATIONSHIP_SCOPE_UNRESOLVED"}[self.kind]


@dataclass(frozen=True)
class WalerPairRelationshipAssessment:
    pair: WalerPairDefinition
    member_ids: tuple[str, str]
    subjects: tuple[str, str]
    identity_proof_state: str
    direct_relationships: tuple[tuple[WalerRelationshipTrace, ...], tuple[WalerRelationshipTrace, ...]]
    pair_unresolved_relationships: tuple[WalerRelationshipTrace, ...] = ()
    permission_effect: str = "unavailable"
    review_impacts: tuple[WalerMemberImpact, ...] = ()
    # Unresolved corner-brace relationships near this pair, kept for
    # investigation only. They never take part in pair identity, permission,
    # completion, import or member impacts (user decision 2026-12-16): the
    # corner brace's own validation errors gate the import, as everywhere else.
    unresolved_corner_relationships: tuple[WalerRelationshipTrace, ...] = ()

    @property
    def completion_blocked(self) -> bool:
        return bool(self.pair_unresolved_relationships or any(
            trace.pending for refs in self.direct_relationships for trace in refs))

    def proves_no_relationships(self, subject: str) -> bool:
        return (self.identity_proof_state == "complete" and subject in self.subjects
                and not self.pair_unresolved_relationships
                and not self.direct_relationships[self.subjects.index(subject)])


def assess_pair_relationships(
    result: DXFImportResult, pair: WalerPairDefinition, members: tuple[Waler, Waler],
    facts: dict[str, WalerConnectionFacts], *, identity_proven: bool,
    topology: TerminalTopologyOutcome | None = None,
) -> WalerPairRelationshipAssessment:
    subjects = tuple(waler_subject_identity(member) for member in members)
    ids = tuple(member.id for member in members)
    roots = {tuple(member.source_handles) for member in members}
    root_subjects = {waler_reference_identity(handles, None) for handles in roots}
    traces: set[WalerRelationshipTrace] = set()
    corner_blockers: set[WalerRelationshipTrace] = set()
    corners_by_id = {corner.id:corner for corner in result.corner_braces}

    def add(role, source, member_id, targets, pending, *, body="", units=(), reason="", complete=True, endpoint=""):
        targets = tuple(sorted(set(targets)))
        if complete and targets and not set(targets).intersection(subjects):
            return
        trace = WalerRelationshipTrace(role, source, member_id, body, tuple(units),
                                       targets, pending, reason, complete, endpoint)
        # Formal corner connections still count as a connected side; unresolved
        # ones belong to the corner brace alone (dxf-double-waler-settings).
        (corner_blockers if role == "corner_brace" and pending else traces).add(trace)

    for member, subject in zip(members, subjects):
        for ref in facts.get(member.id, ()).references if member.id in facts else ():
            sources = tuple(m for m in (*result.struts, *result.braces) if m.id == ref.member_id)
            source = ref.source_key or (','.join(sources[0].source_handles) if len(sources) == 1 else '')
            corner = corners_by_id.get(ref.member_id) if ref.role == 'corner_brace' else None
            body = (corner.body_geometry_evidence.signature if corner and corner.body_geometry_evidence
                    else corner.relationship_assessment.body_signature if corner and corner.relationship_assessment else '')
            add(ref.role, source, ref.member_id, (subject,), ref.pending, reason="connection_ineligible" if ref.pending else "",
                endpoint=ref.endpoint, body=body)

    # A complete finite relationship candidate set predates grants/terminal
    # snapping, and thus can exclude the sibling without circular authority.
    blocking = set(corner_brace_blocking_admissions(result))
    dispositions = result._corner_brace_body_dispositions
    completed_bodies = {c.body_geometry_evidence.signature for c in result.corner_braces
                        if c.body_geometry_evidence is not None
                        and any(link.corner_brace_id == c.id for link in result.corner_brace_connections)
                        and c.relationship_assessment is not None and c.relationship_assessment.hard_valid}
    admissions = blocking | {d.admission for d in dispositions if d.blocking
        and d.body_signature not in completed_bodies
        and (d.status == "unresolved" or any(m.role == "corner_brace"
            and m.severity in {"error", "critical"} and m.source_handles == d.admission.source_handles
            for m in result.messages))}
    for admission in admissions:
        related, complete = set(), bool(admission.relationships)
        relevant = not admission.relationships
        for relation in admission.relationships:
            position = relation.waler_contact_position
            candidates = tuple((c.source_handles, c.subject) for c in position.contributors) if position else (
                (relation.waler_source_handles, relation.waler_subject),)
            if not candidates:
                complete = False
            for handles, subject in candidates:
                relevant |= tuple(handles) in roots
                if subject is None and tuple(handles) in roots:
                    complete = False
                if handles:
                    related.add(waler_reference_identity(handles, subject))
                else:
                    complete = False
        if not relevant:
            continue
        matching = tuple(d for d in dispositions if d.admission == admission)
        add("corner_brace", admission.group_key, "", related, True, body=admission.body_signature,
            units=tuple(sorted({key for d in matching for key in d.unit_keys})),
            reason="/".join(admission.rejection_reasons) or "active_body_unresolved", complete=complete)

    # Current exact formal targets and repair provenance cover late failures
    # that do not have finite-body admissions (including legacy/manual routes).
    connections = {c.corner_brace_id: c for c in result.corner_brace_connections}
    walers = {m.id: m for m in result.walers}
    for corner in result.corner_braces:
        connection = connections.get(corner.id)
        provenance = corner.repair_provenance
        assessment = corner.relationship_assessment
        target = (waler_subject_identity(walers[connection.waler_id])
                  if connection and connection.waler_id in walers else
                  provenance.target_waler_identity if provenance else
                  waler_reference_identity(assessment.waler_source_handles, assessment.waler_subject)
                  if assessment and assessment.waler_source_handles else "")
        failed = connection is None or assessment is not None and not assessment.hard_valid
        if failed and (target in subjects or target in root_subjects or not target):
            add("corner_brace", "corner_brace:" + ",".join(corner.source_handles), corner.id, (target,), True,
                body=assessment.body_signature if assessment else "", reason="corner_connection_unresolved",
                complete=target in subjects)

    for override in result.pending_manual_overrides:
        targets = set()
        repair = override.corner_brace_repair
        if repair is not None:
            targets.add(repair.target_waler_identity)
        collection = result.struts if override.role == "strut" else result.braces if override.role == "brace" else ()
        matches = tuple(m for m in collection if m.source_handles == override.source_handles)
        targets.update(waler_subject_identity(walers[id_]) for m in matches
                       for id_ in (m.from_waler, m.to_waler) if id_ in walers)
        if targets.intersection((*subjects, *root_subjects)) or tuple(override.source_handles) in roots or (
                override.role in {'strut', 'brace', 'corner_brace'} and not targets):
            add(override.role, ",".join(override.source_handles), override.display_id, targets, True,
                complete=bool(targets) and not targets.intersection(root_subjects), reason="pending_manual_override")

    for message in result.messages:
        if message.code == 'ELEVATION_RELATION_REQUIRES_REVIEW' and tuple(message.source_handles) in roots:
            add(message.role, ','.join(message.source_handles), '', (), True,
                complete=False, reason=message.code)

    if topology is not None:
        for issue in topology.issues:
            if not roots.intersection(issue.competing_waler_source_handles):
                continue
            # The refresh's aggregate pending-roots marker has no new target
            # evidence; exact repair/reference facts above own that scope.
            if issue.code == "DOUBLE_WALER_CONTACT_REQUIRES_REVIEW" and any(t.pending for t in traces):
                continue
            related = {waler_reference_identity(e.waler_source_handles, e.waler_subject)
                       for e in topology.evidence if e.member_source_handles == issue.source_handles
                       and e.terminal_name == issue.terminal_name}
            add(issue.role, ",".join(issue.source_handles), "", related, True,
                complete=bool(related) and all(e.waler_subject is not None for e in topology.evidence
                    if e.member_source_handles == issue.source_handles and e.terminal_name == issue.terminal_name),
                reason=issue.code)

    ordered = tuple(sorted(traces, key=lambda trace: trace.key))
    unresolved = tuple(t for t in ordered if t.pending and (
        not t.scope_complete or not t.target_subjects))
    direct = tuple(tuple(t for t in ordered if subject in t.target_subjects and t not in unresolved)
                   for subject in subjects)
    impacts = []
    for index, references in enumerate(direct):
        for trace in references:
            if not trace.pending:
                continue
            impacts.append(WalerMemberImpact("direct", ids[index], ids[index], trace))
            other = 1-index
            if not any(t.pending for t in direct[other]) and not unresolved:
                impacts.append(WalerMemberImpact("partner", ids[other], ids[index], trace,
                                                  identity_proven and not direct[other]))
    for trace in unresolved:
        impacts.extend(WalerMemberImpact("unresolved", id_, "", trace) for id_ in ids)
    # Several diagnostic/contribution views may describe one current body
    # cause. Deduplicate display impacts only; all formal/pending traces above
    # remain intact and different bodies/targets never disappear together.
    unique_impacts = {}
    for impact in impacts:
        trace = impact.trace
        key = (impact.kind, impact.affected_member, impact.cause_member, trace.role,
               trace.source_key, trace.body_key or trace.member_id, trace.target_subjects, trace.pending)
        unique_impacts.setdefault(key, impact)
    preserve = identity_proven and not unresolved and any(not refs for refs in direct)
    return WalerPairRelationshipAssessment(pair, ids, subjects, "complete" if identity_proven else "unavailable",
        direct, unresolved, "preserve" if preserve else "revoke", tuple(unique_impacts.values()),
        tuple(sorted(corner_blockers, key=lambda trace: trace.key)))


def format_member_impact(impact: WalerMemberImpact) -> str:
    role = {"corner_brace": "角撐", "strut": "支撐", "brace": "斜撐"}.get(impact.trace.role, "連接")
    if impact.kind == "partner":
        text = f"雙圍令伙伴 {impact.cause_member} 尚有{role}辨識問題。"
        if impact.no_direct_relationships:
            text += f"{impact.affected_member} 本支未發現直接連接。"
    elif impact.kind == "unresolved":
        text = f"{impact.affected_member} 所屬雙圍令的{role}關係範圍待釐清，不能證明任一側無連接。"
    else:
        text = f"{impact.affected_member} 的{role}關係尚未完成辨識，禁止點資料可能不完整。"
    trace = impact.trace
    return text + f"（來源 {trace.source_key or trace.member_id}；本體 {trace.body_key or '未提供'}；原因 {trace.reason}）"


def assessment_connection_facts(assessment: WalerPairRelationshipAssessment) -> dict[str, WalerConnectionFacts]:
    """Adapt current blockers to the existing Application contract, not rows."""
    from bracing_optimizer.application.waler_connection_facts import WalerConnectionFacts, WalerConnectionReference
    return {id_: WalerConnectionFacts(id_, tuple(WalerConnectionReference(
        trace.role, trace.member_id, '', trace.source_key + ':' + trace.body_key, pending=True)
        for trace in (*direct, *assessment.pair_unresolved_relationships) if trace.pending))
        for id_, direct in zip(assessment.member_ids, assessment.direct_relationships)}
