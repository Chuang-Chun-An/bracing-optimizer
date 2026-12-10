"""Typed source input is usable without granting formal/manual adoption rights."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_body_selection import _prove_corner_brace_geometry_units
from dxf_import.corner_brace_recognition import _build_canonical_geometry, _canonical_finite_ownership
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.corner_brace_support_audit import _CornerBraceSupportEvidence
from dxf_import.corner_brace_tolerant_support import _tolerant_support_bundle_from_group, _tolerant_bundle_valid
from dxf_import.elevation_context import ElevationContext
from dxf_import.models import DXFImportResult, GeometryTolerances
from dxf_import.recognition import (
    _corner_brace_geometry_support_from_group, _corner_brace_visible_support_from_group,
    _corner_brace_body_provenance_view, _corner_brace_body_provenance_valid,
)
from tests import test_corner_brace_replay_trace as fixtures


T = GeometryTolerances()


class GeometryInputTests(unittest.TestCase):
    def test_actual_unknown_saved_authority_retains_body_but_never_publishes_formal_connection(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        from dxf_import.review_workflow import DXFReviewWorkflow
        from tests.test_corner_brace_body_selection_activation import _workflow, ROLES
        workflow, _ = _workflow()
        with patch.object(_CornerBraceRecognitionOperation, 'candidates',
                          _CornerBraceRecognitionOperation._stage_source_candidates):
            workflow.recognize(ROLES)
            state = workflow.serialize_review_state()
            state['manual_overrides'] = [None]
            saved = deepcopy(state)
            resumed = DXFReviewWorkflow(workflow.importer, workflow.file_path,
                                       initial_state=state, resume_review=True)
            with patch.object(DXFImportResult, 'to_project_rows', side_effect=AssertionError('Project rows')):
                resumed.recognize(ROLES)
        self.assertEqual(saved, state)
        self.assertEqual([None], resumed.initial_state['manual_overrides'])
        self.assertTrue(resumed.world_result.corner_brace_body_evidence)
        self.assertEqual(workflow.world_result.source_geometry, resumed.world_result.source_geometry)
        self.assertEqual((), resumed.world_result.corner_braces)
        self.assertEqual((), resumed.world_result.corner_brace_connections)
        self.assertTrue(any(m.code == 'CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED' and m.severity == 'error'
                            for m in resumed.world_result.messages))
        self.assertGreater(resumed.completion_status().blocking_error_count, 0)
        self.assertFalse(resumed.completion_status().can_import)

    def fixture(self, *, protected=False, near_duplicate=False, context=None):
        workflow, root, roles = fixtures.importer_fixture()
        if near_duplicate:
            workflow.importer.document.blocks['REPLAY_TRACE'].add_line(
                (100., 5e-11), (500., 5e-11), dxfattribs={'layer': '0'})
        if protected:
            workflow.review_confirmations = {'corner_brace:' + root.dxf.handle: 'original'}
        scopes = workflow._corner_brace_scope_context(roles, context or ElevationContext(fresh=True), (), ())
        group, = workflow.importer._geometry_groups('corner_brace', 'S-BEAM', (root,), [], [],
                                                     _scope_usages=roles)
        group.scope_evidence = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
            tuple(p.scope_evidence for p in group.primitives), scopes)
        return workflow, group, scopes

    def test_protected_actual_source_support_and_units_survive_without_adoption(self):
        workflow, group, scopes = self.fixture(protected=True)
        before = (workflow.world_result, workflow.result, workflow.revision,
                  deepcopy(workflow.review_confirmations))
        bundle, reasons = _corner_brace_geometry_support_from_group(group, scopes)
        self.assertEqual((), reasons)
        self.assertTrue(bundle.proof.geometry_proved)
        self.assertFalse(bundle.proof.proved)
        self.assertEqual('protected', scopes[0].authority)
        geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles, bundle.supports, T)
        plan = _prove_corner_brace_geometry_units(geometry, bundle, scopes[0], T)
        self.assertTrue(plan.proved, plan.reasons)
        self.assertEqual(1, len(plan.units))
        self.assertEqual(before, (workflow.world_result, workflow.result, workflow.revision,
                                  workflow.review_confirmations))
        # Formal product dispatch is not cut over until the explicit gates pass.
        self.assertIsNone(_corner_brace_visible_support_from_group(group, scopes)[0])

    def test_missing_elevation_retains_exact_geometry_not_normalization_or_formal_permission(self):
        _, group, scopes = self.fixture(context=ElevationContext())
        bundle, reasons = _corner_brace_geometry_support_from_group(group, scopes)
        self.assertEqual((), reasons)
        self.assertTrue(bundle.proof.geometry_proved)
        self.assertTrue(bundle.proof.elevation_reasons)
        self.assertFalse(bundle.proof.proved)
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner:
            tolerant, reasons = _tolerant_support_bundle_from_group(group, scopes, owner=owner)
            self.assertIsNone(tolerant)
            self.assertIn('elevation_owner_unproved', reasons)

    def test_actual_protected_tolerant_source_rebinds_and_audits_without_erasing_authority(self):
        workflow, group, scopes = self.fixture(protected=True, near_duplicate=True)
        before = deepcopy(workflow.review_confirmations)
        exact, reasons = _corner_brace_geometry_support_from_group(group, scopes)
        self.assertEqual((), reasons)
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner:
            evidence = _CornerBraceSupportEvidence(owner, group.key)
            try:
                bundle, reasons = _tolerant_support_bundle_from_group(
                    group, scopes, owner=owner, _support_evidence=evidence, _canonical_bundle=exact)
                self.assertEqual((), reasons)
                self.assertTrue(_tolerant_bundle_valid(bundle, context=scopes[0],
                                                       _support_evidence=evidence))
                self.assertFalse(bundle.proof.original.proved)
                self.assertIn('protected_authority', bundle.proof.original.adoption_reasons)
                self.assertEqual('protected', bundle.proof.context.authority)
                self.assertEqual(exact.raw, bundle.raw)
                self.assertEqual(3, len(bundle.raw))
                self.assertEqual(2, len(bundle.supports))
                self.assertFalse(evidence.valid_for(bundle, context=replace(scopes[0], authority='unknown')))
            finally:
                evidence.close()
        self.assertFalse(_tolerant_bundle_valid(bundle, _support_evidence=evidence))
        self.assertEqual(before, workflow.review_confirmations)
        self.assertIsNone(workflow.world_result)

    def test_protected_body_provenance_uses_geometry_proof_and_rejects_foreign_context(self):
        _, group, scopes = self.fixture(protected=True)
        bundle, _ = _corner_brace_geometry_support_from_group(group, scopes)
        geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles, bundle.supports, T)
        computation = _canonical_finite_ownership(geometry, bundle.supports, T, bundle=bundle)
        body, = computation.bodies
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner:
            view = _corner_brace_body_provenance_view(bundle, computation, scopes[0], body, (),
                operation=owner.token, source_fingerprint=owner.source_fingerprint)
            self.assertIsNotNone(view)
            self.assertTrue(_corner_brace_body_provenance_valid(view))
            self.assertFalse(view.bundle.proof.proved)
            self.assertFalse(_corner_brace_body_provenance_valid(replace(view,
                context=replace(scopes[0], elevation_owner='FOREIGN'))))
            broken = replace(bundle, raw=(replace(bundle.raw[0], leaf=None), *bundle.raw[1:]))
            self.assertFalse(_corner_brace_body_provenance_valid(replace(view, bundle=broken)))

    def test_missing_foreign_or_nonunique_sources_cannot_use_geometry_only_entry(self):
        _, group, scopes = self.fixture(protected=True)
        for supplied in (None, (scopes[0], scopes[0]),
                         (replace(scopes[0], source_handles=('FOREIGN',)),)):
            bundle, reasons = _corner_brace_geometry_support_from_group(group, supplied)
            self.assertIsNone(bundle)
            self.assertTrue(reasons)
        leaf = group.primitives[0].scope_evidence
        for changed in (None, replace(leaf, root_key='corner_brace:FOREIGN'),
                        replace(leaf, instance_path=()), replace(leaf, proofs=())):
            original = group.primitives[0].scope_evidence
            try:
                group.primitives[0].scope_evidence = changed
                bundle, reasons = _corner_brace_geometry_support_from_group(group, scopes)
                self.assertIsNone(bundle)
                self.assertTrue(reasons)
            finally:
                group.primitives[0].scope_evidence = original

    def test_geometry_and_provenance_have_no_formal_project_or_completion_effect(self):
        workflow, group, scopes = self.fixture(protected=True)
        before = deepcopy(workflow.serialize_review_state())
        with patch.object(DXFImportResult, 'to_project_rows', side_effect=AssertionError('Project rows')), \
                patch('dxf_import.candidate_points.attach_corner_braces_to_struts',
                      side_effect=AssertionError('attachment')), \
                patch('dxf_import.waler_contact_adjustment.build_corner_brace_connections',
                      side_effect=AssertionError('formal connection')), \
                patch('dxf_import.recognition._engineering_line_candidates',
                      side_effect=AssertionError('candidate-point adoption')):
            bundle, reasons = _corner_brace_geometry_support_from_group(group, scopes)
            self.assertEqual((), reasons)
            geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles, bundle.supports, T)
            computation = _canonical_finite_ownership(geometry, bundle.supports, T, bundle=bundle)
            with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner:
                view = _corner_brace_body_provenance_view(bundle, computation, scopes[0],
                    computation.bodies[0], (), operation=owner.token,
                    source_fingerprint=owner.source_fingerprint)
                self.assertIsNotNone(view)
                self.assertFalse(view.bundle.proof.proved)
        self.assertIsNone(workflow.world_result)
        self.assertFalse(workflow.completion_status().can_import)
        self.assertEqual(before, workflow.serialize_review_state())
