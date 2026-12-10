"""Conservative source geometry and terminal ownership contract tests."""

from dataclasses import replace
import math
import random
import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
import json

import ezdxf

from dxf_import.corner_brace_recognition import (
    CornerBraceSourceSegment,
    build_corner_brace_body_hypotheses,
)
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


def plate_fixture(*, close_body=True, internal=False, continuation=1000.0):
    polygon = ((-400.0, 0.0), (0.0, -50.0), (0.0, 350.0), (-400.0, 300.0))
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
    sources = source_segments(lines)
    bodies = build_corner_brace_body_hypotheses(KEY, ("H",), sources, GeometryTolerances())
    host = next(b for b in bodies if all(f.id in {"s0", "s1"} for f in b.fragments))
    return sources, bodies, host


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
            self.assertTrue(all(e.segment_id in {"s0", "s1"} for e in rail.outside_support))

    def test_nearby_plate_is_not_direct_junction(self):
        sources, bodies, host = plate_fixture(close_body=False)
        shifted = tuple(replace(s, line=tuple((x - 0.01, y) for x, y in s.line)) if 2 <= i <= 5 else s for i, s in enumerate(sources))
        _, outlines = anchored(shifted, bodies)
        self.assertFalse(any(p.host_signature == host.signature for p in outlines))

    def test_midbody_closed_region_is_not_terminal_plate(self):
        sources, bodies, host = plate_fixture(close_body=False)
        moved = tuple(replace(s, line=tuple((x + 800.0, y) for x, y in s.line)) if 2 <= i <= 5 else s for i, s in enumerate(sources))
        _, outlines = anchored(moved, bodies)
        self.assertFalse(any(p.host_signature == host.signature for p in outlines))

    def test_large_body_region_is_not_terminal_even_with_true_opposite_tail(self):
        sources, bodies, host = plate_fixture(close_body=False)
        large = source_segments(polygon_edges(((-400.0, -50.0), (990.0, -50.0), (990.0, 350.0), (-400.0, 350.0))), prefix='large')
        _, outlines = anchored((*sources[:2], *large), (host,))
        self.assertFalse(outlines)

    def test_one_rail_junction_is_insufficient(self):
        sources, bodies, host = plate_fixture(close_body=False)
        moved = tuple(replace(s, line=((0.01, 300.0), (1000.0, 300.0))) if s.id == "s1" else s for s in sources)
        _, outlines = anchored(moved, bodies)
        self.assertFalse(any(p.host_signature == host.signature for p in outlines))

    def test_crossed_outline_has_no_two_rail_terminal_anchor(self):
        sources, bodies, host = plate_fixture(close_body=False)
        crossed = source_segments(polygon_edges(((-400.0, -50.0), (0.0, 350.0), (-400.0, 350.0), (0.0, -50.0))), prefix="x")
        _, outlines = anchored((*sources[:2], *crossed), (host,))
        self.assertFalse(outlines)

    def test_true_short_original_continuation_has_no_added_engineering_minimum(self):
        sources, bodies, host = plate_fixture(close_body=False)
        # Keep the selected original IDs while isolating raw terminal coverage.
        for length in (SOURCE_PRECISION_MM * 1.01, 0.001, 0.1, 0.9):
            changed = tuple(replace(s, line=((0.0, s.line[0][1]), (length, s.line[1][1]))) if s.id in {"s0", "s1"} else s for s in sources)
            with self.subTest(length=length):
                _, outlines = anchored(changed, (host,))
                self.assertEqual(len(outlines), 1)

    def test_normalized_rails_and_subprecision_float_tail_are_not_continuation(self):
        sources, bodies, host = plate_fixture(close_body=False)
        changed = tuple(replace(s, line=((-10.0, s.line[0][1]), (SOURCE_PRECISION_MM * 0.5, s.line[1][1]))) if s.id in {"s0", "s1"} else s for s in sources)
        # The old supporting lines still extend to 1000: they must not be used.
        _, outlines = anchored(changed, (host,))
        self.assertFalse(outlines)

    def test_permutation_reversal_and_duplicate_lines_preserve_anchor_geometry(self):
        sources, bodies, host = plate_fixture(internal=True)
        _, expected = anchored(sources, bodies)
        shuffled = list(replace(s, line=tuple(reversed(s.line))) for s in sources)
        random.Random(42).shuffle(shuffled)
        duplicate = replace(sources[2], id="duplicate")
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
        moved = tuple(replace(s, line=tuple(move(p) for p in s.line)) for s in sources)
        transformed = build_corner_brace_body_hypotheses(KEY, ("H",), moved, GeometryTolerances())
        _, actual = anchored(moved, transformed)
        self.assertEqual(len(expected), len(actual))
        self.assertEqual([p.terminal for p in expected], [p.terminal for p in actual])

    def test_foreign_exact_source_cannot_supply_outline(self):
        sources, bodies, host = plate_fixture(close_body=False)
        foreign = tuple(replace(s, source_handle="OTHER") if s.id not in {"s0", "s1"} else s for s in sources)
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


class CandidatePipelineTests(unittest.TestCase):
    def build(self, *, detail=False):
        from tests.test_dxf_corner_brace_occluded_recognition import _group_from_segments
        from dxf_import.recognition import _corner_brace_candidates_from_group
        sources, _bodies, _host = plate_fixture()
        lines = tuple(s.line for s in sources)
        if detail:
            lines += (((5000.0, 5000.0), (6000.0, 5000.0)), ((5000.0, 5300.0), (6000.0, 5300.0)))
        group = _group_from_segments(lines, key=KEY)
        candidates, messages = _corner_brace_candidates_from_group(group, GeometryTolerances())
        return group, candidates, messages

    def test_filter_precedes_selection_and_keeps_host_and_raw_lines(self):
        from dxf_import.corner_brace_recognition import select_corner_brace_body_outcome
        with patch('dxf_import.recognition.select_corner_brace_body_outcome', wraps=select_corner_brace_body_outcome) as select:
            group, candidates, messages = self.build()
        self.assertFalse(messages)
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        evidence = candidate.corner_brace_end_plate_ownership
        self.assertTrue(evidence.suppressed_body_signatures)
        selected_input = select.call_args.args[0]
        self.assertEqual(tuple(selected_input), evidence.retained_bodies)
        self.assertFalse(set(evidence.suppressed_body_signatures) & {b.signature for b in selected_input})
        host = candidate.corner_brace_body_evidence
        self.assertIs(host, evidence.retained_bodies[0])
        self.assertEqual((candidate.start, candidate.end), host.midline)
        self.assertEqual(candidate.source_width, host.rail_separation_mm)
        self.assertEqual(candidate.selected_rail_lines, tuple(t.supporting_line for t in host.rail_tracks))
        raw = {tuple(sorted(line)) for p in group.primitives for line in p.segments()}
        retained = {tuple(sorted(line)) for line in candidate.boundary_lines}
        self.assertTrue(raw <= retained)
        self.assertEqual(candidate.handles, {'H'})
        import json
        debug = json.loads(ownership_debug_summary(evidence))
        self.assertEqual(len(debug['proofs']), len(evidence.suppressed_body_signatures))
        self.assertTrue(all(p['original_segments'] and p['outline']['rails'] for p in debug['proofs']))

    def test_relationships_consume_only_filtered_bodies_and_host_failure_remains(self):
        from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate
        from dxf_import.recognition import _refine_corner_brace_axis_intersections
        group, candidates, _messages = self.build()
        host = candidates[0].corner_brace_body_evidence
        waler = _member_candidate((0.0, -500.0), (0.0, 800.0), handle='W')
        strut = _member_candidate((1000.0, -500.0), (1000.0, 800.0), handle='S')
        roles = {'corner_brace': candidates, 'waler': [waler], 'strut': [strut]}
        self.assertFalse(_refine_corner_brace_axis_intersections(roles, GeometryTolerances()))
        self.assertEqual(len(roles['corner_brace']), 1)
        self.assertEqual({c.corner_brace_body_evidence.signature for c in roles['corner_brace_evidence']}, {host.signature})
        _group, missing, _messages = self.build()
        failed = {'corner_brace': missing, 'waler': [], 'strut': [strut]}
        errors = _refine_corner_brace_axis_intersections(failed, GeometryTolerances())
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].code, 'CORNER_BRACE_RELATIONSHIP_UNRESOLVED')
        self.assertIn(host.signature, errors[0].message)
        self.assertEqual(missing[0].corner_brace_body_evidence, host)
        self.assertEqual(missing[0].corner_brace_end_plate_ownership, candidates[0].corner_brace_end_plate_ownership)
        _group, competing, _messages = self.build()
        duplicate = replace(waler, handles={'OTHER_W'}, source_keys={'OTHER_W'})
        errors = _refine_corner_brace_axis_intersections({'corner_brace': competing, 'waler': [waler, duplicate], 'strut': [strut]}, GeometryTolerances())
        self.assertTrue(any(m.code == 'CORNER_BRACE_RELATIONSHIP_UNRESOLVED' for m in errors))
        self.assertEqual(competing[0].corner_brace_end_plate_ownership, candidates[0].corner_brace_end_plate_ownership)

    def test_same_source_other_genuine_body_error_is_not_cleaned(self):
        from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate
        from dxf_import.recognition import _refine_corner_brace_axis_intersections
        group, candidates, messages = self.build(detail=True)
        self.assertFalse(messages)
        self.assertEqual(len(candidates), 2)
        roles = {'corner_brace': candidates,
                 'waler': [_member_candidate((0.0, -500.0), (0.0, 800.0), handle='W')],
                 'strut': [_member_candidate((1000.0, -500.0), (1000.0, 800.0), handle='S')]}
        errors = _refine_corner_brace_axis_intersections(roles, GeometryTolerances())
        self.assertEqual(len(roles['corner_brace']), 1)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].source_handles, ('H',))
        self.assertEqual(errors[0].code, 'CORNER_BRACE_RELATIONSHIP_UNRESOLVED')

    def test_original_terminal_line_and_gap_assessments_are_unchanged(self):
        from dxf_import.corner_brace_recognition import assess_corner_brace_relationship
        _group, candidates, messages = self.build()
        candidate = candidates[0]
        host = candidate.corner_brace_body_evidence
        sources = candidate.corner_brace_end_plate_ownership.sources
        tolerance = GeometryTolerances()
        self.assertEqual(set(host.terminal_plate_evidence), {
            ((0.0, -50.0), (0.0, 350.0)), ((0.0, 0.0), (0.0, 300.0)),
            ((1000.0, 0.0), (1000.0, 300.0)),
        })
        before = assess_corner_brace_relationship(host, waler_source_handles=('W',), strut_source_handles=('S',),
            waler_intersection=(0.0,150.0), strut_intersection=(1000.0,150.0),
            occluding_lines=candidate.corner_brace_occluding_lines, tolerances=tolerance)
        self.assertTrue(before.hard_valid)
        self.assertEqual(before.classification, 'complete')
        self.assertEqual(before.per_rail_union_coverage, (1.0, 1.0))
        self.assertEqual(before.per_end_extensions_mm, (0.0, 0.0))
        self.assertFalse(before.internal_gaps or before.terminal_gaps)

    def test_other_body_ambiguity_does_not_reintroduce_suppressed_hypotheses(self):
        from tests.test_dxf_corner_brace_occluded_recognition import _group_from_segments
        from dxf_import.recognition import _corner_brace_candidates_from_group
        sources, bodies, host = plate_fixture()
        lines = tuple(s.line for s in sources) + tuple(((5000.0, y), (6000.0, y)) for y in (5000.0, 5300.0, 5600.0))
        candidates, messages = _corner_brace_candidates_from_group(_group_from_segments(lines, key=KEY), GeometryTolerances())
        self.assertTrue(any(m.code == 'CORNER_BRACE_BODY_UNRESOLVED' for m in messages))
        evidence = candidates[0].corner_brace_end_plate_ownership
        self.assertTrue(evidence.suppressed_body_signatures)
        self.assertFalse({c.corner_brace_body_evidence.signature for c in candidates} & set(evidence.suppressed_body_signatures))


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
        target = next(b for b in bodies if {f.id for f in b.fragments} == {"s6", "s7"})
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
        target = next(b for b in bodies if {f.id for f in b.fragments} == {"s6", "s7"})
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
        translated = tuple(replace(s, id="d" + s.id, line=tuple((x + offset, y + offset) for x, y in s.line)) for s in sources)
        other_bodies = build_corner_brace_body_hypotheses(KEY, ("H",), translated, GeometryTolerances())
        other_host = next(b for b in other_bodies if {f.id for f in b.fragments} == {"ds0", "ds1"})
        assessment = self.assess((*sources, *translated), (*bodies, *other_bodies))
        self.assertEqual(set(assessment.retained_bodies), {host, other_host})
        self.assertEqual(len(assessment.components), 2)

    def test_ambiguous_component_does_not_block_independent_proof(self):
        sources, bodies, host = plate_fixture()
        translated = tuple(replace(s, id="d" + s.id, line=tuple((x + 5000.0, y + 5000.0) for x, y in s.line)) for s in sources)
        other_bodies = build_corner_brace_body_hypotheses(KEY, ("H",), translated, GeometryTolerances())
        extra = CornerBraceSourceSegment("second_boundary", "H", ((4800.0, 4975.0), (4800.0, 5325.0)))
        assessment = self.assess((*sources, *translated, extra), (*bodies, *other_bodies))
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
        changed = tuple(s for s in sources if s.id != "s2")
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
        target = next(b for b in bodies if {f.id for f in b.fragments} == {"s6", "s7"})
        extra = source_segments([((0.0, 30.0), (1000.0, 30.0)), ((0.0, 330.0), (1000.0, 330.0))], prefix="d")
        other = build_corner_brace_body_hypotheses(KEY, ("H",), extra, GeometryTolerances())[0]
        assessment = self.assess((*sources, *extra), (host, other, target))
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
        target = next(b for b in bodies if {f.id for f in b.fragments} == {"s6", "s7"})
        assessment = self.assess(tuple(s for s in sources if s.id != "s6"), (host, target))
        self.assertIn(target, assessment.retained_bodies)
        self.assertTrue(any("missing_original_segment:s6" in r.counter_evidence for r in assessment.subsidiary_assessments))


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
        sources, _bodies, _host = plate_fixture()
        for source in sources:
            block.add_line(*source.line)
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


class ExistingDxfOwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from dxf_import.importer import DXFImporter
        from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH
        from tests.corner_brace_end_plate_samples import sample_corner_groups
        cls.importer = DXFImporter(Y05_THIRD_FLOOR_DXF_PATH).read()
        cls.groups = {g.root_handle:g for g in sample_corner_groups(cls.importer)}

    def test_y05_named_cases_deliver_proof_or_explicit_failed_layer(self):
        from tests.corner_brace_end_plate_samples import assess_sample_group
        from dxf_import.corner_brace_recognition import select_corner_brace_body_outcome
        from dxf_import.recognition import _corner_brace_candidates_from_group, _refine_corner_brace_axis_intersections
        for handle in ('1635', '16C5'):
            with self.subTest(handle=handle):
                group = self.groups[handle]
                evidence = assess_sample_group(group)
                self.assertEqual(len(evidence.sources), 140)
                self.assertEqual(len(evidence.retained_bodies), 3)
                self.assertFalse(evidence.suppressed_body_signatures)
                self.assertTrue(any('ambiguous_terminal_contours' in c.reasons for c in evidence.components))
                self.assertTrue(evidence.outlines)
                self.assertTrue(all(len(p.rails) == 2 and all(r.junctions and r.outside_support for r in p.rails) for p in evidence.outlines))
                # Exhibit different eligibility, rather than treating an
                # arbitrary unanchored cell as a competing terminal plate.
                witness_found = False
                for relation in evidence.subsidiary_assessments:
                    selected_outline = evidence.outlines[relation.outline_index]
                    alternatives = [i for i,p in enumerate(evidence.outlines)
                                    if p.host_signature == selected_outline.host_signature and p.terminal == selected_outline.terminal
                                    and not any(r.body_signature == relation.body_signature and r.outline_index == i for r in evidence.subsidiary_assessments)]
                    if relation.eligible and alternatives:
                        witness_found = True
                        break
                self.assertTrue(witness_found)
                candidates, messages = _corner_brace_candidates_from_group(group, GeometryTolerances())
                self.assertEqual({c.corner_brace_body_evidence.signature for c in candidates}, {b.signature for b in evidence.retained_bodies})
                host = next(b for b in evidence.retained_bodies if abs(b.rail_separation_mm - 300.0) < 1e-6)
                candidate = next(c for c in candidates if c.corner_brace_body_evidence.signature == host.signature)
                self.assertEqual(candidate.corner_brace_body_evidence, host)
                errors = _refine_corner_brace_axis_intersections({'corner_brace':candidates,'waler':[],'strut':[]}, GeometryTolerances())
                self.assertTrue(any(host.signature in m.message for m in errors))
                from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate
                def face(point):
                    normal = host.canonical_normal
                    return tuple((point[0] + sign * 1000.0 * normal[0], point[1] + sign * 1000.0 * normal[1]) for sign in (-1,1))
                controlled, _messages = _corner_brace_candidates_from_group(group, GeometryTolerances())
                roles = {'corner_brace':controlled,
                         'waler':[_member_candidate(*face(host.midline[0]), handle='CONTROLLED_W')],
                         'strut':[_member_candidate(*face(host.midline[1]), handle='CONTROLLED_S')]}
                remaining_errors = _refine_corner_brace_axis_intersections(roles, GeometryTolerances())
                self.assertEqual({c.corner_brace_body_evidence.signature for c in roles['corner_brace']}, {host.signature})
                self.assertEqual(len(remaining_errors), 2)
                self.assertTrue(all(m.code == 'CORNER_BRACE_RELATIONSHIP_UNRESOLVED' for m in remaining_errors))

    def test_y05_current_unresolved_source_is_not_ignored_by_name(self):
        from tests.corner_brace_end_plate_samples import assess_sample_group
        from dxf_import.recognition import _corner_brace_candidates_from_group
        group = self.groups['178D']
        evidence = assess_sample_group(group)
        self.assertFalse(evidence.suppressed_body_signatures)
        candidates, messages = _corner_brace_candidates_from_group(group, GeometryTolerances())
        self.assertTrue(candidates or messages)

    def test_y29_first_floor_multi_body_sources_keep_original_enumeration_and_import(self):
        from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
        from tests.sample_dxf_assets import Y29_FIRST_FLOOR_DXF_PATH
        from tests.corner_brace_end_plate_samples import sample_corner_groups, assess_sample_group
        from tests.test_dxf_corner_brace_occluded_recognition import LAYER_USE_TO_ROLE
        importer = DXFImporter(Y29_FIRST_FLOOR_DXF_PATH).read()
        selected = {}
        for group in sample_corner_groups(importer):
            for block in group.block_instances:
                if block.block_name in {'JIB40-2','JIB40-4'}:
                    selected.setdefault(block.block_name, group)
        self.assertEqual(set(selected), {'JIB40-2','JIB40-4'})
        for name, group in selected.items():
            evidence = assess_sample_group(group)
            self.assertFalse(evidence.suppressed_body_signatures)
            self.assertEqual(len(evidence.retained_bodies), 6 if name == 'JIB40-2' else 5)
        roles = {layer:LAYER_USE_TO_ROLE[usage] for layer,usage in default_layer_mapping_for_file(Y29_FIRST_FLOOR_DXF_PATH).items() if layer in importer.layer_names}
        current = importer.convert(layer_roles=roles)
        def no_suppression(group_key, handles, sources, bodies):
            result = classify_corner_brace_end_plates(group_key, handles, sources, bodies)
            return replace(result, retained_bodies=tuple(bodies), suppressed_body_signatures=())
        with patch('dxf_import.recognition.classify_corner_brace_end_plates', side_effect=no_suppression):
            baseline = importer.convert(layer_roles=roles)
        for field in ('corner_braces','corner_brace_body_evidence','corner_brace_relationship_assessments','corner_brace_connections',
                      'walers','struts','braces','columns','beams','messages','source_geometry'):
            self.assertEqual(getattr(current,field), getattr(baseline,field), field)

    def test_y05_first_floor_named_sources_keep_existing_body_evidence(self):
        from dxf_import.importer import DXFImporter
        from tests.sample_dxf_assets import Y05_DXF_PATH
        from tests.corner_brace_end_plate_samples import sample_corner_groups, assess_sample_group
        from dxf_import.recognition import _corner_brace_candidates_from_group
        importer = DXFImporter(Y05_DXF_PATH).read()
        groups = {g.root_handle:g for g in sample_corner_groups(importer)}
        for handle in ('101E','1081','104C','F9E','FB7'):
            with self.subTest(handle=handle):
                group = groups[handle]
                evidence = assess_sample_group(group)
                self.assertFalse(evidence.suppressed_body_signatures)
                self.assertEqual(len(evidence.retained_bodies), 1)
                candidates, messages = _corner_brace_candidates_from_group(group, GeometryTolerances())
                self.assertFalse(messages)
                self.assertEqual(tuple(c.corner_brace_body_evidence for c in candidates), evidence.retained_bodies)
                self.assertAlmostEqual(candidates[0].source_width, 300.0, places=5)


if __name__ == "__main__":
    unittest.main()
