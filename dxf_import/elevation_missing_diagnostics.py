"""Explain missing centre elevations without changing any recognition result.

explain-missing-elevation-blocking (design.md A1–A3). This module only adds
one root-cause message and appends a fixed suffix to existing messages that
current facts prove are related to a missing elevation. It never changes a
member, connection, contact face, code, severity, handle or message count.
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Iterable

from .models import ERROR_SEVERITIES, DXFImportResult, GeometryTolerances, ValidationMessage

ROOT_CAUSE_CODE = "ELEVATION_MISSING_ROOT_CAUSE"
SPAN_INCOMPLETE_CODE = "BIM_BLOCK_WALER_SPAN_INCOMPLETE"
CONTACT_UNRESOLVED_CODE = "WALER_CONTACT_FACE_UNRESOLVED"
MISSING_ELEVATION_SUFFIX = "（與缺中心高程有關：請先設定高程後重新辨識。）"
SETTINGS_HINT = "請至設計分區與型式設定"
ROOT_CAUSE_LIST_LIMIT = 10

# Members that carry their own centre elevation; Column is exempt by rule.
_ELEVATION_ROLES = (("waler", "walers"), ("strut", "struts"), ("brace", "braces"),
                    ("corner_brace", "corner_braces"), ("beam", "beams"))
_ROLE_LABELS = {"waler": "圍令", "strut": "支撐", "brace": "斜撐", "corner_brace": "角撐", "beam": "托梁"}
# Messages that already are elevation explanations of their own.
_NEVER_ANNOTATED = frozenset({ROOT_CAUSE_CODE, "ELEVATION_RELATION_REQUIRES_REVIEW"})


def annotate_missing_elevation(message: ValidationMessage) -> ValidationMessage:
    """Append the fixed suffix once; identity fields stay unchanged."""
    if message.message.endswith(MISSING_ELEVATION_SUFFIX):
        return message
    return replace(message, message=message.message + MISSING_ELEVATION_SUFFIX)


def _strip(message: ValidationMessage) -> ValidationMessage:
    if not message.message.endswith(MISSING_ELEVATION_SUFFIX):
        return message
    return replace(message, message=message.message[:-len(MISSING_ELEVATION_SUFFIX)])


def _owned(message: ValidationMessage, role: str, member: Any) -> bool:
    handles = tuple(getattr(member, "source_handles", ()) or ())
    if getattr(member, "id", None) and member.id in message.member_ids:
        return True
    return message.role == role and bool(handles) and set(handles) <= set(message.source_handles)


def is_elevation_blocked_span(message: ValidationMessage) -> bool:
    """A1: annotated during routing because only the elevation filter failed."""
    return message.code == SPAN_INCOMPLETE_CODE and message.message.endswith(MISSING_ELEVATION_SUFFIX)


def elevation_blocked_source_struts(result: DXFImportResult) -> tuple[Any, ...]:
    """Block struts whose span failed only because of elevation (A1).

    The catalogue member is used when the source catalogue holds one; a block
    whose whole extent needs Walers has none, so a geometry-free source
    stand-in carries the message's handles instead (no axis, no A2 evidence).
    """
    spans = tuple(message for message in result.messages if is_elevation_blocked_span(message))
    if not spans:
        return ()
    active = {tuple(sorted(member.source_handles)) for member in result.struts}
    catalogue = tuple(member for role, member in result.source_member_catalogue if role == "strut")
    found: dict[tuple[str, ...], Any] = {}
    for message in spans:
        key = tuple(sorted(message.source_handles))
        if not key or key in active or key in found:
            continue
        found[key] = next((member for member in catalogue if _owned(message, "strut", member)),
                          SimpleNamespace(id="", source_handles=tuple(message.source_handles)))
    return tuple(found.values())


def elevation_blocked_strut_label(member: Any) -> str:
    return _label("strut", member, False)


def missing_blocked_struts(result: DXFImportResult) -> tuple[tuple[Any, str], ...]:
    """A1 struts lacking their own elevation after initialization, with reasons.

    Initialization values are temporary and are handed only to design
    entries; a vanished block Strut is no entry, so it is judged by what stays
    after initialization.
    """
    if result.elevation_context is None:
        return ()
    blocked = elevation_blocked_source_struts(result)
    if not blocked:
        return ()
    persisted = replace(result.elevation_context, initial_source_values=())
    output = []
    for member in blocked:
        reading = persisted.reading("strut", member)
        if not reading.is_set:
            output.append((member, reading.reason))
    return tuple(output)


def _unset(result: DXFImportResult, role: str, member: Any) -> Any | None:
    """The reading when the member lacks a valid elevation, else None."""
    reading = result.elevation_context.reading(role, member)
    return None if reading.is_set else reading


def _missing_subjects(result: DXFImportResult) -> list[tuple[str, Any, str]]:
    missing = []
    for role, collection in _ELEVATION_ROLES:
        for member in getattr(result, collection):
            reading = _unset(result, role, member)
            if reading is not None:
                missing.append((role, member, reading.reason))
    missing.extend(("strut", member, reason) for member, reason in missing_blocked_struts(result))
    return missing


def _label(role: str, member: Any, formal: bool) -> str:
    if formal:
        return member.id
    return f"{_ROLE_LABELS.get(role, role)}來源 {', '.join(member.source_handles)}"


def _root_cause(result: DXFImportResult, missing: list[tuple[str, Any, str]], *,
                blocked: bool = True) -> ValidationMessage:
    formal_ids = {id(member) for _, collection in _ELEVATION_ROLES for member in getattr(result, collection)}
    parts = []
    for role, member, reason in missing[:ROOT_CAUSE_LIST_LIMIT]:
        reason = (reason or "未設定中心高程").rstrip("。；;")
        parts.append(f"{_label(role, member, id(member) in formal_ids)}（{reason}；{SETTINGS_HINT}）")
    more = f"等 {len(missing)} 個" if len(missing) > ROOT_CAUSE_LIST_LIMIT else ""
    text = (f"有 {len(missing)} 個構件尚未設定有效中心高程：{'、'.join(parts)}{more}。"
            "缺高程時不建立連接，並可能使圖塊支撐無法決定範圍、圍令無法判側、角撐無法辨識；"
            "請先設定高程後重新辨識。")
    # No handles or member ids: a root cause bound to members would become
    # each member's own Review problem and change design-zone eligibility.
    # Never changes whether import is allowed: critical (sorted first) only
    # when other messages already block import; otherwise a warning, like the
    # existing non-blocking missing-elevation reminder.
    return ValidationMessage("critical" if blocked else "warning", ROOT_CAUSE_CODE, text)


def _side_provable_walers(result: DXFImportResult, tolerances: GeometryTolerances,
                          blocked_struts: Iterable[Any]) -> frozenset[tuple[str, ...]]:
    """A2: walers given a unique side once A1-dropped struts count as side evidence.

    Diagnostic only: the existing planar rules run on original source faces;
    nothing here is published as a face, connection or From/To.
    """
    blocked = tuple(blocked_struts)
    from .waler_contact_face import (MemberGeometryFacts, WalerEnvelopeFacts,
                                     build_member_terminal_evidence, resolve_waler_contact_faces)
    from .waler_identity import waler_subject_identity
    faces = []
    for member in result.walers:
        boundaries = tuple((line.world_start, line.world_end) for line in member.line_candidates
                           if line.source == "recognized_boundary")
        if member.source_width_state != "unique" or len(boundaries) != 2:
            continue
        faces.append(WalerEnvelopeFacts(waler_subject_identity(member), member.source_handles,
                                        (member.start, member.end), boundaries, member.source_width, boundaries,
                                        split_subject=member.split_subject, double_waler=member.double_waler))
    blocked = tuple(member for member in blocked if getattr(member, "start", None) is not None)
    if not blocked:
        return frozenset()
    members = tuple(MemberGeometryFacts(role, member.source_handles, (member.start, member.end))
                    for role, collection in (("strut", (*result.struts, *blocked)), ("brace", result.braces))
                    for member in collection)
    topology = build_member_terminal_evidence(members, tuple(faces), tolerances)
    contact = resolve_waler_contact_faces(tuple(faces), topology.evidence, tolerances)
    return frozenset(tuple(item.source_handles) for item in contact.resolutions
                     if item.contact_face_state == "formal")


def explain_missing_elevations(result: DXFImportResult, tolerances: GeometryTolerances) -> DXFImportResult:
    """Rebuild the root-cause message and A2/A3 suffixes; idempotent."""
    # A1 suffixes come from routing and are kept; every other suffix and the
    # previous root cause are rebuilt from current facts.
    messages = [message if is_elevation_blocked_span(message) else _strip(message)
                for message in result.messages if message.code != ROOT_CAUSE_CODE]
    if result.elevation_context is None:
        return replace(result, messages=tuple(messages))
    missing = _missing_subjects(result)
    unset_members = [(role, member) for role, member, _ in missing]
    blocked_struts = elevation_blocked_source_struts(result)
    side_provable = None

    def related(message: ValidationMessage) -> bool:
        nonlocal side_provable
        if message.severity not in ERROR_SEVERITIES or message.code in _NEVER_ANNOTATED:
            return False
        if message.role == "column":
            return False
        # A3: the message's own member lacks a valid elevation.
        if any(_owned(message, role, member) for role, member in unset_members):
            return True
        if message.code == CONTACT_UNRESOLVED_CODE and message.role == "waler" and blocked_struts:
            if side_provable is None:
                side_provable = _side_provable_walers(result, tolerances, blocked_struts)
            return any(set(handles) <= set(message.source_handles) for handles in side_provable)
        return False

    messages = [annotate_missing_elevation(message) if not is_elevation_blocked_span(message) and related(message)
                else message for message in messages]
    if missing:
        # Import eligibility without the root cause also counts non-message
        # blockers (pending manual overrides, Waler pair relationships).
        blocked = not replace(result, messages=tuple(messages)).can_import
        messages.insert(0, _root_cause(result, missing, blocked=blocked))
    return replace(result, messages=tuple(messages))
