"""Existing assemblies retain every original source/owner, not a joined owner."""
from __future__ import annotations

from dataclasses import replace
import unittest

import ezdxf

from dxf_import.corner_brace_recognition import _build_canonical_geometry, _canonical_terminal_cuts
from dxf_import.corner_brace_replay_trace import (
    _CornerBraceReplayOperation, _project_corner_brace_replay_trace, _corner_brace_replay_trace_valid,
)
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.corner_brace_support_audit import _CornerBraceSupportEvidence
from dxf_import.corner_brace_tolerant_support import _tolerant_support_bundle_from_group, _tolerant_bundle_valid
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_geometry_support_from_group
from dxf_import.review_workflow import DXFReviewWorkflow


T = GeometryTolerances()
ROLES = {'C': 'corner_brace'}


def _corner_brace_assembly_context(group, scopes, context, *, tolerances):
    return DXFImporter._corner_brace_assembly_scope(group, scopes, context, tolerances)


def fixture(*, length=1500., triangle=False):
    document = ezdxf.new('R2010')
    document.layers.add('C', color=3, lineweight=50)
    outline = ((0., 0.), (length, 0.), (length, 300.), (0., 300.))
    if triangle:
        outline = ((0., 0.), (1500., 0.), (0., 300.))
    for a, b in zip(outline, (*outline[1:], outline[0])):
        document.modelspace().add_line(a, b, dxfattribs={'layer': 'C'})
    importer = DXFImporter('unused.dxf')
    importer._document = document
    importer._source_fingerprint = 'F'*64
    workflow = DXFReviewWorkflow(importer, importer.file_path)
    context = ElevationContext(fresh=True)
    scopes = workflow._corner_brace_scope_context(ROLES, context, (), ())
    original = importer._geometry_groups('corner_brace', 'C', importer.entities_on_layer('C'), [], [],
                                         _scope_usages=ROLES)
    group, = importer._merge_related_line_groups(original, T, elevation_context=context)
    return workflow, context, scopes, original, group


class AssemblyInputTests(unittest.TestCase):
    def adapt(self, group, scopes, context):
        scope, reasons = _corner_brace_assembly_context(group, scopes, context, tolerances=T)
        self.assertEqual((), reasons)
        self.assertIsNotNone(scope)
        bundle, reasons = _corner_brace_geometry_support_from_group(group, (scope,))
        self.assertEqual((), reasons)
        return scope, bundle

    def test_actual_first_assembly_has_one_body_and_keeps_original_leaf_owners(self):
        workflow, context, scopes, original, group = fixture()
        leaves = tuple(p.scope_evidence for p in group.primitives)
        scope, bundle = self.adapt(group, scopes, context)
        self.assertIsNone(scope.elevation_owner)
        self.assertIsNone(scope.activity_owner)
        self.assertEqual(scopes, scope.constituents)
        self.assertEqual({g.key for g in original}, {r.leaf.root_key for r in bundle.raw})
        geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles, bundle.supports, T)
        self.assertEqual(1, len(geometry.bodies))
        self.assertEqual(4, len(bundle.raw))
        for support in bundle.supports:
            for atom in support.atoms:
                self.assertTrue(atom.raw_indices)
                for index in atom.raw_indices:
                    raw = bundle.raw[index]
                    owner, = (c for c in scope.constituents if c.root_key == raw.leaf.root_key)
                    self.assertEqual((raw.source_handle,), owner.source_handles)
        self.assertEqual(leaves, tuple(p.scope_evidence for p in group.primitives))
        self.assertIsNone(workflow.world_result)

    def test_v2_initial_source_values_use_actual_handle_sequences_not_an_empty_set_key(self):
        workflow, _, _, _, group = fixture()
        context = ElevationContext(prepare_unassigned_sources=True,
            initial_source_values=workflow._new_source_values(ROLES))
        scopes = workflow._corner_brace_scope_context(ROLES, context, (), ())
        scope, bundle = self.adapt(group, scopes, context)
        self.assertEqual(4, len(bundle.raw))
        self.assertTrue(dict(scope.assembly_basis)['boundary'])

    def test_actual_assembly_tolerant_audit_and_trace_do_not_grant_a_joined_owner(self):
        _, context, scopes, _, group = fixture()
        scope, exact = self.adapt(group, scopes, context)
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner:
            evidence = _CornerBraceSupportEvidence(owner, group.key)
            try:
                bundle, reasons = _tolerant_support_bundle_from_group(
                    group, (scope,), owner=owner, _support_evidence=evidence, _canonical_bundle=exact)
                self.assertEqual((), reasons)
                self.assertTrue(_tolerant_bundle_valid(bundle, _support_evidence=evidence))
                view = _project_corner_brace_replay_trace(group, (scope,), operation=owner.token,
                                                         source_fingerprint=owner.source_fingerprint)
                self.assertEqual((), view.issues)
                self.assertTrue(_corner_brace_replay_trace_valid(view, operation=owner))
                self.assertIsNone(view.context.elevation_owner)
                self.assertFalse(_tolerant_bundle_valid(bundle, context=replace(scope, constituents=())))
            finally:
                evidence.close()
        self.assertFalse(_corner_brace_replay_trace_valid(view, operation=owner))

    def test_different_preserved_owners_at_equal_zero_cannot_use_a_former_assembly(self):
        workflow, context, scopes, original, group = fixture()
        records = tuple(ElevationRecord(g.key, 'corner_brace', g.key, 'primary_support', 0) for g in original)
        independent = replace(context, fresh=False, records=records,
                              preserved_subjects=frozenset(r.source_identity for r in records))
        separated = workflow.importer._merge_related_line_groups(original, T, elevation_context=independent)
        self.assertEqual(len(original), len(separated))
        self.assertTrue(all(not g.constituent_groups for g in separated))
        scope, reasons = _corner_brace_assembly_context(group, scopes, independent, tolerances=T)
        self.assertIsNone(scope)
        self.assertEqual(('existing_assembly_owner_unproved',), reasons)

    def test_saved_actual_full_source_owner_is_not_a_fabricated_joined_owner(self):
        workflow, _, _, original, group = fixture()
        source = 'corner_brace:' + '|'.join(sorted(group.handles))
        for status in ('active', 'requires_review', 'dormant'):
            with self.subTest(status=status):
                record = ElevationRecord(source, 'corner_brace', source, 'primary_support',
                                         1375, status, 'original')
                context = ElevationContext(records=(record,), preserved_subjects=frozenset((source,)))
                scopes = workflow._corner_brace_scope_context(ROLES, context, (), ())
                actual, = workflow.importer._merge_related_line_groups(original, T, elevation_context=context)
                scope, bundle = self.adapt(actual, scopes, context)
                self.assertIsNone(scope.elevation_owner)
                self.assertTrue(all(c.elevation_owner == record.identity for c in scope.constituents))
                self.assertTrue(all(c.elevation_status == status for c in scope.constituents))
                self.assertTrue(all(c.authority == 'protected' for c in scope.constituents))
                self.assertTrue(bundle.proof.geometry_proved)
                self.assertFalse(bundle.proof.proved)
                self.assertEqual(record, context.records[0])

    def test_multiple_saved_body_owners_or_partial_owner_is_not_chosen_by_order(self):
        workflow, _, _, _, group = fixture()
        source = 'corner_brace:' + '|'.join(sorted(group.handles))
        records = tuple(ElevationRecord(source + ':' + tag, 'corner_brace', source,
                                        'primary_support', value) for tag, value in (('a', 0), ('b', 1375)))
        context = ElevationContext(records=records, preserved_subjects=frozenset((source,)))
        scopes = workflow._corner_brace_scope_context(ROLES, context, (), ())
        self.assertTrue(all(c.elevation_owner is None for c in scopes))
        scope, reasons = _corner_brace_assembly_context(group, scopes, context, tolerances=T)
        self.assertIsNone(scope)
        self.assertTrue(reasons)

    def test_explicit_bindings_to_one_real_saved_owner_retain_all_original_references(self):
        workflow, _, _, original, group = fixture()
        source = 'corner_brace:' + '|'.join(sorted(group.handles))
        record = ElevationRecord(source, 'corner_brace', source, 'primary_support', 0)
        context = ElevationContext(records=(record,), preserved_subjects=frozenset((source,)),
            source_bindings=tuple((g.key, source) for g in original))
        scopes = workflow._corner_brace_scope_context(ROLES, context, (), ())
        scope, bundle = self.adapt(group, scopes, context)
        self.assertTrue(all(c.elevation_owner == source for c in scope.constituents))
        for child in scope.constituents:
            self.assertIn(('elevation_binding', child.root_key), child.protected_references)
        self.assertFalse(bundle.proof.proved)
        self.assertEqual(4, len(bundle.raw))

    def test_unknown_boundary_foreign_missing_or_multiple_scope_does_not_union(self):
        _, context, scopes, original, group = fixture()
        for given in (None, scopes[:-1], (*scopes, scopes[0])):
            scope, reasons = _corner_brace_assembly_context(group, given, context, tolerances=T)
            self.assertIsNone(scope)
            self.assertTrue(reasons)
        scope, reasons = _corner_brace_assembly_context(group, scopes, ElevationContext(), tolerances=T)
        self.assertIsNone(scope)
        self.assertTrue(reasons)
        scope, bundle = self.adapt(group, scopes, context)
        first = group.primitives[0]
        leaf = first.scope_evidence
        first.scope_evidence = replace(leaf, root_key=original[1].key)
        rejected, reasons = _corner_brace_geometry_support_from_group(group, (scope,))
        self.assertIsNone(rejected)
        self.assertTrue(reasons)
        first.scope_evidence = leaf
        self.assertEqual(bundle, _corner_brace_geometry_support_from_group(group, (scope,))[0])

    def test_actual_manual_target_partition_is_retained_not_absorbed_by_assembly(self):
        _, context, scopes, _, group = fixture()
        modified = (replace(scopes[0], authority='protected', target_owners=('actual-target',),
                            protected_references=(('manual', 'actual-target'),)), *scopes[1:])
        scope, reasons = _corner_brace_assembly_context(group, modified, context, tolerances=T)
        self.assertEqual((), reasons)
        decision = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
                       tuple(p.scope_evidence for p in group.primitives), (scope,))
        self.assertFalse(decision.geometry_proved)
        self.assertIn('distinct_scope_partitions', decision.geometry_reasons)
        self.assertIn('protected_authority', decision.adoption_reasons)
        self.assertIsNone(_corner_brace_geometry_support_from_group(group, (scope,))[0])

    def test_aggregate_provenance_reads_actual_constituent_authority_not_a_joined_header(self):
        from dxf_import.corner_brace_scope import _physical_source_scope_identity, _scope_mapping_authority_known
        from dxf_import.corner_brace_recognition import _canonical_finite_ownership
        from dxf_import.recognition import _corner_brace_body_provenance_view, _corner_brace_body_provenance_valid
        _, context, scopes, _, group = fixture()
        scope, bundle = self.adapt(group, scopes, context)
        self.assertNotIn('authority', dict(scope.proofs))
        reference = _physical_source_scope_identity(bundle.raw, scope, 'F'*64)
        for member in scope.constituents:
            self.assertIn(member.root_key, reference[1])
        self.assertTrue(_scope_mapping_authority_known(scope))
        self.assertEqual(reference, _physical_source_scope_identity(bundle.raw,
            replace(scope, constituents=scope.constituents[::-1]), 'F'*64))
        geometry = _build_canonical_geometry(group.key, bundle.source_handles, bundle.supports, T)
        computation = _canonical_finite_ownership(geometry, bundle.supports, T, bundle=bundle)
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner:
            view = _corner_brace_body_provenance_view(bundle, computation, scope, computation.bodies[0], (),
                operation=owner.token, source_fingerprint=owner.source_fingerprint)
            self.assertTrue(_corner_brace_body_provenance_valid(view))
            self.assertEqual(reference, view.scope_identity)
        for broken in (replace(scope, constituents=scope.constituents[:-1]),
                       replace(scope, constituents=(*scope.constituents, scope.constituents[0]))):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                _physical_source_scope_identity(bundle.raw, broken, 'F'*64)
        broken = replace(scope, constituents=(replace(scope.constituents[0], proofs=()), *scope.constituents[1:]))
        self.assertFalse(_scope_mapping_authority_known(broken))

    def test_real_saved_full_assembly_elevation_owner_is_not_a_new_physical_source_owner(self):
        from dxf_import.corner_brace_scope import _physical_source_scope_identity
        workflow, context, scopes, original, group = fixture()
        scope, bundle = self.adapt(group, scopes, context)
        expected = _physical_source_scope_identity(bundle.raw, scope, 'F'*64)
        source = 'corner_brace:' + '|'.join(sorted(group.handles))
        record = ElevationRecord(source, 'corner_brace', source, 'primary_support', 1375)
        saved_context = ElevationContext(records=(record,), preserved_subjects=frozenset((source,)),
            source_bindings=tuple((g.key, source) for g in original))
        saved_scopes = workflow._corner_brace_scope_context(ROLES, saved_context, (), ())
        saved_scope, saved_bundle = self.adapt(group, saved_scopes, saved_context)
        self.assertTrue(all(member.elevation_owner == source for member in saved_scope.constituents))
        self.assertEqual(expected, _physical_source_scope_identity(saved_bundle.raw, saved_scope, 'F'*64))
        # A different constituent is not the full saved parent owner.
        foreign = replace(saved_scope, constituents=(replace(saved_scope.constituents[0],
            elevation_owner=saved_scope.constituents[1].root_key), *saved_scope.constituents[1:]))
        self.assertNotEqual(expected, _physical_source_scope_identity(saved_bundle.raw, foreign, 'F'*64))

    def test_saved_assembly_trace_validates_each_actual_constituent_not_a_joined_header(self):
        workflow, _, _, original, group = fixture()
        source = 'corner_brace:' + '|'.join(sorted(group.handles))
        record = ElevationRecord(source, 'corner_brace', source, 'primary_support', 1375)
        context = ElevationContext(records=(record,), preserved_subjects=frozenset((source,)),
            source_bindings=tuple((g.key, source) for g in original))
        scopes = workflow._corner_brace_scope_context(ROLES, context, (), ())
        scope, _ = self.adapt(group, scopes, context)
        first, *rest = scope.constituents
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner:
            view = _project_corner_brace_replay_trace(group, (scope,), operation=owner.token,
                                                     source_fingerprint=owner.source_fingerprint)
            self.assertEqual((), view.issues)
            self.assertTrue(_corner_brace_replay_trace_valid(view, operation=owner))
            self.assertEqual((), scope.protected_references)
            self.assertIn('protected_assembly_reference', view.decision.adoption_reasons)
            self.assertFalse(view.decision.proved)  # Complete trace is not adoption authority.
            broken_scopes = (
                replace(scope, constituents=(replace(first, protected_references=()), *rest)),
                replace(scope, constituents=(replace(first, proofs=tuple(
                    item for item in first.proofs if item[0] != 'authority')), *rest)),
                replace(scope, constituents=(replace(first, elevation_owner=rest[0].root_key), *rest)),
                replace(scope, constituents=(replace(first, target_owners=('different-target',),
                    protected_references=(('manual', 'different-target'),)), *rest)),
                replace(scope, constituents=tuple(rest)),
                replace(scope, authority='auto-only'),
            )
            for broken in broken_scopes:
                with self.subTest(context=broken):
                    rejected = _project_corner_brace_replay_trace(group, (broken,), operation=owner.token,
                        source_fingerprint=owner.source_fingerprint)
                    self.assertTrue(rejected.issues)
                    self.assertFalse(_corner_brace_replay_trace_valid(rejected, operation=owner))
        self.assertFalse(_corner_brace_replay_trace_valid(view, operation=owner))

    def test_zero_body_source_is_preserved_without_an_automatic_winner(self):
        _, context, scopes, _, group = fixture(triangle=True)
        scope, bundle = self.adapt(group, scopes, context)
        geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles, bundle.supports, T)
        self.assertEqual((), geometry.bodies)
        self.assertEqual(3, len(bundle.raw))
        self.assertEqual(3, len(scope.constituents))

    def test_square_keeps_two_hypotheses_rather_than_arbitrarily_choosing_one(self):
        _, context, scopes, _, group = fixture(length=300.)
        _, bundle = self.adapt(group, scopes, context)
        geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles, bundle.supports, T)
        self.assertEqual(2, len(geometry.bodies))
