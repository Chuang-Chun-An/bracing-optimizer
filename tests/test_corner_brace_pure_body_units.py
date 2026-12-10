"""Complete template geometry units are independent of local admission.

The narrow proof grants no winner, admission, Ownership or live authority.
"""
from dataclasses import replace
import math
import unittest

from dxf_import.corner_brace_body_selection import (
    _permanently_short_body, _prove_corner_brace_geometry_units,
)
from dxf_import.corner_brace_recognition import _build_canonical_geometry
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.models import GeometryTolerances
from tests.test_corner_brace_body_group_selection import (
    TOLERANCES, _fixture, _prove, _rectangle,
)
from tests.test_corner_brace_body_ranking import (
    Y05_FINITE_SUPPORTS, Y05_MEMBERS, Y1A_FINITE_SUPPORTS, Y1A_MEMBERS,
)


def _pure(fixture):
    geometry, bundle, context, _admissions = fixture
    return _prove_corner_brace_geometry_units(geometry, bundle, context, TOLERANCES)


def _diagonal_members(wx, sx, low, high):
    center, half = (low + high) / 2.0, (high - low) / 2.0
    return tuple(((x - half, center - slope * half),
                  (x + half, center + slope * half))
                 for x, slope in ((wx, -1.0), (sx, 1.0)))


def _finite_body(left, right):
    tolerances = replace(TOLERANCES, minimum_component_length_mm=1.0)
    geometry = _build_canonical_geometry(
        "corner_brace:SHORT", ("SHORT",), _supports_for_lines((*left, *right)), tolerances,
    )
    return next(body for body in geometry.bodies
                if body.canonical_direction == (1.0, 0.0)
                and body.rail_separation_mm == 300.0)


class PureGeometryUnitTests(unittest.TestCase):
    def test_single_body_is_proved_without_current_relationship(self):
        lines, _members = _rectangle()
        fixture = _fixture(lines, ())
        geometry, bundle, _context, admissions = fixture
        before = (geometry, bundle, admissions)
        self.assertFalse(any(row.admitted for row in admissions))
        self.assertEqual(("no_admitted_body",), _prove(fixture).reasons)
        plan = _pure(fixture)
        self.assertTrue(plan.proved, plan.reasons)
        self.assertEqual(1, len(plan.units))
        self.assertEqual((geometry.bodies[0].signature,), plan.units[0].body_signatures)
        self.assertEqual(set(range(len(bundle.raw))), set(plan.units[0].raw_indices))
        self.assertEqual(before, (geometry, bundle, admissions))

    def test_disconnected_two_body_collection_is_fixed_for_all_active_subsets(self):
        first, _ = _rectangle()
        second, _ = _rectangle((1800.0, 1000.0))
        a = _diagonal_members(-200.0, 1800.0, -500.0, 500.0)
        b = _diagonal_members(1600.0, 3600.0, 800.0, 1500.0)
        plans = []
        for members in ((a,), (b,), (a, b), ()):
            fixture = _fixture((*first, *second), members)
            plan = _pure(fixture)
            self.assertTrue(plan.proved, plan.reasons)
            self.assertEqual(2, len(plan.units))
            self.assertEqual(set(range(8)), {i for unit in plan.units for i in unit.raw_indices})
            plans.append(plan)
        self.assertTrue(all(plan == plans[0] for plan in plans))

    def test_connected_and_cross_pair_bridged_bodies_never_publish_partial_collection(self):
        for y in (400.0, 1000.0):
            first, _ = _rectangle()
            second, _ = _rectangle((1800.0, y))
            lines = (*first, *second, ((1600.0, 300.0), (1800.0, 300.0)),
                     ((1800.0, 300.0), (1800.0, y)))
            a = _diagonal_members(-200.0, 1800.0, -500.0, 500.0)
            b = _diagonal_members(1600.0, 3600.0, y - 200.0, y + 500.0)
            for members in ((a,), (b,), (a, b), ()):
                with self.subTest(y=y, members=members):
                    fixture = _fixture(lines, members)
                    plan = _pure(fixture)
                    self.assertFalse(plan.proved)
                    self.assertEqual((), plan.units)
                    self.assertEqual(("geometry_body_units_not_proved",), plan.reasons)
                    self.assertGreaterEqual(len(fixture[0].bodies), 2)

    def test_actual_dual_source_uses_full_ledger_for_every_local_configuration(self):
        waler, strut = Y1A_MEMBERS
        cut = strut[0][0]
        a = ((waler[0], (cut, waler[0][1])), strut)
        b = (((cut, waler[0][1]), waler[1]), strut)
        plans = []
        for members in ((a,), (b,), (Y1A_MEMBERS,), ()):
            fixture = _fixture(Y1A_FINITE_SUPPORTS, members)
            plan = _pure(fixture)
            self.assertTrue(plan.proved, plan.reasons)
            self.assertEqual(2, len(plan.units))
            self.assertEqual(4, len(plan.cross_unit_signatures))
            self.assertEqual(6, len(fixture[0].bodies))
            plans.append(plan)
        self.assertTrue(all(plan == plans[0] for plan in plans))

    def test_general_multihypothesis_family_is_not_pure_template_proof(self):
        fixture = _fixture(Y05_FINITE_SUPPORTS, (Y05_MEMBERS,))
        plan = _pure(fixture)
        self.assertEqual(31, len(fixture[0].bodies))
        self.assertEqual(11, sum(row.admitted for row in fixture[3]))
        self.assertFalse(plan.proved)
        self.assertEqual((), plan.units)

    def test_unrelated_source_is_explicitly_unassigned_not_discarded(self):
        lines, _members = _rectangle()
        remainder = ((8000.0, 0.0), (8000.0, 20.0))
        fixture = _fixture((*lines, remainder), ())
        plan = _pure(fixture)
        self.assertTrue(plan.proved, plan.reasons)
        self.assertEqual(1, len(plan.unassigned_source_ids))
        sources = {source.id: source.line for source in fixture[0].sources}
        self.assertEqual(remainder, sources[plan.unassigned_source_ids[0]])

    def test_scope_and_truncated_or_foreign_ledgers_cannot_certify_subset(self):
        lines, _members = _rectangle()
        geometry, bundle, context, _ = _fixture(lines, ())
        for changed in (replace(context, authority="protected"),
                        replace(context, activity="excluded"),
                        replace(context, elevation_status="pending"),
                        replace(context, root_key="corner_brace:OTHER")):
            plan = _prove_corner_brace_geometry_units(geometry, bundle, changed, TOLERANCES)
            self.assertFalse(plan.proved)
        for changed in (replace(geometry, pairs=geometry.pairs[:-1]),
                        replace(geometry, bodies=()),
                        replace(geometry, tracks=geometry.tracks[:-1])):
            with self.subTest(changed=changed):
                with self.assertRaises(AssertionError):
                    _prove_corner_brace_geometry_units(changed, bundle, context, TOLERANCES)

    def test_reversal_permutation_and_nested_transform_preserve_finite_sources(self):
        lines, members = _rectangle()
        for changed, nested in ((lines, False), (tuple(reversed(lines)), False),
                                (tuple(tuple(reversed(line)) for line in lines), False),
                                (lines, True)):
            fixture = _fixture(changed, (), nested=nested)
            plan = _pure(fixture)
            self.assertTrue(plan.proved, plan.reasons)
            self.assertEqual(1, len(plan.units))
            self.assertEqual(set(range(4)), set(plan.units[0].raw_indices))
            self.assertEqual(set(source.id for source in fixture[0].sources),
                             set(plan.units[0].source_ids))


class PermanentlyShortNecessaryProofTests(unittest.TestCase):
    def test_actual_dot_bound_is_conservative_at_75mm_and_large_wcs(self):
        for origin in (0.0, 1e8):
            for length, expected in ((62.0, True), (75.0, False),
                                     (math.nextafter(75.0, math.inf), False)):
                with self.subTest(origin=origin, length=length):
                    body = _finite_body(
                        (((origin, origin), (origin + length, origin)),),
                        (((origin, origin + 300.0), (origin + length, origin + 300.0)),),
                    )
                    self.assertEqual(expected, _permanently_short_body(body, TOLERANCES))

    def test_one_long_side_is_never_refuted_by_short_opposite_side(self):
        body = _finite_body((((0.0, 0.0), (1600.0, 0.0)),),
                            (((0.0, 300.0), (40.0, 300.0)),))
        self.assertFalse(_permanently_short_body(body, TOLERANCES))

    def test_gaps_are_not_counted_as_actual_selected_length(self):
        body = _finite_body((((0.0, 0.0), (31.0, 0.0)),
                             ((1000.0, 0.0), (1031.0, 0.0))),
                            (((0.0, 300.0), (31.0, 300.0)),
                             ((1000.0, 300.0), (1031.0, 300.0))))
        before = body
        self.assertTrue(_permanently_short_body(body, TOLERANCES))
        self.assertEqual(before, body)
        self.assertGreater(math.dist(*body.midline), 1000.0)

    def test_custom_weaker_slenderness_has_no_75mm_necessary_proof(self):
        body = _finite_body((((0.0, 0.0), (62.0, 0.0)),),
                            (((0.0, 300.0), (62.0, 300.0)),))
        self.assertFalse(_permanently_short_body(body, replace(
            TOLERANCES, minimum_corner_brace_expected_slenderness_ratio=2.0)))


if __name__ == "__main__":
    unittest.main()
