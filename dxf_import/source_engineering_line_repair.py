"""Role-neutral source-bound CAD engineering-line repair contracts.

The helpers in this module own no Dialog or live workflow state.  They reduce
the current immutable Review result to one exact-source target and a three-way
occupancy decision shared by Waler, Strut and Brace repair.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import math
from typing import Iterable, Sequence

from .models import (
    Brace,
    DXFImportError,
    DXFImportResult,
    GeometryTolerances,
    Strut,
    ValidationMessage,
    Waler,
)
from .source_exclusion import canonical_source_identity, normalize_source_handles
from .waler_identity import WalerSubjectKey, waler_reference_identity


SOURCE_ENGINEERING_LINE_ROLES = frozenset({"waler", "strut", "brace"})


def _stable_signature(value: object) -> str:
    encoded = json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _role_collection(result: DXFImportResult, role: str) -> tuple[object, ...]:
    return tuple(getattr(result, {"waler": "walers", "strut": "struts", "brace": "braces"}[role]))


def _member_subject(role: str, member: object) -> str:
    handles = normalize_source_handles(getattr(member, "source_handles", ()))
    if role == "waler":
        return waler_reference_identity(handles, getattr(member, "split_subject", None))
    return canonical_source_identity(role, handles)


@dataclass(frozen=True, order=True)
class SourceRepairOwner:
    role: str
    source_handles: tuple[str, ...]
    member_id: str
    subject_identity: str
    kind: str = "member"


@dataclass(frozen=True)
class SourceRepairOccupancy:
    role: str
    source_handles: tuple[str, ...]
    root_identity: str
    mode: str
    owners: tuple[SourceRepairOwner, ...]
    target_member_id: str
    supporting_facts: tuple[str, ...]
    conflicts: tuple[str, ...]
    signature: str

    @property
    def eligible(self) -> bool:
        return self.mode in {"create", "update"}

    @property
    def eligible_for_source_create(self) -> bool:
        return self.mode == "create"

    @property
    def reason(self) -> str:
        return self.conflicts[0] if self.conflicts else ""


@dataclass(frozen=True)
class SourceEngineeringLineRepairTarget:
    role: str
    source_handles: tuple[str, ...]
    member_id: str = ""
    waler_subject: WalerSubjectKey | None = None
    base_revision: int = 0
    source_fingerprint: str = ""
    occupancy_signature: str = ""

    def __post_init__(self) -> None:
        role = str(self.role).strip().lower()
        handles = normalize_source_handles(self.source_handles)
        member_id = str(self.member_id).strip()
        fingerprint = str(self.source_fingerprint).strip().upper()
        signature = str(self.occupancy_signature).strip().lower()
        if role not in SOURCE_ENGINEERING_LINE_ROLES:
            raise ValueError("來源工程線修補只支援 Waler、Strut 或 Brace。")
        if not handles:
            raise ValueError("來源工程線修補目標必須有完整 exact source。")
        if type(self.base_revision) is not int or self.base_revision < 0:
            raise ValueError("來源工程線修補目標的 revision 無效。")
        if not fingerprint:
            raise ValueError("來源工程線修補目標必須綁定 source fingerprint。")
        if not signature:
            raise ValueError("來源工程線修補目標必須綁定 occupancy signature。")
        if self.waler_subject is not None:
            if role != "waler" or not member_id:
                raise ValueError("只有既有 Waler child target 可以指定 subject。")
            waler_reference_identity(handles, self.waler_subject)
        object.__setattr__(self, "role", role)
        object.__setattr__(self, "source_handles", handles)
        object.__setattr__(self, "member_id", member_id)
        object.__setattr__(self, "source_fingerprint", fingerprint)
        object.__setattr__(self, "occupancy_signature", signature)

    @property
    def root_identity(self) -> str:
        return canonical_source_identity(self.role, self.source_handles)

    @property
    def is_source_create(self) -> bool:
        return not self.member_id


@dataclass(frozen=True)
class SourceEngineeringLineBaseline:
    """Minimum source-bound facts used before downstream engineering rebuild."""

    role: str
    source_handles: tuple[str, ...]
    root_identity: str
    source_layer: str
    source_entity_types: tuple[str, ...]
    source_fingerprint: str
    base_revision: int
    occupancy_signature: str
    source_width_state: str = "unknown"
    material_state: str = "unspecified"


def _pending_subjects(
    result: DXFImportResult,
    role: str,
    handles: tuple[str, ...],
    ignored: frozenset[str],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    occupants: list[str] = []
    supporting: list[str] = []
    for override in result.pending_manual_overrides:
        override_handles = normalize_source_handles(override.source_handles)
        if override.role != role or override_handles != handles:
            continue
        if override.subject_identity in ignored:
            supporting.append(f"replay_decision:{override.subject_identity}")
        else:
            occupants.append(override.subject_identity)
    return tuple(sorted(set(occupants))), tuple(sorted(set(supporting)))


def _waler_lineage_conflicts(
    result: DXFImportResult,
    handles: tuple[str, ...],
    selected_subject: WalerSubjectKey | None,
) -> tuple[str, ...]:
    root = canonical_source_identity("waler", handles)
    conflicts: set[str] = set()
    if selected_subject is not None:
        # Explicit child update is already resolved by exact subject.  Root
        # lineage and sibling children remain valid context, not extra owners.
        return ()
    if any(evidence.root_source_key == root for evidence in result.waler_splits.roots):
        conflicts.add("來源仍有 Waler split root lineage。")
    if any(operation.root_source_key == root for operation in result.waler_splits.operations):
        conflicts.add("來源仍有 Waler split operation。")
    for node in result.waler_splits.node_inputs:
        node_root = (
            WalerSubjectKey.parse(node.subject).root_source_key
            if node.subject.startswith("[")
            else node.subject
        )
        if node_root == root:
            conflicts.add("來源仍有 Waler split node input。")
    if any(
        canonical_source_identity("waler", member.parent_handles) == root
        for member in result.double_waler_state.members
    ):
        conflicts.add("來源仍有 Double-Waler engineering subject。")
    settings = getattr(result, "waler_pair_settings", None)
    for collection in (
        getattr(settings, "manual_pairs", ()),
        getattr(settings, "excluded_auto_pairs", ()),
        getattr(result, "waler_pairs_requires_review", ()),
    ):
        for pair in collection:
            if any(
                canonical_source_identity("waler", reference.source_handles) == root
                for reference in getattr(pair, "references", ())
            ):
                conflicts.add("來源已有 Double-Waler 設定或待處理 subject。")
    return tuple(sorted(conflicts))


def resolve_source_repair_occupancy(
    result: DXFImportResult,
    role: str,
    source_handles: Sequence[str],
    *,
    requested_member_id: str = "",
    waler_subject: WalerSubjectKey | None = None,
    ignored_manual_subjects: Iterable[str] = (),
) -> SourceRepairOccupancy:
    """Return create/update/reject from the complete current exact-source state."""

    normalized_role = str(role).strip().lower()
    handles = normalize_source_handles(source_handles)
    requested = str(requested_member_id).strip()
    if normalized_role not in SOURCE_ENGINEERING_LINE_ROLES:
        raise ValueError("來源工程線修補只支援 Waler、Strut 或 Brace。")
    if not handles:
        raise ValueError("來源工程線修補 exact source 不得為空。")
    if waler_subject is not None and normalized_role != "waler":
        raise ValueError("只有 Waler target 可以指定 child subject。")

    target_set = frozenset(handles)
    owners: list[SourceRepairOwner] = []
    conflicts: set[str] = set()
    supporting: set[str] = set()

    for member_role in SOURCE_ENGINEERING_LINE_ROLES:
        for member in _role_collection(result, member_role):
            member_handles = normalize_source_handles(getattr(member, "source_handles", ()))
            overlap = target_set.intersection(member_handles)
            if not overlap:
                continue
            if member_handles != handles:
                conflicts.add(
                    f"{member_role} member {getattr(member, 'id', '')} 與 target source 部分重疊。"
                )
                continue
            owner = SourceRepairOwner(
                member_role,
                member_handles,
                str(getattr(member, "id", "")),
                _member_subject(member_role, member),
                "double_waler" if isinstance(member, Waler) and member.double_waler is not None else (
                    "split_member" if isinstance(member, Waler) and member.split_subject is not None else "member"
                ),
            )
            if member_role != normalized_role:
                conflicts.add(f"exact source 已由不同 role {member_role} 佔用。")
            owners.append(owner)

    exact_role_owners = tuple(sorted(owner for owner in owners if owner.role == normalized_role))
    selected: tuple[SourceRepairOwner, ...]
    if waler_subject is not None:
        subject_identity = waler_reference_identity(handles, waler_subject)
        selected = tuple(owner for owner in exact_role_owners if owner.subject_identity == subject_identity)
        if len(selected) != 1:
            conflicts.add("找不到唯一的 Waler child subject。")
    elif requested:
        selected = tuple(owner for owner in exact_role_owners if owner.member_id == requested)
        if len(selected) != 1:
            conflicts.add("requested member 不是唯一 exact-source owner。")
        elif len(exact_role_owners) != 1:
            conflicts.add("exact source 有多個 member owner，且沒有唯一 child subject。")
    else:
        selected = exact_role_owners
        if len(exact_role_owners) > 1:
            conflicts.add("exact source 有多個 member owner。")

    ignored = frozenset(str(value) for value in ignored_manual_subjects)
    pending, pending_support = _pending_subjects(result, normalized_role, handles, ignored)
    supporting.update(pending_support)
    if pending:
        conflicts.add("exact source 已有 pending／requires-review manual decision。")

    for excluded in result.excluded_sources:
        excluded_handles = normalize_source_handles(excluded.source_handles)
        overlap = target_set.intersection(excluded_handles)
        if not overlap:
            continue
        if excluded.role != normalized_role or excluded_handles != handles:
            conflicts.add("target source 與 excluded source 發生跨角色或部分重疊。")
        else:
            conflicts.add("來源目前已排除，請先復原此來源。")

    if normalized_role == "waler":
        conflicts.update(_waler_lineage_conflicts(result, handles, waler_subject))

    # Catalogue and raw geometry can describe provenance, but never own the
    # engineering subject or select a winner.
    catalogue_rows = tuple(
        member for catalogue_role, member in result.source_member_catalogue
        if catalogue_role == normalized_role
        and normalize_source_handles(getattr(member, "source_handles", ())) == handles
    )
    if catalogue_rows:
        supporting.add(f"source_catalogue_rows:{len(catalogue_rows)}")
    geometry_handles = {
        str(item.source_handle).strip().upper()
        for item in result.source_geometry
        if item.role == normalized_role and str(item.source_handle).strip().upper() in target_set
    }
    if geometry_handles:
        supporting.add(f"source_geometry_handles:{'|'.join(sorted(geometry_handles))}")

    if conflicts:
        mode = "reject"
        target_member_id = ""
    elif len(selected) == 1:
        mode = "update"
        target_member_id = selected[0].member_id
    elif exact_role_owners:
        mode = "reject"
        target_member_id = ""
        conflicts.add("exact source owner 無法唯一定位。")
    else:
        mode = "create"
        target_member_id = ""

    root = canonical_source_identity(normalized_role, handles)
    normalized_conflicts = tuple(sorted(conflicts))
    normalized_supporting = tuple(sorted(supporting))
    signature = _stable_signature({
        "role": normalized_role,
        "source": handles,
        "mode": mode,
        "owners": [
            (owner.role, owner.source_handles, owner.member_id, owner.subject_identity, owner.kind)
            for owner in sorted(owners)
        ],
        "target_member_id": target_member_id,
        "supporting": normalized_supporting,
        "conflicts": normalized_conflicts,
    })
    return SourceRepairOccupancy(
        normalized_role,
        handles,
        root,
        mode,
        tuple(sorted(owners)),
        target_member_id,
        normalized_supporting,
        normalized_conflicts,
        signature,
    )


def build_source_engineering_line_target(
    result: DXFImportResult,
    role: str,
    source_handles: Sequence[str],
    *,
    base_revision: int,
    member_id: str = "",
    waler_subject: WalerSubjectKey | None = None,
    ignored_manual_subjects: Iterable[str] = (),
) -> SourceEngineeringLineRepairTarget:
    occupancy = resolve_source_repair_occupancy(
        result,
        role,
        source_handles,
        requested_member_id=member_id,
        waler_subject=waler_subject,
        ignored_manual_subjects=ignored_manual_subjects,
    )
    if not occupancy.eligible:
        raise DXFImportError(occupancy.reason or "來源工程線修補 target occupancy 無效。")
    return SourceEngineeringLineRepairTarget(
        role=occupancy.role,
        source_handles=occupancy.source_handles,
        member_id=occupancy.target_member_id,
        waler_subject=waler_subject,
        base_revision=base_revision,
        source_fingerprint=result.source_fingerprint,
        occupancy_signature=occupancy.signature,
    )


def resolve_source_engineering_line_baseline(
    result: DXFImportResult,
    target: SourceEngineeringLineRepairTarget,
) -> SourceEngineeringLineBaseline:
    """Resolve provenance without treating raw geometry as factory authority."""

    if result.source_fingerprint.strip().upper() != target.source_fingerprint:
        raise DXFImportError("DXF 來源已變更，請重新指定 CAD 工程線。")
    target_handles = frozenset(target.source_handles)
    geometry = tuple(
        item for item in result.source_geometry
        if item.role == target.role
        and str(item.source_handle).strip().upper() in target_handles
    )
    layers = tuple(sorted({item.source_layer for item in geometry if item.source_layer}))
    entity_types = tuple(sorted({
        item.source_entity_type for item in geometry if item.source_entity_type
    }))
    return SourceEngineeringLineBaseline(
        role=target.role,
        source_handles=target.source_handles,
        root_identity=target.root_identity,
        source_layer="|".join(layers),
        source_entity_types=entity_types,
        source_fingerprint=target.source_fingerprint,
        base_revision=target.base_revision,
        occupancy_signature=target.occupancy_signature,
    )


def _allocate_member_id(result: DXFImportResult, role: str) -> str:
    prefix = {"waler": "W", "strut": "S", "brace": "B"}[role]
    used = {
        str(member.id)
        for collection in (
            result.walers, result.struts, result.braces, result.columns,
            result.beams, result.corner_braces,
        )
        for member in collection
    }
    number = 1
    while f"{prefix}{number}" in used:
        number += 1
    return f"{prefix}{number}"


def _validate_manual_line(
    start: tuple[float, float],
    end: tuple[float, float],
    tolerances: GeometryTolerances,
) -> tuple[tuple[float, float], tuple[float, float]]:
    try:
        normalized_start = float(start[0]), float(start[1])
        normalized_end = float(end[0]), float(end[1])
    except (IndexError, TypeError, ValueError) as exc:
        raise DXFImportError("CAD 工程線座標無效。") from exc
    if not all(math.isfinite(value) for point in (normalized_start, normalized_end) for value in point):
        raise DXFImportError("CAD 工程線座標必須是有限數值。")
    if math.dist(normalized_start, normalized_end) < tolerances.minimum_component_length_mm:
        raise DXFImportError("CAD 工程線長度小於既有最小構件長度。")
    return normalized_start, normalized_end


def _manual_member(
    baseline: SourceEngineeringLineBaseline,
    identifier: str,
    start: tuple[float, float],
    end: tuple[float, float],
) -> Waler | Strut | Brace:
    common = dict(
        id=identifier,
        start=start,
        end=end,
        source_layer=baseline.source_layer,
        source_handles=baseline.source_handles,
        source_entity_types=baseline.source_entity_types,
        recognition_method="manual_source_engineering_line",
        centerline_computed=True,
        source_width=0.0,
        confidence=1.0,
        world_start=start,
        world_end=end,
        local_start=start,
        local_end=end,
        selection_source="cad_manual",
        source_width_state="unknown",
    )
    if baseline.role == "waler":
        return Waler(
            **{
                **common,
                "recognition_method": "manual_source_baseline",
                "centerline_computed": False,
            },
            material_spec="",
            material_spec_source="",
            contact_face_state="formal",
            engineering_line_authority="manual_repair",
        )
    if baseline.role == "strut":
        return Strut(
            **common,
            from_waler="",
            to_waler="",
            material_spec="",
            material_spec_source="",
            source_axis_supported=True,
            terminal_topology_authoritative=False,
            terminal_topology=(),
        )
    return Brace(**common, from_waler="", to_waler="")


def _replace_member_geometry(
    member: Waler | Strut | Brace,
    start: tuple[float, float],
    end: tuple[float, float],
) -> Waler | Strut | Brace:
    changes = dict(
        start=start,
        end=end,
        world_start=start,
        world_end=end,
        local_start=start,
        local_end=end,
        recognition_method="manual_source_engineering_line",
        centerline_computed=True,
        confidence=1.0,
        line_candidates=(),
        selected_candidate_id="",
        candidate_points=(),
        recommended_start_point_id="",
        recommended_end_point_id="",
        selected_start_point_id="",
        selected_end_point_id="",
        selection_source="cad_manual",
    )
    if isinstance(member, Waler):
        return replace(
            member,
            **changes,
            contact_face_state="formal",
            engineering_line_authority="manual_repair",
        )
    if isinstance(member, Strut):
        return replace(
            member,
            **changes,
            from_waler="",
            to_waler="",
            beam_positions=(),
            column_positions=(),
            associated_columns=(),
            associated_beams=(),
            from_brace_to_waler_start_len=0.0,
            from_brace_to_waler_end_len=0.0,
            to_brace_to_waler_start_len=0.0,
            to_brace_to_waler_end_len=0.0,
            terminal_topology_authoritative=False,
            terminal_topology=(),
        )
    return replace(member, **changes, from_waler="", to_waler="")


def _has_active_elevation(result: DXFImportResult, baseline: SourceEngineeringLineBaseline) -> bool:
    context = result.elevation_context
    if context is None:
        return False
    bindings = dict(getattr(context, "source_bindings", ()))
    owner = bindings.get(baseline.root_identity, baseline.root_identity)
    records = tuple(record for record in getattr(context, "records", ()) if record.identity == owner)
    return len(records) == 1 and (
        records[0].role == baseline.role
        and records[0].source_identity == baseline.root_identity
        and records[0].status == "active"
        and bool(str(records[0].group).strip())
    )


def _with_minimum_review_blocker(
    result: DXFImportResult,
    baseline: SourceEngineeringLineBaseline,
    member_id: str,
) -> DXFImportResult:
    if _has_active_elevation(result, baseline):
        return result
    if any(
        message.code == "ELEVATION_RELATION_REQUIRES_REVIEW"
        and message.role == baseline.role
        and normalize_source_handles(message.source_handles) == baseline.source_handles
        for message in result.messages
    ):
        return result
    message = ValidationMessage(
        "error",
        "ELEVATION_RELATION_REQUIRES_REVIEW",
        "此構件尚未取得可用高程，請先在 Review 完成高程設定。",
        baseline.role,
        baseline.source_handles,
        (member_id,),
    )
    return replace(result, messages=(*result.messages, message))


def stage_source_engineering_line_member(
    result: DXFImportResult,
    target: SourceEngineeringLineRepairTarget,
    world_start: tuple[float, float],
    world_end: tuple[float, float],
    tolerances: GeometryTolerances,
    *,
    ignored_manual_subjects: Iterable[str] = (),
) -> tuple[DXFImportResult, Waler | Strut | Brace]:
    """Create or update one staged Review member through one role dispatch."""

    occupancy = resolve_source_repair_occupancy(
        result,
        target.role,
        target.source_handles,
        requested_member_id=target.member_id,
        waler_subject=target.waler_subject,
        ignored_manual_subjects=ignored_manual_subjects,
    )
    if occupancy.signature != target.occupancy_signature or not occupancy.eligible:
        raise DXFImportError("來源工程線 target occupancy 已變更，請重新指定。")
    baseline = resolve_source_engineering_line_baseline(result, target)
    start, end = _validate_manual_line(world_start, world_end, tolerances)
    collection_name = {"waler": "walers", "strut": "struts", "brace": "braces"}[target.role]
    collection = tuple(getattr(result, collection_name))
    if occupancy.mode == "create":
        member = _manual_member(
            baseline,
            _allocate_member_id(result, target.role),
            start,
            end,
        )
        updated_collection = (*collection, member)
    else:
        matches = tuple(member for member in collection if str(member.id) == occupancy.target_member_id)
        if len(matches) != 1:
            raise DXFImportError("找不到唯一的 existing source repair member。")
        member = _replace_member_geometry(matches[0], start, end)
        updated_collection = tuple(member if item is matches[0] else item for item in collection)
    staged = replace(result, **{collection_name: updated_collection})
    return _with_minimum_review_blocker(staged, baseline, member.id), member


def rebuild_source_engineering_line_member(
    result: DXFImportResult,
    target: SourceEngineeringLineRepairTarget,
    world_start: tuple[float, float],
    world_end: tuple[float, float],
    tolerances: GeometryTolerances,
    *,
    ignored_manual_subjects: Iterable[str] = (),
) -> tuple[DXFImportResult, Waler | Strut | Brace]:
    """Stage one member and run the established complete CAD-line rebuild."""

    from .candidate_points import set_cad_engineering_line
    from .source_repair_diagnostics import replace_source_geometry_diagnostics

    prepared = replace_source_geometry_diagnostics(
        result, target.role, target.source_handles,
    )
    staged, member = stage_source_engineering_line_member(
        prepared,
        target,
        world_start,
        world_end,
        tolerances,
        ignored_manual_subjects=ignored_manual_subjects,
    )
    if target.role == "waler":
        # Waler lines are contact faces.  Keep the common target/occupancy
        # transaction, but use the established formalization rebuild so its
        # terminal producer assessment also disposes superseded Strut/Brace
        # finalization diagnostics during replay.
        from .waler_engineering_line_repair import formalize_waler_engineering_line

        rebuilt = formalize_waler_engineering_line(
            staged,
            target.source_handles,
            world_start,
            world_end,
            input_kind="cad_manual",
            tolerances=tolerances,
            subject_key=target.waler_subject,
        )
    else:
        rebuilt = set_cad_engineering_line(
            staged,
            member.id,
            world_start,
            world_end,
            tolerances,
            allow_current_blockers=True,
        )
    current = next(
        item
        for item in _role_collection(rebuilt, target.role)
        if item.id == member.id
    )
    return rebuilt, current


__all__ = [
    "SOURCE_ENGINEERING_LINE_ROLES",
    "SourceEngineeringLineRepairTarget",
    "SourceEngineeringLineBaseline",
    "SourceRepairOccupancy",
    "SourceRepairOwner",
    "build_source_engineering_line_target",
    "resolve_source_repair_occupancy",
    "resolve_source_engineering_line_baseline",
    "rebuild_source_engineering_line_member",
    "stage_source_engineering_line_member",
]
