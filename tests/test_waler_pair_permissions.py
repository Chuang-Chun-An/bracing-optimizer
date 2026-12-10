"""Stop Gate A integration: exact-child grants, revocation and operation isolation."""
from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import patch

import tests.test_double_waler_state as source_fixtures
from dxf_import.models import GeometryTolerances, ExcludedSource, ValidationMessage
from dxf_import.double_waler_contact_refresh import derive_configured_double_waler_contacts
from dxf_import.waler_identity import WalerSubjectKey
from dxf_import.waler_pair_models import (
    WalerPairDefinition, WalerPairSettings, WalerPairDraftChanges, WalerPairState,
    waler_source_reference, parse_waler_pair_settings, serialize_waler_pair_settings,
)
from dxf_import.waler_pair_permission_context import WalerPairOperation, WalerPairReviewContext, evidence_signature
from dxf_import.waler_pair_projection import prepare_waler_pair_settings, assess_waler_pair_addition, _scope
from tests.test_waler_pair_projection import review_context, outcome


class WalerPairPermissionTests(unittest.TestCase):
    def setUp(self):
        fixture = source_fixtures.DoubleWalerParentLifecycleTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.live = fixture.workflow.world_result
        self.children = tuple(sorted(fixture.children(self.live), key=lambda m: m.start[1]))
        self.near, self.far = self.children
        self.pair = WalerPairDefinition(*(waler_source_reference(m, self.live.layer_classification) for m in self.children))
        self.third = next(m for m in self.live.walers if m not in self.children)
        self.tol = fixture.importer.tolerances

    def prepare(self, current, settings, revision=0, **kwargs):
        return prepare_waler_pair_settings(current, settings, review_context(current, 'operation-'+str(revision), revision),
                                           tolerances=self.tol, **kwargs)

    def children_of(self, current):
        return tuple(sorted(self.fixture.children(current), key=lambda m: m.start[1]))

    def live_snapshot(self):
        session = self.fixture.workflow
        # Include all Workflow owners/caches; importer is checked independently.
        values = {key: (value.__dict__ if hasattr(value, '__dict__') and not hasattr(value, '__dataclass_fields__') else value)
                  for key, value in session.__dict__.items() if key not in {'importer', 'file_path'}}
        importer = self.fixture.importer
        return deepcopy((values, session.serialize_review_state(), self.live.to_debug_dict(),
                         importer.source_fingerprint, importer.tolerances, importer.file_path,
                         tuple((entity.dxf.handle, entity.dxftype(), str(entity.dxf.all_existing_dxf_attribs()))
                               for entity in importer._document.modelspace())))

    def test_complete_auto_exclude_manual_remove_third_return_lifecycle(self):
        before = self.live_snapshot()
        auto = self.prepare(self.live, WalerPairSettings(), 0)
        self.assertEqual(outcome(auto, self.pair, 'auto').state, WalerPairState.ACTIVE)
        self.assertTrue(auto.permissions)
        excluded_settings = WalerPairSettings(excluded_auto_pairs=(self.pair,))
        excluded = self.prepare(auto.result, excluded_settings, 1)
        self.assertFalse(excluded.permissions)
        near, far = self.children_of(excluded.result)
        self.assertTrue(near.has_formal_contact_face)
        self.assertFalse(far.has_available_layout_line)
        self.assertEqual(near.split_subject, self.near.split_subject)
        self.assertEqual(far.split_subject, self.far.split_subject)
        self.assertEqual([(m.source_handles, m.material_spec) for m in (near, far)],
                         [(m.source_handles, m.material_spec) for m in self.children])
        # Ordinary exclusion is retained, yet it does not suppress exact manual reconstruction.
        assessment = assess_waler_pair_addition(excluded.result, excluded_settings, self.pair, review_context(excluded.result), tolerances=self.tol)
        self.assertTrue(assessment.can_add, assessment.issues)
        manual_settings = replace(excluded_settings, manual_pairs=(self.pair,))
        manual = self.prepare(excluded.result, manual_settings, 2)
        self.assertTrue(outcome(manual, self.pair).allows_pair_permission)
        self.assertFalse(outcome(manual, self.pair, 'auto').allows_pair_permission)
        self.assertEqual(len(manual.permissions), 1)
        restored_near, restored_far = self.children_of(manual.result)
        self.assertEqual(restored_far.engineering_line_authority, 'paired_face')
        self.assertIn((restored_far.start, restored_far.end), self.far.double_waler.outer_faces)
        self.assertEqual(manual.result.struts, excluded.result.struts)
        self.assertFalse(any(restored_far.id in (m.from_waler, m.to_waler) for m in (*manual.result.struts, *manual.result.braces)))
        removed = self.prepare(manual.result, manual_settings, 3, draft=WalerPairDraftChanges(removed=(self.pair,)))
        self.assertFalse(removed.permissions)
        self.assertFalse(self.children_of(removed.result)[1].has_available_layout_line)
        # Both available own lines (near + independent third) may be configured.
        ac = WalerPairDefinition(waler_source_reference(self.near, self.live.layer_classification),
                                  waler_source_reference(self.third, self.live.layer_classification))
        third_settings = replace(removed.effective_settings, manual_pairs=(ac,))
        third = self.prepare(removed.result, third_settings, 4)
        self.assertFalse(third.permissions)
        self.assertFalse(any(m.engineering_line_authority.startswith('paired_') for m in third.result.walers))
        self.assertEqual(next(m for m in third.result.walers if m.id == self.third.id), self.third)
        # Pairing the child that needs borrowed geometry to a third source is B-blocked.
        bc = WalerPairDefinition(waler_source_reference(self.far, self.live.layer_classification),
                                  waler_source_reference(self.third, self.live.layer_classification))
        self.assertFalse(assess_waler_pair_addition(removed.result, removed.effective_settings, bc,
            review_context(removed.result), tolerances=self.tol).can_add)
        back = self.prepare(third.result, manual_settings, 5)
        self.assertTrue(back.permissions)
        self.assertNotEqual(back.permissions[0].operation, manual.permissions[0].operation)
        self.assertEqual(back.permissions[0].pair, self.pair)
        self.assertEqual(self.live_snapshot(), before)

    def test_proof_contains_every_source_operation_and_intention_key(self):
        settings = WalerPairSettings(manual_pairs=(self.pair,), excluded_auto_pairs=(self.pair,))
        staged = self.prepare(self.live, settings)
        proof, = staged.permissions
        self.assertEqual(proof.assembly_key, self.near.double_waler.assembly_key)
        self.assertEqual(proof.parent_handles, self.near.source_handles)
        self.assertEqual(proof.usage, 'waler')
        self.assertEqual(set(proof.child_subjects), {m.split_subject for m in self.children})
        self.assertEqual(proof.own_subject, self.far.split_subject)
        self.assertEqual(proof.evidence_type, 'paired_face')
        self.assertEqual(proof.origin, 'manual')
        self.assertTrue(proof.terminal_evidence)
        self.assertTrue(proof.side_sign)
        self.assertTrue(proof.zero_pending)
        self.assertEqual(set(proof.source_axes), {m.double_waler.source_axis for m in self.children})
        self.assertEqual(proof.operation.intentions_signature, evidence_signature(settings))
        self.assertEqual(proof.operation.context.fingerprint, self.live.source_fingerprint.upper())
        self.assertEqual(proof.operation.result_signature, evidence_signature(self.live))
        self.assertTrue(proof.operation.policy_signature)

    def test_legacy_suppression_is_preserved_and_material_c_does_not_expand_or_remove_safe_proof(self):
        state = replace(self.live.double_waler_state, suppressed_assemblies=(self.near.double_waler.assembly_key,))
        current = replace(self.live, double_waler_state=state,
                          walers=tuple(replace(m, material_spec='different') if m.id == self.far.id else m for m in self.live.walers))
        excluded = self.prepare(current, WalerPairSettings())
        self.assertFalse(excluded.permissions)
        self.assertEqual(outcome(excluded, self.pair, 'auto').state, WalerPairState.EXCLUDED)
        manual = self.prepare(excluded.result, WalerPairSettings(manual_pairs=(self.pair,)), 1)
        found = outcome(manual, self.pair)
        self.assertTrue(found.can_add)
        self.assertFalse(found.current_valid)
        self.assertTrue(found.allows_pair_permission)
        self.assertIn('WALER_GROUP_MATERIAL', {i.code for i in found.issues})
        self.assertEqual(manual.result.double_waler_state, state)
        self.assertEqual(len(manual.permissions), 1)

    def test_changed_content_exact_auto_pair_never_falls_back_or_recovers_old_authority(self):
        settings = WalerPairSettings(manual_pairs=(self.pair,))
        staged = self.prepare(self.live, settings, requires_review=(self.pair,))
        self.assertEqual(len(staged.projection.resolutions), 1)
        self.assertEqual(outcome(staged, self.pair).state, WalerPairState.REQUIRES_REVIEW)
        self.assertFalse(staged.permissions)
        self.assertFalse(staged.projection.occupancy.entries)
        self.assertFalse(self.children_of(staged.result)[1].has_available_layout_line)

    def test_unknown_corrupt_and_conflict_block_never_falls_back_to_live_auto_pair(self):
        ac = WalerPairDefinition(waler_source_reference(self.near, self.live.layer_classification),
                                  waler_source_reference(self.third, self.live.layer_classification))
        blocks = [{'format_version': 9, 'future': {'nested': [None, 1]}},
                  {'format_version': 1, 'manual_pairs': [self.pair.to_dict(), None], 'excluded_auto_pairs': []},
                  {'format_version': 1, 'manual_pairs': [self.pair.to_dict(), ac.to_dict()], 'excluded_auto_pairs': []}]
        for raw in blocks:
            with self.subTest(raw=raw):
                settings = parse_waler_pair_settings({'double_waler_settings': raw})
                staged = self.prepare(self.live, settings)
                self.assertTrue(staged.projection.quarantine.locked)
                self.assertFalse(staged.permissions)
                self.assertFalse(staged.projection.occupancy.entries)
                self.assertTrue(all(r.state == WalerPairState.QUARANTINED for r in staged.projection.resolutions))
                self.assertFalse(self.children_of(staged.result)[1].has_available_layout_line)
                self.assertEqual(serialize_waler_pair_settings(settings), raw)

    def test_paired_axis_requires_zero_pending_and_is_never_a_contact(self):
        from dxf_import.candidate_points import CandidatePointBuilder, connect_components_to_walers
        current = replace(self.live, struts=(), braces=(), messages=())
        settings = WalerPairSettings(manual_pairs=(self.pair,), excluded_auto_pairs=(self.pair,))
        staged = self.prepare(current, settings)
        self.assertEqual(len(staged.permissions), 2)
        for proof in staged.permissions:
            self.assertEqual(proof.evidence_type, 'paired_axis')
            self.assertFalse(proof.terminal_evidence)
            self.assertTrue(proof.zero_pending)
        children = self.children_of(staged.result)
        self.assertTrue(all(m.has_available_layout_line and not m.has_formal_contact_face for m in children))
        member = replace(self.live.struts[0], from_waler='', to_waler='', start=(5000., -100.), end=(5000., 700.),
                         world_start=(5000., -100.), world_end=(5000., 700.))
        built = CandidatePointBuilder((), children, self.tol).build(member)
        self.assertFalse(any('waler_intersection' in point.point_type for point in built.candidate_points))
        connected, _, _ = connect_components_to_walers((member,), (), children, self.tol)
        self.assertEqual((connected[0].from_waler, connected[0].to_waler), ('', ''))
        pending = replace(current, messages=(ValidationMessage('error', 'ELEVATION_RELATION_REQUIRES_REVIEW',
                           'pending', 'waler', self.near.source_handles),))
        failed = self.prepare(pending, settings, 1)
        self.assertFalse(failed.permissions)
        self.assertFalse(outcome(failed, self.pair).can_add)
        self.assertTrue(all(not m.has_available_layout_line for m in self.children_of(failed.result)))

    def test_stale_fingerprint_revision_token_baseline_and_settings_are_rejected(self):
        settings = WalerPairSettings(manual_pairs=(self.pair,))
        context = review_context(self.live)
        operation = WalerPairOperation.capture(self.live, settings, self.tol, context, review_inputs=(None, None, ()))
        for changed in (replace(context, revision=1), replace(context, operation_token='new'),
                        replace(context, source_baseline='new'), replace(context, fingerprint='B'*64)):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                prepare_waler_pair_settings(self.live, settings, changed, operation=operation, tolerances=self.tol)
        for current in (replace(self.live, source_fingerprint='B'*64), replace(self.live, messages=())):
            # The fixture may have no messages; use a guaranteed changed material in that case.
            if current == self.live:
                current = replace(current, walers=(replace(current.walers[0], material_spec='changed'), *current.walers[1:]))
            with self.assertRaises(ValueError):
                prepare_waler_pair_settings(current, settings, context, operation=operation, tolerances=self.tol)
        with self.assertRaises(ValueError):
            prepare_waler_pair_settings(self.live, replace(settings, excluded_auto_pairs=(self.pair,)), context,
                                       operation=operation, tolerances=self.tol)

    def test_pending_elevation_policy_tolerance_exclusion_restore_and_subject_changes_revoke_or_reject(self):
        from dxf_import.elevation_context import ElevationContext
        settings = WalerPairSettings(manual_pairs=(self.pair,), excluded_auto_pairs=(self.pair,))
        prepared = self.prepare(self.live, settings)
        variants = [replace(self.live, elevation_context=ElevationContext()),
                    replace(self.live, double_waler_geometry_policy=()),
                    replace(self.live, double_waler_geometry_tolerances=None),
                    replace(self.live, excluded_sources=(ExcludedSource('waler', self.near.source_handles),)),
                    replace(self.live, messages=(*self.live.messages, ValidationMessage('error',
                        'ELEVATION_RELATION_REQUIRES_REVIEW', 'pending', 'waler', self.near.source_handles)))]
        from tests.test_dxf_elevation_relations import context as heights
        variants.append(replace(self.live, elevation_context=heights(
            *(('waler', m, 1 if m.id == self.far.id else 0) for m in self.live.walers),
            *(('strut', m, 0) for m in self.live.struts))))
        changed_metadata = replace(self.far.double_waler,
            source_axis=tuple((x + 1., y) for x, y in self.far.double_waler.source_axis))
        variants.append(replace(self.live, walers=tuple(replace(m, double_waler=changed_metadata)
            if m.id == self.far.id else m for m in self.live.walers)))
        for current in variants:
            with self.subTest(change=evidence_signature(current)):
                with self.assertRaises(ValueError):
                    prepared.require_current(current, settings, self.tol, prepared.operation.context)
                staged = self.prepare(current, settings, 1)
                self.assertFalse(staged.permissions)
                self.assertTrue(all(not m.engineering_line_authority.startswith('paired_') for m in staged.result.walers))
        excluded = variants[3]
        self.assertEqual(outcome(self.prepare(excluded, settings), self.pair).state, WalerPairState.UNRESOLVED)
        # Source restoration is a new operation, never reuse of the old scope.
        restored = self.prepare(replace(excluded, excluded_sources=()), settings, 2)
        self.assertTrue(restored.permissions)
        self.assertNotEqual(restored.operation, prepared.operation)
        with self.assertRaises(ValueError):
            prepared.require_current(self.live, settings, replace(self.tol, endpoint_tolerance_mm=1.), prepared.operation.context)

    def test_same_parent_different_subject_cannot_borrow_original_pair_proof(self):
        # This is a source-backed split leaf, not a fabricated auto child.
        third_subject = WalerSubjectKey.fresh(self.near.split_subject.root_source_key)
        impostor = replace(self.far, id='third-subject', split_subject=third_subject, double_waler=None,
                           engineering_line_authority='automatic', contact_face_state='formal')
        current = replace(self.live, walers=tuple(impostor if m.id == self.far.id else m for m in self.live.walers))
        wrong = WalerPairDefinition(waler_source_reference(self.near, current.layer_classification),
                                   waler_source_reference(impostor, current.layer_classification))
        settings = WalerPairSettings(manual_pairs=(wrong,), excluded_auto_pairs=(self.pair,))
        staged = self.prepare(current, settings)
        self.assertFalse(staged.permissions)
        self.assertFalse(any(m.engineering_line_authority.startswith('paired_') for m in staged.result.walers))
        stale = self.prepare(self.live, WalerPairSettings(manual_pairs=(self.pair,)))
        with self.assertRaises(ValueError):
            stale.require_current(current, WalerPairSettings(manual_pairs=(self.pair,)), self.tol, stale.operation.context)
        original = self.prepare(current, WalerPairSettings(manual_pairs=(self.pair,)))
        self.assertEqual(outcome(original, self.pair).state, WalerPairState.UNRESOLVED)

    def test_scope_binds_current_result_and_exact_children_and_reverse_is_equivalent(self):
        settings = WalerPairSettings(manual_pairs=(self.pair,))
        op = WalerPairOperation.capture(self.live, settings, self.tol, review_context(self.live))
        scope = _scope(self.live, frozenset({self.pair}), op, self.tol)
        self.assertTrue(scope.allows(self.children))
        self.assertTrue(scope.allows(tuple(reversed(self.children))))
        self.assertFalse(scope.allows((self.near, self.third)))
        self.assertFalse(scope.allows((*self.children, self.third)))
        with self.assertRaises(ValueError):
            derive_configured_double_waler_contacts(replace(self.live, struts=()), self.tol, scope)
        reversed_pair = WalerPairDefinition(self.pair.second, self.pair.first)
        self.assertEqual(self.prepare(self.live, settings).permissions,
                         self.prepare(self.live, replace(settings, manual_pairs=(reversed_pair,))).permissions)

    def test_unknown_issue_revokes_prepared_grant_conservatively(self):
        from bracing_optimizer.application.waler_group_contract import WalerGroupContract, WalerGroupIssue
        settings = WalerPairSettings(manual_pairs=(self.pair,))
        unknown = WalerGroupContract(issues=(WalerGroupIssue('FUTURE_ISSUE', 'private', (), 'unknown'),))
        with patch('dxf_import.waler_pair_projection.build_waler_group_contract', return_value=unknown):
            staged = self.prepare(self.live, settings)
        self.assertFalse(staged.permissions)
        self.assertFalse(outcome(staged, self.pair).can_add)

    def test_assessment_and_late_failure_leave_every_live_owner_and_cache_unchanged(self):
        before = self.live_snapshot()
        settings = WalerPairSettings(manual_pairs=(self.pair,), excluded_auto_pairs=(self.pair,))
        # Fail after private contact refresh, then after all qualification has completed.
        for target in ('pair_engineering_data', '_permission_proofs'):
            with self.subTest(target=target), patch('dxf_import.waler_pair_projection.' + target, side_effect=RuntimeError('late failure')):
                with self.assertRaisesRegex(RuntimeError, 'late failure'):
                    self.prepare(self.live, settings)
            self.assertEqual(self.live_snapshot(), before)
        with patch('dxf_import.waler_pair_projection.build_waler_group_contract', side_effect=RuntimeError('assessment exception')):
            with self.assertRaisesRegex(RuntimeError, 'assessment exception'):
                assess_waler_pair_addition(self.live, WalerPairSettings(excluded_auto_pairs=(self.pair,)), self.pair,
                    review_context(self.live), tolerances=self.tol)
        self.assertEqual(self.live_snapshot(), before)

    def test_prepared_copy_is_disposable_and_input_changes_during_operation_are_detected(self):
        settings = WalerPairSettings(manual_pairs=(self.pair,))
        before = self.live_snapshot()
        staged = self.prepare(self.live, settings)
        self.assertIsNot(staged.result, self.live)
        self.assertIsNot(staged.result.layer_classification, self.live.layer_classification)
        staged.result.layer_classification['private-only'] = 'beam'
        with self.assertRaises(ValueError):
            staged.require_current(self.live, settings, self.tol, staged.operation.context)
        self.assertEqual(self.live_snapshot(), before)
        # Exercise mutable Review inputs without adding a production test hook.
        review = {'unrelated-review-owner': {'value': 1}}
        import dxf_import.waler_pair_projection as module
        real = module._permission_proofs
        def changed_inputs(*args, **kwargs):
            review['unrelated-review-owner']['value'] = 2
            return real(*args, **kwargs)
        with patch.object(module, '_permission_proofs', side_effect=changed_inputs), self.assertRaises(ValueError):
            self.prepare(self.live, settings, review_state=review)
        self.assertEqual(self.live_snapshot(), before)


if __name__ == '__main__':
    unittest.main()
