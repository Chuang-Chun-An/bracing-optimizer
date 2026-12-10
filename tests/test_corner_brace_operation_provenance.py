"""Consumer proof gates. Raw evidence remains independent of physical identity."""
from dataclasses import FrozenInstanceError, asdict, replace
import struct
import unittest

from dxf_import.corner_brace_repair import _resolve_saved_corner_brace_body
from dxf_import.recognition import (
    _corner_brace_body_provenance_view, _corner_brace_body_provenance_valid,
    _corner_brace_physical_target,
)
from tests.corner_brace_operation_provenance import traced_pair, traced_world


class OperationProvenanceViewTests(unittest.TestCase):
    def test_view_borrows_existing_bundle_and_finite_source_records(self):
        old, current, manual, kwargs = traced_pair()
        view = kwargs["_current_views"][0]
        self.assertTrue(_corner_brace_body_provenance_valid(view))
        self.assertIs(view.body, current.corner_brace_body_evidence[0])
        self.assertIs(view.body, view.computation.bodies[0])
        sources = {s.id: s for s in view.computation.sources}
        pieces = {p.id: p for p in view.computation.pieces}
        for track in view.body.rail_tracks:
            for selected in track.fragments:
                piece = pieces[selected.id]
                self.assertEqual(selected.line, sources[selected.id].line)
                for atom in piece.coverage:
                    self.assertLess(atom.start, atom.end)
                    for index in atom.raw_indices:
                        raw = view.bundle.raw[index]
                        self.assertEqual("T1", raw.source_handle)
                        self.assertEqual("corner_brace:T1", raw.leaf.root_key)
                        self.assertEqual("T1", raw.leaf.instance_path[0])
                        self.assertEqual(raw.leaf.leaf_handle, raw.leaf.instance_path[-1])
                        self.assertEqual(16, len(raw.leaf.transform))
                        self.assertEqual(raw.binary64, tuple(tuple(struct.pack(">d", v).hex() for v in p) for p in raw.line))
        self.assertIn("authority", dict(view.context.proofs))
        with self.assertRaises(FrozenInstanceError):
            view.operation = object()

    def test_view_factory_requires_actual_computation_body_and_scope(self):
        _, _, _, kwargs = traced_pair()
        view = kwargs["_current_views"][0]
        self.assertIsNone(_corner_brace_body_provenance_view(view.bundle, view.computation, view.context,
            replace(view.body), view.relationships, operation=view.operation, source_fingerprint=view.source_fingerprint))
        self.assertIsNone(_corner_brace_body_provenance_view(view.bundle, view.computation,
            replace(view.context, authority="unknown"), view.body, view.relationships,
            operation=view.operation, source_fingerprint=view.source_fingerprint))
        for bundle, computation, context in ((None, view.computation, view.context),
                                             (view.bundle, None, view.context), (view.bundle, view.computation, None)):
            self.assertIsNone(_corner_brace_body_provenance_view(bundle, computation, context, view.body,
                view.relationships, operation=view.operation, source_fingerprint=view.source_fingerprint))

    def test_view_and_operation_token_are_absent_from_existing_result_serializer(self):
        _, current, _, kwargs = traced_pair()
        before = current.to_debug_dict()
        view = kwargs["_current_views"][0]
        self.assertTrue(_corner_brace_body_provenance_valid(view))
        self.assertEqual(before, current.to_debug_dict())
        from dxf_import.models import DXFImportResult
        from dataclasses import fields
        self.assertFalse(any(f.name in {"operation", "bundle", "provenance_view"} for f in fields(DXFImportResult)))


class UntracedFixtureRejectionTests(unittest.TestCase):
    def test_original_T1_SYN_OTHER_fixture_remains_rejected(self):
        from tests.test_corner_brace_review_compatibility import SavedManualTargetTests, PhysicalTargetProjectionTests
        old, current, manual = SavedManualTargetTests().untraced_fixture()
        before = asdict(manual)
        self.assertIsNone(_resolve_saved_corner_brace_body(old, current, manual))
        for kind in ("duplicate", "reverse", "covered", "fragmented"):
            body = PhysicalTargetProjectionTests().reexpress(current.corner_brace_body_evidence[0], kind)
            body = replace(body, source_handles=("T1",))
            self.assertIsNone(_resolve_saved_corner_brace_body(old, replace(current, corner_brace_body_evidence=(body,)), manual))
        self.assertEqual(before, asdict(manual))


class CompleteTracePositiveTests(unittest.TestCase):
    def check(self, kind):
        old, current, manual, kwargs = traced_pair(kind)
        before = asdict(manual)
        old_world, current_world = old.to_debug_dict(), current.to_debug_dict()
        self.assertEqual("different-computation-label", _resolve_saved_corner_brace_body(old, current, manual, **kwargs))
        self.assertEqual(before, asdict(manual))
        self.assertEqual(old_world, old.to_debug_dict())
        self.assertEqual(current_world, current.to_debug_dict())
        views = kwargs["_saved_views"] + kwargs["_current_views"]
        self.assertEqual(*(_corner_brace_physical_target(v.body, scope_identity=v.scope_identity) for v in views))
        return views

    def test_single_raw_fragment_per_selected_rail(self):
        self.check("continuous")

    def test_legacy_raw_body_uses_the_unchanged_raw_source_table(self):
        old, new = self.check("continuous")
        self.assertTrue(old.raw_sources)
        self.assertFalse(new.raw_sources)
        self.assertEqual({r.id for r in old.bundle.raw}, {s.id for s in old.raw_sources})
        self.assertEqual({s.id for s in old.raw_sources}, {f.id for f in old.body.fragments})

    def test_duplicate_trace_is_retained_without_an_extra_geometry_vote(self):
        old, new = self.check("duplicate")
        self.assertEqual(2, len(old.bundle.raw))
        self.assertEqual(4, len(new.bundle.raw))
        self.assertTrue(any(s.relations for s in new.bundle.supports))

    def test_reverse_duplicate(self):
        self.check("reverse")

    def test_covered_short_has_only_its_actual_atomic_authority(self):
        _, new = self.check("covered")
        from dxf_import.corner_brace_visible_support import _exact_interval
        for support in new.bundle.supports:
            for atom in support.atoms:
                for index in atom.raw_indices:
                    key, lo, hi = _exact_interval(new.bundle.raw[index].line)
                    self.assertEqual(support.line_key, key)
                    self.assertLessEqual(lo, atom.start)
                    self.assertLessEqual(atom.end, hi)

    def test_eight_exact_adjacent_75mm_fragments_form_600mm(self):
        _, new = self.check("fragmented")
        self.assertEqual(16, len(new.bundle.raw))
        self.assertTrue(all(s.end-s.start == 600 for s in new.bundle.supports))

    def test_different_computation_IDs_use_the_actual_piece_mapping(self):
        old, new = self.check("namespace")
        self.assertNotEqual({f.id for f in old.body.fragments}, {f.id for f in new.body.fragments})

    def test_reordered_multiplicity_and_endpoint_records_do_not_change_target(self):
        self.check("reordered")


class CompleteTraceNegativeTests(unittest.TestCase):
    def setUp(self):
        self.old, self.current, self.manual, self.kwargs = traced_pair("covered")
        self.view = self.kwargs["_current_views"][0]

    def reject(self, *, view=None, current=None, manual=None, kwargs=None):
        before = asdict(self.manual)
        arguments = {**self.kwargs, "_current_views": (view or self.view,)}
        if kwargs:
            arguments.update(kwargs)
        self.assertIsNone(_resolve_saved_corner_brace_body(self.old, current or self.current,
            manual or self.manual, **arguments))
        self.assertEqual(before, asdict(self.manual))

    def test_missing_selected_ID_mapping(self):
        self.reject(view=replace(self.view, computation=replace(self.view.computation, sources=())))

    def test_legacy_raw_namespace_requires_the_actual_source_table(self):
        view = self.kwargs["_saved_views"][0]
        self.reject(kwargs={"_saved_views": (replace(view, raw_sources=()),)})
        self.reject(kwargs={"_saved_views": (replace(view, raw_sources=view.raw_sources[:-1]),)})

    def test_another_root_or_another_operation(self):
        self.reject(view=replace(self.view, bundle=replace(self.view.bundle, root_key="corner_brace:OTHER")))
        self.reject(view=replace(self.view, operation=object()))

    def test_raw_segment_missing(self):
        self.reject(view=replace(self.view, bundle=replace(self.view.bundle, raw=self.view.bundle.raw[:-1])))

    def test_incomplete_atomic_coverage_and_any_positive_gap(self):
        support = self.view.bundle.supports[0]
        for atoms in (support.atoms[:-1], (support.atoms[0], support.atoms[-1])):
            self.reject(view=replace(self.view, bundle=replace(self.view.bundle,
                supports=(replace(support, atoms=atoms), *self.view.bundle.supports[1:]))))

    def test_short_fragment_cannot_claim_the_whole_carrier(self):
        bundle = self.view.bundle
        support = bundle.supports[0]
        short = next(i for i, raw in enumerate(bundle.raw) if raw.line == ((100., 0.), (200., 0.)))
        atoms = tuple(replace(a, raw_indices=(short,)) for a in support.atoms)
        self.reject(view=replace(self.view, bundle=replace(bundle,
            supports=(replace(support, atoms=atoms), *bundle.supports[1:]))))

    def test_leaf_block_lineage_missing_or_contradictory(self):
        bundle = self.view.bundle
        first = bundle.raw[0]
        for leaf in (None, replace(first.leaf, instance_path=()),
                     replace(first.leaf, instance_path=("OTHER", first.leaf.leaf_handle)),
                     replace(first.leaf, transform=())):
            self.reject(view=replace(self.view, bundle=replace(bundle, raw=(replace(first, leaf=leaf), *bundle.raw[1:]))))

    def test_authority_missing_different_or_unknown(self):
        context = self.view.context
        for altered in (replace(context, authority="unknown"),
                        replace(context, proofs=tuple((k, "") if k == "authority" else (k, v) for k, v in context.proofs)),
                        replace(context, proofs=tuple((k, "different-owner") if k == "authority" else (k, v) for k, v in context.proofs))):
            self.reject(view=replace(self.view, context=altered))

    def test_complete_but_different_actual_manual_target_is_not_the_same_target(self):
        from dxf_import.corner_brace_scope import _assess_corner_brace_scope
        context = replace(self.view.context, authority='protected',
            protected_references=(('repair_reference', 'corner_brace:ANOTHER'),),
            target_owners=('corner_brace:ANOTHER',))
        proof = _assess_corner_brace_scope(self.view.bundle.root_key, self.view.bundle.source_handles,
            tuple(raw.leaf for raw in self.view.bundle.raw), (context,))
        view = replace(self.view, context=context, bundle=replace(self.view.bundle, proof=proof))
        self.assertTrue(_corner_brace_body_provenance_valid(view))
        self.assertNotEqual(self.view.scope_identity, view.scope_identity)
        self.reject(view=view)

    def test_geometry_without_raw_source_mapping(self):
        pieces = tuple(replace(p, coverage=()) for p in self.view.computation.pieces)
        self.reject(view=replace(self.view, computation=replace(self.view.computation, pieces=pieces)))

    def test_body_role_different(self):
        self.reject(view=replace(self.view, body_role="strut"))

    def test_explicit_relationship_target_different(self):
        self.reject(manual=replace(self.manual, target_waler_identity="waler:W-W2"))
        self.reject(manual=replace(self.manual, target_strut_identity="strut:S-S2"))

    def test_two_completely_traced_targets_remain_ambiguous(self):
        second = replace(self.view.body, signature="another-computation-body")
        assessment = replace(self.view.relationships[0], body_signature=second.signature)
        computation = replace(self.view.computation, bodies=(*self.view.computation.bodies, second))
        a = replace(self.view, computation=computation)
        b = replace(a, body=second, relationships=(assessment,))
        current = replace(self.current, corner_brace_body_evidence=(a.body, b.body),
            corner_brace_relationship_assessments=(*a.relationships, *b.relationships))
        self.assertTrue(_corner_brace_body_provenance_valid(a))
        self.assertTrue(_corner_brace_body_provenance_valid(b))
        self.reject(current=current, kwargs={"_current_views": (a, b)})

    def test_exact_supporting_line_and_extent_must_match_actual_source(self):
        first, *rest = self.current.source_geometry
        for points in (((0., 1e-10), (600., 1e-10)), ((0., 0.), (599.999999999, 0.))):
            self.reject(current=replace(self.current, source_geometry=(replace(first, points=points), *rest)))

    def test_closed_endpoint_or_duplicate_trace_loss_rejects(self):
        support = self.view.bundle.supports[0]
        self.reject(view=replace(self.view, bundle=replace(self.view.bundle,
            supports=(replace(support, endpoint_coverage=support.endpoint_coverage[:-1]), *self.view.bundle.supports[1:]))))
        old, current, manual, kwargs = traced_pair("duplicate")
        view = kwargs["_current_views"][0]
        altered = replace(view, bundle=replace(view.bundle, supports=tuple(replace(s, relations=()) for s in view.bundle.supports)))
        self.assertIsNone(_resolve_saved_corner_brace_body(old, current, manual, **{**kwargs, "_current_views": (altered,)}))


if __name__ == "__main__":
    unittest.main()
