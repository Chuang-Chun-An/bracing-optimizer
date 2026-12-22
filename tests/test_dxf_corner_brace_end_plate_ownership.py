"""Conservative source geometry and terminal ownership contract tests."""

from dataclasses import replace
import math
import random
import unittest
from pathlib import Path
import tempfile
import json

import ezdxf

from dxf_import.corner_brace_recognition import (
    CornerBraceSourceSegment,
    _build_canonical_geometry,
    _canonical_finite_bodies,
)
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.corner_brace_end_plate_geometry import (
    SOURCE_PRECISION_MM,
    build_finite_source_graph,
    polygon_contains_line,
    polygon_edges,
)
from dxf_import.corner_brace_end_plate_ownership import (
    BodySupportingEvidence,
    SubsidiaryAssessment,
    _resolve_component,
    anchor_end_plate_outlines,
    classify_corner_brace_end_plates,
    ownership_debug_summary,
)
from dxf_import.models import GeometryTolerances


KEY = "corner_brace:H"


def source_segments(lines, handle="H", prefix="s"):
    return tuple(CornerBraceSourceSegment(f"{prefix}{i}", handle, line) for i, line in enumerate(lines))


PLATE_POLYGON = ((-400.0, 0.0), (0.0, -50.0), (0.0, 350.0), (-400.0, 300.0))
PLATE_EDGES = frozenset(tuple(sorted(edge)) for edge in polygon_edges(PLATE_POLYGON))
INNER_SHORT_RAILS = frozenset((((-350.0, 50.0), (-350.0, 150.0)), ((-50.0, 50.0), (-50.0, 150.0))))


def plate_lines(*, close_body=True, internal=False, continuation=1000.0):
    """Raw drawing lines of the plate fixture, before any recognition."""
    polygon = PLATE_POLYGON
    lines = [
        ((0.0, 0.0), (continuation, 0.0)),
        ((0.0, 300.0), (continuation, 300.0)),
        *polygon_edges(polygon),
        ((-350.0, 50.0), (-350.0, 150.0)),
        ((-50.0, 50.0), (-50.0, 150.0)),
    ]
    if close_body:
        lines.extend([((0.0, 0.0), (0.0, 300.0)), ((continuation, 0.0), (continuation, 300.0))])
    if internal:
        lines.extend(polygon_edges(((-300.0, 200.0), (-200.0, 200.0), (-200.0, 220.0), (-300.0, 220.0))))
    return tuple(lines)


def canonical_sources_and_bodies(lines, handle="H"):
    """Production finite source table and bodies (canonical core), as Ownership receives them."""
    tolerances = GeometryTolerances()
    supports = _supports_for_lines(tuple(lines))
    geometry = _build_canonical_geometry(KEY, (handle,), supports, tolerances)
    finite = _canonical_finite_bodies(geometry, supports, tolerances)
    return finite.sources, finite.bodies


def body_with_lines(bodies, lines):
    wanted = {tuple(sorted(line)) for line in lines}
    return next(b for b in bodies if {tuple(sorted(f.line)) for f in b.fragments} == wanted)


def source_id(sources, line):
    (match,) = (s.id for s in sources if tuple(sorted(s.line)) == tuple(sorted(line)))
    return match


def plate_fixture(*, close_body=True, internal=False, continuation=1000.0):
    sources, bodies = canonical_sources_and_bodies(
        plate_lines(close_body=close_body, internal=internal, continuation=continuation))
    host = body_with_lines(bodies, (((0.0, 0.0), (continuation, 0.0)), ((0.0, 300.0), (continuation, 300.0))))
    return sources, bodies, host


def rail_ids(host):
    return {f.id for f in host.fragments}


def plate_edge(source):
    return tuple(sorted(source.line)) in PLATE_EDGES

def anchored(sources, bodies):
    graph = build_finite_source_graph(sources)
    return graph, anchor_end_plate_outlines(KEY, ("H",), sources, bodies, graph)


class FiniteContourTests(unittest.TestCase):
    def test_multiline_closed_polyline_and_duplicate_representations(self):
        polygon = ((0.0, 0.0), (100.0, 0.0), (100.0, 200.0), (0.0, 200.0))
        lines = polygon_edges(polygon)
        for variant in (lines, (*lines, *lines), tuple((b, a) for a, b in lines)):
            with self.subTest(segments=len(variant)):
                sources = source_segments(variant)
                graph = build_finite_source_graph(sources)
                self.assertEqual(len(graph.contours), 1)
                covered = {i for edge in graph.contours[0].edge_support for i in edge.segment_ids}
                self.assertEqual(covered, {s.id for s in sources})

    def test_missing_edge_and_real_gap_never_close(self):
        lines = polygon_edges(((0.0, 0.0), (100.0, 0.0), (100.0, 200.0), (0.0, 200.0)))
        self.assertFalse(build_finite_source_graph(source_segments(lines[:-1])).contours)
        for gap in (SOURCE_PRECISION_MM * 1.01, 1.0, 25.0, 50.0):
            with self.subTest(gap=gap):
                broken = (*lines[:-1], (lines[-1][0], (0.0, gap)))
                self.assertFalse(build_finite_source_graph(source_segments(broken)).contours)

    def test_numerical_equality_below_and_at_boundary(self):
        for gap in (0.0, SOURCE_PRECISION_MM * 0.5, SOURCE_PRECISION_MM):
            lines = (((0.0, 0.0), (100.0, 0.0)), ((100.0, 0.0), (100.0, 200.0)),
                     ((100.0, 200.0), (0.0, 200.0)), ((0.0, 200.0), (0.0, gap)))
            with self.subTest(gap=gap):
                self.assertEqual(len(build_finite_source_graph(source_segments(lines)).contours), 1)

    def test_nontransitive_coordinate_chain_cannot_close_gap(self):
        gap = SOURCE_PRECISION_MM * 1.5
        lines = (((0.0, 0.0), (100.0, 0.0)), ((100.0, 0.0), (100.0, 200.0)),
                 ((100.0, 200.0), (0.0, 200.0)), ((0.0, 200.0), (0.0, gap)),
                 ((0.0, gap / 2.0), (-10.0, gap / 2.0)))
        graph = build_finite_source_graph(source_segments(lines))
        self.assertTrue(graph.ambiguous_coordinates)
        self.assertFalse(graph.contours)

    def test_degenerate_geometry_has_no_bounded_contour(self):
        graph = build_finite_source_graph(source_segments([((0.0, 0.0), (100.0, 0.0)), ((100.0, 0.0), (0.0, 0.0))]))
        self.assertFalse(graph.contours)

    def test_partial_overlaps_and_collinear_splits_preserve_outer_boundary(self):
        polygon = ((0.0, 0.0), (100.0, 0.0), (100.0, 200.0), (0.0, 200.0))
        lines = (*polygon_edges(polygon), ((20.0, 0.0), (80.0, 0.0)))
        graph = build_finite_source_graph(source_segments(lines))
        self.assertEqual(len(graph.contours), 1)
        self.assertEqual(len(graph.contours[0].polygon), 4)
        self.assertIn("s4", {i for e in graph.contours[0].edge_support for i in e.segment_ids})


class TerminalAnchoringTests(unittest.TestCase):
    def test_body_large_cycle_and_internal_cells_do_not_create_plate_ambiguity(self):
        sources, bodies, host = plate_fixture(internal=True)
        graph, outlines = anchored(sources, bodies)
        matches = [p for p in outlines if p.host_signature == host.signature]
        self.assertGreater(len(graph.contours), len(matches))
        self.assertEqual(len(matches), 1)
        plate = matches[0]
        self.assertEqual(plate.terminal, 0)
        for rail in plate.rails:
            self.assertTrue(rail.junctions)
            self.assertTrue(rail.outside_support)
            self.assertTrue(all(e.segment_id in rail_ids(host) for e in rail.outside_support))

    def test_nearby_plate_is_not_direct_junction(self):
        sources, bodies, host = plate_fixture(close_body=False)
        shifted = tuple(replace(s, line=tuple((x - 0.01, y) for x, y in s.line)) if plate_edge(s) else s for s in sources)
        _, outlines = anchored(shifted, bodies)
        self.assertFalse(any(p.host_signature == host.signature for p in outlines))

    def test_midbody_closed_region_is_not_terminal_plate(self):
        sources, bodies, host = plate_fixture(close_body=False)
        moved = tuple(replace(s, line=tuple((x + 800.0, y) for x, y in s.line)) if plate_edge(s) else s for s in sources)
        _, outlines = anchored(moved, bodies)
        self.assertFalse(any(p.host_signature == host.signature for p in outlines))

    def test_large_body_region_is_not_terminal_even_with_true_opposite_tail(self):
        sources, bodies, host = plate_fixture(close_body=False)
        large = source_segments(polygon_edges(((-400.0, -50.0), (990.0, -50.0), (990.0, 350.0), (-400.0, 350.0))), prefix='large')
        rails = tuple(s for s in sources if s.id in rail_ids(host))
        _, outlines = anchored((*rails, *large), (host,))
        self.assertFalse(outlines)

    def test_one_rail_junction_is_insufficient(self):
        sources, bodies, host = plate_fixture(close_body=False)
        moved = tuple(replace(s, line=((0.01, 300.0), (1000.0, 300.0))) if s.id == source_id(sources, ((0.0, 300.0), (1000.0, 300.0))) else s for s in sources)
        _, outlines = anchored(moved, bodies)
        self.assertFalse(any(p.host_signature == host.signature for p in outlines))

    def test_crossed_outline_has_no_two_rail_terminal_anchor(self):
        sources, bodies, host = plate_fixture(close_body=False)
        crossed = source_segments(polygon_edges(((-400.0, -50.0), (0.0, 350.0), (-400.0, 350.0), (0.0, -50.0))), prefix="x")
        rails = tuple(s for s in sources if s.id in rail_ids(host))
        _, outlines = anchored((*rails, *crossed), (host,))
        self.assertFalse(outlines)

    def test_true_short_original_continuation_has_no_added_engineering_minimum(self):
        sources, bodies, host = plate_fixture(close_body=False)
        # Keep the selected original IDs while isolating raw terminal coverage.
        for length in (SOURCE_PRECISION_MM * 1.01, 0.001, 0.1, 0.9):
            changed = tuple(replace(s, line=((0.0, s.line[0][1]), (length, s.line[1][1]))) if s.id in rail_ids(host) else s for s in sources)
            with self.subTest(length=length):
                _, outlines = anchored(changed, (host,))
                self.assertEqual(len(outlines), 1)

    def test_normalized_rails_and_subprecision_float_tail_are_not_continuation(self):
        sources, bodies, host = plate_fixture(close_body=False)
        changed = tuple(replace(s, line=((-10.0, s.line[0][1]), (SOURCE_PRECISION_MM * 0.5, s.line[1][1]))) if s.id in rail_ids(host) else s for s in sources)
        # The old supporting lines still extend to 1000: they must not be used.
        _, outlines = anchored(changed, (host,))
        self.assertFalse(outlines)

    def test_permutation_reversal_and_duplicate_lines_preserve_anchor_geometry(self):
        sources, bodies, host = plate_fixture(internal=True)
        _, expected = anchored(sources, bodies)
        shuffled = list(replace(s, line=tuple(reversed(s.line))) for s in sources)
        random.Random(42).shuffle(shuffled)
        duplicate = replace(next(s for s in sources if s.line == ((-400.0, 0.0), (0.0, -50.0))), id="duplicate")
        _, actual = anchored((*shuffled, duplicate), bodies)
        key = lambda p: (p.host_signature, p.terminal, p.contour.polygon)
        self.assertEqual(list(map(key, expected)), list(map(key, actual)))

    def test_rigid_transform_preserves_number_and_terminal_role(self):
        sources, bodies, host = plate_fixture(internal=True)
        _, expected = anchored(sources, bodies)
        angle = 0.37
        def move(p):
            return (p[0] * math.cos(angle) - p[1] * math.sin(angle) + 10000.0,
                    p[0] * math.sin(angle) + p[1] * math.cos(angle) - 20000.0)
        moved, transformed = canonical_sources_and_bodies(
            tuple(tuple(move(p) for p in line) for line in plate_lines(internal=True)))
        _, actual = anchored(moved, transformed)
        self.assertEqual(len(expected), len(actual))
        self.assertEqual([p.terminal for p in expected], [p.terminal for p in actual])

    def test_foreign_exact_source_cannot_supply_outline(self):
        sources, bodies, host = plate_fixture(close_body=False)
        foreign = tuple(replace(s, source_handle="OTHER") if s.id not in rail_ids(host) else s for s in sources)
        _, outlines = anchored(foreign, bodies)
        self.assertFalse(outlines)


class ActualPolygonContainmentTests(unittest.TestCase):
    polygon = ((0.0, 0.0), (400.0, 0.0), (400.0, 400.0), (300.0, 400.0),
               (300.0, 100.0), (100.0, 100.0), (100.0, 400.0), (0.0, 400.0))

    def test_bbox_inside_is_insufficient(self):
        self.assertFalse(polygon_contains_line(self.polygon, ((150.0, 200.0), (250.0, 200.0))))

    def test_concave_polygon_endpoints_inside_middle_outside(self):
        self.assertFalse(polygon_contains_line(self.polygon, ((50.0, 300.0), (350.0, 300.0))))

    def test_full_segment_and_boundary_are_included(self):
        self.assertTrue(polygon_contains_line(self.polygon, ((50.0, 50.0), (350.0, 50.0))))
        self.assertTrue(polygon_contains_line(self.polygon, ((100.0, 100.0), (300.0, 100.0))))

    def test_partial_containment_cannot_be_clipped(self):
        self.assertFalse(polygon_contains_line(self.polygon, ((50.0, 50.0), (500.0, 50.0))))


class SubsidiaryOwnershipTests(unittest.TestCase):
    def assess(self, sources, bodies):
        return classify_corner_brace_end_plates(KEY, ("H",), sources, bodies)

    def test_only_proved_subsidiary_eligibility_is_removed(self):
        sources, bodies, host = plate_fixture()
        before = tuple(bodies)
        assessment = self.assess(sources, bodies)
        self.assertTrue(assessment.suppressed_body_signatures)
        self.assertEqual(assessment.retained_bodies, (host,))
        self.assertEqual(before, bodies)
        self.assertEqual(assessment.sources, sources)
        self.assertEqual(assessment.retained_bodies[0], host)
        for component in assessment.components:
            for signature, index in component.decomposition:
                outline = assessment.outlines[index]
                evidence = next(r for r in assessment.subsidiary_assessments if r.body_signature == signature and r.outline_index == index)
                self.assertTrue(evidence.eligible)
                self.assertTrue(evidence.supporting_segment_ids)
                self.assertEqual(outline.host_signature, host.signature)
                self.assertTrue(outline.contour.edge_support)
                self.assertTrue(all(rail.junctions and rail.outside_support for rail in outline.rails))

    def test_original_same_rail_extension_outside_plate_protects_candidate(self):
        sources, bodies, host = plate_fixture()
        target = body_with_lines(bodies, INNER_SHORT_RAILS)
        # This source is deliberately outside the selected pair, but connected
        # finite coverage on the same B rail is still B-supporting evidence.
        extra = CornerBraceSourceSegment("extension", "H", ((-350.0, 150.0), (-350.0, 500.0)))
        assessment = self.assess((*sources, extra), (host, target))
        self.assertIn(target, assessment.retained_bodies)
        support = next(e for e in assessment.body_support if e.body_signature == target.signature)
        self.assertIn("extension", {m.segment_id for m in support.members})
        self.assertTrue(any("body_support_outside_polygon:extension" in r.counter_evidence for r in assessment.subsidiary_assessments))

    def test_competing_independent_expanded_body_is_not_ignored(self):
        sources, bodies, host = plate_fixture()
        target = body_with_lines(bodies, INNER_SHORT_RAILS)
        extra = CornerBraceSourceSegment("separate_extension", "H", ((-350.0, 400.0), (-350.0, 600.0)))
        fragment = replace(target.fragments[0], id=extra.id, line=extra.line, interval=(400.0, 600.0))
        track = replace(target.rail_tracks[0], id="expanded_track", fragments=(*target.rail_tracks[0].fragments, fragment))
        competing = replace(target, signature="expanded_body", rail_tracks=(track, target.rail_tracks[1]), fragments=(*target.fragments, fragment))
        assessment = self.assess((*sources, extra), (host, target, competing))
        self.assertIn(target, assessment.retained_bodies)
        self.assertTrue(any(any(reason.startswith("independent_body_counter_evidence:") for reason in r.counter_evidence) for r in assessment.subsidiary_assessments))

    def test_unrelated_external_detail_does_not_protect_false_body(self):
        sources, bodies, host = plate_fixture()
        extra = source_segments([((5000.0, 5000.0), (6000.0, 5500.0))], prefix="detail")
        baseline = self.assess(sources, bodies)
        actual = self.assess((*sources, *extra), bodies)
        self.assertEqual(actual.suppressed_body_signatures, baseline.suppressed_body_signatures)
        self.assertEqual(actual.retained_bodies, (host,))
        self.assertEqual(len(actual.sources), len(sources) + 1)

    def test_multiple_anchored_contours_keep_whole_interacting_component(self):
        sources, bodies, host = plate_fixture()
        # A second real closing boundary spans both host rails, unlike an
        # arbitrary internal cell. It must remain a competing plate candidate.
        extra = CornerBraceSourceSegment("second_boundary", "H", ((-200.0, -25.0), (-200.0, 325.0)))
        assessment = self.assess((*sources, extra), bodies)
        host_outlines = [p for p in assessment.outlines if p.host_signature == host.signature]
        self.assertGreater(len(host_outlines), 1)
        self.assertFalse(assessment.suppressed_body_signatures)
        self.assertTrue(any("ambiguous_terminal_contours" in c.reasons for c in assessment.components))

    def test_two_genuine_bodies_and_independent_plate_components_survive(self):
        sources, bodies, host = plate_fixture()
        offset = 5000.0
        translated = tuple(tuple((x + offset, y + offset) for x, y in line) for line in plate_lines())
        sources, bodies = canonical_sources_and_bodies((*plate_lines(), *translated))
        host = body_with_lines(bodies, (((0.0, 0.0), (1000.0, 0.0)), ((0.0, 300.0), (1000.0, 300.0))))
        other_host = body_with_lines(bodies, (((offset, offset), (1000.0 + offset, offset)),
                                              ((offset, 300.0 + offset), (1000.0 + offset, 300.0 + offset))))
        assessment = self.assess(sources, bodies)
        self.assertEqual(set(assessment.retained_bodies), {host, other_host})
        self.assertEqual(len(assessment.components), 2)

    def test_ambiguous_component_does_not_block_independent_proof(self):
        sources, bodies, host = plate_fixture()
        translated = tuple(tuple((x + 5000.0, y + 5000.0) for x, y in line) for line in plate_lines())
        extra = ((4800.0, 4975.0), (4800.0, 5325.0))
        sources, all_bodies = canonical_sources_and_bodies((*plate_lines(), *translated, extra))
        host = body_with_lines(all_bodies, (((0.0, 0.0), (1000.0, 0.0)), ((0.0, 300.0), (1000.0, 300.0))))
        other_bodies = tuple(b for b in all_bodies if all(x >= 4000.0 for f in b.fragments for x, _ in f.line))
        self.assertEqual(len(all_bodies), 2 * len(bodies))
        assessment = self.assess(sources, all_bodies)
        self.assertIn(host, assessment.retained_bodies)
        self.assertTrue(all(b in assessment.retained_bodies for b in other_bodies))
        self.assertTrue(assessment.suppressed_body_signatures)
        self.assertTrue(any(c.status == "proved" and c.decomposition for c in assessment.components))
        self.assertTrue(any("ambiguous_terminal_contours" in c.reasons for c in assessment.components))

    def test_geometrically_equivalent_body_representation_is_not_second_host(self):
        sources, bodies, host = plate_fixture()
        duplicate_host = replace(host, signature="equivalent_host_representation")
        assessment = self.assess(sources, (*bodies, duplicate_host))
        self.assertTrue(assessment.suppressed_body_signatures)
        self.assertEqual(set(assessment.retained_bodies), {host, duplicate_host})

    def test_missing_support_and_changed_active_geometry_recompute_safely(self):
        sources, bodies, host = plate_fixture()
        baseline = self.assess(sources, bodies)
        self.assertTrue(baseline.suppressed_body_signatures)
        changed = tuple(s for s in sources if s.id != source_id(sources, ((-400.0, 0.0), (0.0, -50.0))))
        actual = self.assess(changed, bodies)
        self.assertFalse(actual.suppressed_body_signatures)
        self.assertEqual(actual.retained_bodies, bodies)

    def test_permutation_and_reversal_preserve_ownership(self):
        sources, bodies, host = plate_fixture()
        baseline = self.assess(sources, bodies)
        changed = tuple(replace(s, line=tuple(reversed(s.line))) for s in reversed(sources))
        actual = self.assess(changed, tuple(reversed(bodies)))
        self.assertEqual(actual.suppressed_body_signatures, baseline.suppressed_body_signatures)
        self.assertEqual(actual.retained_bodies, baseline.retained_bodies)

    def test_same_plate_multiple_non_equivalent_hosts_preserves_candidates(self):
        sources, bodies, host = plate_fixture()
        target = body_with_lines(bodies, INNER_SHORT_RAILS)
        extra = (((0.0, 30.0), (1000.0, 30.0)), ((0.0, 330.0), (1000.0, 330.0)))
        sources, all_bodies = canonical_sources_and_bodies((*plate_lines(), *extra))
        host = body_with_lines(all_bodies, (((0.0, 0.0), (1000.0, 0.0)), ((0.0, 300.0), (1000.0, 300.0))))
        target = body_with_lines(all_bodies, INNER_SHORT_RAILS)
        other = body_with_lines(all_bodies, extra)
        assessment = self.assess(sources, (host, other, target))
        self.assertFalse(assessment.suppressed_body_signatures)
        self.assertTrue(any("same_plate_multiple_hosts" in c.reasons for c in assessment.components))

    def test_cyclic_ownership_has_no_greedy_winner(self):
        sources, bodies, host = plate_fixture()
        outline = self.assess(sources, bodies).outlines[0]
        outlines = (replace(outline, host_signature="A"), replace(outline, host_signature="B", terminal=1))
        relations = (SubsidiaryAssessment("B", 0, ("b",), ()), SubsidiaryAssessment("A", 1, ("a",), ()))
        support = {s: BodySupportingEvidence(s, (), ()) for s in ("A", "B")}
        result = _resolve_component(("A", "B"), outlines, relations, support)
        self.assertEqual(result.status, "unproved")
        self.assertFalse(result.decomposition)

    def test_overlapping_alternative_owners_require_unique_decomposition(self):
        sources, bodies, host = plate_fixture()
        outline = self.assess(sources, bodies).outlines[0]
        shifted_contour = replace(outline.contour, polygon=tuple((x + 10.0, y) for x, y in outline.contour.polygon))
        outlines = (replace(outline, host_signature="A"), replace(outline, host_signature="D", contour=shifted_contour))
        relations = (SubsidiaryAssessment("B", 0, ("b",), ()), SubsidiaryAssessment("B", 1, ("b",), ()))
        support = {s: BodySupportingEvidence(s, (), ()) for s in ("A", "B", "D")}
        result = _resolve_component(("A", "B", "D"), outlines, relations, support)
        self.assertEqual(result.status, "unproved")
        self.assertFalse(result.decomposition)

    def test_untraceable_selected_fragment_preserves_body(self):
        sources, bodies, host = plate_fixture()
        target = body_with_lines(bodies, INNER_SHORT_RAILS)
        missing = source_id(sources, ((-350.0, 50.0), (-350.0, 150.0)))
        assessment = self.assess(tuple(s for s in sources if s.id != missing), (host, target))
        self.assertIn(target, assessment.retained_bodies)
        self.assertTrue(any(f"missing_original_segment:{missing}" in r.counter_evidence for r in assessment.subsidiary_assessments))


class OwnershipWorkflowTests(unittest.TestCase):
    def setUp(self):
        from tests.corner_brace_workflow_ownership_comparison import WorkflowOwnershipComparison
        self.comparison = WorkflowOwnershipComparison()
        self.comparison.__enter__()
        self.addCleanup(self.comparison.__exit__, None, None, None)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'ownership.dxf'
        doc = ezdxf.new('R2018')
        for layer in ('CORNER', 'WALER', 'STRUT'):
            doc.layers.add(layer)
        block = doc.blocks.new('ARBITRARY_NAME')
        for line in plate_lines():
            block.add_line(*line)
        self.handle = doc.modelspace().add_blockref(block.name, (0.0, 0.0), dxfattribs={'layer':'CORNER'}).dxf.handle
        from tests.dxf_waler_fixtures import add_waler_face
        add_waler_face(doc.modelspace(), (0.0, -500.0), (0.0, 800.0), offset=(-350.0, 0.0), dxfattribs={'layer':'WALER'})
        doc.modelspace().add_line((1000.0, -500.0), (1000.0, 800.0), dxfattribs={'layer':'STRUT'})
        doc.modelspace().add_line((0.0, 500.0), (1500.0, 500.0), dxfattribs={'layer':'STRUT'})
        doc.saveas(self.path)
        self.roles = {'CORNER':'corner_brace', 'WALER':'waler', 'STRUT':'strut'}

    def workflow(self, state=None):
        from dxf_import.importer import DXFImporter
        from dxf_import.review_workflow import DXFReviewWorkflow
        workflow = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_state=state, resume_review=state is not None)
        workflow.recognize(self.roles)
        return workflow

    def evidence(self, workflow):
        record = next(d for d in workflow.world_result.entity_debug if d.status == 'end_plate_ownership' and d.handle == self.handle)
        return self.comparison.summary(workflow, record)

    def physical_bodies(self, workflow):
        record = next(d for d in workflow.world_result.entity_debug if d.status == 'end_plate_ownership' and d.handle == self.handle)
        return self.comparison.bodies(workflow, record)

    def test_debug_projection_and_disk_pause_resume_use_current_geometry(self):
        original_bytes = self.path.read_bytes()
        workflow = self.workflow()
        first = self.evidence(workflow)
        # The admission gate now removes subsidiary Body roles before
        # Ownership. Their raw geometry remains structured evidence, so the
        # survivor still sees the same contour without an Ownership suppression.
        self.assertFalse(first['suppressed_body_signatures'])
        self.assertEqual(len(workflow.world_result.corner_brace_body_evidence), 5)
        self.assertEqual(
            (1, 4),
            (
                sum(e.admitted for e in workflow.world_result._corner_brace_admission_evidence),
                sum(not e.admitted for e in workflow.world_result._corner_brace_admission_evidence),
            ),
        )
        self.assertEqual(len(workflow.world_result.corner_braces), 1)
        # Durable state stores user decisions, not an authoritative suppression
        # list. Existing debug text is an informational result projection only.
        state = workflow.serialize_review_state(layer_roles=self.roles)
        self.assertNotIn('end_plate_ownership', state)
        self.assertNotIn('suppressed_body_signatures', state)
        resumed = self.workflow(json.loads(json.dumps(state)))
        self.assertEqual(self.evidence(resumed), first)
        # Resume preserves protected authority, so the operation-local physical
        # subject namespace may change while the complete body geometry stays
        # identical. Compare geometry without weakening source provenance.
        def geometry(body):
            return (
                body.group_key,
                body.source_handles,
                body.midline,
                body.rail_separation_mm,
                tuple(track.supporting_line for track in body.rail_tracks),
            )
        self.assertEqual(
            tuple(map(geometry, workflow.world_result.corner_brace_body_evidence)),
            tuple(map(geometry, resumed.world_result.corner_brace_body_evidence)),
        )
        self.assertTrue(all(
            evidence.body_signature in {
                body.signature for body in resumed.world_result.corner_brace_body_evidence
            }
            for evidence in resumed.world_result._corner_brace_admission_evidence
        ))
        self.assertEqual(self.path.read_bytes(), original_bytes)

    def test_exclusion_restore_and_elevation_preserve_original_subject(self):
        workflow = self.workflow()
        original = workflow.world_result.corner_braces[0]
        workflow.set_member_elevation('corner_brace', original.id, '-3')
        body = workflow.world_result.corner_brace_body_evidence[0]
        before = workflow.serialize_review_state(layer_roles=self.roles)
        target = next(i for i in workflow.review_items if i.role == 'corner_brace' and i.member_id == original.id)
        plan, restoring, _identity = workflow.plan_source_exclusion_for_item(target)
        self.assertFalse(restoring)
        workflow.commit_source_exclusion_plan(plan)
        self.assertFalse(workflow.world_result.corner_brace_body_evidence)
        excluded = next(i for i in workflow.review_items if i.role == 'corner_brace' and i.status == 'excluded')
        plan, restoring, _identity = workflow.plan_source_exclusion_for_item(excluded)
        self.assertTrue(restoring)
        workflow.commit_source_exclusion_plan(plan)
        self.assertIn(body, workflow.world_result.corner_brace_body_evidence)
        self.assertEqual(5, len(workflow.world_result.corner_brace_body_evidence))
        self.assertEqual(
            (1, 4),
            (
                sum(e.admitted for e in workflow.world_result._corner_brace_admission_evidence),
                sum(not e.admitted for e in workflow.world_result._corner_brace_admission_evidence),
            ),
        )
        after = workflow.serialize_review_state(layer_roles=self.roles)
        self.assertEqual(after['center_elevations'], before['center_elevations'])
        self.assertFalse(self.evidence(workflow)['suppressed_body_signatures'])

    def test_closed_polyline_plate_uses_same_conservative_ownership(self):
        doc = ezdxf.readfile(self.path)
        block = doc.blocks['ARBITRARY_NAME']
        for entity in list(block)[2:6]:
            block.delete_entity(entity)
        block.add_lwpolyline([(-400.0,0.0),(0.0,-50.0),(0.0,350.0),(-400.0,300.0)], close=True)
        doc.saveas(self.path)
        workflow = self.workflow()
        evidence = self.evidence(workflow)
        self.assertFalse(evidence['suppressed_body_signatures'])
        self.assertEqual(len(workflow.world_result.corner_brace_body_evidence), 5)
        admitted = tuple(
            item for item in workflow.world_result._corner_brace_admission_evidence
            if item.admitted
        )
        self.assertEqual(1, len(admitted))
        selected = next(
            body for body in workflow.world_result.corner_brace_body_evidence
            if body.signature == admitted[0].body_signature
        )
        self.assertEqual(selected.rail_separation_mm, 300.0)


if __name__ == "__main__":
    unittest.main()
