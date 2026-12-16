"""Pure DXF source-exclusion identity, safety and manual-input replay helpers."""

from __future__ import annotations

from .waler_identity import WalerSubjectKey

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
import hashlib
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

from .geometry import _distance
from .models import (
    Beam,
    Brace,
    CornerBrace,
    CornerBraceRepairProvenance,
    CornerBraceRepairReference,
    CornerBraceRepairSubjectKey,
    CoordinateSystem,
    DXFImportError,
    DXFImportResult,
    ExcludedSource,
    GeometryTolerances,
    ReviewItem,
    SourceManualOverride,
    Strut,
    ValidationMessage,
    Waler,
    apply_coordinate_system,
)


_COLLECTIONS = (
    ("waler", "walers"),
    ("strut", "struts"),
    ("brace", "braces"),
    ("column", "columns"),
    ("beam", "beams"),
    ("corner_brace", "corner_braces"),
)
_MANUAL_GEOMETRY_SOURCES = {"manual_candidate_points", "cad_manual"}


def normalize_source_handles(values: Sequence[Any] | Any) -> tuple[str, ...]:
    """Canonicalize DXF handles for identity, equality and persistence."""

    if isinstance(values, (str, bytes)):
        values = (values,)
    if not isinstance(values, Sequence):
        return ()
    return tuple(
        sorted(
            {
                str(value).strip().upper()
                for value in values
                if str(value).strip()
            }
        )
    )


def canonical_source_identity(role: Any, source_handles: Sequence[Any]) -> str:
    normalized_role = str(role or "").strip().lower()
    return f"{normalized_role}:{'|'.join(normalize_source_handles(source_handles))}"


def source_file_fingerprint(file_path: str | Path) -> str:
    """Return one SHA-256 scope for all exclusions belonging to a DXF file."""

    digest = hashlib.sha256()
    with Path(file_path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _normalized_strings(values: Any, *, upper: bool = False) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        values = (values,)
    if not isinstance(values, Sequence):
        return ()
    normalized = {
        (str(value).strip().upper() if upper else str(value).strip())
        for value in values
        if str(value).strip()
    }
    return tuple(sorted(normalized))


def _point(value: Any) -> tuple[float, float] | None:
    if (
        not isinstance(value, Sequence)
        or isinstance(value, (str, bytes))
        or len(value) < 2
    ):
        return None
    try:
        point = float(value[0]), float(value[1])
    except (TypeError, ValueError):
        return None
    return point if all(math.isfinite(number) for number in point) else None


def _optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _repair_subject_key_from_mapping(
    value: Mapping[str, Any] | None,
) -> CornerBraceRepairSubjectKey | None:
    if not isinstance(value, Mapping):
        return None
    handles = normalize_source_handles(value.get("source_handles", ()))
    target_kind = str(value.get("target_kind", "") or "").strip().lower()
    base_geometry_key = str(value.get("base_geometry_key", "") or "").strip()
    if not handles or target_kind not in {"recognized", "unresolved"} or not base_geometry_key:
        return None
    return CornerBraceRepairSubjectKey(
        source_fingerprint=str(value.get("source_fingerprint", "") or ""),
        source_handles=handles,
        target_kind=target_kind,
        base_geometry_key=base_geometry_key,
    )


def _repair_reference_from_mapping(
    value: Mapping[str, Any] | None,
) -> CornerBraceRepairReference | None:
    if not isinstance(value, Mapping):
        return None
    key = _repair_subject_key_from_mapping(value.get("subject_key"))
    member_id = str(value.get("member_id", "") or "").strip()
    reference_class = str(value.get("reference_class", "") or "").strip()
    if key is None or not member_id or reference_class not in {
        "automatic_primary",
        "manual_repaired_secondary",
    }:
        return None
    return CornerBraceRepairReference(key, member_id, reference_class)


def _repair_provenance_from_mapping(
    value: Mapping[str, Any] | None,
) -> CornerBraceRepairProvenance | None:
    if not isinstance(value, Mapping):
        return None
    key = _repair_subject_key_from_mapping(value.get("subject_key"))
    start = _point(value.get("adopted_world_start"))
    end = _point(value.get("adopted_world_end"))
    primary_raw = value.get("automatic_primary_references", ())
    secondary_raw = value.get("manual_secondary_references", ())
    if (
        key is None
        or start is None
        or end is None
        or not isinstance(primary_raw, Sequence)
        or isinstance(primary_raw, (str, bytes))
        or not isinstance(secondary_raw, Sequence)
        or isinstance(secondary_raw, (str, bytes))
    ):
        return None
    primary = tuple(
        reference
        for raw in primary_raw
        if (reference := _repair_reference_from_mapping(raw)) is not None
    )
    secondary = tuple(
        reference
        for raw in secondary_raw
        if (reference := _repair_reference_from_mapping(raw)) is not None
    )
    selection_mode = str(
        value.get("selection_mode", "reference_template")
        or "reference_template"
    ).strip()
    body_signature = str(value.get("body_signature", "") or "").strip()
    if (
        len(primary) != len(primary_raw)
        or len(secondary) != len(secondary_raw)
    ):
        return None
    waler_identity = str(value.get("target_waler_identity", "") or "").strip()
    strut_identity = str(value.get("target_strut_identity", "") or "").strip()
    if not waler_identity or not strut_identity:
        return None
    template_keys = (
        "selected_template_reference",
        "transfer_mode",
        "reference_waler_offset_mm",
        "reference_strut_station_mm",
    )
    present_template_keys = tuple(key for key in template_keys if key in value)
    if len(present_template_keys) == len(template_keys) and all(
        value.get(key) is None or value.get(key) == ""
        for key in template_keys
    ):
        # ``asdict`` materializes optional dataclass fields.  Treat an
        # all-empty group as the original legacy-v2 absence, while any
        # partial/non-empty group remains fail-safe invalid below.
        present_template_keys = ()
    selected_template = None
    transfer_mode = ""
    waler_offset = None
    strut_station = None
    if selection_mode == "body_relationship_selection":
        selected_template = None
        transfer_mode = "body_relationship_selection"
        waler_offset = _optional_float(value.get("reference_waler_offset_mm"))
        strut_station = _optional_float(value.get("reference_strut_station_mm"))
        if (
            not body_signature
            or primary
            or secondary
            or waler_offset is None
            or strut_station is None
        ):
            return None
    elif present_template_keys:
        if len(present_template_keys) != len(template_keys):
            return None
        selected_template = _repair_reference_from_mapping(
            value.get("selected_template_reference")
        )
        transfer_mode = str(value.get("transfer_mode", "") or "").strip()
        waler_offset = _optional_float(value.get("reference_waler_offset_mm"))
        strut_station = _optional_float(value.get("reference_strut_station_mm"))
        if (
            selected_template is None
            or selected_template.reference_class != "automatic_primary"
            or selected_template not in primary
            or transfer_mode not in {"same_side", "mirrored"}
            or waler_offset is None
            or strut_station is None
            or waler_offset < 0.0
            or strut_station < 0.0
        ):
            return None
    elif not primary:
        return None
    return CornerBraceRepairProvenance(
        subject_key=key,
        adopted_world_start=start,
        adopted_world_end=end,
        target_waler_identity=waler_identity,
        target_strut_identity=strut_identity,
        automatic_primary_references=primary,
        manual_secondary_references=secondary,
        selected_template_reference=selected_template,
        transfer_mode=transfer_mode,
        reference_waler_offset_mm=waler_offset,
        reference_strut_station_mm=strut_station,
        preferred_display_id=str(value.get("preferred_display_id", "") or "").strip(),
        selection_source=str(
            value.get("selection_source", "corner_brace_repair")
            or "corner_brace_repair"
        ).strip(),
        evidence_signature=str(value.get("evidence_signature", "") or "").strip(),
        selection_mode=selection_mode,
        body_signature=body_signature,
    )


def manual_override_from_mapping(
    value: Mapping[str, Any] | None,
) -> SourceManualOverride | None:
    if not isinstance(value, Mapping):
        return None
    role = str(value.get("role", "") or "").strip().lower()
    handles = normalize_source_handles(value.get("source_handles", ()))
    if not role or not handles:
        return None
    subject = value.get("waler_subject")
    if subject is not None:
        if not isinstance(subject, Mapping):
            raise ValueError("Invalid Waler manual-input subject")
        try:
            subject = WalerSubjectKey(**subject)
        except TypeError as exc:
            raise ValueError("Invalid Waler manual-input subject") from exc
    selection_source = str(
        value.get("geometry_selection_source", "") or ""
    ).strip()
    coordinate_space = str(
        value.get("geometry_coordinate_space", "") or ""
    ).strip()
    if role != "brace" or coordinate_space != "baseline_wcs":
        coordinate_space = ""
    world_start = _point(value.get("world_start"))
    world_end = _point(value.get("world_end"))
    if selection_source not in _MANUAL_GEOMETRY_SOURCES:
        selection_source = ""
        coordinate_space = ""
        world_start = world_end = None
    elif world_start is None or world_end is None:
        selection_source = ""
        coordinate_space = ""
        world_start = world_end = None
    canonical_present = "source_engineering_line_adopted" in value
    canonical_raw = value.get("source_engineering_line_adopted")
    # SourceManualOverride also carries unrelated CornerBrace decisions.  A
    # dataclass/asdict round trip of those pre-existing rows contains the new
    # optional field as None even though no source-line decision exists.  Treat
    # that representation like an absent field only outside the three roles
    # governed by the canonical intent contract; Waler/Strut/Brace remain
    # strict and accept an explicitly present value only when it is boolean.
    if canonical_present and canonical_raw is None and role not in {"waler", "strut", "brace"}:
        canonical_present = False
    if canonical_present and type(canonical_raw) is not bool:
        return None
    legacy_present = "waler_engineering_line_formalized" in value
    legacy_raw = value.get("waler_engineering_line_formalized", False)
    if legacy_present and type(legacy_raw) is not bool:
        return None
    if canonical_present and role == "waler" and legacy_present and canonical_raw != legacy_raw:
        return None
    adopted = canonical_raw if canonical_present else (
        True if legacy_raw and role == "waler" else None
    )
    if adopted is True and (
        role not in {"waler", "strut", "brace"}
        or selection_source not in _MANUAL_GEOMETRY_SOURCES
        or world_start is None
        or world_end is None
    ):
        if canonical_present:
            return None
        adopted = None
    formalized = bool(adopted is True and role == "waler")
    return SourceManualOverride(
        role=role,
        source_handles=handles,
        display_id=str(value.get("display_id", "") or "").strip(),
        has_material_spec=bool(value.get("has_material_spec", False)),
        material_spec=str(value.get("material_spec", "") or "").strip(),
        waler_subject=subject,
        geometry_selection_source=selection_source,
        geometry_coordinate_space=coordinate_space,
        world_start=world_start,
        world_end=world_end,
        waler_engineering_line_formalized=formalized,
        source_engineering_line_adopted=adopted,
        has_waler_contact_input=bool(
            value.get("has_waler_contact_input", False)
        ),
        original_backfill_mm=_optional_float(value.get("original_backfill_mm")),
        adopted_backfill_mm=_optional_float(value.get("adopted_backfill_mm")),
        original_waler_width_mm=_optional_float(
            value.get("original_waler_width_mm")
        ),
        adopted_waler_width_mm=_optional_float(
            value.get("adopted_waler_width_mm")
        ),
        corner_brace_repair=_repair_provenance_from_mapping(
            value.get("corner_brace_repair")
        ),
    )


def manual_override_to_mapping(override: SourceManualOverride) -> dict[str, Any]:
    """Serialize only the canonical source-adoption authority."""

    row = asdict(override)
    adopted = override.source_engineering_line_adopted
    if adopted is None and (
        override.role == "waler"
        and override.waler_engineering_line_formalized
        and override.geometry_selection_source in _MANUAL_GEOMETRY_SOURCES
        and override.world_start is not None
        and override.world_end is not None
    ):
        adopted = True
    row.pop("waler_engineering_line_formalized", None)
    if adopted is None:
        row.pop("source_engineering_line_adopted", None)
    else:
        row["source_engineering_line_adopted"] = adopted
    return row


def excluded_source_to_mapping(source: ExcludedSource) -> dict[str, Any]:
    """Serialize an exclusion through the same manual-override contract."""

    row = asdict(source)
    if source.manual_override is not None:
        row["manual_override"] = manual_override_to_mapping(source.manual_override)
    return row


def excluded_source_from_mapping(
    value: Mapping[str, Any] | ExcludedSource,
) -> ExcludedSource | None:
    if isinstance(value, ExcludedSource):
        return value if value.role and value.source_handles else None
    if not isinstance(value, Mapping):
        return None
    role = str(value.get("role", "") or "").strip().lower()
    handles = normalize_source_handles(value.get("source_handles", ()))
    if not role or not handles:
        return None
    return ExcludedSource(
        role=role,
        source_handles=handles,
        source_layers=_normalized_strings(value.get("source_layers", ())),
        source_entity_types=_normalized_strings(
            value.get("source_entity_types", ()),
            upper=True,
        ),
        display_id_when_excluded=str(
            value.get("display_id_when_excluded", "") or ""
        ).strip(),
        reason=str(value.get("reason", "user_excluded") or "user_excluded"),
        manual_override=manual_override_from_mapping(value.get("manual_override")),
    )


def normalize_excluded_sources(
    values: Sequence[ExcludedSource | Mapping[str, Any]] | Any,
) -> tuple[ExcludedSource, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        return ()
    normalized: dict[str, ExcludedSource] = {}
    for value in values:
        item = excluded_source_from_mapping(value)
        if item is not None:
            normalized.setdefault(item.identity, item)
    return tuple(normalized[key] for key in sorted(normalized))


@dataclass(frozen=True)
class ExclusionRestoreDecision:
    excluded_sources: tuple[ExcludedSource, ...]
    fingerprint_mismatch: bool = False


def exclusions_from_review_state(
    state: Mapping[str, Any] | None,
    current_fingerprint: str,
) -> ExclusionRestoreDecision:
    if not isinstance(state, Mapping):
        return ExclusionRestoreDecision(())
    exclusions = normalize_excluded_sources(state.get("excluded_sources", ()))
    if not exclusions:
        return ExclusionRestoreDecision(())
    saved_fingerprint = str(state.get("source_fingerprint", "") or "").strip().upper()
    current = str(current_fingerprint or "").strip().upper()
    if not saved_fingerprint or saved_fingerprint != current:
        return ExclusionRestoreDecision((), fingerprint_mismatch=True)
    return ExclusionRestoreDecision(exclusions)


def review_state_matches_source(
    state: Mapping[str, Any] | None,
    current_fingerprint: str,
    current_path: str | Path,
) -> bool:
    """Use fingerprint when available, with the old path rule for legacy state."""

    if not isinstance(state, Mapping):
        return False
    saved_fingerprint = str(state.get("source_fingerprint", "") or "").strip().upper()
    current = str(current_fingerprint or "").strip().upper()
    if saved_fingerprint:
        return bool(current and saved_fingerprint == current)
    saved_path = str(state.get("source_path", "") or "").strip()
    if not saved_path:
        return False
    try:
        return Path(saved_path).resolve() == Path(current_path).resolve()
    except (OSError, ValueError):
        return saved_path == str(current_path)


@dataclass(frozen=True)
class SharedHandleConflict:
    handle: str
    owner_keys: tuple[str, ...]
    owner_labels: tuple[str, ...]


def shared_handle_conflicts(
    selected: ReviewItem,
    review_items: Sequence[ReviewItem],
    result: DXFImportResult | None = None,
) -> tuple[SharedHandleConflict, ...]:
    """Find other active Review objects that own any selected source handle."""

    selected_handles = set(normalize_source_handles(selected.source_handles))
    if not selected_handles:
        return ()
    owners: dict[str, dict[str, ReviewItem]] = defaultdict(dict)
    for item in review_items:
        if item.status not in {"recognized", "unresolved"}:
            continue
        for handle in normalize_source_handles(item.source_handles):
            if handle in selected_handles:
                owners[handle][item.key] = item

    beam_assemblies = {
        member.id: member.joist_assembly_key
        for member in (result.beams if result is not None else ())
        if member.joist_assembly_key
    }

    def paired_siblings(first: ReviewItem, second: ReviewItem) -> bool:
        if first.role == second.role == "waler" and result is not None:
            from .waler_identity import waler_subject_identity
            members = {member.id: member for member in result.walers}
            first_member, second_member = members.get(first.member_id), members.get(second.member_id)
            if (first_member is not None and second_member is not None
                    and first_member.double_waler is not None and second_member.double_waler is not None
                    and first_member.double_waler.assembly_key == second_member.double_waler.assembly_key
                    and {first_member.double_waler.slot, second_member.double_waler.slot} == {0, 1}
                    and first.split_subject == first_member.split_subject
                    and second.split_subject == second_member.split_subject):
                return True
            return bool(first.split_subject is not None and second.split_subject is not None
                and first_member is not None and second_member is not None
                and first_member.split_subject == first.split_subject and second_member.split_subject == second.split_subject
                and first.split_subject.root_source_key == second.split_subject.root_source_key
                and all(operation.status == "active" and operation.source_fingerprint == result.source_fingerprint
                        for operation in result.waler_splits.operations
                        if operation.root_source_key == first.split_subject.root_source_key)
                and waler_subject_identity(first) in result.waler_splits.active_subjects
                and waler_subject_identity(second) in result.waler_splits.active_subjects)
        if (
            first.status != "recognized"
            or second.status != "recognized"
            or first.role != "beam"
            or second.role != "beam"
            or first.member_id is None
            or second.member_id is None
        ):
            return False
        first_assembly = beam_assemblies.get(first.member_id, "")
        return bool(
            first_assembly
            and first_assembly == beam_assemblies.get(second.member_id, "")
        )
    conflicts = []
    for handle in sorted(selected_handles):
        others = {
            key: item for key, item in owners.get(handle, {}).items()
            if key != selected.key
            and not paired_siblings(selected, item)
        }
        if not others:
            continue
        conflicts.append(
            SharedHandleConflict(
                handle,
                tuple(sorted(others)),
                tuple(
                    sorted(
                        f"{item.display_id} ({item.role})"
                        for item in others.values()
                    )
                ),
            )
        )
    return tuple(conflicts)


def _member_role(member: Any) -> str:
    if isinstance(member, Waler):
        return "waler"
    if isinstance(member, Strut):
        return "strut"
    if isinstance(member, Brace):
        return "brace"
    if isinstance(member, Beam):
        return "beam"
    name = type(member).__name__.lower()
    return "corner_brace" if name == "cornerbrace" else "column"


def _all_members(result: DXFImportResult) -> tuple[Any, ...]:
    return tuple(
        member
        for _role, collection in _COLLECTIONS
        for member in getattr(result, collection)
    )


def _contact_input_is_manual(member: Any, review: Any) -> bool:
    if not isinstance(member, Waler) or review is None:
        return False
    if member.selection_source == "waler_contact_adjustment":
        return True
    displacement = review.contact_displacement
    return displacement is not None and abs(displacement) > 1e-9


# Identity of the CAD manual line candidate written by set_cad_engineering_line
# (candidate_points) and the Waler repair path (waler_engineering_line_repair).
CAD_MANUAL_LINE_ID = "cad_manual_line"
CAD_MANUAL_LINE_SOURCE = "cad_temp"


def capture_member_manual_override(
    result: DXFImportResult,
    member: Any,
) -> SourceManualOverride | None:
    role = _member_role(member)
    handles = normalize_source_handles(member.source_handles)
    if not handles:
        return None
    has_material = bool(
        isinstance(member, (Waler, Strut))
        and member.material_spec_source == "manual"
    )
    geometry_source = (
        member.selection_source
        if member.selection_source in _MANUAL_GEOMETRY_SOURCES
        else ""
    )
    formalized = bool(
        isinstance(member, Waler)
        and member.engineering_line_authority == "manual_repair"
        and member.contact_face_state == "formal"
        and geometry_source
    )
    source_adopted = bool(
        geometry_source
        and role in {"waler", "strut", "brace"}
        and (
            getattr(member, "recognition_method", "")
            == "manual_source_engineering_line"
            or formalized
        )
    )
    review = next(
        (
            item
            for item in result.waler_contact_reviews
            if isinstance(member, Waler) and item.waler_id == member.id
        ),
        None,
    )
    has_contact = _contact_input_is_manual(member, review)
    repair_provenance = (
        member.repair_provenance
        if isinstance(member, CornerBrace)
        else None
    )
    if not (
        has_material
        or geometry_source
        or formalized
        or has_contact
        or repair_provenance
    ):
        return None
    selected_line = next(
        (
            candidate
            for candidate in getattr(member, "line_candidates", ())
            if candidate.id == getattr(member, "selected_candidate_id", "")
        ),
        None,
    )
    # A connected Brace may own endpoints extended to the current Walers.
    # Persist the selected CAD line as the user's source-bound intent; the
    # extended endpoints are a derived connection result and are rebuilt.
    candidate_points = {
        point.id: point.world_point
        for point in getattr(member, "candidate_points", ())
    }
    selected_points = (
        candidate_points.get(getattr(member, "selected_start_point_id", "")),
        candidate_points.get(getattr(member, "selected_end_point_id", "")),
    )
    # Only a candidate line that is itself the CAD manual line carries the
    # user's endpoints; the Review apply path selects CAD candidate points and
    # leaves the previous (automatic) line candidate selected.
    if (geometry_source == "cad_manual" and selected_line is not None
            and (selected_line.id == CAD_MANUAL_LINE_ID or selected_line.source == CAD_MANUAL_LINE_SOURCE)):
        world_start, world_end = selected_line.world_start, selected_line.world_end
    elif geometry_source in {"cad_manual", "manual_candidate_points"} and all(selected_points):
        world_start, world_end = selected_points
    elif geometry_source:
        world_start, world_end = member.world_start or member.start, member.world_end or member.end
    else:
        world_start = world_end = None
    geometry_coordinate_space = ""
    if isinstance(member, Brace) and geometry_source:
        baseline = next(
            (
                item
                for item in result.brace_adjustment_baselines
                if item.brace_id == member.id
                and item.source_handles == normalize_source_handles(member.source_handles)
            ),
            None,
        )
        if baseline is not None:
            from .waler_contact_adjustment import (
                BraceRigidTranslationError,
                solve_brace_rigid_translation,
            )

            waler_by_id = {item.id: item for item in result.walers}
            review_by_id = {
                item.waler_id: item for item in result.waler_contact_reviews
            }
            try:
                distance_tolerance = max(
                    1e-6,
                    GeometryTolerances().beam_crossing_duplicate_tolerance_mm,
                )
                from_review = review_by_id[baseline.from_waler_id]
                to_review = review_by_id[baseline.to_waler_id]
                solved = solve_brace_rigid_translation(
                    baseline,
                    (
                        from_review.baseline_contact_start,
                        from_review.baseline_contact_end,
                    ),
                    (
                        to_review.baseline_contact_start,
                        to_review.baseline_contact_end,
                    ),
                    (
                        waler_by_id[baseline.from_waler_id].world_start,
                        waler_by_id[baseline.from_waler_id].world_end,
                    ),
                    (
                        waler_by_id[baseline.to_waler_id].world_start,
                        waler_by_id[baseline.to_waler_id].world_end,
                    ),
                )
                member_matches_baseline = (
                    _distance(solved.start, world_start) <= distance_tolerance
                    and _distance(solved.end, world_end) <= distance_tolerance
                )
                has_nonzero_displacement = any(
                    abs(review_by_id[waler_id].contact_displacement or 0.0)
                    > distance_tolerance
                    for waler_id in (
                        baseline.from_waler_id,
                        baseline.to_waler_id,
                    )
                )
            except (KeyError, BraceRigidTranslationError):
                member_matches_baseline = False
                has_nonzero_displacement = True
            if member_matches_baseline:
                world_start, world_end = baseline.start, baseline.end
                geometry_coordinate_space = "baseline_wcs"
            elif not has_nonzero_displacement:
                # Compatibility for callers that still commit a manual line
                # through the lower-level helper before any Waler adjustment.
                geometry_coordinate_space = "baseline_wcs"
    return SourceManualOverride(
        role=role,
        source_handles=handles,
        display_id=member.id,
        waler_subject=(member.split_subject if isinstance(member, Waler) and member.double_waler is not None else None),
        has_material_spec=has_material,
        material_spec=(member.material_spec if has_material else ""),
        geometry_selection_source=geometry_source,
        geometry_coordinate_space=geometry_coordinate_space,
        world_start=world_start,
        world_end=world_end,
        waler_engineering_line_formalized=formalized,
        source_engineering_line_adopted=(True if source_adopted else None),
        has_waler_contact_input=has_contact,
        original_backfill_mm=(review.original_backfill_mm if has_contact else None),
        adopted_backfill_mm=(review.adopted_backfill_mm if has_contact else None),
        original_waler_width_mm=(
            review.original_waler_width_mm if has_contact else None
        ),
        adopted_waler_width_mm=(
            review.adopted_waler_width_mm if has_contact else None
        ),
        corner_brace_repair=repair_provenance,
    )


def capture_manual_overrides(
    result: DXFImportResult,
) -> tuple[SourceManualOverride, ...]:
    active = tuple(
        override
        for member in _all_members(result)
        if not isinstance(member, Waler) or member.split_subject is None or member.double_waler is not None
        if (override := capture_member_manual_override(result, member)) is not None
    )
    merged = {}
    def key(override):
        repair = override.corner_brace_repair
        return (override.role, override.source_handles, repair.subject_key if repair else override.waler_subject)
    active_counts = Counter(key(override) for override in active)
    pending_counts = Counter(key(override) for override in result.pending_manual_overrides)
    ambiguous = {identity for identity, count in active_counts.items() if count > 1} | {
        identity for identity, count in pending_counts.items() if count > 1}
    collisions = []
    for override in (*result.pending_manual_overrides, *active):
        identity = key(override)
        if identity in ambiguous:
            collisions.append(override)
            continue
        previous = merged.get(identity)
        if previous is None:
            merged[identity] = override
            continue
        changes = {"display_id": override.display_id or previous.display_id}
        for enabled, fields in (
            (override.has_material_spec, ("has_material_spec", "material_spec")),
            (bool(override.geometry_selection_source), ("geometry_selection_source", "geometry_coordinate_space",
                                                       "world_start", "world_end", "waler_engineering_line_formalized",
                                                       "source_engineering_line_adopted")),
            (override.has_waler_contact_input, ("has_waler_contact_input", "original_backfill_mm",
                                               "adopted_backfill_mm", "original_waler_width_mm", "adopted_waler_width_mm")),
            (override.corner_brace_repair is not None, ("corner_brace_repair",)),
        ):
            if enabled:
                changes.update((field, getattr(override, field)) for field in fields)
        merged[identity] = replace(previous, **changes)
    return (*merged.values(), *collisions)


def resolve_pending_manual_input(
    result: DXFImportResult, role: str, handles: Sequence[str], *,
    geometry: bool = False, contact: bool = False,
    corner_subject: CornerBraceRepairSubjectKey | None = None,
    waler_subject: WalerSubjectKey | None = None,
) -> DXFImportResult:
    """Replace only the explicit input the user has successfully re-specified."""
    identity = canonical_source_identity(role, handles)
    pending = []
    for override in result.pending_manual_overrides:
        if (canonical_source_identity(override.role, override.source_handles) == identity
                and (role != "waler" or override.waler_subject == waler_subject)):
            changes = {}
            if geometry:
                changes.update(geometry_selection_source="", geometry_coordinate_space="",
                               world_start=None, world_end=None, waler_engineering_line_formalized=False,
                               source_engineering_line_adopted=None)
            if contact:
                changes.update(has_waler_contact_input=False, original_backfill_mm=None, adopted_backfill_mm=None,
                               original_waler_width_mm=None, adopted_waler_width_mm=None)
            if corner_subject is not None and override.corner_brace_repair is not None and override.corner_brace_repair.subject_key == corner_subject:
                changes["corner_brace_repair"] = None
            override = replace(override, **changes)
        if override.geometry_selection_source or override.has_waler_contact_input or override.corner_brace_repair:
            pending.append(override)
    # Geometry resolution cannot prove that an elevation relationship is now
    # valid.  The elevation rebuild owns removal of its own blocker.
    return replace(result, pending_manual_overrides=tuple(pending))


def excluded_source_from_review_item(
    item: ReviewItem,
    result: DXFImportResult,
) -> ExcludedSource:
    handles = normalize_source_handles(item.source_handles)
    if not item.role or not handles:
        raise DXFImportError("此項目沒有可安全識別的 DXF 來源，無法使用來源排除。")
    member = next(
        (candidate for candidate in _all_members(result) if candidate.id == item.member_id),
        None,
    )
    return ExcludedSource(
        role=item.role,
        source_handles=handles,
        source_layers=item.source_layers,
        source_entity_types=item.source_entity_types,
        display_id_when_excluded=("原來源 " + "／".join(handles) + "（全部切割段）"
                                 if item.split_subject is not None else item.display_id),
        reason="user_excluded",
        manual_override=(
            capture_member_manual_override(result, member)
            if member is not None and not (isinstance(member, Waler) and member.split_subject is not None)
            else None
        ),
    )


def _manual_override_from_saved_member(
    role: str,
    raw: Mapping[str, Any],
    waler_review: Mapping[str, Any] | None,
) -> SourceManualOverride | None:
    handles = normalize_source_handles(raw.get("source_handles", ()))
    if not handles:
        return None
    selection_source = str(raw.get("selection_source", "") or "").strip()
    geometry_source = (
        selection_source if selection_source in _MANUAL_GEOMETRY_SOURCES else ""
    )
    world_start = _point(raw.get("world_start")) if geometry_source else None
    world_end = _point(raw.get("world_end")) if geometry_source else None
    if world_start is None or world_end is None:
        geometry_source = ""
        world_start = world_end = None
    has_material = bool(
        role in {"waler", "strut"}
        and str(raw.get("material_spec_source", "") or "") == "manual"
    )
    has_contact = False
    contact_values: dict[str, float | None] = {}
    if role == "waler" and isinstance(waler_review, Mapping):
        contact_values = {
            key: _optional_float(waler_review.get(key))
            for key in (
                "original_backfill_mm",
                "adopted_backfill_mm",
                "original_waler_width_mm",
                "adopted_waler_width_mm",
            )
        }
        values = tuple(contact_values.values())
        displacement = None
        if all(value is not None for value in values):
            displacement = (
                contact_values["adopted_backfill_mm"]
                - contact_values["original_backfill_mm"]
                + contact_values["adopted_waler_width_mm"]
                - contact_values["original_waler_width_mm"]
            )
        has_contact = bool(
            selection_source == "waler_contact_adjustment"
            or (displacement is not None and abs(displacement) > 1e-9)
        )
    repair_provenance = (
        _repair_provenance_from_mapping(raw.get("repair_provenance"))
        if role == "corner_brace"
        else None
    )
    if not (has_material or geometry_source or has_contact or repair_provenance):
        return None
    return SourceManualOverride(
        role=role,
        source_handles=handles,
        display_id=str(raw.get("id", "") or ""),
        waler_subject=(WalerSubjectKey(**raw["split_subject"])
                       if role == "waler" and raw.get("double_waler") is not None
                       and isinstance(raw.get("split_subject"), Mapping) else None),
        has_material_spec=has_material,
        material_spec=str(raw.get("material_spec", "") or "").strip(),
        geometry_selection_source=geometry_source,
        world_start=world_start,
        world_end=world_end,
        has_waler_contact_input=has_contact,
        corner_brace_repair=repair_provenance,
        **contact_values,
    )


def manual_overrides_from_review_state(
    state: Mapping[str, Any] | None,
) -> tuple[SourceManualOverride, ...]:
    if not isinstance(state, Mapping):
        return ()
    if "manual_overrides" in state:
        raw_overrides = state.get("manual_overrides", ())
        if not isinstance(raw_overrides, Sequence) or isinstance(
            raw_overrides,
            (str, bytes),
        ):
            return ()
        return tuple(
            override
            for raw in raw_overrides
            if (override := manual_override_from_mapping(raw)) is not None
        )
    converted = state.get("converted")
    if not isinstance(converted, Mapping):
        return ()
    raw_reviews = state.get("waler_contact_reviews", ())
    review_by_id = {
        str(review.get("waler_id", "") or ""): review
        for review in raw_reviews
        if isinstance(review, Mapping)
    } if isinstance(raw_reviews, Sequence) and not isinstance(raw_reviews, (str, bytes)) else {}
    overrides = []
    for role, collection in _COLLECTIONS:
        raw_members = converted.get(collection, ())
        if not isinstance(raw_members, Sequence) or isinstance(raw_members, (str, bytes)):
            continue
        for raw in raw_members:
            if not isinstance(raw, Mapping):
                continue
            override = _manual_override_from_saved_member(
                role,
                raw,
                review_by_id.get(str(raw.get("id", "") or "")),
            )
            if override is not None:
                overrides.append(override)
    return tuple(overrides)


@dataclass(frozen=True)
class ManualReplayReport:
    preserved: tuple[str, ...] = ()
    needs_review: tuple[str, ...] = ()
    disabled: tuple[str, ...] = ()


@dataclass(frozen=True)
class _CornerBraceReplayDisposition:
    """Call-local outcome for the original input, never a persisted identity."""

    input: SourceManualOverride
    status: str
    reason: str
    resolved_target: str = ""


def _corner_replay_needs_review(override, dispositions: tuple[_CornerBraceReplayDisposition, ...]) -> bool:
    # These are the original immutable input objects from this invocation.
    # Labels and display IDs are deliberately absent from membership decisions.
    return any(item.input is override and item.status == "requires_review" for item in dispositions)


def _override_labels(override: SourceManualOverride) -> tuple[str, ...]:
    display = override.display_id or canonical_source_identity(
        override.role, override.source_handles
    )
    labels = []
    if override.has_material_spec:
        labels.append(f"{display} 材料規格")
    if override.geometry_selection_source:
        if override.waler_engineering_line_formalized:
            label = "人工正式工程線"
        else:
            label = "CAD 工程線" if override.geometry_selection_source == "cad_manual" else "STEP5 工程線"
        labels.append(f"{display} {label}")
    if override.has_waler_contact_input:
        labels.append(f"{display} Waler 背填／寬度")
    if override.corner_brace_repair is not None:
        labels.append(f"{display} CornerBrace repair")
    return tuple(labels)


def manual_override_labels(
    override: SourceManualOverride,
) -> tuple[str, ...]:
    """Expose the stable per-input labels used by replay reports."""

    return _override_labels(override)


def _unique_member_for_override(
    result: DXFImportResult,
    override: SourceManualOverride,
) -> Any | None:
    matches = [
        member
        for member in _all_members(result)
        if _member_role(member) == override.role
        and normalize_source_handles(member.source_handles) == override.source_handles
        and (override.waler_subject is None or getattr(member, "split_subject", None) == override.waler_subject)
    ]
    return matches[0] if len(matches) == 1 else None


def _saved_source_handles_present(result: DXFImportResult, source_handles: Sequence[str]) -> bool:
    """A saved exact source replays only when every handle exists in the current drawing.

    Existence must be proved by current drawing facts; a result without them
    cannot prove it, so the saved decision stays for review.
    """

    present = {str(item.source_handle).strip().upper() for item in result.source_geometry}
    present.update(str(item.handle).strip().upper() for item in result.entity_debug)
    for collection in ("walers", "struts", "braces", "columns", "beams", "corner_braces"):
        for member in getattr(result, collection, ()):
            present.update(normalize_source_handles(getattr(member, "source_handles", ())))
    for _role, member in result.source_member_catalogue:
        present.update(normalize_source_handles(getattr(member, "source_handles", ())))
    return set(normalize_source_handles(source_handles)) <= present


def replay_manual_overrides(
    result: DXFImportResult,
    overrides: Sequence[SourceManualOverride],
    *,
    material_specs: Sequence[Mapping[str, Any]] = (),
    tolerances: GeometryTolerances | None = None,
    review_confirmations: Mapping[str, str] | None = None,
    confirmation_coordinate_system: CoordinateSystem | None = None,
    _saved_result: DXFImportResult | None = None,
    _saved_views: tuple = (),
    _current_views: tuple = (),
    _operation=None,
) -> tuple[DXFImportResult, ManualReplayReport]:
    """Replay only explicit inputs; every relationship remains newly derived."""

    from .candidate_points import (
        add_cad_candidate_points,
        apply_candidate_point_selection,
        set_cad_engineering_line,
    )
    from .material_recognition import material_spec_options, set_member_material_spec
    from .waler_contact_adjustment import (
        apply_waler_contact_adjustment,
        initialize_waler_contact_review,
    )
    from .waler_engineering_line_repair import (
        formalize_waler_engineering_line,
    )

    tolerances = tolerances or GeometryTolerances()
    excluded_identities = {source.identity for source in result.excluded_sources}
    grouped: dict[str, list[SourceManualOverride]] = defaultdict(list)
    repair_overrides = tuple(
        override for override in overrides
        if override.corner_brace_repair is not None
    )
    for override in overrides:
        if override.corner_brace_repair is not None:
            continue
        grouped[override.subject_identity].append(override)
    usable = []
    preserved: list[str] = []
    needs_review: list[str] = []
    disabled: list[str] = []
    for identity, candidates in grouped.items():
        labels = tuple(label for item in candidates for label in _override_labels(item))
        if canonical_source_identity(candidates[0].role, candidates[0].source_handles) in excluded_identities:
            disabled.extend(labels)
        elif len(candidates) != 1:
            needs_review.extend(labels)
        else:
            usable.append(candidates[0])

    current = result

    def restore_saved_loose_waler(override: SourceManualOverride) -> DXFImportResult | None:
        """Restore explicit saved authority, never an automatic/UI placeholder.

        This narrow migration handles sources removed by the new LINE policy.
        Any split/overlapping recognized subject or changed source set stays pending.
        """
        if (override.role != "waler" or not override.waler_engineering_line_formalized
                or override.geometry_selection_source not in _MANUAL_GEOMETRY_SOURCES
                or override.world_start is None or override.world_end is None):
            return None
        handles = set(override.source_handles)
        if not handles or any(handles & set(member.source_handles) for member in current.walers):
            return None
        if any(other is not override and handles & set(other.source_handles)
               for other in usable if other.role == "waler"):
            return None
        if (not all(math.isfinite(value) for point in (override.world_start, override.world_end) for value in point)
                or _distance(override.world_start, override.world_end) < tolerances.minimum_component_length_mm):
            return None
        from .waler_source_repair import (
            resolve_waler_source_baseline,
            resolve_waler_source_occupancy,
            stage_waler_from_baseline,
        )
        occupancy = resolve_waler_source_occupancy(
            current,
            override.source_handles,
            ignored_manual_subjects=(override.subject_identity,),
        )
        if not occupancy.eligible_for_source_create:
            return None
        baseline = resolve_waler_source_baseline(
            current, override.source_handles,
        )
        if not baseline.eligible:
            return None
        staged, _member = stage_waler_from_baseline(current, baseline.require())
        return staged

    nonzero_adjusted_waler_ids: set[str] = set()
    for candidate in usable:
        if not candidate.has_waler_contact_input:
            continue
        member = _unique_member_for_override(current, candidate)
        values = (
            candidate.original_backfill_mm,
            candidate.adopted_backfill_mm,
            candidate.original_waler_width_mm,
            candidate.adopted_waler_width_mm,
        )
        if not isinstance(member, Waler) or any(value is None for value in values):
            continue
        try:
            displacement = (
                float(candidate.adopted_backfill_mm)
                - float(candidate.original_backfill_mm)
                + float(candidate.adopted_waler_width_mm)
                - float(candidate.original_waler_width_mm)
            )
        except (TypeError, ValueError):
            continue
        if abs(displacement) > max(
            1e-6,
            tolerances.beam_crossing_duplicate_tolerance_mm,
        ):
            nonzero_adjusted_waler_ids.add(member.id)

    def replay_geometry(override: SourceManualOverride) -> None:
        nonlocal current
        if not override.geometry_selection_source:
            return
        member = _unique_member_for_override(current, override)
        label = _override_labels(override)[
            1 if override.has_material_spec else 0
        ]
        if (
            override.source_engineering_line_adopted is True
            and bool(str(current.source_fingerprint).strip())
        ):
            if (override.world_start is None or override.world_end is None
                    or not _saved_source_handles_present(current, override.source_handles)):
                needs_review.append(label)
                return
            try:
                from .source_engineering_line_repair import (
                    build_source_engineering_line_target,
                    rebuild_source_engineering_line_member,
                )

                target = build_source_engineering_line_target(
                    current,
                    override.role,
                    override.source_handles,
                    base_revision=0,
                    member_id=(member.id if member is not None else ""),
                    waler_subject=override.waler_subject,
                    ignored_manual_subjects=(override.subject_identity,),
                )
                current, _member = rebuild_source_engineering_line_member(
                    current,
                    target,
                    override.world_start,
                    override.world_end,
                    tolerances,
                    ignored_manual_subjects=(override.subject_identity,),
                )
            except (DXFImportError, ValueError):
                needs_review.append(label)
                return
            preserved.append(label)
            return
        restored_input = restore_saved_loose_waler(override) if member is None else None
        geometry_input = restored_input or current
        if restored_input is not None:
            member = _unique_member_for_override(restored_input, override)
        if member is None or override.world_start is None or override.world_end is None:
            needs_review.append(label)
            return
        fresh_topology_recovery = bool(
            override.waler_engineering_line_formalized
            and isinstance(member, Waler)
            and member.contact_face_state == "formal"
            and member.engineering_line_authority == "automatic"
            and member.recognition_method == "waler_source_topology_recovery"
        )
        if (
            isinstance(member, Brace)
            and override.geometry_coordinate_space != "baseline_wcs"
            and bool(
                {member.from_waler, member.to_waler}
                & nonzero_adjusted_waler_ids
            )
        ):
            needs_review.append(label)
            return
        try:
            if override.waler_engineering_line_formalized:
                staged = formalize_waler_engineering_line(
                    geometry_input,
                    override.source_handles,
                    override.world_start,
                    override.world_end,
                    input_kind=override.geometry_selection_source,
                    tolerances=tolerances,
                    allow_automatic_replacement=True,
                )
            elif override.geometry_selection_source == "cad_manual":
                staged = set_cad_engineering_line(
                    current,
                    member.id,
                    override.world_start,
                    override.world_end,
                    tolerances,
                )
            else:
                staged, start_id, end_id = add_cad_candidate_points(
                    current,
                    member.id,
                    override.world_start,
                    override.world_end,
                    tolerances,
                )
                staged = apply_candidate_point_selection(
                    staged,
                    member.id,
                    start_id,
                    end_id,
                    tolerances,
                    selection_source="manual_candidate_points",
                )
        except (DXFImportError, ValueError):
            needs_review.append(label)
            return
        if restored_input is not None:
            # Dispose only the replaced loose-source automatic failure. Other
            # source/relationship errors retain the existing replay disposition.
            staged = replace(staged, messages=tuple(message for message in staged.messages if not (
                set(message.source_handles) and set(message.source_handles) <= set(override.source_handles)
                and (message.code.startswith("WALER_LOOSE_") or message.code == "WALER_RECOGNITION_FAILED")
            )))
        if fresh_topology_recovery:
            hint_code = "WALER_MANUAL_REPAIR_PRESERVED_AUTO_RECOGNIZABLE"
            hint = ValidationMessage(
                "info",
                hint_code,
                "此圍令現已可自動辨識；目前仍保留先前人工正式化結果。",
                "waler",
                override.source_handles,
            )
            staged = replace(
                staged,
                messages=tuple(
                    message
                    for message in staged.messages
                    if not (
                        message.code == hint_code
                        and normalize_source_handles(message.source_handles)
                        == override.source_handles
                    )
                )
                + (hint,),
            )
        current = staged
        preserved.append(label)

    # All manual geometry is replayed in baseline WCS before any dimension input.
    waler_geometry = [
        item for item in usable
        if item.role == "waler" and item.geometry_selection_source
    ]
    for override in waler_geometry:
        replay_geometry(override)

    for override in usable:
        if override.role != "waler":
            replay_geometry(override)

    if any(item.geometry_selection_source for item in usable):
        current = initialize_waler_contact_review(
            current,
            tolerances,
            rebuild_baselines=True,
        )

    for override in usable:
        if not override.has_waler_contact_input:
            continue
        member = _unique_member_for_override(current, override)
        label = next(
            text for text in _override_labels(override)
            if text.endswith("Waler 背填／寬度")
        )
        values = (
            override.original_backfill_mm,
            override.adopted_backfill_mm,
            override.original_waler_width_mm,
            override.adopted_waler_width_mm,
        )
        if not isinstance(member, Waler) or any(value is None for value in values):
            needs_review.append(label)
            continue
        try:
            staged = apply_waler_contact_adjustment(
                current,
                member.id,
                original_backfill_mm=override.original_backfill_mm,
                adopted_backfill_mm=override.adopted_backfill_mm,
                original_waler_width_mm=override.original_waler_width_mm,
                adopted_waler_width_mm=override.adopted_waler_width_mm,
                tolerances=tolerances,
            )
        except (DXFImportError, ValueError):
            needs_review.append(label)
            continue
        current = staged
        preserved.append(label)

    for override in usable:
        if not override.has_material_spec:
            continue
        member = _unique_member_for_override(current, override)
        label = _override_labels(override)[0]
        if not isinstance(member, (Waler, Strut)):
            needs_review.append(label)
            continue
        usage = "圍令" if isinstance(member, Waler) else "支撐"
        allowed = {
            value.casefold()
            for value in material_spec_options(material_specs, usage)
        }
        if (
            override.material_spec
            and allowed
            and override.material_spec.casefold() not in allowed
        ):
            needs_review.append(label)
            continue
        try:
            current = set_member_material_spec(
                current,
                member.id,
                override.material_spec,
            )
        except (DXFImportError, ValueError):
            needs_review.append(label)
            continue
        preserved.append(label)

    if repair_overrides:
        from .corner_brace_repair import (
            _resolve_saved_corner_brace_body,
            _resolve_saved_corner_brace_template,
            apply_corner_brace_repair,
            plan_corner_brace_repair,
            reconstruct_legacy_adopted_candidate,
            reconstruct_saved_template_candidate,
            repair_subject_key,
        )
        from .validation import build_problem_records, build_review_items

        corner_dispositions: list[_CornerBraceReplayDisposition] = []

        def disposition(override, status, reason, target=""):
            corner_dispositions.append(_CornerBraceReplayDisposition(override, status, reason, target))

        # The staged owner supplies both views. Never recreate raw/atomic
        # identity from a persisted payload or from display/computation IDs.
        mapped_bodies = ()
        template_inputs = Counter(override.corner_brace_repair.subject_key for override in repair_overrides
            if override.corner_brace_repair.selection_mode == "reference_template")
        if _operation is not None:
            mapped_bodies = tuple((override, _resolve_saved_corner_brace_body(
                    _saved_result, result, override.corner_brace_repair,
                    _saved_views=_saved_views, _current_views=_current_views, _operation=_operation,
                ) if _saved_result is not None
                    and override.corner_brace_repair.selection_mode == "body_relationship_selection"
                    else None) for override in repair_overrides)
            counts = Counter((override.subject_identity, mapped) for override, mapped in mapped_bodies
                             if mapped is not None)
            mapped_bodies = tuple((override, mapped if counts[(override.subject_identity, mapped)] == 1 else None)
                                  for override, mapped in mapped_bodies)

        pending = list(repair_overrides)
        coordinate_system = confirmation_coordinate_system or CoordinateSystem()
        while pending:
            made_progress = False
            deferred: list[SourceManualOverride] = []
            for override in pending:
                provenance = override.corner_brace_repair
                assert provenance is not None
                label = next(
                    text for text in _override_labels(override)
                    if text.endswith("CornerBrace repair")
                )
                mapped_body = provenance.body_signature
                if _operation is not None:
                    if override.subject_identity in excluded_identities:
                        disabled.append(label)
                        disposition(override, "excluded", "source_excluded")
                        continue
                    if (provenance.selection_mode == "reference_template"
                            and template_inputs[provenance.subject_key] != 1):
                        needs_review.append(label)
                        disposition(override, "requires_review", "saved_template_input_not_unique")
                        continue
                    if (provenance.selection_mode != "reference_template"
                            and _saved_result is not None and override in _saved_result.pending_manual_overrides
                            and any(source.identity == override.subject_identity for source in _saved_result.excluded_sources)):
                        # Restoring a source does not resolve a pending manual
                        # decision, even when its geometry can now be traced.
                        needs_review.append(label)
                        disposition(override, "requires_review", "pending_restore_requires_review")
                        continue
                    proven = tuple(mapped for original, mapped in mapped_bodies if original is override)
                    mapped_body = proven[0] if len(proven) == 1 else None
                    if mapped_body is None and provenance.selection_mode != "reference_template":
                        needs_review.append(label)
                        disposition(override, "requires_review", "physical_target_not_unique_or_unproved")
                        continue
                projected = apply_coordinate_system(current, coordinate_system)
                records = build_problem_records(projected, tolerances)
                items = build_review_items(projected, records)
                targets = []
                for item in items:
                    if item.role != "corner_brace":
                        continue
                    try:
                        key = repair_subject_key(current, item, tolerances)
                    except DXFImportError:
                        continue
                    if key == provenance.subject_key:
                        targets.append(item)
                if not targets and provenance.subject_key.target_kind == "unresolved":
                    # The unified CornerBrace core may now recognize the exact
                    # source this repair was made for. The saved manual input
                    # still decides adoption: target that source's one formal
                    # member (never a sibling or another source); the adopted
                    # line must still reproduce exactly below.
                    from .corner_brace_repair import _unresolved_subject_key
                    targets = [
                        item for item in items
                        if item.role == "corner_brace" and item.status == "recognized"
                        and _unresolved_subject_key(current, item, tolerances) == provenance.subject_key
                    ]
                if len(targets) != 1:
                    needs_review.append(label)
                    disposition(override, "requires_review", "repair_subject_not_unique")
                    continue
                target = targets[0]
                # A preferred ID held by another source is never taken over;
                # the repair receives a free ID and is flagged for review after
                # its exact replay below (renumbered recognition must not drop
                # the manual member).
                plan = plan_corner_brace_repair(
                    current,
                    target,
                    base_revision=0,
                    review_items=items,
                    confirmations=review_confirmations,
                    confirmation_result=projected,
                    tolerances=tolerances,
                )
                if provenance.selection_mode == "body_relationship_selection":
                    matches = [
                        candidate
                        for candidate in plan.candidates
                        if candidate.selection_mode
                        == "body_relationship_selection"
                        and candidate.body_signature == mapped_body
                        and canonical_source_identity(
                            "waler",
                            next(
                                waler.source_handles
                                for waler in current.walers
                                if waler.id == candidate.target_waler_id
                            ),
                        )
                        == provenance.target_waler_identity
                        and canonical_source_identity(
                            "strut",
                            next(
                                strut.source_handles
                                for strut in current.struts
                                if strut.id == candidate.target_strut_id
                            ),
                        )
                        == provenance.target_strut_identity
                        and _distance(
                            candidate.world_start,
                            provenance.adopted_world_start,
                        )
                        <= tolerances.endpoint_tolerance_mm
                        and _distance(
                            candidate.world_end,
                            provenance.adopted_world_end,
                        )
                        <= tolerances.endpoint_tolerance_mm
                    ]
                elif (provenance.selected_template_reference is not None
                      or _operation is not None and provenance.selection_mode == "reference_template"):
                    template_resolver = (_resolve_saved_corner_brace_template if _operation is not None
                                         else reconstruct_saved_template_candidate)
                    trace_inputs = (dict(_current_views=_current_views, _operation=_operation)
                                    if _operation is not None else {})
                    rebuilt = template_resolver(
                        current,
                        target,
                        provenance,
                        review_items=items,
                        confirmations=review_confirmations,
                        confirmation_result=projected,
                        tolerances=tolerances,
                        **trace_inputs,
                    )
                    matches = (
                        [rebuilt]
                        if rebuilt is not None
                        and _distance(rebuilt.world_start, provenance.adopted_world_start)
                        <= tolerances.endpoint_tolerance_mm
                        and _distance(rebuilt.world_end, provenance.adopted_world_end)
                        <= tolerances.endpoint_tolerance_mm
                        else []
                    )
                else:
                    # Legacy version-2 payloads keep their adopted world line
                    # contract.  They are validated against saved identities
                    # and references without opting into template ranking.
                    rebuilt = reconstruct_legacy_adopted_candidate(
                        current,
                        target,
                        provenance,
                        review_items=items,
                        confirmations=review_confirmations,
                        confirmation_result=projected,
                        tolerances=tolerances,
                    )
                    matches = [rebuilt] if rebuilt is not None else []
                if len(matches) != 1:
                    # A secondary repair may not have been replayed yet.  Give
                    # the dependency one deterministic later pass, but never
                    # substitute another reference.
                    if provenance.manual_secondary_references:
                        deferred.append(override)
                    else:
                        needs_review.append(label)
                        disposition(override, "requires_review", "saved_candidate_unavailable")
                    continue
                if _operation is not None:
                    import struct
                    def exact_line_bits(start, end):
                        return tuple(struct.pack(">d", v) for point in (start, end) for v in point)
                    if exact_line_bits(matches[0].world_start, matches[0].world_end) != exact_line_bits(
                            provenance.adopted_world_start, provenance.adopted_world_end):
                        needs_review.append(label)
                        disposition(override, "requires_review", "adopted_geometry_changed")
                        continue
                replay_plan = replace(
                    plan,
                    preferred_display_id=provenance.preferred_display_id,
                    candidates=tuple(matches),
                )
                try:
                    replayed_current, repaired_id = apply_corner_brace_repair(
                        current,
                        target,
                        replay_plan,
                        matches[0].id,
                        explicit_adoption=True,
                        tolerances=tolerances,
                    )
                except (DXFImportError, ValueError):
                    needs_review.append(label)
                    disposition(override, "requires_review", "manual_replay_rejected")
                    continue
                if _operation is not None:
                    # A temporary target correspondence never rewrites the
                    # original saved input or physical reference. Template
                    # reconstruction already resolved each reference by its
                    # exact source subject/class; retain its current display
                    # member IDs just as the existing replay consumer does.
                    # Body selection keeps its original signature/record.
                    replayed_provenance = provenance
                    if provenance.selection_mode == "reference_template":
                        candidate = matches[0]
                        if (candidate.primary_references != provenance.automatic_primary_references
                                or candidate.secondary_references != provenance.manual_secondary_references
                                or candidate.template_reference != provenance.selected_template_reference):
                            replayed_provenance = replace(provenance,
                                automatic_primary_references=candidate.primary_references,
                                manual_secondary_references=candidate.secondary_references,
                                selected_template_reference=candidate.template_reference)
                    replayed_current = replace(replayed_current, corner_braces=tuple(
                        replace(corner, repair_provenance=replayed_provenance) if corner.id == repaired_id else corner
                        for corner in replayed_current.corner_braces))
                if (
                    _operation is None
                    and
                    provenance.selected_template_reference is None
                    and provenance.selection_mode
                    != "body_relationship_selection"
                ):
                    replayed_provenance = replace(
                        provenance,
                        automatic_primary_references=matches[0].primary_references,
                        manual_secondary_references=matches[0].secondary_references,
                    )
                    replayed_current = replace(
                        replayed_current,
                        corner_braces=tuple(
                            replace(corner, repair_provenance=replayed_provenance)
                            if corner.id == repaired_id
                            else corner
                            for corner in replayed_current.corner_braces
                        ),
                    )
                current = replayed_current
                resolved_target = (mapped_body if provenance.selection_mode == "body_relationship_selection"
                                   else matches[0].id)
                if (
                    provenance.preferred_display_id
                    and repaired_id != provenance.preferred_display_id
                ):
                    # Exact replay committed under a different display ID; the
                    # original input stays pending so the user is prompted.
                    needs_review.append(label)
                    disposition(override, "requires_review", "preferred_display_id_changed", resolved_target)
                elif current.elevation_context is not None and not any(
                        connection.corner_brace_id == repaired_id for connection in current.corner_brace_connections):
                    needs_review.append(label)
                    disposition(override, "requires_review", "connection_requires_review", resolved_target)
                else:
                    preserved.append(label)
                    disposition(override, "replayed", "original_manual_input_replayed", resolved_target)
                made_progress = True
            if not deferred:
                break
            if not made_progress:
                for override in deferred:
                    label = next(
                        text for text in _override_labels(override)
                        if text.endswith("CornerBrace repair")
                    )
                    needs_review.append(label)
                    disposition(override, "requires_review", "manual_dependency_unresolved")
                break
            pending = deferred

    def unique(values: Sequence[str]) -> tuple[str, ...]:
        return tuple(dict.fromkeys(values))

    if result.elevation_context is not None or _operation is not None:
        unresolved_labels = set(needs_review)
        old_pending = (_saved_result.pending_manual_overrides if _saved_result is not None else ())
        current = replace(current, pending_manual_overrides=tuple(
            override for override in overrides if (
                (_corner_replay_needs_review(override, tuple(corner_dispositions)) if override.corner_brace_repair is not None
                 else unresolved_labels.intersection(_override_labels(override)))
                or (_operation is not None and override.subject_identity in excluded_identities
                    and override in (*result.pending_manual_overrides, *old_pending)))
            and (override.geometry_selection_source or override.has_waler_contact_input or override.corner_brace_repair)))
    return current, ManualReplayReport(
        preserved=unique(preserved),
        needs_review=unique(needs_review),
        disabled=unique(disabled),
    )


def result_member_counts(result: DXFImportResult) -> Mapping[str, int]:
    return {role: len(getattr(result, collection)) for role, collection in _COLLECTIONS}


def result_severity_counts(result: DXFImportResult) -> Mapping[str, int]:
    return Counter(message.severity for message in result.messages)


__all__ = [
    "ExclusionRestoreDecision",
    "ManualReplayReport",
    "SharedHandleConflict",
    "canonical_source_identity",
    "capture_manual_overrides",
    "excluded_source_to_mapping",
    "excluded_source_from_mapping",
    "excluded_source_from_review_item",
    "exclusions_from_review_state",
    "manual_overrides_from_review_state",
    "manual_override_to_mapping",
    "manual_override_labels",
    "normalize_excluded_sources",
    "normalize_source_handles",
    "replay_manual_overrides",
    "result_member_counts",
    "result_severity_counts",
    "review_state_matches_source",
    "shared_handle_conflicts",
    "source_file_fingerprint",
]
