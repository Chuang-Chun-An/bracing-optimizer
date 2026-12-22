"""Explain missing centre elevations without changing any recognition result.

explain-missing-elevation-blocking (A3), narrowed by
recover-elevation-blocked-block-struts: block Struts no longer vanish because
of elevation, so only the member's own missing elevation is explained. This
module only adds one root-cause message and appends a fixed suffix to existing
messages whose own member lacks a valid elevation. It never changes a
member, connection, contact face, code, severity, handle or message count.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .models import ERROR_SEVERITIES, DXFImportResult, GeometryTolerances, ValidationMessage

ROOT_CAUSE_CODE = "ELEVATION_MISSING_ROOT_CAUSE"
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
            "缺高程時不建立連接，並可能使角撐無法辨識；"
            "請先設定高程後重新辨識。")
    # No handles or member ids: a root cause bound to members would become
    # each member's own Review problem and change design-zone eligibility.
    # Never changes whether import is allowed: critical (sorted first) only
    # when other messages already block import; otherwise a warning, like the
    # existing non-blocking missing-elevation reminder.
    return ValidationMessage("critical" if blocked else "warning", ROOT_CAUSE_CODE, text)


def explain_missing_elevations(result: DXFImportResult, tolerances: GeometryTolerances) -> DXFImportResult:
    """Rebuild the root-cause message and own-member suffixes; idempotent.

    ``tolerances`` is kept for the call contract; no geometry is evaluated.
    """
    # Every previous suffix and root cause is rebuilt from current facts, so
    # text left by older versions (former span/side annotations) is cleared.
    messages = [_strip(message) for message in result.messages if message.code != ROOT_CAUSE_CODE]
    if result.elevation_context is None:
        return replace(result, messages=tuple(messages))
    missing = _missing_subjects(result)
    unset_members = [(role, member) for role, member, _ in missing]

    def related(message: ValidationMessage) -> bool:
        if message.severity not in ERROR_SEVERITIES or message.code in _NEVER_ANNOTATED:
            return False
        if message.role == "column":
            return False
        return any(_owned(message, role, member) for role, member in unset_members)

    messages = [annotate_missing_elevation(message) if related(message) else message for message in messages]
    if missing:
        # Import eligibility without the root cause also counts non-message
        # blockers (pending manual overrides, Waler pair relationships).
        blocked = not replace(result, messages=tuple(messages)).can_import
        messages.insert(0, _root_cause(result, missing, blocked=blocked))
    return replace(result, messages=tuple(messages))
