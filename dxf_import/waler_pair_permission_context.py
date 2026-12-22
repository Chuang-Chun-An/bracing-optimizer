"""Operation-local source proof scopes. Never serialized or attached to Workflow."""
from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
import hashlib
import math
from collections.abc import Mapping
from typing import Any

from .waler_pair_models import WalerPairDefinition, WalerPairSettings, WalerSourceReference
from .models import NOT_OPERATION_EVIDENCE, DXFImportResult, GeometryTolerances, Waler
from .double_waler_models import DoubleWalerMember
from .waler_identity import WalerSubjectKey
from .geometry import Point
from .waler_contact_face import WalerEnvelopeFacts, MemberTerminalEvidence
from .waler_pair_relationships import WalerPairRelationshipAssessment


def _frozen(value: Any) -> Any:
    if is_dataclass(value):
        return type(value).__qualname__, tuple((f.name, _frozen(getattr(value, f.name))) for f in fields(value)
                                               if not f.metadata.get(NOT_OPERATION_EVIDENCE))
    if isinstance(value, Enum):
        return type(value).__qualname__, value.value
    if isinstance(value, Mapping):
        return tuple(sorted(((_frozen(k), _frozen(v)) for k, v in value.items()), key=repr))
    if isinstance(value, (tuple, list)):
        return tuple(_frozen(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return tuple(sorted((_frozen(item) for item in value), key=repr))
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Nonfinite operation evidence")
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise ValueError(f"Unsupported operation evidence: {type(value).__name__}")


def _tuple_text(parts: list[str]) -> str:
    """``repr`` of a tuple whose items have the given reprs."""
    return '(' + ', '.join(parts) + (',)' if len(parts) == 1 else ')')


# Per dataclass type: (qualname, evidence field names). Names only, never values.
_EVIDENCE_FIELDS: dict[type, tuple[str, tuple[str, ...]] | None] = {}


def _evidence_fields(kind: type) -> tuple[str, tuple[str, ...]] | None:
    try:
        return _EVIDENCE_FIELDS[kind]
    except KeyError:
        pass
    names = None
    if is_dataclass(kind):
        names = kind.__qualname__, tuple(f.name for f in fields(kind)
                                         if not f.metadata.get(NOT_OPERATION_EVIDENCE))
    _EVIDENCE_FIELDS[kind] = names
    return names


def _evidence_text(value: Any) -> str:
    """Return exactly ``repr(_frozen(value))`` in one pass.

    Each subtree is rendered once, and Mapping/set items sort by their own
    rendered text, which is the ``repr`` ``_frozen`` sorts by.  The full
    content is still read on every call; nothing is cached but field names.
    """
    kind = type(value)
    if kind is str or kind is int or kind is bool or value is None:
        return repr(value)
    if kind is float:
        if not math.isfinite(value):
            raise ValueError("Nonfinite operation evidence")
        return repr(value)
    if kind is tuple or kind is list:
        return _tuple_text([_evidence_text(item) for item in value])
    names = _evidence_fields(kind)
    if names is not None:
        qualname, field_names = names
        return _tuple_text([repr(qualname), _tuple_text([
            _tuple_text([repr(name), _evidence_text(getattr(value, name))]) for name in field_names])])
    # Everything else follows ``_frozen``'s order exactly.
    if is_dataclass(value):
        return _tuple_text([repr(type(value).__qualname__), _tuple_text([
            _tuple_text([repr(f.name), _evidence_text(getattr(value, f.name))]) for f in fields(value)
            if not f.metadata.get(NOT_OPERATION_EVIDENCE)])])
    if isinstance(value, Enum):
        # ``_frozen`` keeps an Enum's raw value (not normalized), so repr it as is.
        return _tuple_text([repr(type(value).__qualname__), repr(value.value)])
    if isinstance(value, Mapping):
        return _tuple_text(sorted(_tuple_text([_evidence_text(k), _evidence_text(v)])
                                  for k, v in value.items()))
    if isinstance(value, (tuple, list)):
        return _tuple_text([_evidence_text(item) for item in value])
    if isinstance(value, (set, frozenset)):
        return _tuple_text(sorted(_evidence_text(item) for item in value))
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Nonfinite operation evidence")
    if isinstance(value, (str, int, float, bool)):
        return repr(value)
    raise ValueError(f"Unsupported operation evidence: {type(value).__name__}")


def evidence_signature(value: object) -> str:
    # Same digest as hashing ``repr(_frozen(value))``; ``_frozen`` stays the
    # reference definition the equivalence tests compare against.
    return hashlib.sha256(_evidence_text(value).encode('utf-8')).hexdigest()


@dataclass(frozen=True)
class WalerPairReviewContext:
    revision: int
    fingerprint: str
    source_baseline: str
    operation_token: str

    def __post_init__(self) -> None:
        if (type(self.revision) is not int or self.revision < 0
                or not all(isinstance(value, str) and value for value in
                           (self.fingerprint, self.source_baseline, self.operation_token))):
            raise ValueError("Incomplete Waler operation context")
        value = self.fingerprint.strip().upper()
        if len(value) != 64 or any(c not in '0123456789ABCDEF' for c in value):
            raise ValueError("Source-backed operation requires a verified fingerprint")
        object.__setattr__(self, 'fingerprint', value)


@dataclass(frozen=True)
class WalerPairOperation:
    context: WalerPairReviewContext
    result_signature: str
    intentions_signature: str
    policy_signature: str
    review_inputs_signature: str

    @classmethod
    def capture(cls, result: DXFImportResult, settings: WalerPairSettings, tolerances: GeometryTolerances,
                context: WalerPairReviewContext, *, review_inputs: object = None) -> WalerPairOperation:
        if str(result.source_fingerprint).strip().upper() != context.fingerprint:
            raise ValueError("Waler operation fingerprint does not match current source")
        return cls(context, evidence_signature(result), evidence_signature(settings),
                   evidence_signature((result.double_waler_geometry_policy,
                                       result.double_waler_geometry_tolerances, tolerances)),
                   evidence_signature(review_inputs))

    def require_current(self, result: DXFImportResult, settings: WalerPairSettings, tolerances: GeometryTolerances,
                        context: WalerPairReviewContext, *, review_inputs: object = None) -> None:
        if self != self.capture(result, settings, tolerances, context, review_inputs=review_inputs):
            raise ValueError("Stale Waler operation: source, result, revision, token or intentions changed")


@dataclass(frozen=True)
class WalerPairPermissionScope:
    operation: WalerPairOperation
    result_signature: str
    tolerance_signature: str
    configured_pairs: frozenset[WalerPairDefinition]
    evidence_members: tuple[DoubleWalerMember, ...]
    available_pair_identities: frozenset[tuple[str, str]]
    relationships: tuple[WalerPairRelationshipAssessment, ...] = ()

    def excludes_pending(self, subject: str) -> bool:
        return any(assessment.permission_effect == 'preserve'
                   and assessment.proves_no_relationships(subject) for assessment in self.relationships)

    def require_current(self, result: DXFImportResult, tolerances: GeometryTolerances) -> None:
        if (self.result_signature != evidence_signature(result)
                or self.tolerance_signature != evidence_signature(tolerances)
                or str(result.source_fingerprint).strip().upper() != self.operation.context.fingerprint):
            raise ValueError("Stale Waler permission scope")

    def allows(self, members: tuple[Waler, ...] | list[Waler] | tuple[WalerEnvelopeFacts, ...] | list[WalerEnvelopeFacts]) -> bool:
        if len(members) != 2:
            return False
        metadata = tuple(member.double_waler for member in members)
        if (any(item is None or item not in self.evidence_members for item in metadata)
                or len({item.assembly_key for item in metadata}) != 1
                or {item.slot for item in metadata} != {0, 1}
                or len({(item.parent_handles, item.usage) for item in metadata}) != 1
                or any(member.split_subject != item.subject for member, item in zip(members, metadata))):
            return False
        try:
            pair = WalerPairDefinition(*(WalerSourceReference(tuple(member.source_handles), item.usage, member.split_subject)
                                         for member, item in zip(members, metadata)))
        except ValueError:
            return False
        return pair in self.configured_pairs and pair.identity in self.available_pair_identities


@dataclass(frozen=True)
class WalerPairPermissionProof:
    pair: WalerPairDefinition
    origin: str
    assembly_key: str
    parent_handles: tuple[str, ...]
    usage: str
    child_subjects: tuple[WalerSubjectKey, WalerSubjectKey]
    evidence_type: str
    own_subject: WalerSubjectKey
    source_axes: tuple[tuple[Point, Point], tuple[Point, Point]]
    outer_faces: tuple[tuple[tuple[Point, Point], tuple[Point, Point]], ...]
    selected_line: tuple[Point, Point]
    terminal_evidence: tuple[MemberTerminalEvidence, ...]
    side_sign: int
    zero_pending: bool
    facts_signature: str
    operation: WalerPairOperation
    own_subject_zero_pending: bool = False
    partner_completion_blocked: bool = False

