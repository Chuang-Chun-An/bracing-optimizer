"""The source guard consumes current units, not template eligibility or labels."""
from dataclasses import replace
import unittest

from dxf_import.importer import DXFImporter
import dxf_import.recognition as recognition
from unittest.mock import patch
from tests.test_corner_brace_body_selection_activation import _activated
from tests.test_corner_brace_body_ranking import Y1A_FINITE_SUPPORTS, Y1A_MEMBERS


class CanonicalSourceModelTests(unittest.TestCase):
    def activation(self):
        return _activated(Y1A_FINITE_SUPPORTS,
            waler_lines=(Y1A_MEMBERS[0],), strut_lines=(Y1A_MEMBERS[1],))

    def test_two_current_units_without_any_template_are_valid_source_models(self):
        with self.activation() as (operation, roles, _messages, group):
            route = operation._roots[group.key]
            self.assertIsNone(route.block_source)
            self.assertTrue(route.unit_plan.proved)
            self.assertEqual(2, len(route.unit_plan.units))
            self.assertTrue(route.body_ranking.ready)
            self.assertFalse(route.ownership_blocked)
            candidates = roles['corner_brace']
            self.assertEqual(2, len(candidates))
            operation.project_candidates(roles, [])
            self.assertTrue(operation.independent_source_models(candidates, next(iter(group.handles))))
            messages = []
            DXFImporter._validate_one_model_per_source(roles, messages, _corner_brace_routes=operation)
            self.assertFalse(messages)
            DXFImporter._validate_one_model_per_source(roles, messages)
            self.assertTrue(any(m.code == 'MULTIPLE_MODELS_FROM_ONE_SOURCE' for m in messages))

    def test_duplicate_unit_forged_body_and_foreign_source_still_fail(self):
        with self.activation() as (operation, roles, _messages, group):
            operation.project_candidates(roles, [])
            first, second = roles['corner_brace']
            handle = next(iter(group.handles))
            self.assertFalse(operation.independent_source_models([first, first], handle))
            forged = replace(first, corner_brace_body_evidence=replace(
                first.corner_brace_body_evidence, midline=((0., 0.), (1000., 0.))))
            self.assertFalse(operation.independent_source_models([forged, second], handle))
            self.assertFalse(operation.independent_source_models([first, second], 'FOREIGN'))
            self.assertFalse(operation.independent_source_models([
                replace(first, corner_brace_body_resolution='multiple'), second], handle))

    def test_two_missing_bundles_do_not_form_a_valid_source_proof(self):
        with self.activation() as (operation, roles, _messages, group):
            operation.project_candidates(roles, [])
            route = operation._roots[group.key]
            candidates = roles['corner_brace']
            handle = next(iter(group.handles))
            missing = replace(route, bundle=None,
                deferred=replace(route.deferred, input_bundle=None))
            operation.record(missing)
            self.assertFalse(operation.independent_source_models(candidates, handle))
            self.assertIs(missing, operation._roots[group.key])
            self.assertIsNone(operation._roots[group.key].bundle)
            operation.record(route)
            self.assertTrue(operation.independent_source_models(candidates, handle))

    def test_actual_protected_deferred_route_uses_core_without_adoption_authority(self):
        with patch.object(recognition, '_corner_brace_candidates_from_group',
                          side_effect=AssertionError('retired recognizer forbidden')) as retired, \
             _activated(Y1A_FINITE_SUPPORTS,
                waler_lines=(Y1A_MEMBERS[0],), strut_lines=(Y1A_MEMBERS[1],),
                context_changes={'authority': 'protected', 'target_owners': ('saved-body-owner',)}) as (
                    operation, roles, _messages, group):
            route = operation._roots[group.key]
            self.assertEqual('canonical', route.route)
            self.assertEqual('protected', route.context.authority)
            self.assertEqual(('saved-body-owner',), route.context.target_owners)
            self.assertEqual(1, route.canonical_calls)
            self.assertIsNotNone(route.computation)
            self.assertIsNotNone(route.bundle)
            self.assertIs(route.bundle, route.deferred.input_bundle)
            self.assertTrue(route.unit_plan.proved)
            self.assertTrue(route.body_ranking.ready)
            self.assertGreaterEqual(len(roles['corner_brace']), 2)
            self.assertFalse(operation.independent_source_models(
                roles['corner_brace'], next(iter(group.handles))))
            self.assertIs(route, operation._roots[group.key])
            retired.assert_not_called()

    def test_current_scope_owner_units_and_ownership_cannot_be_bypassed(self):
        with self.activation() as (operation, roles, _messages, group):
            operation.project_candidates(roles, [])
            route = operation._roots[group.key]
            candidates = roles['corner_brace']
            handle = next(iter(group.handles))
            for changed in (
                replace(route, operation=object()),
                replace(route, context=replace(route.context, authority='protected')),
                replace(route, ownership_blocked=True),
                replace(route, unit_plan=replace(route.unit_plan, reasons=('unproved',))),
                replace(route, body_ranking=replace(route.body_ranking, reasons=('ambiguous',))),
                replace(route, body_ranking=replace(route.body_ranking, unit_outcomes=())),
            ):
                with self.subTest(change=changed.reasons):
                    operation.record(changed)
                    self.assertFalse(operation.independent_source_models(candidates, handle))
            operation.record(route)
            self.assertTrue(operation.independent_source_models(candidates, handle))
            fingerprint = operation.owner.source_fingerprint
            operation.owner._source_fingerprint = 'E' * 64
            self.assertFalse(operation.independent_source_models(candidates, handle))
            operation.owner._source_fingerprint = fingerprint
            self.assertTrue(operation.independent_source_models(candidates, handle))
            operation._support_evidence[route.root].close()
            self.assertFalse(operation.independent_source_models(candidates, handle))
        self.assertFalse(operation.independent_source_models(candidates, handle))


if __name__ == '__main__':
    unittest.main()
