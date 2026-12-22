"""Reliable source geometry is independent of saved/manual adoption gates."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import unittest

from dxf_import.corner_brace_scope import _CornerBraceScopeDecision, _assess_corner_brace_scope
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import ExcludedSource, SourceManualOverride
from tests import test_corner_brace_normalization_scope as fixtures


class ScopeAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.workflow, self.root = fixtures.WorkflowScopeTests().fixture()
        self.identity = "corner_brace:" + self.root.dxf.handle
        self.group, = self.workflow.importer._geometry_groups(
            "corner_brace", "S-BEAM", (self.root,), [], [],
            _scope_usages={"S-BEAM": "corner_brace"})

    def assess(self, context=None, *, exclusions=(), overrides=()):
        scopes = self.workflow._corner_brace_scope_context(
            {"S-BEAM": "corner_brace"}, context or ElevationContext(fresh=True),
            exclusions, overrides)
        return scopes[0], _assess_corner_brace_scope(
            self.group.key, tuple(sorted(self.group.handles)),
            tuple(p.scope_evidence for p in self.group.primitives), scopes)

    def test_fresh_and_explicit_initial_zero_have_proved_geometry_without_invented_authority(self):
        for context in (ElevationContext(fresh=True),
                        ElevationContext(initial_source_values=((self.identity, 0),))):
            with self.subTest(context=context):
                scope, assessment = self.assess(context)
                self.assertTrue(assessment.geometry_proved)
                self.assertTrue(assessment.proved)
                self.assertEqual(((), (), ()), (assessment.geometry_reasons,
                    assessment.adoption_reasons, assessment.elevation_reasons))
                self.assertEqual("auto-only", scope.authority)

    def test_saved_zero_and_review_only_record_preserve_geometry_and_original_record(self):
        for status in ("active", "requires_review", "dormant"):
            record = ElevationRecord(self.identity, "corner_brace", self.identity,
                                     "primary_support", 0, status, "unchanged")
            before = deepcopy(record)
            scope, assessment = self.assess(ElevationContext(records=(record,)))
            self.assertTrue(assessment.geometry_proved, assessment.geometry_reasons)
            self.assertFalse(assessment.proved)
            self.assertIn("protected_authority", assessment.adoption_reasons)
            self.assertEqual("protected", scope.authority)
            self.assertEqual(status, scope.elevation_status)
            self.assertEqual(status != "active", bool(assessment.elevation_reasons))
            self.assertEqual(before, record)

    def test_confirmation_and_saved_automatic_reference_do_not_invalidate_geometry(self):
        self.workflow.review_confirmations = {self.identity: "original-confirmation"}
        scope, assessment = self.assess()
        self.assertTrue(assessment.geometry_proved)
        self.assertEqual("protected", scope.authority)
        self.assertIn("protected_authority", assessment.adoption_reasons)
        self.assertEqual({self.identity: "original-confirmation"}, self.workflow.review_confirmations)
        self.workflow.review_confirmations.clear()
        self.workflow.initial_state_matches_source = True
        self.workflow.initial_state = {"converted": {"corner_braces": [
            {"source_handles": [self.root.dxf.handle]}]}}
        saved = deepcopy(self.workflow.initial_state)
        scope, assessment = self.assess()
        self.assertTrue(assessment.geometry_proved)
        self.assertEqual("protected", scope.authority)
        self.assertEqual(saved, self.workflow.initial_state)

    def test_material_manual_pending_and_exclusion_are_adoption_not_source_failures(self):
        material = SourceManualOverride("corner_brace", (self.root.dxf.handle,),
                                        has_material_spec=True, material_spec="original")
        manual_geometry = SourceManualOverride("corner_brace", (self.root.dxf.handle,),
            geometry_selection_source="manual_candidate_points", geometry_coordinate_space="world",
            world_start=(100.0, 200.0), world_end=(400.0, 600.0))
        for overrides, exclusions in (((material,), ()), ((manual_geometry,), ()),
                ((), (ExcludedSource("corner_brace", (self.root.dxf.handle,), manual_override=material),))):
            scope, assessment = self.assess(overrides=overrides, exclusions=exclusions)
            self.assertTrue(assessment.geometry_proved)
            self.assertFalse(assessment.proved)
            self.assertEqual("protected", scope.authority)
            self.assertIn("protected_authority", assessment.adoption_reasons)
            self.assertEqual(bool(exclusions), "excluded_source_owner" in assessment.adoption_reasons)
        self.assertEqual(((100.0, 200.0), (400.0, 600.0)),
                         (manual_geometry.world_start, manual_geometry.world_end))
        # The same original override also represents a pending replay input.
        self.workflow._cached_manual_overrides = (material,)
        scope, assessment = self.assess()
        self.assertTrue(assessment.geometry_proved)
        self.assertIn(("manual_or_pending", material.subject_identity), scope.protected_references)
        self.assertEqual((material,), self.workflow._cached_manual_overrides)

    def test_missing_elevation_does_not_claim_formal_connection_or_discard_reliable_source(self):
        scope, assessment = self.assess(ElevationContext())
        self.assertTrue(assessment.geometry_proved)
        self.assertFalse(assessment.proved)
        self.assertIsNone(scope.elevation_owner)
        self.assertEqual(("elevation_owner_unproved", "elevation_status_unproved"),
                         assessment.elevation_reasons)

    def test_unknown_authority_stays_unknown_and_cannot_grant_adoption(self):
        self.workflow.initial_state_matches_source = True
        self.workflow.initial_state = {"manual_overrides": [None]}
        scope, assessment = self.assess()
        self.assertEqual("unknown", scope.authority)
        self.assertFalse(scope.complete)
        self.assertTrue(assessment.geometry_proved)
        self.assertIn("authority_unknown", assessment.adoption_reasons)
        self.assertFalse(assessment.proved)

    def test_foreign_missing_or_nonunique_source_proofs_remain_geometry_failures(self):
        scope, _ = self.assess()
        leaf = self.group.primitives[0].scope_evidence
        cases = (None, (replace(scope, source_handles=("FOREIGN",)),),
                 (scope, scope), (replace(scope, issues=("partition_nonunique",)),))
        for scopes in cases:
            with self.subTest(scopes=scopes):
                assessment = _assess_corner_brace_scope(self.group.key,
                    tuple(sorted(self.group.handles)), (leaf,), scopes)
                self.assertFalse(assessment.geometry_proved)
                self.assertFalse(assessment.proved)
        for bad_leaf in (None, replace(leaf, root_key="corner_brace:FOREIGN"),
                         replace(leaf, proofs=()), replace(leaf, visible=False),
                         replace(leaf, transform=())):
            assessment = _assess_corner_brace_scope(self.group.key,
                tuple(sorted(self.group.handles)), (bad_leaf,), (scope,))
            self.assertFalse(assessment.geometry_proved)

    def test_unassessed_defaults_and_mutable_payloads_never_mean_proved_geometry(self):
        assessment = _CornerBraceScopeDecision(self.identity)
        self.assertFalse(assessment.geometry_proved)
        with self.assertRaises(TypeError):
            replace(assessment, geometry_reasons=[])
        with self.assertRaises(FrozenInstanceError):
            assessment.geometry_reasons = ()
