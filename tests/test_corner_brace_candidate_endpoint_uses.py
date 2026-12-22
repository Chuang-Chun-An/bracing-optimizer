"""Computational support union must not erase proven source endpoint uses."""
from dataclasses import replace
import math
import unittest

from dxf_import.candidate_points import CandidatePointBuilder, CandidatePointStore
from dxf_import.controllers import SelectionController
from dxf_import.models import CornerBrace, EngineeringLineCandidate, GeometryTolerances, SelectionState, SourceGeometry
from tests.corner_brace_operation_provenance import traced_world


class CornerBraceCandidateEndpointUsesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world, _view = traced_world(operation=object())
        cls.body, = world.corner_brace_body_evidence

    def member(self, *, merged=True, source='recognized_boundary', selection_source='auto'):
        boundaries = ((((100., 0.), (100., 62.)),) if merged else
            (((100., 0.), (100., 50.)), ((100., 50.), (100., 62.))))
        lines = (((0., 150.), (600., 150.)), *boundaries, ((100., 50.), (200., 50.)))
        return CornerBrace('CB-test', (0., 150.), (600., 150.), 'CORNER', ('T1',), ('LINE',),
            'corner_brace_visible_body_length', True, 300., 1.,
            line_candidates=tuple(EngineeringLineCandidate('line_' + str(i), 'finite source', *line,
                source if i > 1 else 'corner_brace_visible_body_length') for i, line in enumerate(lines, 1)),
            selected_candidate_id='line_1', body_geometry_evidence=self.body, selection_source=selection_source)

    def sources(self, *, next_start=50., role='corner_brace', handle='T1'):
        return tuple(SourceGeometry(role, handle, line, False, 'CORNER', 'LINE') for line in (
            ((100., 0.), (100., 50.)), ((100., next_start), (100., 62.)),
            ((100., 50.), (200., 50.))))

    def build(self, member=None, sources=None):
        return CandidatePointBuilder(self.sources() if sources is None else sources, (), GeometryTolerances()).build(
            self.member() if member is None else member)

    def seam(self, member):
        point, = tuple(p for p in member.candidate_points if math.dist(p.world_point, (100., 50.)) < 1e-6)
        return point

    def test_exact_adjacent_sources_keep_both_uses_without_restoring_raw_line_choices(self):
        old = self.build(self.member(merged=False))
        member = self.member()
        current = self.build(member)
        self.assertEqual(('start', 'end'), self.seam(old).valid_for)
        self.assertEqual(self.seam(old).valid_for, self.seam(current).valid_for)
        self.assertEqual(member.line_candidates, current.line_candidates)
        self.assertIs(member.body_geometry_evidence, current.body_geometry_evidence)
        self.assertEqual({p.world_point for p in old.candidate_points}, {p.world_point for p in current.candidate_points})
        ordinary = next(p for p in current.candidate_points if p.world_point == (200., 50.))
        self.assertEqual(('start', 'end'), ordinary.valid_for)  # Raw side + existing line end, unchanged.
        origin = next(p for p in current.candidate_points if p.world_point == (0., 150.))
        self.assertEqual(('start',), origin.valid_for)

    def test_overlap_at_one_ulp_and_raw_reversal_preserve_uses(self):
        sources = self.sources(next_start=math.nextafter(50., -math.inf))
        for rows in (sources, tuple(replace(s, points=tuple(reversed(s.points))) for s in reversed(sources))):
            with self.subTest(reversed=rows != sources):
                self.assertEqual(('start', 'end'), self.seam(self.build(sources=rows)).valid_for)

    def test_positive_gap_cannot_use_claimed_merged_boundary_as_proof(self):
        for next_start in (math.nextafter(50., math.inf), 50.1):
            with self.subTest(next_start=next_start):
                self.assertEqual(('start',), self.seam(self.build(sources=self.sources(next_start=next_start))).valid_for)

    def test_offset_source_does_not_gain_collinearity_from_point_store_tolerance(self):
        sources = list(self.sources())
        sources[1] = replace(sources[1], points=((100.1, 50.), (100.1, 62.)))
        self.assertEqual(('start',), self.seam(self.build(sources=tuple(sources))).valid_for)

    def test_foreign_handle_or_role_cannot_supply_endpoint_uses(self):
        for role, handle in (('corner_brace', 'FOREIGN'), ('brace', 'T1')):
            with self.subTest(role=role, handle=handle):
                self.assertEqual(('start',), self.seam(self.build(sources=self.sources(role=role, handle=handle))).valid_for)

    def test_full_carrier_or_duplicate_only_does_not_make_every_raw_vertex_dual(self):
        carrier, = self.sources()[:1]
        carrier = replace(carrier, points=((100., 0.), (100., 62.)))
        branch = self.sources()[-1]
        rows = (carrier, replace(carrier, points=tuple(reversed(carrier.points))), branch)
        self.assertEqual(('start',), self.seam(self.build(sources=rows)).valid_for)

    def test_selected_rail_and_manual_member_keep_existing_rules(self):
        for member in (self.member(source='recognized_corner_brace_rail'), self.member(selection_source='manual')):
            with self.subTest(selection=member.selection_source):
                self.assertEqual(('start',), self.seam(self.build(member)).valid_for)

    def test_controller_can_still_pick_either_endpoint_at_proven_seam(self):
        member = self.build()
        store = CandidatePointStore(1.)
        store.rebuild((member,))
        point = self.seam(member)
        state = SelectionState(selected_component_id=member.id)
        controller = SelectionController(state, store, lambda _id: member, lambda _dirty: None)
        controller.begin_pick_start()
        self.assertTrue(controller.select_candidate_point(point.id, 'candidate_tree'))
        self.assertEqual(point.id, state.pending_start_point_id)
        controller.begin_pick_end()
        self.assertTrue(controller.select_candidate_point(point.id, 'candidate_tree'))
        self.assertEqual(point.id, state.pending_end_point_id)


if __name__ == '__main__':
    unittest.main()
