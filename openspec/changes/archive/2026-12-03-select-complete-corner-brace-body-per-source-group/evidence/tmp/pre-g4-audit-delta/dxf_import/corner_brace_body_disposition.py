"""Frozen current-operation Body dispositions, separate from admission truth.

These records describe the result of source-unit selection and its late gates.
They are never a saved target, a root authority, or a replacement admission.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any

from .models import ValidationMessage

if TYPE_CHECKING:
    from .corner_brace_recognition import _CornerBraceBodyAdmissionEvidence
    from .models import DXFImportResult


@dataclass(frozen=True)
class _CornerBraceBodyDisposition:
    """A per-admission disposition; all source/unit references are inert keys."""

    root_key: str
    body_signature: str
    admission: _CornerBraceBodyAdmissionEvidence
    unit_keys: tuple[str, ...] = ()
    proposed_signature: str | None = None
    status: str = "pending"
    blocking: bool = True
    reasons: tuple[str, ...] = ()
    scores: tuple[float, float] | None = None
    original_diagnostic: ValidationMessage | None = None
    selection_proof_kinds: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "unit_keys", tuple(self.unit_keys))
        object.__setattr__(self, "reasons", tuple(self.reasons))
        object.__setattr__(self, "selection_proof_kinds", tuple(self.selection_proof_kinds))
        if self.scores is not None:
            object.__setattr__(self, "scores", tuple(self.scores))


def _successful_stopped_alternative(
    disposition: _CornerBraceBodyDisposition,
    admission: _CornerBraceBodyAdmissionEvidence,
) -> bool:
    """Only a finalized, uniquely assigned successful loser retires its stop."""

    return (
        disposition.admission == admission
        and disposition.root_key == admission.group_key
        and disposition.body_signature == admission.body_signature
        and disposition.status == "successful_unit_loser"
        and not disposition.blocking
        and len(disposition.unit_keys) == 1
        and bool(disposition.unit_keys[0])
        and bool(disposition.proposed_signature)
        and bool(disposition.selection_proof_kinds)
        and all(disposition.selection_proof_kinds)
        and isinstance(disposition.original_diagnostic, ValidationMessage)
    )


def corner_brace_blocking_admissions(
    result: DXFImportResult,
) -> tuple[_CornerBraceBodyAdmissionEvidence, ...]:
    """Return stopped facts still blocking, in their original evidence order.

    Complete immutable admission equality identifies each fact. A signature,
    handle set, root success flag or missing disposition cannot retire a stop.
    Contradictory dispositions for the same fact fail conservatively.
    """

    dispositions = getattr(result, "_corner_brace_body_dispositions", ())
    by_admission: dict[object, list[object]] = {}
    for item in dispositions:
        fact = getattr(item, "admission", None)
        if fact is not None:
            by_admission.setdefault(fact, []).append(item)
    blocking = []
    for admission in result._corner_brace_admission_evidence:
        if admission.admitted:
            continue
        matching = by_admission.get(admission, ())
        if (
            matching
            and all(isinstance(item, _CornerBraceBodyDisposition) for item in matching)
            and all(item == matching[0] for item in matching)
            and _successful_stopped_alternative(matching[0], admission)
        ):
            continue
        blocking.append(admission)
    return tuple(blocking)


def project_corner_brace_body_dispositions(
    result: DXFImportResult,
) -> tuple[dict[str, Any], ...]:
    """Explicit investigation export, deliberately outside result serializers.

    Original messages retain their full payload, owner and handles. This
    detached projection carries no operation token, live owner or unit object.
    """

    return tuple(
        {
            "root_key": item.root_key,
            "body_signature": item.body_signature,
            "admission": asdict(item.admission),
            "unit_keys": list(item.unit_keys),
            "proposed_signature": item.proposed_signature,
            "status": item.status,
            "blocking": item.blocking,
            "reasons": list(item.reasons),
            "scores": list(item.scores) if item.scores is not None else None,
            "original_diagnostic": (
                asdict(item.original_diagnostic)
                if item.original_diagnostic is not None else None
            ),
            "selection_proof_kinds": list(item.selection_proof_kinds),
        }
        for item in result._corner_brace_body_dispositions
        if isinstance(item, _CornerBraceBodyDisposition)
    )
