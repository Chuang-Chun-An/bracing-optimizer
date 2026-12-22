"""Finite cuts are real local evidence; the cheap adapter grants no Ownership.

The compatibility digests were captured from the original complete adapter
before splitting it. These controls use actual finite carriers, source pieces
and two admitted windows, not a fabricated Ownership assessment.
"""
from contextlib import ExitStack
from dataclasses import FrozenInstanceError, asdict, replace
import hashlib
import json
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_recognition as core
import dxf_import.corner_brace_end_plate_geometry as plate_geometry
import dxf_import.corner_brace_end_plate_ownership as ownership
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.models import GeometryTolerances
from tests.test_corner_brace_active_body_view import _alternative_fixture


TOLERANCES = GeometryTolerances()
CARRIERS = (
    ((0.0, 0.0), (1500.0, 0.0)),
    ((0.0, 300.0), (1500.0, 300.0)),
    ((0.0, -100.0), (0.0, 400.0)),
    ((1500.0, -100.0), (1500.0, 400.0)),
)


def carrier_geometry():
    supports = _supports_for_lines(CARRIERS)
    geometry = core._build_canonical_geometry(
        'corner_brace:SYN', ('SYN',), supports, TOLERANCES,
    )
    return geometry, supports


def digest(value):
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(',', ':'), default=str,
    ).encode()).hexdigest()


def finite_payload(result):
    return {name: asdict(result)[name]
            for name in ('pieces', 'sources', 'bodies', 'terminal_cuts')}


class CanonicalFiniteBodyAdapterTests(unittest.TestCase):
    def test_original_finite_carriers_cuts_ids_and_order_remain_exact(self):
        geometry, supports = carrier_geometry()
        result = core._canonical_finite_bodies(geometry, supports, TOLERANCES)
        self.assertEqual(
            'c259e457e99ee55ffbaefe2a91e291630908b326752eedaf7a68d8f3d5873a64',
            digest(finite_payload(result)),
        )
        self.assertEqual(tuple(f'GEOMETRY:{i:08d}' for i in range(4)),
                         tuple(source.id for source in result.sources))
        self.assertEqual(
            (((0.0, 0.0), (0.0, 300.0)), ((1500.0, 0.0), (1500.0, 300.0))),
            tuple(cut.cut for _, cuts in result.terminal_cuts for cut in cuts),
        )
        self.assertTrue(set(CARRIERS).issubset({source.line for source in result.sources}))
        self.assertEqual(result.bodies, result.active_bodies)
        self.assertIs(geometry, result.geometry)
        self.assertFalse(hasattr(result, 'assessment'))
        with self.assertRaises(FrozenInstanceError):
            result.bodies = ()

    def test_original_complete_ownership_contract_is_unchanged(self):
        geometry, supports = carrier_geometry()
        result = core._canonical_finite_ownership(geometry, supports, TOLERANCES)
        payload = {name: asdict(result)[name] for name in (
            'pieces', 'sources', 'bodies', 'terminal_cuts', 'assessment',
            'selected_bodies', 'ambiguous',
        )}
        self.assertEqual(
            '6608221665380db054289015172839b8157f453ab74b98cc881f570be817cd1d',
            digest(payload),
        )

    def test_selected_intervals_keep_ordered_pieces_and_the_unselected_gap(self):
        from tests.test_corner_brace_canonical_terminal import selected_part
        geometry, supports = carrier_geometry()
        body, = geometry.bodies
        geometry = replace(geometry, bodies=(selected_part(body, 0.0, 400.0, 'A'),
                                             selected_part(body, 600.0, 1500.0, 'B')))
        finite = core._canonical_finite_bodies(geometry, supports, TOLERANCES)
        self.assertEqual((
            'GEOMETRY:00000000',
            'FINITE:00000001:00000000', 'FINITE:00000001:00000001', 'FINITE:00000001:00000002',
            'FINITE:00000002:00000000', 'FINITE:00000002:00000001', 'FINITE:00000002:00000002',
            'GEOMETRY:00000003',
        ), tuple(piece.id for piece in finite.pieces))
        gaps = {'FINITE:00000001:00000001', 'FINITE:00000002:00000001'}
        self.assertEqual({((400.0, 0.0), (600.0, 0.0)),
                          ((400.0, 300.0), (600.0, 300.0))},
                         {source.line for source in finite.sources if source.id in gaps})
        self.assertTrue(gaps.isdisjoint(fragment.id for body in finite.bodies for fragment in body.fragments))
        self.assertEqual((1, 1), tuple(len(cuts) for _, cuts in finite.terminal_cuts))

    def test_all_window_evidence_stays_even_with_one_active_body(self):
        _group, geometry, bundle = _alternative_fixture()
        full = core._canonical_finite_bodies(
            geometry, bundle.supports, TOLERANCES, bundle=bundle,
        )
        self.assertEqual(
            '3ce0d00c83f4f38bba2917ce97dabeada02d0e2ae164bfcb33ccacd8e8f0be60',
            digest(finite_payload(full)),
        )
        winner = geometry.bodies[0].signature
        active = core._canonical_finite_bodies(
            geometry, bundle.supports, TOLERANCES, bundle=bundle,
            active_signatures=(winner,),
        )
        self.assertEqual(finite_payload(full), finite_payload(active))
        self.assertEqual(2, len(active.bodies))
        self.assertEqual((winner,), tuple(body.signature for body in active.active_bodies))
        self.assertEqual(2, len(active.terminal_cuts))
        self.assertTrue(all(cuts for _, cuts in active.terminal_cuts))
        empty = core._canonical_finite_bodies(
            geometry, bundle.supports, TOLERANCES, bundle=bundle, active_signatures=(),
        )
        self.assertEqual((), empty.active_bodies)
        self.assertEqual(finite_payload(full), finite_payload(empty))

    def test_cheap_adapter_runs_real_cuts_and_never_a_heavy_kernel(self):
        geometry, supports = carrier_geometry()
        with ExitStack() as stack:
            forbidden = []
            for module, name in (
                (ownership, 'classify_corner_brace_end_plates'),
                (ownership, 'build_finite_source_graph'),
                (ownership, 'anchor_end_plate_outlines'),
                (plate_geometry, 'build_finite_source_graph'),
                (plate_geometry, '_simple_polygon'),
            ):
                forbidden.append(stack.enter_context(patch.object(
                    module, name, side_effect=AssertionError('heavy kernel forbidden'),
                )))
            cuts = stack.enter_context(patch.object(
                core, '_canonical_terminal_cuts', wraps=core._canonical_terminal_cuts,
            ))
            result = core._canonical_finite_bodies(geometry, supports, TOLERANCES)
        self.assertEqual(1, cuts.call_count)
        self.assertEqual(2, len(result.terminal_cuts[0][1]))
        self.assertTrue(all(call.call_count == 0 for call in forbidden))

    def test_complete_consumer_calls_original_classifier_once(self):
        _group, geometry, bundle = _alternative_fixture()
        winner = geometry.bodies[0].signature
        finite = core._canonical_finite_bodies(
            geometry, bundle.supports, TOLERANCES, bundle=bundle,
            active_signatures=(winner,),
        )
        with patch.object(ownership, 'classify_corner_brace_end_plates',
                          wraps=ownership.classify_corner_brace_end_plates) as classify:
            full = core._canonical_finite_ownership(
                geometry, bundle.supports, TOLERANCES, bundle=bundle,
                active_signatures=(winner,),
            )
        classify.assert_called_once_with(
            geometry.root_key, geometry.source_handles, finite.sources, finite.active_bodies,
        )
        self.assertEqual(finite_payload(finite), finite_payload(full))
        self.assertEqual((winner,), tuple(body.signature for body in full.selected_bodies))

    def test_missing_or_foreign_finite_and_scope_witnesses_reject(self):
        _group, geometry, bundle = _alternative_fixture()
        bad_inputs = (
            (replace(geometry, sources=()), bundle.supports, bundle),
            (replace(geometry, root_key='corner_brace:FOREIGN'), bundle.supports, bundle),
            (replace(geometry, source_handles=('FOREIGN',)), bundle.supports, bundle),
            (geometry, bundle.supports[::-1], bundle),
            # The finite adapter grants no authority and gates on geometry
            # scope only (`geometry_proved`); the combined `proved` flag also
            # covers adoption/elevation and is enforced by later gates. An
            # unproved geometry scope is therefore the bundle that must reject.
            (geometry, bundle.supports, replace(bundle, proof=replace(
                bundle.proof, proved=False, geometry_reasons=('geometry_scope_unproved',)))),
        )
        for changed, supports, source in bad_inputs:
            with self.subTest(changed=changed.root_key, handles=changed.source_handles), \
                    self.assertRaises(AssertionError):
                core._canonical_finite_bodies(changed, supports, TOLERANCES, bundle=source)
        # A selected line beyond any actual finite carrier cannot gain a witness.
        body = geometry.bodies[0]
        track = body.rail_tracks[0]
        fragment = replace(track.fragments[0], line=((-10000.0, 0.0), (-9000.0, 0.0)))
        foreign = replace(body, rail_tracks=(replace(track, fragments=(fragment,)), *body.rail_tracks[1:]))
        with self.assertRaisesRegex(AssertionError, 'unique finite source mapping'):
            core._canonical_finite_bodies(
                replace(geometry, bodies=(foreign,)), bundle.supports, TOLERANCES, bundle=bundle,
            )

    def test_unknown_and_duplicate_active_ids_cannot_filter_the_body_ledger(self):
        geometry, supports = carrier_geometry()
        signature = geometry.bodies[0].signature
        for signatures in (('foreign',), (signature, signature)):
            with self.subTest(signatures=signatures), self.assertRaisesRegex(
                    AssertionError, 'admitted root ledger'):
                core._canonical_finite_bodies(
                    geometry, supports, TOLERANCES, active_signatures=signatures,
                )

    def test_missing_atomic_coverage_cannot_become_a_finite_source(self):
        _group, geometry, bundle = _alternative_fixture()
        supports = (replace(bundle.supports[0], atoms=()), *bundle.supports[1:])
        with self.assertRaisesRegex(AssertionError, 'Incomplete finite source trace'):
            core._canonical_finite_bodies(
                geometry, supports, TOLERANCES, bundle=replace(bundle, supports=supports),
            )

    def test_foreign_or_closed_live_root_evidence_cannot_authorize_the_adapter(self):
        from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
        from dxf_import.corner_brace_support_audit import _CornerBraceSupportEvidence
        from tests.test_corner_brace_support_audit import bundle_for
        from tests.test_corner_brace_tolerant_activation import prepare
        from tests.test_corner_brace_tolerant_support import sources
        group, contexts, _ = sources(CARRIERS)
        prepare(group, contexts)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            bundle = bundle_for(group, contexts, owner)
            geometry = core._build_canonical_geometry(
                bundle.root_key, bundle.source_handles, bundle.supports, TOLERANCES,
            )
            evidence = _CornerBraceSupportEvidence(owner, group.key)
            evidence.register(bundle, group)
            finite = core._canonical_finite_bodies(
                geometry, bundle.supports, TOLERANCES, bundle=bundle,
                _support_evidence=evidence,
            )
            self.assertTrue(finite.terminal_cuts)
            with _CornerBraceReplayOperation(source_fingerprint='F') as foreign:
                other_bundle = bundle_for(group, contexts, foreign)
                other_evidence = _CornerBraceSupportEvidence(foreign, group.key)
                other_evidence.register(other_bundle, group)
                with self.assertRaisesRegex(AssertionError, 'bundle does not match'):
                    core._canonical_finite_bodies(
                        geometry, bundle.supports, TOLERANCES, bundle=bundle,
                        _support_evidence=other_evidence,
                    )
        with self.assertRaisesRegex(AssertionError, 'bundle does not match'):
            core._canonical_finite_bodies(
                geometry, bundle.supports, TOLERANCES, bundle=bundle,
                _support_evidence=evidence,
            )

    def test_finite_cut_errors_propagate_without_fake_empty_evidence(self):
        geometry, supports = carrier_geometry()
        with patch.object(core, '_canonical_terminal_cuts', side_effect=LookupError('cut witness failed')), \
                patch.object(ownership, 'classify_corner_brace_end_plates',
                             side_effect=AssertionError('heavy kernel forbidden')):
            with self.assertRaisesRegex(LookupError, 'cut witness failed'):
                core._canonical_finite_bodies(geometry, supports, TOLERANCES)


if __name__ == '__main__':
    unittest.main()
