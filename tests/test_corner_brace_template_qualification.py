"""Complete-template qualification uses current finite pieces, not a new search."""
from contextlib import contextmanager
from dataclasses import replace
import math
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_recognition as core
import dxf_import.corner_brace_body_ranking as ranking
import dxf_import.corner_brace_end_plate_ownership as ownership
from dxf_import.corner_brace_block_body_templates import _CornerBraceTemplateMiss
from dxf_import.corner_brace_body_selection import _prove_corner_brace_geometry_units
from dxf_import.corner_brace_template_qualification import (
    _bind_template_bodies, _measurement_within_budget, _qualify_template_bodies,
    _validate_bound_template_relationships,
)
from dxf_import.models import GeometryTolerances
from tests.test_corner_brace_block_body_templates import template_sources
from tests.test_corner_brace_body_selection_activation import _body_lines
from tests.test_corner_brace_body_ranking import Y1A_FINITE_SUPPORTS
from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate


TOL = GeometryTolerances()


@contextmanager
def _prepared(**kwargs):
    with template_sources(**kwargs) as values:
        _document, roots, groups, operation, source = values
        routes = tuple(operation._roots[group.key] for group in groups)
        first = routes[0]
        plan = _prove_corner_brace_geometry_units(first.deferred.geometry, first.bundle,
            first.context, TOL, _support_evidence=operation._support_evidence[first.root])

        def projection(route):
            evidence = operation._support_evidence[route.root]
            if not evidence.valid_for(route.bundle, context=route.context, operation=route.operation):
                raise AssertionError('Isolated qualification requires its actual audited root')
            # The live consumer is deliberately not wired yet. Borrow the
            # existing actual audit sidecar without adding a production API.
            return evidence._facts.certificate.projection

        yield roots, routes, source, plan, projection


def _certificate(routes, source, plan, projection):
    first = routes[0]
    return _qualify_template_bodies(source(0), first.deferred.geometry, first.bundle,
        plan, TOL, projection=projection(first))


def _roles(root, *, walers=(-200.,), struts=(1800.,)):
    matrix = root.matrix44()
    result = {}
    for role, locations in (('waler', walers), ('strut', struts)):
        result[role] = []
        for index, station in enumerate(locations):
            line = tuple((float(p.x), float(p.y)) for p in matrix.transform_vertices(
                ((station, -1000., 0.), (station, 1300., 0.))))
            result[role].append(_member_candidate(*line, handle=f'{role}-{index}'))
    return result


class CompleteTemplateQualificationTests(unittest.TestCase):
    def test_complete_first_geometry_does_not_require_admission_or_a_relationship(self):
        with _prepared() as (roots, routes, source, plan, projection):
            self.assertTrue(plan.proved)
            self.assertEqual(1, len(plan.units))
            certificate = _certificate(routes, source, plan, projection)
            self.assertEqual(4, len(certificate.bands))
            self.assertEqual(6, len(certificate.pairs))
            binding = _bind_template_bodies(certificate, source(1), routes[1].bundle,
                TOL, projection=projection(routes[1]))
            self.assertEqual(1, len(binding.bodies))
            self.assertEqual(1, len(binding.selected_measurements))
            self.assertEqual(roots[1].dxf.handle, binding.sources[0].source_handle)
            rows = _validate_bound_template_relationships(binding, {}, TOL)
            self.assertTrue(rows[0].local_stop)
            self.assertEqual((), rows[0].relationships)

    def test_rigid_transforms_and_longest_ties_bind_without_target_enumeration(self):
        for degrees in (0., 37., 90., 180.):
            with self.subTest(degrees=degrees), _prepared(second_rotation=degrees) as values:
                roots, routes, source, plan, projection = values
                certificate = _certificate(routes, source, plan, projection)
                target, current_source = routes[1], source(1)
                audited = projection(target)
                with (patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('full core')),
                     patch.object(core, 'build_corner_brace_rail_tracks', side_effect=AssertionError('windows')),
                     patch.object(ranking, '_rank_corner_brace_body_units', side_effect=AssertionError('ranking')),
                     patch.object(ownership, 'classify_corner_brace_end_plates', side_effect=AssertionError('ownership'))):
                    binding = _bind_template_bodies(certificate, current_source, target.bundle,
                        TOL, projection=audited)
                    rows = _validate_bound_template_relationships(binding, _roles(roots[1]), TOL)
                self.assertFalse(rows[0].local_stop)
                self.assertEqual(1, len(rows[0].relationships))
                self.assertTrue(_measurement_within_budget(binding.bodies[0], binding.selected_measurements[0]))
                self.assertNotEqual(certificate.units[0].prototype_signature, binding.bodies[0].signature)

    def test_actual_two_body_fixture_keeps_complete_collection_and_cross_pairs(self):
        with _prepared(lines=Y1A_FINITE_SUPPORTS, second_rotation=37.) as values:
            _roots, routes, source, plan, projection = values
            self.assertTrue(plan.proved, plan.reasons)
            self.assertEqual(2, len(plan.units))
            certificate = _certificate(routes, source, plan, projection)
            self.assertTrue(any(guard.unit_index is None for guard in certificate.body_guards))
            binding = _bind_template_bodies(certificate, source(1), routes[1].bundle,
                TOL, projection=projection(routes[1]))
            self.assertEqual(2, len(binding.bodies))
            self.assertEqual(2, len(binding.unit_plan.units))
            self.assertEqual(2, len(binding.unit_selected_signatures))

    def test_actual_short_tail_counterexample_is_not_qualified(self):
        with _prepared(lines=_body_lines(plate=False)) as values:
            _roots, routes, source, plan, projection = values
            widths = sorted(body.rail_separation_mm for body in routes[0].deferred.geometry.bodies)
            self.assertGreater(abs(widths[-1] - widths[0]), 0.55556234644)
            with self.assertRaises(_CornerBraceTemplateMiss):
                _certificate(routes, source, plan, projection)

    def test_changed_support_count_preserves_an_actual_positive_gap(self):
        gap = math.nextafter(300., math.inf)
        lines = (((0., 0.), (300., 0.)), ((gap, 0.), (1600., 0.)),
                 ((0., 300.), (1600., 300.)), ((0., 0.), (0., 300.)),
                 ((1600., 0.), (1600., 300.)))
        with _prepared(lines=lines, placements=((100000., 0.), (0., 0.)), second_rotation=0.) as values:
            _roots, routes, source, plan, projection = values
            self.assertEqual(4, len(routes[0].bundle.supports))
            self.assertEqual(5, len(routes[1].bundle.supports))
            certificate = _certificate(routes, source, plan, projection)
            binding = _bind_template_bodies(certificate, source(1), routes[1].bundle,
                TOL, projection=projection(routes[1]))
            lower = [track for track in binding.bodies[0].rail_tracks
                     if all(point[1] == 0. for f in track.fragments for point in f.line)]
            self.assertEqual(1, len(lower))
            self.assertEqual((((0., 0.), (300., 0.)), ((gap, 0.), (1600., 0.))),
                tuple(f.line for f in lower[0].fragments))
            self.assertLess(lower[0].fragments[0].interval[1], lower[0].fragments[1].interval[0])

    def test_geometry_limits_are_inclusive_without_binary64_budget_rounddown(self):
        with _prepared() as values:
            _roots, routes, source, plan, projection = values
            certificate = _certificate(routes, source, plan, projection)
            binding = _bind_template_bodies(certificate, source(0), routes[0].bundle,
                TOL, projection=projection(routes[0]))
            body = replace(binding.bodies[0], midline=((0., 0.), (1600., 0.)), rail_separation_mm=300.)
            accepted = replace(body, midline=((0., .5), (1612., .5)), rail_separation_mm=300.5)
            self.assertTrue(_measurement_within_budget(body, accepted))
            self.assertFalse(_measurement_within_budget(body, replace(accepted,
                rail_separation_mm=math.nextafter(300.5, math.inf))))
            self.assertFalse(_measurement_within_budget(body, replace(accepted,
                midline=((0., .5), (math.nextafter(1612., math.inf), .5)))))
            self.assertFalse(_measurement_within_budget(body, replace(accepted,
                midline=((0., math.nextafter(.5, math.inf)), (1612., .5)))))
            self.assertFalse(_measurement_within_budget(body, replace(body, rail_separation_mm=300.5555623464411)))

    def test_foreign_content_and_unknown_leaf_cannot_bind_but_corruption_propagates(self):
        with _prepared() as values, _prepared() as foreign:
            _roots, routes, source, plan, projection = values
            certificate = _certificate(routes, source, plan, projection)
            with self.assertRaises(_CornerBraceTemplateMiss):
                _bind_template_bodies(certificate, foreign[2](1), foreign[1][1].bundle, TOL)
            with self.assertRaises(_CornerBraceTemplateMiss):
                _bind_template_bodies(certificate, source(1), routes[1].bundle,
                    replace(TOL, collinear_tolerance_mm=26.))
            with self.assertRaisesRegex(AssertionError, 'pair ledger'):
                _bind_template_bodies(replace(certificate, pairs=()), source(1), routes[1].bundle, TOL)
            with self.assertRaisesRegex(AssertionError, 'dependencies'):
                _bind_template_bodies(replace(certificate, dependencies=()), source(1), routes[1].bundle, TOL)
            with self.assertRaises(TypeError):
                _bind_template_bodies(object(), source(1), routes[1].bundle, TOL)

    def test_unique_template_relationship_losing_finite_member_is_a_pre_adoption_miss(self):
        with _prepared(second_rotation=0., placements=((0., 0.), (0., 0.))) as values:
            _roots, routes, source, plan, projection = values
            certificate = _certificate(routes, source, plan, projection)
            binding = _bind_template_bodies(certificate, source(1), routes[1].bundle,
                TOL, projection=projection(routes[1]))
            actual = binding.selected_measurements[0]
            shifted = replace(actual, midline=tuple((x, y - .1) for x, y in actual.midline))
            roles = {'waler': [_member_candidate((-200., 200.), (-200., 1000.), handle='W')],
                     'strut': [_member_candidate((1800., -1000.), (1800., 1300.), handle='S')]}
            with self.assertRaisesRegex(_CornerBraceTemplateMiss, 'identity_not_stable'):
                _validate_bound_template_relationships(replace(binding, selected_measurements=(shifted,)), roles, TOL)

    def test_multiple_current_relationships_remain_local_stops_without_full_search(self):
        with _prepared() as values:
            roots, routes, source, plan, projection = values
            certificate = _certificate(routes, source, plan, projection)
            binding = _bind_template_bodies(certificate, source(1), routes[1].bundle,
                TOL, projection=projection(routes[1]))
            rows = _validate_bound_template_relationships(binding,
                _roles(roots[1], struts=(1800., 1900.)), TOL)
            self.assertTrue(rows[0].local_stop)
            self.assertEqual(2, len(rows[0].relationships))

    def test_shallow_intersection_amplification_does_not_spend_a_second_budget(self):
        with _prepared(second_rotation=0., placements=((0., 0.), (0., 0.))) as values:
            _roots, routes, source, plan, projection = values
            certificate = _certificate(routes, source, plan, projection)
            binding = _bind_template_bodies(certificate, source(1), routes[1].bundle,
                TOL, projection=projection(routes[1]))
            actual = binding.selected_measurements[0]
            shifted = replace(actual, midline=tuple((x, y - .1) for x, y in actual.midline))
            self.assertTrue(_measurement_within_budget(binding.bodies[0], shifted))
            roles = {'waler': [_member_candidate((-1000., 140.), (1300., 180.), handle='W')],
                     'strut': [_member_candidate((1800., -1000.), (1800., 1300.), handle='S')]}
            with self.assertRaisesRegex(_CornerBraceTemplateMiss, 'total_geometry_budget'):
                _validate_bound_template_relationships(replace(binding, selected_measurements=(shifted,)), roles, TOL)


if __name__ == '__main__':
    unittest.main()
