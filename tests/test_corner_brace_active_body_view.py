"""A chosen host view preserves the complete admitted root evidence.

These adapter tests confer no scope or formal authority. Unit proof and ranking
are separate; actual finite Ownership still evaluates the full source graph.
"""
from dataclasses import replace
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_end_plate_geometry import polygon_edges
from dxf_import.corner_brace_end_plate_ownership import classify_corner_brace_end_plates
from dxf_import.corner_brace_recognition import (
    _CornerBraceFiniteMember,
    _admit_corner_brace_body,
    _canonical_body_measurement_projection,
    _canonical_finite_ownership,
    select_corner_brace_body_outcome,
)
from dxf_import.recognition import _corner_brace_candidates_from_evidence
from tests.test_corner_brace_body_group_selection import _fixture, _rectangle, TOLERANCES
from tests.test_corner_brace_visible_support_geometry import scoped_group
from tests.test_dxf_corner_brace_end_plate_ownership import plate_fixture


def _alternative_fixture():
    lines, members = _rectangle()
    # Two legal 24 mm windows around one main rail; the 48 mm superset is
    # invalid. Both admitted alternatives and their short sources stay present.
    lines = (*lines, ((100.0, 324.0), (400.0, 324.0)),
             ((1100.0, 276.0), (1400.0, 276.0)))
    geometry, bundle, _context, admissions = _fixture(lines, (members,))
    admitted = {item.body_signature for item in admissions if item.admitted}
    geometry = replace(geometry, bodies=tuple(body for body in geometry.bodies
                                             if body.signature in admitted))
    if len(geometry.bodies) != 2:
        raise AssertionError('Expected two actual admitted finite-window alternatives')
    group, _ = scoped_group(lines)
    return group, geometry, bundle


def _compute(geometry, bundle, active=None):
    return _canonical_finite_ownership(geometry, bundle.supports, TOLERANCES,
                                       bundle=bundle, active_signatures=active)


def _shared_plate_fixture():
    # Two angled braces meet one Strut through the same finite terminal plate.
    # Their body rails are distinct; there is no overlapping parallel premise.
    left = (((-1800.0, -1800.0), (-300.0, -300.0)),
            ((-2000.0, -1600.0), (-500.0, -100.0)))
    right = (((1800.0, -1800.0), (300.0, -300.0)),
             ((2000.0, -1600.0), (500.0, -100.0)))
    plate = polygon_edges(((-1000.0, -700.0), (1000.0, -700.0),
                           (1000.0, 100.0), (-1000.0, 100.0)))
    lines = (*left, *right, *plate)
    dummy_members = (((-3000.0, -2000.0), (-1500.0, -2000.0)),
                     ((-1000.0, 0.0), (1000.0, 0.0)))
    geometry, bundle, _context, _admissions = _fixture(lines, (dummy_members,))
    wanted = {frozenset(tuple(sorted(line)) for line in sides) for sides in (left, right)}
    chosen = tuple(body for body in geometry.bodies
                   if frozenset(fragment.line for fragment in body.fragments) in wanted)
    if len(chosen) != 2:
        raise AssertionError('Expected the two distinct angled body supports')
    walers = (
        _CornerBraceFiniteMember(('W_LEFT',), ((-3000.0, -2000.0), (-1500.0, -2000.0))),
        _CornerBraceFiniteMember(('W_RIGHT',), ((1500.0, -2000.0), (3000.0, -2000.0))),
    )
    struts = (_CornerBraceFiniteMember(('S_TOP',), ((-1000.0, 0.0), (1000.0, 0.0))),)
    admissions = tuple(_admit_corner_brace_body(
        _canonical_body_measurement_projection(body, TOLERANCES), walers, struts, TOLERANCES,
    ) for body in chosen)
    return replace(geometry, bodies=chosen), bundle, admissions


class CanonicalActiveBodyViewTests(unittest.TestCase):
    def test_active_view_preserves_all_adapted_body_and_source_ledgers(self):
        _group, geometry, bundle = _alternative_fixture()
        original = (geometry, bundle)
        full = _compute(geometry, bundle)
        winner = geometry.bodies[0].signature
        active = _compute(geometry, bundle, (winner,))
        self.assertIs(geometry, active.geometry)
        self.assertEqual(full.pieces, active.pieces)
        self.assertEqual(full.sources, active.sources)
        self.assertEqual(full.bodies, active.bodies)
        self.assertEqual(full.terminal_cuts, active.terminal_cuts)
        self.assertEqual(2, len(active.bodies))
        self.assertEqual((winner,), tuple(body.signature for body in active.assessment.retained_bodies))
        self.assertEqual((winner,), tuple(body.signature for body in active.selected_bodies))
        self.assertEqual(original, (geometry, bundle))

    def test_ownership_is_called_once_with_all_sources_and_only_active_hosts(self):
        _group, geometry, bundle = _alternative_fixture()
        full = _compute(geometry, bundle)
        winner = geometry.bodies[0].signature
        with patch('dxf_import.corner_brace_end_plate_ownership.classify_corner_brace_end_plates',
                   wraps=classify_corner_brace_end_plates) as classify:
            active = _compute(geometry, bundle, (winner,))
        classify.assert_called_once()
        root, handles, sources, hosts = classify.call_args.args
        self.assertEqual(geometry.root_key, root)
        self.assertEqual(geometry.source_handles, handles)
        self.assertEqual(full.sources, sources)
        self.assertEqual((winner,), tuple(body.signature for body in hosts))
        self.assertEqual(sources, active.assessment.sources)
        self.assertEqual(full.assessment.contour_count, active.assessment.contour_count)

    def test_loser_sources_and_winner_terminal_cuts_remain_available(self):
        _group, geometry, bundle = _alternative_fixture()
        full = _compute(geometry, bundle)
        winner, loser = full.bodies
        active = _compute(geometry, bundle, (winner.signature,))
        winner_ids = {fragment.id for fragment in winner.fragments}
        loser_only_ids = {fragment.id for fragment in loser.fragments} - winner_ids
        self.assertTrue(loser_only_ids)
        self.assertTrue(loser_only_ids <= {source.id for source in active.sources})
        self.assertTrue(loser_only_ids <= {source.id for source in active.assessment.sources})
        self.assertEqual(dict(full.terminal_cuts)[winner.signature],
                         dict(active.terminal_cuts)[winner.signature])
        self.assertTrue(dict(active.terminal_cuts)[winner.signature])
        self.assertEqual(tuple(outline for outline in full.assessment.outlines
                               if outline.host_signature == winner.signature),
                         active.assessment.outlines)

    def test_singleton_terminal_ambiguity_keeps_its_actual_unproved_status(self):
        sources, _bodies, _host = plate_fixture()
        lines = (*tuple(source.line for source in sources), ((-200.0, -25.0), (-200.0, 325.0)))
        members = (((0.0, -1000.0), (0.0, 2000.0)), ((1000.0, -1000.0), (1000.0, 2000.0)))
        geometry, bundle, _context, admissions = _fixture(lines, (members,))
        admitted = {item.body_signature for item in admissions if item.admitted}
        self.assertEqual(1, len(admitted))
        geometry = replace(geometry, bodies=tuple(body for body in geometry.bodies
                                                 if body.signature in admitted))
        active = _compute(geometry, bundle, tuple(admitted))
        self.assertEqual(1, len(active.assessment.retained_bodies))
        self.assertTrue(any(component.status == 'unproved'
                            and component.reasons == ('ambiguous_terminal_contours',)
                            and len(component.body_signatures) == 1
                            for component in active.assessment.components))
        self.assertFalse(active.assessment.suppressed_body_signatures)
        self.assertGreater(len(active.assessment.outlines), 1)

    def test_unknown_and_duplicate_active_body_ids_are_rejected(self):
        _group, geometry, bundle = _alternative_fixture()
        winner = geometry.bodies[0].signature
        for active in (('unknown-body',), (winner, winner), (winner, 'unknown-body')):
            with self.subTest(active=active), self.assertRaisesRegex(AssertionError, 'admitted root ledger'):
                _compute(geometry, bundle, active)

    def test_explicit_empty_view_does_not_erase_original_geometry(self):
        group, geometry, bundle = _alternative_fixture()
        full = _compute(geometry, bundle)
        empty = _compute(geometry, bundle, ())
        self.assertEqual(full.bodies, empty.bodies)
        self.assertEqual(full.sources, empty.sources)
        self.assertEqual(full.terminal_cuts, empty.terminal_cuts)
        self.assertEqual((), empty.assessment.retained_bodies)
        candidates, messages = _corner_brace_candidates_from_evidence(
            group, empty.sources, empty.assessment, selected_view=True,
        )
        self.assertEqual([], candidates)
        self.assertEqual(['CORNER_BRACE_BODY_UNRESOLVED'], [message.code for message in messages])

    def test_default_adapter_still_uses_existing_outcome(self):
        _group, geometry, bundle = _alternative_fixture()
        default = _canonical_finite_ownership(geometry, bundle.supports, TOLERANCES, bundle=bundle)
        explicit = _compute(geometry, bundle, None)
        self.assertEqual(default, explicit)
        selected, ambiguous = select_corner_brace_body_outcome(default.assessment.retained_bodies)
        self.assertEqual(selected, default.selected_bodies)
        self.assertEqual(ambiguous, default.ambiguous)

    def test_selected_candidate_view_does_not_run_another_body_count_vote(self):
        group, geometry, bundle = _alternative_fixture()
        winner = geometry.bodies[0].signature
        active = _compute(geometry, bundle, (winner,))
        with patch('dxf_import.recognition.select_corner_brace_body_outcome',
                   wraps=select_corner_brace_body_outcome) as old_selection:
            candidates, messages = _corner_brace_candidates_from_evidence(
                group, active.sources, active.assessment, selected_view=True,
            )
        old_selection.assert_not_called()
        self.assertEqual([], messages)
        self.assertEqual((winner,), tuple(candidate.corner_brace_body_evidence.signature
                                          for candidate in candidates))
        self.assertEqual(active.assessment, candidates[0].corner_brace_end_plate_ownership)
        self.assertEqual(active.bodies[0].midline, candidates[0].recognized_axis)

    def test_active_order_does_not_change_the_full_root_result(self):
        _group, geometry, bundle = _alternative_fixture()
        signatures = tuple(body.signature for body in geometry.bodies)
        self.assertEqual(_compute(geometry, bundle, signatures),
                         _compute(geometry, bundle, tuple(reversed(signatures))))

    def test_independent_winners_are_evaluated_together_in_one_source_graph(self):
        left, left_members = _rectangle((-4000.0, 0.0), degrees=45.0, width=280.0)
        right, right_members = _rectangle((3000.0, 0.0), degrees=-45.0, width=280.0)
        geometry, bundle, _context, admissions = _fixture((*left, *right), (left_members, right_members))
        self.assertTrue(all(item.admitted for item in admissions))
        self.assertEqual(2, len(geometry.bodies))
        with patch('dxf_import.corner_brace_end_plate_ownership.classify_corner_brace_end_plates',
                   wraps=classify_corner_brace_end_plates) as classify:
            active = _compute(geometry, bundle, tuple(body.signature for body in geometry.bodies))
        classify.assert_called_once()
        self.assertEqual(2, len(active.assessment.retained_bodies))
        self.assertEqual(2, active.assessment.contour_count)
        self.assertEqual(active.sources, classify.call_args.args[2])
        self.assertEqual(2, len(classify.call_args.args[3]))

    def test_real_angled_bodies_with_one_shared_plate_keep_ownership_blocker(self):
        geometry, bundle, admissions = _shared_plate_fixture()
        self.assertTrue(all(item.admitted for item in admissions))
        self.assertEqual({('W_LEFT',), ('W_RIGHT',)},
                         {item.relationships[0].waler_source_handles for item in admissions})
        self.assertEqual({('S_TOP',)},
                         {item.relationships[0].strut_source_handles for item in admissions})
        first, second = geometry.bodies
        self.assertTrue({fragment.id for fragment in first.fragments}.isdisjoint(
            fragment.id for fragment in second.fragments))
        active = _compute(geometry, bundle, tuple(body.signature for body in geometry.bodies))
        self.assertEqual({body.signature for body in geometry.bodies},
                         {body.signature for body in active.assessment.retained_bodies})
        self.assertFalse(active.assessment.suppressed_body_signatures)
        self.assertTrue(any(component.status == 'unproved'
                            and component.reasons == ('same_plate_multiple_hosts',)
                            and len(component.body_signatures) == 2
                            for component in active.assessment.components))
        self.assertEqual(2, len(active.assessment.outlines))
        self.assertEqual(2, len(active.selected_bodies))


if __name__ == '__main__':
    unittest.main()
