"""Full reliable source groups, independently proved exact/near support dedup."""
from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations
import math
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_recognition import _build_canonical_geometry, _canonical_finite_ownership
from dxf_import.corner_brace_replay_trace import (
    _CornerBraceReplayOperation, _project_corner_brace_replay_trace,
    _corner_brace_replay_trace_valid, _corner_brace_replay_body_trace_valid,
)
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.corner_brace_support_audit import _CornerBraceSupportEvidence
from dxf_import.corner_brace_tolerant_support import _tolerant_support_bundle_from_group, _tolerant_bundle_valid
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_geometry_support_from_group, _corner_brace_body_provenance_view
from tests.test_corner_brace_tolerant_support import sources, exact_offset_fixture

EPS = F('1e-10')
T = GeometryTolerances()
RAILS = (((0., 0.), (1600., 0.)), ((0., 300.), (1600., 300.)))


def mixed_group(lines):
    group, contexts, _ = sources(lines)
    for index, primitive in enumerate(group.primitives):
        style = dict(primitive.scope_evidence.style)
        style.update(color=f'#{index + 1:06x}', linetype=f'RESOLVED_{index}',
                     pattern=repr((4. + index, 2.)), lineweight=0.1 + index,
                     linetype_scale=1. + index)
        primitive.scope_evidence = replace(primitive.scope_evidence, style=tuple(sorted(style.items())))
    group.scope_evidence = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
        tuple(p.scope_evidence for p in group.primitives), contexts)
    return group, contexts


class MixedStyleInputTests(unittest.TestCase):
    def check_bundle(self, lines, expected_supports):
        group, contexts = mixed_group(lines)
        before = tuple((tuple(p.points), p.scope_evidence) for p in group.primitives)
        exact, reasons = _corner_brace_geometry_support_from_group(group, contexts)
        self.assertEqual((), reasons)
        self.assertTrue(exact.proof.geometry_proved)
        self.assertFalse(exact.proof.proved)  # Product dispatch is still gated.
        self.assertEqual(1, len(exact.proof.computation_partitions))
        self.assertEqual(len(lines), len(exact.proof.partitions))
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            holder = _CornerBraceSupportEvidence(owner, group.key)
            try:
                bundle, reasons = _tolerant_support_bundle_from_group(group, contexts, owner=owner,
                    _support_evidence=holder, _canonical_bundle=exact)
                self.assertEqual((), reasons)
                if expected_supports > 1:
                    self.assertEqual((), bundle.proof.common_styles)
                self.assertEqual(expected_supports, len(bundle.supports))
                self.assertEqual(exact.raw, bundle.raw)
                self.assertEqual(len(lines), sum(len(indices) for _, indices in bundle.proof.groups))
                self.assertTrue(_tolerant_bundle_valid(bundle))
                self.assertTrue(holder.valid_for(bundle))
                for support in bundle.projection.exact_supports:
                    for atom in support.atoms:
                        for index in atom.raw_indices:
                            raw = bundle.raw[index]
                            self.assertEqual(contexts[0].root_key, raw.leaf.root_key)
                            self.assertIn(raw.leaf.instance_path[0], contexts[0].source_handles)
                            self.assertTrue(dict(raw.leaf.proofs)['style'])
                view = _project_corner_brace_replay_trace(group, contexts, operation=owner.token,
                                                         source_fingerprint=owner.source_fingerprint)
                self.assertTrue(_corner_brace_replay_trace_valid(view, operation=owner), view.issues)
                self.assertEqual(bundle.raw, view.raw)
                geometry = _build_canonical_geometry(group.key, tuple(sorted(group.handles)), bundle.supports, T)
                # Drawing attributes change neither candidates nor graph/width votes.
                plain_group, plain_contexts, _ = sources(lines)
                plain_bundle, reasons = _tolerant_support_bundle_from_group(plain_group, plain_contexts, owner=owner)
                self.assertEqual((), reasons)
                control = _build_canonical_geometry(plain_group.key, tuple(sorted(plain_group.handles)),
                                                     plain_bundle.supports, T)
                self.assertEqual(control, geometry)
                shape = tuple(s.line for s in bundle.supports)
            finally:
                holder.close()
        self.assertEqual(before, tuple((tuple(p.points), p.scope_evidence) for p in group.primitives))
        return shape

    def test_exact_reverse_covered_partial_and_adjacent_keep_all_styles_and_raw(self):
        lines = (RAILS[0], RAILS[0][::-1], ((100., 0.), (300., 0.)),
                 ((1500., 0.), (1700., 0.)), ((1700., 0.), (1800., 0.)), RAILS[1])
        supports = self.check_bundle(lines, 2)
        self.assertEqual((((0., 0.), (1800., 0.)), RAILS[1]), supports)

    def test_independent_offsets_short_support_and_genuine_gaps_remain_available(self):
        for extra in ((((100., 12.), (500., 12.)),), (((20., 40.), (23., 40.)),),
                      (((1700., 0.), (1900., 0.)),)):
            with self.subTest(extra=extra):
                self.check_bundle((*RAILS, *extra), 3)

    def test_patterned_line_is_finite_not_rendered_dashes_but_real_break_stays(self):
        self.assertEqual(RAILS, self.check_bundle(RAILS, 2))
        lines = (((0., 0.), (400., 0.)), ((600., 0.), (1600., 0.)), RAILS[1])
        self.check_bundle(lines, 3)

    def test_near_distance_below_equal_above_exact_threshold_keeps_nonmatches(self):
        for factor, count in ((F(1, 2), 1), (F(1), 1), (F(3, 2), 2)):
            member, rep = exact_offset_fixture(EPS, factor)
            with self.subTest(factor=factor):
                self.check_bundle((rep, member), count)

    def test_drift_tail_and_positive_gap_including_ulp_subnormal_do_not_join(self):
        for extra in (((100., -0.75e-10), (500., 0.75e-10)),
                      ((-2e-10, 5e-11), (500., 5e-11))):
            self.check_bundle((RAILS[0], extra), 2)
        for gap in (math.nextafter(0., math.inf), math.ulp(1.), 1e-11, 1e-10):
            with self.subTest(gap=gap):
                self.check_bundle((((-600., 0.), (0., 0.)), ((gap, 0.), (300., 0.))), 2)

    def test_reordering_reversals_and_near_chain_keep_same_geometry(self):
        lines = tuple(((0., offset), (1600., offset)) for offset in (0., 0.75e-10, 1.5e-10))
        expected = None
        for order in permutations(lines):
            for reverse in (False, True):
                current = tuple(line[::-1] if reverse else line for line in order)
                shape = self.check_bundle(current, 2)
                expected = shape if expected is None else expected
                self.assertEqual(expected, shape)

    def test_unknown_conflicting_or_foreign_source_is_not_cleared_by_dedup(self):
        for change in ({'issues': ('style_unresolved',)}, {'visible': None},
                       {'root_key': 'corner_brace:FOREIGN'}, {'proofs': ()},
                       {'style': (('color', '#123456'),)}, {'world_z': (1., 1.)}):
            group, contexts = mixed_group(RAILS)
            primitive = group.primitives[1]
            primitive.scope_evidence = replace(primitive.scope_evidence, **change)
            with self.subTest(change=change), _CornerBraceReplayOperation(source_fingerprint='F') as owner:
                self.assertIsNone(_corner_brace_geometry_support_from_group(group, contexts)[0])
                self.assertIsNone(_tolerant_support_bundle_from_group(group, contexts, owner=owner)[0])

    def test_full_group_provenance_and_body_replay_do_not_choose_first_style_partition(self):
        from dxf_import.recognition import _corner_brace_body_provenance_valid
        group, contexts = mixed_group(RAILS)
        exact, reasons = _corner_brace_geometry_support_from_group(group, contexts)
        self.assertEqual((), reasons)
        geometry = _build_canonical_geometry(group.key, tuple(sorted(group.handles)), exact.supports, T)
        computation = _canonical_finite_ownership(geometry, exact.supports, T, bundle=exact)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            trace = _project_corner_brace_replay_trace(group, contexts, operation=owner.token,
                                                       source_fingerprint=owner.source_fingerprint)
            body, = computation.bodies
            self.assertTrue(_corner_brace_replay_body_trace_valid(trace, body, operation=owner))
            view = _corner_brace_body_provenance_view(exact, computation, contexts[0], body, (),
                operation=owner.token, source_fingerprint=owner.source_fingerprint)
            self.assertTrue(_corner_brace_body_provenance_valid(view))
            self.assertNotEqual(trace.decision.partitions[0][0], view.scope_identity[1])
            from dxf_import.corner_brace_scope import _physical_source_scope_identity
            self.assertEqual(_physical_source_scope_identity(trace.raw, trace.context, trace.source_fingerprint),
                             view.scope_identity)
            with _CornerBraceReplayOperation(source_fingerprint='F') as other:
                self.assertFalse(_corner_brace_replay_trace_valid(trace, operation=other))
        self.assertFalse(_corner_brace_replay_trace_valid(trace, operation=owner))

    def test_resolved_style_validator_drift_invalidates_live_audit(self):
        group, contexts = mixed_group(RAILS)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            holder = _CornerBraceSupportEvidence(owner, group.key)
            try:
                bundle, reasons = _tolerant_support_bundle_from_group(group, contexts, owner=owner,
                                                                      _support_evidence=holder)
                self.assertEqual((), reasons)
                with patch('dxf_import.corner_brace_scope._resolved_scope_style', return_value=True):
                    self.assertFalse(holder.valid_for(bundle))
            finally:
                holder.close()
