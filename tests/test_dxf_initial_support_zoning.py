from __future__ import annotations

import itertools
import math
import unittest
from dataclasses import replace

from bracing_optimizer.domain.project_domain import LineSegment, Point
from bracing_optimizer.domain.support_adjacency import build_axis_fact
from dxf_import.initial_support_zoning import (
    FormalWalerPair, InitialSupportUnit, initial_support_groups,
)


def unit(identifier, x, *, angle=0., y=0., length=1000., pair=None, reverse=False):
    radians = math.radians(angle)
    axis = LineSegment(Point(x, y), Point(x + length * math.sin(radians), y + length * math.cos(radians)))
    if reverse:
        axis = LineSegment(axis.end, axis.start)
    return InitialSupportUnit((identifier,), (build_axis_fact(identifier, axis),), pair)


def membership(units):
    return {frozenset(group) for group in initial_support_groups(tuple(units))}


class InitialSupportZoningTests(unittest.TestCase):
    def test_formal_same_pair_and_reverse_pair(self):
        first = FormalWalerPair(('waler:A', 'waler:B'))
        second = FormalWalerPair(('waler:B', 'waler:A'))
        self.assertEqual(first, second)
        self.assertEqual(membership([unit('S1', 0, pair=first), unit('S2', 100, pair=second)]),
                         {frozenset(('S1', 'S2'))})

    def test_different_formal_subjects_never_assume_chain_equivalence(self):
        self.assertEqual(membership([unit('S1', 0, pair=FormalWalerPair(('A', 'B'))),
                                     unit('S2', 100, pair=FormalWalerPair(('C', 'D')))]),
                         {frozenset(('S1',)), frozenset(('S2',))})

    def test_missing_topology_unique_order_ignores_distance_length_and_overlap(self):
        units = [unit('S1', 0), unit('S2', 50, y=100000., length=10.),
                 unit('S3', 1e9, length=10000.), unit('S4', 2e9, y=-100000.)]
        self.assertEqual(membership(units), {frozenset(('S1', 'S2', 'S3', 'S4'))})

    def test_angle_boundary_uses_existing_five_degrees(self):
        for angle, expected in ((5., 1), (5.001, 2)):
            with self.subTest(angle=angle):
                self.assertEqual(len(membership([unit('A', 0), unit('B', 1000, angle=angle)])), expected)

    def test_projection_tie_is_not_ordered_even_if_far_apart_longitudinally(self):
        for gap, expected in ((1., 2), (1.001, 1)):
            with self.subTest(gap=gap):
                self.assertEqual(len(membership([unit('A', 0), unit('B', gap, y=1e8)])), expected)

    def test_direction_chain_does_not_first_fit_or_chain_merge(self):
        units = [unit('A', 0), unit('B', 1000, angle=4.), unit('C', 2000, angle=8.)]
        for permutation in itertools.permutations(units):
            self.assertEqual(membership(permutation), {frozenset((name,)) for name in ('A', 'B', 'C')})

    def test_competing_assignment_has_no_nearest_or_majority_winner(self):
        units = [unit('A', 0, pair=FormalWalerPair(('W1', 'W2'))),
                 unit('B', 100000., pair=FormalWalerPair(('W3', 'W4'))), unit('X', 100.)]
        for permutation in itertools.permutations(units):
            self.assertEqual(membership(permutation), {frozenset((name,)) for name in ('A', 'B', 'X')})

    def test_unique_unknown_assignment_can_join_formal_candidate(self):
        units = [unit('A', 0, pair=FormalWalerPair(('W1', 'W2'))), unit('X', 100.)]
        self.assertEqual(membership(units), {frozenset(('A', 'X'))})

    def test_reversal_and_renumbering_do_not_change_membership(self):
        units = [unit(str(i), i * 100, reverse=i % 2 == 0) for i in range(4)]
        for permutation in itertools.permutations(units):
            self.assertEqual(membership(permutation), {frozenset(str(i) for i in range(4))})
        renamed = [replace(u, member_ids=(str(100-i),)) for i, u in enumerate(units)]
        self.assertEqual(len(membership(renamed)), 1)

    def test_accepted_shared_unit_is_indivisible_even_when_grouping_fails(self):
        first, second = unit('A', 0), unit('B', 1000)
        shared = InitialSupportUnit(('A', 'B'), (*first.axes, *second.axes))
        # Its lane midpoint mean ties C, but the accepted pair remains intact.
        self.assertEqual(membership([shared, unit('C', 500)]),
                         {frozenset(('A', 'B')), frozenset(('C',))})

    def test_single_unit_gets_normal_membership(self):
        self.assertEqual(initial_support_groups((unit('A', 0),)), (('A',),))

    def test_tie_is_ambiguity_not_negative_membership_evidence_for_another_pair(self):
        units = [unit('A', 0, pair=FormalWalerPair(('W1', 'W2'))),
                 unit('B', 100., pair=FormalWalerPair(('W3', 'W4'))), unit('X', .5)]
        self.assertEqual(membership(units), {frozenset((name,)) for name in ('A', 'B', 'X')})
