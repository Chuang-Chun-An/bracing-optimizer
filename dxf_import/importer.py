"""DXF file reading and conversion into engineering models."""

from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, replace
import copy
import json
import math
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from .recognition_progress import ProgressReporter

try:
    import ezdxf
    from ezdxf.disassemble import recursive_decompose as _recursive_decompose
    from ezdxf.lldxf.const import BOUNDARY_PATH_EXTERNAL
    from ezdxf.math import Vec3
except ImportError:  # pragma: no cover - only a broken installation
    ezdxf = None
    _recursive_decompose = None
    BOUNDARY_PATH_EXTERNAL = 1
    Vec3 = None

from .candidate_points import (
    attach_auxiliary_components,
    attach_corner_braces_to_struts,
    build_candidate_points,
    connect_components_to_walers,
    associate_components_to_struts,
    auxiliary_geometry_policy,
)
from .geometry import (
    Point,
    _angle_difference_deg,
    _distance,
    _dot,
    _length,
    _line_distance,
    _midpoint,
    _point,
    _same_point,
    _unit,
)
from .layer_roles import WALER_USAGES, engineering_role
from .elevation_context import ElevationContext
from .corner_brace_scope import (
    _CornerBraceLeafScope, _CornerBraceOperationScope, _CornerBraceScopeDecision,
    _assess_corner_brace_scope,
)
from .corner_brace_end_plate_ownership import ownership_debug_summary
from .models import (
    AuxiliaryComponent,
    Beam,
    BeamBraceContact,
    BeamCrossing,
    BlockInstanceInfo,
    Brace,
    Column,
    CoordinateSystem,
    CornerBrace,
    DXFImportError,
    DXFImportResult,
    ExcludedSource,
    EntityDebugInfo,
    GeometryTolerances,
    LayerInfo,
    SourceGeometry,
    SourceText,
    Strut,
    ValidationMessage,
    Waler,
    apply_coordinate_system,
)
from .source_exclusion import (
    normalize_excluded_sources,
    source_file_fingerprint,
)
from .recognition import (
    _Candidate,
    _GeometryGroup,
    _Primitive,
    _candidate_from_group,
    _characterize_waler_candidate_envelope,
    _build_waler_span_context,
    _deduplicate_candidates,
    _engineering_line_candidates,
    _mline_center_path,
    _route_bim_joist_block,
    _route_component_like_member_block,
    _route_component_like_strut_block,
    _resolve_waler_contact_geometry,
)


def _corner_brace_template_coordinate(value: object) -> tuple | None:
    """Convert only the supported DXF coordinate value at the DXF boundary."""
    return tuple(float(v) for v in value) if type(value) is Vec3 else None


def _corner_brace_template_line_leaves(definition: object) -> tuple | None:
    """DXF type boundary only; this confers no scope or Body authority."""
    if ezdxf is None:
        return None
    leaves = tuple(definition)
    return leaves if leaves and all(type(leaf) is ezdxf.entities.Line for leaf in leaves) else None


def _corner_brace_template_insert_definition(insert: object) -> tuple | None:
    """Actual supported top-level DXF reference, never a name-only lookup."""
    if ezdxf is None or type(insert) is not ezdxf.entities.Insert or insert.doc is None:
        return None
    document = insert.doc
    if (document.entitydb.get(insert.dxf.handle) is not insert
            or insert.dxf.owner != document.modelspace().block_record_handle
            or insert.attribs or insert.mcount != 1 or insert.has_extension_dict
            or insert.dxf.get('row_count',1) != 1 or insert.dxf.get('column_count',1) != 1
            or tuple(float(insert.dxf.get(name,1.)) for name in ('xscale','yscale','zscale')) != (1.,1.,1.)
            or tuple(insert.dxf.extrusion) != (0.,0.,1.)
            or not all(math.isfinite(float(v)) for v in (*insert.dxf.insert,insert.dxf.rotation))
            or float(insert.dxf.insert.z) != 0.):
        return None
    definition = document.blocks.get(insert.dxf.name)
    return (document,definition) if definition is not None else None


def _collect_corner_brace_admission_evidence(
    candidates: Sequence[_Candidate],
) -> tuple[Any, ...]:
    """Collect distinct operation-local verdicts without persisting them."""

    result: list[Any] = []
    for candidate in candidates:
        evidence = candidate.corner_brace_admission_evidence
        if evidence is not None and evidence not in result:
            result.append(evidence)
    return tuple(result)


def _collect_corner_brace_body_dispositions(
    candidates: Sequence[_Candidate],
) -> tuple[Any, ...]:
    """Keep distinct full-fact dispositions from the same runtime stream."""

    from .corner_brace_body_disposition import _CornerBraceBodyDisposition

    result: list[_CornerBraceBodyDisposition] = []
    for candidate in candidates:
        disposition = getattr(candidate, "corner_brace_body_disposition", None)
        if disposition is None:
            continue
        if not isinstance(disposition, _CornerBraceBodyDisposition):
            raise AssertionError("CornerBrace candidate has an untyped Body disposition")
        if disposition not in result:
            result.append(disposition)
    return tuple(result)


def _collect_corner_brace_contact_positions(
    candidates: Sequence[_Candidate],
) -> tuple[tuple[str, Any], ...]:
    """Project final Body/contact evidence into the current result only."""

    rows: dict[str, Any] = {}
    for candidate in candidates:
        body = candidate.corner_brace_body_evidence
        position = candidate.corner_brace_contact_position_evidence
        if body is None or position is None:
            continue
        previous = rows.get(body.signature)
        if previous is not None and previous != position:
            raise DXFImportError("同一角撐本體出現不一致的圍令接觸位置。")
        rows[body.signature] = position
    return tuple(sorted(rows.items()))
from .joist_recognition import (
    JoistColumnStationReference,
    JoistContextSnapshot,
    JoistMemberReference,
)
from .hatch_waler_recognition import (
    HatchBoundaryPath,
    HatchWalerRecognition,
    HatchWalerSource,
    recognize_hatch_waler,
)
from .validation import validate_duplicate_engineering_members
from .support_pairing import detect_double_support_candidates
from .waler_contact_adjustment import initialize_waler_contact_review
from .material_recognition import recognize_result_material_specs
from .waler_contact_face import extract_waler_envelope_facts
from .waler_loose_line_adapter import is_top_level_waler_line, route_loose_waler_lines
from .waler_loose_line_recognition import waler_loose_policy_signature
from .double_waler_adapter import has_reliable_single_authority, prepare_double_waler_group
from .double_waler_models import DoubleWalerState
from .double_waler_recognition import double_waler_policy_signature
from .source_protection import SourceProtection, project_source_protection
from .waler_block_line_suppression import (
    AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY,
    WalerBlockRegion,
    build_waler_block_region,
)


@dataclass(frozen=True)
class _PreparedWalerBlock:
    raw_candidate: _Candidate | None
    candidate: _Candidate | None
    candidate_messages: tuple[ValidationMessage, ...]
    envelope_messages: tuple[ValidationMessage, ...]
    double_candidates: tuple[_Candidate, ...] = ()
    double_messages: tuple[ValidationMessage, ...] = ()


@dataclass(frozen=True)
class _PreparedWalerLayer:
    groups: tuple[_GeometryGroup, ...]
    debug: tuple[EntityDebugInfo, ...]
    geometry: tuple[SourceGeometry, ...]


def _lwpolyline_world_vertices(entity: Any) -> list[Point]:
    """Return LWPOLYLINE vertices normalized from entity OCS to WCS."""

    return [_point(vertex) for vertex in entity.vertices_in_wcs()]


def _polyline_world_vertices(entity: Any) -> list[Point]:
    """Return 2D/3D POLYLINE vertices in WCS using ezdxf semantics."""

    return [_point(vertex) for vertex in entity.points_in_wcs()]


def _solid_trace_world_vertices(entity: Any) -> list[Point]:
    """Return graphical SOLID/TRACE vertices normalized from OCS to WCS."""

    return [_point(vertex) for vertex in entity.wcs_vertices()]


def _segment_is_hatch_boundary_evidence(
    segment: tuple[Point, Point],
    hatch_boundaries: Sequence[tuple[Point, Point]],
    tolerances: GeometryTolerances,
) -> bool:
    """Return whether a complete segment matches a HATCH exterior chain."""

    axis = _unit(*segment)
    segment_length = _length(*segment)
    if axis is None or segment_length <= 0.0:
        return False
    intervals: list[tuple[float, float]] = []
    for boundary in hatch_boundaries:
        if (
            _angle_difference_deg(segment, boundary)
            > tolerances.parallel_angle_tolerance_deg
        ):
            continue
        if max(
            _line_distance(boundary[0], *segment),
            _line_distance(boundary[1], *segment),
        ) > tolerances.collinear_tolerance_mm:
            continue
        stations = tuple(
            _dot(
                (point[0] - segment[0][0], point[1] - segment[0][1]),
                axis,
            )
            for point in boundary
        )
        intervals.append((min(stations), max(stations)))
    if not intervals:
        return False

    merged: list[list[float]] = []
    for start, end in sorted(intervals):
        if not merged or start > merged[-1][1] + tolerances.endpoint_tolerance_mm:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)

    required_ratio = tolerances.minimum_projection_overlap_ratio
    for start, end in merged:
        overlap = max(0.0, min(segment_length, end) - max(0.0, start))
        chain_length = end - start
        if chain_length <= 0.0:
            continue
        if (
            overlap / segment_length >= required_ratio
            and overlap / chain_length >= required_ratio
            and start <= tolerances.endpoint_tolerance_mm
            and end >= segment_length - tolerances.endpoint_tolerance_mm
        ):
            return True
    return False


def _group_is_hatch_boundary_evidence(
    group: _GeometryGroup,
    hatch_boundary_scopes: Sequence[Sequence[tuple[Point, Point]]],
    tolerances: GeometryTolerances,
) -> bool:
    """Claim only top-level LINE/POLYLINE geometry fully matching HATCH edges."""

    if str(group.root_entity_type).strip().upper() not in {
        "LINE",
        "LWPOLYLINE",
        "POLYLINE",
    }:
        return False
    if not group.primitives:
        return False
    segments = tuple(
        segment
        for primitive in group.primitives
        for segment in primitive.segments()
    )
    return bool(segments) and all(
        any(
            _segment_is_hatch_boundary_evidence(
                segment,
                hatch_boundaries,
                tolerances,
            )
            for hatch_boundaries in hatch_boundary_scopes
        )
        for segment in segments
    )


SPAN_INCOMPLETE_CODE = "BIM_BLOCK_WALER_SPAN_INCOMPLETE"


def _route_block_strut_with_elevation_fallback(
    group: Any,
    tolerances: GeometryTolerances,
    waler_context: Sequence[Any],
    same_elevation_walers: Sequence[Any],
) -> Any:
    """Decide a block Strut's span; elevation only gates connection.

    recover-elevation-blocked-block-struts: the same-elevation Walers decide
    the span first. Only when that span is incomplete because the elevation
    filter removed Walers is the same route run once on every Waler; a unique
    span from it is adopted. A failed or ambiguous unfiltered route keeps the
    filtered outcome. Formal From/To still connect same-elevation Walers only.
    """
    filtered = _route_component_like_strut_block(
        group, tolerances, waler_context=tuple(same_elevation_walers))
    if (filtered.candidate is not None
            or len(same_elevation_walers) == len(waler_context)
            or not any(message.code == SPAN_INCOMPLETE_CODE for message in filtered.messages)):
        return filtered
    unfiltered = _route_component_like_strut_block(
        group, tolerances, waler_context=tuple(waler_context))
    return unfiltered if unfiltered.candidate is not None else filtered


class DXFImporter:
    """Read one DXF and recognize component-level engineering-line candidates.

    Raw DXF entities may use OCS or block-local coordinates.  All primitives
    and ``SourceGeometry`` leaving this importer boundary are normalized to
    WCS.  Project-local coordinates are a separate, later presentation step.
    """

    GEOMETRY_TYPES = {
        "LINE",
        "LWPOLYLINE",
        "POLYLINE",
        "MLINE",
        "SOLID",
        "TRACE",
        "INSERT",
    }
    TEXT_TYPES = {"TEXT", "MTEXT", "ATTRIB", "ATTDEF"}

    def __init__(
        self,
        file_path: str | Path,
        *,
        tolerances: GeometryTolerances | None = None,
        geometry_tolerance: float | None = None,
    ):
        self.file_path = Path(file_path)
        self.tolerances = tolerances or GeometryTolerances()
        if geometry_tolerance is not None:
            self.tolerances = replace(
                self.tolerances,
                endpoint_tolerance_mm=max(float(geometry_tolerance), 1e-9),
            )
        self._document: Any = None
        self._source_fingerprint = ""

    def read(self) -> "DXFImporter":
        if ezdxf is None:
            raise DXFImportError("尚未安裝 ezdxf；請先安裝專案相依套件。")
        if not self.file_path.is_file():
            raise DXFImportError(f"找不到 DXF 檔案：{self.file_path}")
        try:
            self._document = ezdxf.readfile(str(self.file_path))
            self._source_fingerprint = source_file_fingerprint(self.file_path)
        except Exception as exc:
            raise DXFImportError(f"無法讀取 DXF：{exc}") from exc
        return self

    @property
    def document(self) -> Any:
        if self._document is None:
            self.read()
        return self._document

    @property
    def layer_names(self) -> tuple[str, ...]:
        return tuple(layer.dxf.name for layer in self.document.layers)

    @property
    def source_fingerprint(self) -> str:
        if not self._source_fingerprint:
            self.read()
        return self._source_fingerprint

    def layer_information(self) -> tuple[LayerInfo, ...]:
        counts: dict[str, Counter[str]] = defaultdict(Counter)
        for entity in self.document.modelspace():
            counts[str(entity.dxf.layer)][entity.dxftype()] += 1
        return tuple(
            LayerInfo(name, sum(counts[name].values()), dict(sorted(counts[name].items())))
            for name in self.layer_names
        )

    def entities_on_layer(self, layer_name: str) -> tuple[Any, ...]:
        if layer_name not in self.layer_names:
            raise DXFImportError(f"DXF 中沒有圖層「{layer_name}」。")
        return tuple(
            entity
            for entity in self.document.modelspace()
            if str(entity.dxf.layer) == layer_name
        )

    @contextmanager
    def _corner_brace_standalone_operation(self, layer_roles, *, elevation_context=None,
                                           excluded_sources=(), source_protection=None):
        """Gated direct-entry adapter; never synthesizes a Workflow snapshot."""
        from .corner_brace_standalone import _standalone_corner_scopes
        from .corner_brace_replay_trace import _CornerBraceReplayOperation
        from .corner_brace_activation import _CornerBraceRecognitionOperation
        context = elevation_context if elevation_context is not None else ElevationContext(fresh=True)
        roots = tuple(sorted(str(entity.dxf.handle).strip().upper() for entity in self.document.modelspace()
                             if layer_roles.get(str(entity.dxf.layer)) == 'corner_brace'))
        scopes = _standalone_corner_scopes(roots, context,
            normalize_excluded_sources(excluded_sources), source_protection, self.source_fingerprint)
        with _CornerBraceReplayOperation(source_fingerprint=self.source_fingerprint) as owner:
            with _CornerBraceRecognitionOperation(owner, scopes) as routes:
                yield routes

    def _convert_with_standalone_operation(
        self,
        *,
        layer_roles: Mapping[str, str] | None = None,
        elevation_context: ElevationContext | None = None,
        excluded_sources: Sequence[ExcludedSource | Mapping[str, Any]] = (),
        source_protection: SourceProtection | None = None,
        **inputs: Any,
    ) -> DXFImportResult:
        """Prepare the direct-entry handoff before the gated public cutover.

        Own only this call's source evidence. The shared converter owns the
        geometry; its final formal result goes to the existing disposition
        finalizer while that same operation is still alive. No Review state,
        confirmation or cache guard is manufactured for a direct caller.
        """
        from .corner_brace_activation import _CornerBraceCanonicalFailure
        try:
            return self._run_standalone_operation(
                layer_roles=layer_roles, elevation_context=elevation_context,
                excluded_sources=excluded_sources, source_protection=source_protection, **inputs)
        except _CornerBraceCanonicalFailure as failure:
            # Public contract: a direct caller receives the importer's own
            # DXFImportError, not the Workflow-internal canonical wrapper.
            if isinstance(failure.__cause__, DXFImportError):
                raise failure.__cause__
            raise

    def _run_standalone_operation(
        self,
        *,
        layer_roles: Mapping[str, str] | None,
        elevation_context: ElevationContext | None,
        excluded_sources: Sequence[ExcludedSource | Mapping[str, Any]],
        source_protection: SourceProtection | None,
        **inputs: Any,
    ) -> DXFImportResult:
        from .corner_brace_activation import _CornerBraceTemplateRetry
        context = elevation_context if elevation_context is not None else ElevationContext(fresh=True)
        source_roles = layer_roles if layer_roles is not None else {
            inputs[key]: role for key, role in (
                ('strut_layer', 'strut'), ('waler_layer', 'waler'), ('brace_layer', 'brace'))
            if inputs.get(key)
        }
        with self._corner_brace_standalone_operation(source_roles, elevation_context=context,
                excluded_sources=excluded_sources, source_protection=source_protection) as routes:
            while True:
                try:
                    result = self.convert(layer_roles=layer_roles, elevation_context=context,
                        excluded_sources=excluded_sources, source_protection=source_protection,
                        _corner_brace_scope_context=routes.contexts,
                        _corner_brace_trace_sink=routes.owner, _corner_brace_routes=routes,
                        **inputs)
                    from .elevation_relations import revalidate_elevation_relations
                    result = revalidate_elevation_relations(result, self.tolerances)
                    return routes.finalize_result_body_dispositions(result)
                except _CornerBraceTemplateRetry as failure:
                    # Same uncommitted retry protocol as Workflow. Never reuse
                    # a completed/foreign root or fall back to another engine.
                    routes.restart_after_template_failure(failure)
                    routes.bind_context(routes.contexts)
                    progress = inputs.get('progress')
                    if progress is not None:
                        progress.retry()

    def convert(
        self,
        *,
        strut_layer: str | None = None,
        waler_layer: str | None = None,
        brace_layer: str | None = None,
        layer_roles: Mapping[str, str] | None = None,
        endpoint_tolerance: float | None = None,
        coordinate_system: CoordinateSystem | None = None,
        material_specs: Sequence[Mapping[str, Any]] = (),
        excluded_sources: Sequence[ExcludedSource | Mapping[str, Any]] = (),
        elevation_context: ElevationContext | None = None,
        source_protection: SourceProtection | None = None,
        double_waler_state: DoubleWalerState | None = None,
        progress: ProgressReporter | None = None,
        _corner_brace_scope_context: tuple[_CornerBraceOperationScope, ...] | None = None,
        _corner_brace_trace_sink=None,
        _corner_brace_routes=None,
    ) -> DXFImportResult:
        """Convert normally; an optional private trace sink lives in this call."""
        from .corner_brace_replay_trace import _CornerBraceReplayOperation
        if _corner_brace_routes is None:
            if _corner_brace_trace_sink is not None or _corner_brace_scope_context is not None:
                raise ValueError('CornerBrace scope/trace require the operation that owns them')
            # Direct callers (import_dxf, CLI, tests) use the same unified
            # CornerBrace core through the gated standalone adapter.
            return self._convert_with_standalone_operation(
                strut_layer=strut_layer, waler_layer=waler_layer, brace_layer=brace_layer,
                layer_roles=layer_roles, endpoint_tolerance=endpoint_tolerance,
                coordinate_system=coordinate_system, material_specs=material_specs,
                excluded_sources=excluded_sources, elevation_context=elevation_context,
                source_protection=source_protection, double_waler_state=double_waler_state,
                progress=progress)
        if _corner_brace_trace_sink is not None and (
                not isinstance(_corner_brace_trace_sink, _CornerBraceReplayOperation)
                or not _corner_brace_trace_sink.active
                or _corner_brace_trace_sink.source_fingerprint != self.source_fingerprint):
            raise ValueError("CornerBrace replay trace requires its active operation owner")
        try:
            from .corner_brace_activation import _CornerBraceRecognitionOperation, _CornerBraceTemplateRetry
            if _corner_brace_routes is not None and (
                    not isinstance(_corner_brace_routes, _CornerBraceRecognitionOperation)
                    or not _corner_brace_routes.active
                    or _corner_brace_routes.owner is not _corner_brace_trace_sink
                    or _corner_brace_routes.contexts is not _corner_brace_scope_context):
                raise ValueError('Canonical route requires the current Workflow operation/context')
            return self._convert_with_replay_trace(
                strut_layer=strut_layer, waler_layer=waler_layer, brace_layer=brace_layer,
                layer_roles=layer_roles, endpoint_tolerance=endpoint_tolerance,
                coordinate_system=coordinate_system, material_specs=material_specs,
                excluded_sources=excluded_sources, elevation_context=elevation_context,
                source_protection=source_protection, double_waler_state=double_waler_state,
                progress=progress,
                _corner_brace_scope_context=_corner_brace_scope_context,
                _corner_brace_trace_sink=_corner_brace_trace_sink,
                _corner_brace_routes=_corner_brace_routes,
            )
        except _CornerBraceTemplateRetry:
            # Only the private staged coordinator handles this expected miss.
            # No result has been adopted; its actual support owner stays live.
            raise
        except BaseException:
            # Cleanup only: propagate every original failure unchanged.
            if _corner_brace_trace_sink is not None:
                _corner_brace_trace_sink.abort()
            raise

    def _convert_with_replay_trace(
        self,
        *,
        strut_layer: str | None = None,
        waler_layer: str | None = None,
        brace_layer: str | None = None,
        layer_roles: Mapping[str, str] | None = None,
        endpoint_tolerance: float | None = None,
        coordinate_system: CoordinateSystem | None = None,
        material_specs: Sequence[Mapping[str, Any]] = (),
        excluded_sources: Sequence[ExcludedSource | Mapping[str, Any]] = (),
        elevation_context: ElevationContext | None = None,
        source_protection: SourceProtection | None = None,
        double_waler_state: DoubleWalerState | None = None,
        progress: ProgressReporter | None = None,
        _corner_brace_scope_context: tuple[_CornerBraceOperationScope, ...] | None = None,
        _corner_brace_trace_sink=None,
        _corner_brace_routes=None,
    ) -> DXFImportResult:
        progress = progress or ProgressReporter()
        progress("prepare")
        elevation_context = elevation_context or ElevationContext(fresh=True)
        double_waler_state = double_waler_state or DoubleWalerState()
        tolerances = self.tolerances
        if endpoint_tolerance is not None:
            tolerances = replace(
                tolerances,
                connection_tolerance_mm=max(float(endpoint_tolerance), 0.0),
            )
        engineering_roles = (
            "waler",
            "strut",
            "brace",
            "corner_brace",
            "column",
            "beam",
        )
        preview_only_roles = ("continuous_wall", "auxiliary")
        supported_roles = (*engineering_roles, *preview_only_roles)
        if layer_roles is None:
            legacy = {
                "waler": waler_layer,
                "strut": strut_layer,
                "brace": brace_layer,
            }
            if any(not layer for layer in legacy.values()):
                raise DXFImportError("請先完成圖層用途分類")
            layer_classification = {
                str(layer): role for role, layer in legacy.items() if layer
            }
        else:
            unknown_layers = sorted(set(layer_roles).difference(self.layer_names))
            if unknown_layers:
                raise DXFImportError(
                    f"DXF 中沒有圖層：{', '.join(unknown_layers)}"
                )
            invalid_roles = sorted(
                {
                    role
                    for role in layer_roles.values()
                    if role not in {*supported_roles, "waler_secondary", "ignore"}
                }
            )
            if invalid_roles:
                raise DXFImportError(
                    f"不支援的圖層用途：{', '.join(invalid_roles)}"
                )
            layer_classification = {
                layer: layer_roles.get(layer, "ignore")
                for layer in self.layer_names
            }
        missing = sorted(
            layer
            for layer in layer_classification
            if layer not in self.layer_names
        )
        if missing:
            raise DXFImportError(f"DXF 中沒有圖層：{', '.join(missing)}")
        selected = {
            role: tuple(
                layer
                for layer in self.layer_names
                if engineering_role(layer_classification.get(layer, "ignore")) == role
            )
            for role in supported_roles
        }
        missing_required = [
            role for role in ("waler", "strut") if not selected[role]
        ]
        if missing_required:
            labels = {"waler": "圍令（第一層或第二層）", "strut": "支撐"}
            raise DXFImportError(
                "請至少指定一個"
                + "、".join(labels[role] for role in missing_required)
                + "圖層"
            )

        debug: list[EntityDebugInfo] = []
        messages: list[ValidationMessage] = []
        source_geometry: list[SourceGeometry] = []
        source_texts: list[SourceText] = []
        source_counts: dict[str, int] = {}
        candidates_by_role: dict[str, list[_Candidate]] = {}
        source_catalogue_candidates: dict[str, list[_Candidate]] = {}
        source_elevation_bindings: dict[str, str] = {}
        waler_source_groups = {}
        for layer in self.layer_names:
            usage = layer_classification.get(layer, "ignore")
            group = ("primary_support" if usage == "waler" else
                     "secondary_waler" if usage == "waler_secondary" else None)
            for entity in self.entities_on_layer(layer):
                waler_source_groups[str(entity.dxf.handle).strip().upper()] = group
        elevation_context = elevation_context.validate_source_groups(waler_source_groups)
        loose_source_context = elevation_context
        waler_context = ()
        joist_context = JoistContextSnapshot()
        contextual_geometry_finalized = False
        normalized_exclusions = normalize_excluded_sources(excluded_sources)
        excluded_identities = frozenset(source.identity for source in normalized_exclusions)
        excluded_handles_by_role: dict[str, set[str]] = defaultdict(set)
        for excluded in normalized_exclusions:
            excluded_handles_by_role[excluded.role].update(excluded.source_handles)

        # Only source references/presence are projected here, never elevations.
        protection = (source_protection or SourceProtection()).union(project_source_protection(
            identities=(*elevation_context.preserved_subjects,
                        *(record.source_identity for record in elevation_context.records),
                        *(identity for binding in elevation_context.source_bindings for identity in binding)),
            handle_sets=tuple(source.source_handles for source in normalized_exclusions),
        ))
        prepared_layers, prepared_blocks, block_regions = self._prepare_waler_block_sources(
            selected["waler"], layer_classification, tolerances,
            protection=protection,
            double_waler_state=double_waler_state,
        )

        for role in engineering_roles:
            progress(role)
            if role == "beam":
                messages.extend(
                    _resolve_waler_contact_geometry(
                        candidates_by_role,
                        tolerances,
                        elevation_context=elevation_context,
                        double_waler_state=double_waler_state,
                        _corner_brace_operation=_corner_brace_routes,
                    )
                )
                joist_context = self._build_joist_context(
                    candidates_by_role,
                    tolerances,
                )
                contextual_geometry_finalized = True
            layers = selected[role]
            role_candidates: list[_Candidate] = []
            source_counts[role] = 0
            role_group_count = 0
            active_group_count = 0
            excluded_group_count = 0
            for layer in layers:
                progress(role, layer)
                entities = self.entities_on_layer(layer)
                source_counts[role] += len(entities)
                debug_start = len(debug)
                hatch_entities = (
                    tuple(
                        entity
                        for entity in entities
                        if entity.dxftype() == "HATCH"
                    )
                    if role == "waler"
                    else ()
                )
                general_entities = (
                    tuple(
                        entity
                        for entity in entities
                        if entity.dxftype() != "HATCH"
                    )
                    if hatch_entities
                    else entities
                )
                hatch_boundary_scopes: list[
                    tuple[tuple[Point, Point], ...]
                ] = []
                hatch_boundary_subjects = []
                if role == "waler":
                    prepared = prepared_layers[layer]
                    groups = list(prepared.groups)
                    debug.extend(prepared.debug)
                    source_geometry.extend(prepared.geometry)
                else:
                    groups = self._geometry_groups(
                        role, layer, general_entities, debug, source_geometry,
                        _scope_usages=layer_classification if role == "corner_brace" else None,
                    )
                    if role == "corner_brace" and _corner_brace_trace_sink is not None:
                        # Observe actual expanded sources before exclusion. No
                        # candidate, geometry, source order or authority changes.
                        for group in groups:
                            _corner_brace_trace_sink.collect(group, _corner_brace_scope_context)
                bound_evidence = tuple(group for group in groups
                    if elevation_context.bound_owner_is_excluded(role, group, excluded_identities))
                if bound_evidence:
                    if role == 'corner_brace' and _corner_brace_routes is not None:
                        for excluded_group in bound_evidence:
                            _corner_brace_routes.excluded(excluded_group)
                    bound_handles = {handle for group in bound_evidence for handle in group.handles}
                    groups = [group for group in groups if group not in bound_evidence]
                    for index in range(debug_start, len(debug)):
                        if debug[index].handle in bound_handles and debug[index].status == 'read':
                            debug[index] = replace(debug[index], status='boundary_evidence',
                                detail='此來源隨已證明的 canonical owner 排除；保留預覽證據，不另建構件。')
                excluded_handles = excluded_handles_by_role.get(role, set())
                for hatch in hatch_entities:
                    source = self._extract_hatch_waler_source(
                        hatch,
                        layer,
                        source_geometry,
                    )
                    outcome = recognize_hatch_waler(source, tolerances)
                    if outcome.exterior_segments:
                        hatch_boundary_scopes.append(outcome.exterior_segments)
                        hatch_boundary_subjects.append(source)
                    role_group_count += 1
                    normalized_handle = source.handle.strip().upper()
                    if normalized_handle in excluded_handles:
                        excluded_group_count += 1
                        debug.append(
                            EntityDebugInfo(
                                role,
                                layer,
                                "HATCH",
                                source.handle,
                                "excluded",
                                "info",
                                detail="HATCH RC 圍令來源已依 Review 決策排除。",
                            )
                        )
                        continue
                    active_group_count += 1
                    debug.append(
                        EntityDebugInfo(
                            role,
                            layer,
                            "HATCH",
                            source.handle,
                            "read",
                            "info" if outcome.status == "recognized" else "error",
                            detail=outcome.message,
                        )
                    )
                    if outcome.status == "recognized":
                        role_candidates.append(
                            self._candidate_from_hatch_waler(outcome, tolerances)
                        )
                    else:
                        messages.append(
                            ValidationMessage(
                                "error",
                                outcome.code,
                                outcome.message,
                                "waler",
                                (source.handle,),
                            )
                        )

                claimed_groups = tuple(
                    group
                    for group in groups
                    if _group_is_hatch_boundary_evidence(
                        group,
                        tuple(scope for scope, source in zip(hatch_boundary_scopes, hatch_boundary_subjects)
                              if elevation_context.can_consolidate("waler", group, source)),
                        tolerances,
                    )
                )
                if claimed_groups:
                    # Keep qualified, independently recognizable source geometry
                    # accessible for elevation editing. These are alternatives,
                    # never extra formal members or extra boundary evidence.
                    for group in claimed_groups:
                        matches = [source for scope, source in zip(hatch_boundary_scopes, hatch_boundary_subjects)
                                   if elevation_context.compatible('waler', group, 'waler', source)
                                   and _group_is_hatch_boundary_evidence(group, (scope,), tolerances)]
                        if len(matches) == 1:
                            owners = [item for item in role_candidates if item.handles == {matches[0].handle}]
                            if len(owners) == 1:
                                key = elevation_context.identity(role, group)
                                owners[0].elevation_sources += (key,) if key else ()
                        if group.root_entity_type == "LINE":
                            continue
                        if group.key in prepared_blocks:
                            candidate = copy.deepcopy(prepared_blocks[group.key].raw_candidate)
                        else:
                            candidate, _ = _candidate_from_group(group, role, tolerances)
                        if candidate is not None and _length(candidate.start, candidate.end) >= tolerances.minimum_component_length_mm:
                            source_catalogue_candidates.setdefault(role, []).append(copy.deepcopy(candidate))
                    claimed_handles = {
                        str(handle)
                        for group in claimed_groups
                        for handle in group.handles
                    }
                    groups = [group for group in groups if group not in claimed_groups]
                    for index in range(debug_start, len(debug)):
                        item = debug[index]
                        if item.handle in claimed_handles and item.status == "read":
                            debug[index] = replace(
                                item,
                                status="boundary_evidence",
                                detail=(
                                    "此幾何與 Waler HATCH 外框等價；保留為預覽證據，"
                                    "不再進入一般構件辨識。"
                                ),
                            )

                if role == "waler":
                    groups = self._suppress_duplicate_block_lines(
                        groups, layer_classification[layer], block_regions, protection,
                        excluded_handles, debug, debug_start,
                    )

                beam_bim_scope = False
                if role == "beam":
                    scope_routes = tuple(
                        _route_bim_joist_block(
                            group,
                            tolerances,
                            joist_context,
                            elevation_context=elevation_context,
                        )
                        for group in groups
                    )
                    beam_bim_scope = any(
                        route.handled
                        and (
                            route.candidates
                            or not route.messages
                            or any(
                                message.code != "BIM_JOIST_DETAIL_IGNORED"
                                for message in route.messages
                            )
                        )
                        for route in scope_routes
                    )

                role_group_count += len(groups)
                if excluded_handles:
                    active_groups = []
                    for group in groups:
                        group_handles = {
                            str(handle).strip().upper()
                            for handle in group.handles
                            if str(handle).strip()
                        }
                        if group_handles.intersection(excluded_handles):
                            if role == 'corner_brace' and _corner_brace_routes is not None:
                                _corner_brace_routes.excluded(group)
                            excluded_group_count += 1
                            continue
                        active_groups.append(group)
                    groups = active_groups
                active_group_count += len(groups)
                ignored_text = sum(
                    item.status == "ignored"
                    and item.entity_type in self.TEXT_TYPES
                    for item in debug[debug_start:]
                )
                if ignored_text:
                    messages.append(
                        ValidationMessage(
                            "info",
                            "TEXT_SKIPPED",
                            f"已略過 {ignored_text} 個 DXF 文字圖元；文字不參與構件辨識。",
                            role,
                        )
                    )
                general_groups: list[_GeometryGroup] = []
                for group in groups:
                    if role == "beam" and beam_bim_scope:
                        joist_route = _route_bim_joist_block(
                            group,
                            tolerances,
                            joist_context,
                            elevation_context=elevation_context,
                        )
                        if joist_route.handled:
                            messages.extend(joist_route.messages)
                            role_candidates.extend(joist_route.candidates)
                            source_catalogue_candidates.setdefault(role, []).extend(joist_route.source_candidates)
                            continue
                    if role == "strut":
                        # Preserve the qualified whole-source subject even if
                        # its contextual Waler span is temporarily unavailable.
                        source_route = _route_component_like_strut_block(group, tolerances)
                        if source_route.candidate is not None:
                            source_catalogue_candidates.setdefault(role, []).append(source_route.candidate)
                    same_elevation_walers = (
                        tuple(reference for reference in waler_context
                              if elevation_context.compatible("strut", group, "waler", reference))
                        if role == "strut" else ()
                    )
                    block_route = (
                        _route_block_strut_with_elevation_fallback(
                            group,
                            tolerances,
                            waler_context,
                            same_elevation_walers,
                        )
                        if role == "strut"
                        else _route_component_like_member_block(
                            group,
                            tolerances,
                        )
                    )
                    if not block_route.handled:
                        general_groups.append(group)
                        continue
                    messages.extend(block_route.messages)
                    if block_route.candidate is not None:
                        role_candidates.append(block_route.candidate)

                loose_candidates: dict[str, _Candidate] = {}
                resolved_loose_groups: list[_GeometryGroup] = []
                if role == "waler":
                    line_groups = [group for group in general_groups if is_top_level_waler_line(group)]
                    # Complete contours retain their existing source authority;
                    # the new rail gate still applies inside each proven scope.
                    scopes: dict[str, str] = {}
                    blocked: set[str] = set()
                    double_loose_candidates: list[tuple[_GeometryGroup, _Candidate]] = []
                    double_loose_messages: list[ValidationMessage] = []
                    consumed_double_keys: set[str] = set()
                    source_assemblies = self._merge_related_line_groups(
                        line_groups, tolerances, elevation_context=elevation_context,
                    )
                    for assembled in source_assemblies:
                        if not assembled.constituent_groups:
                            continue
                        facts = extract_waler_envelope_facts(
                            tuple(segment for primitive in assembled.primitives for segment in primitive.segments()),
                            tolerances, source_handles=tuple(sorted(assembled.handles)), component_key=assembled.key,
                        )
                        keys = {member.key for member in assembled.constituent_groups}
                        single, _single_messages = _candidate_from_group(assembled, "waler", tolerances)
                        if single is not None:
                            _characterize_waler_candidate_envelope(single, assembled, tolerances)
                        double = prepare_double_waler_group(
                            assembled, tolerances, layer_classification[layer],
                            protected=protection.protects(assembled.handles) or assembled.elevation_assembly_unresolved,
                            reliable_single=has_reliable_single_authority(single),
                            known_members=(() if protection.unresolved else double_waler_state.members),
                        )
                        if double.candidates:
                            consumed_double_keys.update(keys)
                            double_loose_messages.extend(double.messages)
                            for child in double.candidates:
                                double_loose_candidates.append((
                                    replace(assembled, key=child.split_subject.identity), child,
                                ))
                            continue
                        if assembled.elevation_assembly_unresolved or facts.status.value == "ambiguous":
                            blocked.update(keys)
                        elif any(fact.has_physical_envelope for fact in facts.facts):
                            scopes.update((key, assembled.key) for key in keys)
                    route = route_loose_waler_lines(
                        [group for group in line_groups if group.key not in consumed_double_keys],
                        tolerances, elevation_context, layer_classification[layer],
                        intrinsic_scopes=scopes, blocked_keys=frozenset(blocked),
                    )
                    route = replace(route, candidates=(*double_loose_candidates, *route.candidates),
                                    messages=(*double_loose_messages, *route.messages))
                    messages.extend(route.messages)
                    assigned_handles = {handle for _group, candidate in route.candidates for handle in candidate.handles}
                    for assembled in source_assemblies:
                        if assembled.constituent_groups and not assigned_handles.intersection(assembled.handles):
                            for code in ("WALER_LOOSE_TOPOLOGY_GATE_FAILED", "WALER_RECOGNITION_FAILED",
                                         "WALER_ENGINEERING_LINE_FAILED"):
                                messages.append(ValidationMessage(
                                    "error", code, "此完整 LINE 來源未通過散線外緣資格，不能沿用舊中心線 fallback。",
                                    "waler", tuple(sorted(assembled.handles)),
                                ))
                    for index in range(debug_start, len(debug)):
                        item = debug[index]
                        if item.handle in route.debug_details:
                            debug[index] = replace(item, detail=route.debug_details[item.handle])
                    general_groups = [group for group in general_groups if not is_top_level_waler_line(group)]
                    resolved_loose_groups = [group for group, _candidate in route.candidates]
                    loose_candidates = {group.key: candidate for group, candidate in route.candidates}
                groups = self._merge_related_line_groups(
                    general_groups,
                    tolerances,
                    elevation_context=elevation_context if role != "column" else None,
                )
                groups.extend(resolved_loose_groups)
                for group in groups:
                    if role == "corner_brace":
                        try:
                            group.scope_evidence = _assess_corner_brace_scope(
                                group.key, tuple(sorted(group.handles)),
                                tuple(primitive.scope_evidence for primitive in group.primitives),
                                _corner_brace_scope_context,
                            )
                        except Exception:
                            group.scope_evidence = _CornerBraceScopeDecision(
                                group.key, reasons=("metadata_conflict",),
                            )
                        # Change 1 producers remain unchanged; only this guarded
                        # consumer may activate a complete current root.
                        brace_occluding_lines = tuple(
                            line
                            for brace in candidates_by_role.get("brace", ())
                            for line in (
                                *brace.boundary_lines,
                                brace.recognized_axis
                                or (brace.start, brace.end),
                            )
                        )
                        source_scope = None
                        if _corner_brace_routes is not None and group.constituent_groups:
                            source_scope, _source_reasons = self._corner_brace_assembly_scope(
                                group, _corner_brace_scope_context, elevation_context, tolerances)
                        if _corner_brace_routes is None:
                            # Every formal entry owns a CornerBrace operation
                            # (Workflow or the standalone adapter); there is no
                            # old-recognizer fallback (F 6.1).
                            raise AssertionError('CornerBrace recognition requires its operation')
                        corner_candidates, corner_messages = _corner_brace_routes.candidates(
                            group,
                            tolerances,
                            external_occluding_lines=brace_occluding_lines,
                            _block_source=self.document.entitydb.get(group.root_handle),
                            _source_scope=source_scope,
                        )
                        messages.extend(corner_messages)
                        if corner_candidates:
                            ownership = corner_candidates[0].corner_brace_end_plate_ownership
                            if ownership is not None:
                                debug.append(EntityDebugInfo(
                                    role, group.layer, group.root_entity_type,
                                    group.root_handle or "|".join(sorted(group.handles)),
                                    "end_plate_ownership", "info",
                                    detail=ownership_debug_summary(ownership),
                                ))
                        role_candidates.extend(corner_candidates)
                        # CornerBrace has a dedicated material/topology path.
                        # A rejected exact source must remain unresolved; the
                        # generic member recognizer would otherwise create a
                        # guessed formal CornerBrace from the same geometry.
                        continue
                    prepared_block = prepared_blocks.get(group.key) if role == "waler" else None
                    if (prepared_block is not None and prepared_block.double_candidates
                            and not group.elevation_assembly_unresolved):
                        role_candidates.extend(copy.deepcopy(prepared_block.double_candidates))
                        messages.extend(prepared_block.double_messages)
                        continue
                    if group.key in loose_candidates:
                        candidate, candidate_messages = loose_candidates[group.key], ()
                    elif prepared_block is not None:
                        candidate = prepared_block.candidate
                        candidate_messages = prepared_block.candidate_messages
                    else:
                        candidate, candidate_messages = _candidate_from_group(group, role, tolerances)
                    if group.elevation_assembly_unresolved:
                        candidate = None
                    source_candidates = []
                    constituent_lines = tuple(primitive.segments()[0] for constituent in group.constituent_groups
                                              for primitive in constituent.primitives if primitive.segments())
                    independent_chain = bool(constituent_lines) and all(
                        _angle_difference_deg(constituent_lines[0], line) <= tolerances.parallel_angle_tolerance_deg
                        and all(_line_distance(point, *constituent_lines[0]) <= tolerances.collinear_tolerance_mm for point in line)
                        for line in constituent_lines
                    )
                    if (group.constituent_groups and role != "column"
                            and ((candidate is not None and candidate.recognition_method == "existing_centerline")
                                 or (candidate is None and independent_chain))):
                        # Only proven independent axes qualify here. Rails/end
                        # caps of an assembled outline are not source members.
                        for constituent in group.constituent_groups:
                            source_candidate, source_messages = _candidate_from_group(constituent, role, tolerances)
                            if (source_candidate is not None
                                    and source_candidate.recognition_method == "existing_centerline"
                                    and _length(source_candidate.start, source_candidate.end) >= tolerances.minimum_component_length_mm
                                    and not any(message.severity in {"error", "critical"} for message in source_messages)):
                                source_candidates.append(source_candidate)
                        source_catalogue_candidates.setdefault(role, []).extend(copy.deepcopy(source_candidates))
                        if candidate is not None:
                            candidate.elevation_sources += tuple(elevation_context.identity(role, source)
                                                                 for source in source_candidates)
                    messages.extend(candidate_messages)
                    if candidate is None:
                        has_points = any(
                            primitive.points for primitive in group.primitives
                        )
                        has_nonzero_segment = any(
                            primitive.segments() for primitive in group.primitives
                        )
                        if has_points and not has_nonzero_segment:
                            messages.append(
                                ValidationMessage(
                                    "critical",
                                    "ZERO_LENGTH_COMPONENT",
                                    "來源幾何全部為零長度。",
                                    role,
                                    tuple(sorted(group.handles)),
                                )
                            )
                        code = f"{role.upper()}_RECOGNITION_FAILED"
                        engineering_line_code = (
                            "WALER_ENGINEERING_LINE_FAILED"
                            if role == "waler"
                            else f"{role.upper()}_CENTERLINE_FAILED"
                        )
                        handles = tuple(sorted(group.handles))
                        messages.append(
                            ValidationMessage(
                                "error",
                                code,
                                "幾何群組無法可靠辨識為單一工程構件。",
                                role,
                                handles,
                            )
                        )
                        messages.append(
                            ValidationMessage(
                                "error",
                                engineering_line_code,
                                (
                                    "圍令幾何群組無法建立可靠內側工程線。"
                                    if role == "waler"
                                    else "幾何群組無法建立可靠中心線。"
                                ),
                                role,
                                handles,
                            )
                        )
                        continue
                    if role == "waler":
                        messages.extend(
                            prepared_block.envelope_messages if prepared_block is not None else
                            _characterize_waler_candidate_envelope(candidate, group, tolerances)
                        )
                    component_length = (
                        sum(
                            _length(start, end)
                            for start, end in zip(
                                candidate.path_points,
                                candidate.path_points[1:],
                            )
                        )
                        if candidate.path_points
                        else _length(candidate.start, candidate.end)
                    )
                    if component_length <= 1e-9:
                        messages.append(
                            ValidationMessage(
                                "critical",
                                "ZERO_LENGTH_COMPONENT",
                                "辨識結果為零長度。",
                                role,
                                tuple(sorted(candidate.handles)),
                            )
                        )
                        continue
                    if component_length < tolerances.minimum_component_length_mm:
                        messages.append(
                            ValidationMessage(
                                "error",
                                "COMPONENT_TOO_SHORT",
                                f"構件長度 {component_length:.1f} 小於允許值。",
                                role,
                                tuple(sorted(candidate.handles)),
                            )
                        )
                        continue
                    role_candidates.append(candidate)
            # Other source consolidation remains layer/root-local: HATCH
            # evidence suppression, connected LINE merge, outline/rail selection
            # and envelope recovery therefore cannot cross a usage group.
            # Only raw duplicate block LINE suppression above has a narrow
            # same-usage cross-layer exception; independent sources are protected.
            deduplicated = []
            source_catalogue_candidates.setdefault(role, []).extend(copy.deepcopy(role_candidates))
            scopes = (
                ([candidate for candidate in role_candidates
                  if layer_classification[candidate.layer] == usage]
                 for usage in WALER_USAGES)
                if role == "waler" else (role_candidates,)
            )
            corner_consolidation_events = []
            for scope in scopes:
                if role == 'corner_brace' and _corner_brace_routes is not None:
                    kept, duplicate_messages = _corner_brace_routes.deduplicate(
                        scope, tolerances, elevation_context=elevation_context,
                        _events=corner_consolidation_events,
                    )
                else:
                    kept, duplicate_messages = _deduplicate_candidates(
                        scope, role, tolerances,
                        elevation_context=elevation_context if role != "column" else None,
                        **({"_corner_events": corner_consolidation_events} if role == "corner_brace" else {}),
                    )
                deduplicated.extend(kept)
                messages.extend(duplicate_messages)
            for event in corner_consolidation_events:
                debug.append(EntityDebugInfo(
                    "corner_brace", event.layer, "", "|".join(event.source_handles),
                    "candidate_consolidation", "info", detail=event.detail(),
                ))
            candidates_by_role[role] = deduplicated
            if role == "waler":
                for candidate in deduplicated:
                    candidate.waler_usage_scope = layer_classification[candidate.layer]
            if role != "column":
                identities = Counter(elevation_context.identity(role, candidate) for candidate in deduplicated)
                collisions = frozenset(identity for identity, count in identities.items() if identity and count > 1)
                elevation_context = replace(elevation_context,
                    unavailable_subjects=elevation_context.unavailable_subjects | collisions)
                for candidate in deduplicated:
                    owner = elevation_context.identity(role, candidate)
                    for subject in candidate.elevation_sources:
                        if subject != owner:
                            previous = source_elevation_bindings.get(subject)
                            if previous is not None and previous != owner:
                                raise DXFImportError("高程來源 evidence 無法唯一綁定正式構件。")
                            source_elevation_bindings[subject] = owner
                elevation_context = elevation_context.with_bindings(source_elevation_bindings.items())
            if role == "waler":
                waler_context = _build_waler_span_context(deduplicated)
            all_geometry_explicitly_excluded = bool(
                role_group_count
                and not active_group_count
                and excluded_group_count == role_group_count
            )
            deferred_corner_brace = bool(
                role == "corner_brace"
                and _corner_brace_routes is not None
                and _corner_brace_routes.canonical
            )
            if (layers and not deduplicated and not all_geometry_explicitly_excluded
                    and not deferred_corner_brace):
                messages.append(ValidationMessage("critical", f"{role.upper()}_RECOGNITION_FAILED", f"{role} 圖層沒有可匯入的工程構件。", role))

        # Preview-only roles retain source geometry while intentionally bypassing
        # recognition, candidate points, connections, associations and Solver.
        progress("associations")
        for role in preview_only_roles:
            source_counts[role] = 0
            for layer in selected[role]:
                entities = self.entities_on_layer(layer)
                source_counts[role] += len(entities)
                if role == "auxiliary":
                    self._collect_auxiliary_source_texts(
                        layer,
                        entities,
                        source_texts,
                        debug,
                    )
                self._geometry_groups(
                    role,
                    layer,
                    entities,
                    debug,
                    source_geometry,
                )

        if not contextual_geometry_finalized:
            messages.extend(
                _resolve_waler_contact_geometry(
                    candidates_by_role,
                    tolerances,
                    elevation_context=elevation_context,
                    double_waler_state=double_waler_state,
                    _corner_brace_operation=_corner_brace_routes,
                )
            )
        # Keep the existing materialization lifecycle and each group's order.
        # Finalization/validation above still sees the full engineering union.
        candidates_by_role["waler"].sort(
            key=lambda candidate: WALER_USAGES.index(layer_classification[candidate.layer])
        )
        if _corner_brace_routes is not None:
            canonical_roots = {route.root for route in _corner_brace_routes.canonical}
            source_catalogue_candidates['corner_brace'] = [
                candidate
                for candidate in source_catalogue_candidates.get('corner_brace', ())
                if candidate.corner_brace_group_key not in canonical_roots
            ] + copy.deepcopy([
                candidate
                for candidate in candidates_by_role.get('corner_brace', ())
                if candidate.corner_brace_group_key in canonical_roots
            ])
            ownership_debug = {
                (
                    route.deferred.group.root_handle
                    or "|".join(sorted(route.deferred.group.handles))
                ): EntityDebugInfo(
                    "corner_brace",
                    route.deferred.group.layer,
                    route.deferred.group.root_entity_type,
                    route.deferred.group.root_handle
                    or "|".join(sorted(route.deferred.group.handles)),
                    "end_plate_ownership",
                    "info",
                    detail=(_corner_brace_routes.template_debug_summary(route)
                        if _corner_brace_routes._independent_template(route)
                        else ownership_debug_summary(route.computation.assessment)),
                )
                for route in _corner_brace_routes.admission_routes
                if route.deferred is not None and route.computation is not None
            }
            if ownership_debug:
                debug = [
                    ownership_debug.pop(item.handle)
                    if item.status == "end_plate_ownership" and item.handle in ownership_debug
                    else item
                    for item in debug
                ]
                debug.extend(ownership_debug.values())
            messages = _corner_brace_routes.project_candidates(candidates_by_role, messages)
        self._validate_one_model_per_source(candidates_by_role, messages,
            _corner_brace_routes=_corner_brace_routes)
        walers = tuple(self._make_waler(index, candidate) for index, candidate in enumerate(candidates_by_role["waler"], 1))
        struts = tuple(self._make_strut(index, candidate) for index, candidate in enumerate(candidates_by_role["strut"], 1))
        braces = tuple(self._make_brace(index, candidate) for index, candidate in enumerate(candidates_by_role["brace"], 1))
        columns = tuple(
            self._make_auxiliary(Column, "C", "column", index, candidate)
            for index, candidate in enumerate(candidates_by_role["column"], 1)
        )
        beam_candidates = list(candidates_by_role["beam"])
        bim_positions = [
            index
            for index, candidate in enumerate(beam_candidates)
            if candidate.joist_assembly_key
        ]
        ordered_bim = iter(
            sorted(
                (beam_candidates[index] for index in bim_positions),
                key=lambda candidate: (
                    candidate.start,
                    candidate.end,
                    candidate.joist_axis_slot
                    if candidate.joist_axis_slot is not None
                    else -1,
                ),
            )
        )
        for index in bim_positions:
            beam_candidates[index] = next(ordered_bim)
        candidates_by_role["beam"] = beam_candidates
        beams = tuple(
            self._make_auxiliary(Beam, "BM", "beam", index, candidate)
            for index, candidate in enumerate(beam_candidates, 1)
        )
        corner_braces = tuple(
            self._make_auxiliary(
                CornerBrace,
                "CB",
                "corner_brace",
                index,
                candidate,
            )
            for index, candidate in enumerate(
                candidates_by_role["corner_brace"],
                1,
            )
        )
        corner_evidence_candidates = tuple(
            candidates_by_role.get("corner_brace_evidence", ())
        )
        corner_runtime_candidates = tuple(dict.fromkeys(
            id(candidate)
            for candidate in (
                *candidates_by_role.get("corner_brace", ()),
                *corner_evidence_candidates,
            )
        ))
        candidate_by_id = {
            id(candidate): candidate
            for candidate in (
                *candidates_by_role.get("corner_brace", ()),
                *corner_evidence_candidates,
            )
        }
        corner_runtime_candidates = tuple(
            candidate_by_id[identity] for identity in corner_runtime_candidates
        )
        corner_brace_body_evidence = tuple(
            {
                candidate.corner_brace_body_evidence.signature:
                    candidate.corner_brace_body_evidence
                for candidate in corner_evidence_candidates
                if candidate.corner_brace_body_evidence is not None
            }.values()
        )
        corner_brace_relationship_assessments = tuple(
            assessment
            for candidate in corner_evidence_candidates
            for assessment in candidate.corner_brace_relationship_assessments
        )
        corner_brace_admission_evidence = _collect_corner_brace_admission_evidence(
            corner_runtime_candidates
        )
        corner_brace_body_dispositions = _collect_corner_brace_body_dispositions(
            corner_runtime_candidates
        )
        corner_brace_contact_positions = _collect_corner_brace_contact_positions(
            corner_runtime_candidates
        )
        waler_id_by_source = {
            tuple(sorted(waler.source_handles)): waler.id
            for waler in walers
            if sum(member.source_handles == waler.source_handles for member in walers) == 1
        }
        from .waler_identity import waler_subject_identity
        waler_id_by_subject = {waler_subject_identity(waler): waler.id for waler in walers}
        committed_connections: dict[str, tuple[str, str]] = {}
        blocked_connection_members: set[str] = set()
        for role, members in (("strut", struts), ("brace", braces)):
            for member, candidate in zip(members, candidates_by_role[role]):
                terminal_identities = {
                    terminal_name: identity
                    for terminal_name, identity, _relation_kind
                    in candidate.waler_terminal_source_handles
                }
                terminal_subjects = dict(candidate.waler_terminal_subjects)
                connection = (
                    (waler_id_by_subject.get(terminal_subjects["start"].identity, "")
                     if terminal_subjects.get("start") is not None else
                     waler_id_by_source.get(terminal_identities.get("start", ()), "")),
                    (waler_id_by_subject.get(terminal_subjects["end"].identity, "")
                     if terminal_subjects.get("end") is not None else
                     waler_id_by_source.get(terminal_identities.get("end", ()), "")),
                )
                committed_connections[member.id] = connection
                if candidate.waler_terminal_blocked:
                    blocked_connection_members.add(member.id)
        struts, braces, connection_messages = connect_components_to_walers(
            struts,
            braces,
            walers,
            tolerances,
            committed_connections=committed_connections,
            blocked_connection_members=frozenset(blocked_connection_members),
            elevation_context=elevation_context,
        )
        double_support_candidates = detect_double_support_candidates(
            struts,
            tolerances,
            elevation_context=elevation_context,
        )
        (
            struts,
            columns,
            beams,
            component_associations,
            association_messages,
        ) = associate_components_to_struts(
            struts,
            columns,
            beams,
            tolerances,
            braces=braces,
            double_support_candidates=double_support_candidates,
            elevation_context=elevation_context,
        )
        struts = attach_corner_braces_to_struts(
            struts,
            walers,
            corner_braces,
            tolerances,
            elevation_context=elevation_context,
        )
        progress("validation")
        messages.extend(validate_duplicate_engineering_members(
            (walers, struts, braces, columns, beams, corner_braces), tolerances,
            elevation_context=elevation_context,
        ))
        messages.extend(connection_messages)
        messages.extend(association_messages)
        final_debug = self._finalize_debug(
            debug,
            (*walers, *struts, *braces, *columns, *beams, *corner_braces),
        )
        from .waler_contact_face import WALER_CONTACT_GEOMETRY_POLICY
        world_result = DXFImportResult(
            str(self.file_path.resolve()),
            self.layer_names,
            selected,
            self.layer_information(),
            walers,
            struts,
            braces,
            final_debug,
            tuple(messages),
            source_counts,
            tuple(source_geometry),
            tuple(source_texts),
            columns=columns,
            beams=beams,
            corner_braces=corner_braces,
            layer_classification=layer_classification,
            component_associations=component_associations,
            beam_crossings=tuple(
                crossing for beam in beams for crossing in beam.crossings
            ),
            double_support_candidates=double_support_candidates,
            corner_brace_body_evidence=corner_brace_body_evidence,
            corner_brace_relationship_assessments=(
                corner_brace_relationship_assessments
            ),
            _corner_brace_admission_evidence=corner_brace_admission_evidence,
            _corner_brace_body_dispositions=corner_brace_body_dispositions,
            _corner_brace_contact_positions=corner_brace_contact_positions,
            source_fingerprint=self.source_fingerprint,
            excluded_sources=normalized_exclusions,
            source_member_catalogue=self._make_source_catalogue(source_catalogue_candidates),
            source_elevation_bindings=tuple(sorted(source_elevation_bindings.items())),
            elevation_context=elevation_context,
            waler_contact_geometry_policy=WALER_CONTACT_GEOMETRY_POLICY,
            auxiliary_geometry_policy=auxiliary_geometry_policy(tolerances),
            waler_loose_geometry_policy=waler_loose_policy_signature(),
            waler_loose_source_context=loose_source_context,
            waler_loose_geometry_tolerances=tolerances,
            double_waler_state=double_waler_state.with_members(tuple(
                member.double_waler for member in walers if member.double_waler is not None)),
            double_waler_geometry_policy=double_waler_policy_signature(),
            double_waler_geometry_tolerances=self.tolerances,
        )
        world_result = recognize_result_material_specs(
            world_result,
            material_specs,
            tolerance_mm=tolerances.material_width_tolerance_mm,
        )
        world_result = build_candidate_points(world_result, tolerances)
        world_result = initialize_waler_contact_review(world_result, tolerances)
        from .candidate_points import rebuild_component_associations
        world_result = rebuild_component_associations(world_result, tolerances)
        return apply_coordinate_system(
            world_result,
            coordinate_system or CoordinateSystem(),
        )

    def _collect_auxiliary_source_texts(
        self,
        layer: str,
        entities: Sequence[Any],
        source_texts: list[SourceText],
        debug: list[EntityDebugInfo],
    ) -> None:
        """Collect displayed text recursively without exposing it to recognition."""

        if _recursive_decompose is None:
            return
        for entity in entities:
            root_handle = str(
                getattr(entity.dxf, "handle", "")
                or f"NO_HANDLE_TEXT_{len(source_texts)}"
            )
            try:
                leaves = list(_recursive_decompose((entity,)))
                leaves.extend(self._unbound_nested_attdefs(entity))
                for leaf in leaves:
                    entity_type = leaf.dxftype()
                    if entity_type not in self.TEXT_TYPES:
                        continue
                    text = self._source_text_content(leaf)
                    position = self._source_text_position(leaf)
                    if not text or position is None:
                        continue
                    source_texts.append(
                        SourceText(
                            role="auxiliary",
                            source_handle=root_handle,
                            text=text,
                            position=position,
                            height=self._source_text_height(leaf),
                            rotation=self._source_text_rotation(leaf),
                            source_layer=layer,
                            source_entity_type=entity_type,
                        )
                    )
            except Exception as exc:
                debug.append(
                    EntityDebugInfo(
                        "auxiliary",
                        layer,
                        entity.dxftype(),
                        root_handle,
                        "preview_failed",
                        "warning",
                        detail=f"Unable to read preview text: {exc}",
                    )
                )

    def _unbound_nested_attdefs(self, entity: Any) -> list[Any]:
        """Return nested ATTDEF defaults that have no displayed ATTRIB."""

        if entity.dxftype() != "INSERT":
            return []
        result: list[Any] = []
        attached_tags = {
            str(getattr(attrib.dxf, "tag", "")).casefold()
            for attrib in getattr(entity, "attribs", ())
        }
        block = entity.block()
        if block is not None:
            transform = entity.matrix44()
            for child in block:
                if child.dxftype() != "ATTDEF":
                    continue
                tag = str(getattr(child.dxf, "tag", "")).casefold()
                if tag in attached_tags:
                    continue
                copy = child.copy()
                copy.transform(transform)
                result.append(copy)
        try:
            virtual_entities = entity.virtual_entities()
            for child in virtual_entities:
                if child.dxftype() == "INSERT":
                    result.extend(self._unbound_nested_attdefs(child))
        except Exception:
            pass
        return result

    @staticmethod
    def _source_text_content(entity: Any) -> str:
        if entity.dxftype() == "MTEXT":
            plain_text = getattr(entity, "plain_text", None)
            value = plain_text() if callable(plain_text) else entity.dxf.text
        else:
            value = getattr(entity.dxf, "text", "")
        return str(value or "").replace("\r\n", "\n").replace("\r", "\n").strip()

    @staticmethod
    def _source_text_position(entity: Any) -> Point | None:
        get_placement = getattr(entity, "get_placement", None)
        if callable(get_placement):
            try:
                _alignment, point, _second_point = get_placement()
                return _point(point)
            except (AttributeError, TypeError, ValueError):
                pass
        insert = getattr(entity.dxf, "insert", None)
        return None if insert is None else _point(insert)

    @staticmethod
    def _source_text_height(entity: Any) -> float:
        attribute = "char_height" if entity.dxftype() == "MTEXT" else "height"
        try:
            return max(
                float(getattr(entity.dxf, attribute, 0.0) or 0.0),
                0.0,
            )
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _source_text_rotation(entity: Any) -> float:
        get_rotation = getattr(entity, "get_rotation", None)
        try:
            if callable(get_rotation):
                return float(get_rotation())
            return float(getattr(entity.dxf, "rotation", 0.0) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _hatch_point_to_wcs(entity: Any, point: Any) -> Point:
        elevation = float(getattr(entity.dxf.elevation, "z", 0.0) or 0.0)
        if Vec3 is None:  # pragma: no cover - guarded by the importer dependency
            raise DXFImportError("尚未安裝 ezdxf；無法解析 HATCH boundary。")
        world = entity.ocs().to_wcs(
            Vec3(float(point[0]), float(point[1]), elevation)
        )
        return _point(world)

    @classmethod
    def _extract_hatch_waler_source(
        cls,
        entity: Any,
        layer: str,
        source_geometry: list[SourceGeometry],
    ) -> HatchWalerSource:
        """Translate one top-level Waler HATCH boundary from OCS to WCS."""

        handle = str(getattr(entity.dxf, "handle", "") or "NO_HANDLE_HATCH")
        paths: list[HatchBoundaryPath] = []
        for boundary_path in entity.paths:
            segments: list[tuple[Point, Point]] = []
            unsupported: list[str] = []
            path_name = type(boundary_path).__name__
            if path_name == "EdgePath":
                for edge in boundary_path.edges:
                    if type(edge).__name__ != "LineEdge":
                        unsupported.append(type(edge).__name__)
                        continue
                    segments.append(
                        (
                            cls._hatch_point_to_wcs(entity, edge.start),
                            cls._hatch_point_to_wcs(entity, edge.end),
                        )
                    )
            elif path_name == "PolylinePath":
                vertices = tuple(boundary_path.vertices)
                if any(abs(float(vertex[2])) > 0.0 for vertex in vertices):
                    unsupported.append("PolylineBulge")
                points = tuple(
                    cls._hatch_point_to_wcs(entity, vertex)
                    for vertex in vertices
                )
                segments.extend(zip(points, points[1:]))
                if bool(boundary_path.is_closed) and len(points) > 2:
                    segments.append((points[-1], points[0]))
            else:
                unsupported.append(path_name)

            for start, end in segments:
                source_geometry.append(
                    SourceGeometry(
                        "waler",
                        handle,
                        (start, end),
                        False,
                        layer,
                        "HATCH",
                    )
                )
            paths.append(
                HatchBoundaryPath(
                    tuple(segments),
                    is_external=bool(
                        int(getattr(boundary_path, "path_type_flags", 0))
                        & BOUNDARY_PATH_EXTERNAL
                    ),
                    unsupported_geometry=tuple(sorted(set(unsupported))),
                )
            )
        return HatchWalerSource(handle, layer, tuple(paths))

    @staticmethod
    def _candidate_from_hatch_waler(
        outcome: HatchWalerRecognition,
        tolerances: GeometryTolerances,
    ) -> _Candidate:
        if outcome.status != "recognized" or outcome.axis is None:
            raise ValueError("Only a recognized HATCH Waler can become a candidate")
        source_points = tuple(
            dict.fromkeys(
                point
                for segment in outcome.exterior_segments
                for point in segment
            )
        )
        envelope = extract_waler_envelope_facts(
            outcome.boundary_lines,
            tolerances,
            source_handles=(outcome.source_handle,),
            component_key=f"waler:{outcome.source_handle}",
            qualified_exterior_faces=outcome.boundary_lines,
            provenance_kind="hatch_exterior",
        )
        return _Candidate(
            outcome.axis[0],
            outcome.axis[1],
            "hatch_rc_outline_axis",
            True,
            outcome.source_width,
            outcome.confidence,
            outcome.source_layer,
            {outcome.source_handle},
            {"HATCH"},
            [],
            {f"waler:{outcome.source_handle}"},
            [],
            boundary_lines=outcome.boundary_lines,
            recognized_axis=outcome.axis,
            source_points=source_points,
            material_spec=outcome.material_spec,
            material_spec_source=outcome.material_spec_source,
            waler_envelope_facts=envelope.facts,
            waler_source_width_state=(
                "unique" if outcome.source_width > 0.0 else "unknown"
            ),
        )

    def _prepare_waler_block_sources(
        self, layers: Sequence[str], classification: Mapping[str, str],
        tolerances: GeometryTolerances,
        *, protection: SourceProtection = SourceProtection(),
        double_waler_state: DoubleWalerState = DoubleWalerState(),
    ) -> tuple[dict[str, _PreparedWalerLayer], dict[str, _PreparedWalerBlock],
               tuple[tuple[str, WalerBlockRegion], ...]]:
        """Prepare each root once, before loose LINE grouping or exclusion.

        A raw candidate copy preserves the existing HATCH source-catalogue path;
        formal candidates consume the characterized copy.  Neither regions nor
        geometry preparation depend on member/elevation/material decisions.
        """
        prepared_layers = {}
        blocks = {}
        regions = []
        for layer in layers:
            debug: list[EntityDebugInfo] = []
            geometry: list[SourceGeometry] = []
            groups = self._geometry_groups(
                "waler", layer, tuple(entity for entity in self.entities_on_layer(layer)
                                      if entity.dxftype() != "HATCH"), debug, geometry,
            )
            prepared_layers[layer] = _PreparedWalerLayer(tuple(groups), tuple(debug), tuple(geometry))
            for group in groups:
                if group.root_entity_type != "INSERT":
                    continue
                raw, candidate_messages = _candidate_from_group(group, "waler", tolerances)
                candidate = copy.deepcopy(raw)
                envelope_messages = (_characterize_waler_candidate_envelope(candidate, group, tolerances)
                                     if candidate is not None else ())
                double = prepare_double_waler_group(
                    group, tolerances, classification[layer],
                    protected=protection.protects(group.handles),
                    reliable_single=has_reliable_single_authority(candidate),
                    known_members=(() if protection.unresolved else double_waler_state.members),
                )
                blocks[group.key] = _PreparedWalerBlock(
                    raw, candidate, tuple(candidate_messages), tuple(envelope_messages),
                    double.candidates, double.messages,
                )
                if candidate is not None:
                    region = build_waler_block_region(candidate.waler_envelope_facts, tuple(
                        segment for primitive in group.primitives for segment in primitive.segments()))
                    if region is not None:
                        regions.append((classification[layer], region))
        return prepared_layers, blocks, tuple(sorted(regions, key=lambda item: (item[0], item[1].component_key)))

    @staticmethod
    def _suppress_duplicate_block_lines(
        groups: Sequence[_GeometryGroup], usage: str,
        regions: Sequence[tuple[str, WalerBlockRegion]], protection: SourceProtection,
        excluded_handles: set[str], debug: list[EntityDebugInfo], debug_start: int,
    ) -> list[_GeometryGroup]:
        retained = []
        suppressed = {}
        for group in groups:
            if (group.root_entity_type != "LINE" or protection.protects(group.handles)
                    or len(group.primitives) != 1):
                retained.append(group)
                continue
            segments = group.primitives[0].segments()
            matches = []
            if len(segments) == 1:
                for source_usage, region in regions:
                    if source_usage != usage:
                        continue
                    for boundary in region.matching_boundaries(segments[0]):
                        matches.append({
                            "matched_root": list(region.source_handles),
                            "matched_boundary": region.boundary_identity(boundary),
                            "root_excluded": bool(set(region.source_handles) & excluded_handles),
                            "containment": True, "geometry_equivalence": True,
                        })
            if not matches:
                retained.append(group)
                continue
            for handle in group.handles:
                suppressed[handle] = matches
        for index in range(debug_start, len(debug)):
            item = debug[index]
            if item.handle in suppressed and item.status == "read":
                debug[index] = replace(item, status="boundary_evidence", severity="info", detail=(
                    f"{AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY}; source_usage={usage}; "
                    "reason=geometry-equivalent duplicate of block source geometry; "
                    + json.dumps(suppressed[item.handle], ensure_ascii=False, sort_keys=True)
                ))
        return retained

    def _geometry_groups(
        self,
        role: str,
        layer: str,
        entities: Sequence[Any],
        debug: list[EntityDebugInfo],
        source_geometry: list[SourceGeometry],
        *,
        _scope_usages: Mapping[str, str] | None = None,
    ) -> list[_GeometryGroup]:
        groups: list[_GeometryGroup] = []
        ignored_text = 0
        scope_resolver = None
        if role == "corner_brace":
            try:
                from ezdxf.addons.drawing.properties import RenderContext
                scope_resolver = RenderContext(self.document)
            except Exception:
                # Property resolution is optional evidence, never geometry authority.
                pass
        for entity in entities:
            handle = str(getattr(entity.dxf, "handle", "") or f"NO_HANDLE_{len(groups)}")
            group = _GeometryGroup(
                key=f"{role}:{handle}",
                role=role,
                layer=layer,
                primitives=[],
                handles={handle},
                entity_types=set(),
                block_instances=[],
                root_handle=handle,
                root_entity_type=entity.dxftype(),
            )
            if entity.dxftype() in self.TEXT_TYPES:
                ignored_text += 1
                debug.append(
                    EntityDebugInfo(
                        role,
                        layer,
                        entity.dxftype(),
                        handle,
                        "preview_only" if role == "auxiliary" else "ignored",
                        "info",
                        detail=(
                            "文字僅保留於輔助底稿預覽，不參與構件辨識。"
                            if role == "auxiliary"
                            else "文字不參與構件辨識。"
                        ),
                    )
                )
                continue
            if role == "corner_brace":
                scope_leaves: list[tuple[_Primitive, _CornerBraceLeafScope]] = []
                self._extract_entity(
                    entity, group, debug, source_geometry, handle,
                    _scope_leaves=scope_leaves, _scope_resolver=scope_resolver,
                    _scope_usages=_scope_usages,
                )
                for primitive, leaf in scope_leaves:
                    primitive.scope_evidence = leaf
            else:
                self._extract_entity(entity, group, debug, source_geometry, handle)
            if group.primitives or entity.dxftype() in self.GEOMETRY_TYPES:
                groups.append(group)
        if ignored_text:
            debug.append(
                EntityDebugInfo(
                    role,
                    layer,
                    "TEXT_SUMMARY",
                    "",
                    "preview_only" if role == "auxiliary" else "ignored",
                    "info",
                    detail=(
                        f"共保留 {ignored_text} 個頂層文字供輔助底稿預覽。"
                        if role == "auxiliary"
                        else f"共略過 {ignored_text} 個 DXF 文字圖元。"
                    ),
                )
            )
        return groups

    def _extract_entity(
        self,
        entity: Any,
        group: _GeometryGroup,
        debug: list[EntityDebugInfo],
        source_geometry: list[SourceGeometry],
        root_handle: str,
        block_name: str = "",
        *,
        _scope_parents: tuple[Any, ...] = (),
        _scope_leaves: list[tuple[_Primitive, _CornerBraceLeafScope]] | None = None,
        _scope_resolver: Any = None,
        _scope_usages: Mapping[str, str] | None = None,
    ) -> None:
        entity_type = entity.dxftype()
        if group.root_handle is None and not group.root_entity_type:
            group.root_handle = root_handle
            group.root_entity_type = entity_type
        group.handles.add(root_handle)
        if entity_type in self.TEXT_TYPES:
            debug.append(
                EntityDebugInfo(
                    group.role,
                    group.layer,
                    entity_type,
                    root_handle,
                    "preview_only" if group.role == "auxiliary" else "ignored",
                    "info",
                    block_instance=block_name,
                    detail=(
                        "文字僅保留於輔助底稿預覽，不參與構件辨識。"
                        if group.role == "auxiliary"
                        else "文字不參與構件辨識。"
                    ),
                )
            )
            return
        group.entity_types.add(entity_type)
        try:
            if entity_type == "INSERT":
                info = BlockInstanceInfo(
                    root_handle,
                    str(entity.dxf.name),
                    _point(entity.dxf.insert),
                    float(entity.dxf.rotation),
                    float(entity.dxf.xscale),
                    float(entity.dxf.yscale),
                )
                group.block_instances.append(info)
                debug.append(EntityDebugInfo(group.role, group.layer, entity_type, root_handle, "expanded", "info", block_instance=info.block_name, detail="virtual_entities 已套用 insertion/rotation/scale 完整座標轉換。"))
                for child in entity.virtual_entities():
                    self._extract_entity(
                        child, group, debug, source_geometry, root_handle, info.block_name,
                        _scope_parents=(*_scope_parents, entity),
                        _scope_leaves=_scope_leaves, _scope_resolver=_scope_resolver,
                        _scope_usages=_scope_usages,
                    )
                return
            points: list[Point]
            closed = False
            source_width = 0.0
            if entity_type == "LINE":
                points = [_point(entity.dxf.start), _point(entity.dxf.end)]
            elif entity_type == "LWPOLYLINE":
                points = _lwpolyline_world_vertices(entity)
                closed = bool(entity.closed)
            elif entity_type == "POLYLINE":
                points = _polyline_world_vertices(entity)
                closed = bool(entity.is_closed)
            elif entity_type == "MLINE":
                points, source_width = _mline_center_path(entity)
                is_closed = getattr(entity, "is_closed", False)
                closed = bool(is_closed() if callable(is_closed) else is_closed)
            elif entity_type in {"SOLID", "TRACE"}:
                points = _solid_trace_world_vertices(entity)
                closed = True
            else:
                debug.append(EntityDebugInfo(group.role, group.layer, entity_type, root_handle, "unsupported", "info", block_instance=block_name, detail="非直線工程幾何，已略過。"))
                return
            if len(points) > 2 and _same_point(points[0], points[-1], 1e-6):
                points.pop()
                closed = True
            primitive = _Primitive(
                points,
                closed,
                entity_type,
                root_handle,
                source_width,
            )
            group.primitives.append(primitive)
            if _scope_leaves is not None:
                try:
                    leaf_scope = self._corner_brace_leaf_scope(
                        entity, group, _scope_parents, _scope_resolver, _scope_usages,
                    )
                except Exception:
                    # Optional metadata must never change geometry/error/debug output.
                    leaf_scope = _CornerBraceLeafScope(
                        group.key, issues=("metadata_conflict",),
                    )
                _scope_leaves.append((primitive, leaf_scope))
            if entity_type == "MLINE":
                # Recognition uses the computed ordered centre path, while the
                # gray DXF underlay should still look like the original MLINE
                # rails/end caps shown in CAD.
                virtual_count = 0
                for child in entity.virtual_entities():
                    if child.dxftype() != "LINE":
                        continue
                    source_geometry.append(
                        SourceGeometry(
                            group.role,
                            root_handle,
                            (
                                _point(child.dxf.start),
                                _point(child.dxf.end),
                            ),
                            False,
                            group.layer,
                            "MLINE",
                        )
                    )
                    virtual_count += 1
                if not virtual_count:
                    source_geometry.append(
                        SourceGeometry(
                            group.role,
                            root_handle,
                            tuple(points),
                            closed,
                            group.layer,
                            entity_type,
                        )
                    )
            else:
                source_geometry.append(
                    SourceGeometry(
                        group.role,
                        root_handle,
                        tuple(points),
                        closed,
                        group.layer,
                        entity_type,
                    )
                )
            debug.append(
                EntityDebugInfo(
                    group.role,
                    group.layer,
                    entity_type,
                    root_handle,
                    "read",
                    "info",
                    block_instance=block_name,
                    detail=(
                        f"已由 MLINE 外緣計算構件中線；寬度約 {source_width:.3f}。"
                        if entity_type == "MLINE"
                        else ""
                    ),
                )
            )
        except Exception as exc:
            debug.append(EntityDebugInfo(group.role, group.layer, entity_type, root_handle, "error", "error", block_instance=block_name, detail=str(exc)))

    def _corner_brace_leaf_scope(
        self, entity: Any, group: _GeometryGroup, parents: tuple[Any, ...],
        resolver: Any, usages: Mapping[str, str] | None,
    ) -> _CornerBraceLeafScope:
        """Describe existing expansion only; never transform or filter geometry."""
        from ezdxf.math import Matrix44

        original = getattr(entity, "origin_of_copy", None) or entity
        leaf_handle = str(original.dxf.get("handle", "") or "")
        path: list[str] = []
        issues: set[str] = set()
        proofs: list[tuple[str, str]] = []
        raw_parents = tuple(getattr(p, "origin_of_copy", None) or p for p in parents)
        for parent in raw_parents:
            handle = str(parent.dxf.get("handle", "") or "")
            if not handle:
                issues.add("leaf_path_unproved")
            path.append(handle)
            if parent.mcount > 1:
                issues.add("leaf_path_unproved")
            if parent.has_extension_dict:
                # Clipping visibility is not proven by virtual_entities.
                issues.add("visibility_unresolved")
        if not parents:
            path.append(str(group.root_handle or ""))
        if not leaf_handle or not path or path[0] != group.root_handle:
            issues.add("leaf_path_unproved")
        for parent, child in zip(raw_parents, (*raw_parents[1:], original)):
            block = parent.block()
            if block is None or child.dxf.get("owner") != block.block_record_handle:
                # ezdxf may flatten an unsupported nested transform. Do not guess its path.
                issues.add("leaf_path_unproved")
        if not path or path[-1] != leaf_handle:
            path.append(leaf_handle)
        source = "/".join(path)
        proofs.extend((("root", f"group:{group.key}"), ("leaf", f"DXF:{source}")))

        layer = usage = role = None
        style: tuple[tuple[str, str | float | int], ...] = ()
        visible = None
        hidden_reasons: tuple[str, ...] = ()
        pushed = 0
        if resolver is not None:
            try:
                parent_visible = True
                layer_records = []
                for parent in raw_parents:
                    properties = resolver.resolve_all(parent)
                    layer_record = self.document.layers.get(properties.layer)
                    layer_records.append(layer_record)
                    parent_visible &= properties.is_visible and not layer_record.is_off() and not layer_record.is_frozen()
                    resolver.push_state(properties)
                    pushed += 1
                properties = resolver.resolve_all(original)
                layer = str(properties.layer)
                # Renderer defaults cannot prove a missing layer.
                layer_records.append(self.document.layers.get(layer))
                usage = usages.get(layer) if usages is not None else None
                role = engineering_role(usage) if usage is not None else None
                visible = bool(parent_visible and properties.is_visible)
                if not visible:
                    hidden_reasons = tuple(reason for reason, hidden in (
                        ("layer_off", any(record.is_off() for record in layer_records)),
                        ("layer_frozen", any(record.is_frozen() for record in layer_records)),
                        ("entity_invisible", any(
                            item.dxf.get("invisible", 0) for item in (*raw_parents, original))),
                    ) if hidden)
                style = (
                    ("color", properties.color), ("linetype", properties.linetype_name),
                    ("pattern", repr(tuple(properties.linetype_pattern))),
                    ("lineweight", float(properties.lineweight)),
                    ("linetype_scale", float(properties.linetype_scale)),
                )
                ancestry = ";".join(
                    f"{p.dxf.get('handle', '')}:layer={p.dxf.layer}:color={p.dxf.color}:"
                    f"linetype={p.dxf.linetype}:lineweight={p.dxf.lineweight}"
                    for p in (*raw_parents, original)
                )
                proofs.extend((
                    ("layer", f"DXF inheritance:{ancestry}"),
                    ("usage", f"layer_classification:{layer}={usage}"),
                    ("style", f"DXF resolved:{ancestry}"),
                    ("visibility", f"DXF layer/parent visibility:{source}"),
                ))
            finally:
                for _ in range(pushed):
                    resolver.pop_state()
        else:
            issues.update(("style_unresolved", "visibility_unresolved"))

        matrix = parents[-1].matrix44() if parents else Matrix44()
        transform = tuple(float(value) for value in matrix)
        kind = entity.dxftype()
        if kind == "LINE":
            world_points = (entity.dxf.start, entity.dxf.end)
        elif kind == "LWPOLYLINE":
            world_points = tuple(entity.vertices_in_wcs())
        elif kind == "POLYLINE":
            world_points = tuple(entity.points_in_wcs())
        elif kind in {"SOLID", "TRACE"}:
            world_points = tuple(entity.wcs_vertices())
        else:
            world_points = ()
        world_z = tuple(float(point.z) for point in world_points)
        if (len(transform) != 16 or not world_z
                or not all(math.isfinite(v) for v in (*transform, *world_z))
                or len(set(world_z)) != 1):
            issues.add("transform_or_z_unproved")
        proofs.extend((("transform", f"ezdxf WCS instance:{source}"),
                       ("world_z", f"existing WCS {kind}:{source}")))
        return _CornerBraceLeafScope(
            root_key=group.key, leaf_handle=leaf_handle, instance_path=tuple(path),
            effective_layer=layer, usage=usage, role=role, style=style, visible=visible,
            transform=transform, world_z=world_z, proofs=tuple(sorted(proofs)),
            issues=tuple(sorted(issues)), hidden_reasons=hidden_reasons,
        )

    @staticmethod
    def _make_source_catalogue(
        candidates_by_role: Mapping[str, Sequence[_Candidate]],
    ) -> tuple[tuple[str, Waler | Strut | Brace | AuxiliaryComponent], ...]:
        """Materialize qualified geometry alternatives outside formal tables."""
        from .member_elevations import elevation_identity
        output = []
        for role, candidates in candidates_by_role.items():
            if role == "column":
                continue
            for candidate in candidates:
                if role == "waler":
                    member = DXFImporter._make_waler(0, candidate)
                elif role == "strut":
                    member = DXFImporter._make_strut(0, candidate)
                elif role == "brace":
                    member = DXFImporter._make_brace(0, candidate)
                elif role in {"beam", "corner_brace"}:
                    kind = Beam if role == "beam" else CornerBrace
                    member = DXFImporter._make_auxiliary(kind, "source", role, 0, candidate)
                else:
                    continue
                identity = elevation_identity(role, member)
                if identity is not None:
                    output.append((role, replace(member, id=f"source:{identity}")))
        return tuple(output)

    @staticmethod
    def _corner_brace_assembly_scope(group, contexts, elevation_context, tolerances):
        """Source-only adapter: actual existing assembly, no joined owner."""
        from .corner_brace_assembly import _corner_brace_assembly_context
        assembled = DXFImporter._merge_related_line_groups(
            group.constituent_groups, tolerances, elevation_context=elevation_context)
        return _corner_brace_assembly_context(group, contexts, elevation_context,
                                              assembled_groups=assembled)

    @staticmethod
    def _merge_related_line_groups(
        groups: Sequence[_GeometryGroup],
        tolerances: GeometryTolerances,
        *,
        elevation_context: ElevationContext | None = None,
    ) -> list[_GeometryGroup]:
        intrinsic = []
        claimed = set()
        if elevation_context is not None:
            # Source preparation may prove one complete contour before there
            # is a member elevation. Its rails are not independent members.
            for merged in DXFImporter._merge_related_line_groups(groups, tolerances):
                if not merged.constituent_groups or merged.role == "column":
                    continue
                owners = {elevation_context.assembly_owner(merged.role, group.handles)
                          for group in merged.constituent_groups} - {None}
                protected = {elevation_context.source_identity(merged.role, group)
                             for group in merged.constituent_groups} & elevation_context.preserved_subjects
                if len(owners) > 1 or len(protected) > 1:
                    continue
                candidate, messages = _candidate_from_group(merged, merged.role, tolerances)
                if candidate is None or candidate.recognition_method not in {"closed_outline_axis", "parallel_edges_midline"}:
                    continue
                segments = tuple(tuple(sorted(segment)) for primitive in merged.primitives for segment in primitive.segments())
                duplicate_evidence = len(set(segments)) != len(segments)
                unknown = any(not elevation_context.reading(merged.role, group).is_set
                              for group in merged.constituent_groups)
                if ((duplicate_evidence and unknown and not owners)
                        or any(message.severity in {"error", "critical"} for message in messages)):
                    merged.elevation_assembly_unresolved = True
                intrinsic.append(merged)
                claimed.update(id(group) for group in merged.constituent_groups)
            groups = tuple(group for group in groups if id(group) not in claimed)
        line_groups = [
            group
            for group in groups
            if (
                str(group.root_entity_type).strip().upper() != "INSERT"
                and len(group.primitives) == 1
                and group.primitives[0].entity_type == "LINE"
            )
        ]
        others = [*intrinsic, *(group for group in groups if group not in line_groups)]
        unseen = set(range(len(line_groups)))
        while unseen:
            seed = unseen.pop()
            component = {seed}
            queue = [seed]
            while queue:
                current = queue.pop()
                current_line = line_groups[current].primitives[0].segments()[0]
                related = []
                for candidate in list(unseen):
                    if elevation_context is not None:
                        current_group, candidate_group = line_groups[current], line_groups[candidate]
                        owner = elevation_context.assembly_owner(current_group.role, current_group.handles)
                        same_assembly = owner is not None and owner == elevation_context.assembly_owner(
                            candidate_group.role, candidate_group.handles,
                        )
                        if not same_assembly and not elevation_context.can_consolidate(
                            current_group.role, current_group, candidate_group,
                        ):
                            continue
                    candidate_line = line_groups[candidate].primitives[0].segments()[0]
                    endpoints_touch = any(
                        _same_point(a, b, tolerances.endpoint_tolerance_mm)
                        for a in current_line
                        for b in candidate_line
                    )
                    # Separate parallel LINE entities may already be valid
                    # engineering centrelines.  Merge them only when endpoint
                    # connectivity supplies the missing outline/end-cap
                    # evidence; INSERT children are already in one group.
                    if endpoints_touch:
                        related.append(candidate)
                for candidate in related:
                    unseen.remove(candidate)
                    component.add(candidate)
                    queue.append(candidate)
            if len(component) == 1:
                others.append(line_groups[seed])
                continue
            merged_groups = [line_groups[index] for index in component]
            merged = _GeometryGroup(
                key="+".join(sorted(group.key for group in merged_groups)),
                role=merged_groups[0].role,
                layer=merged_groups[0].layer,
                primitives=[
                    primitive
                    for group in merged_groups
                    for primitive in group.primitives
                ],
                handles=set().union(*(group.handles for group in merged_groups)),
                entity_types=set().union(
                    *(group.entity_types for group in merged_groups)
                ),
                block_instances=[
                    instance
                    for group in merged_groups
                    for instance in group.block_instances
                ],
                root_handle=None,
                root_entity_type="LINE",
                constituent_groups=tuple(merged_groups),
            )
            others.append(merged)
        return others

    @staticmethod
    def _validate_one_model_per_source(
        candidates_by_role: Mapping[str, Sequence[_Candidate]],
        messages: list[ValidationMessage],
        *, _corner_brace_routes=None,
    ) -> None:
        for role, candidates in candidates_by_role.items():
            if role == "corner_brace_evidence":
                continue
            owners: dict[str, list[_Candidate]] = defaultdict(list)
            for candidate in candidates:
                for handle in candidate.handles:
                    owners[handle].append(candidate)
            for handle, source_candidates in owners.items():
                count = len(source_candidates)
                if count <= 1:
                    continue
                if (role == "waler" and count == 2
                        and all(candidate.double_waler is not None for candidate in source_candidates)
                        and len({candidate.double_waler.assembly_key for candidate in source_candidates}) == 1
                        and {candidate.double_waler.slot for candidate in source_candidates} == {0, 1}):
                    continue
                if role == 'corner_brace' and _corner_brace_routes is not None:
                    from .corner_brace_activation import _CornerBraceRecognitionOperation
                    if (type(_corner_brace_routes) is _CornerBraceRecognitionOperation
                            and _corner_brace_routes.independent_source_models(source_candidates, handle)):
                        continue
                if role == "corner_brace" and all(
                    candidate.recognition_method
                    in {
                        "connection_plate_midpoints",
                        "connection_face_midpoints",
                        "brace_centerline_intersections",
                        "corner_brace_complete_tracks",
                        "occluded_parallel_rails",
                    }
                    for candidate in source_candidates
                ):
                    # A fabrication INSERT legitimately contains the left and
                    # right corner braces around one Strut.
                    continue
                if role == "corner_brace" and _corner_brace_routes is not None:
                    from .corner_brace_activation import _CornerBraceRecognitionOperation
                    if type(_corner_brace_routes) is _CornerBraceRecognitionOperation:
                        # Its connector lines must keep their original stops (D2).
                        _corner_brace_routes.record_source_model_conflict(handle)
                if (
                    role == "beam"
                    and count == 2
                    and len(
                        {
                            candidate.joist_assembly_key
                            for candidate in source_candidates
                        }
                    )
                    == 1
                    and "" not in {
                        candidate.joist_assembly_key
                        for candidate in source_candidates
                    }
                    and {
                        candidate.joist_axis_slot
                        for candidate in source_candidates
                    }
                    == {0, 1}
                ):
                    continue
                messages.append(
                    ValidationMessage(
                        "critical",
                        "MULTIPLE_MODELS_FROM_ONE_SOURCE",
                        f"來源 {handle} 產生 {count} 個工程模型。",
                        role,
                        (handle,),
                    )
                )

    @classmethod
    def _build_joist_context(
        cls,
        candidates_by_role: Mapping[str, Sequence[_Candidate]],
        tolerances: GeometryTolerances,
    ) -> JoistContextSnapshot:
        """Freeze formal upstream geometry before Beam recognition starts."""

        struts = tuple(
            cls._make_strut(index, candidate)
            for index, candidate in enumerate(
                candidates_by_role.get("strut", ()),
                1,
            )
        )
        braces = tuple(
            cls._make_brace(index, candidate)
            for index, candidate in enumerate(
                candidates_by_role.get("brace", ()),
                1,
            )
            if candidate.brace_terminal_verdict is not None
            and candidate.brace_terminal_verdict.is_resolved
        )
        columns = tuple(
            cls._make_auxiliary(Column, "C", "column", index, candidate)
            for index, candidate in enumerate(
                candidates_by_role.get("column", ()),
                1,
            )
        )
        _struts, associated_columns, _beams, _associations, _messages = (
            associate_components_to_struts(
                struts,
                columns,
                (),
                tolerances,
            )
        )
        return JoistContextSnapshot(
            struts=tuple(
                JoistMemberReference(
                    strut.id,
                    strut.world_start or strut.start,
                    strut.world_end or strut.end,
                    strut.source_handles,
                    strut.source_width,
                )
                for strut in struts
            ),
            braces=tuple(
                JoistMemberReference(
                    brace.id,
                    brace.world_start or brace.start,
                    brace.world_end or brace.end,
                    brace.source_handles,
                    brace.source_width,
                )
                for brace in braces
            ),
            column_stations=tuple(
                JoistColumnStationReference(
                    column.id,
                    column.associated_strut_id,
                    float(column.association_station),
                )
                for column in associated_columns
                if column.associated_strut_id
                and column.association_station is not None
            ),
        )

    @staticmethod
    def _make_waler(index: int, candidate: _Candidate) -> Waler:
        line_candidates = _engineering_line_candidates("waler", candidate)
        return Waler(
            f"W{index}", candidate.start, candidate.end, candidate.layer,
            tuple(sorted(candidate.handles)), tuple(sorted(candidate.entity_types)),
            candidate.recognition_method, candidate.centerline_computed,
            candidate.source_width, candidate.confidence,
            tuple(dict.fromkeys(candidate.warnings)), tuple(candidate.block_instances),
            line_candidates=line_candidates,
            selected_candidate_id=line_candidates[0].id,
            material_spec=candidate.material_spec,
            material_spec_source=candidate.material_spec_source,
            contact_face_state=candidate.waler_contact_face_state,
            engineering_line_authority=candidate.waler_engineering_line_authority,
            source_width_state=candidate.waler_source_width_state,
            split_subject=candidate.split_subject,
            double_waler=candidate.double_waler,
        )

    @staticmethod
    def _make_strut(index: int, candidate: _Candidate) -> Strut:
        line_candidates = _engineering_line_candidates("strut", candidate)
        return Strut(
            f"S{index}", candidate.start, candidate.end, candidate.layer,
            tuple(sorted(candidate.handles)), tuple(sorted(candidate.entity_types)),
            candidate.recognition_method, candidate.centerline_computed,
            candidate.source_width, "", "", candidate.confidence,
            tuple(dict.fromkeys(candidate.warnings)), tuple(candidate.block_instances),
            line_candidates=line_candidates,
            selected_candidate_id=line_candidates[0].id,
            source_axis_supported=bool(
                candidate.handles
                and _length(
                    *(candidate.recognized_axis or (candidate.start, candidate.end))
                )
                > 0
            ),
            terminal_topology_authoritative=True,
            terminal_topology=candidate.waler_terminal_topology,
        )

    @staticmethod
    def _make_brace(index: int, candidate: _Candidate) -> Brace:
        line_candidates = _engineering_line_candidates("brace", candidate)
        return Brace(
            f"B{index}", candidate.start, candidate.end, candidate.layer,
            tuple(sorted(candidate.handles)), tuple(sorted(candidate.entity_types)),
            candidate.recognition_method, candidate.centerline_computed,
            candidate.source_width, "", "", candidate.confidence,
            tuple(dict.fromkeys(candidate.warnings)), tuple(candidate.block_instances),
            line_candidates=line_candidates,
            selected_candidate_id=line_candidates[0].id,
        )

    @staticmethod
    def _make_auxiliary(
        component_type: type[AuxiliaryComponent],
        prefix: str,
        role: str,
        index: int,
        candidate: _Candidate,
    ) -> AuxiliaryComponent:
        line_candidates = _engineering_line_candidates(role, candidate)
        reference_point = candidate.reference_point or _midpoint(
            candidate.start,
            candidate.end,
        )
        beam_path_changes: dict[str, Any] = {}
        if issubclass(component_type, Beam):
            world_path = candidate.path_points or (
                candidate.start,
                candidate.end,
            )
            beam_id = f"{prefix}{index}"
            beam_path_changes = {
                "world_path": tuple(world_path),
                "local_path": tuple(world_path),
                "path": tuple(world_path),
                "joist_assembly_key": candidate.joist_assembly_key,
                "joist_axis_slot": candidate.joist_axis_slot,
                "crossings": tuple(
                    BeamCrossing(
                        beam_id,
                        contact.member_id,
                        contact.point,
                        contact.point,
                        contact.member_station,
                        0,
                        _distance(contact.source_contact_point, contact.point),
                        contact.recognition_method,
                        contact.source_contact_point,
                        contact.source_contact_point,
                    )
                    for contact in candidate.joist_contacts
                    if contact.member_role == "strut"
                ),
                "brace_contacts": tuple(
                    BeamBraceContact(
                        beam_id,
                        contact.member_id,
                        contact.point,
                        contact.point,
                        0,
                        contact.recognition_method,
                    )
                    for contact in candidate.joist_contacts
                    if contact.member_role == "brace"
                ),
            }
        corner_brace_changes: dict[str, Any] = {}
        if issubclass(component_type, CornerBrace):
            selected_assessment = next(
                (
                    assessment
                    for assessment in candidate.corner_brace_relationship_assessments
                    if assessment.hard_valid
                    and assessment.classification
                    == candidate.corner_brace_candidate_kind
                ),
                None,
            )
            corner_brace_changes = {
                "body_geometry_evidence": candidate.corner_brace_body_evidence,
                "relationship_assessment": selected_assessment,
            }
        return component_type(
            f"{prefix}{index}",
            candidate.start,
            candidate.end,
            candidate.layer,
            tuple(sorted(candidate.handles)),
            tuple(sorted(candidate.entity_types)),
            candidate.recognition_method,
            candidate.centerline_computed,
            candidate.source_width,
            candidate.confidence,
            tuple(dict.fromkeys(candidate.warnings)),
            tuple(candidate.block_instances),
            line_candidates=line_candidates,
            selected_candidate_id=line_candidates[0].id,
            reference_point=reference_point,
            world_reference_point=reference_point,
            local_reference_point=reference_point,
            **corner_brace_changes,
            **beam_path_changes,
        )

    @staticmethod
    def _finalize_debug(
        debug: Sequence[EntityDebugInfo],
        members: Sequence[Waler | Strut | Brace | AuxiliaryComponent],
    ) -> tuple[EntityDebugInfo, ...]:
        outputs: dict[tuple[str, str], list[str]] = defaultdict(list)
        for member in members:
            if isinstance(member, Waler):
                role = "waler"
            elif isinstance(member, Strut):
                role = "strut"
            elif isinstance(member, Brace):
                role = "brace"
            elif isinstance(member, Column):
                role = "column"
            elif isinstance(member, Beam):
                role = "beam"
            else:
                role = "corner_brace"
            for handle in member.source_handles:
                outputs[(role, handle)].append(member.id)
        result = []
        for item in debug:
            ids = tuple(dict.fromkeys(outputs.get((item.role, item.handle), ())))
            status = "converted" if ids and item.status in {"read", "expanded"} else item.status
            result.append(replace(item, status=status, output_ids=ids))
        return tuple(result)


def read_dxf_layers(file_path: str | Path) -> list[str]:
    return list(DXFImporter(file_path).read().layer_names)


def import_dxf(
    file_path: str | Path,
    *,
    strut_layer: str | None = None,
    waler_layer: str | None = None,
    brace_layer: str | None = None,
    layer_roles: Mapping[str, str] | None = None,
    endpoint_tolerance: float | None = None,
    tolerances: GeometryTolerances | None = None,
    coordinate_system: CoordinateSystem | None = None,
    material_specs: Sequence[Mapping[str, Any]] = (),
    excluded_sources: Sequence[ExcludedSource | Mapping[str, Any]] = (),
) -> DXFImportResult:
    return DXFImporter(file_path, tolerances=tolerances).read().convert(
        strut_layer=strut_layer,
        waler_layer=waler_layer,
        brace_layer=brace_layer,
        layer_roles=layer_roles,
        endpoint_tolerance=endpoint_tolerance,
        coordinate_system=coordinate_system,
        material_specs=material_specs,
        excluded_sources=excluded_sources,
    )


Y1A_LAYER_MAPPING = {
    "L-SITE-WALL": "連續壁",
    "ES-圍令L1H350x350": "圍令（第一層）",
    "ES-LH350x350": "支撐",
    "ES-大斜撐_支撐350x350": "斜撐",
    "!T1 (站體)_角撐": "角撐",
    "ES-中間樁NO": "中間柱",
    "ES-C250x90": "托梁",
    "DIM-軸線U": "輔助線",
    "DIM-軸線X": "輔助線",
}

# Legacy mapping retained for explicit callers and regression fixtures only.
Y29_LAYER_MAPPING = {
    "圍令": "圍令（第一層）",
    "支撐": "支撐",
    "斜撐": "斜撐",
    "細線": "連續壁",
    "s": "中間柱",
    "S-GRID": "輔助線",
    "S-GRID-IDEN": "輔助線",
    "壓梁": "托梁",
    "壓樑": "托梁",
    "角撐": "角撐",
}

Y29_FIRST_FLOOR_LAYER_MAPPING = {
    "ES-壓樑": "托梁",
    "ES-LH350x350": "支撐",
    "ES-C300x90": "托梁",
    "ES-(大斜撐)_支撐": "斜撐",
    "第一層圍令": "圍令（第一層）",
    "ES_角撐": "角撐",
    "ES_角撐400": "角撐",
    "第二層圍令": "圍令（第二層）",
    "ES-圍令RC": "圍令（第二層）",
    "ES-托梁": "托梁",
    "ES-圍令背填": "連續壁",
    "SE-DW": "輔助線",
}

Y05_LAYER_MAPPING = {
    "I-WALL": "連續壁",
    "0": "連續壁",
    "圍令": "圍令（第一層）",
    "支撐": "支撐",
    "托梁": "托梁",
    "斜撐": "斜撐",
    "S-BEAM": "角撐",
    "S-GRID": "輔助線",
    "S-GRID-IDEN": "輔助線",
    "S-COLS": "中間柱",
}

Y05_THIRD_FLOOR_LAYER_MAPPING = {
    "S-COLS": "中間柱",
    "S-BEAM": "連續壁",
    "S-GRID": "輔助線",
    "S-GRID-IDEN": "輔助線",
    "支撐": "支撐",
    "圍令": "圍令（第一層）",
    "角撐": "角撐",
    "托梁": "托梁",
}

# Backwards-compatible name for the original Y1A defaults.  The import dialog
# uses default_layer_mapping_for_file() so these defaults never leak to an
# unrelated DXF merely because it contains the same layer name.
DEFAULT_LAYER_MAPPING = Y1A_LAYER_MAPPING

LAYER_MAPPING_BY_FILENAME = {
    "y1a擋土支撐簡化版.dxf": Y1A_LAYER_MAPPING,
    "y29第一層.dxf": Y29_FIRST_FLOOR_LAYER_MAPPING,
    "670-co-y05-fw-圖紙 - 005 - y05站 安全支撐系統 第一層支撐平面圖.dxf": Y05_LAYER_MAPPING,
    "y05第三層支撐平面圖.dxf": Y05_THIRD_FLOOR_LAYER_MAPPING,
}

LAYER_MAPPING_BY_PROJECT_CODE = {
    "y1a": Y1A_LAYER_MAPPING,
    "y05": Y05_LAYER_MAPPING,
}


def default_layer_mapping_for_file(file_path: str | Path) -> Mapping[str, str]:
    """Return defaults for a known DXF filename or unambiguous project code."""

    filename = Path(file_path).name.casefold()
    exact_mapping = LAYER_MAPPING_BY_FILENAME.get(filename)
    if exact_mapping is not None:
        return exact_mapping

    project_codes = {
        code
        for code in ("y1a", "y29", "y05")
        if re.search(rf"(?<![a-z0-9]){re.escape(code)}(?![a-z0-9])", filename)
    }
    if len(project_codes) != 1:
        return {}
    return LAYER_MAPPING_BY_PROJECT_CODE.get(project_codes.pop(), {})
