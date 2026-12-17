"""Pure source-bound design assignment and eligibility for Live DXF Review."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
import json
from typing import Mapping, Sequence

from bracing_optimizer.domain.support_design import SupportDesignSettings, settings_from_data
from bracing_optimizer.domain.member_design import MemberAssignment, MemberDesignSettings, MEMBER_ROLES
from .models import DXFImportResult, ReviewItem
from .review_confirmation import review_confirmation_identity, review_item_can_be_confirmed
from .source_exclusion import canonical_source_identity


@dataclass(frozen=True)
class ReviewDesignState:
    settings: SupportDesignSettings | MemberDesignSettings = SupportDesignSettings()
    assignments: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.settings, MemberDesignSettings):
            canonical = tuple(sorted((a.member_id, a.zone_id) for a in self.settings.assignments))
            if self.assignments and self.assignments != canonical:
                raise ValueError("Review 構件歸屬投影與設定不一致。")
            for assignment in self.settings.assignments:
                _validate_source_role(assignment.member_id, assignment.role)
            for beam in self.settings.beam_settings:
                _validate_source_role(beam.member_id, "beam")
            object.__setattr__(self, "assignments", canonical)
            return
        if not isinstance(self.settings, SupportDesignSettings) or not isinstance(self.assignments, tuple):
            raise ValueError("Review 設計設定必須使用不可變 state。")
        if any(not isinstance(pair, tuple) or len(pair) != 2 for pair in self.assignments):
            raise ValueError("Review 設計分區指派必須是不可變的來源／分區配對。")
        keys = set()
        zone_ids = {zone.id for zone in self.settings.zones}
        for key, zone_id in self.assignments:
            if (not isinstance(key, str) or not key.startswith("strut:") or not key[6:]
                    or key in keys or not isinstance(zone_id, str) or zone_id not in zone_ids):
                raise ValueError("Review 設計分區來源或引用不一致。")
            keys.add(key)

    def to_data(self) -> dict:
        if isinstance(self.settings, MemberDesignSettings):
            return self.settings.to_data()
        return {**self.settings.to_data(), "assignments": dict(self.assignments)}


def review_design_from_data(value) -> ReviewDesignState:
    if isinstance(value, Mapping) and type(value.get("format_version")) is int and value["format_version"] == 2:
        return ReviewDesignState(settings_from_data(value))
    if not isinstance(value, Mapping) or set(value) != {"format_version", "forms", "zones", "assignments"}:
        raise ValueError("Review support_design_settings 格式錯誤。")
    assignments = value["assignments"]
    if not isinstance(assignments, Mapping):
        raise ValueError("Review 設計分區 assignments 必須是物件。")
    settings = settings_from_data({key: value[key] for key in ("format_version", "forms", "zones")})
    return ReviewDesignState(settings, tuple(sorted(assignments.items())))


def rebind_review_design(state: ReviewDesignState, source_mapping: Mapping[str, str]) -> ReviewDesignState:
    """Consume only the existing recovery planner's proven source matches."""
    if isinstance(state.settings, MemberDesignSettings):
        keys = [a.member_id for a in state.settings.assignments] + [b.member_id for b in state.settings.beam_settings]
        proposed = {key: source_mapping.get(key) for key in keys}
        counts = Counter(value for value in proposed.values() if value)
        def rebound(key: str, role: str) -> str:
            target = proposed[key]
            return target if target and counts[target] == 1 else role + ":pending:" + key
        return ReviewDesignState(replace(state.settings,
            assignments=tuple(replace(a, member_id=rebound(a.member_id, a.role)) for a in state.settings.assignments),
            beam_settings=tuple(replace(b, member_id=rebound(b.member_id, "beam")) for b in state.settings.beam_settings)))
    proposed = {source: source_mapping.get(source) for source, _ in state.assignments}
    counts = Counter(value for value in proposed.values() if value)
    assignments = []
    for source, zone_id in state.assignments:
        target = proposed[source]
        if not target or counts[target] != 1:
            target = source if source.startswith("strut:pending:") else "strut:pending:" + source[6:]
        assignments.append((target, zone_id))
    return ReviewDesignState(state.settings, tuple(sorted(assignments)))


@dataclass(frozen=True)
class ReviewDesignEntry:
    key: str
    member_id: str
    source_width: float | None
    eligible: bool
    reason: str = ""
    zone_id: str | None = None
    role: str = "strut"


def design_entries(
    result: DXFImportResult | None, review_items: Sequence[ReviewItem], state: ReviewDesignState,
    *, tolerances=None,
) -> tuple[ReviewDesignEntry, ...]:
    if isinstance(state.settings, MemberDesignSettings):
        return member_design_entries(result, review_items, state, tolerances=tolerances)
    assignments = dict(state.assignments)
    if result is None:
        return tuple(ReviewDesignEntry(key, "", None, False, "來源尚未恢復或失效，待處理", zone_id)
                     for key, zone_id in state.assignments)
    identities = [canonical_source_identity("strut", member.source_handles) if member.source_handles else ""
                  for member in result.struts]
    counts = Counter(identities)
    member_counts = Counter(member.id for member in result.struts)
    entries = []
    seen = set()
    for member, key in zip(result.struts, identities):
        if not key or counts[key] != 1:
            continue
        items = [item for item in review_items if item.role == "strut" and item.member_id == member.id
                 and review_confirmation_identity(item) == key]
        eligible = (member_counts[member.id] == 1 and len(items) == 1 and review_item_can_be_confirmed(items[0])
                    and not any(str(problem.severity).lower() in {"error", "critical"} for problem in items[0].problems))
        entries.append(ReviewDesignEntry(key, member.id, member.source_width, eligible,
                                        "" if eligible else "辨識未完成或本支撐存在阻擋問題", assignments.get(key)))
        seen.add(key)
    for key, zone_id in state.assignments:
        if key not in seen:
            entries.append(ReviewDesignEntry(key, "", None, False, "來源失效或無法唯一對應，待處理", zone_id))
    return tuple(entries)


def stage_review_design(
    before: ReviewDesignState, settings: SupportDesignSettings | MemberDesignSettings, assignments: Mapping[str, str],
    entries: Sequence[ReviewDesignEntry],
) -> ReviewDesignState:
    if isinstance(settings, MemberDesignSettings):
        if not isinstance(before.settings, MemberDesignSettings):
            raise ValueError("Review 設定模式必須經明確整理草稿轉換。")
        state = ReviewDesignState(settings)
        previous = {(a.role, a.member_id): a.zone_id for a in before.settings.assignments}
        eligible = {(entry.role, entry.key) for entry in entries if entry.eligible}
        for assignment in settings.assignments:
            key = assignment.role, assignment.member_id
            if previous.get(key) != assignment.zone_id and key not in eligible:
                raise ValueError("只有正式且無幾何／來源阻擋的構件能加入分區。")
        old_beams = {b.member_id: b for b in before.settings.beam_settings}
        for beam in settings.beam_settings:
            if old_beams.get(beam.member_id) != beam and ("beam", beam.member_id) not in eligible:
                raise ValueError("托梁來源失效或不唯一，請先處理來源問題。")
        roles = {form.id: form.role for form in before.settings.forms}
        if any(form.id in roles and roles[form.id] != form.role for form in settings.forms):
            raise ValueError("型式種類固定，請另建不同種類型式。")
        return state
    state = ReviewDesignState(settings, tuple(sorted(assignments.items())))
    previous = dict(before.assignments)
    eligible = {entry.key for entry in entries if entry.eligible}
    for key, zone_id in state.assignments:
        if previous.get(key) != zone_id and key not in eligible:
            raise ValueError("只有正式辨識且無阻擋錯誤的支撐能加入分區。")
    return state


def _is_corner_brace_repair_key(key: str, role: str) -> bool:
    """Format check only: the repair subject key `elevation_identity` emits.

    The dict content is not parsed as authority; matching stays with
    `elevation_identity` of the current repaired member.
    """
    if role != "corner_brace" or not key.startswith("["):
        return False
    try:
        value = json.loads(key)
    except ValueError:
        return False
    return (isinstance(value, list) and len(value) == 2 and value[0] == "corner_brace"
            and isinstance(value[1], dict) and bool(value[1]))


def _validate_source_role(key: str, role: str) -> None:
    if _is_corner_brace_repair_key(key, role):
        return
    try:
        namespace = json.loads(key)[0] if key.startswith("[") else key
        if not isinstance(namespace, str) or not namespace.startswith(role + ":") or namespace == role + ":":
            raise ValueError
    except (ValueError, TypeError, IndexError) as exc:
        raise ValueError("Review 設定的來源身分與構件種類不符。") from exc


def recovery_design_source_mapping(settings: MemberDesignSettings, identity_map: Mapping[str, tuple[str, ...]], result) -> dict[str, str]:
    """Adapt proven critical matches to current full subjects, never display IDs."""
    from .member_elevations import ROLE_COLLECTIONS, elevation_identity
    from .waler_identity import WalerSubjectKey
    mapping = {}
    for assignment in settings.assignments:
        key, role = assignment.member_id, assignment.role
        base = json.loads(key)[0] if key.startswith("[") else key
        handles = identity_map.get(base)
        if handles is None:
            continue  # Auxiliary sources have no critical-member proof port.
        candidates = [member for member in getattr(result, ROLE_COLLECTIONS[role])
                      if tuple(sorted(member.source_handles)) == tuple(sorted(handles))]
        if role == "waler" and key.startswith("["):
            old = WalerSubjectKey.parse(key)
            candidates = [member for member in candidates if member.split_subject is not None
                          and member.split_subject.node_id == old.node_id]
        elif role == "waler":
            candidates = [member for member in candidates if member.split_subject is None]
        if len(candidates) == 1:
            target = elevation_identity(role, candidates[0])
            if target is not None:
                mapping[key] = target
    return mapping


def member_design_entries(result, review_items, state: ReviewDesignState, *, tolerances=None) -> tuple[ReviewDesignEntry, ...]:
    """Separate repairable elevation settings from the original geometry gate."""
    from .member_elevations import ROLE_COLLECTIONS, elevation_identity
    from .member_design_projection import review_design_key
    from .candidate_points import connect_components_to_walers
    from .models import GeometryTolerances
    assignments = {a.member_id: a.zone_id for a in state.settings.assignments}
    roles = {a.member_id: a.role for a in state.settings.assignments}
    roles.update({b.member_id: "beam" for b in state.settings.beam_settings})
    if result is None:
        return tuple(ReviewDesignEntry(key, "", None, False, "來源尚未恢復，待處理", assignments.get(key), role)
                     for key, role in roles.items())
    recoverable_connections = {"STRUT_NOT_CONNECTED", "STRUT_ONE_END_NOT_CONNECTED", "BRACE_NOT_CONNECTED", "BRACE_ONE_END_NOT_CONNECTED"}
    # This disposable geometry qualification never publishes a connection or
    # supplies an elevation. It only identifies errors settings can repair.
    _struts, _braces, geometry_messages = connect_components_to_walers(
        result.struts, result.braces, result.walers, tolerances or GeometryTolerances())
    geometry_blockers = {(m.role, tuple(m.source_handles), m.code) for m in geometry_messages
                         if str(m.severity).lower() in {"error", "critical"}}
    recoverable_faces = _geometry_qualified_contact_faces(result, tolerances or GeometryTolerances())
    entries, seen = [], set()
    for role in MEMBER_ROLES:
        collection = getattr(result, ROLE_COLLECTIONS[role])
        def member_key(member):
            return review_design_key(state.settings, role, elevation_identity(role, member),
                                     result.source_elevation_bindings)
        counts = Counter(member_key(member) for member in collection)
        ids = Counter(member.id for member in collection)
        for member in collection:
            key = member_key(member)
            if key is None:
                continue
            matching = [item for item in review_items if item.role == role and item.member_id == member.id and item.status == "recognized"
                        and tuple(item.source_handles) == tuple(member.source_handles)]
            eligible = counts[key] == 1 and ids[member.id] == 1 and len(matching) == 1
            if eligible:
                assessment = matching[0].elevation_connection_assessment
                if role in {"strut", "brace"} and assessment is not None:
                    eligible = assessment.design_zone_eligible
                    entries.append(ReviewDesignEntry(key, member.id, member.source_width, eligible,
                        "" if eligible else "構件存在幾何、來源或辨識阻擋問題", assignments.get(key), role))
                    seen.add(key)
                    continue
                for problem in matching[0].problems:
                    if str(problem.severity).lower() not in {"error", "critical"}:
                        continue
                    repairable = (problem.code == 'ELEVATION_RELATION_REQUIRES_REVIEW' and
                                  (role in ('strut', 'brace') and not any(r == role and handles == tuple(member.source_handles)
                                      for r, handles, _code in geometry_blockers)
                                   or role == 'corner_brace' and _geometry_qualified_manual_corner(result, member, tolerances or GeometryTolerances())) or
                                  problem.code == "WALER_CONTACT_FACE_UNRESOLVED" and key in recoverable_faces or
                                  problem.code in recoverable_connections and
                                  not any(r == role and handles == tuple(member.source_handles)
                                          for r, handles, _code in geometry_blockers))
                    if not repairable:
                        eligible = False
                        break
                if not matching[0].problems and str(matching[0].highest_severity).lower() in {"error", "critical"}:
                    eligible = False
            entries.append(ReviewDesignEntry(key, member.id, member.source_width, eligible,
                "" if eligible else "構件存在幾何、來源或辨識阻擋問題", assignments.get(key), role))
            seen.add(key)
    for key, role in roles.items():
        if key not in seen:
            entries.append(ReviewDesignEntry(key, "", None, False, "來源失效或無法唯一對應，待處理", assignments.get(key), role))
    return tuple(entries)


def _geometry_qualified_manual_corner(result, member, tolerances) -> bool:
    from bracing_optimizer.domain.auxiliary_constraints import CornerAttachmentHost, choose_corner_attachment
    from .waler_identity import waler_subject_identity
    provenance = getattr(member, 'repair_provenance', None)
    if provenance is None:
        return False
    struts = [host for host in result.struts if canonical_source_identity('strut', host.source_handles) == provenance.target_strut_identity]
    walers = [host for host in result.walers if waler_subject_identity(host) == provenance.target_waler_identity]
    if len(struts) != 1 or len(walers) != 1:
        return False
    host, waler = struts[0], walers[0]
    attachment = choose_corner_attachment((member.start, member.end), (CornerAttachmentHost(host.id, (host.start, host.end),
        tuple((endpoint, waler.id, (waler.start, waler.end)) for endpoint in ('from', 'to'))),),
        tolerance_mm=tolerances.connection_tolerance_mm)
    return attachment is not None


def _geometry_qualified_contact_faces(result, tolerances) -> frozenset[str]:
    """Use original source-supported faces and the existing pure terminal rules.

    This qualification publishes no engineering line or hypothetical elevation.
    A genuine missing/competing face remains a blocker for settings admission.
    """
    from .waler_contact_face import (WalerEnvelopeFacts, MemberGeometryFacts,
                                     build_member_terminal_evidence, resolve_waler_contact_faces)
    from .waler_identity import waler_reference_identity, waler_subject_identity
    faces = []
    for member in result.walers:
        boundaries = tuple((line.world_start, line.world_end) for line in member.line_candidates
                           if line.source == "recognized_boundary")
        if member.source_width_state != "unique" or len(boundaries) != 2:
            continue
        faces.append(WalerEnvelopeFacts(waler_subject_identity(member), member.source_handles,
            (member.start, member.end), boundaries, member.source_width, boundaries,
            split_subject=member.split_subject, double_waler=member.double_waler))
    members = tuple(MemberGeometryFacts(role, member.source_handles, (member.start, member.end))
                    for role, collection in (("strut", result.struts), ("brace", result.braces)) for member in collection)
    topology = build_member_terminal_evidence(members, tuple(faces), tolerances)
    contact = resolve_waler_contact_faces(tuple(faces), topology.evidence, tolerances)
    return frozenset(waler_reference_identity(item.source_handles, item.waler_subject) for item in contact.resolutions
                     if item.contact_face_state == "formal")
