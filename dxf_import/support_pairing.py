"""Detect reviewable double-support relationships after Strut recognition."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
import json
import math
from typing import Any, Mapping, Sequence, TYPE_CHECKING

if TYPE_CHECKING:
    from .elevation_context import ElevationContext

from .geometry import (
    _angle_difference_deg,
    _length,
    _line_distance,
    _midpoint,
    _projection_overlap_ratio,
)
from .models import (
    DXFImportResult,
    DoubleSupportCandidate,
    DoubleSupportQualificationIssue,
    GeometryTolerances,
    Strut,
    StrutTerminalTopology,
    ValidationMessage,
    DoubleSupportAssessment,
    DoubleSupportSetting,
    ManualDoubleSupportPair,
)
from bracing_optimizer.domain.project_domain import LineSegment, Point as DomainPoint
from bracing_optimizer.domain.support_adjacency import (
    LENGTH_TOLERANCE_MM,
    build_axis_fact,
    validate_support_axes,
)


DoubleSupportSourceIdentity = tuple[tuple[str, ...], tuple[str, ...]]


@dataclass(frozen=True)
class ManualDoubleSupportData:
    """Parsed definitions plus lossless quarantined data, never an active pair."""

    definitions: tuple[ManualDoubleSupportPair, ...] = ()
    rejected_entries: tuple[str, ...] = ()
    unknown_block: str | None = None

    @property
    def errors(self) -> tuple[str, ...]:
        return (("人工雙路支撐資料格式未知，原資料已保留，請檢查保存檔。",)
                if self.unknown_block is not None else
                tuple(f"第 {index + 1} 筆人工配對資料無法安全解析，原資料已保留。"
                      for index in range(len(self.rejected_entries))))


def manual_double_support_from_review_state(state: Mapping[str, Any]) -> ManualDoubleSupportData:
    if "manual_double_support_pairs" not in state:
        return ManualDoubleSupportData()
    block = state["manual_double_support_pairs"]
    if (not isinstance(block, Mapping) or set(block) != {"format_version", "pairs"}
            or type(block.get("format_version")) is not int
            or block.get("format_version") != 1 or not isinstance(block.get("pairs"), list)):
        return ManualDoubleSupportData(unknown_block=json.dumps(block, ensure_ascii=False))
    definitions, rejected = [], []
    for entry in block["pairs"]:
        try:
            if not isinstance(entry, Mapping):
                raise ValueError("pair must be an object")
            if set(entry) != {"first_source_handles", "second_source_handles"}:
                raise ValueError("unknown pair fields")
            definition = ManualDoubleSupportPair(entry.get("first_source_handles"), entry.get("second_source_handles"))
        except (TypeError, ValueError):
            rejected.append(json.dumps(entry, ensure_ascii=False))
        else:
            definitions.append(definition)
    return ManualDoubleSupportData(tuple(definitions), tuple(rejected))


def serialize_manual_double_support(data: ManualDoubleSupportData) -> Any:
    if data.unknown_block is not None:
        return json.loads(data.unknown_block)
    return {"format_version": 1, "pairs": [
        {"first_source_handles": list(item.first_source_handles),
         "second_source_handles": list(item.second_source_handles)}
        for item in sorted(data.definitions)
    ] + [json.loads(entry) for entry in data.rejected_entries]}


def rebuild_double_support_projection(
    result: DXFImportResult, tolerances: GeometryTolerances | None = None, *,
    detect: bool = True,
) -> DXFImportResult:
    """Keep the full auto graph, configured rows and effective pairs separate."""
    tolerances = tolerances or GeometryTolerances()
    graph = (detect_double_support_candidates(result.struts, tolerances,
              elevation_context=result.elevation_context) if detect else
             (result.double_support_candidate_graph or tuple(
                 item for item in result.double_support_candidates if item.origin == "auto")))
    decisions = dict(result.double_support_auto_decisions)
    if not decisions and not result.double_support_candidate_graph:
        # Compatibility for callers supplying the legacy candidate DTO directly.
        decisions = {key: False for item in result.double_support_candidates
                     if item.origin == "auto" and item.qualification_status == "eligible"
                     and not item.ambiguous and not item.accepted
                     if (key := double_support_candidate_identity(result, item)) is not None}
    definitions = result.manual_double_support_pairs
    counts = Counter(source for item in definitions for source in item.identity)
    assessments = [assess_manual_double_support_pair(result, item, tolerances) for item in definitions]
    settings = []
    for assessment in assessments:
        collision = any(counts[source] > 1 for source in assessment.definition.identity)
        reasons = assessment.reasons + (("保存的人工配對重複占用來源，請移除衝突定義。",) if collision else ())
        settings.append(DoubleSupportSetting(
            assessment.definition, assessment.first_strut_id, assessment.second_strut_id,
            "manual", not reasons, reasons, assessment.reminders, assessment.measurement,
        ))
    reserved = double_support_occupation(settings)
    source_counts = Counter(_strut_source_identity(member) for member in result.struts)
    merged = []
    auto_invalid = []
    for candidate in graph:
        key = double_support_candidate_identity(result, candidate)
        assessment = (assess_manual_double_support_pair(result, ManualDoubleSupportPair(*key), tolerances)
                      if key is not None and key[0] != key[1] and result.elevation_context is not None else None)
        active = (candidate.is_formally_accepted and key is not None
                  and key[0] != key[1] and (assessment is None or assessment.valid)
                  and all(source_counts[source] == 1 for source in key)
                  and decisions.get(key) is not False
                  and not any(source in reserved for source in key))
        merged.append(replace(candidate, accepted=active))
        if candidate.qualification_status == "eligible" and assessment is not None and not assessment.valid:
            auto_invalid.append((candidate, assessment.reasons))
        if active:
            definition = ManualDoubleSupportPair(*key)
            first, second = (next(member.id for member in result.struts
                                 if _strut_source_identity(member) == source) for source in key)
            settings.append(DoubleSupportSetting(definition, first, second, "auto", True,
                                                  measurement=candidate))
    for index, item in enumerate(settings):
        if item.origin == "manual" and item.valid and item.measurement is not None:
            merged.append(replace(item.measurement, id=f"MANUAL{index+1}", accepted=True,
                                  qualification_status="eligible", ambiguous=False))
    messages = tuple(message for message in result.messages if message.code not in {
        "MANUAL_DOUBLE_SUPPORT_INVALID", "MANUAL_DOUBLE_SUPPORT_DATA_INVALID", "DOUBLE_SUPPORT_PARTNER_UNRESOLVED",
        "DOUBLE_SUPPORT_TOPOLOGY_UNRESOLVED", "DOUBLE_SUPPORT_FORMAL_INVALID",
        "DOUBLE_SUPPORT_LEGACY_REQUIRES_REVIEW"})
    _, legacy_messages = revalidate_explicit_double_support_targets(
        replace(result, double_support_candidates=tuple(graph)), decisions)
    messages += legacy_messages
    messages += tuple(ValidationMessage(
        "error", "MANUAL_DOUBLE_SUPPORT_INVALID", "人工雙路配對失效：" + "；".join(item.reasons),
        "strut", tuple(handle for source in item.identity for handle in source),
        tuple(identifier for identifier in (item.first_strut_id, item.second_strut_id) if identifier),
    ) for item in settings if not item.valid)
    messages += tuple(ValidationMessage("error", "MANUAL_DOUBLE_SUPPORT_DATA_INVALID", reason, "strut")
                      for reason in result.manual_double_support_errors)
    messages += tuple(ValidationMessage(
        "warning", "DOUBLE_SUPPORT_FORMAL_INVALID", "自動雙路候選未通過正式工程條件：" + "；".join(reasons),
        "strut", member_ids=(candidate.first_strut_id, candidate.second_strut_id),
    ) for candidate, reasons in auto_invalid)
    # Partner ambiguity is diagnostic evidence; a valid explicit choice resolves it.
    for item in graph:
        key = double_support_candidate_identity(result, item)
        if item.qualification_status != "eligible":
            messages += (ValidationMessage(
                "warning", "DOUBLE_SUPPORT_TOPOLOGY_UNRESOLVED",
                f"自動候選 {item.first_strut_id} / {item.second_strut_id} 未形成設定："
                + "；".join(issue.message for issue in item.issues), "strut",
                tuple(handle for source in key for handle in source) if key else (),
                (item.first_strut_id, item.second_strut_id)),)
        if item.ambiguous and key is not None:
            resolved = any(source in reserved for source in key)
            messages += (ValidationMessage(
                "info" if resolved else "warning", "DOUBLE_SUPPORT_PARTNER_UNRESOLVED",
                "自動雙路候選有多個對象；" + ("已由人工設定指定配對。" if resolved else "可在雙路支撐設定人工新增。"),
                "strut", tuple(handle for source in key for handle in source),
                (item.first_strut_id, item.second_strut_id)),)
    return replace(result, double_support_candidate_graph=tuple(graph),
                   double_support_candidates=tuple(merged), double_support_settings=tuple(settings),
                   double_support_auto_decisions=tuple(sorted(decisions.items())), messages=messages)


def double_support_occupation(
    settings: Sequence[DoubleSupportSetting],
) -> dict[tuple[str, ...], str]:
    """Only configured current members reserve sources, never candidate edges."""
    occupied: dict[tuple[str, ...], str] = {}
    for item in settings:
        for handles, identifier, partner in (
            (item.identity[0], item.first_strut_id, item.second_strut_id),
            (item.identity[1], item.second_strut_id, item.first_strut_id),
        ):
            if not identifier:
                continue
            other = partner or "／".join(
                item.identity[1] if handles == item.identity[0] else item.identity[0]
            )
            occupied[handles] = (
                f"{identifier} 已與 {other} 設定為雙路支撐，請先移除原配對。"
                if item.valid else
                f"{identifier} 已由人工設定與 {other} 配對，但目前失效："
                + "；".join(item.reasons) + "，請先移除原配對。"
            )
    return occupied


def double_support_member_choices(result: DXFImportResult) -> tuple[Strut, ...]:
    counts = Counter(_strut_source_identity(member) for member in result.struts)
    choices = []
    for member in result.struts:
        identity = _strut_source_identity(member)
        line = (member.world_start or member.start, member.world_end or member.end)
        if (identity and counts[identity] == 1 and member.source_axis_supported
                and all(math.isfinite(value) for point in line for value in point)
                and _length(*line) > 0 and result.elevation_context is not None
                and result.elevation_context.reading("strut", member).is_set
                and type(result.elevation_context.reading("strut", member).value_mm) is int
                and not any(identity != other and set(identity).intersection(other)
                            for other in counts if other)):
            choices.append(member)
    return tuple(sorted(choices, key=lambda member: member.id))


def assess_manual_double_support_pair(
    result: DXFImportResult,
    definition: ManualDoubleSupportPair,
    tolerances: GeometryTolerances | None = None,
    *,
    occupied: Mapping[tuple[str, ...], str] | None = None,
) -> DoubleSupportAssessment:
    """Measure current canonical facts without changing geometry or decisions."""
    tolerances = tolerances or GeometryTolerances()
    sources: dict[tuple[str, ...], list[Strut]] = {}
    for member in result.struts:
        sources.setdefault(_strut_source_identity(member) or (), []).append(member)
    matches = [sources.get(identity, []) for identity in definition.identity]
    identifiers = tuple(values[0].id if len(values) == 1 else "" for values in matches)
    reasons = []
    for identity, values in zip(definition.identity, matches):
        if len(values) != 1:
            reasons.append("／".join(identity) + ("：支撐來源缺失或已排除。" if not values else "：支撐來源不唯一。"))
        if occupied and identity in occupied:
            reasons.append(occupied[identity])
    if any(len(values) != 1 for values in matches):
        return DoubleSupportAssessment(definition, *identifiers, reasons=tuple(reasons))
    first, second = (values[0] for values in matches)
    if any(set(identity).intersection(other_identity) and identity != other_identity
           for identity in definition.identity for other_identity in sources if other_identity):
        reasons.append("支撐來源與其他構件重疊，無法唯一辨識完整來源。")
    lines = tuple((member.world_start or member.start, member.world_end or member.end)
                  for member in (first, second))
    reliable = all(member.source_axis_supported for member in (first, second))
    finite = all(math.isfinite(value) for line in lines for point in line for value in point)
    if not reliable or not finite or any(_length(*line) <= 0 for line in lines):
        reasons.append("支撐必須有可靠、非零長度的來源軸線。")
        return DoubleSupportAssessment(definition, *identifiers, reasons=tuple(reasons))
    context = result.elevation_context
    def same_elevation(first_role, left, second_role, right):
        try:
            return context is not None and context.compatible(first_role, left, second_role, right)
        except (TypeError, ValueError):
            return False
    if not same_elevation("strut", first, "strut", second):
        reasons.append("兩支支撐的中心高程必須有效且相同（整數 mm 完全相等）。")
    status, terminal_issues = _qualify_waler_topology(first, second)
    if status != "eligible":
        reasons.extend(
            f"{issue.member_id} "
            + ({"start": "起點", "end": "終點"}.get(issue.terminal_name, ""))
            + "：" + issue.message
            for issue in terminal_issues
        )
    walers = {member.id: member for member in result.walers}
    for member in (first, second):
        if member.from_waler and member.from_waler == member.to_waler:
            reasons.append(f"{member.id} 兩端必須連接不同的正式圍令。")
        for terminal, identifier in (("start", member.from_waler), ("end", member.to_waler)):
            if not identifier or identifier not in walers:
                reasons.append(f"{member.id} 尚未連到唯一的正式圍令。")
            elif walers[identifier].contact_face_state != "formal":
                reasons.append(f"{member.id} 的圍令 {identifier} 工程線尚未正式確定。")
            elif not same_elevation("strut", member, "waler", walers[identifier]):
                reasons.append(f"{member.id} 與圍令 {identifier} 的高程必須有效且相同。")
            elif member.terminal_topology_authoritative:
                from .waler_identity import waler_subject_identity, waler_reference_identity
                expected = waler_subject_identity(walers[identifier])
                observed = {waler_reference_identity(fact.waler_source_handles, fact.waler_subject)
                            for fact in member.terminal_topology if fact.terminal_name == terminal
                            and fact.waler_source_handles and not fact.reason_code
                            and not fact.competing_waler_source_handles}
                if not expected or observed != {expected}:
                    reasons.append(f"{member.id} 的端點來源證據與目前正式圍令 {identifier} 不一致。")
    facts = tuple(build_axis_fact(member.id, LineSegment(
        DomainPoint(*line[0]), DomainPoint(*line[1])
    )) for member, line in zip((first, second), lines))
    geometry = validate_support_axes(facts, length_tolerance_mm=LENGTH_TOLERANCE_MM)
    for issue in geometry.issues:
        if issue.code == "ZONING_ANGLE_OUT_OF_TOLERANCE":
            reasons.append(f"無向軸線角差 {issue.actual_value:g}° 超出正式 {issue.tolerance:g}° 限制。")
        elif issue.code == "ZONING_LENGTH_OUT_OF_TOLERANCE":
            reasons.append(f"兩支長差 {issue.actual_value:g} mm 超出正式 {issue.tolerance:g} mm 限制。")
        else:
            reasons.append("支撐軸線不符合正式雙路工程條件。")
    angle = _angle_difference_deg(*lines)
    spacing = sum(_line_distance(_midpoint(*lines[i]), *lines[1-i]) for i in (0, 1)) / 2
    overlap = _projection_overlap_ratio(*lines)
    difference = abs(_length(*lines[0]) - _length(*lines[1]))
    reminders = []
    if abs(spacing-tolerances.double_support_spacing_mm) > tolerances.double_support_spacing_tolerance_mm:
        reminders.append(f"間距 {spacing:g} mm 超出自動辨識範圍，可人工指定。")
    if angle > tolerances.parallel_angle_tolerance_deg:
        reminders.append(f"角差 {angle:g}° 超出自動辨識門檻。")
    if overlap < tolerances.double_support_overlap_ratio:
        reminders.append(f"投影重疊率 {overlap:.1%} 低於自動辨識門檻。")
    if difference > tolerances.double_support_length_tolerance_mm:
        reminders.append(f"長差 {difference:g} mm 超出自動辨識門檻。")
    measurement = DoubleSupportCandidate(
        "", first.id, second.id, spacing, angle, overlap, difference, 0.,
        accepted=False, qualification_status=status, issues=terminal_issues, origin="manual",
    )
    return DoubleSupportAssessment(
        definition, *identifiers, reasons=tuple(dict.fromkeys(reasons)),
        reminders=tuple(reminders), measurement=measurement,
    )


def is_formally_accepted_double_support(
    candidate: DoubleSupportCandidate,
) -> bool:
    """Return the shared predicate for formal double-support effects."""

    return candidate.is_formally_accepted


def _strut_source_identity(strut: Strut) -> tuple[str, ...] | None:
    if not strut.source_handles or any(not isinstance(handle, str) or not handle.strip() for handle in strut.source_handles):
        return None
    handles = tuple(
        sorted(
            {
                str(handle).strip().upper()
                for handle in strut.source_handles
                if str(handle).strip()
            }
        )
    )
    return handles or None


def double_support_candidate_identity(
    result: DXFImportResult,
    candidate: DoubleSupportCandidate,
) -> DoubleSupportSourceIdentity | None:
    """Identify a physical pair by both Struts' normalized DXF handles."""

    strut_by_id = {strut.id: strut for strut in result.struts}
    first = strut_by_id.get(candidate.first_strut_id)
    second = strut_by_id.get(candidate.second_strut_id)
    if first is None or second is None:
        return None
    first_identity = _strut_source_identity(first)
    second_identity = _strut_source_identity(second)
    if first_identity is None or second_identity is None:
        return None
    return tuple(sorted((first_identity, second_identity)))


def double_support_decisions_from_review_state(
    state: Mapping[str, Any] | None,
) -> dict[DoubleSupportSourceIdentity, bool]:
    """Read only explicit accepted/rejected decisions from review JSON."""

    if not isinstance(state, Mapping):
        return {}
    raw_items = state.get("double_support_decisions", ())
    if not isinstance(raw_items, Sequence) or isinstance(raw_items, (str, bytes)):
        return {}
    decisions: dict[DoubleSupportSourceIdentity, bool] = {}
    conflicts: set[DoubleSupportSourceIdentity] = set()
    for raw in raw_items:
        if not isinstance(raw, Mapping):
            continue
        first = _normalized_handle_identity(raw.get("first_source_handles", ()))
        second = _normalized_handle_identity(raw.get("second_source_handles", ()))
        if first is None or second is None:
            continue
        identity = tuple(sorted((first, second)))
        accepted = bool(raw.get("accepted", False))
        if identity in decisions and decisions[identity] != accepted:
            conflicts.add(identity)
        else:
            decisions[identity] = accepted
    for identity in conflicts:
        decisions.pop(identity, None)
    return decisions


def _normalized_handle_identity(values: Any) -> tuple[str, ...] | None:
    if isinstance(values, (str, bytes)):
        values = (values,)
    if not isinstance(values, Sequence):
        return None
    handles = tuple(
        sorted(
            {
                str(value).strip().upper()
                for value in values
                if str(value).strip()
            }
        )
    )
    return handles or None


def serialize_double_support_decisions(
    decisions: Mapping[DoubleSupportSourceIdentity, bool],
) -> list[dict[str, Any]]:
    """Return deterministic JSON for explicit double-support decisions."""

    return [
        {
            "first_source_handles": list(identity[0]),
            "second_source_handles": list(identity[1]),
            "accepted": bool(accepted),
        }
        for identity, accepted in sorted(decisions.items())
    ]


def apply_double_support_decisions(
    result: DXFImportResult,
    decisions: Mapping[DoubleSupportSourceIdentity, bool],
) -> tuple[DoubleSupportCandidate, ...]:
    """Replay saved pair decisions onto newly detected candidates."""

    candidates_by_identity: dict[
        DoubleSupportSourceIdentity,
        list[DoubleSupportCandidate],
    ] = {}
    for candidate in result.double_support_candidates:
        identity = double_support_candidate_identity(result, candidate)
        if identity is None or candidate.qualification_status != "eligible":
            continue
        candidates_by_identity.setdefault(identity, []).append(candidate)
    candidate_by_identity = {
        identity: candidates[0]
        for identity, candidates in candidates_by_identity.items()
        if len(candidates) == 1
    }
    updated = tuple(result.double_support_candidates)
    # Reject first, then accept through the existing one-to-one rule.
    for accepted in (False, True):
        for identity, decision in sorted(decisions.items()):
            candidate = candidate_by_identity.get(identity)
            if (
                candidate is None
                or candidate.qualification_status != "eligible"
                or decision != accepted
            ):
                continue
            updated = set_double_support_candidate_accepted(
                updated,
                candidate.id,
                accepted,
            )
    return updated


def revalidate_explicit_double_support_targets(
    result: DXFImportResult,
    decisions: Mapping[DoubleSupportSourceIdentity, bool],
) -> tuple[tuple[DoubleSupportCandidate, ...], tuple[ValidationMessage, ...]]:
    """Keep an invalid explicit pair pending without selecting another partner."""
    candidates = list(result.double_support_candidates)
    messages = []
    for identity, accepted in sorted(decisions.items()):
        if not accepted or any(item.identity == identity for item in result.manual_double_support_pairs):
            continue
        matches = [tuple(member for member in result.struts if _strut_source_identity(member) == source)
                   for source in identity]
        targets = tuple(values[0] for values in matches if len(values) == 1)
        current = [candidate for candidate in candidates
                   if double_support_candidate_identity(result, candidate) == identity]
        if (len(targets) == 2 and len(current) == 1 and current[0].qualification_status == "eligible"
                and (result.elevation_context is None or result.elevation_context.compatible(
                    "strut", targets[0], "strut", targets[1]))):
            continue
        identifiers = {member.id for member in targets}
        messages.append(ValidationMessage(
            "error", "DOUBLE_SUPPORT_LEGACY_REQUIRES_REVIEW",
            "人工指定雙路關係的高程或必要連接已失效；保留原對象待確認，不自動改選。",
            "strut", tuple(handle for source in identity for handle in source), tuple(sorted(identifiers)),
        ))
    return tuple(candidates), tuple(messages)


def _legacy_terminal_topology(strut: Strut) -> tuple[StrutTerminalTopology, ...]:
    return tuple(
        StrutTerminalTopology(name, (waler_id,))
        for name, waler_id in (
            ("start", strut.from_waler),
            ("end", strut.to_waler),
        )
        if waler_id
    )


def _terminal_qualification(
    strut: Strut,
) -> tuple[
    tuple[str, ...] | None,
    tuple[DoubleSupportQualificationIssue, ...],
]:
    facts = (
        strut.terminal_topology
        if strut.terminal_topology_authoritative
        else _legacy_terminal_topology(strut)
    )
    from .waler_identity import waler_reference_identity

    resolved: list[str] = []
    issues: list[DoubleSupportQualificationIssue] = []
    for terminal_name in ("start", "end"):
        terminal_facts = tuple(
            fact for fact in facts if fact.terminal_name == terminal_name
        )
        terminal_identities = tuple(
            sorted(
                {
                    waler_reference_identity(fact.waler_source_handles, fact.waler_subject)
                    for fact in terminal_facts
                    if fact.waler_source_handles
                }
            )
        )
        terminal_resolved = tuple(sorted({tuple(fact.waler_source_handles) for fact in terminal_facts if fact.waler_source_handles}))
        terminal_issues = tuple(
            fact
            for fact in terminal_facts
            if fact.reason_code or fact.competing_waler_source_handles
        )
        if len(terminal_identities) == 1 and not terminal_issues:
            resolved.append(terminal_identities[0])
            continue
        if terminal_issues:
            for fact in terminal_issues:
                issues.append(
                    DoubleSupportQualificationIssue(
                        code=fact.reason_code
                        or "DOUBLE_SUPPORT_WALER_TERMINAL_AMBIGUOUS",
                        member_id=strut.id,
                        member_source_handles=_strut_source_identity(strut) or (),
                        terminal_name=terminal_name,
                        competing_waler_source_handles=(
                            fact.competing_waler_source_handles
                            or terminal_resolved
                        ),
                        message=fact.message
                        or "支撐端點存在多個候選圍令，尚未唯一。",
                    )
                )
        else:
            issues.append(
                DoubleSupportQualificationIssue(
                    code=(
                        "DOUBLE_SUPPORT_WALER_TERMINAL_AMBIGUOUS"
                        if len(terminal_resolved) > 1
                        else "DOUBLE_SUPPORT_WALER_TERMINAL_MISSING"
                    ),
                    member_id=strut.id,
                    member_source_handles=_strut_source_identity(strut) or (),
                    terminal_name=terminal_name,
                    competing_waler_source_handles=terminal_resolved,
                    message=(
                        "支撐端點存在多個候選圍令，尚未唯一。"
                        if len(terminal_resolved) > 1
                        else "支撐端點尚未建立唯一圍令連接。"
                    ),
                )
            )
    if issues:
        return None, tuple(
            sorted(
                issues,
                key=lambda item: (
                    item.member_source_handles,
                    item.terminal_name,
                    item.code,
                    item.competing_waler_source_handles,
                ),
            )
        )
    return tuple(sorted(resolved)), ()


def _qualify_waler_topology(
    first: Strut,
    second: Strut,
) -> tuple[str, tuple[DoubleSupportQualificationIssue, ...]]:
    first_pair, first_issues = _terminal_qualification(first)
    second_pair, second_issues = _terminal_qualification(second)
    if first_issues or second_issues:
        return "pending_waler", tuple((*first_issues, *second_issues))
    if first_pair == second_pair:
        return "eligible", ()
    return (
        "incompatible_waler",
        (
            DoubleSupportQualificationIssue(
                code="DOUBLE_SUPPORT_WALER_PAIR_INCOMPATIBLE",
                member_id=f"{first.id}/{second.id}",
                member_source_handles=tuple(
                    sorted(
                        {
                            *(_strut_source_identity(first) or ()),
                            *(_strut_source_identity(second) or ()),
                        }
                    )
                ),
                terminal_name="",
                competing_waler_source_handles=tuple(
                    sorted({*(first_pair or ()), *(second_pair or ())})
                ),
                message="兩支支撐的唯一圍令組合不同。",
            ),
        ),
    )


def detect_double_support_candidates(
    struts: Sequence[Strut],
    tolerances: GeometryTolerances | None = None,
    *,
    elevation_context: ElevationContext | None = None,
) -> tuple[DoubleSupportCandidate, ...]:
    """Build the complete deterministic geometry-qualified pairing graph."""

    tolerances = tolerances or GeometryTolerances()
    ordered_struts = tuple(
        sorted(
            struts,
            key=lambda item: (_strut_source_identity(item) or (), item.id),
        )
    )
    raw: list[DoubleSupportCandidate] = []
    for first_index, first in enumerate(ordered_struts):
        first_line = (first.world_start or first.start, first.world_end or first.end)
        first_length = _length(*first_line)
        if first_length <= 0 or not first.source_axis_supported:
            continue
        for second in ordered_struts[first_index + 1 :]:
            if elevation_context is not None and not elevation_context.compatible("strut", first, "strut", second):
                continue
            if not second.source_axis_supported:
                continue
            second_line = (
                second.world_start or second.start,
                second.world_end or second.end,
            )
            second_length = _length(*second_line)
            if second_length <= 0:
                continue
            angle_difference = _angle_difference_deg(first_line, second_line)
            if angle_difference > tolerances.parallel_angle_tolerance_deg:
                continue
            spacing = (
                _line_distance(_midpoint(*second_line), *first_line)
                + _line_distance(_midpoint(*first_line), *second_line)
            ) / 2
            spacing_delta = abs(spacing - tolerances.double_support_spacing_mm)
            if spacing_delta > tolerances.double_support_spacing_tolerance_mm:
                continue
            overlap_ratio = _projection_overlap_ratio(first_line, second_line)
            if overlap_ratio < tolerances.double_support_overlap_ratio:
                continue
            length_difference = abs(first_length - second_length)
            if length_difference > tolerances.double_support_length_tolerance_mm:
                continue
            spacing_score = 1.0 - spacing_delta / max(
                tolerances.double_support_spacing_tolerance_mm, 1e-9
            )
            angle_score = 1.0 - angle_difference / max(
                tolerances.parallel_angle_tolerance_deg, 1e-9
            )
            overlap_score = (
                overlap_ratio - tolerances.double_support_overlap_ratio
            ) / max(1.0 - tolerances.double_support_overlap_ratio, 1e-9)
            length_score = 1.0 - length_difference / max(
                tolerances.double_support_length_tolerance_mm, 1e-9
            )
            confidence = max(
                0.0,
                min(
                    1.0,
                    0.45 * spacing_score
                    + 0.20 * angle_score
                    + 0.20 * overlap_score
                    + 0.15 * length_score,
                ),
            )
            status, issues = _qualify_waler_topology(first, second)
            raw.append(
                DoubleSupportCandidate(
                    id="",
                    first_strut_id=first.id,
                    second_strut_id=second.id,
                    centerline_spacing=spacing,
                    angle_difference_deg=angle_difference,
                    overlap_ratio=overlap_ratio,
                    length_difference=length_difference,
                    confidence=confidence,
                    accepted=status == "eligible",
                    qualification_status=status,
                    issues=issues,
                )
            )

    occurrences = Counter(
        member_id
        for candidate in raw
        for member_id in (candidate.first_strut_id, candidate.second_strut_id)
    )
    results = []
    for index, candidate in enumerate(raw, start=1):
        ambiguous = any(
            occurrences[member_id] > 1
            for member_id in (candidate.first_strut_id, candidate.second_strut_id)
        )
        warnings = []
        if ambiguous:
            warnings.append("同一支撐存在多個可能配對，必須人工選擇。")
        if candidate.qualification_status == "pending_waler":
            warnings.append("圍令連接尚未唯一，請先處理端點圍令歧義。")
        elif candidate.qualification_status == "incompatible_waler":
            warnings.append("兩支支撐已連接至不同圍令組合，不可作為正式雙路支撐。")
        results.append(
            replace(
                candidate,
                id=f"DG{index}",
                accepted=(
                    candidate.qualification_status == "eligible"
                    and not ambiguous
                ),
                ambiguous=ambiguous,
                warnings=tuple(warnings),
            )
        )
    return tuple(results)


def set_double_support_candidate_accepted(
    candidates: Sequence[DoubleSupportCandidate],
    candidate_id: str,
    accepted: bool,
) -> tuple[DoubleSupportCandidate, ...]:
    """Accept one candidate while preserving one-to-one membership."""

    target = next(
        (candidate for candidate in candidates if candidate.id == candidate_id),
        None,
    )
    if target is None:
        return tuple(candidates)
    if target.qualification_status != "eligible":
        return tuple(candidates)
    occupied = {target.first_strut_id, target.second_strut_id}
    updated = []
    for candidate in candidates:
        shares_member = bool(occupied.intersection({
            candidate.first_strut_id,
            candidate.second_strut_id,
        }))
        if candidate.id == candidate_id:
            updated.append(replace(candidate, accepted=bool(accepted)))
        elif accepted and shares_member:
            updated.append(replace(candidate, accepted=False))
        else:
            updated.append(candidate)
    return tuple(updated)


def preserve_double_support_decisions(
    previous: Sequence[DoubleSupportCandidate],
    detected: Sequence[DoubleSupportCandidate],
) -> tuple[DoubleSupportCandidate, ...]:
    """Carry accepted/rejected review decisions across a geometry rebuild.

    This helper is for an in-place geometry rebuild where the recognized
    Strut identities remain stable.  A pair that no longer passes detection
    is not kept; a newly detected pair retains the detector's default state.
    """

    accepted_by_pair = {
        frozenset((item.first_strut_id, item.second_strut_id)): item.accepted
        for item in previous
        if item.qualification_status == "eligible"
        and (item.accepted or not item.ambiguous)
    }
    return tuple(
        replace(
            item,
            accepted=(
                accepted_by_pair.get(
                    frozenset((item.first_strut_id, item.second_strut_id)),
                    item.accepted,
                )
                if item.qualification_status == "eligible"
                else False
            ),
        )
        for item in detected
    )


def preserve_double_support_result_decisions(
    previous: DXFImportResult,
    detected: DXFImportResult,
) -> tuple[DoubleSupportCandidate, ...]:
    """Carry review decisions across re-recognition by DXF source identity.

    Source exclusion may renumber S1/S2-style IDs.  Matching the normalized
    source-handle sets of both members prevents an old decision from being
    applied to a different physical pair that happens to reuse those IDs.
    """

    decisions: dict[tuple[tuple[str, ...], tuple[str, ...]], bool] = {}
    conflicting_identities: set[
        tuple[tuple[str, ...], tuple[str, ...]]
    ] = set()
    for candidate in previous.double_support_candidates:
        if candidate.qualification_status != "eligible":
            continue
        if candidate.ambiguous and not candidate.accepted:
            continue
        identity = double_support_candidate_identity(previous, candidate)
        if identity is None:
            continue
        if identity in decisions and decisions[identity] != candidate.accepted:
            conflicting_identities.add(identity)
        else:
            decisions[identity] = candidate.accepted
    for identity in conflicting_identities:
        decisions.pop(identity, None)

    return tuple(
        replace(
            candidate,
            accepted=(
                decisions.get(identity, candidate.accepted)
                if candidate.qualification_status == "eligible"
                else False
            ),
        )
        if (
            identity := double_support_candidate_identity(detected, candidate)
        ) is not None
        else candidate
        for candidate in detected.double_support_candidates
    )


__all__ = [
    "DoubleSupportSourceIdentity",
    "apply_double_support_decisions",
    "detect_double_support_candidates",
    "double_support_candidate_identity",
    "double_support_decisions_from_review_state",
    "is_formally_accepted_double_support",
    "preserve_double_support_decisions",
    "preserve_double_support_result_decisions",
    "serialize_double_support_decisions",
    "set_double_support_candidate_accepted",
]
