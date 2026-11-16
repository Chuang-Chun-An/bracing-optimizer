"""Pure helpers for persistent, state-sensitive DXF review confirmations."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from typing import Any, Mapping, Sequence

from .models import DXFImportResult, ReviewItem
from .source_exclusion import canonical_source_identity
from .waler_identity import review_subject_identity, waler_subject_identity


FORMAL_REVIEW_ROLES = frozenset(
    {"waler", "strut", "brace", "column", "beam", "corner_brace"}
)
_ROLE_COLLECTIONS = {
    "waler": "walers",
    "strut": "struts",
    "brace": "braces",
    "column": "columns",
    "beam": "beams",
    "corner_brace": "corner_braces",
}
_BLOCKING_SEVERITIES = frozenset({"error", "critical"})


def review_confirmations_from_state(
    state: Mapping[str, Any] | None,
) -> dict[str, str]:
    """Read the optional v2 field without rejecting legacy review state."""

    if not isinstance(state, Mapping):
        return {}
    raw = state.get("review_confirmations", {})
    if not isinstance(raw, Mapping):
        return {}
    return {
        str(identity).strip(): str(signature).strip().upper()
        for identity, signature in raw.items()
        if str(identity).strip() and str(signature).strip()
    }


def serialize_review_confirmations(
    confirmations: Mapping[str, str] | None,
) -> dict[str, str]:
    """Return deterministic, JSON-safe confirmation state."""

    if not isinstance(confirmations, Mapping):
        return {}
    return {
        identity: signature
        for identity, signature in sorted(
            (
                (str(identity).strip(), str(signature).strip().upper())
                for identity, signature in confirmations.items()
                if str(identity).strip() and str(signature).strip()
            ),
            key=lambda item: item[0],
        )
    }


def review_confirmation_identity(item: ReviewItem) -> str | None:
    """Return the stable source identity for one formal recognized member."""

    if item.status != "recognized" or item.role not in FORMAL_REVIEW_ROLES:
        return None
    if item.role == 'corner_brace' and item.corner_confirmation_subject:
        root = canonical_source_identity('corner_brace', item.source_handles)
        if item.corner_confirmation_subject == root:
            return root if item.source_handles else None
        try:
            value = json.loads(item.corner_confirmation_subject)
            if not isinstance(value, list) or len(value) != 2:
                return None
            if isinstance(value[1], dict):
                from .models import CornerBraceRepairSubjectKey
                subject = CornerBraceRepairSubjectKey(**value[1])
                if value[0] != 'corner_brace' or canonical_source_identity('corner_brace', subject.source_handles) != root:
                    return None
            elif value[0] != root or not isinstance(value[1], str) or not value[1]:
                return None
        except (TypeError, ValueError):
            return None
    identity = (item.corner_confirmation_subject if item.role == 'corner_brace' and item.corner_confirmation_subject
                else review_subject_identity(item))
    return identity if item.source_handles and identity else None


def review_item_can_be_confirmed(item: ReviewItem) -> bool:
    """Warning is reviewable; Error/Critical and non-formal rows are not."""

    return bool(
        review_confirmation_identity(item)
        and str(item.highest_severity).strip().lower()
        not in _BLOCKING_SEVERITIES
    )


def _member_for_item(result: DXFImportResult, item: ReviewItem) -> Any | None:
    collection_name = _ROLE_COLLECTIONS.get(item.role)
    if collection_name is None or not item.member_id:
        return None
    identity = review_confirmation_identity(item)
    from .member_elevations import elevation_identity
    def subject(member):
        if item.role == 'corner_brace' and item.corner_confirmation_subject:
            return elevation_identity('corner_brace', member)
        return (waler_subject_identity(member) if item.role == 'waler'
                else canonical_source_identity(item.role, member.source_handles))
    if item.role == 'corner_brace' and sum(subject(m) == identity for m in getattr(result, collection_name)) != 1:
        return None
    matches = [
        member
        for member in getattr(result, collection_name)
        if member.id == item.member_id
        and subject(member) == identity
    ]
    return matches[0] if len(matches) == 1 else None


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def _canonicalize_repair_reference_payload(value: Any) -> None:
    if isinstance(value, dict):
        value["member_id"] = ""


def _corner_brace_confirmation_member_payload(member: Any) -> dict[str, Any]:
    """Keep CornerBrace engineering truth while removing display-only labels."""

    payload = asdict(member)
    member_id = str(payload.get("id", "") or "")
    stable_identity = canonical_source_identity(
        "corner_brace",
        getattr(member, "source_handles", ()),
    )
    payload["id"] = stable_identity

    for point in payload.get("candidate_points", ()):
        if isinstance(point, dict) and point.get("component_id") == member_id:
            point["component_id"] = stable_identity

    provenance = payload.get("repair_provenance")
    if isinstance(provenance, dict):
        provenance["preferred_display_id"] = ""
        # This audit digest includes selected-template display metadata.  Its
        # engineering inputs remain represented by the surrounding payload.
        provenance["evidence_signature"] = ""
        for name in (
            "automatic_primary_references",
            "manual_secondary_references",
        ):
            for reference in provenance.get(name, ()):
                _canonicalize_repair_reference_payload(reference)
        selected = provenance.get("selected_template_reference")
        if selected is not None:
            _canonicalize_repair_reference_payload(selected)
        if payload.get("associated_strut_id"):
            payload["associated_strut_id"] = provenance.get(
                "target_strut_identity",
                "",
            )
    return payload


def _confirmation_member_payload(role: str, member: Any) -> dict[str, Any]:
    if role == "corner_brace":
        payload = _corner_brace_confirmation_member_payload(member)
        _remove_absent_waler_subjects(payload)
        return payload
    payload = asdict(member)
    if role == "waler" and payload.get("split_subject") is None:
        payload.pop("split_subject", None)
    elif role == "waler":
        payload["id"] = waler_subject_identity(member)
    _remove_absent_waler_subjects(payload)
    return payload


def _remove_absent_waler_subjects(value: Any) -> None:
    if isinstance(value, dict):
        for key, item in tuple(value.items()):
            if key in {"waler_subject", "split_subject", "double_waler"} and item is None:
                value.pop(key)
            else:
                _remove_absent_waler_subjects(item)
    elif isinstance(value, (tuple, list)):
        for item in value:
            _remove_absent_waler_subjects(item)


def _confirmation_problem_payload(
    item: ReviewItem,
    problem: Any,
    stable_identity: str | None,
) -> dict[str, Any]:
    payload = asdict(problem)
    if (item.role != "corner_brace" and item.split_subject is None) or stable_identity is None:
        return payload
    member_id = str(item.member_id or "")
    if payload.get("component") == member_id:
        payload["component"] = stable_identity
    payload["member_ids"] = tuple(
        stable_identity if value == member_id else value
        for value in payload.get("member_ids", ())
    )
    return payload


def review_confirmation_signature(
    result: DXFImportResult,
    item: ReviewItem,
) -> str | None:
    """Hash all engineering/review state that one confirmation vouches for."""

    if not review_item_can_be_confirmed(item):
        return None
    member = _member_for_item(result, item)
    if member is None:
        return None
    assembly_members = (member,)
    if item.role == "beam" and getattr(member, "joist_assembly_key", ""):
        identity = review_confirmation_identity(item)
        assembly_members = tuple(
            sorted(
                (
                    candidate
                    for candidate in result.beams
                    if canonical_source_identity(
                        "beam",
                        candidate.source_handles,
                    )
                    == identity
                    and candidate.joist_assembly_key
                    == member.joist_assembly_key
                ),
                key=lambda candidate: (
                    candidate.joist_axis_slot
                    if candidate.joist_axis_slot is not None
                    else -1,
                    candidate.id,
                ),
            )
        )
    contact_review = None
    if item.role == "waler":
        contact_review = next(
            (
                asdict(review)
                for review in result.waler_contact_reviews
                if review.waler_id == member.id
            ),
            None,
        )
        if contact_review is not None and item.split_subject is not None:
            contact_review["waler_id"] = review_confirmation_identity(item)
    if len(assembly_members) > 1:
        handles = set(item.source_handles)
        problem_data = sorted(
            (
                asdict(message)
                for message in result.messages
                if message.role == "beam"
                and handles.intersection(message.source_handles)
            ),
            key=_canonical_json,
        )
    else:
        stable_identity = review_confirmation_identity(item)
        problem_data = sorted(
            (
                _confirmation_problem_payload(
                    item,
                    problem,
                    stable_identity,
                )
                for problem in item.problems
            ),
            key=_canonical_json,
        )
    payload = {
        "role": item.role,
        "members": [
            _confirmation_member_payload(item.role, candidate)
            for candidate in assembly_members
        ],
        "coordinate_system": asdict(result.coordinate_system),
        "waler_contact_review": contact_review,
        "problems": problem_data,
    }
    from bracing_optimizer.domain.member_elevation import ELEVATION_CONNECTION_RULE_VERSION
    context = result.elevation_context
    related_ids = {candidate.id for candidate in assembly_members}
    for candidate in assembly_members:
        related_ids.update(filter(None, (getattr(candidate, "from_waler", ""),
                                        getattr(candidate, "to_waler", ""),
                                        getattr(candidate, "associated_strut_id", ""))))
        related_ids.update(getattr(candidate, "associated_strut_ids", ()))
    if item.role == "waler":
        related_ids.update(candidate.id for candidate in (*result.struts, *result.braces)
                           if member.id in {candidate.from_waler, candidate.to_waler})
    if item.role == "column":
        related_ids.clear()  # Column relationships have no elevation criterion.
    elevation_facts = []
    from .member_elevations import elevation_identity
    for role, collection in _ROLE_COLLECTIONS.items():
        for candidate in getattr(result, collection):
            if role == "column" or candidate.id not in related_ids:
                continue
            reading = context.reading(role, candidate) if context is not None else None
            elevation_facts.append((role, elevation_identity(role, candidate) or candidate.id,
                                    reading.value_mm if reading is not None and reading.is_set else None,
                                    reading.requires_review if reading is not None else True))
    payload["elevation_rule_facts"] = {"rule_version": ELEVATION_CONNECTION_RULE_VERSION,
                                       "members": sorted(elevation_facts)}
    if item.role == "waler":
        from .layer_roles import waler_groups

        groups = waler_groups(result.layer_classification, item.source_layers, legacy_waler=True)
        if 2 in groups:
            # Omit for legacy first-group payloads to preserve their signatures.
            payload["waler_groups"] = sorted(groups)
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest().upper()


def review_item_is_confirmed(
    result: DXFImportResult,
    item: ReviewItem,
    confirmations: Mapping[str, str] | None,
) -> bool:
    identity = review_confirmation_identity(item)
    if identity is None or not isinstance(confirmations, Mapping):
        return False
    current = review_confirmation_signature(result, item)
    saved = _saved_confirmation_signature(result, item, confirmations)
    return bool(current and saved == current)


def _saved_confirmation_signature(result, item, confirmations) -> str:
    identity = review_confirmation_identity(item)
    saved = confirmations.get(identity, '')
    if not saved and item.role == 'corner_brace':
        root = canonical_source_identity('corner_brace', item.source_handles)
        # A root confirmation never fans out to multiple physical subjects.
        if sum(canonical_source_identity('corner_brace', m.source_handles) == root
               for m in result.corner_braces) == 1:
            saved = confirmations.get(root, '')
    return str(saved or '').strip().upper()


def confirm_review_item(
    result: DXFImportResult,
    item: ReviewItem,
    confirmations: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Return a new map with the current eligible item confirmed."""

    identity = review_confirmation_identity(item)
    signature = review_confirmation_signature(result, item)
    if identity is None or signature is None:
        raise ValueError("此檢核項目目前不能確認。")
    updated = dict(confirmations or {})
    updated[identity] = signature
    return serialize_review_confirmations(updated)


def valid_review_confirmations(
    result: DXFImportResult,
    review_items: Sequence[ReviewItem],
    confirmations: Mapping[str, str] | None,
) -> dict[str, str]:
    """Discard stale, missing, excluded and otherwise ineligible entries."""

    if not isinstance(confirmations, Mapping):
        return {}
    valid: dict[str, str] = {}
    for item in review_items:
        identity = review_confirmation_identity(item)
        if identity is None:
            continue
        if review_item_is_confirmed(result, item, confirmations):
            valid[identity] = _saved_confirmation_signature(result, item, confirmations)
    return serialize_review_confirmations(valid)


def unconfirmed_formal_review_items(
    result: DXFImportResult,
    review_items: Sequence[ReviewItem],
    confirmations: Mapping[str, str] | None,
) -> tuple[ReviewItem, ...]:
    """Return only formal recognized components without a valid confirmation.

    Unknown, unresolved and excluded source rows are deliberately outside the
    import-completion reminder.  Blocking severities remain in this projection
    so callers can report them, but the import gate must reject them before any
    optional confirmation flow is entered.
    """

    return tuple(
        item
        for item in review_items
        if item.status == "recognized"
        and item.role in FORMAL_REVIEW_ROLES
        and not review_item_is_confirmed(result, item, confirmations)
    )


__all__ = [
    "FORMAL_REVIEW_ROLES",
    "confirm_review_item",
    "review_confirmation_identity",
    "review_confirmation_signature",
    "review_confirmations_from_state",
    "review_item_can_be_confirmed",
    "review_item_is_confirmed",
    "serialize_review_confirmations",
    "unconfirmed_formal_review_items",
    "valid_review_confirmations",
]
