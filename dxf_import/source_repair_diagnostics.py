"""Structured producer ownership for source engineering-line replacement."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Sequence

from .models import DXFImportResult, ValidationMessage
from .source_exclusion import normalize_source_handles


@dataclass(frozen=True)
class DiagnosticProducerRule:
    code: str
    role: str
    category: str
    producer: str
    consumer: str


_GEOMETRY_CODES = {
    "waler": (
        "WALER_RECOGNITION_FAILED",
        "WALER_ENGINEERING_LINE_FAILED",
        "WALER_LOOSE_TOPOLOGY_GATE_FAILED",
        "WALER_LOOSE_SOURCE_AUTHORITY_UNRESOLVED",
        "WALER_LOOSE_SYMMETRY",
        "WALER_LOOSE_WIDEST",
        "WALER_LOOSE_SYMMETRY_PAIRING_AMBIGUOUS",
        "WALER_LOOSE_SYMMETRY_AMBIGUOUS",
        "WALER_LOOSE_WIDEST_AMBIGUOUS",
        "WALER_LOOSE_DETAIL_OWNERSHIP_AMBIGUOUS",
        "WALER_LOOSE_UNPAIRED_SOURCE",
        "AMBIGUOUS_INNER_LINE",
    ),
    "strut": (
        "STRUT_RECOGNITION_FAILED",
        "STRUT_CENTERLINE_FAILED",
        "AMBIGUOUS_CENTERLINE",
        "BIM_BLOCK_CONFLICTING_WHOLE_AXES",
        "BIM_BLOCK_WHOLE_EXTENT_UNRELIABLE",
    ),
    "brace": (
        "BRACE_RECOGNITION_FAILED",
        "BRACE_CENTERLINE_FAILED",
        "AMBIGUOUS_CENTERLINE",
        "BIM_BLOCK_CONFLICTING_WHOLE_AXES",
        "BIM_BLOCK_WHOLE_EXTENT_UNRELIABLE",
        "BRACE_BODY_WIDTH_TOO_SMALL",
    ),
}


SOURCE_REPAIR_DIAGNOSTIC_LEDGER = tuple(
    DiagnosticProducerRule(
        code,
        role,
        "source_geometry",
        "automatic_source_geometry_recognition",
        "manual_source_engineering_line",
    )
    for role, codes in _GEOMETRY_CODES.items()
    for code in codes
)


def replaced_geometry_diagnostic(
    message: ValidationMessage,
    role: str,
    source_handles: Sequence[str],
) -> DiagnosticProducerRule | None:
    """Return the exact producer rule; never infer from text or a code prefix."""

    normalized_role = str(role).strip().lower()
    handles = normalize_source_handles(source_handles)
    if (
        message.role != normalized_role
        or normalize_source_handles(message.source_handles) != handles
    ):
        return None
    return next(
        (
            rule
            for rule in SOURCE_REPAIR_DIAGNOSTIC_LEDGER
            if rule.role == normalized_role and rule.code == message.code
        ),
        None,
    )


def replace_source_geometry_diagnostics(
    result: DXFImportResult,
    role: str,
    source_handles: Sequence[str],
) -> DXFImportResult:
    """Remove only diagnostics whose structured producer is replaced by CAD."""

    return replace(
        result,
        messages=tuple(
            message
            for message in result.messages
            if replaced_geometry_diagnostic(message, role, source_handles) is None
        ),
    )


__all__ = [
    "DiagnosticProducerRule",
    "SOURCE_REPAIR_DIAGNOSTIC_LEDGER",
    "replace_source_geometry_diagnostics",
    "replaced_geometry_diagnostic",
]
