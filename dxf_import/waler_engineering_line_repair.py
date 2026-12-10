"""Pure operation for explicitly adopting a Waler contact line."""

from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import Sequence

from .candidate_points import (
    add_cad_candidate_points,
    apply_candidate_point_selection,
    associate_components_to_struts,
    attach_corner_braces_to_struts,
    rebuild_candidate_points_for_components,
)
from .models import (
    COMPONENT_ASSOCIATION_CODES,
    CONNECTION_VALIDATION_CODES,
    Brace,
    DXFImportError,
    DXFImportResult,
    EngineeringLineCandidate,
    GeometryTolerances,
    Strut,
    StrutTerminalTopology,
    ValidationMessage,
    Waler,
)
from .geometry import _length, _line_segment_intersection_point
from .support_pairing import (
    detect_double_support_candidates,
    preserve_double_support_decisions,
)
from .validation import validate_duplicate_engineering_members
from .waler_contact_adjustment import initialize_waler_contact_review
from .waler_contact_face import (
    BraceTerminalVerdict,
    CanonicalWalerContactLine,
    MemberGeometryFacts,
    MemberTerminalEvidence,
    TerminalTopologyIssue,
    TerminalTopologyOutcome,
    build_brace_terminal_verdicts_from_contact_lines,
    build_manual_member_terminal_evidence,
    support_normal_from_terminal_evidence,
)


WALER_REPAIR_REPLACED_DIAGNOSTIC_CODES = frozenset(
    {
        "WALER_ENVELOPE_AMBIGUOUS",
        "WALER_ENVELOPE_UNRESOLVED",
        "WALER_CONTACT_FACE_AMBIGUOUS",
        "WALER_CONTACT_FACE_UNRESOLVED",
    }
)
WALER_REPAIR_INPUT_KINDS = frozenset(
    {"manual_candidate_points", "cad_manual"}
)


def normalized_source_identity(handles: Sequence[str]) -> tuple[str, ...]:
    return tuple(
        sorted(
            {
                str(handle).strip().upper()
                for handle in handles
                if str(handle).strip()
            }
        )
    )


def is_waler_engineering_line_repair_eligible(waler: Waler) -> bool:
    """Return whether an explicit formalization/replacement is allowed."""

    if not normalized_source_identity(waler.source_handles):
        return False
    return waler.contact_face_state == "provisional" or (
        waler.contact_face_state == "formal"
        and waler.engineering_line_authority == "manual_repair"
    )


def _replace_exact_waler(
    result: DXFImportResult,
    source_identity: tuple[str, ...],
    updater,
    subject_key=None,
) -> DXFImportResult:
    matches = tuple(
        waler
        for waler in result.walers
        if normalized_source_identity(waler.source_handles) == source_identity
        and waler.split_subject == subject_key
    )
    if len(matches) != 1:
        raise DXFImportError("找不到唯一且來源相符的圍令。")
    target = matches[0]
    return replace(
        result,
        walers=tuple(
            updater(waler) if waler is target else waler
            for waler in result.walers
        ),
    )


def _is_replaced_diagnostic(
    message: ValidationMessage,
    target_identity: tuple[str, ...],
    active_waler_identities: Sequence[tuple[str, ...]] = (),
) -> bool:
    if (
        not target_identity
        or message.role != "waler"
        or message.code not in WALER_REPAIR_REPLACED_DIAGNOSTIC_CODES
    ):
        return False
    message_identity = normalized_source_identity(message.source_handles)
    if not active_waler_identities:
        return message_identity == target_identity
    message_handles = frozenset(message_identity)
    subjects = tuple(
        identity
        for identity in active_waler_identities
        if identity and frozenset(identity).issubset(message_handles)
    )
    return len(subjects) == 1 and subjects[0] == target_identity


def replace_waler_engineering_line_diagnostics(
    messages: Sequence[ValidationMessage],
    source_handles: Sequence[str],
    walers: Sequence[Waler] = (),
) -> tuple[ValidationMessage, ...]:
    """Dispose only a uniquely attributable superseded automatic outcome.

    Related member handles may be carried as producer context.  Active Waler
    identities, rather than message text or arbitrary handle intersection,
    determine the sole diagnostic subject.
    """

    identity = normalized_source_identity(source_handles)
    active_identities = tuple(
        normalized_source_identity(waler.source_handles) for waler in walers
    )
    return tuple(
        message
        for message in messages
        if not _is_replaced_diagnostic(message, identity, active_identities)
    )


@dataclass(frozen=True)
class _ManualTerminalRebuild:
    result: DXFImportResult
    topology: TerminalTopologyOutcome
    target_support_normal: tuple[float, float] | None
    affected_member_ids: tuple[str, ...]


_MemberKey = tuple[str, tuple[str, ...]]


@dataclass(frozen=True)
class _CurrentMemberAssessment:
    """A completed assessment may contain blocking engineering outcomes."""

    key: _MemberKey
    diagnostics: tuple[ValidationMessage, ...]


def _assess_current_member(
    original: Strut | Brace,
    current: Strut | Brace,
    topology: TerminalTopologyOutcome,
    staged: DXFImportResult,
    tolerances: GeometryTolerances,
    verdict: BraceTerminalVerdict | None,
) -> _CurrentMemberAssessment:
    """Consume complete current facts, not just a pair of connection IDs."""

    role = "strut" if isinstance(current, Strut) else "brace"
    walers = staged.walers
    identity = normalized_source_identity(current.source_handles)
    key = role, identity
    if not isinstance(topology, TerminalTopologyOutcome) or not identity:
        raise DXFImportError("構件正式連接 assessment 缺少必要資料。")
    evidence = tuple(item for item in topology.unique_evidence
                     if item.member_role == role
                     and normalized_source_identity(item.member_source_handles) == identity)
    if (any(item.terminal_name not in {"start", "end"} for item in evidence)
        or len({item.terminal_name for item in evidence}) != len(evidence)):
        raise DXFImportError("構件正式連接 assessment 的端點資料不一致。")
    messages = list(_connection_messages(
        (current,) if role == "strut" else (),
        (current,) if role == "brace" else (), topology, frozenset({key}),
    ))

    def report(code: str) -> None:
        if not any(message.code == code for message in messages):
            messages.append(ValidationMessage(
                "error", code, f"{current.id} 依目前正式接觸面無法完成合法連接。",
                role, current.source_handles,
            ))

    if role == "brace":
        if (not isinstance(verdict, BraceTerminalVerdict)
            or normalized_source_identity(verdict.member_source_handles) != identity
            or (verdict.is_resolved and (
                verdict.formal_axis is None or verdict.reason_codes
                or len(verdict.terminal_points) != 2
                or {name for name, _point in verdict.terminal_points} != {"start", "end"}
                or len(verdict.terminal_source_handles) != 2
                or {name for name, _source, _kind in verdict.terminal_source_handles}
                != {"start", "end"}
                or _world_line(current) != verdict.formal_axis
            )) or (not verdict.is_resolved and not verdict.reason_codes)):
            raise DXFImportError("斜撐正式連接 assessment 缺少完整且一致的 verdict。")
        for code in verdict.reason_codes:
            report(code)
    else:
        from .waler_identity import waler_subject_identity, waler_reference_identity
        by_identity: dict[str, list[Waler]] = {}
        for waler in walers:
            by_identity.setdefault(waler_subject_identity(waler), []).append(waler)
        for item in evidence:
            matches = by_identity.get(waler_reference_identity(item.waler_source_handles, item.waler_subject), ())
            if len(matches) != 1:
                raise DXFImportError("支撐正式連接 assessment 無法唯一定位圍令來源。")
            waler = matches[0]
            if (staged.elevation_context is not None
                and not staged.elevation_context.compatible(role, current, "waler", waler)):
                raise DXFImportError("端點 evidence 與目前高程資格不一致。")
            expected_id = current.from_waler if item.terminal_name == "start" else current.to_waler
            if expected_id != waler.id:
                raise DXFImportError("支撐正式連接 assessment 與目前 from/to 不一致。")
            if not waler.has_formal_contact_face:
                report("WALER_CONTACT_FACE_UNRESOLVED")
            elif _line_segment_intersection_point(
                _world_line(original), _world_line(waler), tolerances.endpoint_tolerance_mm,
            ) is None:
                report("WALER_CONTACT_FINALIZE_FAILED")
        if (not _finite_line(_world_line(current))
            or _length(*_world_line(current)) < tolerances.minimum_component_length_mm):
            report("WALER_CONTACT_FINALIZE_FAILED")
    return _CurrentMemberAssessment(key, tuple(messages))


def _replaceable_member_diagnostics(
    messages: Sequence[ValidationMessage],
    members: Sequence[Strut | Brace],
    walers: Sequence[Waler],
    reevaluated: dict[_MemberKey, _CurrentMemberAssessment],
) -> frozenset[int]:
    """Select old message occurrences using full ownership and known producers.

    ValidationMessage has no persisted producer field. These role/code families
    are the established recognition finalization producers; complete member
    sources and optional known Waler context must independently prove ownership.
    An index retains occurrence identity only after ownership is established.
    """

    active = tuple((
        ("strut" if isinstance(member, Strut) else "brace",
         normalized_source_identity(member.source_handles)), member,
    ) for member in members)
    waler_handles = frozenset(handle for waler in walers
                             for handle in normalized_source_identity(waler.source_handles))
    replaceable: set[int] = set()
    for index, message in enumerate(messages):
        sources = frozenset(normalized_source_identity(message.source_handles))
        owners = tuple((key, member) for key, member in active
                       if key[0] == message.role and key[1]
                       and frozenset(key[1]).issubset(sources))
        if len(owners) != 1:
            continue
        key, member = owners[0]
        if key not in reevaluated:
            continue
        # Code classifies a producer only after role and complete owner proof.
        family = (
            message.code == "WALER_CONTACT_FINALIZE_FAILED"
            and key[0] in {"strut", "brace"}
        ) or (message.code == "BIM_BLOCK_WALER_FINALIZE_FAILED" and key[0] == "strut")
        if not family or not sources.issubset(frozenset(key[1]) | waler_handles):
            continue
        known_ids = {member.id, *(waler.id for waler in walers)}
        if any(identifier not in known_ids for identifier in message.member_ids):
            continue
        replaceable.add(index)
    return frozenset(replaceable)


def _world_line(
    member: Waler | Strut | Brace,
) -> tuple[tuple[float, float], tuple[float, float]]:
    return member.world_start or member.start, member.world_end or member.end


def _finite_line(line: tuple[tuple[float, float], tuple[float, float]]) -> bool:
    return all(math.isfinite(float(value)) for point in line for value in point)


def _member_facts(result: DXFImportResult) -> tuple[MemberGeometryFacts, ...]:
    return tuple(
        MemberGeometryFacts(
            role=role,
            source_handles=normalized_source_identity(member.source_handles),
            axis=tuple(sorted(_world_line(member))),
            # Manual Review rebuild deliberately does not replay recognition's
            # selected provisional identities. Every affected relation is
            # re-qualified against current canonical lines.
            selected_waler_source_handles=(),
            allow_axis_extension=True,
        )
        for role, members in (("strut", result.struts), ("brace", result.braces))
        for member in members
    )


def _topology_mentions_target(
    topology: TerminalTopologyOutcome,
    member_role: str,
    member_identity: tuple[str, ...],
    target_identity: tuple[str, ...],
) -> bool:
    return any(
        item.member_role == member_role
        and normalized_source_identity(item.member_source_handles) == member_identity
        and normalized_source_identity(item.waler_source_handles) == target_identity
        for item in topology.evidence
    ) or any(
        item.role == member_role
        and normalized_source_identity(item.source_handles) == member_identity
        and target_identity
        in tuple(
            normalized_source_identity(identity)
            for identity in item.competing_waler_source_handles
        )
        for item in topology.issues
    )


def _old_strut_mentions_target(
    strut: Strut,
    target_waler_id: str,
    target_identity: tuple[str, ...],
) -> bool:
    if target_waler_id in {strut.from_waler, strut.to_waler}:
        return True
    return any(
        normalized_source_identity(item.waler_source_handles) == target_identity
        or target_identity
        in tuple(
            normalized_source_identity(identity)
            for identity in item.competing_waler_source_handles
        )
        for item in strut.terminal_topology
    )


def _issue_message(issue: TerminalTopologyIssue) -> ValidationMessage:
    return ValidationMessage(
        issue.severity,
        issue.code,
        issue.message,
        issue.role,
        tuple(
            dict.fromkeys(
                (
                    *issue.source_handles,
                    *(
                        handle
                        for identity in issue.competing_waler_source_handles
                        for handle in identity
                    ),
                )
            )
        ),
    )


def _connection_messages(
    struts: Sequence[Strut],
    braces: Sequence[Brace],
    topology: TerminalTopologyOutcome,
    affected_identities: frozenset[tuple[str, tuple[str, ...]]],
) -> tuple[ValidationMessage, ...]:
    messages = [
        _issue_message(issue)
        for issue in topology.issues
        if (issue.role, normalized_source_identity(issue.source_handles))
        in affected_identities
    ]
    for role, members in (("strut", struts), ("brace", braces)):
        for member in members:
            identity = normalized_source_identity(member.source_handles)
            if (role, identity) not in affected_identities:
                continue
            if any(
                issue.role == role
                and normalized_source_identity(issue.source_handles) == identity
                and issue.severity in {"error", "critical"}
                for issue in topology.issues
            ):
                continue
            count = bool(member.from_waler) + bool(member.to_waler)
            if count == 2 and member.from_waler == member.to_waler:
                messages.append(
                    ValidationMessage(
                        "error",
                        "BRACE_SAME_WALER_CONNECTION" if role == "brace" else "AMBIGUOUS_WALER_CONNECTION",
                        f"{member.id} 兩端連接同一圍令，連接無效。",
                        role,
                        member.source_handles,
                    )
                )
            elif count < 2:
                code = (
                    f"{role.upper()}_NOT_CONNECTED"
                    if count == 0
                    else f"{role.upper()}_ONE_END_NOT_CONNECTED"
                )
                messages.append(
                    ValidationMessage(
                        "error",
                        code,
                        (
                            f"{member.id} 兩端皆未唯一連接圍令。"
                            if count == 0
                            else f"{member.id} 僅一端唯一連接圍令。"
                        ),
                        role,
                        member.source_handles,
                    )
                )
    return tuple(messages)


def _rebuild_manual_terminal_state(
    baseline: DXFImportResult,
    staged: DXFImportResult,
    target_identity: tuple[str, ...],
    tolerances: GeometryTolerances,
    subject_key=None,
) -> _ManualTerminalRebuild:
    target_matches = tuple(
        waler
        for waler in staged.walers
        if normalized_source_identity(waler.source_handles) == target_identity
        and waler.split_subject == subject_key
    )
    if len(target_matches) != 1:
        raise DXFImportError("人工正式線重建時找不到唯一目標圍令。")
    target = target_matches[0]
    canonical_lines = tuple(
        CanonicalWalerContactLine(
            normalized_source_identity(waler.source_handles),
            _world_line(waler),
            waler.split_subject,
            waler.double_waler,
        )
        for waler in staged.walers
        if waler.engineering_line_authority != "paired_axis"
    )
    if any(
        not line.source_handles or not _finite_line(line.selected_line)
        for line in canonical_lines
    ):
        raise DXFImportError("人工正式線重建遇到無效的目前圍令線。")

    member_facts = _member_facts(baseline)
    topology = build_manual_member_terminal_evidence(
        member_facts,
        canonical_lines,
        tolerances,
        eligible_relation=(None if staged.elevation_context is None else lambda member, waler:
                           staged.elevation_context.compatible(member.role, member, "waler", waler)),
    )
    formal_contact_lines = tuple(
        line
        for line in canonical_lines
        if any(waler.has_formal_contact_face
               and waler.split_subject == line.split_subject
               and normalized_source_identity(waler.source_handles) == line.source_handles
               for waler in staged.walers)
    )
    brace_verdicts = build_brace_terminal_verdicts_from_contact_lines(
        member_facts,
        topology,
        formal_contact_lines,
        tolerances,
    )
    verdict_by_identity = {
        normalized_source_identity(verdict.member_source_handles): verdict
        for verdict in brace_verdicts
    }
    from .waler_identity import waler_subject_identity, waler_reference_identity
    waler_id_by_identity = {
        waler_subject_identity(waler): waler.id
        for waler in staged.walers
    }

    affected: set[tuple[str, tuple[str, ...]]] = set()
    for member in baseline.struts:
        identity = normalized_source_identity(member.source_handles)
        if _old_strut_mentions_target(member, target.id, target_identity) or (
            _topology_mentions_target(topology, "strut", identity, target_identity)
        ):
            affected.add(("strut", identity))
    for member in baseline.braces:
        identity = normalized_source_identity(member.source_handles)
        if target.id in {member.from_waler, member.to_waler} or (
            _topology_mentions_target(topology, "brace", identity, target_identity)
        ):
            affected.add(("brace", identity))

    def member_evidence(
        role: str,
        identity: tuple[str, ...],
    ) -> tuple[MemberTerminalEvidence, ...]:
        return tuple(
            item
            for item in topology.unique_evidence
            if item.member_role == role
            and normalized_source_identity(item.member_source_handles) == identity
        )

    rebuilt_struts: list[Strut] = []
    baseline_struts = {
        normalized_source_identity(member.source_handles): member
        for member in baseline.struts
    }
    for role, members in (("strut", baseline.struts), ("brace", baseline.braces)):
        affected_for_role = {
            identity for affected_role, identity in affected if affected_role == role
        }
        for identity in affected_for_role:
            if not identity or sum(
                normalized_source_identity(member.source_handles) == identity
                for member in members
            ) != 1:
                raise DXFImportError(
                    "人工正式線重建無法唯一對應受影響構件來源。"
                )
    for current in staged.struts:
        identity = normalized_source_identity(current.source_handles)
        if ("strut", identity) not in affected:
            original = baseline_struts.get(identity)
            rebuilt_struts.append(
                replace(
                    current,
                    terminal_topology_authoritative=(
                        original.terminal_topology_authoritative if original else current.terminal_topology_authoritative
                    ),
                    terminal_topology=(original.terminal_topology if original else current.terminal_topology),
                )
            )
            continue
        axis = dict(
            zip(("start", "end"), _world_line(baseline_struts[identity]))
        )
        resolved = member_evidence("strut", identity)
        by_terminal = {item.terminal_name: item for item in resolved}
        for name, item in by_terminal.items():
            axis[name] = item.provisional_intersection
        topology_rows = [
            StrutTerminalTopology(
                terminal_name=item.terminal_name,
                waler_source_handles=normalized_source_identity(item.waler_source_handles),
                waler_subject=item.waler_subject,
            )
            for item in resolved
        ]
        topology_rows.extend(
            StrutTerminalTopology(
                terminal_name=issue.terminal_name,
                reason_code=issue.code,
                competing_waler_source_handles=tuple(
                    normalized_source_identity(item)
                    for item in issue.competing_waler_source_handles
                ),
                message=issue.message,
            )
            for issue in topology.issues
            if issue.role == "strut"
            and normalized_source_identity(issue.source_handles) == identity
        )
        rebuilt_struts.append(
            replace(
                current,
                start=axis["start"],
                end=axis["end"],
                world_start=axis["start"],
                world_end=axis["end"],
                local_start=axis["start"],
                local_end=axis["end"],
                from_waler=waler_id_by_identity.get(
                    waler_reference_identity(by_terminal["start"].waler_source_handles, by_terminal["start"].waler_subject),
                    "",
                )
                if "start" in by_terminal
                else "",
                to_waler=waler_id_by_identity.get(
                    waler_reference_identity(by_terminal["end"].waler_source_handles, by_terminal["end"].waler_subject),
                    "",
                )
                if "end" in by_terminal
                else "",
                terminal_topology_authoritative=True,
                terminal_topology=tuple(
                    sorted(
                        topology_rows,
                        key=lambda item: (
                            item.terminal_name,
                            item.reason_code,
                            item.waler_source_handles,
                            item.competing_waler_source_handles,
                        ),
                    )
                ),
            )
        )

    rebuilt_braces: list[Brace] = []
    baseline_braces = {
        normalized_source_identity(member.source_handles): member
        for member in baseline.braces
    }
    for current in staged.braces:
        identity = normalized_source_identity(current.source_handles)
        if ("brace", identity) not in affected:
            rebuilt_braces.append(current)
            continue
        verdict: BraceTerminalVerdict | None = verdict_by_identity.get(identity)
        if sum(normalized_source_identity(item.member_source_handles) == identity
               for item in brace_verdicts) != 1:
            raise DXFImportError("斜撐重建沒有唯一完整 verdict。")
        original = baseline_braces[identity]
        if verdict is None:
            raise DXFImportError("人工正式線重建缺少斜撐 terminal verdict。")
        if not verdict.is_resolved or verdict.formal_axis is None:
            start, end = _world_line(original)
            rebuilt_braces.append(
                replace(
                    current,
                    start=start,
                    end=end,
                    world_start=start,
                    world_end=end,
                    local_start=start,
                    local_end=end,
                    from_waler="",
                    to_waler="",
                    selection_source="unresolved",
                )
            )
            continue
        terminal_subjects = dict(verdict.terminal_subjects)
        terminal_sources = {
            name: waler_reference_identity(waler_identity, terminal_subjects.get(name))
            for name, waler_identity, _kind in verdict.terminal_source_handles
        }
        rebuilt_braces.append(
            replace(
                current,
                start=verdict.formal_axis[0],
                end=verdict.formal_axis[1],
                world_start=verdict.formal_axis[0],
                world_end=verdict.formal_axis[1],
                local_start=verdict.formal_axis[0],
                local_end=verdict.formal_axis[1],
                from_waler=waler_id_by_identity.get(
                    terminal_sources.get("start", ()), ""
                ),
                to_waler=waler_id_by_identity.get(
                    terminal_sources.get("end", ()), ""
                ),
            )
        )

    affected_set = frozenset(affected)
    # Affected is a work list. Only completed assessments authorize projection.
    reevaluated: dict[_MemberKey, _CurrentMemberAssessment] = {}
    original_by_key = {
        ("strut" if isinstance(member, Strut) else "brace",
         normalized_source_identity(member.source_handles)): member
        for member in (*baseline.struts, *baseline.braces)
    }
    for member in (*rebuilt_struts, *rebuilt_braces):
        key = ("strut" if isinstance(member, Strut) else "brace",
               normalized_source_identity(member.source_handles))
        if key not in affected_set:
            continue
        if key in reevaluated:
            raise DXFImportError("構件重驗來源身分重複。")
        assessment = _assess_current_member(
            original_by_key[key], member, topology, staged, tolerances,
            verdict_by_identity.get(key[1]) if key[0] == "brace" else None,
        )
        if (not isinstance(assessment, _CurrentMemberAssessment)
            or assessment.key != key
            or not isinstance(assessment.diagnostics, tuple)
            or any(not isinstance(message, ValidationMessage)
                   for message in assessment.diagnostics)):
            raise DXFImportError("構件重驗未回傳完整 current outcome。")
        reevaluated[key] = assessment
    if frozenset(reevaluated) != affected_set:
        raise DXFImportError("部分受影響構件缺少完整重驗結果。")
    replaceable_diagnostics = _replaceable_member_diagnostics(
        staged.messages, (*baseline.struts, *baseline.braces), staged.walers, reevaluated,
    )

    def message_belongs_to_affected_member(message: ValidationMessage) -> bool:
        message_handles = frozenset(
            normalized_source_identity(message.source_handles)
        )
        return any(
            role == message.role
            and identity
            and frozenset(identity).issubset(message_handles)
            for role, identity in affected_set
        )

    preserved_connection_messages = tuple(
        message
        for message in staged.messages
        if message.code in CONNECTION_VALIDATION_CODES
        and not message_belongs_to_affected_member(message)
    )
    current_connection_messages = tuple(
        message for assessment in reevaluated.values() for message in assessment.diagnostics
    )
    double_support = preserve_double_support_decisions(
        staged.double_support_candidates,
        detect_double_support_candidates(rebuilt_struts, tolerances, elevation_context=staged.elevation_context),
    )
    (
        associated_struts,
        columns,
        beams,
        associations,
        association_messages,
    ) = associate_components_to_struts(
        rebuilt_struts,
        staged.columns,
        staged.beams,
        tolerances,
        braces=rebuilt_braces,
        double_support_candidates=double_support,
        source_fingerprint=staged.source_fingerprint,
        elevation_context=staged.elevation_context,
    )
    associated_struts = attach_corner_braces_to_struts(
        associated_struts,
        staged.walers,
        staged.corner_braces,
        tolerances,
        elevation_context=staged.elevation_context,
    )
    duplicate_messages = validate_duplicate_engineering_members(
        (
            staged.walers,
            associated_struts,
            rebuilt_braces,
            columns,
            beams,
            staged.corner_braces,
        ),
        tolerances,
        elevation_context=staged.elevation_context,
    )
    base_messages = tuple(
        message
        for index, message in enumerate(staged.messages)
        if message.code not in CONNECTION_VALIDATION_CODES
        and message.code not in COMPONENT_ASSOCIATION_CODES
        and message.code != "DUPLICATE_ENGINEERING_COMPONENT"
        and index not in replaceable_diagnostics
        and not (
            message.code == "WALER_CONTACT_FACE_UNRESOLVED"
            and message_belongs_to_affected_member(message)
        )
    )
    rebuilt = replace(
        staged,
        struts=tuple(associated_struts),
        braces=tuple(rebuilt_braces),
        columns=columns,
        beams=beams,
        component_associations=associations,
        beam_crossings=tuple(crossing for beam in beams for crossing in beam.crossings),
        double_support_candidates=double_support,
        messages=(
            *base_messages,
            *preserved_connection_messages,
            *current_connection_messages,
            *association_messages,
            *duplicate_messages,
        ),
    )
    affected_ids = tuple(
        member.id
        for member in (*rebuilt.struts, *rebuilt.braces)
        if (
            "strut" if isinstance(member, Strut) else "brace",
            normalized_source_identity(member.source_handles),
        )
        in affected_set
    )
    rebuilt = rebuild_candidate_points_for_components(
        rebuilt,
        affected_ids,
        tolerances,
        selection_source="waler_engineering_line_rebuild",
    )
    from .candidate_points import rebuild_component_associations
    rebuilt = rebuild_component_associations(rebuilt, tolerances)
    target_normal = support_normal_from_terminal_evidence(
        _world_line(target),
        target_identity,
        topology.evidence,
        tolerances,
        subject_key=target.split_subject,
    )
    return _ManualTerminalRebuild(
        rebuilt,
        topology,
        target_normal,
        affected_ids,
    )


def formalize_waler_engineering_line(
    result: DXFImportResult,
    source_handles: Sequence[str],
    world_start: tuple[float, float],
    world_end: tuple[float, float],
    *,
    input_kind: str,
    tolerances: GeometryTolerances | None = None,
    selected_candidate_id: str = "",
    allow_automatic_replacement: bool = False,
    subject_key=None,
) -> DXFImportResult:
    """Adopt one validated WCS line as the Waler's formal contact face.

    The operation is immutable: validation or eligibility failure raises before
    the caller replaces its live result.  The adopted line is the contact face
    itself; no envelope boundary or outer-face selection is performed.
    ``allow_automatic_replacement`` is reserved for validated saved-decision
    replay; interactive callers retain the normal eligibility contract.
    """

    tolerances = tolerances or GeometryTolerances()
    identity = normalized_source_identity(source_handles)
    if not identity:
        raise DXFImportError("圍令來源 identity 不得為空。")
    if input_kind not in WALER_REPAIR_INPUT_KINDS:
        raise DXFImportError("不支援的圍令人工正式化輸入方式。")

    matches = tuple(
        waler
        for waler in result.walers
        if normalized_source_identity(waler.source_handles) == identity
        and waler.split_subject == subject_key
    )
    if len(matches) != 1 or not (
        is_waler_engineering_line_repair_eligible(matches[0])
        or (
            allow_automatic_replacement
            and matches[0].contact_face_state == "formal"
            and matches[0].engineering_line_authority == "automatic"
        )
    ):
        raise DXFImportError("此圍令不可採用人工正式工程線。")
    target = matches[0]

    staged, start_id, end_id = add_cad_candidate_points(
        result,
        target.id,
        world_start,
        world_end,
        tolerances,
    )

    def grant_authority(waler: Waler) -> Waler:
        changes = {
            "contact_face_state": "formal",
            "engineering_line_authority": "manual_repair",
        }
        if (
            waler.source_width_state != "unique"
            and waler.material_spec_source == "auto_width"
        ):
            changes.update(material_spec="", material_spec_source="")
        return replace(waler, **changes)

    staged = _replace_exact_waler(staged, identity, grant_authority, subject_key)
    staged = apply_candidate_point_selection(
        staged,
        target.id,
        start_id,
        end_id,
        tolerances,
        selection_source=input_kind,
    )

    def record_selection(waler: Waler) -> Waler:
        changes = {}
        if input_kind == "cad_manual":
            manual_line = EngineeringLineCandidate(
                "cad_manual_line",
                "CAD 人工指定工程線",
                (float(world_start[0]), float(world_start[1])),
                (float(world_end[0]), float(world_end[1])),
                "cad_temp",
            )
            changes.update(
                line_candidates=tuple(
                    candidate
                    for candidate in waler.line_candidates
                    if candidate.id != manual_line.id
                )
                + (manual_line,),
                selected_candidate_id=manual_line.id,
            )
        elif selected_candidate_id:
            changes["selected_candidate_id"] = selected_candidate_id
        return replace(waler, **changes) if changes else waler

    staged = _replace_exact_waler(staged, identity, record_selection, subject_key)
    terminal_rebuild = _rebuild_manual_terminal_state(
        result,
        staged,
        identity,
        tolerances,
        subject_key,
    )
    staged = terminal_rebuild.result
    staged = replace(
        staged,
        messages=replace_waler_engineering_line_diagnostics(
            staged.messages,
            identity,
            staged.walers,
        ),
    )
    initialized = initialize_waler_contact_review(
        staged,
        tolerances,
        rebuild_baselines=True,
        manual_support_normals={
            target.id: terminal_rebuild.target_support_normal,
        },
    )
    if result.waler_splits.operations:
        previous = {review.waler_id: review for review in result.waler_contact_reviews if review.waler_id != target.id}
        initialized = replace(initialized, waler_contact_reviews=tuple(
            previous.get(review.waler_id, review) for review in initialized.waler_contact_reviews))
    return initialized


def formalize_waler_source_engineering_line(
    result: DXFImportResult,
    baseline,
    world_start: tuple[float, float],
    world_end: tuple[float, float],
    *,
    input_kind: str = "cad_manual",
    tolerances: GeometryTolerances | None = None,
) -> DXFImportResult:
    """Create one staged root Waler and run the existing formalization core.

    ``baseline`` must have been produced by the strict source baseline resolver.
    The provisional insertion and the downstream rebuild both occur on immutable
    results, so an exception cannot consume a live ID or leave a partial member.
    """

    from .waler_source_repair import stage_waler_from_baseline

    staged, _member = stage_waler_from_baseline(result, baseline)
    rebuilt = formalize_waler_engineering_line(
        staged,
        baseline.source_handles,
        world_start,
        world_end,
        input_kind=input_kind,
        tolerances=tolerances,
    )
    # The source diagnostic producer is replaced only after the complete
    # formalization/rebuild returned successfully.  Use the explicit producer
    # ledger shared by all three roles; code prefixes and message text are not
    # replacement authority.
    from .source_repair_diagnostics import replace_source_geometry_diagnostics

    return replace_source_geometry_diagnostics(
        rebuilt, "waler", baseline.source_handles,
    )
