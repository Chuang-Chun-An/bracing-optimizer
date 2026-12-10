"""Geometry-only terminal-plate ownership, before independent body selection.

All evidence is ephemeral and immutable. Source geometry, body identity, the
old terminal-line evidence and engineering relationships remain untouched.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from itertools import product
import json
from typing import Sequence

from .geometry import Point
from .models import CornerBraceBodyGeometryEvidence, CornerBraceRailTrackEvidence
from .corner_brace_recognition import CornerBraceSourceSegment
from .corner_brace_end_plate_geometry import (
    SOURCE_PRECISION_MM,
    _RootJunctionMemo,
    FiniteSourceGraph,
    Line,
    SourceContour,
    build_finite_source_graph,
    distance,
    finite_junctions,
    point_in_polygon,
    polygon_edges,
    polygon_line_parts,
    polygon_contains_line,
    interpolate,
    station,
    supporting_distance,
)


@dataclass(frozen=True)
class RailJunctionEvidence:
    point: Point
    rail_segment_id: str
    outline_segment_ids: tuple[str, ...]


@dataclass(frozen=True)
class OutsideContinuationEvidence:
    segment_id: str
    line: Line


@dataclass(frozen=True)
class RailTerminalEvidence:
    track_id: str
    junctions: tuple[RailJunctionEvidence, ...]
    outside_support: tuple[OutsideContinuationEvidence, ...]


@dataclass(frozen=True)
class EndPlateOutlineEvidence:
    group_key: str
    source_handles: tuple[str, ...]
    host_signature: str
    terminal: int
    contour: SourceContour
    rails: tuple[RailTerminalEvidence, RailTerminalEvidence]


def _project(point: Point, direction: Point) -> float:
    return point[0] * direction[0] + point[1] * direction[1]


def _rail_terminal_evidence(
    track: CornerBraceRailTrackEvidence,
    sources: dict[str, CornerBraceSourceSegment],
    contour: SourceContour,
    direction: Point,
    terminal: int,
    *,
    junction_query: _RootJunctionMemo | None = None,
) -> RailTerminalEvidence | None:
    query = finite_junctions if junction_query is None else junction_query.ownership
    if not track.fragments or any(f.id not in sources for f in track.fragments):
        return None
    original = tuple(sources[f.id] for f in track.fragments)
    points = tuple(p for source in original for p in source.line)
    tip = (min if terminal == 0 else max)(points, key=lambda p: _project(p, direction))
    opposite = (max if terminal == 0 else min)(points, key=lambda p: _project(p, direction))
    polygon = contour.polygon
    if not point_in_polygon(tip, polygon) or point_in_polygon(opposite, polygon):
        return None
    outside: list[OutsideContinuationEvidence] = []
    inside_stations: list[float] = []
    junctions: set[RailJunctionEvidence] = set()
    parts_cache = {}
    junction_cache = {}
    for source in original:
        line_key = tuple(sorted(source.line))
        if line_key not in parts_cache:
            parts_cache[line_key] = polygon_line_parts(source.line, polygon, junction_query=junction_query)
            junction_cache[line_key] = tuple(
                (point, edge.segment_ids)
                for edge in contour.edge_support
                for point in query(source.line, edge.line)
            )
        for part, inside in parts_cache[line_key]:
            if inside:
                inside_stations.extend(_project(p, direction) for p in part)
            elif distance(*part) > SOURCE_PRECISION_MM:
                # These are subintervals of ORIGINAL finite coverage, never
                # normalized rails, seam-fill, overlap differences or extensions.
                outside.append(OutsideContinuationEvidence(source.id, part))
        for point, segment_ids in junction_cache[line_key]:
            junctions.add(RailJunctionEvidence(point, source.id, segment_ids))
    if not outside or not junctions:
        return None
    outside_stations = [_project(p, direction) for evidence in outside for p in evidence.line]
    if inside_stations:
        if terminal == 0 and max(inside_stations) > min(outside_stations) + SOURCE_PRECISION_MM:
            return None
        if terminal == 1 and min(inside_stations) < max(outside_stations) - SOURCE_PRECISION_MM:
            return None
    return RailTerminalEvidence(
        track.id,
        tuple(sorted(junctions, key=lambda j: (j.point, j.rail_segment_id, j.outline_segment_ids))),
        tuple(sorted(set(outside), key=lambda e: (e.segment_id, e.line))),
    )


def anchor_end_plate_outlines(
    group_key: str,
    source_handles: Sequence[str],
    sources: Sequence[CornerBraceSourceSegment],
    bodies: Sequence[CornerBraceBodyGeometryEvidence],
    graph: FiniteSourceGraph,
    *,
    junction_query: _RootJunctionMemo | None = None,
) -> tuple[EndPlateOutlineEvidence, ...]:
    """Evaluate every A/terminal/P equally; no preselected host or relation."""

    handles = tuple(sorted(set(source_handles)))
    original = {s.id: s for s in sources if s.source_handle in handles}
    outlines: list[EndPlateOutlineEvidence] = []
    rail_cache = {}
    for body in sorted(bodies, key=lambda b: b.signature):
        if body.group_key != group_key or body.source_handles != handles:
            continue
        middle = tuple((a + b) / 2.0 for a, b in zip(*body.midline))
        for terminal in (0, 1):
            for contour in graph.contours:
                # The contract excludes mid-body regions, including the larger
                # A+plate cycle. A tiny original tail beyond the opposite plate
                # does not turn a contour covering A's middle into a terminal.
                if point_in_polygon(middle, contour.polygon):
                    continue
                if any(i not in original for edge in contour.edge_support for i in edge.segment_ids):
                    continue
                rails = []
                for track in body.rail_tracks:
                    key = track.id, body.canonical_direction, terminal, contour.polygon
                    if key not in rail_cache:
                        rail_cache[key] = _rail_terminal_evidence(track, original, contour, body.canonical_direction, terminal, junction_query=junction_query)
                    rails.append(rail_cache[key])
                first, second = rails
                if first is not None and second is not None:
                    outlines.append(EndPlateOutlineEvidence(
                        group_key, handles, body.signature, terminal, contour, (first, second),
                    ))
    return tuple(outlines)


@dataclass(frozen=True)
class BodySupportMember:
    segment_id: str
    line: Line
    track_id: str
    reason: str


@dataclass(frozen=True)
class CompetingBodyEvidence:
    signature: str
    shared_support: tuple[Line, ...]
    extends_same_body: bool


@dataclass(frozen=True)
class BodySupportingEvidence:
    body_signature: str
    members: tuple[BodySupportMember, ...]
    competitors: tuple[CompetingBodyEvidence, ...]
    missing_segment_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class SubsidiaryAssessment:
    body_signature: str
    outline_index: int
    supporting_segment_ids: tuple[str, ...]
    counter_evidence: tuple[str, ...]

    @property
    def eligible(self) -> bool:
        return not self.counter_evidence


@dataclass(frozen=True)
class OwnershipComponent:
    body_signatures: tuple[str, ...]
    outline_indices: tuple[int, ...]
    status: str
    reasons: tuple[str, ...]
    # (subsidiary representative signature, anchored outline index)
    decomposition: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class EndPlateOwnershipAssessment:
    group_key: str
    source_handles: tuple[str, ...]
    sources: tuple[CornerBraceSourceSegment, ...]
    outlines: tuple[EndPlateOutlineEvidence, ...]
    body_support: tuple[BodySupportingEvidence, ...]
    body_representatives: tuple[tuple[str, str], ...]
    subsidiary_assessments: tuple[SubsidiaryAssessment, ...]
    components: tuple[OwnershipComponent, ...]
    suppressed_body_signatures: tuple[str, ...]
    retained_bodies: tuple[CornerBraceBodyGeometryEvidence, ...]
    contour_count: int
    coordinate_ambiguity: bool


def _collinear_overlap(first: Line, second: Line) -> Line | None:
    if distance(*first) <= SOURCE_PRECISION_MM or any(supporting_distance(p, first) > SOURCE_PRECISION_MM for p in second):
        return None
    a, b = sorted(station(p, first) for p in second)
    start, end = max(0.0, a), min(1.0, b)
    if (start - end) * distance(*first) > SOURCE_PRECISION_MM:
        return None
    return interpolate(first, start), interpolate(first, max(start, end))


def _covered_by(line: Line, candidates: Sequence[Line]) -> bool:
    intervals = []
    for other in candidates:
        overlap = _collinear_overlap(line, other)
        if overlap is not None:
            intervals.append(tuple(sorted(station(p, line) for p in overlap)))
    cursor = 0.0
    scale = distance(*line)
    for start, end in sorted(intervals):
        if (start - cursor) * scale > SOURCE_PRECISION_MM:
            return False
        cursor = max(cursor, end)
    return (1.0 - cursor) * scale <= SOURCE_PRECISION_MM


def _body_lines(body: CornerBraceBodyGeometryEvidence) -> tuple[Line, ...]:
    return tuple(sorted({tuple(sorted(f.line)) for f in body.fragments}))


def _same_finite_line(first: Line, second: Line) -> bool:
    return min(
        max(distance(a, b) for a, b in zip(first, second)),
        max(distance(a, b) for a, b in zip(first, reversed(second))),
    ) <= SOURCE_PRECISION_MM


def _equivalent_body_classes(
    bodies: tuple[CornerBraceBodyGeometryEvidence, ...],
) -> tuple[dict[str, str], dict[str, CornerBraceBodyGeometryEvidence]]:
    identities: dict[str, str] = {}
    representatives: dict[str, CornerBraceBodyGeometryEvidence] = {}
    for body in sorted(bodies, key=lambda b: b.signature):
        lines = _body_lines(body)
        for signature, other in representatives.items():
            other_lines = _body_lines(other)
            if (body.group_key == other.group_key and body.source_handles == other.source_handles
                    and abs(body.rail_separation_mm - other.rail_separation_mm) <= SOURCE_PRECISION_MM
                    and _same_finite_line(body.midline, other.midline)
                    and all(any(_same_finite_line(track.supporting_line, candidate.supporting_line)
                                for candidate in other.rail_tracks) for track in body.rail_tracks)
                    and all(_covered_by(line, other_lines) for line in lines)
                    and all(_covered_by(line, lines) for line in other_lines)):
                identities[body.signature] = signature
                break
        else:
            identities[body.signature] = body.signature
            representatives[body.signature] = body
    return identities, representatives


def _body_support(
    body: CornerBraceBodyGeometryEvidence,
    original: dict[str, CornerBraceSourceSegment],
    representatives: dict[str, CornerBraceBodyGeometryEvidence],
) -> BodySupportingEvidence:
    members: list[BodySupportMember] = []
    missing: list[str] = []
    for track in body.rail_tracks:
        chosen = {f.id for f in track.fragments}
        reached = chosen & original.keys()
        missing.extend(chosen - original.keys())
        original_rails = tuple(original[i].line for i in sorted(reached))
        pending = sorted(reached)
        while pending:
            current = original[pending.pop()]
            for source in original.values():
                if (source.id not in reached
                        and any(all(supporting_distance(p, seed) <= SOURCE_PRECISION_MM for p in source.line)
                                for seed in original_rails)
                        and _collinear_overlap(current.line, source.line) is not None):
                    reached.add(source.id)
                    pending.append(source.id)
        members.extend(
            BodySupportMember(i, original[i].line, track.id, "selected_track" if i in chosen else "original_same_rail_continuation")
            for i in sorted(reached)
        )
    selected = _body_lines(body)
    competitors = []
    for signature, other in representatives.items():
        if signature == body.signature:
            continue
        lines = _body_lines(other)
        shared = {
            overlap
            for first in selected for second in lines
            if (overlap := _collinear_overlap(first, second)) is not None
            and distance(*overlap) > SOURCE_PRECISION_MM
        }
        if shared:
            competitors.append(CompetingBodyEvidence(
                signature, tuple(sorted(shared)), all(_covered_by(line, lines) for line in selected),
            ))
    return BodySupportingEvidence(body.signature, tuple(members), tuple(competitors), tuple(sorted(missing)))


def _subsidiary_relations(
    outlines: tuple[EndPlateOutlineEvidence, ...],
    representatives: dict[str, CornerBraceBodyGeometryEvidence],
    support: dict[str, BodySupportingEvidence],
    *,
    junction_query: _RootJunctionMemo | None = None,
) -> tuple[SubsidiaryAssessment, ...]:
    relations = []
    containment_cache: dict[tuple[tuple[Point, ...], Line], bool] = {}
    def contains(polygon: tuple[Point, ...], line: Line) -> bool:
        key = polygon, tuple(sorted(line))
        if key not in containment_cache:
            containment_cache[key] = polygon_contains_line(polygon, line, junction_query=junction_query)
        return containment_cache[key]
    for index, outline in enumerate(outlines):
        polygon = outline.contour.polygon
        for signature, body in representatives.items():
            if signature == outline.host_signature:
                continue
            # This is only a necessary prefilter. Full provenance/continuation
            # and independent competing interpretations are checked below.
            if not all(contains(polygon, line) for line in _body_lines(body)):
                continue
            evidence = support[signature]
            counter = [f"missing_original_segment:{i}" for i in evidence.missing_segment_ids]
            counter.extend(
                f"body_support_outside_polygon:{member.segment_id}"
                for member in evidence.members if not contains(polygon, member.line)
            )
            for competitor in evidence.competitors:
                if competitor.extends_same_body and any(
                    not contains(polygon, member.line)
                    for member in support[competitor.signature].members
                ):
                    counter.append(f"independent_body_counter_evidence:{competitor.signature}")
            relations.append(SubsidiaryAssessment(
                signature, index, tuple(sorted({m.segment_id for m in evidence.members})), tuple(sorted(set(counter))),
            ))
    return tuple(relations)


def _interaction_components(
    representatives: dict[str, CornerBraceBodyGeometryEvidence],
    outlines: tuple[EndPlateOutlineEvidence, ...],
    relations: tuple[SubsidiaryAssessment, ...],
    support: dict[str, BodySupportingEvidence],
) -> tuple[tuple[str, ...], ...]:
    adjacency = {signature: set() for signature in representatives}
    def connect(first: str, second: str) -> None:
        adjacency[first].add(second)
        adjacency[second].add(first)
    for evidence in support.values():
        for competitor in evidence.competitors:
            connect(evidence.body_signature, competitor.signature)
    for relation in relations:
        connect(relation.body_signature, outlines[relation.outline_index].host_signature)
    hosts_by_polygon: dict[tuple[Point, ...], set[str]] = {}
    for outline in outlines:
        hosts_by_polygon.setdefault(outline.contour.polygon, set()).add(outline.host_signature)
    for hosts in hosts_by_polygon.values():
        for first in hosts:
            for second in hosts:
                connect(first, second)
    unseen = set(adjacency)
    components = []
    while unseen:
        seed = min(unseen)
        unseen.remove(seed)
        members = {seed}
        pending = [seed]
        while pending:
            found = adjacency[pending.pop()] & unseen
            unseen.difference_update(found)
            members.update(found)
            pending.extend(found)
        components.append(tuple(sorted(members)))
    return tuple(components)


def _resolve_component(
    signatures: tuple[str, ...],
    outlines: tuple[EndPlateOutlineEvidence, ...],
    relations: tuple[SubsidiaryAssessment, ...],
    support: dict[str, BodySupportingEvidence],
) -> OwnershipComponent:
    indices = tuple(i for i, p in enumerate(outlines) if p.host_signature in signatures)
    local = tuple(r for r in relations if r.outline_index in indices)
    incoming = {signature: tuple(r.outline_index for r in local if r.body_signature == signature and r.eligible) for signature in signatures}
    if not indices:
        return OwnershipComponent(signatures, (), "unproved", ("no_terminal_anchored_contour",))
    independent = {signature for signature in signatures if not incoming[signature]}
    # Numerical/representation equivalents were merged, never picked by score.
    by_terminal: dict[tuple[str, int], set[int]] = {}
    by_polygon: dict[tuple[Point, ...], set[str]] = {}
    for index in indices:
        p = outlines[index]
        by_terminal.setdefault((p.host_signature, p.terminal), set()).add(index)
        by_polygon.setdefault(p.contour.polygon, set()).add(p.host_signature)
    hard_reasons = []
    if any(host in independent and len(values) > 1 for (host, _terminal), values in by_terminal.items()):
        hard_reasons.append("ambiguous_terminal_contours")
    if any(len(hosts & independent) > 1 for hosts in by_polygon.values()):
        hard_reasons.append("same_plate_multiple_hosts")
    if any(not r.eligible and outlines[r.outline_index].host_signature in independent for r in local):
        hard_reasons.append("independent_body_counter_evidence")
    if hard_reasons:
        return OwnershipComponent(signatures, indices, "unproved", tuple(hard_reasons))
    forbidden_hosts = {host for (host, _terminal), values in by_terminal.items() if len(values) > 1}
    feasible_incoming = {
        signature: tuple(i for i in values if outlines[i].host_signature not in forbidden_hosts)
        for signature, values in incoming.items()
    }
    if any(signature in forbidden_hosts and not feasible_incoming[signature] for signature in signatures):
        return OwnershipComponent(signatures, indices, "unproved", ("ambiguous_terminal_contours",))
    necessarily_retained = {signature for signature in signatures if not feasible_incoming[signature]}
    # Enumerate complete assignments on the immutable graph. A subsidiary is
    # forced only when a qualified independent host explains *all* its evidence.
    # Stop after a second distinct valid decomposition: non-uniqueness is then
    # proved, without limiting candidate generation or choosing a first winner.
    choices = []
    for signature in signatures:
        candidates = feasible_incoming[signature]
        forced = signature in forbidden_hosts or any(outlines[i].host_signature in necessarily_retained for i in candidates)
        choices.append(candidates if forced else (None, *candidates))
    valid: list[tuple[tuple[str, int], ...]] = []
    for assignment in product(*choices):
        selected = {s: i for s, i in zip(signatures, assignment) if i is not None}
        retained = set(signatures) - selected.keys()
        if any(outlines[i].host_signature not in retained for i in selected.values()):
            continue
        if any(host in retained and len(values) > 1 for (host, _terminal), values in by_terminal.items()):
            continue
        if any(len(hosts & retained) > 1 for hosts in by_polygon.values()):
            continue
        if any(not r.eligible and outlines[r.outline_index].host_signature in retained for r in local):
            continue
        if any(
            (s in selected) != any(outlines[i].host_signature in retained for i in incoming[s])
            for s in signatures
        ):
            continue
        # Two suppressed hypotheses sharing finite support cannot silently
        # assign the same plate geometry to incompatible independent owners.
        incompatible = False
        for signature, index in selected.items():
            for competitor in support[signature].competitors:
                other_index = selected.get(competitor.signature)
                if other_index is not None and other_index != index:
                    incompatible = True
        if incompatible:
            continue
        decomposition = tuple(sorted(selected.items()))
        if decomposition not in valid:
            valid.append(decomposition)
        if len(valid) > 1:
            break
    if len(valid) != 1:
        return OwnershipComponent(signatures, indices, "unproved", ("ownership_decomposition_not_unique_or_cyclic",))
    return OwnershipComponent(signatures, indices, "proved", (), valid[0])


def classify_corner_brace_end_plates(
    group_key: str,
    source_handles: Sequence[str],
    sources: Sequence[CornerBraceSourceSegment],
    bodies: Sequence[CornerBraceBodyGeometryEvidence],
) -> EndPlateOwnershipAssessment:
    """Prove ownership per exact-source interaction component, then filter.

    The bounded cache stores only derived immutable results. Eviction triggers
    full recomputation; it never changes eligibility or truncates hypotheses.
    Any active-source/fragment/body change changes the key, including replay.
    """

    return _classify_cached(group_key, tuple(sorted(set(source_handles))), tuple(sources), tuple(bodies))


@lru_cache(maxsize=256)
def _classify_cached(
    group_key: str,
    handles: tuple[str, ...],
    sources: tuple[CornerBraceSourceSegment, ...],
    bodies: tuple[CornerBraceBodyGeometryEvidence, ...],
) -> EndPlateOwnershipAssessment:
    with _RootJunctionMemo(lambda: finite_junctions) as junction_query:
        exact = tuple(b for b in bodies if b.group_key == group_key and b.source_handles == handles)
        identities, representatives = _equivalent_body_classes(exact)
        original = {s.id: s for s in sources if s.source_handle in handles}
        graph = build_finite_source_graph(tuple(original.values()), junction_query=junction_query) if exact else FiniteSourceGraph((), (), ())
        # Equivalent body representations have the same finite coverage, role and
        # support; their original signatures remain unchanged in retained_bodies.
        outlines = anchor_end_plate_outlines(group_key, handles, tuple(original.values()), tuple(representatives.values()), graph, junction_query=junction_query)
        support = {signature: _body_support(body, original, representatives) for signature, body in representatives.items()}
        relations = _subsidiary_relations(outlines, representatives, support, junction_query=junction_query)
        components = tuple(
            _resolve_component(component, outlines, relations, support)
            for component in _interaction_components(representatives, outlines, relations, support)
        )
        suppressed_representatives = {signature for component in components if component.status == "proved" for signature, _index in component.decomposition}
        suppressed = tuple(sorted(signature for signature, rep in identities.items() if rep in suppressed_representatives))
        return EndPlateOwnershipAssessment(
            group_key, handles, sources, outlines, tuple(support.values()), tuple(sorted(identities.items())), relations, components, suppressed,
            tuple(body for body in bodies if body.signature not in suppressed), len(graph.contours), bool(graph.ambiguous_coordinates),
        )


def ownership_debug_summary(assessment: EndPlateOwnershipAssessment) -> str:
    """One-way projection into existing debug text; never parsed as authority."""

    representatives = dict(assessment.body_representatives)
    support = {e.body_signature: e for e in assessment.body_support}
    proofs = []
    for component in assessment.components:
        for signature, index in component.decomposition:
            relation = next(r for r in assessment.subsidiary_assessments if r.body_signature == signature and r.outline_index == index)
            outline = assessment.outlines[index]
            ids = set(relation.supporting_segment_ids)
            ids.update(i for edge in outline.contour.edge_support for i in edge.segment_ids)
            ids.update(e.segment_id for rail in outline.rails for e in rail.outside_support)
            proofs.append({
                "suppressed_body_signatures": [s for s, representative in representatives.items() if representative == signature],
                "outline": asdict(outline), "body_support": asdict(support[signature]),
                "subsidiary_assessment": asdict(relation),
                "component_body_signatures": component.body_signatures,
                "original_segments": [asdict(s) for s in assessment.sources if s.id in ids],
            })
    return json.dumps({
        "kind": "corner_brace_end_plate_ownership", "group_key": assessment.group_key,
        "source_handles": assessment.source_handles, "contour_count": assessment.contour_count,
        "anchored_outline_count": len(assessment.outlines),
        "coordinate_ambiguity": assessment.coordinate_ambiguity,
        "suppressed_body_signatures": assessment.suppressed_body_signatures,
        "components": [asdict(c) for c in assessment.components], "proofs": proofs,
    }, ensure_ascii=False, separators=(",", ":"))
