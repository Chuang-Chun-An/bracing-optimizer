"""Actual direct-input operation adapter; no made-up Workflow authority."""
from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_activation import _CornerBraceCanonicalFailure
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import ExcludedSource, GeometryTolerances
from dxf_import.source_protection import SourceProtection
from tests import test_corner_brace_replay_trace as fixtures
import dxf_import.corner_brace_recognition as core


T = GeometryTolerances()


class StandaloneInputTests(unittest.TestCase):
    def group(self, importer, root, roles, routes):
        group, = importer._geometry_groups('corner_brace', 'S-BEAM', (root,), [], [], _scope_usages=roles)
        group.scope_evidence = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
            tuple(p.scope_evidence for p in group.primitives), routes.contexts)
        return group

    def test_default_direct_context_is_its_own_operation_not_a_workflow_snapshot(self):
        workflow, root, roles = fixtures.importer_fixture()
        importer = workflow.importer
        with patch.object(workflow, '_corner_brace_scope_context', side_effect=AssertionError('not caller')), \
             importer._corner_brace_standalone_operation(roles) as routes:
            scope, = routes.contexts
            self.assertEqual('auto-only', scope.authority)
            self.assertTrue(scope.complete)
            self.assertEqual('Importer standalone document/caller inputs:' + importer.source_fingerprint,
                             dict(scope.proofs)['context'])
            group = self.group(importer, root, roles, routes)
            routes._stage_source_candidates(group, T)
            self.assertEqual(1, len(routes.canonical))
            self.assertEqual(1, len(routes.canonical[0].deferred.geometry.bodies))
            owner = routes.owner
        self.assertFalse(owner.active)
        self.assertFalse(routes.active)
        self.assertEqual({}, routes._roots)
        self.assertIsNone(workflow.world_result)

    def test_supplied_record_status_and_source_protection_remain_actual_facts(self):
        workflow, root, roles = fixtures.importer_fixture()
        identity = 'corner_brace:' + root.dxf.handle
        record = ElevationRecord(identity, 'corner_brace', identity, 'primary_support',
                                 1375, 'requires_review', 'original')
        context = ElevationContext(records=(record,))
        protection = SourceProtection(frozenset((root.dxf.handle,)), source_identities=frozenset((identity,)))
        with workflow.importer._corner_brace_standalone_operation(roles,
                elevation_context=context, source_protection=protection) as routes:
            scope, = routes.contexts
            self.assertEqual(('protected', 'requires_review', identity),
                             (scope.authority, scope.elevation_status, scope.elevation_owner))
            group = self.group(workflow.importer, root, roles, routes)
            self.assertTrue(group.scope_evidence.geometry_proved)
            self.assertFalse(group.scope_evidence.proved)
            with patch('dxf_import.recognition._corner_brace_candidates_from_group',
                       side_effect=AssertionError('old recognizer forbidden')):
                routes._stage_source_candidates(group, T)
            self.assertEqual(1, len(routes.canonical[0].deferred.geometry.bodies))
        self.assertEqual((record,), context.records)
        self.assertEqual('requires_review', record.status)

    def test_unknown_supplied_protection_and_missing_elevation_do_not_become_safe(self):
        workflow, root, roles = fixtures.importer_fixture()
        with workflow.importer._corner_brace_standalone_operation(roles,
                elevation_context=ElevationContext(), source_protection=SourceProtection(unresolved=True)) as routes:
            scope, = routes.contexts
            self.assertEqual('unknown', scope.authority)
            self.assertFalse(scope.complete)
            self.assertIsNone(scope.elevation_owner)
            group = self.group(workflow.importer, root, roles, routes)
            routes._stage_source_candidates(group, T)
            route, = routes.canonical
            self.assertTrue(route.bundle.proof.geometry_proved)
            self.assertIn('authority_unknown', route.bundle.proof.adoption_reasons)
            self.assertIn('elevation_owner_unproved', route.bundle.proof.elevation_reasons)
            self.assertEqual('unknown', route.context.authority)
        self.assertIsNone(workflow.world_result)

    def test_actual_importer_staged_source_entry_has_no_old_recognizer_calls(self):
        workflow, _, roles = fixtures.importer_fixture()
        importer = workflow.importer
        with importer._corner_brace_standalone_operation(roles) as routes, \
             patch.object(routes, 'candidates', routes._stage_source_candidates), \
             patch('dxf_import.recognition._corner_brace_candidates_from_group',
                   side_effect=AssertionError('old recognizer forbidden')) as legacy:
            result = importer.convert(layer_roles=roles, _corner_brace_scope_context=routes.contexts,
                                       _corner_brace_trace_sink=routes.owner, _corner_brace_routes=routes)
            self.assertEqual(0, legacy.call_count)
            self.assertEqual(1, len(routes.canonical))
            self.assertTrue(result.corner_brace_body_evidence)
        self.assertIsNone(workflow.world_result)

    def test_exclusion_is_projected_before_any_possible_staged_adoption(self):
        workflow, root, roles = fixtures.importer_fixture()
        excluded = (ExcludedSource('corner_brace', (root.dxf.handle,)),)
        with workflow.importer._corner_brace_standalone_operation(roles, excluded_sources=excluded) as routes, \
             patch.object(routes, 'candidates', routes._stage_source_candidates):
            scope, = routes.contexts
            self.assertEqual(('protected', 'excluded'), (scope.authority, scope.activity))
            result = workflow.importer.convert(layer_roles=roles, excluded_sources=excluded,
                _corner_brace_scope_context=routes.contexts, _corner_brace_trace_sink=routes.owner,
                _corner_brace_routes=routes)
            self.assertFalse(result.corner_braces)
            self.assertFalse(result.corner_brace_connections)
            self.assertFalse(routes.canonical)

    def test_staged_failure_expires_the_actual_direct_owner_without_mutating_workflow(self):
        workflow, root, roles = fixtures.importer_fixture()
        before = deepcopy(workflow.serialize_review_state())
        with self.assertRaisesRegex(_CornerBraceCanonicalFailure, 'injected source failure'):
            with workflow.importer._corner_brace_standalone_operation(roles) as routes:
                owner = routes.owner
                group = self.group(workflow.importer, root, roles, routes)
                with patch.object(core, '_build_canonical_geometry', side_effect=RuntimeError('injected source failure')):
                    routes._stage_source_candidates(group, T)
        self.assertFalse(owner.active)
        self.assertEqual({}, routes._roots)
        self.assertEqual(before, workflow.serialize_review_state())

    def test_direct_and_workflow_source_geometry_have_identical_engineering_body_inputs(self):
        workflow, root, roles = fixtures.importer_fixture()
        context = ElevationContext(fresh=True)
        workflow_scopes = workflow._corner_brace_scope_context(roles, context, (), ())
        with workflow.importer._corner_brace_standalone_operation(roles, elevation_context=context) as routes:
            group = self.group(workflow.importer, root, roles, routes)
            from dxf_import.recognition import _corner_brace_geometry_support_from_group
            direct, direct_reasons = _corner_brace_geometry_support_from_group(group, routes.contexts)
            review, review_reasons = _corner_brace_geometry_support_from_group(group, workflow_scopes)
            self.assertEqual((), direct_reasons)
            self.assertEqual((), review_reasons)
            self.assertEqual(direct.raw, review.raw)
            self.assertEqual(direct.supports, review.supports)
            self.assertEqual(core._build_canonical_geometry(direct.root_key, direct.source_handles, direct.supports, T),
                             core._build_canonical_geometry(review.root_key, review.source_handles, review.supports, T))
