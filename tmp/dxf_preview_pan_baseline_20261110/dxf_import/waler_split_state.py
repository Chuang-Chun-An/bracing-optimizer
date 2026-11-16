"""Immutable, versioned Waler split intent (never a Review snapshot)."""

from __future__ import annotations

import math
import json
from dataclasses import asdict, dataclass
from typing import Any, Mapping
from uuid import UUID

from .geometry import Point
from .waler_identity import WalerSubjectKey


def finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number")
    return number


def _point(value: Any) -> Point:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError("A Waler point requires two coordinates")
    return (finite_number(value[0], "x"), finite_number(value[1], "y"))


@dataclass(frozen=True)
class WalerNodeInput:
    """Inputs owned by one node; elevations have a separate existing owner."""

    subject: str
    start: Point
    end: Point
    material_spec: str = ""
    material_spec_source: str = ""
    selection_source: str = "auto"
    contact_face_state: str = "formal"
    engineering_line_authority: str = "automatic"
    source_width: float = 0.0
    source_width_state: str = "unknown"
    baseline_start: Point | None = None
    baseline_end: Point | None = None
    support_normal: Point | None = None
    original_backfill_mm: float | None = None
    adopted_backfill_mm: float | None = None
    original_width_mm: float | None = None
    adopted_width_mm: float | None = None
    outer_start: Point | None = None
    outer_end: Point | None = None
    wall_start: Point | None = None
    wall_end: Point | None = None
    wall_source_handle: str = ""
    backfill_recognition_method: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.subject, str) or not self.subject:
            raise ValueError("A node input requires a subject")
        for name in ("material_spec", "material_spec_source", "selection_source", "contact_face_state",
                     "engineering_line_authority", "source_width_state", "wall_source_handle", "backfill_recognition_method"):
            if not isinstance(getattr(self, name), str):
                raise ValueError(f"{name} must be a string")
        if self.subject.startswith("["):
            WalerSubjectKey.parse(self.subject)
        elif not self.subject.startswith("waler:") or not self.subject[6:]:
            raise ValueError("Invalid root input subject")
        for name in ("start", "end", "baseline_start", "baseline_end", "support_normal",
                     "outer_start", "outer_end", "wall_start", "wall_end"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _point(value))
        if self.start == self.end:
            raise ValueError("A node input needs a finite nonzero line")
        for name in ("source_width", "original_backfill_mm", "adopted_backfill_mm",
                     "original_width_mm", "adopted_width_mm"):
            value = getattr(self, name)
            if value is not None:
                finite_number(value, name)
                if name in {"original_width_mm", "adopted_width_mm"} and value <= 0:
                    raise ValueError("Adopted/original Waler width must be positive")
                if name in {"original_backfill_mm", "adopted_backfill_mm"} and value < 0:
                    raise ValueError("Backfill must not be negative")
        if self.contact_face_state not in {"formal", "provisional"}:
            raise ValueError("Invalid contact-face state")
        if self.engineering_line_authority not in {"automatic", "manual_repair"}:
            raise ValueError("Invalid contact authority")
        if self.source_width_state not in {"unique", "unknown", "ambiguous"}:
            raise ValueError("Invalid source-width state")


@dataclass(frozen=True)
class WalerRootEvidence:
    root_source_key: str
    source_fingerprint: str
    source_start: Point
    source_end: Point
    source_layer: str
    usage_group: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.root_source_key, str) or not isinstance(self.source_layer, str):
            raise ValueError("Root evidence source and layer must be strings")
        if not self.root_source_key.startswith("waler:") or not self.root_source_key[6:]:
            raise ValueError("Invalid root evidence")
        if not isinstance(self.source_fingerprint, str) or not self.source_fingerprint:
            raise ValueError("Root evidence requires its source fingerprint")
        if self.usage_group not in {"", "primary_support", "secondary_waler"}:
            raise ValueError("Invalid Waler root usage group")
        object.__setattr__(self, "source_start", _point(self.source_start))
        object.__setattr__(self, "source_end", _point(self.source_end))


@dataclass(frozen=True)
class WalerSplitOperation:
    operation_id: str
    source_fingerprint: str
    root_source_key: str
    target_subject: str
    child_node_ids: tuple[str, str]
    distance_mm: float
    parent_input_ref: str
    parent_elevation_ref: str
    status: str = "active"
    reason: str = ""

    def __post_init__(self) -> None:
        for name in ("source_fingerprint", "root_source_key", "target_subject", "parent_input_ref",
                     "parent_elevation_ref", "status", "reason"):
            if not isinstance(getattr(self, name), str):
                raise ValueError(f"{name} must be a string")
        try:
            valid_id = str(UUID(self.operation_id)) == self.operation_id
        except (ValueError, AttributeError, TypeError):
            valid_id = False
        if not valid_id:
            raise ValueError("Invalid split operation UUID")
        if not isinstance(self.child_node_ids, (tuple, list)) or len(self.child_node_ids) != 2:
            raise ValueError("A split requires exactly two children")
        object.__setattr__(self, "child_node_ids", tuple(self.child_node_ids))
        for node_id in self.child_node_ids:
            WalerSubjectKey(self.root_source_key, node_id)
        if finite_number(self.distance_mm, "distance_mm") <= 0:
            raise ValueError("Split distance must be positive")
        if self.status not in {"active", "dormant", "requires_review", "disabled"}:
            raise ValueError("Invalid split operation status")

    @property
    def children(self) -> tuple[str, str]:
        return tuple(WalerSubjectKey(self.root_source_key, node).identity
                     for node in self.child_node_ids)


@dataclass(frozen=True)
class WalerSplitState:
    operations: tuple[WalerSplitOperation, ...] = ()
    roots: tuple[WalerRootEvidence, ...] = ()
    node_inputs: tuple[WalerNodeInput, ...] = ()

    def __post_init__(self) -> None:
        for name in ("operations", "roots", "node_inputs"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        roots = {root.root_source_key: root for root in self.roots}
        inputs = {node.subject: node for node in self.node_inputs}
        if len(roots) != len(self.roots) or len(inputs) != len(self.node_inputs):
            raise ValueError("Duplicate root or node input")
        active = set(roots)
        known = set(roots)
        ids: set[str] = set()
        node_ids: set[str] = set()
        for operation in self.operations:
            if operation.operation_id in ids:
                raise ValueError("Duplicate split operation")
            ids.add(operation.operation_id)
            if any(node in node_ids for node in operation.child_node_ids):
                raise ValueError("Split node UUIDs must be unique across all roots")
            node_ids.update(operation.child_node_ids)
            root = roots.get(operation.root_source_key)
            if root is None or root.source_fingerprint != operation.source_fingerprint:
                raise ValueError("Split source fingerprint or root does not match")
            if operation.target_subject not in active:
                raise ValueError("Split target is not an active prefix leaf")
            if operation.target_subject != operation.parent_input_ref:
                raise ValueError("Parent input must reference the split target")
            if operation.parent_elevation_ref != operation.target_subject:
                raise ValueError("Parent elevation must reference the split target")
            if operation.target_subject not in inputs:
                raise ValueError("Missing frozen parent input")
            subject_root = (WalerSubjectKey.parse(operation.target_subject).root_source_key
                            if operation.target_subject.startswith("[")
                            else operation.target_subject)
            if subject_root != operation.root_source_key:
                raise ValueError("Split target belongs to another root")
            children = operation.children
            if children[0] == children[1] or any(child in known for child in children):
                raise ValueError("Split children must be fresh and unique")
            if any(child not in inputs for child in children):
                raise ValueError("Missing child input")
            parent = inputs[operation.target_subject]
            if operation.distance_mm >= math.dist(parent.start, parent.end):
                raise ValueError("Split distance is outside its frozen parent")
            active.remove(operation.target_subject)
            active.update(children)
            known.update(children)
        if set(inputs) != known:
            raise ValueError("Node inputs do not match split lineage")

    @property
    def active_subjects(self) -> frozenset[str]:
        leaves = {root.root_source_key for root in self.roots}
        for operation in self.operations:
            leaves.remove(operation.target_subject)
            leaves.update(operation.children)
        return frozenset(leaves)

    @property
    def hidden_subjects(self) -> frozenset[str]:
        return frozenset(operation.target_subject for operation in self.operations)

    def to_dict(self) -> dict[str, Any]:
        return json.loads(json.dumps({"format_version": 1, **asdict(self)}, ensure_ascii=False, allow_nan=False))

    @classmethod
    def from_dict(cls, value: Any) -> WalerSplitState:
        if value is None:
            return cls()
        if not isinstance(value, Mapping):
            raise ValueError("waler_splits must be an object")
        if type(value.get("format_version")) is not int or value["format_version"] != 1:
            raise ValueError("Unsupported waler_splits format_version")
        if set(value) != {"format_version", "operations", "roots", "node_inputs"}:
            raise ValueError("Invalid waler_splits fields")
        try:
            for name in ("operations", "roots", "node_inputs"):
                if not isinstance(value[name], (tuple, list)):
                    raise ValueError("Split collections must be arrays")
            result = cls(
                tuple(WalerSplitOperation(**item) for item in value["operations"]),
                tuple(WalerRootEvidence(**item) for item in value["roots"]),
                tuple(WalerNodeInput(**item) for item in value["node_inputs"]),
            )
            if {root.root_source_key for root in result.roots} != {operation.root_source_key for operation in result.operations}:
                raise ValueError("Persisted split roots must have an operation")
            return result
        except (TypeError, KeyError, AttributeError) as exc:
            raise ValueError("Invalid waler_splits data") from exc
