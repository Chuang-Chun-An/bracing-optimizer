"""Waler engineering subjects, independent of their real DXF provenance."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4


@dataclass(frozen=True)
class WalerSubjectKey:
    root_source_key: str
    node_id: str

    def __post_init__(self) -> None:
        root = self.root_source_key
        if not isinstance(root, str) or not root.startswith("waler:") or not root[6:]:
            raise ValueError("A split subject requires a real Waler root source")
        handles = root[6:].split("|")
        if handles != sorted(set(handles)) or any(not h or h != h.strip().upper() for h in handles):
            raise ValueError("A split root must use normalized source handles")
        if not isinstance(self.node_id, str):
            raise ValueError("A split node requires an opaque UUID")
        try:
            valid = str(UUID(self.node_id)) == self.node_id
        except (ValueError, AttributeError):
            valid = False
        if not valid:
            raise ValueError("A split node requires a canonical UUID")

    @classmethod
    def fresh(cls, root_source_key: str) -> WalerSubjectKey:
        return cls(root_source_key, str(uuid4()))

    @property
    def identity(self) -> str:
        return json.dumps(
            [self.root_source_key, "split", self.node_id],
            ensure_ascii=False, separators=(",", ":"),
        )

    @classmethod
    def parse(cls, identity: str) -> WalerSubjectKey:
        try:
            value = json.loads(identity)
        except (ValueError, TypeError) as exc:
            raise ValueError("Invalid Waler child identity") from exc
        if not isinstance(value, list) or len(value) != 3 or value[1] != "split":
            raise ValueError("Invalid Waler child identity")
        return cls(value[0], value[2])


def waler_root_identity(member: Any) -> str:
    # Local import keeps this data module independent of the models importing it.
    from .source_exclusion import canonical_source_identity

    return canonical_source_identity("waler", member.source_handles)


def waler_subject_identity(member: Any) -> str:
    return waler_reference_identity(member.source_handles, getattr(member, "split_subject", None))


def waler_reference_identity(handles: tuple[str, ...], subject: WalerSubjectKey | None) -> str:
    from .source_exclusion import canonical_source_identity

    root = canonical_source_identity("waler", handles)
    if subject is None:
        return root
    if not isinstance(subject, WalerSubjectKey) or subject.root_source_key != root:
        raise ValueError("Waler subject does not belong to its DXF source")
    return subject.identity


def review_subject_identity(item: Any) -> str:
    if item.role == "waler":
        return waler_subject_identity(item)
    from .source_exclusion import canonical_source_identity

    return canonical_source_identity(item.role, item.source_handles)
