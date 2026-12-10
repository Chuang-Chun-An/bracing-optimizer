"""Immutable source-bound Waler setting intentions, not recognition evidence."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import json
from typing import Any, Mapping

from .waler_identity import WalerSubjectKey, waler_reference_identity


def waler_source_reference(member: object, classification: Mapping[str, str]) -> WalerSourceReference:
    from .models import Waler
    if not isinstance(member, Waler):
        raise ValueError("Only existing Waler members have Waler references")
    usage = classification.get(member.source_layer, 'waler' if not classification else '')
    if member.double_waler is not None and usage != member.double_waler.usage:
        raise ValueError("Source usage and proven child evidence disagree")
    return WalerSourceReference(tuple(member.source_handles), usage, member.split_subject)


@dataclass(frozen=True)
class WalerSourceReference:
    source_handles: tuple[str, ...]
    usage: str
    subject: WalerSubjectKey | None = None

    def __post_init__(self) -> None:
        if (not isinstance(self.source_handles, tuple) or not self.source_handles
                or any(not isinstance(h, str) or not h.strip() or '|' in h for h in self.source_handles)):
            raise ValueError("Waler reference requires complete real source handles")
        handles = tuple(sorted({h.strip().upper() for h in self.source_handles}))
        object.__setattr__(self, 'source_handles', handles)
        if self.usage not in {'waler', 'waler_secondary'}:
            raise ValueError("Waler reference requires its original source usage")
        waler_reference_identity(handles, self.subject)

    @property
    def identity(self) -> str:
        return json.dumps([self.usage, waler_reference_identity(self.source_handles, self.subject)],
                          separators=(',', ':'))

    def to_dict(self) -> dict[str, Any]:
        return {'source_handles': list(self.source_handles), 'usage': self.usage,
                'subject': ({'root_source_key': self.subject.root_source_key, 'node_id': self.subject.node_id}
                            if self.subject is not None else None)}

    @classmethod
    def from_dict(cls, raw: object) -> WalerSourceReference:
        if not isinstance(raw, Mapping) or set(raw) != {'source_handles', 'usage', 'subject'}:
            raise ValueError("Invalid Waler source reference fields")
        handles, subject = raw['source_handles'], raw['subject']
        if not isinstance(handles, list):
            raise ValueError("Source handles must be an array")
        if subject is not None:
            if not isinstance(subject, Mapping) or set(subject) != {'root_source_key', 'node_id'}:
                raise ValueError("Invalid Waler subject fields")
            subject = WalerSubjectKey(**subject)
        return cls(tuple(handles), raw['usage'], subject)


@dataclass(frozen=True)
class WalerPairDefinition:
    first: WalerSourceReference
    second: WalerSourceReference

    def __post_init__(self) -> None:
        if not all(isinstance(ref, WalerSourceReference) for ref in (self.first, self.second)):
            raise ValueError("A pair requires two typed Waler references")
        # Usage cannot disguise the same physical subject as two members.
        if waler_reference_identity(self.first.source_handles, self.first.subject) == waler_reference_identity(
                self.second.source_handles, self.second.subject):
            raise ValueError("A Waler cannot pair with itself")
        first, second = sorted((self.first, self.second), key=lambda ref: ref.identity)
        object.__setattr__(self, 'first', first)
        object.__setattr__(self, 'second', second)

    @property
    def references(self) -> tuple[WalerSourceReference, WalerSourceReference]:
        return self.first, self.second

    @property
    def identity(self) -> tuple[str, str]:
        return self.first.identity, self.second.identity

    def to_dict(self) -> dict[str, Any]:
        return {'first': self.first.to_dict(), 'second': self.second.to_dict()}

    @classmethod
    def from_dict(cls, raw: object) -> WalerPairDefinition:
        if not isinstance(raw, Mapping) or set(raw) != {'first', 'second'}:
            raise ValueError("Invalid Waler pair fields")
        return cls(WalerSourceReference.from_dict(raw['first']), WalerSourceReference.from_dict(raw['second']))


class WalerPairState(StrEnum):
    ACTIVE = 'active'
    INVALID = 'invalid_but_bound'
    UNRESOLVED = 'unresolved_reference'
    REQUIRES_REVIEW = 'changed_content_requires_review'
    EXCLUDED = 'excluded_auto'
    DRAFT_ADDED = 'draft_added'
    DRAFT_REMOVED = 'draft_removed'
    QUARANTINED = 'quarantined_conflict'


@dataclass(frozen=True)
class WalerPairIssue:
    code: str
    layer: str  # A: source, B: combination safety, C: current engineering qualification
    message: str

    def __post_init__(self) -> None:
        if self.layer not in {'A', 'B', 'C'} or not self.code:
            raise ValueError("Invalid Waler pair issue classification")


@dataclass(frozen=True)
class WalerPairQuarantine:
    codes: tuple[str, ...] = ()
    locations: tuple[str, ...] = ()

    @property
    def locked(self) -> bool:
        return bool(self.codes)


@dataclass(frozen=True)
class WalerPairSettings:
    manual_pairs: tuple[WalerPairDefinition, ...] = ()
    excluded_auto_pairs: tuple[WalerPairDefinition, ...] = ()
    quarantine: WalerPairQuarantine = WalerPairQuarantine()
    # Owned JSON text makes raw quarantine deeply immutable; not a validity cache.
    raw_json: str | None = None
    raw_intent_signature: tuple = ()

    def __post_init__(self) -> None:
        for name in ('manual_pairs', 'excluded_auto_pairs'):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(p, WalerPairDefinition) for p in values):
                raise ValueError("Waler intentions must be immutable typed tuples")
            object.__setattr__(self, name, tuple(sorted(set(values), key=lambda pair: pair.identity)))

    @property
    def signature(self) -> tuple:
        return tuple(tuple(pair.identity for pair in getattr(self, name))
                     for name in ('manual_pairs', 'excluded_auto_pairs'))

    def with_intents(self, *, manual_pairs: tuple[WalerPairDefinition, ...],
                     excluded_auto_pairs: tuple[WalerPairDefinition, ...]) -> WalerPairSettings:
        from dataclasses import replace
        if self.quarantine.locked:
            raise ValueError("Quarantined Waler settings cannot be partially overwritten")
        return replace(self, manual_pairs=manual_pairs, excluded_auto_pairs=excluded_auto_pairs)


@dataclass(frozen=True)
class WalerPairDraftChanges:
    added: tuple[WalerPairDefinition, ...] = ()
    removed: tuple[WalerPairDefinition, ...] = ()
    excluded: tuple[WalerPairDefinition, ...] = ()

    def __post_init__(self) -> None:
        for name in ('added', 'removed', 'excluded'):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(pair, WalerPairDefinition) for pair in values):
                raise ValueError("Draft intentions must be immutable typed tuples")

    def apply(self, baseline: WalerPairSettings) -> WalerPairSettings:
        """Pure intention arithmetic only; no Workflow draft or commit API."""
        manual = (set(baseline.manual_pairs) | set(self.added)) - set(self.removed)
        exclusions = set(baseline.excluded_auto_pairs) | set(self.excluded)
        exclusions.update(set(baseline.manual_pairs) & set(self.removed))
        return baseline.with_intents(manual_pairs=tuple(manual), excluded_auto_pairs=tuple(exclusions))


@dataclass(frozen=True)
class WalerPairResolution:
    pair: WalerPairDefinition
    origin: str
    state: WalerPairState
    member_ids: tuple[str | None, str | None] = (None, None)
    issues: tuple[WalerPairIssue, ...] = ()
    allows_pair_permission: bool = False

    @property
    def bound(self) -> bool:
        return all(self.member_ids)

    @property
    def can_add(self) -> bool:
        return bool(self.bound and self.state not in {
            WalerPairState.QUARANTINED, WalerPairState.REQUIRES_REVIEW, WalerPairState.UNRESOLVED
        } and not any(issue.layer in {'A', 'B'} for issue in self.issues))

    @property
    def current_valid(self) -> bool:
        return self.can_add and not self.issues

    @property
    def occupies(self) -> bool:
        return bool(self.bound and self.state in {
            WalerPairState.ACTIVE, WalerPairState.INVALID, WalerPairState.DRAFT_ADDED})

    @property
    def can_project_group(self) -> bool:
        return self.occupies


@dataclass(frozen=True)
class WalerPairOccupancy:
    entries: tuple[tuple[WalerSourceReference, WalerPairDefinition], ...] = ()

    def owner(self, reference: WalerSourceReference) -> WalerPairDefinition | None:
        return next((pair for ref, pair in self.entries if ref == reference), None)


@dataclass(frozen=True)
class WalerPairProjection:
    resolutions: tuple[WalerPairResolution, ...] = ()
    occupancy: WalerPairOccupancy = WalerPairOccupancy()
    quarantine: WalerPairQuarantine = WalerPairQuarantine()


def parse_waler_pair_settings(review_state: Mapping[str, Any]) -> WalerPairSettings:
    """Parse intentions only. Source-binding conflicts are decided by the binder."""
    if 'double_waler_settings' not in review_state:
        return WalerPairSettings()
    raw = review_state['double_waler_settings']
    encoded = json.dumps(raw, ensure_ascii=False, allow_nan=False)
    if (not isinstance(raw, Mapping) or set(raw) != {'format_version', 'manual_pairs', 'excluded_auto_pairs'}
            or type(raw.get('format_version')) is not int or raw['format_version'] != 1
            or any(not isinstance(raw.get(name), list) for name in ('manual_pairs', 'excluded_auto_pairs'))):
        return WalerPairSettings(quarantine=WalerPairQuarantine(('WALER_SETTINGS_FORMAT',)), raw_json=encoded)
    parsed, locations = {}, []
    for name in ('manual_pairs', 'excluded_auto_pairs'):
        values = []
        for index, entry in enumerate(raw[name]):
            try:
                values.append(WalerPairDefinition.from_dict(entry))
            except (ValueError, TypeError, KeyError):
                locations.append(f'{name}[{index}]')
        parsed[name] = tuple(values)
    if locations:
        return WalerPairSettings(quarantine=WalerPairQuarantine(
            ('WALER_SETTINGS_ENTRY',), tuple(locations)), raw_json=encoded)
    data = WalerPairSettings(**parsed, raw_json=encoded)
    from dataclasses import replace
    return replace(data, raw_intent_signature=data.signature)


def serialize_waler_pair_settings(data: WalerPairSettings) -> object:
    """Keep untouched raw structures, including reverse duplicates and orphans."""
    if data.raw_json is not None:
        if data.quarantine.locked:
            if data.signature != WalerPairSettings().signature:
                raise ValueError("Cannot overwrite quarantined raw Waler settings")
            return json.loads(data.raw_json)
        if data.signature == data.raw_intent_signature:
            return json.loads(data.raw_json)
    return {'format_version': 1, 'manual_pairs': [pair.to_dict() for pair in data.manual_pairs],
            'excluded_auto_pairs': [pair.to_dict() for pair in data.excluded_auto_pairs]}
