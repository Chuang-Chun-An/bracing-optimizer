"""Frozen current-operation Body dispositions, separate from admission truth.

These records describe the result of source-unit selection and its late gates.
They are never a saved target, a root authority, or a replacement admission.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any, Iterable

from .models import ValidationMessage

if TYPE_CHECKING:
    from .corner_brace_body_selection import _CornerBraceBodyUnitPlan
    from .corner_brace_recognition import _CanonicalGeometry
    from .corner_brace_recognition import _CornerBraceBodyAdmissionEvidence
    from .models import DXFImportResult


@dataclass(frozen=True)
class _CornerBraceRawSourceReference:
    """An original raw position and its readable identity, without geometry."""

    raw_index: int
    raw_id: str
    source_handle: str
    leaf_handle: str
    instance_path: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "instance_path", tuple(self.instance_path))


@dataclass(frozen=True)
class _CornerBraceSourceUnitSummary:
    """Inert copy of a proved unit's source extent; never a live unit."""

    unit_key: str
    source_ids: tuple[str, ...]
    raw_indices: tuple[int, ...]
    principal_support_ids: tuple[str, ...]
    proof_kind: str

    def __post_init__(self) -> None:
        for name in ("source_ids", "raw_indices", "principal_support_ids"):
            object.__setattr__(self, name, tuple(getattr(self, name)))


@dataclass(frozen=True)
class _CornerBraceRootSourceAudit:
    """One shared root-local provenance snapshot, outside every serializer."""

    root_key: str
    source_raw_indices: tuple[tuple[str, tuple[int, ...]], ...]
    raw_source_refs: tuple[_CornerBraceRawSourceReference, ...]
    units: tuple[_CornerBraceSourceUnitSummary, ...]
    unassigned_source_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "source_raw_indices", tuple(
            (source_id, tuple(indices)) for source_id, indices in self.source_raw_indices))
        for name in ("raw_source_refs", "units", "unassigned_source_ids"):
            object.__setattr__(self, name, tuple(getattr(self, name)))


def _corner_brace_root_source_audit(
    geometry: _CanonicalGeometry, bundle: Any, plan: _CornerBraceBodyUnitPlan,
) -> _CornerBraceRootSourceAudit:
    """Copy existing source indices once; no geometry, grouping or authority."""
    from .corner_brace_body_selection import _source_raw_indices

    return _CornerBraceRootSourceAudit(
        root_key=geometry.root_key,
        source_raw_indices=tuple(
            (source.id, tuple(sorted(_source_raw_indices(support, bundle, index))))
            for index, (source, support) in enumerate(zip(geometry.sources, bundle.supports))),
        raw_source_refs=tuple(
            _CornerBraceRawSourceReference(
                index, raw.id, raw.source_handle,
                raw.leaf.leaf_handle if raw.leaf is not None else "",
                raw.leaf.instance_path if raw.leaf is not None else (),
            ) for index, raw in enumerate(bundle.raw)),
        units=tuple(_CornerBraceSourceUnitSummary(
            unit.key, unit.source_ids, unit.raw_indices,
            unit.principal_support_ids, unit.proof_kind,
        ) for unit in plan.units),
        unassigned_source_ids=plan.unassigned_source_ids,
    )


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
    selected_source_ids: tuple[tuple[str, ...], ...] = field(default=(), compare=False, hash=False)
    source_audit: _CornerBraceRootSourceAudit | None = field(default=None, compare=False, hash=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "unit_keys", tuple(self.unit_keys))
        object.__setattr__(self, "reasons", tuple(self.reasons))
        object.__setattr__(self, "selection_proof_kinds", tuple(self.selection_proof_kinds))
        object.__setattr__(self, "selected_source_ids", tuple(
            tuple(side) for side in self.selected_source_ids))
        if self.scores is not None:
            object.__setattr__(self, "scores", tuple(self.scores))


# The only stop reason a connector line inside a recognized CornerBrace
# block may carry: it simply touches no Waler/Strut pair (user 2026-12-17).
CONNECTOR_LINE_STOP_REASONS = ("zero_finite_relationships",)
BLOCK_NON_CORNER_LINES_STATUS = "block_non_corner_lines"


def is_connector_line_stop(admission: Any) -> bool:
    """A stopped Body whose only rejection is the absence of any relationship."""

    return (not admission.admitted
            and tuple(admission.rejection_reasons) == CONNECTOR_LINE_STOP_REASONS)


def single_insert_source_handle(
    refs: Iterable[tuple[str, tuple[str, ...]]],
) -> str | None:
    """Return the one top-level INSERT handle owning every raw source, if any.

    ``refs`` are ``(source_handle, instance_path)`` pairs. Loose lines (an
    instance path of length <= 1) and roots spanning several top-level
    entities return None.
    """

    handles = set()
    for source_handle, instance_path in refs:
        path = tuple(instance_path)
        if len(path) <= 1 or path[0] != source_handle:
            return None
        handles.add(source_handle)
    return next(iter(handles)) if len(handles) == 1 else None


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


def _block_non_corner_lines_alternative(
    disposition: _CornerBraceBodyDisposition,
    admission: _CornerBraceBodyAdmissionEvidence,
) -> bool:
    """A connector line inside a fully successful single-INSERT root (D4)."""

    return (
        disposition.admission == admission
        and disposition.root_key == admission.group_key
        and disposition.body_signature == admission.body_signature
        and disposition.status == BLOCK_NON_CORNER_LINES_STATUS
        and not disposition.blocking
        and is_connector_line_stop(admission)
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
            and (_successful_stopped_alternative(matching[0], admission)
                 or _block_non_corner_lines_alternative(matching[0], admission))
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
            "selected_source_ids": [list(side) for side in item.selected_source_ids],
            "source_audit": asdict(item.source_audit) if item.source_audit is not None else None,
        }
        for item in result._corner_brace_body_dispositions
        if isinstance(item, _CornerBraceBodyDisposition)
    )
