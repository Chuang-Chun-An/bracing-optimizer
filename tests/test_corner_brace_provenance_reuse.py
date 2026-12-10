"""Root facts may repeat; every selected-body proof must still be checked."""
from dataclasses import replace
import unittest
from unittest.mock import patch
import dxf_import.recognition as rec
from tests.corner_brace_operation_provenance import traced_world


class RootProvenanceReuseTests(unittest.TestCase):
    def test_arbitrary_callback_cannot_bypass_original_provenance_validation(self):
        _, view = traced_world(operation=object())
        support = view.bundle.supports[0]
        bad = replace(view, bundle=replace(view.bundle,
            supports=(replace(support, atoms=()), *view.bundle.supports[1:])))
        callback = lambda _: True
        self.assertFalse(rec._corner_brace_body_provenance_valid(bad, _root_check=callback))
        self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=callback))

    def test_same_immutable_root_executes_common_checks_once_and_expires(self):
        _, view = traced_world(operation=object())
        original = rec._corner_brace_root_provenance_valid
        with patch.object(rec, '_corner_brace_root_provenance_valid', wraps=original) as kernel:
            with rec._corner_brace_root_provenance_checks(operation=view.operation) as check:
                self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                self.assertEqual(1, kernel.call_count)
            with self.assertRaisesRegex(RuntimeError, 'expired'):
                check(view)

    def test_multiplicity_matrix_remains_full_trace_valid(self):
        for kind in ('continuous','duplicate','reverse','covered','fragmented','namespace','reordered'):
            with self.subTest(kind=kind):
                _, view = traced_world(kind, operation=object())
                with rec._corner_brace_root_provenance_checks(operation=view.operation) as check:
                    self.assertEqual(rec._corner_brace_body_provenance_valid(view),
                        rec._corner_brace_body_provenance_valid(view, _root_check=check))
                    self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))

    def test_changed_root_evidence_never_reuses_a_good_result(self):
        _, view = traced_world('duplicate', operation=object())
        bundle, comp = view.bundle, view.computation
        support = bundle.supports[0]
        corrupt = [
            replace(view, bundle=replace(bundle, supports=(replace(support, atoms=()), *bundle.supports[1:]))),
            replace(view, bundle=replace(bundle, supports=(replace(support, endpoint_coverage=()), *bundle.supports[1:]))),
            replace(view, bundle=replace(bundle, supports=(replace(support, relations=()), *bundle.supports[1:]))),
            replace(view, bundle=replace(bundle, raw=bundle.raw[:-1])),
            replace(view, bundle=replace(bundle, raw=(replace(bundle.raw[0], leaf=None), *bundle.raw[1:]))),
            replace(view, context=replace(view.context, authority='unknown')),
            replace(view, computation=replace(comp, pieces=comp.pieces[:-1])),
            replace(view, computation=replace(comp, pieces=(replace(comp.pieces[0], coverage=()), *comp.pieces[1:]))),
            replace(view, computation=replace(comp, sources=(replace(comp.sources[0], source_handle='OTHER'), *comp.sources[1:]))),
            replace(view, bundle=replace(bundle, root_key='corner_brace:OTHER')),
        ]
        for number, bad in enumerate(corrupt):
            with self.subTest(change=number):
                with rec._corner_brace_root_provenance_checks(operation=view.operation) as check:
                    self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                    self.assertFalse(rec._corner_brace_body_provenance_valid(bad))
                    self.assertFalse(rec._corner_brace_body_provenance_valid(bad, _root_check=check))

    def test_body_specific_checks_still_run_on_hot_common_root(self):
        _, view = traced_world(operation=object())
        body = view.body
        track = body.rail_tracks[0]
        fragment = track.fragments[0]
        bad_track = replace(track, fragments=(replace(fragment, source_handle='OTHER'), *track.fragments[1:]))
        bad_body = replace(body, rail_tracks=(bad_track, body.rail_tracks[1]),
            fragments=tuple(f for t in (bad_track, body.rail_tracks[1]) for f in t.fragments))
        missing = replace(body, selected_track_ids=(track.id, 'missing-selected-id'))
        comp = replace(view.computation, bodies=(*view.computation.bodies, bad_body, missing))
        good = replace(view, computation=comp)
        bad = (replace(good, body=bad_body), replace(good, body=missing),
               replace(good, body_role='OTHER'), replace(good, body=replace(body, group_key='corner_brace:OTHER')))
        original = rec._corner_brace_root_provenance_valid
        with patch.object(rec, '_corner_brace_root_provenance_valid', wraps=original) as kernel:
            with rec._corner_brace_root_provenance_checks(operation=view.operation) as check:
                self.assertTrue(rec._corner_brace_body_provenance_valid(good, _root_check=check))
                for candidate in bad:
                    self.assertFalse(rec._corner_brace_body_provenance_valid(candidate, _root_check=check))
                self.assertEqual(1, kernel.call_count)

    def test_mutable_source_table_is_revalidated_not_memoized(self):
        _, view = traced_world(operation=object())
        rows = list(view.computation.sources)
        view = replace(view, computation=replace(view.computation, sources=rows))
        original = rec._corner_brace_root_provenance_valid
        with patch.object(rec, '_corner_brace_root_provenance_valid', wraps=original) as kernel:
            with rec._corner_brace_root_provenance_checks(operation=view.operation) as check:
                self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                rows[0] = replace(rows[0], source_handle='OTHER')
                self.assertFalse(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                self.assertEqual(2, kernel.call_count)

    def test_legacy_raw_source_table_is_still_validated_per_body(self):
        _, view = traced_world(operation=object(), legacy=True)
        changed = replace(view, raw_sources=(replace(view.raw_sources[0], source_handle='OTHER'), *view.raw_sources[1:]))
        with rec._corner_brace_root_provenance_checks(operation=view.operation) as check:
            self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
            self.assertFalse(rec._corner_brace_body_provenance_valid(changed, _root_check=check))

    def test_foreign_operation_never_hits_and_dependency_change_revalidates(self):
        _, view = traced_world(operation=object())
        original = rec._corner_brace_root_provenance_valid
        foreign = replace(view, operation=object())
        with patch.object(rec, '_corner_brace_root_provenance_valid', wraps=original) as kernel:
            with rec._corner_brace_root_provenance_checks(operation=view.operation) as check:
                for _ in range(2):
                    self.assertTrue(rec._corner_brace_body_provenance_valid(foreign, _root_check=check))
                self.assertEqual(2, kernel.call_count)
                self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                with patch('dxf_import.corner_brace_scope._assess_corner_brace_scope', side_effect=LookupError('changed guard')):
                    with self.assertRaises(LookupError):
                        rec._corner_brace_body_provenance_valid(view, _root_check=check)

    def test_exception_does_not_store_a_success_or_survive_owner_exit(self):
        _, view = traced_world(operation=object())
        with patch.object(rec, '_corner_brace_root_provenance_valid', side_effect=[LookupError('fault'), True]) as kernel:
            with rec._corner_brace_root_provenance_checks(operation=view.operation) as check:
                with self.assertRaises(LookupError):
                    rec._corner_brace_body_provenance_valid(view, _root_check=check)
                self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                self.assertEqual(2, kernel.call_count)
        with self.assertRaises(RuntimeError):
            check(view)


if __name__ == '__main__':
    unittest.main()
