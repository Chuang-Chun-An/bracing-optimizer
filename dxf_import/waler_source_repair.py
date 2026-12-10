"""Pure source-bound contracts for creating one Waler from DXF evidence.

This module deliberately owns no UI or live workflow state.  It converts the
current immutable import result into reviewable target, occupancy and baseline
facts, then provides the same staged member factory to interactive repair and
saved-decision replay.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import Iterable, Sequence

from .models import DXFImportError, DXFImportResult, SourceGeometry, Waler
from .source_engineering_line_repair import (
    build_source_engineering_line_target,
    resolve_source_repair_occupancy,
)
from .source_exclusion import canonical_source_identity, normalize_source_handles
from .waler_identity import WalerSubjectKey, waler_reference_identity


@dataclass(frozen=True)
class WalerSourceTarget:
    """One revision-bound Waler member or pristine-root repair target."""

    role: str
    source_handles: tuple[str, ...]
    member_id: str = ""
    split_subject: WalerSubjectKey | None = None
    base_revision: int = 0
    source_fingerprint: str = ""
    occupancy_signature: str = ""

    def __post_init__(self) -> None:
        role = str(self.role).strip().lower()
        handles = normalize_source_handles(self.source_handles)
        fingerprint = str(self.source_fingerprint).strip().upper()
        signature = str(self.occupancy_signature).strip().lower()
        if role != "waler":
            raise ValueError("圍令修補目標的 role 必須是 waler。")
        if not handles:
            raise ValueError("圍令修補目標必須有完整來源 identity。")
        if type(self.base_revision) is not int or self.base_revision < 0:
            raise ValueError("圍令修補目標的 revision 無效。")
        if not fingerprint:
            raise ValueError("圍令修補目標必須綁定來源 fingerprint。")
        if not signature:
            raise ValueError("圍令修補目標必須綁定 occupancy signature。")
        if self.split_subject is not None:
            if not self.member_id:
                raise ValueError("只有既有 member 目標可以指定 split subject。")
            waler_reference_identity(handles, self.split_subject)
        object.__setattr__(self, "role", role)
        object.__setattr__(self, "source_handles", handles)
        object.__setattr__(self, "member_id", str(self.member_id).strip())
        object.__setattr__(self, "source_fingerprint", fingerprint)
        object.__setattr__(self, "occupancy_signature", signature)

    @property
    def root_identity(self) -> str:
        return canonical_source_identity("waler", self.source_handles)

    @property
    def is_source_create(self) -> bool:
        return not self.member_id


@dataclass(frozen=True, order=True)
class WalerSourceOccupant:
    kind: str
    identity: str
    reason: str


@dataclass(frozen=True)
class WalerSourceOccupancy:
    root_identity: str
    occupants: tuple[WalerSourceOccupant, ...]
    supporting_facts: tuple[str, ...]
    conflicts: tuple[str, ...]
    signature: str

    @property
    def eligible_for_source_create(self) -> bool:
        return not self.occupants and not self.conflicts

    @property
    def reason(self) -> str:
        if self.occupants:
            return self.occupants[0].reason
        if self.conflicts:
            return self.conflicts[0]
        return ""


def _member_root(member: object) -> str:
    return canonical_source_identity("waler", getattr(member, "source_handles", ()))


def _normalized_source_handle(value: object) -> str:
    handles = normalize_source_handles((str(value),))
    return handles[0] if handles else ""


def _pair_references(result: DXFImportResult) -> Iterable[tuple[str, str]]:
    settings = getattr(result, "waler_pair_settings", None)
    for collection in (
        getattr(settings, "manual_pairs", ()),
        getattr(settings, "excluded_auto_pairs", ()),
        getattr(result, "waler_pairs_requires_review", ()),
    ):
        for pair in collection:
            for reference in getattr(pair, "references", ()):
                yield canonical_source_identity("waler", reference.source_handles), reference.identity


def _elevation_facts(result: DXFImportResult, root: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    context = result.elevation_context
    if context is None:
        return (), ("缺少 exact-root 高程 context。",)
    if root in getattr(context, "unavailable_subjects", frozenset()):
        return (), ("exact-root 高程 owner 目前不可用。",)
    bindings = dict(getattr(context, "source_bindings", ()))
    owner = bindings.get(root, root)
    records = tuple(record for record in getattr(context, "records", ()) if record.identity == owner)
    if len(records) != 1:
        return (), ("exact-root 高程 owner 缺失或不唯一。",)
    record = records[0]
    if (record.role != "waler" or record.source_identity != root or record.status != "active"
            or not str(record.group).strip()):
        return (), ("exact-root 高程 owner／group 不是唯一可用的 active root fact。",)
    return (f"elevation:{owner}:{record.group}:{record.value_mm}",), ()


def resolve_waler_source_occupancy(
    result: DXFImportResult,
    source_handles: Sequence[str],
    *,
    ignored_manual_subjects: Iterable[str] = (),
) -> WalerSourceOccupancy:
    """Resolve every durable subject that can occupy an exact Waler root.

    Qualified root catalogue geometry and one active exact-root elevation are
    supporting facts.  Split lineage, manual/recovery intent, exclusions,
    double-Waler state and any current member remain occupants even when no
    visible root Waler exists.
    """

    handles = normalize_source_handles(source_handles)
    common = resolve_source_repair_occupancy(
        result,
        "waler",
        handles,
        ignored_manual_subjects=ignored_manual_subjects,
    )
    root = canonical_source_identity("waler", handles)
    occupants: set[WalerSourceOccupant] = set()
    supporting: set[str] = set()
    conflicts: set[str] = set()
    ignored = frozenset(str(value) for value in ignored_manual_subjects)
    conflicts.update(common.conflicts)
    if not handles:
        conflicts.add("Waler exact root source 不得為空。")

    for member in result.walers:
        if _member_root(member) != root:
            continue
        identity = waler_reference_identity(normalize_source_handles(member.source_handles), member.split_subject)
        kind = "double_waler" if member.double_waler is not None else (
            "split_member" if member.split_subject is not None else "visible_member")
        occupants.add(WalerSourceOccupant(kind, identity, f"來源已由 Waler member {member.id} 佔用。"))

    split = result.waler_splits
    for evidence in split.roots:
        if evidence.root_source_key == root:
            occupants.add(WalerSourceOccupant("split_root", root, "來源仍保有 Waler split root lineage。"))
    for operation in split.operations:
        if operation.root_source_key == root:
            occupants.add(WalerSourceOccupant(
                "split_operation", operation.operation_id,
                "來源仍有 active、hidden 或 requires-review split operation。",
            ))
    for node in split.node_inputs:
        node_root = (WalerSubjectKey.parse(node.subject).root_source_key
                     if node.subject.startswith("[") else node.subject)
        if node_root == root:
            occupants.add(WalerSourceOccupant("split_node", node.subject, "來源仍有 split node input。"))

    for role, member in result.source_member_catalogue:
        if role != "waler" or _member_root(member) != root:
            continue
        supporting.add("qualified_source_catalogue")

    for override in result.pending_manual_overrides:
        if override.role != "waler" or canonical_source_identity("waler", override.source_handles) != root:
            continue
        if override.subject_identity in ignored:
            supporting.add(f"replay_decision:{override.subject_identity}")
        else:
            occupants.add(WalerSourceOccupant(
                "manual_subject", override.subject_identity,
                "來源已有 pending、invalid 或 requires-review 人工 decision。",
            ))

    for excluded in result.excluded_sources:
        if excluded.identity == root:
            occupants.add(WalerSourceOccupant("excluded_source", root, "來源目前已排除，請先復原此來源。"))

    for member in result.double_waler_state.members:
        if canonical_source_identity("waler", member.parent_handles) == root:
            occupants.add(WalerSourceOccupant(
                "double_waler_state", member.assembly_key,
                "來源仍有 Double-Waler engineering subject。",
            ))

    for pair_root, identity in _pair_references(result):
        if pair_root == root:
            occupants.add(WalerSourceOccupant(
                "double_waler_intent", identity,
                "來源已有 Double-Waler 設定或待處理 subject。",
            ))

    geometry = tuple(
        item for item in result.source_geometry
        if item.role == "waler" and _normalized_source_handle(item.source_handle) in handles
    )
    if {_normalized_source_handle(item.source_handle) for item in geometry} == set(handles):
        supporting.add("exact_source_geometry")
    elevation_supporting, elevation_conflicts = _elevation_facts(result, root)
    supporting.update(elevation_supporting)
    # Geometry and elevation describe provenance and downstream review state.
    # They do not own an engineering subject and therefore cannot decide
    # create/update/reject occupancy.
    supporting.update(f"pending_fact:{item}" for item in elevation_conflicts)

    normalized_occupants = tuple(sorted(occupants))
    normalized_supporting = tuple(sorted(supporting))
    normalized_conflicts = tuple(sorted(conflicts))
    signature = common.signature
    return WalerSourceOccupancy(
        root, normalized_occupants, normalized_supporting, normalized_conflicts, signature,
    )


@dataclass(frozen=True)
class WalerSourceBaseline:
    source_handles: tuple[str, ...]
    root_identity: str
    source_layer: str
    source_entity_types: tuple[str, ...]
    source_geometry: tuple[SourceGeometry, ...]
    provenance: str
    elevation_owner: str
    elevation_group: str
    elevation_mm: int
    source_width: float = 0.0
    source_width_state: str = "unknown"
    material_spec: str = ""
    material_spec_source: str = ""


@dataclass(frozen=True)
class WalerBaselineResolution:
    descriptor: WalerSourceBaseline | None
    missing_facts: tuple[str, ...] = ()
    conflicting_facts: tuple[str, ...] = ()

    @property
    def eligible(self) -> bool:
        return self.descriptor is not None and not self.missing_facts and not self.conflicting_facts

    def require(self) -> WalerSourceBaseline:
        if self.descriptor is None:
            details = (*self.missing_facts, *self.conflicting_facts)
            raise DXFImportError("Waler source baseline 不完整：" + "；".join(details))
        return self.descriptor


def resolve_waler_source_baseline(
    result: DXFImportResult,
    source_handles: Sequence[str],
) -> WalerBaselineResolution:
    """Resolve the allowlisted top-level loose-LINE source baseline."""

    handles = normalize_source_handles(source_handles)
    root = canonical_source_identity("waler", handles)
    missing: set[str] = set()
    conflicts: set[str] = set()
    if not handles:
        missing.add("exact source handles")
    geometry = tuple(
        item for item in result.source_geometry
        if _normalized_source_handle(item.source_handle) in handles
    )
    by_handle = {
        handle: tuple(
            item for item in geometry
            if _normalized_source_handle(item.source_handle) == handle
        )
        for handle in handles
    }
    if any(len(by_handle[handle]) != 1 for handle in handles):
        missing.add("每個 handle 唯一的 source geometry")
    if geometry and any(item.role != "waler" for item in geometry):
        conflicts.add("source role")
    layers = {item.source_layer for item in geometry if item.source_layer}
    if len(layers) != 1:
        (missing if not layers else conflicts).add("source layer")
    entity_types = {item.source_entity_type.upper() for item in geometry if item.source_entity_type}
    if entity_types != {"LINE"}:
        if not entity_types:
            missing.add("source entity type")
        else:
            conflicts.add("只有完整 top-level LINE source kind 可建立；其他種類缺 transform／path／Z／order authority")
    for item in geometry:
        if (item.closed or len(item.points) != 2
                or not all(math.isfinite(float(value)) for point in item.points for value in point)
                or math.dist(item.points[0], item.points[1]) <= 0):
            conflicts.add("source LINE geometry")

    active_error = any(
        message.role == "waler"
        and normalize_source_handles(message.source_handles) == handles
        and (message.code.startswith("WALER_LOOSE_") or message.code == "WALER_RECOGNITION_FAILED")
        for message in result.messages
    )
    if not active_error:
        missing.add("active unresolved Waler source evidence")

    context = result.elevation_context
    owner = root
    record = None
    if context is None:
        missing.add("高程 context")
    else:
        if root in context.unavailable_subjects:
            conflicts.add("elevation owner unavailable")
        owner = dict(context.source_bindings).get(root, root)
        records = tuple(item for item in context.records if item.identity == owner)
        if len(records) != 1:
            missing.add("unique exact-root elevation owner")
        else:
            record = records[0]
            if (record.role != "waler" or record.source_identity != root
                    or record.status != "active" or not record.group):
                conflicts.add("exact-root elevation owner／group")

    material_spec = material_source = ""
    source_width, width_state = 0.0, "unknown"
    material_facts = tuple(fact for fact in result.source_material_facts if fact[0] == root)
    if len(material_facts) > 1:
        conflicts.add("source material facts")
    elif material_facts:
        _key, material_spec, material_source, width = material_facts[0]
        if width is not None and math.isfinite(float(width)) and float(width) > 0:
            source_width, width_state = float(width), "unique"
        elif width not in (None, 0, 0.0):
            conflicts.add("source width fact")

    if missing or conflicts or record is None or not geometry:
        return WalerBaselineResolution(None, tuple(sorted(missing)), tuple(sorted(conflicts)))
    return WalerBaselineResolution(WalerSourceBaseline(
        source_handles=handles,
        root_identity=root,
        source_layer=next(iter(layers)),
        source_entity_types=tuple(sorted(entity_types)),
        source_geometry=geometry,
        provenance="top_level_loose_line",
        elevation_owner=owner,
        elevation_group=record.group,
        elevation_mm=record.value_mm,
        source_width=source_width,
        source_width_state=width_state,
        material_spec=str(material_spec),
        material_spec_source=str(material_source),
    ))


def allocate_waler_member_id(result: DXFImportResult) -> str:
    used = {
        str(member.id)
        for collection in (result.walers, result.struts, result.braces, result.columns,
                           result.beams, result.corner_braces)
        for member in collection
    }
    number = 1
    while f"W{number}" in used:
        number += 1
    return f"W{number}"


def stage_waler_from_baseline(
    result: DXFImportResult,
    baseline: WalerSourceBaseline,
    *,
    member_id: str | None = None,
) -> tuple[DXFImportResult, Waler]:
    """Insert one provisional root Waler into an immutable staged result."""

    if any(_member_root(member) == baseline.root_identity for member in result.walers):
        raise DXFImportError("來源已存在 Waler member，不能再建立 root Waler。")
    if baseline.root_identity != canonical_source_identity("waler", baseline.source_handles):
        raise DXFImportError("Waler baseline 的 source identity 不一致。")
    first = baseline.source_geometry[0]
    identifier = member_id or allocate_waler_member_id(result)
    if any(str(member.id) == identifier for collection in (
            result.walers, result.struts, result.braces, result.columns, result.beams, result.corner_braces)
           for member in collection):
        raise DXFImportError("Waler member ID 已被使用。")
    member = Waler(
        id=identifier,
        start=first.points[0],
        end=first.points[1],
        source_layer=baseline.source_layer,
        source_handles=baseline.source_handles,
        source_entity_types=baseline.source_entity_types,
        recognition_method="manual_source_baseline",
        centerline_computed=False,
        source_width=baseline.source_width,
        confidence=1.0,
        selection_source="auto",
        material_spec=baseline.material_spec,
        material_spec_source=baseline.material_spec_source,
        contact_face_state="provisional",
        engineering_line_authority="automatic",
        source_width_state=baseline.source_width_state,
    )
    return replace(result, walers=(*result.walers, member)), member


def build_waler_source_target(
    result: DXFImportResult,
    source_handles: Sequence[str],
    *,
    base_revision: int,
    member_id: str = "",
    split_subject: WalerSubjectKey | None = None,
) -> WalerSourceTarget:
    common_target = build_source_engineering_line_target(
        result,
        "waler",
        source_handles,
        base_revision=base_revision,
        member_id=member_id,
        waler_subject=split_subject,
    )
    return WalerSourceTarget(
        role=common_target.role,
        source_handles=common_target.source_handles,
        member_id=common_target.member_id,
        split_subject=common_target.waler_subject,
        base_revision=common_target.base_revision,
        source_fingerprint=common_target.source_fingerprint,
        occupancy_signature=common_target.occupancy_signature,
    )


__all__ = [
    "WalerBaselineResolution",
    "WalerSourceBaseline",
    "WalerSourceOccupancy",
    "WalerSourceOccupant",
    "WalerSourceTarget",
    "allocate_waler_member_id",
    "build_waler_source_target",
    "resolve_waler_source_baseline",
    "resolve_waler_source_occupancy",
    "stage_waler_from_baseline",
]
