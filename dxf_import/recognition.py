"""Recognize engineering axes and sections from DXF primitives."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from types import SimpleNamespace
import copy
import json
import math
from typing import Any, Mapping, MutableMapping, Sequence

from .double_waler_models import DoubleWalerMember
from .waler_identity import WalerSubjectKey, waler_reference_identity
from .corner_brace_scope import _CornerBraceLeafScope, _CornerBraceScopeDecision

from .block_member_recognition import (
    BlockMemberPrimitive,
    BlockMemberRecognitionInput,
    BlockMemberRecognitionStatus,
    WalerSpanReference,
    brace_body_width_is_eligible,
    brace_outline_centerline,
    recognize_component_like_member,
    recognize_component_like_strut,
)
from .joist_recognition import (
    JoistContact,
    JoistContextSnapshot,
    JoistPrimitive,
    JoistRecognitionInput,
    JoistRecognitionStatus,
    recognize_bim_joist,
)
from .geometry import (
    Point,
    _angle_difference_deg,
    _closest_points_between_segments,
    _cross,
    _distance,
    _dot,
    _length,
    _line_distance,
    _line_segment_intersection_point,
    _line_separation,
    _midpoint,
    _ordered_line,
    _paths_duplicate,
    _point,
    _project_onto_segment,
    _projection_overlap_ratio,
    _same_line,
    _same_point,
    _segment_distance,
    _supporting_line_separation,
    _unit,
    _vector,
)
from .models import (
    BlockInstanceInfo,
    CornerBraceBodyGeometryEvidence,
    CornerBraceBodyRelationshipAssessment,
    EngineeringLineCandidate,
    GeometryTolerances,
    StrutTerminalTopology,
    ValidationMessage,
)
from .corner_brace_recognition import (
    CornerBraceSourceSegment,
    _finite_member_from_candidate,
    _probe_corner_brace_finite_relationships,
    _relationship_extensions,
    _same_waler_contact_position,
    assess_corner_brace_relationship,
    build_corner_brace_body_hypotheses,
    select_corner_brace_body_outcome,
)
from .corner_brace_end_plate_ownership import (
    EndPlateOwnershipAssessment,
    classify_corner_brace_end_plates,
)
from .waler_contact_face import (
    BraceTerminalVerdict,
    MemberGeometryFacts,
    NUMERICAL_GEOMETRY_PRECISION_MM,
    TerminalIdentityState,
    WalerContactResolution,
    WalerEnvelopeFacts,
    WalerEnvelopeStatus,
    build_brace_terminal_verdicts,
    build_member_terminal_evidence,
    build_planar_side_evidence,
    extract_waler_envelope_facts,
    find_significant_waler_overlaps,
    find_waler_overlap_competitions,
    resolve_waler_contact_faces,
)


BIM_BLOCK_WHOLE_AXIS_METHOD = "bim_block_whole_axis"
BIM_JOIST_SINGLE_AXIS_METHOD = "bim_joist_single_axis"
BIM_JOIST_PAIRED_AXIS_METHOD = "bim_joist_paired_axis"


@dataclass
class _Primitive:
    points: list[Point]
    closed: bool
    entity_type: str
    source_handle: str
    source_width: float = 0.0
    scope_evidence: _CornerBraceLeafScope | None = field(default=None, compare=False, repr=False)

    def segments(self) -> list[tuple[Point, Point]]:
        pairs = list(zip(self.points, self.points[1:]))
        if self.closed and len(self.points) > 2:
            pairs.append((self.points[-1], self.points[0]))
        return [(a, b) for a, b in pairs if _distance(a, b) > 1e-9]


@dataclass
class _GeometryGroup:
    key: str
    role: str
    layer: str
    primitives: list[_Primitive]
    handles: set[str]
    entity_types: set[str]
    block_instances: list[BlockInstanceInfo]
    root_handle: str | None = None
    root_entity_type: str = ""
    constituent_groups: tuple[_GeometryGroup, ...] = ()
    elevation_assembly_unresolved: bool = False
    scope_evidence: _CornerBraceScopeDecision | None = field(default=None, compare=False, repr=False)


@dataclass
class _Candidate:
    start: Point
    end: Point
    recognition_method: str
    centerline_computed: bool
    source_width: float
    confidence: float
    layer: str
    handles: set[str]
    entity_types: set[str]
    block_instances: list[BlockInstanceInfo]
    source_keys: set[str]
    warnings: list[str]
    boundary_lines: tuple[tuple[Point, Point], ...] = ()
    recognized_axis: tuple[Point, Point] | None = None
    reference_point: Point | None = None
    path_points: tuple[Point, ...] = ()
    source_points: tuple[Point, ...] = ()
    material_spec: str = ""
    material_spec_source: str = ""
    selected_waler_source_handles: tuple[tuple[str, ...], ...] = ()
    waler_intersections: tuple[Point, ...] = ()
    joist_assembly_key: str = ""
    joist_axis_slot: int | None = None
    joist_contacts: tuple[JoistContact, ...] = ()
    waler_envelope_facts: tuple[WalerEnvelopeFacts, ...] = ()
    elevation_sources: tuple[str, ...] = ()
    waler_terminal_source_handles: tuple[
        tuple[str, tuple[str, ...], str], ...
    ] = ()
    waler_terminal_blocked: bool = False
    brace_terminal_verdict: BraceTerminalVerdict | None = None
    waler_terminal_topology: tuple[StrutTerminalTopology, ...] = ()
    waler_contact_face_state: str = "provisional"
    waler_source_width_state: str = "unknown"
    selected_rail_lines: tuple[tuple[Point, Point], ...] = ()
    corner_brace_candidate_kind: str = ""
    corner_brace_group_key: str = ""
    corner_brace_evidence: tuple[str, ...] = ()
    corner_brace_body_evidence: CornerBraceBodyGeometryEvidence | None = None
    corner_brace_admission_evidence: Any | None = None
    corner_brace_body_disposition: Any | None = None
    corner_brace_contact_position_evidence: Any | None = None
    corner_brace_relationship_assessments: tuple[
        CornerBraceBodyRelationshipAssessment, ...
    ] = ()
    corner_brace_occluding_lines: tuple[tuple[Point, Point], ...] = ()
    corner_brace_body_resolution: str = "unique"
    corner_brace_end_plate_ownership: EndPlateOwnershipAssessment | None = None
    corner_brace_finite_trace: object | None = None
    split_subject: WalerSubjectKey | None = None
    double_waler: DoubleWalerMember | None = None
    selected_waler_subjects: tuple[WalerSubjectKey, ...] = ()
    waler_terminal_subjects: tuple[tuple[str, WalerSubjectKey | None], ...] = ()
    waler_engineering_line_authority: str = "automatic"
    waler_usage_scope: str = ""


@dataclass(frozen=True)
class _CornerBraceRailHypothesis:
    """Measured rail-pair evidence before it becomes a formal candidate."""

    first_index: int
    second_index: int
    first: tuple[Point, Point]
    second: tuple[Point, Point]
    separation: float
    projection_overlap_ratio: float
    length_ratio: float
    start_plate: tuple[int, tuple[Point, Point], float] | None = None
    end_plate: tuple[int, tuple[Point, Point], float] | None = None
    score: float = 0.0
    occlusion_evidence: tuple[tuple[Point, Point], ...] = ()
    rejection_reasons: tuple[str, ...] = ()

    @property
    def selected_rail_lines(self) -> tuple[tuple[Point, Point], ...]:
        return tuple(
            sorted(
                (
                    _ordered_line(*self.first),
                    _ordered_line(*self.second),
                )
            )
        )


@dataclass(frozen=True)
class _BlockMemberRouteResult:
    """Importer-facing result for one eligible root INSERT source scope."""

    handled: bool
    candidate: _Candidate | None = None
    messages: tuple[ValidationMessage, ...] = ()


@dataclass(frozen=True)
class _BIMJoistRouteResult:
    """Importer-facing result for one Beam-role root INSERT."""

    handled: bool
    candidates: tuple[_Candidate, ...] = ()
    messages: tuple[ValidationMessage, ...] = ()
    source_candidates: tuple[_Candidate, ...] = ()


def _route_bim_joist_block(
    group: _GeometryGroup,
    tolerances: GeometryTolerances,
    context: JoistContextSnapshot,
    *,
    elevation_context=None,
) -> _BIMJoistRouteResult:
    """Translate a pure BIM Joist outcome without fallback guessing."""

    root_handle = str(group.root_handle or "").strip()
    if (
        group.role != "beam"
        or str(group.root_entity_type).strip().upper() != "INSERT"
        or not root_handle
    ):
        return _BIMJoistRouteResult(False)
    source = JoistRecognitionInput(
        root_handle,
        "INSERT",
        "beam",
        tuple(
            JoistPrimitive(
                tuple(primitive.points),
                primitive.closed,
                primitive.entity_type,
                primitive.source_handle,
                primitive.source_width,
            )
            for primitive in group.primitives
        ),
    )
    if elevation_context is not None:
        def eligible(axis, member, role):
            subject = SimpleNamespace(source_handles=(root_handle,),
                                      joist_assembly_key=root_handle, joist_axis_slot=axis.slot)
            return elevation_context.compatible("beam", subject, role, member)
        context = replace(context, eligible_contact=eligible)
    outcome = recognize_bim_joist(source, context, tolerances)
    if outcome.status is JoistRecognitionStatus.NOT_APPLICABLE:
        return _BIMJoistRouteResult(False)
    source_candidates = ()
    if outcome.axes:
        method = (
            BIM_JOIST_PAIRED_AXIS_METHOD
            if len(outcome.axes) == 2
            else BIM_JOIST_SINGLE_AXIS_METHOD
        )
        source_points = tuple(
            dict.fromkeys(
                point
                for primitive in group.primitives
                for point in primitive.points
            )
        )
        candidates = tuple(
            _Candidate(
                axis.start,
                axis.end,
                method,
                True,
                axis.source_width,
                1.0,
                group.layer,
                {root_handle},
                set(group.entity_types),
                list(group.block_instances),
                {f"{group.key}:joist-axis:{axis.slot}"},
                [],
                recognized_axis=axis.segment,
                path_points=axis.segment,
                source_points=source_points,
                joist_assembly_key=root_handle,
                joist_axis_slot=axis.slot,
                joist_contacts=tuple(
                    contact
                    for contact in outcome.contacts
                    if contact.axis_slot == axis.slot
                ),
            )
            for axis in outcome.axes
        )
        source_candidates = candidates
        if outcome.status in {JoistRecognitionStatus.RECOGNIZED_SINGLE, JoistRecognitionStatus.RECOGNIZED_PAIR}:
            return _BIMJoistRouteResult(True, candidates)

    if (
        outcome.diagnostic_code == "BIM_JOIST_WHOLE_SOURCE_AXIS_FAILED"
        and not outcome.axes
    ):
        # A Beam-layer fabrication detail sharing the parent INSERT layer is
        # not itself an unresolved Joist.  It remains visible as source
        # geometry but must not fall through to generic line recognition.
        return _BIMJoistRouteResult(
            True,
            messages=(
                ValidationMessage(
                    "info",
                    "BIM_JOIST_DETAIL_IGNORED",
                    "Beam 圖層圖塊未形成完整 C 型托梁拓樸，保留為來源細節且不建立托梁。",
                    "beam",
                    (root_handle,),
                ),
            ),
        )
    severity = (
        "critical"
        if outcome.status is JoistRecognitionStatus.AMBIGUOUS
        else "error"
    )
    return _BIMJoistRouteResult(
        True,
        messages=(
            ValidationMessage(
                severity,
                outcome.diagnostic_code or "BIM_JOIST_RECOGNITION_FAILED",
                "BIM 托梁無法由完整來源幾何與正式上游構件唯一建立工程結果。",
                "beam",
                (root_handle,),
            ),
        ),
        source_candidates=source_candidates,
    )


def _route_component_like_member_block_with(
    group: _GeometryGroup,
    tolerances: GeometryTolerances,
    recognizer,
    *,
    waler_context: Sequence[WalerSpanReference] | None = None,
) -> _BlockMemberRouteResult:
    """Translate one eligible root recognition outcome into importer data."""

    root_handle = str(group.root_handle or "").strip()
    if (
        str(group.root_entity_type).strip().upper() != "INSERT"
        or not root_handle
    ):
        return _BlockMemberRouteResult(False)

    source = BlockMemberRecognitionInput(
        root_handle=root_handle,
        root_entity_type="INSERT",
        role=group.role,
        primitives=tuple(
            BlockMemberPrimitive(
                points=tuple(primitive.points),
                closed=primitive.closed,
                entity_type=primitive.entity_type,
                source_handle=primitive.source_handle,
                source_width=primitive.source_width,
            )
            for primitive in group.primitives
        ),
    )
    outcome = (
        recognizer(source, tolerances)
        if waler_context is None
        else recognizer(
            source,
            tolerances,
            waler_context=tuple(waler_context),
        )
    )
    if outcome.status is BlockMemberRecognitionStatus.NOT_APPLICABLE:
        return _BlockMemberRouteResult(False)
    if outcome.status is BlockMemberRecognitionStatus.RECOGNIZED:
        assert outcome.whole_axis is not None
        candidate = _Candidate(
            *outcome.whole_axis,
            BIM_BLOCK_WHOLE_AXIS_METHOD,
            True,
            outcome.representative_width,
            outcome.confidence,
            group.layer,
            {root_handle},
            set(group.entity_types),
            list(group.block_instances),
            {group.key},
            [],
            recognized_axis=outcome.whole_axis,
            source_points=tuple(
                dict.fromkeys(
                    point
                    for primitive in group.primitives
                    for point in primitive.points
                )
            ),
            selected_waler_source_handles=(
                outcome.selected_waler_source_handles
            ),
            waler_intersections=outcome.waler_intersections,
        )
        if waler_context and outcome.selected_waler_source_handles:
            roots, subjects = [], []
            for handles, point in zip(outcome.selected_waler_source_handles, outcome.waler_intersections):
                matches = tuple(reference for reference in waler_context
                                if reference.source_handles == handles
                                and _segment_distance(point, *reference.reference_segment) <= NUMERICAL_GEOMETRY_PRECISION_MM)
                if len(matches) == 1 and matches[0].waler_subject is not None:
                    subjects.append(matches[0].waler_subject)
                else:
                    roots.append(handles)
            candidate.selected_waler_source_handles = tuple(roots)
            candidate.selected_waler_subjects = tuple(subjects)
        return _BlockMemberRouteResult(True, candidate)

    member_label = "支撐" if group.role == "strut" else "斜撐"
    descriptions = {
        "BIM_BLOCK_CONFLICTING_WHOLE_AXES": (
            f"BIM 圖塊同時支持多個互相衝突的完整{member_label}軸，"
            "無法可靠決定單一工程線。"
        ),
        "BIM_BLOCK_WHOLE_EXTENT_UNRELIABLE": (
            f"BIM 圖塊具有{member_label}構件特徵，"
            "但無法由來源幾何可靠重建完整工程線。"
        ),
        "BRACE_BODY_WIDTH_TOO_SMALL": (
            "BIM 斜撐已量得本體寬度，但寬度未嚴格大於 250.0 mm，"
            "因此未建立正式斜撐。"
        ),
        "BIM_BLOCK_WALER_SPAN_INCOMPLETE": (
            "BIM 支撐軸線無法在來源幾何兩側各找到一支有限圍令，"
            "因此未建立正式支撐。"
        ),
        "BIM_BLOCK_WALER_SPAN_AMBIGUOUS": (
            "BIM 支撐軸線同側有距離相近的多支合法圍令，"
            "無法唯一決定支撐跨度。"
        ),
    }
    diagnostic_code = outcome.diagnostic_code
    contextual_handles = tuple(
        dict.fromkeys(
            handle
            for identity in outcome.selected_waler_source_handles
            for handle in identity
        )
    )
    contextual_suffix = (
        f"（候選圍令來源：{', '.join(contextual_handles)}）"
        if contextual_handles
        else ""
    )
    return _BlockMemberRouteResult(
        True,
        messages=(
            ValidationMessage(
                "error",
                diagnostic_code,
                descriptions.get(
                    diagnostic_code,
                    f"BIM 圖塊無法可靠辨識為單一完整{member_label}構件。",
                )
                + contextual_suffix,
                group.role,
                (root_handle,),
            ),
        ),
    )


def _route_component_like_member_block(
    group: _GeometryGroup,
    tolerances: GeometryTolerances,
) -> _BlockMemberRouteResult:
    """Route one supported Strut or Brace root INSERT by its own role."""

    if group.role not in {"strut", "brace"}:
        return _BlockMemberRouteResult(False)
    return _route_component_like_member_block_with(
        group,
        tolerances,
        recognize_component_like_member,
    )


def _route_component_like_strut_block(
    group: _GeometryGroup,
    tolerances: GeometryTolerances,
    *,
    waler_context: Sequence[WalerSpanReference] | None = None,
) -> _BlockMemberRouteResult:
    """Compatibility wrapper for the established Strut-only router."""

    if group.role != "strut":
        return _BlockMemberRouteResult(False)
    return _route_component_like_member_block_with(
        group,
        tolerances,
        recognize_component_like_strut,
        waler_context=waler_context,
    )


def _mline_center_path(entity: Any) -> tuple[list[Point], float]:
    """Return the geometric mid-path between the outermost MLINE rails.

    An MLINE vertex is its *reference* path, which can be justified to the top
    or bottom rail.  ``line_params`` already contains ezdxf's resolved style,
    scale, corner stretch and justification offsets, so averaging its extreme
    rail offsets yields the actual member centre without modifying the entity.
    """

    points: list[Point] = []
    widths: list[float] = []
    for vertex in entity.vertices:
        offsets = [
            float(parameters[0])
            for parameters in vertex.line_params
            if parameters and math.isfinite(float(parameters[0]))
        ]
        location = vertex.location
        if len(offsets) >= 2:
            bottom, top = min(offsets), max(offsets)
            center_offset = (bottom + top) / 2.0
            miter = vertex.miter_direction
            center = (
                float(location[0]) + float(miter[0]) * center_offset,
                float(location[1]) + float(miter[1]) * center_offset,
            )
            widths.append(top - bottom)
        else:
            center = _point(location)
        if not points or not _same_point(points[-1], center, 1e-9):
            points.append(center)
    # Corner miters stretch the offset distance; the smallest resolved span is
    # the perpendicular section width rather than that stretched miter length.
    source_width = min(widths) if widths else 0.0
    return points, source_width


def _lines_duplicate(
    first: tuple[Point, Point],
    second: tuple[Point, Point],
    tolerances: GeometryTolerances,
) -> bool:
    from bracing_optimizer.domain.member_duplicates import MemberDuplicatePolicy, lines_duplicate
    return lines_duplicate(first, second, MemberDuplicatePolicy(
        tolerances.parallel_angle_tolerance_deg, tolerances.duplicate_tolerance_mm,
        tolerances.endpoint_tolerance_mm))


def outline_centerline(
    points: Sequence[Point],
    tolerances: GeometryTolerances | None = None,
) -> tuple[Point, Point, float, float] | None:
    """Return arbitrary-angle long-axis centreline, width and confidence."""

    tolerances = tolerances or GeometryTolerances()
    values = list(points)
    if len(values) > 2 and _same_point(values[0], values[-1], 1e-6):
        values.pop()
    if len(values) < 4:
        return None
    edges = [
        (values[index], values[(index + 1) % len(values)])
        for index in range(len(values))
    ]
    # Prefer the midpoints of the two short end caps.  This also handles
    # outlines trimmed against perpendicular walers, where the two caps are
    # not parallel even though the member itself has a clear long axis.
    cap_pairs: list[tuple[float, tuple[Point, Point], tuple[Point, Point]]] = []
    for first_index, first in enumerate(edges):
        first_length = _length(*first)
        if first_length <= 1e-9 or first_length > tolerances.maximum_component_width_mm:
            continue
        for second_index in range(first_index + 1, len(edges)):
            if second_index - first_index in {1, len(edges) - 1}:
                continue
            second = edges[second_index]
            second_length = _length(*second)
            if second_length <= 1e-9 or second_length > tolerances.maximum_component_width_mm:
                continue
            if abs(first_length - second_length) > max(
                tolerances.width_tolerance_mm,
                max(first_length, second_length) * 0.15,
            ):
                continue
            start, end = _midpoint(*first), _midpoint(*second)
            axis_length = _distance(start, end)
            width = (first_length + second_length) / 2
            slenderness = axis_length / max(width, 1e-9)
            if slenderness >= tolerances.minimum_slenderness_ratio:
                cap_pairs.append((slenderness, first, second))
    if cap_pairs:
        slenderness, first_cap, second_cap = max(cap_pairs, key=lambda item: item[0])
        start, end = _midpoint(*first_cap), _midpoint(*second_cap)
        width = (_length(*first_cap) + _length(*second_cap)) / 2
        confidence = min(0.98, 0.88 + min(slenderness / 100, 0.10))
        start, end = _ordered_line(start, end)
        return start, end, width, confidence

    longest = max(edges, key=lambda edge: _length(*edge))
    axis = _unit(*longest)
    if axis is None:
        return None
    normal = -axis[1], axis[0]
    along = [_dot(point, axis) for point in values]
    across = [_dot(point, normal) for point in values]
    component_length = max(along) - min(along)
    width = max(across) - min(across)
    if width <= 1e-9:
        return None
    slenderness = component_length / width
    if slenderness < tolerances.minimum_slenderness_ratio:
        return None
    center_across = (max(across) + min(across)) / 2
    start = (
        axis[0] * min(along) + normal[0] * center_across,
        axis[1] * min(along) + normal[1] * center_across,
    )
    end = (
        axis[0] * max(along) + normal[0] * center_across,
        axis[1] * max(along) + normal[1] * center_across,
    )
    confidence = min(0.97, 0.85 + min(slenderness / 100, 0.12))
    return start, end, width, confidence


def _outline_long_boundary_lines(
    primitive: _Primitive,
    axis_line: tuple[Point, Point],
    tolerances: GeometryTolerances,
) -> tuple[tuple[Point, Point], ...]:
    """Return consolidated long faces for a closed member outline."""

    axis_length = _length(*axis_line)
    axis = _unit(*axis_line)
    if axis_length <= 1e-9 or axis is None:
        return ()
    normal = -axis[1], axis[0]
    across = [(_dot(point, normal), point) for point in primitive.points]
    low_side = min(value for value, _point_value in across)
    high_side = max(value for value, _point_value in across)
    side_tolerance = max(
        tolerances.collinear_tolerance_mm,
        (high_side - low_side) * 0.1,
    )
    consolidated: list[tuple[Point, Point]] = []
    for side in (low_side, high_side):
        side_along = [
            _dot(point, axis)
            for across_value, point in across
            if abs(across_value - side) <= side_tolerance
        ]
        if len(side_along) < 2:
            continue
        start_along, end_along = min(side_along), max(side_along)
        if end_along - start_along < axis_length * 0.5:
            continue
        consolidated.append(
            _ordered_line(
                (
                    axis[0] * start_along + normal[0] * side,
                    axis[1] * start_along + normal[1] * side,
                ),
                (
                    axis[0] * end_along + normal[0] * side,
                    axis[1] * end_along + normal[1] * side,
                ),
            )
        )
    if len(consolidated) == 2:
        return tuple(consolidated)

    # Fallback for an unusual outline whose long faces cannot be consolidated
    # by projection (for example, a heavily segmented imported polyline).
    candidates: list[tuple[Point, Point]] = []
    for segment in primitive.segments():
        if _length(*segment) < axis_length * 0.5:
            continue
        if _angle_difference_deg(axis_line, segment) > tolerances.parallel_angle_tolerance_deg:
            continue
        if (
            _projection_overlap_ratio(axis_line, segment)
            < tolerances.minimum_projection_overlap_ratio
        ):
            continue
        ordered = _ordered_line(*segment)
        if not any(_same_line(ordered, item) for item in candidates):
            candidates.append(ordered)
    candidates.sort(key=lambda item: _length(*item), reverse=True)
    return tuple(candidates)


def rectangle_centerline(
    points: Sequence[Point], tolerance: float = 1e-6
) -> tuple[Point, Point] | None:
    """Compatibility helper for callers that only need the centreline."""

    settings = GeometryTolerances(
        endpoint_tolerance_mm=max(tolerance, 1e-9),
        minimum_component_length_mm=0.0,
    )
    result = outline_centerline(points, settings)
    return None if result is None else (result[0], result[1])


def _column_section_candidate_from_group(
    group: _GeometryGroup,
    tolerances: GeometryTolerances,
) -> tuple[_Candidate | None, list[ValidationMessage]]:
    """Recognize a plan-view column section without treating it as a member axis.

    Column geometry is a horizontal section through a vertical member.  Its
    centroid is therefore the engineering reference used for Strut association;
    the principal line retained on the candidate is compatibility/diagnostic
    geometry only.
    """

    segments = [
        segment
        for primitive in group.primitives
        for segment in primitive.segments()
        if _length(*segment) > 1e-9
    ]
    if not segments:
        return None, []

    # A single LINE remains a supported legacy column representation.  Its
    # midpoint is the section reference point.
    if len(segments) == 1:
        start, end = _ordered_line(*segments[0])
        return (
            _Candidate(
                start,
                end,
                "existing_centerline",
                False,
                0.0,
                0.95,
                group.layer,
                set(group.handles),
                set(group.entity_types),
                list(group.block_instances),
                {group.key},
                [],
                ((start, end),),
                reference_point=_midpoint(start, end),
            ),
            [],
        )

    # Prefer the area centroid of closed section outlines.  Fall back to a
    # length-weighted boundary centroid for exploded/open LINE geometry.
    polygon_centroids: list[tuple[float, Point]] = []
    for primitive in group.primitives:
        if not primitive.closed or len(primitive.points) < 3:
            continue
        twice_area = 0.0
        centroid_x_numerator = 0.0
        centroid_y_numerator = 0.0
        polygon_segments = list(
            zip(
                primitive.points,
                (*primitive.points[1:], primitive.points[0]),
            )
        )
        for first, second in polygon_segments:
            cross = first[0] * second[1] - second[0] * first[1]
            twice_area += cross
            centroid_x_numerator += (first[0] + second[0]) * cross
            centroid_y_numerator += (first[1] + second[1]) * cross
        if abs(twice_area) <= 1e-9:
            continue
        polygon_centroids.append(
            (
                abs(twice_area) / 2,
                (
                    centroid_x_numerator / (3 * twice_area),
                    centroid_y_numerator / (3 * twice_area),
                ),
            )
        )

    # Treat every boundary segment as a uniform line element.  Its moments are
    # insensitive to how densely a polyline was segmented, unlike averaging
    # the raw vertices.
    total_length = sum(_length(*segment) for segment in segments)
    if total_length <= 1e-9:
        return None, []
    if polygon_centroids:
        total_area = sum(area for area, _centroid in polygon_centroids)
        center_x = sum(
            area * centroid[0] for area, centroid in polygon_centroids
        ) / total_area
        center_y = sum(
            area * centroid[1] for area, centroid in polygon_centroids
        ) / total_area
    else:
        center_x = sum(
            _length(*segment) * (segment[0][0] + segment[1][0]) / 2
            for segment in segments
        ) / total_length
        center_y = sum(
            _length(*segment) * (segment[0][1] + segment[1][1]) / 2
            for segment in segments
        ) / total_length
    center = (center_x, center_y)

    raw_xx = sum(
        _length(*segment)
        * (
            segment[0][0] ** 2
            + segment[0][0] * segment[1][0]
            + segment[1][0] ** 2
        )
        / 3
        for segment in segments
    ) / total_length
    raw_yy = sum(
        _length(*segment)
        * (
            segment[0][1] ** 2
            + segment[0][1] * segment[1][1]
            + segment[1][1] ** 2
        )
        / 3
        for segment in segments
    ) / total_length
    raw_xy = sum(
        _length(*segment)
        * (
            2 * segment[0][0] * segment[0][1]
            + segment[0][0] * segment[1][1]
            + segment[1][0] * segment[0][1]
            + 2 * segment[1][0] * segment[1][1]
        )
        / 6
        for segment in segments
    ) / total_length
    covariance_xx = max(0.0, raw_xx - center_x * center_x)
    covariance_yy = max(0.0, raw_yy - center_y * center_y)
    covariance_xy = raw_xy - center_x * center_y

    angle = 0.5 * math.atan2(
        2 * covariance_xy,
        covariance_xx - covariance_yy,
    )
    axis = (math.cos(angle), math.sin(angle))
    points = [point for segment in segments for point in segment]
    along = [_dot(_vector(center, point), axis) for point in points]
    normal = (-axis[1], axis[0])
    across = [_dot(_vector(center, point), normal) for point in points]
    start = (center_x + axis[0] * min(along), center_y + axis[1] * min(along))
    end = (center_x + axis[0] * max(along), center_y + axis[1] * max(along))
    start, end = _ordered_line(start, end)
    width = max(across) - min(across)
    trace = covariance_xx + covariance_yy
    discriminant = math.hypot(
        covariance_xx - covariance_yy,
        2 * covariance_xy,
    )
    confidence = 0.90 if trace <= 1e-12 else min(0.98, 0.85 + 0.13 * discriminant / trace)
    return (
        _Candidate(
            start,
            end,
            "column_section_centroid",
            True,
            width,
            confidence,
            group.layer,
            set(group.handles),
            set(group.entity_types),
            list(group.block_instances),
            {group.key},
            [],
            tuple(_ordered_line(*segment) for segment in segments),
            recognized_axis=(start, end),
            reference_point=center,
        ),
        [],
    )


def _corner_brace_rail_separation(
    first: tuple[Point, Point],
    second: tuple[Point, Point],
) -> float:
    """Return the symmetric perpendicular distance between supporting lines.

    CornerBrace material width is a line-to-line measurement.  Finite rail
    overhangs therefore must not increase the value as they do in the generic
    segment-separation helper.
    """

    return _supporting_line_separation(first, second)


@dataclass(frozen=True)
class _CornerBracePhysicalTarget:
    """Consumer identity only; this record grants no recognition authority.

    Raw fragments remain the source of provenance. The key contains the exact
    selected finite geometry, not source IDs, rounded measurements or a digest.
    """

    root_key: str
    scope_identity: tuple[str, ...]
    rails: tuple

    @property
    def payload(self) -> tuple:
        return (1, self.root_key, self.scope_identity, "corner_brace_body", self.rails)

    @property
    def signature(self) -> str:
        # Retain the inspectable content in the existing signature slot. A hash
        # alone cannot establish equality or reconstruct a saved manual target.
        return "BODY-PHYSICAL-V1:" + json.dumps(self.payload, separators=(",", ":"), ensure_ascii=True)


def _corner_brace_physical_target(
    body: CornerBraceBodyGeometryEvidence,
    *,
    scope_identity: tuple[str, ...],
    _support_projection=None,
) -> _CornerBracePhysicalTarget:
    """Project selected supports without mutating body/root selection evidence.

    The consumer supplies an already established root/authority scope identity.
    This low-level projection neither proves same-scope nor enables the core.
    A legacy fallback body must never be regrouped or merged using this key.
    """
    from .corner_brace_visible_support import _supports_for_lines

    if (not body.group_key.startswith("corner_brace:")
            or type(scope_identity) is not tuple or not scope_identity
            or any(type(part) is not str or not part for part in scope_identity)):
        raise ValueError("CornerBrace physical target requires an explicit authority scope")
    if (len(body.rail_tracks) != 2 or len(set(body.selected_track_ids)) != 2
            or {track.id for track in body.rail_tracks} != set(body.selected_track_ids)):
        raise ValueError("CornerBrace physical target requires the actual selected rail pair")
    rails = []
    for track in body.rail_tracks:
        if not track.fragments:
            raise ValueError("CornerBrace physical target requires finite selected supports")
        supports = (_support_projection or _supports_for_lines)(tuple(fragment.line for fragment in track.fragments))
        rails.append(tuple(sorted((support.line_key,
                                   (support.start.numerator, support.start.denominator),
                                   (support.end.numerator, support.end.denominator))
                                  for support in supports)))
    return _CornerBracePhysicalTarget(body.group_key, scope_identity, tuple(sorted(rails)))


@dataclass(frozen=True)
class _CornerBraceBodyProvenanceView:
    """Borrow existing immutable proof records for one body in one operation.

    The token has identity semantics, not a persisted ID. No raw identity,
    interval union, or namespace is generated by this consumer projection.
    """
    operation: object
    source_fingerprint: str
    bundle: Any
    computation: Any
    context: Any
    body: CornerBraceBodyGeometryEvidence
    relationships: tuple[CornerBraceBodyRelationshipAssessment, ...]
    raw_sources: tuple[CornerBraceSourceSegment, ...] = ()
    body_role: str = "corner_brace_body"

    def finite_source_witnesses(self, line):
        """Carrier/cut participation, with each raw source's own finite range.

        The returned projection is trace evidence only, never a target mapping
        or authority to use a short source outside its original geometry.
        """
        from .corner_brace_tolerant_support import _TolerantSupportBundle
        if type(self.bundle) is not _TolerantSupportBundle:
            raise TypeError('Direct tolerant trace requires its typed source bundle')
        return tuple((self.bundle.raw[w.raw_index], w) for w in self.bundle.trace_line(line))

    def terminal_source_witnesses(self, cut):
        """Use the actual body -> cut -> carrier ID chain, never geometry search."""
        from .corner_brace_tolerant_support import _TolerantSupportBundle
        if (type(self.bundle) is not _TolerantSupportBundle
                or cut not in dict(self.computation.terminal_cuts).get(self.body.signature, ())):
            return ()
        carriers = tuple(s for s in self.computation.geometry.sources if s.id == cut.carrier_id)
        if len(carriers) != 1 or carriers[0].line != cut.carrier:
            return ()
        return tuple((self.bundle.raw[w.raw_index], w)
                     for w in self.bundle.trace_carrier_cut(cut.carrier, cut.cut))

    @property
    def scope_identity(self) -> tuple[str, ...]:
        from .corner_brace_scope import _physical_source_scope_identity
        return _physical_source_scope_identity(self.bundle.raw, self.context, self.source_fingerprint)


class _CornerBraceRootProvenanceChecks:
    """Private live owner, never an externally supplied successful-proof flag."""
    def __init__(self, operation, *, _support_evidence=None):
        self._operation = operation
        self._support_evidence = _support_evidence
        self._original = self._dependencies()
        self._values = {}
        self._root = None
        self._active = True

    @staticmethod
    def _dependencies():
        from . import corner_brace_scope as scope
        from . import corner_brace_visible_support as support
        from .corner_brace_tolerant_support import _tolerant_bundle_valid
        return (_corner_brace_root_provenance_valid, scope._assess_corner_brace_scope, _tolerant_bundle_valid,
                support._exact_interval, support._finite_input)

    @staticmethod
    def _immutable(bundle, computation, context):
        from . import corner_brace_scope as scope
        from . import corner_brace_visible_support as support
        from .corner_brace_recognition import _CanonicalGeometry, _CanonicalOwnership, _CanonicalFiniteBodies
        from .corner_brace_tolerant_support import _TolerantSupportBundle
        def sources(rows):
            return type(rows) is tuple and all(type(s) is CornerBraceSourceSegment
                and type(s.id) is str and type(s.source_handle) is str
                and support._finite_input(s.line) for s in rows)
        return (type(bundle) in (support._SupportBundle, _TolerantSupportBundle)
            and type(context) is scope._CornerBraceOperationScope
            and type(bundle.proof) in (scope._CornerBraceScopeDecision, scope._CornerBraceTolerantScopeProof)
            and all(type(r) is support._RawFragment and type(r.leaf) is scope._CornerBraceLeafScope for r in bundle.raw)
            and all(type(s) is support._FiniteSupport and all(type(a) is support._CoverageAtom for a in s.atoms) for s in bundle.supports)
            and type(computation) in (_CanonicalOwnership, _CanonicalFiniteBodies)
            # Template geometry retains live DXF definition references; its
            # eligibility must be checked again even within this owner.
            and type(computation.geometry) is _CanonicalGeometry
            and type(computation.geometry.root_key) is str
            and type(computation.geometry.source_handles) is tuple
            and all(type(h) is str for h in computation.geometry.source_handles)
            and type(computation.pieces) is tuple
            and all(type(p) is support._FinitePiece and all(type(a) is support._CoverageAtom for a in p.coverage) for p in computation.pieces)
            and sources(computation.geometry.sources) and sources(computation.sources))


    def __call__(self, view):
        if not self._active:
            raise RuntimeError('Root provenance validation owner has expired')
        args = (view.bundle, view.computation, view.context)
        if self._support_evidence is not None:
            from .corner_brace_support_audit import _CornerBraceSupportEvidence
            if (type(self._support_evidence) is not _CornerBraceSupportEvidence
                    or not self._support_evidence.valid_for(view.bundle, context=view.context,
                        operation=view.operation, source_fingerprint=view.source_fingerprint)):
                return False
        def validate():
            if self._support_evidence is None:
                return _corner_brace_root_provenance_valid(*args)
            return _corner_brace_root_provenance_valid(*args,
                _support_evidence=self._support_evidence)
        if (view.operation is not self._operation or type(self._operation) is not object
                or self._dependencies() != self._original or not self._immutable(*args)):
            return validate()
        if self._root is None:
            self._root = view.bundle.root_key
        if view.bundle.root_key != self._root:
            return validate()
        key = tuple(id(arg) for arg in args)
        previous = self._values.get(key)
        if previous is not None and all(a is b for a, b in zip(previous, args)):
            return True
        if not validate():
            return False
        self._values[key] = args  # Keep immutable originals alive; no ID reuse.
        return True

    def close(self):
        self._active = False
        self._values.clear()
        self._support_evidence = None


@contextmanager
def _corner_brace_root_provenance_checks(*, operation, _support_evidence=None):
    owner = _CornerBraceRootProvenanceChecks(operation, _support_evidence=_support_evidence)
    try:
        yield owner
    finally:
        owner.close()


def _corner_brace_root_provenance_valid(bundle, computation, context, *, _support_evidence=None) -> bool:
    """Original shared root checks, independent of the selected body."""
    from .corner_brace_scope import _assess_corner_brace_scope
    from .corner_brace_visible_support import _exact_interval, _finite_input
    from .corner_brace_tolerant_support import _TolerantSupportBundle, _tolerant_bundle_valid
    from .corner_brace_recognition import _CanonicalGeometry
    from .corner_brace_block_body_templates import _CornerBraceTemplateGeometry
    from .corner_brace_recognition import _CanonicalFiniteBodies
    if (type(computation) is _CanonicalFiniteBodies
            and type(computation.geometry) is not _CornerBraceTemplateGeometry):
        return False
    if type(computation.geometry) is _CornerBraceTemplateGeometry:
        from .corner_brace_support_audit import _CornerBraceSupportEvidence
        if (type(_support_evidence) is not _CornerBraceSupportEvidence
                or not _support_evidence.template_valid_for(computation.geometry)):
            return False
        if (type(computation) is _CanonicalFiniteBodies
                and not _support_evidence.template_finite_valid_for(computation)):
            return False
    elif type(computation.geometry) is not _CanonicalGeometry:
        return False
    tolerant = type(bundle) is _TolerantSupportBundle
    if not tolerant and _support_evidence is not None:
        from .corner_brace_support_audit import _CornerBraceSupportEvidence
        if (type(_support_evidence) is not _CornerBraceSupportEvidence
                or not _support_evidence.valid_for(bundle, context=context)):
            return False
    if tolerant and not _tolerant_bundle_valid(bundle, context=context,
            _support_evidence=_support_evidence):
        return False
    # Reuse the existing scope guard; do not create a second scope policy.
    if _assess_corner_brace_scope(bundle.root_key, bundle.source_handles,
                                  tuple(raw.leaf for raw in bundle.raw), (context,)) != (
                                      bundle.proof.original if tolerant else bundle.proof):
        return False
    if (not all(raw.source_handle in bundle.source_handles
                and raw.leaf.instance_path[0] == raw.source_handle for raw in bundle.raw)
            or len(computation.geometry.sources) != len(bundle.supports)
            or tuple(source.line for source in computation.geometry.sources) != tuple(s.line for s in bundle.supports)):
        return False
    # A checked tolerant bundle already proves these immutable support facts.
    # Computation pieces/cuts below, and every selected Body, still validate.
    if _support_evidence is None:
        intervals = tuple(_exact_interval(raw.line) for raw in bundle.raw)
        for support in bundle.supports:
            members = tuple(i for i, (key, lo, hi) in enumerate(intervals)
                            if key == support.line_key and support.start <= lo < hi <= support.end)
            if not members or not support.atoms:
                return False
            cursor = support.start
            for atom in support.atoms:
                expected = tuple(i for i in members if intervals[i][1] <= atom.start < atom.end <= intervals[i][2])
                if (atom.start != cursor or atom.end > support.end
                        or not expected or atom.raw_indices != expected):
                    return False
                cursor = atom.end
            if cursor != support.end:
                return False
            markers = sorted({value for i in members for value in intervals[i][1:]})
            if support.endpoint_coverage != tuple(
                    (value, tuple(i for i in members if intervals[i][1] <= value <= intervals[i][2]))
                    for value in markers):
                return False
            # Preserve and check the supplied duplicate/covered trace, independently
            # of physical identity. Missing relations must not become invisible.
            relations = []
            for i in members:
                for j in members:
                    if i == j:
                        continue
                    _, lo, hi = intervals[i]
                    _, a, b = intervals[j]
                    if (lo, hi) == (a, b):
                        kind = "duplicate" if bundle.raw[i].line[0] == bundle.raw[j].line[0] else "reverse_duplicate"
                        relations.append((i, j, kind))
                    elif a <= lo and hi <= b:
                        relations.append((i, j, "covered"))
            if support.relations != tuple(sorted(relations)):
                return False
        if not tolerant and any(sum(s.line_key == key and s.start <= lo < hi <= s.end for s in bundle.supports) != 1
               for key, lo, hi in intervals):
            return False
    pieces = {piece.id: piece for piece in computation.pieces}
    sources = {source.id: source for source in computation.sources}
    if (len(pieces) != len(computation.pieces) or len(sources) != len(computation.sources)
            or set(pieces) != set(sources)):
        return False
    for identifier, piece in pieces.items():
        if not 0 <= piece.support_index < len(bundle.supports) or not _finite_input(piece.line):
            return False
        support = bundle.supports[piece.support_index]
        key, lo, hi = _exact_interval(piece.line)
        if (key != support.line_key or not support.start <= lo < hi <= support.end
                or sources[identifier].line != piece.line
                or sources[identifier].source_handle not in bundle.source_handles):
            return False
        clipped = tuple((max(lo, a.start), min(hi, a.end), a.raw_indices)
                        for a in support.atoms if max(lo, a.start) < min(hi, a.end))
        if tuple((a.start, a.end, a.raw_indices) for a in piece.coverage) != clipped:
            return False
        if tolerant and not bundle.trace_line(piece.line):
            return False
    if tolerant:
        carriers = {s.id: s.line for s in computation.geometry.sources}
        bodies = {b.signature for b in computation.bodies}
        if set(dict(computation.terminal_cuts)) != bodies:
            return False
        for signature, cuts in computation.terminal_cuts:
            for cut in cuts:
                if (carriers.get(cut.carrier_id) != cut.carrier
                        or any(i not in sources for ids in cut.selected_source_ids for i in ids)
                        or not bundle.trace_line(cut.carrier)
                        or not bundle.trace_carrier_cut(cut.carrier, cut.cut)):
                    return False
    return True


def _corner_brace_body_provenance_valid(view: _CornerBraceBodyProvenanceView, *, _root_check=None) -> bool:
    """Validate existing ID/coverage references; never infer IDs from geometry."""
    from .corner_brace_scope import _assess_corner_brace_scope, _CornerBraceOperationScope
    from .corner_brace_visible_support import _exact_interval, _finite_input, _SupportBundle
    from .corner_brace_recognition import _CanonicalOwnership, _CanonicalFiniteBodies
    from .corner_brace_tolerant_support import _TolerantSupportBundle

    bundle, computation, context, body = view.bundle, view.computation, view.context, view.body
    if (type(bundle) not in (_SupportBundle, _TolerantSupportBundle) or type(computation) not in (_CanonicalOwnership, _CanonicalFiniteBodies)
            or not isinstance(context, _CornerBraceOperationScope)
            or not isinstance(body, CornerBraceBodyGeometryEvidence)
            or type(view.raw_sources) is not tuple):
        return False
    tolerant = type(bundle) is _TolerantSupportBundle
    scope_valid = ((bundle.proof.operation is view.operation
                    and bundle.proof.source_fingerprint == view.source_fingerprint
                    and bundle.proof.context == context) if tolerant
                   else bundle.proof.geometry_proved and len(bundle.proof.computation_partitions) == 1)
    if (type(view.operation) is not object or not view.source_fingerprint
            or view.body_role != "corner_brace_body" or not scope_valid or not bundle.raw
            or body.group_key != bundle.root_key or context.root_key != bundle.root_key
            or computation.geometry.root_key != bundle.root_key
            or body.source_handles != bundle.source_handles
            or computation.geometry.source_handles != bundle.source_handles
            or (not view.raw_sources and not any(body is item for item in computation.bodies))
            or len({raw.id for raw in bundle.raw}) != len(bundle.raw)
            or any(not _finite_input(raw.line) or raw.leaf is None for raw in bundle.raw)):
        return False

    if type(_root_check) is _CornerBraceRootProvenanceChecks:
        root_valid = _root_check(view)
    else:
        root_valid = _corner_brace_root_provenance_valid(bundle, computation, context)
    if not root_valid:
        return False
    if (len(body.rail_tracks) != 2 or len(set(body.selected_track_ids)) != 2
            or {t.id for t in body.rail_tracks} != set(body.selected_track_ids)):
        return False
    selected = tuple(f for track in body.rail_tracks for f in track.fragments)
    if sorted(selected, key=lambda f: f.id) != sorted(body.fragments, key=lambda f: f.id):
        return False
    selected_sources = {source.id: source for source in computation.sources}
    if view.raw_sources:
        # Legacy bodies refer to the unchanged raw source producer's table.
        # It is explicitly supplied, not reconstructed from IDs or coordinates.
        selected_sources = {s.id: s for s in view.raw_sources}
        raw = {r.id: r for r in bundle.raw}
        if len(selected_sources) != len(view.raw_sources) or set(selected_sources) != set(raw):
            return False
        if any(not _finite_input(s.line) or s.source_handle != raw[i].source_handle
               or _exact_interval(s.line) != _exact_interval(raw[i].line)
               for i, s in selected_sources.items()):
            return False
    for fragment in selected:
        if (fragment.id not in selected_sources or fragment.line != selected_sources[fragment.id].line
                or fragment.source_handle != selected_sources[fragment.id].source_handle):
            return False
    return bool(selected)


def _corner_brace_body_provenance_view(
    bundle, computation, context, body: CornerBraceBodyGeometryEvidence,
    relationships: tuple[CornerBraceBodyRelationshipAssessment, ...], *,
    operation: object, source_fingerprint: str, _raw_sources: tuple[CornerBraceSourceSegment, ...] = (),
    _root_check=None,
) -> _CornerBraceBodyProvenanceView | None:
    """Recognition-side pure projection; no repair import or formal caller."""
    if type(relationships) is not tuple:
        return None
    view = _CornerBraceBodyProvenanceView(operation, source_fingerprint, bundle,
        computation, context, body, relationships, _raw_sources)
    return view if _corner_brace_body_provenance_valid(view, _root_check=_root_check) else None


def _corner_brace_source_rows(group: _GeometryGroup) -> tuple:
    """One unchanged legacy source producer; retain pre-ordering raw endpoints."""
    rows = []
    for primitive_index, primitive in enumerate(group.primitives):
        for segment_index, segment in enumerate(primitive.segments()):
            if _length(*segment) <= 1e-9:
                continue
            source = CornerBraceSourceSegment(
                id=f"{primitive.source_handle}:{primitive_index}:{segment_index}",
                source_handle=primitive.source_handle,
                line=_ordered_line(*segment),
            )
            rows.append((source, primitive_index, segment_index, primitive, segment))
    return tuple(rows)


def _corner_brace_visible_support_from_group(group: _GeometryGroup, operation_contexts: tuple | None):
    """Existing combined-gate entry retained until the final staged cutover.

    New geometry-only consumers use the source builder below, without granting
    manual adoption rights. Final entry retirement is gated by tasks C--F.
    """
    from .corner_brace_scope import _assess_corner_brace_scope

    proof = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
        tuple(p.scope_evidence for p in group.primitives), operation_contexts)
    if not proof.proved:
        return None, proof.reasons
    return _corner_brace_geometry_support_from_group(group, operation_contexts)


def _corner_brace_geometry_support_from_group(group: _GeometryGroup, operation_contexts: tuple | None):
    """Build actual finite source input; no formal/automatic adoption permission."""
    from .corner_brace_scope import _assess_corner_brace_scope
    from .corner_brace_visible_support import _RawFragment, _finite_input, _make_support_bundle

    if group.role != "corner_brace":
        return None, ('scope_input_mismatch',)
    handles = tuple(sorted(group.handles))
    proof = _assess_corner_brace_scope(group.key, handles,
        tuple(p.scope_evidence for p in group.primitives), operation_contexts)
    if not proof.geometry_proved:
        return None, proof.geometry_reasons
    # Check original edges before legacy segments() discards invalid/zero edges.
    for primitive in group.primitives:
        pairs = list(zip(primitive.points, primitive.points[1:]))
        if primitive.closed and len(primitive.points) > 2:
            pairs.append((primitive.points[-1], primitive.points[0]))
        if not pairs or any(not _finite_input(tuple(tuple(p) for p in line))
                            or _length(*line) <= 1e-9 for line in pairs):
            return None, ('unsupported_finite_input',)
    rows = _corner_brace_source_rows(group)
    raw = tuple(_RawFragment(source.id, source.source_handle,
        tuple(tuple(point) for point in segment), primitive.entity_type,
        (primitive_index, segment_index), primitive.scope_evidence)
        for source, primitive_index, segment_index, primitive, segment in rows)
    return _make_support_bundle(group.key, handles, raw, operation_contexts)


def _corner_brace_finite_core_from_group(
    group: _GeometryGroup, operation_contexts: tuple | None, tolerances: GeometryTolerances,
):
    """Unconnected isolated core; real source callers cannot bypass scope proof."""
    from .corner_brace_recognition import _build_canonical_geometry, _canonical_finite_ownership
    bundle,reasons = _corner_brace_visible_support_from_group(group,operation_contexts)
    if bundle is None:
        return None,reasons
    geometry = _build_canonical_geometry(bundle.root_key,bundle.source_handles,bundle.supports,tolerances)
    # Implementation errors are not converted to unsupported/fallback.
    return (bundle,_canonical_finite_ownership(geometry,bundle.supports,tolerances,bundle=bundle)),()


def _corner_brace_candidates_from_group(
    group: _GeometryGroup,
    tolerances: GeometryTolerances,
    *,
    external_occluding_lines: Sequence[tuple[Point, Point]] = (),
) -> tuple[list[_Candidate], list[ValidationMessage]]:
    """Recognize CornerBrace bodies from order-independent RailTracks.

    This definition intentionally supersedes the legacy finite-line pair
    implementation above while the migration remains reviewable in one
    change.  No Waler/Strut relationship fact is computed here.
    """

    sources = [row[0] for row in _corner_brace_source_rows(group)]
    bodies = build_corner_brace_body_hypotheses(
        group.key,
        tuple(sorted(group.handles)),
        tuple(sources),
        tolerances,
    )
    ownership = classify_corner_brace_end_plates(
        group.key, tuple(sorted(group.handles)), tuple(sources), bodies,
    )
    return _corner_brace_candidates_from_evidence(
        group, sources, ownership, external_occluding_lines=external_occluding_lines,
    )


def _corner_brace_candidates_from_evidence(
    group, sources, ownership, *, external_occluding_lines=(), selected_view=False,
):
    """Adapt an already completed finite body proof; keep selection unchanged."""
    eligible_bodies = ownership.retained_bodies
    selected, ambiguous = ((eligible_bodies, False) if selected_view
                           else select_corner_brace_body_outcome(eligible_bodies))
    body_messages: list[ValidationMessage] = []
    if not selected:
        reason = (
            "multiple_body_hypotheses"
            if ambiguous
            else "zero_body_hypotheses"
        )
        body_messages = [
            ValidationMessage(
                "error",
                "CORNER_BRACE_BODY_UNRESOLVED",
                (
                    "角撐本體無法唯一辨識；"
                    f"body_hypothesis_count={len(eligible_bodies)}；"
                    f"reason={reason}。"
                ),
                "corner_brace",
                tuple(sorted(group.handles)),
            )
        ]
        if not ambiguous:
            return [], body_messages
        selected = eligible_bodies

    return _corner_brace_body_candidate_views(
        group, sources, selected, external_occluding_lines=external_occluding_lines,
        ownership=ownership, ambiguous=ambiguous,
    ), body_messages


def _corner_brace_body_candidate_views(
    group, sources, selected, *, external_occluding_lines=(), ownership=None, ambiguous=False,
):
    """Preserve finite boundaries and option order independently of Ownership."""
    source_points = tuple(
        dict.fromkeys(
            point
            for primitive in group.primitives
            for point in primitive.points
        )
    )
    candidates: list[_Candidate] = []
    for body in selected:
        selected_fragment_ids = {
            fragment.id for fragment in body.fragments
        }
        occluding_lines = tuple(
            dict.fromkeys(
                (
                    *(
                        source.line
                        for source in sources
                        if source.id not in selected_fragment_ids
                    ),
                    *(
                        _ordered_line(*line)
                        for line in external_occluding_lines
                        if _length(*line) > 1e-9
                    ),
                )
            )
        )
        boundary_lines = tuple(
            dict.fromkeys(
                (
                    *(track.supporting_line for track in body.rail_tracks),
                    *body.terminal_plate_evidence,
                    *occluding_lines,
                )
            )
        )
        candidates.append(
            _Candidate(
                start=body.midline[0],
                end=body.midline[1],
                recognition_method="corner_brace_body_tracks",
                centerline_computed=True,
                source_width=body.rail_separation_mm,
                confidence=0.95,
                layer=group.layer,
                handles=set(group.handles),
                entity_types=set(group.entity_types),
                block_instances=list(group.block_instances),
                source_keys={
                    f"{group.key}:corner_brace_body:{body.signature}"
                },
                warnings=[],
                boundary_lines=boundary_lines,
                recognized_axis=body.midline,
                reference_point=_midpoint(*body.midline),
                source_points=source_points,
                selected_rail_lines=tuple(
                    track.supporting_line for track in body.rail_tracks
                ),
                corner_brace_candidate_kind="body",
                corner_brace_group_key=group.key,
                corner_brace_evidence=(
                    f"body_signature={body.signature}",
                    f"rail_separation_mm={body.rail_separation_mm:.6f}",
                    f"terminal_plate_count={len(body.terminal_plate_evidence)}",
                ),
                corner_brace_body_evidence=body,
                corner_brace_end_plate_ownership=ownership,
                corner_brace_occluding_lines=occluding_lines,
                corner_brace_body_resolution=(
                    "multiple" if ambiguous else "unique"
                ),
            )
        )
    return candidates


def _corner_brace_block_lines_skipped_message(group, insert_handle: str, line_count: int) -> ValidationMessage:
    """One non-blocking reminder per CornerBrace block whose connector lines were skipped.

    ``group`` is the root's source group, the reminder's physical subject.
    """

    if insert_handle not in group.handles:
        raise AssertionError("Skipped-lines reminder belongs to another root")
    return ValidationMessage(
        "warning",
        "CORNER_BRACE_BLOCK_EXTRA_LINES_SKIPPED",
        f"CornerBrace block lines skipped; lines={line_count}",
        "corner_brace",
        (insert_handle,),
    )


def _corner_brace_admission_stop_message(admission, body=None) -> ValidationMessage:
    """Emit stable identity only; Review formats the typed runtime evidence."""

    measurement = (
        "measurements=missing"
        if admission.expected_span_mm is None
        else (
            f"D_mm={admission.expected_span_mm:.6f}; "
            f"threshold_mm={admission.visible_threshold_mm:.6f}; "
            f"visible_left_mm={admission.visible_lengths_mm[0]:.6f}; "
            f"visible_right_mm={admission.visible_lengths_mm[1]:.6f}"
        )
    )
    return ValidationMessage(
        "error",
        "CORNER_BRACE_ADMISSION_STOPPED",
        (
            "CornerBrace Body stopped before Terminal and Ownership; "
            f"reasons={'|'.join(admission.rejection_reasons)}; "
            f"{measurement}"
        ),
        "corner_brace",
        tuple(sorted(admission.source_handles)),
    )


def _candidate_from_group(
    group: _GeometryGroup,
    role: str,
    tolerances: GeometryTolerances,
) -> tuple[_Candidate | None, list[ValidationMessage]]:
    def brace_width_message(
        measured_widths: Sequence[float],
        *,
        unreliable: bool = False,
    ) -> ValidationMessage:
        width_text = ", ".join(
            f"{width:.6f}" for width in sorted(set(measured_widths))
        )
        if unreliable and not width_text:
            detail = "封閉外框無法由兩條外側支承邊可靠量得本體寬度"
        else:
            detail = (
                f"實測本體寬度 [{width_text or 'unknown'}] mm 未嚴格大於 "
                f"{tolerances.minimum_brace_body_width_mm:.1f} mm"
            )
        return ValidationMessage(
            "error",
            (
                "BIM_BLOCK_WHOLE_EXTENT_UNRELIABLE"
                if unreliable and not width_text
                else "BRACE_BODY_WIDTH_TOO_SMALL"
            ),
            f"斜撐{detail}，未建立正式工程線。",
            "brace",
            tuple(sorted(group.handles)),
        )

    if role == "column":
        return _column_section_candidate_from_group(group, tolerances)

    if role == "beam":
        mline_primitives = [
            primitive
            for primitive in group.primitives
            if primitive.entity_type == "MLINE" and len(primitive.points) >= 2
        ]
        if mline_primitives:
            # The extractor has already converted MLINE justification into
            # the true section mid-path. Keeping its vertex order is essential:
            # a first-to-last chord loses bends and therefore Strut crossings.
            mline_primitive = max(
                mline_primitives,
                key=lambda primitive: sum(
                    _length(start, end)
                    for start, end in zip(
                        primitive.points,
                        primitive.points[1:],
                    )
                ),
            )
            raw_path = mline_primitive.points
            path: list[Point] = []
            for point in raw_path:
                if not path or not _same_point(point, path[-1], 1e-6):
                    path.append(point)
            path_length = sum(
                _length(start, end)
                for start, end in zip(path, path[1:])
            )
            if len(path) >= 2 and path_length > 1e-9:
                return (
                    _Candidate(
                        path[0],
                        path[-1],
                        "mline_center_path",
                        True,
                        mline_primitive.source_width,
                        0.99,
                        group.layer,
                        set(group.handles),
                        set(group.entity_types),
                        list(group.block_instances),
                        {group.key},
                        [],
                        tuple(zip(path, path[1:])),
                        recognized_axis=(path[0], path[-1]),
                        reference_point=path[len(path) // 2],
                        path_points=tuple(path),
                    ),
                    [],
                )

    # A straight MLINE already carries its physical rail spacing.  Preserve
    # that width for material recognition and expose both rails so a Waler can
    # select its support-side contact face and opposite outer face.
    straight_mlines = [
        primitive
        for primitive in group.primitives
        if (
            primitive.entity_type == "MLINE"
            and len(primitive.points) == 2
            and primitive.source_width > 0.0
        )
    ]
    if len(straight_mlines) == 1:
        primitive = straight_mlines[0]
        if role == "brace" and not brace_body_width_is_eligible(
            primitive.source_width,
            tolerances,
        ):
            return None, [brace_width_message((primitive.source_width,))]
        start, end = _ordered_line(*primitive.points)
        axis = _unit(start, end)
        if axis is not None:
            normal = -axis[1], axis[0]
            half_width = primitive.source_width / 2.0
            boundaries = tuple(
                _ordered_line(
                    (
                        start[0] + normal[0] * offset,
                        start[1] + normal[1] * offset,
                    ),
                    (
                        end[0] + normal[0] * offset,
                        end[1] + normal[1] * offset,
                    ),
                )
                for offset in (-half_width, half_width)
            )
            return (
                _Candidate(
                    start,
                    end,
                    "mline_center_path",
                    True,
                    primitive.source_width,
                    0.99,
                    group.layer,
                    set(group.handles),
                    set(group.entity_types),
                    list(group.block_instances),
                    {group.key},
                    [],
                    boundaries,
                    recognized_axis=(start, end),
                ),
                [],
            )

    messages: list[ValidationMessage] = []
    ambiguous_line_code = (
        "AMBIGUOUS_INNER_LINE" if role == "waler" else "AMBIGUOUS_CENTERLINE"
    )
    outline_candidates: list[
        tuple[Point, Point, float, float, tuple[tuple[Point, Point], ...]]
    ] = []
    rejected_brace_widths: list[float] = []
    unreliable_brace_outline = False
    for primitive in group.primitives:
        if primitive.closed:
            if role == "brace":
                brace_candidate = brace_outline_centerline(
                    primitive.points,
                    tolerances,
                )
                if brace_candidate is None:
                    unreliable_brace_outline = True
                    continue
                if not brace_body_width_is_eligible(
                    brace_candidate[2],
                    tolerances,
                ):
                    rejected_brace_widths.append(brace_candidate[2])
                    continue
                outline_candidates.append(brace_candidate)
                continue
            candidate = outline_centerline(primitive.points, tolerances)
            if candidate is not None:
                axis_line = candidate[0], candidate[1]
                outline_candidates.append(
                    (*candidate, _outline_long_boundary_lines(primitive, axis_line, tolerances))
                )

    segments = [
        segment
        for primitive in group.primitives
        if role != "brace" or not primitive.closed
        for segment in primitive.segments()
    ]
    explicit_centerline_segments = [
        segment
        for primitive in group.primitives
        if not primitive.closed and len(primitive.points) == 2
        for segment in primitive.segments()
    ]
    outline_candidates.sort(
        key=lambda item: (_length(item[0], item[1]), item[3]),
        reverse=True,
    )
    outline = outline_candidates[0] if outline_candidates else None
    if len(outline_candidates) > 1:
        best_outline = outline_candidates[0]
        runner_up = outline_candidates[1]
        score_delta = abs(best_outline[3] - runner_up[3])
        different = not _lines_duplicate(
            (best_outline[0], best_outline[1]),
            (runner_up[0], runner_up[1]),
            tolerances,
        )
        if different and score_delta <= tolerances.ambiguous_candidate_score_delta:
            messages.append(
                ValidationMessage(
                    "error",
                    ambiguous_line_code,
                    (
                        "同一圍令幾何群組有兩組位置不同的內側線候選。"
                        if role == "waler"
                        else "同一幾何群組有兩個分數相近但位置不同的外框中心線候選。"
                    ),
                    role,
                    tuple(sorted(group.handles)),
                )
            )
    matching_centerlines: list[tuple[Point, Point]] = []
    if outline is not None:
        outline_line = outline[0], outline[1]
        for segment in explicit_centerline_segments:
            if _angle_difference_deg(outline_line, segment) > tolerances.parallel_angle_tolerance_deg:
                continue
            if _projection_overlap_ratio(outline_line, segment) < tolerances.minimum_projection_overlap_ratio:
                continue
            if _line_separation(outline_line, segment) <= outline[2] / 2 + tolerances.collinear_tolerance_mm:
                matching_centerlines.append(segment)

    if matching_centerlines and role != "waler":
        chosen = max(matching_centerlines, key=lambda line: _length(*line))
        candidate = _Candidate(
            *_ordered_line(*chosen),
            "existing_centerline",
            False,
            outline[2] if outline is not None else 0.0,
            0.99,
            group.layer,
            set(group.handles),
            set(group.entity_types),
            list(group.block_instances),
            {group.key},
            [],
            outline[4] if outline is not None else (),
        )
        distinct = [line for line in matching_centerlines if not _lines_duplicate(chosen, line, tolerances)]
        if distinct:
            messages.append(
                ValidationMessage(
                    "error",
                    ambiguous_line_code,
                    "同一來源找到多條差異明顯的既有中心線。",
                    role,
                    tuple(sorted(group.handles)),
                )
            )
        return candidate, messages

    if outline is not None:
        start, end, width, confidence = outline[:4]
        return (
            _Candidate(
                *_ordered_line(start, end),
                "closed_outline_axis",
                True,
                width,
                confidence,
                group.layer,
                set(group.handles),
                set(group.entity_types),
                list(group.block_instances),
                {group.key},
                [],
                outline[4],
            ),
            messages,
        )

    pair_candidates: list[tuple[float, tuple[Point, Point], tuple[Point, Point]]] = []
    for index, first in enumerate(segments):
        for second in segments[index + 1 :]:
            if _angle_difference_deg(first, second) > tolerances.parallel_angle_tolerance_deg:
                continue
            if _projection_overlap_ratio(first, second) < tolerances.minimum_projection_overlap_ratio:
                continue
            separation = (
                _supporting_line_separation(first, second)
                if role == "waler"
                else _line_separation(first, second)
            )
            if separation <= tolerances.collinear_tolerance_mm:
                continue
            if separation > tolerances.maximum_component_width_mm:
                continue
            if role == "brace" and not brace_body_width_is_eligible(
                separation,
                tolerances,
            ):
                rejected_brace_widths.append(separation)
                continue
            length_delta = abs(_length(*first) - _length(*second))
            if length_delta > max(tolerances.width_tolerance_mm, max(_length(*first), _length(*second)) * 0.05):
                continue
            pair_candidates.append((_length(*first) + _length(*second), first, second))

    if pair_candidates:
        pair_candidates.sort(key=lambda item: item[0], reverse=True)
        _score, first, second = pair_candidates[0]

        def pair_midline(
            first_edge: tuple[Point, Point],
            second_edge: tuple[Point, Point],
        ) -> tuple[Point, Point]:
            axis = _unit(*first_edge)
            assert axis is not None
            second_start, second_end = second_edge
            if _dot(_vector(*second_edge), axis) < 0:
                second_start, second_end = second_end, second_start
            return _ordered_line(
                _midpoint(first_edge[0], second_start),
                _midpoint(first_edge[1], second_end),
            )

        chosen_midline = pair_midline(first, second)
        if len(pair_candidates) > 1:
            runner_score, runner_first, runner_second = pair_candidates[1]
            score_delta = abs(_score - runner_score) / max(_score, 1e-9)
            runner_midline = pair_midline(runner_first, runner_second)
            if (
                score_delta <= tolerances.ambiguous_candidate_score_delta
                and not _lines_duplicate(chosen_midline, runner_midline, tolerances)
            ):
                messages.append(
                    ValidationMessage(
                        "error",
                        ambiguous_line_code,
                        (
                            "平行邊群組有兩組位置不同的圍令內側線候選。"
                            if role == "waler"
                            else "平行邊群組有兩個分數相近但位置不同的中心線候選。"
                        ),
                        role,
                        tuple(sorted(group.handles)),
                    )
                )
        first_axis = _unit(*first)
        assert first_axis is not None
        second_start, second_end = second
        if _dot(_vector(*second), first_axis) < 0:
            second_start, second_end = second_end, second_start
        start, end = _midpoint(first[0], second_start), _midpoint(first[1], second_end)
        separation = (
            _supporting_line_separation(first, second)
            if role == "waler"
            else _line_separation(first, second)
        )
        return (
            _Candidate(
                *_ordered_line(start, end),
                "parallel_edges_midline",
                True,
                separation,
                0.90,
                group.layer,
                set(group.handles),
                set(group.entity_types),
                list(group.block_instances),
                {group.key},
                [],
                (_ordered_line(*first), _ordered_line(*second)),
            ),
            messages,
        )

    if role == "brace" and (
        rejected_brace_widths or unreliable_brace_outline
    ):
        messages.append(
            brace_width_message(
                rejected_brace_widths,
                unreliable=unreliable_brace_outline,
            )
        )
        return None, messages

    linear_segments = [segment for segment in segments if _length(*segment) > 1e-9]
    if len(linear_segments) == 1:
        start, end = _ordered_line(*linear_segments[0])
        return (
            _Candidate(
                start,
                end,
                "existing_centerline",
                False,
                0.0,
                0.95,
                group.layer,
                set(group.handles),
                set(group.entity_types),
                list(group.block_instances),
                {group.key},
                [],
                ((start, end),),
            ),
            messages,
        )
    return None, messages


def _characterize_waler_candidate_envelope(
    candidate: _Candidate,
    group: _GeometryGroup,
    tolerances: GeometryTolerances,
) -> list[ValidationMessage]:
    """Attach pre-collapse Waler envelope facts without selecting contact side."""

    if (candidate.recognition_method in {"loose_line_symmetry", "loose_line_widest", "double_waler_symmetry"}
            and len(candidate.waler_envelope_facts) == 1
            and candidate.waler_envelope_facts[0].provenance_kind == candidate.recognition_method):
        # Only the dedicated recognizer can qualify unclosed loose rails. Do not
        # run general contour recovery or invent end caps for these proven facts.
        candidate.waler_source_width_state, candidate.source_width = _waler_source_width_assessment(
            candidate.waler_envelope_facts, tolerances,
        )
        return []

    raw_segments = tuple(
        segment
        for primitive in group.primitives
        for segment in primitive.segments()
    )
    qualified_faces = (
        candidate.boundary_lines
        if candidate.recognition_method == "mline_center_path"
        else None
    )
    recognized_component_faces = (
        candidate.boundary_lines
        if (
            qualified_faces is None
            and str(group.root_entity_type).strip().upper() == "INSERT"
            and candidate.recognition_method == "parallel_edges_midline"
        )
        else None
    )
    outcome = extract_waler_envelope_facts(
        raw_segments,
        tolerances,
        source_handles=tuple(sorted(group.handles)),
        component_key=group.key,
        qualified_exterior_faces=qualified_faces,
        recognized_component_faces=recognized_component_faces,
        provenance_kind=(
            "mline_exterior"
            if qualified_faces is not None
            else "connected_contour"
        ),
    )
    (
        candidate.waler_source_width_state,
        candidate.source_width,
    ) = _waler_source_width_assessment(outcome.facts, tolerances)
    handles = tuple(sorted(group.handles))
    # "圍令來源 <handles> <reason>": the Review description projection shows each
    # handle as "W15（16A349）" once a formal Waler owns the source.
    source_subject = f"圍令來源 {'、'.join(handles)} "
    if outcome.status in {
        WalerEnvelopeStatus.UNRESOLVED,
        WalerEnvelopeStatus.AMBIGUOUS,
    }:
        return [
            ValidationMessage(
                "error",
                outcome.code,
                source_subject + outcome.message,
                "waler",
                handles,
            )
        ]
    if len(outcome.facts) != 1:
        return [
            ValidationMessage(
                "error",
                "WALER_ENVELOPE_AMBIGUOUS",
                source_subject + "可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。",
                "waler",
                handles,
            )
        ]

    fact = outcome.facts[0]
    candidate.start, candidate.end = fact.provisional_axis
    candidate.recognized_axis = fact.provisional_axis
    candidate.boundary_lines = fact.outer_faces
    candidate.waler_envelope_facts = (fact,)
    if fact.provenance_kind != "topology_recovered":
        return []

    candidate.recognition_method = "waler_source_topology_recovery"
    closure_details = "; ".join(
        (
            f"{closure.terminal_side}: "
            f"({closure.start[0]:.12f}, {closure.start[1]:.12f}) → "
            f"({closure.end[0]:.12f}, {closure.end[1]:.12f}), "
            f"{closure.distance_mm:.12f} mm"
        )
        for closure in fact.virtual_closures
    )
    handles = tuple(sorted(group.handles))
    return [
        ValidationMessage(
            "info",
            "WALER_TOPOLOGY_RECOVERED",
            (
                f"圍令來源 {', '.join(handles)} 已以有限外框缺口復原；"
                f"closure count={len(fact.virtual_closures)}；{closure_details}"
            ),
            "waler",
            handles,
        )
    ]


def _waler_source_width_assessment(
    facts: Sequence[WalerEnvelopeFacts],
    tolerances: GeometryTolerances,
) -> tuple[str, float]:
    """Summarize orthogonally measured envelope widths without guessing."""

    widths = sorted(
        float(fact.source_width)
        for fact in facts
        if math.isfinite(float(fact.source_width)) and fact.source_width > 0.0
    )
    if not widths:
        return "unknown", 0.0
    tolerance = max(1e-6, float(tolerances.material_width_tolerance_mm))
    if any(abs(width - widths[0]) > tolerance for width in widths[1:]):
        return "ambiguous", 0.0
    return "unique", widths[0]


def _deduplicate_candidates(
    candidates: Sequence[_Candidate],
    role: str,
    tolerances: GeometryTolerances,
    elevation_context=None,
    *,
    _corner_events=None,
) -> tuple[list[_Candidate], list[ValidationMessage]]:
    return _deduplicate_candidate_projection(candidates, role, tolerances, elevation_context,
        _corner_events=_corner_events, _include_boundary_output=True)


def _corner_brace_consolidation_observation(candidates, tolerances, *, elevation_context=None):
    """Return only events from caller-owned isolated copies, never geometry.

    Matching/elevation/event decisions do not read boundary_lines. Only the
    discarded boundary projection mutates that field. Unknown consumers keep
    the complete original projection instead of assuming that read set.
    """
    from .elevation_context import ElevationContext
    from .corner_brace_visible_support import _finite_input
    values = tuple(candidates)
    omit_boundary_output = (elevation_context is None or type(elevation_context) is ElevationContext) and all(
        type(candidate) is _Candidate and type(candidate.boundary_lines) is tuple
        and all(_finite_input(line) for line in candidate.boundary_lines) for candidate in values)
    events = []
    _deduplicate_candidate_projection(values, 'corner_brace', tolerances, elevation_context,
        _corner_events=events, _include_boundary_output=not omit_boundary_output)
    return tuple(events)


def _deduplicate_candidate_projection(
    candidates: Sequence[_Candidate],
    role: str,
    tolerances: GeometryTolerances,
    elevation_context=None,
    *,
    _corner_events=None,
    _include_boundary_output=True,
) -> tuple[list[_Candidate], list[ValidationMessage]]:
    priority = (
        {
            "closed_outline_axis": 3,
            "waler_source_topology_recovery": 2.5,
            "parallel_edges_midline": 2,
            "existing_centerline": 1,
            "loose_line_symmetry": -1,
            "loose_line_widest": -1,
        }
        if role == "waler"
        else {
            BIM_JOIST_PAIRED_AXIS_METHOD: 6,
            BIM_JOIST_SINGLE_AXIS_METHOD: 6,
            BIM_BLOCK_WHOLE_AXIS_METHOD: 5,
            "mline_center_path": 4,
            "connection_plate_midpoints": 4,
            "existing_centerline": 3,
            "closed_outline_axis": 2,
            "parallel_edges_midline": 1,
        }
    )
    kept: list[_Candidate] = []
    messages: list[ValidationMessage] = []
    beam_owners = (elevation_context._beam_reassembly_owners(candidates)
                   if role == 'beam' and elevation_context is not None else {})
    for candidate in sorted(
        candidates,
        key=lambda item: (priority.get(item.recognition_method, 0), item.confidence),
        reverse=True,
    ):
        if elevation_context is not None:
            candidate.elevation_sources = tuple(dict.fromkeys((
                *candidate.elevation_sources,
                elevation_context.identity(role, candidate),
                *(elevation_context.identity(role, fact) for fact in candidate.waler_envelope_facts),
            )))
            candidate.elevation_sources = tuple(key for key in candidate.elevation_sources if key)
        if (role == "waler" and candidate.recognition_method in {"loose_line_symmetry", "loose_line_widest"}
                and any(item.recognition_method not in {"loose_line_symmetry", "loose_line_widest", "hatch_rc_outline_axis"}
                    and item.source_keys.isdisjoint(candidate.source_keys)
                    and _lines_duplicate((item.start, item.end), (candidate.start, candidate.end), tolerances)
                    and (elevation_context is None or elevation_context.compatible("waler", item, "waler", candidate))
                    for item in kept)):
            # This rejects adoption; it does not consolidate source owners.
            # Saving a candidate's own setting must not bypass the existing
            # complete-source conflict just because both are now preserved.
            messages.append(ValidationMessage(
                "error", "WALER_LOOSE_SOURCE_AUTHORITY_UNRESOLVED",
                "散線候選與既有完整來源重合；保留原完整構件與來源，散線待人工處理。",
                "waler", tuple(sorted(candidate.handles)),
            ))
            continue
        duplicate = next(
            (
                item
                for item in kept
                if not (
                    BIM_BLOCK_WHOLE_AXIS_METHOD
                    in {item.recognition_method, candidate.recognition_method}
                    and item.source_keys.isdisjoint(candidate.source_keys)
                )
                and _lines_duplicate(
                    (item.start, item.end),
                    (candidate.start, candidate.end),
                    tolerances,
                )
                and (
                    role != "beam"
                    or _paths_duplicate(
                        item.path_points or (item.start, item.end),
                        candidate.path_points
                        or (candidate.start, candidate.end),
                        tolerances.duplicate_tolerance_mm,
                    )
                )
                and (elevation_context is None or elevation_context.can_deduplicate(role, item, candidate))
            ),
            None,
        )
        if duplicate is None:
            kept.append(candidate)
            continue
        corner_event = None
        if role == "corner_brace":
            from .corner_brace_diagnostics import _corner_brace_consolidation_event
            corner_event = _corner_brace_consolidation_event(duplicate, candidate)
            if _corner_events is not None:
                _corner_events.append(corner_event)
        beam_owner = (beam_owners.get(elevation_context.identity(role, duplicate))
                      if beam_owners else None)
        if beam_owner != (beam_owners.get(elevation_context.identity(role, candidate)) if beam_owners else None):
            beam_owner = None
        duplicate.elevation_sources = tuple(dict.fromkeys((
            *duplicate.elevation_sources, *candidate.elevation_sources,
        )))
        duplicate.handles.update(candidate.handles)
        if beam_owner is not None:
            # Only this private pass sees the intermediate key. Do not append
            # it to elevation_sources or publish a partial owner's assignment.
            intermediate = elevation_context.identity(role, duplicate)
            beam_owners[intermediate] = beam_owner
            if intermediate != beam_owner:
                elevation_context = elevation_context.with_bindings(((intermediate, beam_owner),))
        duplicate.entity_types.update(candidate.entity_types)
        duplicate.source_keys.update(candidate.source_keys)
        for instance in candidate.block_instances:
            if instance not in duplicate.block_instances:
                duplicate.block_instances.append(instance)
        duplicate.source_width = max(duplicate.source_width, candidate.source_width)
        if _include_boundary_output:
            merged_boundaries = list(duplicate.boundary_lines)
            for boundary in candidate.boundary_lines:
                if not any(_same_line(boundary, item) for item in merged_boundaries):
                    merged_boundaries.append(boundary)
            duplicate.boundary_lines = tuple(merged_boundaries)
        duplicate.warnings.append("DUPLICATED_COMPONENT")
        if corner_event is not None and not corner_event.user_warning:
            # Legacy geometry/body consolidation is deliberately unchanged.
            # The structured pre-relationship verdict proves this was not a
            # formal engineering component merge. Decide before emission.
            continue
        messages.append(
            ValidationMessage(
                "warning",
                "DUPLICATED_COMPONENT",
                "重疊的外框與中心線已合併為單一工程構件。",
                role,
                tuple(sorted(candidate.handles | duplicate.handles)),
            )
        )
    return kept, messages




def _normalized_source_identity(handles: Sequence[str]) -> tuple[str, ...]:
    return tuple(
        sorted(
            {
                str(handle).strip().upper()
                for handle in handles
                if str(handle).strip()
            }
        )
    )


_BRACE_OWN_UNCONNECTED_CODES = frozenset({
    "BRACE_NOT_CONNECTED", "BRACE_ONE_END_NOT_CONNECTED", "BRACE_SAME_WALER_CONNECTION"})


def _brace_message_codes(verdict: BraceTerminalVerdict) -> tuple[str, ...]:
    """Reason codes that become the Brace's own messages.

    A terminal on a non-formal contact face is counted as unconnected, as
    formal reconnection does (explain-provisional-waler-brace-endpoints D2,
    D5): fewer than two formal ends gives NOT / ONE_END instead of a
    finalize failure.
    """
    codes = verdict.reason_codes
    if (not verdict.contact_unresolved_terminals or "BRACE_SAME_WALER_CONNECTION" in codes
            or any(code.startswith("AMBIGUOUS_") for code in codes)):
        return codes
    # Without competition every terminal has at most one relation.
    unique = (0 if "BRACE_NOT_CONNECTED" in codes
              else 1 if "BRACE_ONE_END_NOT_CONNECTED" in codes else 2)
    formal = unique - len(verdict.contact_unresolved_terminals)
    unconnected = "BRACE_NOT_CONNECTED" if formal <= 0 else "BRACE_ONE_END_NOT_CONNECTED"
    kept = (code for code in codes if code not in {*_BRACE_OWN_UNCONNECTED_CODES, "WALER_CONTACT_FINALIZE_FAILED"})
    return tuple(sorted({*kept, unconnected}))


def _apply_terminal_resolutions(
    candidates_by_role: dict[str, list[_Candidate]],
    resolutions: Sequence[WalerContactResolution],
    terminal_evidence: Sequence[Any],
    tolerances: GeometryTolerances,
    brace_verdicts: Sequence[BraceTerminalVerdict] = (),
) -> list[ValidationMessage]:
    """Atomically update staged Waler faces and related member terminals."""

    resolution_by_identity = {
        waler_reference_identity(item.source_handles, item.waler_subject): item
        for item in resolutions
    }
    for candidate in candidates_by_role.get("waler", ()):
        candidate.waler_contact_face_state = "provisional"
        candidate.waler_engineering_line_authority = "automatic"
        identity = waler_reference_identity(tuple(candidate.handles), candidate.split_subject)
        resolution = resolution_by_identity.get(identity)
        if resolution is None:
            continue
        candidate.start, candidate.end = resolution.selected_face
        candidate.centerline_computed = False
        candidate.waler_contact_face_state = resolution.contact_face_state
        candidate.waler_engineering_line_authority = resolution.engineering_line_authority

    evidence_by_member: dict[
        tuple[str, tuple[str, ...]], list[Any]
    ] = {}
    for item in terminal_evidence:
        if item.identity_state is not TerminalIdentityState.UNIQUE:
            continue
        evidence_by_member.setdefault(
            (item.member_role, _normalized_source_identity(item.member_source_handles)),
            [],
        ).append(item)

    messages: list[ValidationMessage] = []
    for candidate in candidates_by_role.get("strut", ()):
        role = "strut"
        identity = _normalized_source_identity(candidate.handles)
        evidence = evidence_by_member.get((role, identity), ())
        if not evidence:
            continue
        resolved_evidence = tuple(
            item
            for item in evidence
            if waler_reference_identity(item.waler_source_handles, item.waler_subject)
            in resolution_by_identity
        )
        candidate.waler_terminal_source_handles = tuple(
            sorted(
                (
                    item.terminal_name,
                    _normalized_source_identity(item.waler_source_handles),
                    item.relation_kind,
                )
                for item in resolved_evidence
            )
        )
        candidate.waler_terminal_subjects = tuple((item.terminal_name, item.waler_subject) for item in resolved_evidence)
        source_axis = candidate.recognized_axis or (
            candidate.start,
            candidate.end,
        )
        staged_points = {
            "start": candidate.start,
            "end": candidate.end,
        }
        failed = False
        for item in evidence:
            resolution = resolution_by_identity.get(
                waler_reference_identity(item.waler_source_handles, item.waler_subject)
            )
            if resolution is None:
                failed = True
                continue
            intersection = _line_segment_intersection_point(
                source_axis,
                resolution.selected_face,
                tolerances.endpoint_tolerance_mm,
            )
            if intersection is None:
                failed = True
                continue
            staged_points[item.terminal_name] = intersection
        staged_line = _ordered_line(
            staged_points["start"],
            staged_points["end"],
        )
        if failed or _length(*staged_line) < tolerances.minimum_component_length_mm:
            candidate.waler_terminal_blocked = True
            messages.append(
                ValidationMessage(
                    "error",
                    (
                        "BIM_BLOCK_WALER_FINALIZE_FAILED"
                        if candidate.selected_waler_source_handles
                        else "WALER_CONTACT_FINALIZE_FAILED"
                    ),
                    "構件已選定的圍令接觸面無法與來源工程軸建立有效交點。",
                    role,
                    tuple(sorted(candidate.handles)),
                )
            )
            continue
        candidate.start, candidate.end = staged_line
        candidate.waler_intersections = tuple(
            staged_points[name]
            for name in ("start", "end")
            if name in {item.terminal_name for item in evidence}
        )

    verdict_by_member = {
        _normalized_source_identity(item.member_source_handles): item
        for item in brace_verdicts
    }
    for candidate in candidates_by_role.get("brace", ()):
        identity = _normalized_source_identity(candidate.handles)
        verdict = verdict_by_member.get(identity)
        candidate.brace_terminal_verdict = verdict
        candidate.waler_terminal_source_handles = ()
        candidate.waler_intersections = ()
        if verdict is None:
            candidate.waler_terminal_blocked = True
            messages.append(
                ValidationMessage(
                    "critical",
                    "BRACE_TERMINAL_VERDICT_MISSING",
                    "斜撐正式匯入流程缺少 member-level terminal verdict。",
                    "brace",
                    tuple(sorted(candidate.handles)),
                )
            )
            continue
        if not verdict.is_resolved:
            candidate.waler_terminal_blocked = True
            for code in _brace_message_codes(verdict):
                message = {
                    "BRACE_NOT_CONNECTED": "斜撐兩端皆未唯一連接圍令。",
                    "BRACE_ONE_END_NOT_CONNECTED": "斜撐僅一端唯一連接圍令，整支斜撐維持未解析。",
                    "BRACE_SAME_WALER_CONNECTION": "斜撐兩端連接同一圍令，整支斜撐連接無效。",
                    "WALER_CONTACT_FINALIZE_FAILED": "斜撐軸線無法與兩端正式圍令接觸面建立合法有限交點。",
                }.get(code)
                if message is None:
                    continue
                messages.append(
                    ValidationMessage(
                        "error",
                        code,
                        message,
                        "brace",
                        tuple(sorted(candidate.handles)),
                    )
                )
            continue
        assert verdict.formal_axis is not None
        candidate.start, candidate.end = verdict.formal_axis
        candidate.waler_terminal_source_handles = verdict.terminal_source_handles
        candidate.waler_terminal_subjects = verdict.terminal_subjects
        candidate.waler_intersections = tuple(
            point for _terminal_name, point in verdict.terminal_points
        )
    return messages


def _resolve_waler_contact_geometry(
    candidates_by_role: dict[str, list[_Candidate]],
    tolerances: GeometryTolerances,
    *,
    elevation_context=None,
    double_waler_state=None,
    _corner_brace_operation=None,
) -> list[ValidationMessage]:
    """Stage terminal topology, contact resolution, and canonical geometry."""

    envelope_facts = tuple(
        fact
        for candidate in candidates_by_role.get("waler", ())
        for fact in candidate.waler_envelope_facts
    )
    member_facts = tuple(
        MemberGeometryFacts(
            role=role,
            source_handles=_normalized_source_identity(candidate.handles),
            axis=candidate.recognized_axis
            or _ordered_line(candidate.start, candidate.end),
            selected_waler_source_handles=(
                candidate.selected_waler_source_handles
                if role == "strut"
                else ()
            ),
            allow_axis_extension=True,
            selected_waler_subjects=(candidate.selected_waler_subjects if role == "strut" else ()),
        )
        for role in ("strut", "brace")
        for candidate in candidates_by_role.get(role, ())
    )
    topology = build_member_terminal_evidence(
        member_facts,
        envelope_facts,
        tolerances,
        eligible_relation=(None if elevation_context is None else
                           lambda member, waler: elevation_context.compatible(member.role, member, "waler", waler)),
    )
    for candidate in candidates_by_role.get("strut", ()):
        identity = _normalized_source_identity(candidate.handles)
        resolved = (
            StrutTerminalTopology(
                terminal_name=item.terminal_name,
                waler_source_handles=_normalized_source_identity(
                    item.waler_source_handles
                ),
                waler_subject=item.waler_subject,
            )
            for item in topology.unique_evidence
            if item.member_role == "strut"
            and _normalized_source_identity(item.member_source_handles)
            == identity
        )
        unresolved = (
            StrutTerminalTopology(
                terminal_name=item.terminal_name,
                reason_code=item.code,
                competing_waler_source_handles=tuple(
                    sorted(
                        _normalized_source_identity(waler_identity)
                        for waler_identity in item.competing_waler_source_handles
                    )
                ),
                message=item.message,
            )
            for item in topology.issues
            if item.role == "strut"
            and _normalized_source_identity(item.source_handles) == identity
        )
        candidate.waler_terminal_topology = tuple(
            sorted(
                (*resolved, *unresolved),
                key=lambda item: (
                    item.terminal_name,
                    item.reason_code,
                    item.waler_source_handles,
                    item.competing_waler_source_handles,
                ),
            )
        )
    planar_side = build_planar_side_evidence(
        member_facts, envelope_facts, topology, tolerances,
        eligible_relation=(None if elevation_context is None else
                           lambda member, waler: elevation_context.compatible(member.role, member, "waler", waler)),
    )
    contact = resolve_waler_contact_faces(
        envelope_facts,
        planar_side.evidence,
        tolerances,
    )
    from .double_waler_contacts import resolve_double_waler_contact_permissions
    from .double_waler_models import DoubleWalerState
    contact = resolve_double_waler_contact_permissions(
        envelope_facts, topology, contact, double_waler_state or DoubleWalerState(), tolerances)
    brace_verdicts = build_brace_terminal_verdicts(
        member_facts,
        topology,
        contact,
        tolerances,
    )
    overlaps = find_significant_waler_overlaps(
        envelope_facts,
        tolerances,
        eligible_pair=(None if elevation_context is None else
                       lambda first, second: elevation_context.compatible("waler", first, "waler", second)),
    )
    overlap_competitions = find_waler_overlap_competitions(
        overlaps,
        topology.issues,
        contact.issues,
    )
    messages = [
        ValidationMessage(
            "warning",
            "WALER_SOURCE_OVERLAP",
            (
                "圍令來源 "
                f"{' / '.join(overlap.source_identities[0])} 與 "
                f"{' / '.join(overlap.source_identities[1])} 的 source-supported "
                "provisional axes 有重大共線重疊："
                f"有限重疊長度 {overlap.overlap_length:.3f} mm，"
                f"占較短 provisional axis {overlap.overlap_ratio:.1%}，"
                f"重疊段 {overlap.overlap_segment}。"
                "此 warning 不自動選擇、排除或合併來源。"
            ),
            "waler",
            tuple(
                handle
                for identity in overlap.source_identities
                for handle in identity
            ),
        )
        for overlap in overlaps
    ]
    resolved_brace_terminals = {
        (verdict.member_source_handles, terminal_name, waler_identity)
        for verdict in brace_verdicts
        if verdict.is_resolved
        for terminal_name, waler_identity, _relation_kind
        in verdict.terminal_source_handles
    }
    messages.extend(
        ValidationMessage(
            "error",
            "WALER_OVERLAP_COMPETITION",
            (
                "重大重疊圍令來源 "
                f"{' / '.join(competition.overlap.source_identities[0])} 與 "
                f"{' / '.join(competition.overlap.source_identities[1])} "
                f"同時是同一 {competition.context_kind} "
                f"{competition.context_identity} 的實際競爭 identities"
                + (
                    "（受影響構件來源："
                    f"{' / '.join(competition.member_source_handles)}）"
                    if competition.member_source_handles
                    else ""
                )
                + "。Review 維持阻擋；active sources 變更後會重新辨識，"
                "系統不推薦 winner。"
            ),
            "waler",
            tuple(
                dict.fromkeys(
                    (
                        *(
                            handle
                            for identity in competition.overlap.source_identities
                            for handle in identity
                        ),
                        *competition.member_source_handles,
                    )
                )
            ),
        )
        for competition in overlap_competitions
    )
    messages.extend(
        ValidationMessage(
            item.severity,
            item.code,
            (
                f"{item.role} terminal {item.terminal_name} "
                f"({'axis_extension' if item.code == 'AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION' else 'direct'}) "
                "無法唯一決定 Waler identities "
                f"{', '.join('/'.join(identity) for identity in item.competing_waler_source_handles)}；"
                f"{item.message}"
                if item.terminal_name
                else item.message
            ),
            item.role,
            tuple(
                dict.fromkeys(
                    (
                        *item.source_handles,
                        *(
                            handle
                            for identity in item.competing_waler_source_handles
                            for handle in identity
                        ),
                    )
                )
            ),
        )
        for item in topology.issues
    )
    messages.extend(
        ValidationMessage(
            "info",
            "BRACE_AXIS_EXTENDED_TO_WALER",
            "斜撐來源軸已沿端部向外延伸至已辨識圍令的正式接觸面。",
            "brace",
            tuple(
                dict.fromkeys(
                    (*item.member_source_handles, *item.waler_source_handles)
                )
            ),
        )
        for item in topology.unique_evidence
        if item.member_role == "brace"
        and item.relation_kind == "axis_extension"
        and (
            _normalized_source_identity(item.member_source_handles),
            item.terminal_name,
            _normalized_source_identity(item.waler_source_handles),
        )
        in resolved_brace_terminals
    )
    messages.extend(
        ValidationMessage(
            item.severity,
            item.code,
            (
                item.message
                + (
                    " unique 構件來源："
                    f"{' / '.join(item.unique_member_source_handles)}；"
                    "忽略的 competing 構件來源："
                    f"{' / '.join(item.ignored_competing_member_source_handles)}。"
                    if item.code == "WALER_COMPETING_SIDE_EVIDENCE_IGNORED"
                    else ""
                )
            ),
            "waler",
            tuple(
                dict.fromkeys(
                    (*item.source_handles, *item.member_source_handles)
                )
            ),
        )
        for item in contact.issues
    )

    staged = copy.deepcopy(candidates_by_role)
    blocked_members = {
        (item.role, _normalized_source_identity(item.source_handles))
        for item in topology.issues
        if item.severity in {"error", "critical"}
    }
    blocked_member_handles = {
        handle
        for item in contact.issues
        for handle in item.member_source_handles
        if item.severity in {"error", "critical"}
    }
    for role in ("strut", "brace"):
        for candidate in staged.get(role, ()):
            identity = _normalized_source_identity(candidate.handles)
            candidate.waler_terminal_blocked = (
                (role, identity) in blocked_members
                or bool(set(identity) & blocked_member_handles)
            )
    try:
        messages.extend(
            _apply_terminal_resolutions(
                staged,
                contact.resolutions,
                topology.unique_evidence,
                tolerances,
                brace_verdicts,
            )
        )
        if _corner_brace_operation is not None and _corner_brace_operation.admission_routes:
            messages.extend(
                _corner_brace_operation.activate_deferred_roots(
                    staged,
                    tolerances,
                    elevation_context=elevation_context,
                )
            )
            with _corner_brace_operation.measurement_views(staged.get('corner_brace', ()), tolerances):
                messages.extend(_refine_corner_brace_axis_intersections(staged, tolerances))
            messages.extend(_corner_brace_operation.finalize_body_dispositions(staged))
        else:
            messages.extend(_refine_corner_brace_axis_intersections(staged, tolerances))
    except Exception as exc:
        if _corner_brace_operation is not None and _corner_brace_operation.admission_routes:
            raise
        for candidate in candidates_by_role.get("waler", ()):
            candidate.waler_contact_face_state = "provisional"
        messages.append(
            ValidationMessage(
                "critical",
                "WALER_CONTACT_FINALIZE_FAILED",
                f"圍令接觸面 staged finalization 失敗：{exc}",
                "waler",
            )
        )
        return messages

    candidates_by_role.clear()
    candidates_by_role.update(staged)
    return messages


def _build_waler_span_context(
    candidates: Sequence[_Candidate],
) -> tuple[WalerSpanReference, ...]:
    """Freeze formal Waler candidates for the downstream Strut stage.

    The snapshot contains only candidates that survived Waler recognition and
    de-duplication.  Excluded, unresolved, and preview-only geometry therefore
    cannot enter contextual Strut recognition.
    """

    references: list[WalerSpanReference] = []
    for candidate in candidates:
        source_handles = tuple(
            sorted(
                str(handle).strip().upper()
                for handle in candidate.handles
                if str(handle).strip()
            )
        )
        if not source_handles:
            continue
        reference_segment = candidate.recognized_axis or (
            candidate.start,
            candidate.end,
        )
        references.append(
            WalerSpanReference(
                source_handles=source_handles,
                reference_segment=reference_segment,
                boundary_segments=tuple(candidate.boundary_lines),
                waler_subject=candidate.split_subject,
            )
        )
    return tuple(
        sorted(
            references,
            key=lambda item: (
                item.source_handles,
                item.reference_segment,
                item.boundary_segments,
            ),
        )
    )


def _finalize_contextual_strut_waler_spans(
    candidates_by_role: dict[str, list[_Candidate]],
    tolerances: GeometryTolerances,
) -> list[ValidationMessage]:
    """Move contextual Strut endpoints onto the selected canonical Waler faces.

    Recognition selects immutable Waler source identities.  This later stage
    resolves those same identities after canonical Waler contact finalization has
    chosen the engineering contact face; it never substitutes another Waler.
    """

    walers_by_identity = {
        tuple(
            sorted(
                str(handle).strip().upper()
                for handle in candidate.handles
                if str(handle).strip()
            )
        ): candidate
        for candidate in candidates_by_role.get("waler", ())
    }
    retained: list[_Candidate] = []
    messages: list[ValidationMessage] = []
    for candidate in candidates_by_role.get("strut", ()):
        selected = candidate.selected_waler_source_handles
        if not selected:
            retained.append(candidate)
            continue
        axis = candidate.recognized_axis or (candidate.start, candidate.end)
        finalized_points: list[Point] = []
        finalization_failed = len(selected) != 2
        for identity in selected:
            normalized_identity = tuple(
                sorted(
                    str(handle).strip().upper()
                    for handle in identity
                    if str(handle).strip()
                )
            )
            waler = walers_by_identity.get(normalized_identity)
            if waler is None:
                finalization_failed = True
                continue
            intersection = _line_segment_intersection_point(
                axis,
                (waler.start, waler.end),
                tolerances.endpoint_tolerance_mm,
            )
            if intersection is None:
                finalization_failed = True
                continue
            finalized_points.append(intersection)
        if (
            finalization_failed
            or len(finalized_points) != 2
            or _distance(*finalized_points)
            < tolerances.minimum_component_length_mm
        ):
            related_handles = {
                str(handle).strip().upper()
                for handle in candidate.handles
                if str(handle).strip()
            }
            contextual_handles = tuple(
                dict.fromkeys(
                    handle for identity in selected for handle in identity
                )
            )
            messages.append(
                ValidationMessage(
                    "error",
                    "BIM_BLOCK_WALER_FINALIZE_FAILED",
                    "BIM 支撐已選定的圍令在接觸面定案後無法維持有效交點，"
                    "因此未建立正式支撐。"
                    + (
                        f"（候選圍令來源：{', '.join(contextual_handles)}）"
                        if contextual_handles
                        else ""
                    ),
                    "strut",
                    tuple(sorted(related_handles)),
                )
            )
            continue
        final_axis = _ordered_line(*finalized_points)
        candidate.start, candidate.end = final_axis
        candidate.recognized_axis = final_axis
        candidate.waler_intersections = final_axis
        retained.append(candidate)
    candidates_by_role["strut"] = retained
    return messages


def _rail_pair_midline(
    first: tuple[Point, Point],
    second: tuple[Point, Point],
) -> tuple[Point, Point] | None:
    """Return a deterministic midline while preserving rail correspondence."""

    first_axis = _unit(*first)
    if first_axis is None or _unit(*second) is None:
        return None
    second_start, second_end = second
    if _dot(_vector(*second), first_axis) < 0.0:
        second_start, second_end = second_end, second_start
    center_axis = _ordered_line(
        _midpoint(first[0], second_start),
        _midpoint(first[1], second_end),
    )
    return center_axis if _length(*center_axis) > 1e-9 else None


def _corner_brace_center_axis(
    candidate: _Candidate,
    tolerances: GeometryTolerances,
) -> tuple[Point, Point] | None:
    """Return the midline of the recognition-selected body rails."""

    if len(candidate.selected_rail_lines) == 2:
        center_axis = _rail_pair_midline(*candidate.selected_rail_lines)
        if (
            center_axis is None
            or _length(*center_axis) < tolerances.minimum_component_length_mm
        ):
            return None
        return center_axis

    preliminary_axis = (candidate.start, candidate.end)
    rail_options: list[
        tuple[float, tuple[Point, Point], tuple[Point, Point]]
    ] = []
    for first_index, first in enumerate(candidate.boundary_lines):
        if _length(*first) < tolerances.minimum_component_length_mm:
            continue
        if (
            _angle_difference_deg(first, preliminary_axis)
            > tolerances.parallel_angle_tolerance_deg
        ):
            continue
        for second in candidate.boundary_lines[first_index + 1 :]:
            if _length(*second) < tolerances.minimum_component_length_mm:
                continue
            if (
                _angle_difference_deg(first, second)
                > tolerances.parallel_angle_tolerance_deg
            ):
                continue
            if (
                _projection_overlap_ratio(first, second)
                < tolerances.minimum_projection_overlap_ratio
            ):
                continue
            separation = _line_separation(first, second)
            if not (
                tolerances.collinear_tolerance_mm
                < separation
                <= tolerances.maximum_component_width_mm
            ):
                continue
            rail_options.append(
                (_length(*first) + _length(*second), first, second)
            )
    if not rail_options:
        return None

    _score, first, second = max(rail_options, key=lambda item: item[0])
    center_axis = _rail_pair_midline(first, second)
    if center_axis is None:
        return None
    if _length(*center_axis) < tolerances.minimum_component_length_mm:
        return None
    return center_axis


def _refine_corner_brace_axis_intersections_legacy(
    candidates_by_role: MutableMapping[str, Sequence[_Candidate]],
    tolerances: GeometryTolerances,
) -> list[ValidationMessage]:
    """Move reliable corner-brace axes to their member intersections.

    Connection-plate and parallel-edge recognition can both retain the two
    original longitudinal rails.  Their midline, rather than the preliminary
    endpoints, is extended to the selected Waler inner line and Strut
    centreline.  Legacy connection-plate candidates retain their established
    face-midpoint fallback when no reliable rail midline is available.
    """

    walers = tuple(candidates_by_role.get("waler", ()))
    struts = tuple(candidates_by_role.get("strut", ()))
    corner_candidates = tuple(candidates_by_role.get("corner_brace", ()))
    messages: list[ValidationMessage] = []

    formal_candidates = tuple(
        candidate
        for candidate in corner_candidates
        if candidate.corner_brace_candidate_kind
        and len(candidate.selected_rail_lines) == 2
    )

    def formal_relationships(
        candidate: _Candidate,
    ) -> tuple[
        tuple[_Candidate, _Candidate, Point, Point],
        ...,
    ]:
        brace_axis = _corner_brace_center_axis(candidate, tolerances)
        if brace_axis is None:
            return ()
        relationships: list[
            tuple[_Candidate, _Candidate, Point, Point]
        ] = []
        for preliminary_waler, preliminary_strut in (
            (candidate.start, candidate.end),
            (candidate.end, candidate.start),
        ):
            waler_options: list[tuple[_Candidate, Point]] = []
            for waler in walers:
                contact = _line_segment_intersection_point(
                    brace_axis,
                    (waler.start, waler.end),
                    tolerances.endpoint_tolerance_mm,
                )
                if contact is None:
                    continue
                if (
                    _distance(contact, preliminary_waler)
                    > tolerances.maximum_brace_axis_extension_mm
                ):
                    continue
                waler_options.append(
                    (
                        waler,
                        _project_onto_segment(
                            contact,
                            waler.start,
                            waler.end,
                        ),
                    )
                )
            strut_options: list[tuple[_Candidate, Point]] = []
            for strut in struts:
                contact = _line_segment_intersection_point(
                    brace_axis,
                    (strut.start, strut.end),
                    tolerances.endpoint_tolerance_mm,
                )
                if contact is None:
                    continue
                if (
                    _distance(contact, preliminary_strut)
                    > tolerances.maximum_brace_axis_extension_mm
                ):
                    continue
                strut_options.append(
                    (
                        strut,
                        _project_onto_segment(
                            contact,
                            strut.start,
                            strut.end,
                        ),
                    )
                )
            for waler, waler_contact in waler_options:
                for strut, strut_contact in strut_options:
                    relationship = (
                        waler,
                        strut,
                        waler_contact,
                        strut_contact,
                    )
                    if not any(
                        _normalized_source_identity(existing[0].handles)
                        == _normalized_source_identity(waler.handles)
                        and _normalized_source_identity(existing[1].handles)
                        == _normalized_source_identity(strut.handles)
                        and _same_point(
                            existing[2],
                            waler_contact,
                            tolerances.beam_crossing_duplicate_tolerance_mm,
                        )
                        and _same_point(
                            existing[3],
                            strut_contact,
                            tolerances.beam_crossing_duplicate_tolerance_mm,
                        )
                        for existing in relationships
                    ):
                        relationships.append(relationship)
        return tuple(relationships)

    def formal_unresolved_message(
        candidates: Sequence[_Candidate],
        reason: str,
        relationships: Sequence[
            tuple[_Candidate, _Candidate, Point, Point]
        ] = (),
    ) -> ValidationMessage:
        handles = tuple(
            sorted(
                {
                    handle
                    for candidate in candidates
                    for handle in candidate.handles
                }
            )
        )
        widths = ", ".join(
            f"{candidate.source_width:.3f}"
            for candidate in sorted(
                candidates,
                key=lambda item: (
                    item.source_width,
                    tuple(sorted(item.handles)),
                ),
            )
        )
        selected_rails = "; ".join(
            "|".join(
                (
                    f"({line[0][0]:.3f},{line[0][1]:.3f})"
                    f"->({line[1][0]:.3f},{line[1][1]:.3f})"
                )
                for line in candidate.selected_rail_lines
            )
            for candidate in candidates
        )
        body_evidence = ", ".join(
            dict.fromkeys(
                evidence
                for candidate in candidates
                for evidence in candidate.corner_brace_evidence
            )
        )
        competing_walers = tuple(
            sorted(
                {
                    "|".join(_normalized_source_identity(relationship[0].handles))
                    for relationship in relationships
                }
            )
        )
        competing_struts = tuple(
            sorted(
                {
                    "|".join(_normalized_source_identity(relationship[1].handles))
                    for relationship in relationships
                }
            )
        )
        if len(competing_walers) > 1:
            summary = (
                "已辨識完整斜切角撐幾何，但存在多個有效圍令關聯。"
                "請排除重複圍令來源後重新辨識。"
            )
        else:
            summary = "角撐本體已辨識，但無唯一合法有限 Waler／Strut 關聯。"
        return ValidationMessage(
            "error",
            "CORNER_BRACE_RAIL_CANDIDATE_UNRESOLVED",
            (
                f"{summary}；body_status=recognized；"
                f"evaluated_widths_mm=[{widths or 'none'}]；"
                f"selected_rails=[{selected_rails or 'none'}]；"
                f"body_evidence=[{body_evidence or 'none'}]；"
                "competing_waler_source_handles=["
                f"{', '.join(competing_walers) or 'none'}]；"
                "competing_strut_source_handles=["
                f"{', '.join(competing_struts) or 'none'}]；"
                f"reasons=[{reason}]。"
            ),
            "corner_brace",
            handles,
        )

    if formal_candidates:
        retained_formal: list[_Candidate] = []
        complete_candidates = tuple(
            candidate
            for candidate in formal_candidates
            if candidate.corner_brace_candidate_kind == "complete"
        )
        for candidate in complete_candidates:
            relationships = formal_relationships(candidate)
            if len(relationships) != 1:
                messages.append(
                    formal_unresolved_message(
                        (candidate,),
                        (
                            "finite_member_relationship_missing"
                            if not relationships
                            else "finite_member_relationship_ambiguous"
                        ),
                        relationships,
                    )
                )
                continue
            waler, strut, waler_contact, strut_contact = relationships[0]
            refined_line = _ordered_line(waler_contact, strut_contact)
            if _length(*refined_line) < tolerances.minimum_component_length_mm:
                messages.append(
                    formal_unresolved_message(
                        (candidate,),
                        "refined_axis_too_short",
                        relationships,
                    )
                )
                continue
            candidate.start, candidate.end = refined_line
            candidate.recognized_axis = refined_line
            candidate.reference_point = _midpoint(*refined_line)
            candidate.recognition_method = "brace_centerline_intersections"
            candidate.corner_brace_evidence = (
                *candidate.corner_brace_evidence,
                "waler_source_handles="
                + "|".join(sorted(waler.handles)),
                "strut_source_handles="
                + "|".join(sorted(strut.handles)),
            )
            retained_formal.append(candidate)

        occluded_by_group: dict[str, list[_Candidate]] = {}
        for candidate in formal_candidates:
            if candidate.corner_brace_candidate_kind == "occluded":
                occluded_by_group.setdefault(
                    candidate.corner_brace_group_key,
                    [],
                ).append(candidate)
        for candidates in occluded_by_group.values():
            resolved: list[
                tuple[_Candidate, _Candidate, _Candidate, Point, Point]
            ] = []
            ambiguous_relationship = False
            evaluated_relationships: list[
                tuple[_Candidate, _Candidate, Point, Point]
            ] = []
            for candidate in candidates:
                relationships = formal_relationships(candidate)
                evaluated_relationships.extend(relationships)
                if len(relationships) > 1:
                    ambiguous_relationship = True
                elif len(relationships) == 1:
                    waler, strut, waler_contact, strut_contact = (
                        relationships[0]
                    )
                    if (
                        _length(waler_contact, strut_contact)
                        >= tolerances.minimum_component_length_mm
                    ):
                        resolved.append(
                            (
                                candidate,
                                waler,
                                strut,
                                waler_contact,
                                strut_contact,
                            )
                        )
            if len(resolved) != 1 or ambiguous_relationship:
                messages.append(
                    formal_unresolved_message(
                        candidates,
                        (
                            "finite_member_relationship_missing"
                            if not resolved and not ambiguous_relationship
                            else "fallback_candidate_or_relationship_ambiguous"
                        ),
                        evaluated_relationships,
                    )
                )
                continue
            candidate, waler, strut, waler_contact, strut_contact = resolved[0]
            refined_line = _ordered_line(waler_contact, strut_contact)
            candidate.start, candidate.end = refined_line
            candidate.recognized_axis = refined_line
            candidate.reference_point = _midpoint(*refined_line)
            # The method remains stable so Review and persistence can
            # distinguish automatic occluded-rail recognition from repair.
            candidate.recognition_method = "occluded_parallel_rails"
            candidate.corner_brace_evidence = (
                *candidate.corner_brace_evidence,
                "waler_source_handles="
                + "|".join(sorted(waler.handles)),
                "strut_source_handles="
                + "|".join(sorted(strut.handles)),
            )
            retained_formal.append(candidate)

        legacy_candidates = [
            candidate
            for candidate in corner_candidates
            if candidate not in formal_candidates
        ]
        candidates_by_role["corner_brace"] = [
            *legacy_candidates,
            *retained_formal,
        ]

    if not walers or not struts:
        return messages

    def nearest_axis(
        point: Point,
        members: Sequence[_Candidate],
    ) -> _Candidate:
        return min(
            members,
            key=lambda member: _segment_distance(
                point,
                member.start,
                member.end,
            ),
        )

    def signed_distance(
        line: tuple[Point, Point],
        point: Point,
    ) -> float:
        direction = _vector(*line)
        length = math.hypot(*direction)
        if length <= 1e-12:
            return 0.0
        return _cross(direction, _vector(line[0], point)) / length

    def contact_midpoint(
        source_points: Sequence[Point],
        contact_axis: tuple[Point, Point],
        strut_axis: tuple[Point, Point],
        preliminary: Point,
    ) -> Point | None:
        side = signed_distance(strut_axis, preliminary)
        search_radius = max(
            tolerances.maximum_component_width_mm * 2.0,
            tolerances.connection_tolerance_mm * 3.0,
        )
        projected_options: list[tuple[float, float, Point]] = []
        axis_unit = _unit(*contact_axis)
        if axis_unit is None:
            return None
        for point in source_points:
            if _distance(point, preliminary) > search_radius:
                continue
            perpendicular = _segment_distance(point, *contact_axis)
            if perpendicular > tolerances.connection_tolerance_mm:
                continue
            point_side = signed_distance(strut_axis, point)
            if (
                abs(side) > tolerances.collinear_tolerance_mm
                and point_side * side < 0.0
            ):
                continue
            projection = _project_onto_segment(point, *contact_axis)
            station = _dot(
                _vector(contact_axis[0], projection),
                axis_unit,
            )
            projected_options.append((perpendicular, station, projection))
        if not projected_options:
            return None
        closest_distance = min(item[0] for item in projected_options)
        projected: list[tuple[float, Point]] = []
        for perpendicular, station, projection in projected_options:
            if (
                perpendicular
                > closest_distance + tolerances.endpoint_tolerance_mm
            ):
                continue
            if not any(
                abs(station - existing_station)
                <= tolerances.beam_crossing_duplicate_tolerance_mm
                for existing_station, _existing_point in projected
            ):
                projected.append((station, projection))
        if len(projected) < 2:
            return None
        projected.sort(key=lambda item: item[0])
        return _midpoint(projected[0][1], projected[-1][1])

    for candidate in candidates_by_role.get("corner_brace", ()):
        if (
            candidate.corner_brace_candidate_kind
            and len(candidate.selected_rail_lines) == 2
        ):
            continue
        legacy_connection_plate = (
            candidate.recognition_method == "connection_plate_midpoints"
        )
        brace_axis = _corner_brace_center_axis(candidate, tolerances)
        if brace_axis is None and not legacy_connection_plate:
            continue
        start, end = candidate.start, candidate.end
        direct_waler = nearest_axis(start, walers)
        direct_strut = nearest_axis(end, struts)
        reverse_waler = nearest_axis(end, walers)
        reverse_strut = nearest_axis(start, struts)
        direct_score = _segment_distance(
            start,
            direct_waler.start,
            direct_waler.end,
        ) + _segment_distance(
            end,
            direct_strut.start,
            direct_strut.end,
        )
        reverse_score = _segment_distance(
            end,
            reverse_waler.start,
            reverse_waler.end,
        ) + _segment_distance(
            start,
            reverse_strut.start,
            reverse_strut.end,
        )
        if direct_score <= reverse_score:
            preliminary_waler, preliminary_strut = start, end
            waler, strut = direct_waler, direct_strut
        else:
            preliminary_waler, preliminary_strut = end, start
            waler, strut = reverse_waler, reverse_strut
        strut_axis = (strut.start, strut.end)
        waler_contact = None
        strut_contact = None
        if brace_axis is not None:
            waler_contact = _line_segment_intersection_point(
                brace_axis,
                (waler.start, waler.end),
                tolerances.endpoint_tolerance_mm,
            )
            strut_contact = _line_segment_intersection_point(
                brace_axis,
                strut_axis,
                tolerances.endpoint_tolerance_mm,
            )
        if (
            legacy_connection_plate
            and (waler_contact is None or strut_contact is None)
        ):
            # Some legacy/simple blocks do not preserve two longitudinal
            # edges.  Retain the previous connection-face method as a safe
            # recognition fallback instead of discarding the component.
            waler_contact = contact_midpoint(
                candidate.source_points,
                (waler.start, waler.end),
                strut_axis,
                preliminary_waler,
            )
            strut_contact = contact_midpoint(
                candidate.source_points,
                strut_axis,
                strut_axis,
                preliminary_strut,
            )
            recognition_method = "connection_face_midpoints"
        else:
            recognition_method = "brace_centerline_intersections"
        if waler_contact is None or strut_contact is None:
            messages.append(
                ValidationMessage(
                    "error",
                    "CORNER_BRACE_CONNECTION_POINT_FAILED",
                    (
                        "角撐連接板無法建立圍令端與支撐端接觸中點。"
                        if legacy_connection_plate
                        else "角撐中心軸無法同時與圍令內線及支撐中心線建立有效有限交點。"
                    ),
                    "corner_brace",
                    tuple(sorted(candidate.handles)),
                )
            )
            continue
        # Keep the adopted endpoints exactly on the Waler inner line and Strut
        # centreline despite harmless floating-point intersection residue.
        waler_contact = _project_onto_segment(
            waler_contact,
            waler.start,
            waler.end,
        )
        strut_contact = _project_onto_segment(
            strut_contact,
            strut.start,
            strut.end,
        )
        refined_line = _ordered_line(
            waler_contact,
            strut_contact,
        )
        if (
            recognition_method == "brace_centerline_intersections"
            and _length(*refined_line) < tolerances.minimum_component_length_mm
        ):
            messages.append(
                ValidationMessage(
                    "error",
                    "CORNER_BRACE_CONNECTION_POINT_FAILED",
                    "角撐中心軸校正後的工程長度過短。",
                    "corner_brace",
                    tuple(sorted(candidate.handles)),
                )
            )
            continue
        candidate.start, candidate.end = refined_line
        candidate.recognized_axis = (candidate.start, candidate.end)
        candidate.reference_point = _midpoint(candidate.start, candidate.end)
        candidate.recognition_method = recognition_method
    return messages


def _refine_corner_brace_axis_intersections(
    candidates_by_role: MutableMapping[str, Sequence[_Candidate]],
    tolerances: GeometryTolerances,
) -> list[ValidationMessage]:
    """Assess immutable bodies against every exact finite member identity."""

    corner_candidates = tuple(candidates_by_role.get("corner_brace", ()))
    structured = tuple(
        candidate
        for candidate in corner_candidates
        if candidate.corner_brace_body_evidence is not None
    )
    legacy = tuple(
        candidate
        for candidate in corner_candidates
        if candidate.corner_brace_body_evidence is None
    )
    body_unresolved = tuple(
        candidate
        for candidate in structured
        if candidate.corner_brace_body_resolution != "unique"
    )
    assessable = tuple(
        candidate
        for candidate in structured
        if candidate.corner_brace_body_resolution == "unique"
    )
    messages: list[ValidationMessage] = []
    if legacy:
        # Every formal CornerBrace candidate comes from the unified core with
        # structured Body evidence; the legacy axis refinement is retired (F 6.1).
        raise AssertionError("CornerBrace candidate without structured Body evidence")
    if not structured:
        candidates_by_role["corner_brace"] = list(legacy)
        return messages

    walers = tuple(candidates_by_role.get("waler", ()))
    struts = tuple(candidates_by_role.get("strut", ()))
    retained: list[_Candidate] = []
    evidence_candidates: list[_Candidate] = list(body_unresolved)
    for candidate in assessable:
        body = candidate.corner_brace_body_evidence
        assert body is not None
        admission = candidate.corner_brace_admission_evidence
        if admission is not None:
            evidence_candidates.append(candidate)
            if not admission.admitted or len(admission.relationships) != 1:
                messages.append(_corner_brace_admission_stop_message(admission, body))
                continue
            relationship = (
                admission.relationships[0]
            )
            current_relationships = (
                _probe_corner_brace_finite_relationships(
                    body,
                    tuple(_finite_member_from_candidate("waler", member) for member in walers),
                    tuple(_finite_member_from_candidate("strut", member) for member in struts),
                    tolerances,
                )
            )
            current_relationship = (
                current_relationships[0]
                if len(current_relationships) == 1
                and current_relationships[0].strut_source_handles
                    == relationship.strut_source_handles
                and _same_waler_contact_position(
                    current_relationships[0].waler_contact_position,
                    relationship.waler_contact_position,
                    tolerances,
                )
                else None
            )
            if current_relationship is None:
                candidate.corner_brace_relationship_assessments = ()
                candidate.corner_brace_contact_position_evidence = None
                messages.append(
                    ValidationMessage(
                        "error",
                        "CORNER_BRACE_RELATIONSHIP_UNRESOLVED",
                        (
                            "CornerBrace admission relationship no longer has one current "
                            "Waler and one current Strut identity; "
                            f"body_signature={body.signature}; "
                            f"current_relationship_count={len(current_relationships)}; "
                            "reason=current_active_relationship_changed"
                        ),
                        "corner_brace",
                        tuple(sorted(candidate.handles)),
                    )
                )
                continue
            relationship = current_relationship
            span = relationship.expected_span_mm
            visible = admission.visible_lengths_mm or (0.0, 0.0)
            assessment = CornerBraceBodyRelationshipAssessment(
                body_signature=body.signature,
                waler_source_handles=relationship.waler_source_handles,
                strut_source_handles=relationship.strut_source_handles,
                finite_intersections=relationship.finite_intersections,
                expected_span_mm=span,
                expected_slenderness_ratio=relationship.expected_slenderness_ratio,
                per_rail_union_coverage=tuple(
                    length / span if span > 0.0 else 0.0
                    for length in visible
                ),
                internal_gaps=(),
                terminal_gaps=(),
                gap_occluder_assignments=(),
                per_end_extensions_mm=_relationship_extensions(
                    body,
                    relationship.finite_intersections[0],
                    relationship.finite_intersections[1],
                ),
                classification="visible_body",
                hard_valid=True,
                rejection_reasons=(),
                waler_subject=relationship.waler_subject,
            )
            candidate.corner_brace_relationship_assessments = (assessment,)
            candidate.corner_brace_contact_position_evidence = (
                relationship.waler_contact_position
            )
            refined_line = _ordered_line(*relationship.finite_intersections)
            candidate.start, candidate.end = refined_line
            candidate.recognized_axis = refined_line
            candidate.reference_point = _midpoint(*refined_line)
            candidate.corner_brace_candidate_kind = "visible_body"
            candidate.recognition_method = "corner_brace_visible_body_length"
            candidate.corner_brace_evidence = (
                *candidate.corner_brace_evidence,
                "waler_source_handles=" + "|".join(relationship.waler_source_handles),
                "waler_contact_position="
                + ",".join(f"{value:.6f}" for value in relationship.finite_intersections[0]),
                "waler_contact_contributors="
                + ";".join(
                    "|".join(contributor.source_handles)
                    + (f"@{contributor.subject.identity}" if contributor.subject is not None else "")
                    for contributor in relationship.waler_contact_position.contributors
                ),
                "strut_source_handles=" + "|".join(relationship.strut_source_handles),
                f"visible_length_rail_1_mm={visible[0]:.6f}",
                f"visible_length_rail_2_mm={visible[1]:.6f}",
                f"visible_threshold_mm={admission.visible_threshold_mm:.6f}",
            )
            retained.append(candidate)
            continue
        observed_stations = tuple(
            station
            for track in body.rail_tracks
            for fragment in track.fragments
            for station in fragment.interval
        )
        plausible_start = min(observed_stations) - tolerances.maximum_corner_brace_axis_extension_mm
        plausible_end = max(observed_stations) + tolerances.maximum_corner_brace_axis_extension_mm
        body_points = tuple(
            point
            for track in body.rail_tracks
            for fragment in track.fragments
            for point in fragment.line
        )
        corridor = tolerances.collinear_tolerance_mm
        body_bounds = (
            min(point[0] for point in body_points) - corridor,
            min(point[1] for point in body_points) - corridor,
            max(point[0] for point in body_points) + corridor,
            max(point[1] for point in body_points) + corridor,
        )

        def near_body(line: tuple[Point, Point]) -> bool:
            line_bounds = (
                min(line[0][0], line[1][0]),
                min(line[0][1], line[1][1]),
                max(line[0][0], line[1][0]),
                max(line[0][1], line[1][1]),
            )
            return not (
                line_bounds[2] < body_bounds[0]
                or line_bounds[0] > body_bounds[2]
                or line_bounds[3] < body_bounds[1]
                or line_bounds[1] > body_bounds[3]
            )

        nearby_component_lines = tuple(
            dict.fromkeys(
                _ordered_line(*line)
                for role in ("waler", "strut", "brace", "column", "beam")
                for member in candidates_by_role.get(role, ())
                for line in (
                    *member.boundary_lines,
                    member.recognized_axis or (member.start, member.end),
                )
                if _length(*line) > 1e-9 and near_body(line)
            )
        )
        waler_contacts: list[tuple[_Candidate, Point]] = []
        for waler in walers:
            contact = _line_segment_intersection_point(
                body.midline,
                (waler.start, waler.end),
                tolerances.endpoint_tolerance_mm,
            )
            if contact is None:
                continue
            contact = _project_onto_segment(contact, waler.start, waler.end)
            station = _dot(contact, body.canonical_direction)
            if plausible_start <= station <= plausible_end:
                waler_contacts.append((waler, contact))
        strut_contacts: list[tuple[_Candidate, Point]] = []
        for strut in struts:
            contact = _line_segment_intersection_point(
                body.midline,
                (strut.start, strut.end),
                tolerances.endpoint_tolerance_mm,
            )
            if contact is None:
                continue
            contact = _project_onto_segment(contact, strut.start, strut.end)
            station = _dot(contact, body.canonical_direction)
            if plausible_start <= station <= plausible_end:
                strut_contacts.append((strut, contact))
        relationships: list[
            tuple[
                _Candidate,
                _Candidate,
                Point,
                Point,
                CornerBraceBodyRelationshipAssessment,
            ]
        ] = []
        for waler, waler_contact in waler_contacts:
            for strut, strut_contact in strut_contacts:
                if _same_point(
                    waler_contact,
                    strut_contact,
                    tolerances.beam_crossing_duplicate_tolerance_mm,
                ):
                    continue
                assessment = assess_corner_brace_relationship(
                    body,
                    waler_source_handles=_normalized_source_identity(
                        waler.handles
                    ),
                    strut_source_handles=_normalized_source_identity(
                        strut.handles
                    ),
                    waler_intersection=waler_contact,
                    strut_intersection=strut_contact,
                    occluding_lines=tuple(
                        dict.fromkeys(
                            (
                                *candidate.corner_brace_occluding_lines,
                                *nearby_component_lines,
                                _ordered_line(waler.start, waler.end),
                                _ordered_line(strut.start, strut.end),
                            )
                        )
                    ),
                    tolerances=tolerances,
                )
                relationships.append(
                    (
                        waler,
                        strut,
                        waler_contact,
                        strut_contact,
                        assessment,
                    )
                )
        unique_relationships: dict[
            tuple[tuple[str, ...], tuple[str, ...], Point, Point],
            tuple[
                _Candidate,
                _Candidate,
                Point,
                Point,
                CornerBraceBodyRelationshipAssessment,
            ],
        ] = {}
        for relationship in relationships:
            key = (
                _normalized_source_identity(relationship[0].handles),
                _normalized_source_identity(relationship[1].handles),
                relationship[2],
                relationship[3],
            )
            unique_relationships[key] = relationship
        relationships = list(unique_relationships.values())
        candidate.corner_brace_relationship_assessments = tuple(
            item[4]
            for item in sorted(
                relationships,
                key=lambda item: (
                    _normalized_source_identity(item[0].handles),
                    _normalized_source_identity(item[1].handles),
                    item[2],
                    item[3],
                ),
            )
        )
        evidence_candidates.append(candidate)
        hard_valid = [item for item in relationships if item[4].hard_valid]
        if len(hard_valid) != 1:
            reason = (
                "zero_hard_valid_relationships"
                if not hard_valid
                else "multiple_hard_valid_relationships"
            )
            messages.append(
                ValidationMessage(
                    "error",
                    "CORNER_BRACE_RELATIONSHIP_UNRESOLVED",
                    (
                        "角撐本體已辨識，但沒有唯一合法的有限 Waler／Strut 關係；"
                        f"body_signature={body.signature}；"
                        f"assessment_count={len(relationships)}；"
                        f"hard_valid_count={len(hard_valid)}；"
                        f"reason={reason}。"
                    ),
                    "corner_brace",
                    tuple(sorted(candidate.handles)),
                )
            )
            continue
        waler, strut, waler_contact, strut_contact, assessment = hard_valid[0]
        refined_line = _ordered_line(waler_contact, strut_contact)
        candidate.start, candidate.end = refined_line
        candidate.recognized_axis = refined_line
        candidate.reference_point = _midpoint(*refined_line)
        candidate.corner_brace_candidate_kind = assessment.classification
        candidate.recognition_method = (
            "corner_brace_complete_tracks"
            if assessment.classification == "complete"
            else "occluded_parallel_rails"
        )
        candidate.corner_brace_evidence = (
            *candidate.corner_brace_evidence,
            "waler_source_handles=" + "|".join(sorted(waler.handles)),
            "strut_source_handles=" + "|".join(sorted(strut.handles)),
            f"coverage_rail_1={assessment.per_rail_union_coverage[0]:.6f}",
            f"coverage_rail_2={assessment.per_rail_union_coverage[1]:.6f}",
        )
        retained.append(candidate)

    candidates_by_role["corner_brace"] = [*legacy, *retained]
    # Import conversion reads this private channel to preserve evidence for
    # both recognized and unresolved bodies without creating formal members.
    candidates_by_role["corner_brace_evidence"] = evidence_candidates
    return messages


def _engineering_line_candidates(
    role: str,
    candidate: _Candidate,
) -> tuple[EngineeringLineCandidate, ...]:
    """Build deterministic, serializable choices from recognition evidence."""

    current_line = _ordered_line(candidate.start, candidate.end)
    lines: list[tuple[tuple[Point, Point], str, str]] = [
        (
            current_line,
            "內側線（自動辨識）" if role == "waler" else "",
            candidate.recognition_method,
        )
    ]
    for boundary in candidate.boundary_lines:
        ordered = _ordered_line(*boundary)
        if not any(_same_line(ordered, existing[0]) for existing in lines):
            selected_rail_number = next(
                (
                    index
                    for index, rail in enumerate(
                        candidate.selected_rail_lines,
                        1,
                    )
                    if _same_line(ordered, _ordered_line(*rail))
                ),
                None,
            )
            lines.append(
                (
                    ordered,
                    (
                        "外側線"
                        if role == "waler"
                        else (
                            f"角撐本體 rail {selected_rail_number}"
                            if role == "corner_brace"
                            and selected_rail_number is not None
                            else ""
                        )
                    ),
                    (
                        "recognized_corner_brace_rail"
                        if role == "corner_brace"
                        and selected_rail_number is not None
                        else "recognized_boundary"
                    ),
                )
            )
    if role == "waler" and candidate.recognized_axis is not None:
        axis = _ordered_line(*candidate.recognized_axis)
        if not any(_same_line(axis, existing[0]) for existing in lines):
            lines.append((axis, "中心線", "recognized_axis"))

    options = []
    for index, (line, preset_label, source) in enumerate(lines, 1):
        start, end = line
        if preset_label:
            label = preset_label
        elif index == 1 and candidate.centerline_computed:
            label = "中心線（自動辨識）"
        elif index == 1:
            label = "來源工程線（自動辨識）"
        else:
            label = f"邊界線 {index - 1}"
        options.append(
            EngineeringLineCandidate(
                f"line_{index}",
                label,
                start,
                end,
                source,
            )
        )
    return tuple(options)
