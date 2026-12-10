"""Structural facts are root-local; every use still requires a live grant."""
from dataclasses import replace
from fractions import Fraction
import math
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_support_audit as audit
import dxf_import.corner_brace_visible_support as supports
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_scope import _produce_tolerant_corner_brace_scope
from dxf_import.corner_brace_tolerant_support import _TolerantSupportBundle, _tolerant_bundle_valid
from tests.test_corner_brace_tolerant_activation import prepare
from tests.test_corner_brace_tolerant_gate1 import styled_group
from tests.test_corner_brace_tolerant_support import sources


def bundle_for(group, contexts, owner):
    proof, projection, reasons = _produce_tolerant_corner_brace_scope(
        group, contexts, owner=owner, epsilon_mm=Fraction('1e-10'))
    if reasons:
        raise AssertionError(reasons)
    return _TolerantSupportBundle(proof, projection)


class SupportCertificateAuditTests(unittest.TestCase):
    def test_matches_full_validator_and_never_calls_projection_or_union_producer(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            bundle = bundle_for(group, contexts, owner)
            self.assertTrue(_tolerant_bundle_valid(bundle))
            with patch.object(supports, '_project_tolerant_supports', side_effect=AssertionError('projection rerun')), \
                    patch.object(supports, '_union_supports', side_effect=AssertionError('union rerun')):
                self.assertTrue(audit._audit_tolerant_support(bundle, group))

    def test_raw_bits_atoms_endpoints_relations_rank_aliases_styles_and_scope_tampering(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            bundle = bundle_for(group, contexts, owner)
            p = bundle.projection
            raw = p.raw[0]
            changed = replace(raw, line=((math.nextafter(raw.line[0][0], math.inf), raw.line[0][1]), raw.line[1]))
            first = p.exact_supports[0]
            alias = p.direct_aliases[0]
            bad = [
                replace(bundle, projection=replace(p, raw=(changed, *p.raw[1:]))),
                replace(bundle, projection=replace(p, exact_supports=(replace(first, atoms=()), *p.exact_supports[1:]))),
                replace(bundle, projection=replace(p, exact_supports=(replace(first, endpoint_coverage=()), *p.exact_supports[1:]))),
                replace(bundle, projection=replace(p, representative_indices=p.representative_indices[::-1])),
                replace(bundle, projection=replace(p, direct_aliases=(replace(alias, eligible_representatives=(999,)), *p.direct_aliases[1:]))),
                replace(bundle, projection=replace(p, raw_projections=p.raw_projections[:-1])),
                replace(bundle, proof=replace(bundle.proof, groups=())),
                replace(bundle, proof=replace(bundle.proof, common_styles=())),
                replace(bundle, proof=replace(bundle.proof, context=replace(contexts[0], authority='unknown'))),
            ]
            for number, corrupt in enumerate(bad):
                with self.subTest(corruption=number):
                    self.assertFalse(audit._audit_tolerant_support(corrupt, group))

    def test_duplicate_relations_and_signed_zero_are_original_source_facts(self):
        group, contexts, _ = sources((((-0., 0.), (1000., 0.)), ((1000., 0.), (0., 0.)),
                                      ((0., 300.), (1000., 300.))))
        prepare(group, contexts)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            bundle = bundle_for(group, contexts, owner)
            self.assertTrue(audit._audit_tolerant_support(bundle, group))
            p = bundle.projection
            changed = replace(p.raw[0], line=((0., 0.), p.raw[0].line[1]))
            self.assertFalse(audit._audit_tolerant_support(replace(bundle,
                projection=replace(p, raw=(changed, *p.raw[1:]))), group))
            i = next(i for i, s in enumerate(p.exact_supports) if s.relations)
            exact = tuple(replace(s, relations=()) if j == i else s for j, s in enumerate(p.exact_supports))
            self.assertFalse(audit._audit_tolerant_support(replace(bundle,
                projection=replace(p, exact_supports=exact)), group))

    def test_any_positive_gap_remains_local_after_world_rounding(self):
        local = (((0., 0.), (50., 0.)), ((math.nextafter(50., math.inf), 0.), (100., 0.)),
                 ((0., 300.), (100., 300.)))
        counts = []
        for shift in (100000., 0.):
            lines = tuple(tuple((p[0]+shift, p[1]) for p in line) for line in local)
            group, contexts, _ = sources(lines)
            prepare(group, contexts)
            with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
                bundle = bundle_for(group, contexts, owner)
                self.assertTrue(audit._audit_tolerant_support(bundle, group))
                counts.append(len(bundle.supports))
        self.assertEqual([2, 3], counts)


class RootSupportEvidenceOwnerTests(unittest.TestCase):
    def test_unchanged_exact_bundle_keeps_its_namespace_with_one_current_root_audit(self):
        from dxf_import.recognition import _corner_brace_visible_support_from_group
        group, contexts, _ = sources((((0., 0.), (1000., 0.)), ((0., 300.), (1000., 300.))))
        prepare(group, contexts)
        exact, reasons = _corner_brace_visible_support_from_group(group, contexts)
        self.assertFalse(reasons)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            certificate = bundle_for(group, contexts, owner)
            holder = audit._CornerBraceSupportEvidence(owner, group.key)
            with patch.object(audit, '_audit_tolerant_support', wraps=audit._audit_tolerant_support) as check:
                holder.register(certificate, group, _canonical_bundle=exact)
                self.assertTrue(holder.valid_for(exact, context=contexts[0], operation=owner.token))
                self.assertTrue(holder.valid_for(certificate))
                self.assertIs(holder._facts.bundle, exact)
                self.assertIs(holder._facts.certificate, certificate)
                self.assertEqual(1, check.call_count)
                self.assertFalse(holder.valid_for(replace(exact)))
            # Dependency identity changes after a checked fact, so it cannot
            # survive even removal of the observer used during registration.
            self.assertFalse(holder.valid_for(exact))

    def test_audit_once_strong_actual_references_and_live_checks_each_use(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                patch.object(supports, '_project_tolerant_supports', wraps=supports._project_tolerant_supports) as producer, \
                patch.object(audit, '_audit_tolerant_support', wraps=audit._audit_tolerant_support) as check:
            bundle = bundle_for(group, contexts, owner)
            holder = audit._CornerBraceSupportEvidence(owner, group.key)
            holder.register(bundle, group)
            for _ in range(4):
                self.assertTrue(holder.valid_for(bundle, context=contexts[0], operation=owner.token, source_fingerprint='F'))
            self.assertEqual(1, producer.call_count)
            self.assertEqual(1, check.call_count)
            self.assertIs(holder._facts.bundle, bundle)
            self.assertFalse(holder.valid_for(replace(bundle)))
            self.assertFalse(holder.valid_for(bundle, context=replace(contexts[0])))
            self.assertFalse(holder.valid_for(bundle, operation=object()))
            self.assertFalse(holder.valid_for(bundle, source_fingerprint='OTHER'))
            holder.close()
            self.assertIsNone(holder._facts)
            self.assertIsNone(holder._owner)
            self.assertFalse(holder.valid_for(bundle))

    def test_foreign_root_owner_and_closed_owner_do_not_authorize(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            bundle = bundle_for(group, contexts, owner)
            with _CornerBraceReplayOperation(source_fingerprint='F') as foreign:
                holder = audit._CornerBraceSupportEvidence(foreign, group.key)
                with self.assertRaises(AssertionError):
                    holder.register(bundle, group)
            holder = audit._CornerBraceSupportEvidence(owner, 'corner_brace:OTHER')
            with self.assertRaises(AssertionError):
                holder.register(bundle, group)
            holder = audit._CornerBraceSupportEvidence(owner, group.key)
            holder.register(bundle, group)
        self.assertFalse(holder.valid_for(bundle))
        with self.assertRaises(ValueError):
            audit._CornerBraceSupportEvidence(owner, group.key)

    def test_dependency_drift_and_fingerprint_drift_fail_closed(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            bundle = bundle_for(group, contexts, owner)
            holder = audit._CornerBraceSupportEvidence(owner, group.key)
            holder.register(bundle, group)
            with patch.object(supports, '_match_finite_support', return_value=True):
                self.assertFalse(holder.valid_for(bundle))
            owner._source_fingerprint = 'OTHER'
            self.assertFalse(holder.valid_for(bundle))

    def test_audit_error_never_stores_success_and_replacement_never_reuses_it(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            bundle = bundle_for(group, contexts, owner)
            holder = audit._CornerBraceSupportEvidence(owner, group.key)
            with patch.object(audit, '_audit_tolerant_support', side_effect=LookupError('audit failure')):
                with self.assertRaisesRegex(LookupError, 'audit failure'):
                    holder.register(bundle, group)
            self.assertIsNone(holder._facts)
            holder.register(bundle, group)
            with self.assertRaises(RuntimeError):
                holder.register(replace(bundle), group)

    def test_unknown_and_mutable_input_never_become_checked_facts(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            holder = audit._CornerBraceSupportEvidence(owner, group.key)
            self.assertFalse(holder.valid_for(object()))
            with self.assertRaises(AssertionError):
                holder.register(object(), group)
            bundle = bundle_for(group, contexts, owner)
            mutable = replace(bundle.projection)
            self.assertFalse(_tolerant_bundle_valid(bundle, _support_evidence=lambda *args: True))
            object.__setattr__(mutable, 'raw', list(mutable.raw))
            with self.assertRaises(TypeError):
                holder.register(replace(bundle, projection=mutable), group)


class SupportEvidenceConsumerIntegrationTests(unittest.TestCase):
    def test_operation_exception_clears_registered_facts_and_next_operation_is_independent(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation, _CornerBraceCanonicalFailure
        from dxf_import.models import GeometryTolerances
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            operation = _CornerBraceRecognitionOperation(owner, contexts)
            with self.assertRaisesRegex(_CornerBraceCanonicalFailure, 'downstream fault'):
                with operation:
                    operation.candidates(group, GeometryTolerances())
                    holder = operation._support_evidence[group.key]
                    bundle = operation.canonical[0].bundle
                    raise LookupError('downstream fault')
            self.assertFalse(holder.valid_for(bundle))
            self.assertIsNone(holder._facts)
            self.assertFalse(operation._support_evidence)
        with _CornerBraceReplayOperation(source_fingerprint='F') as next_owner:
            with _CornerBraceRecognitionOperation(next_owner, contexts) as second:
                second.candidates(group, GeometryTolerances())
                actual = second._support_evidence[group.key]
                self.assertFalse(actual.valid_for(bundle))
                self.assertIsNot(actual, holder)
                self.assertIsNot(actual._facts.bundle, bundle)

    def test_dependency_drift_after_registration_aborts_active_consumption(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation, _CornerBraceCanonicalFailure
        from dxf_import.models import GeometryTolerances
        from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate
        group, contexts = prepare(*styled_group())
        roles = {'corner_brace': [],
            'waler': [_member_candidate((-100., -1000.), (-100., 1300.), handle='W')],
            'strut': [_member_candidate((900., -1000.), (900., 1300.), handle='S')]}
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            operation = _CornerBraceRecognitionOperation(owner, contexts)
            with self.assertRaises(_CornerBraceCanonicalFailure):
                with operation:
                    operation.candidates(group, GeometryTolerances())
                    holder = operation._support_evidence[group.key]
                    with patch.object(supports, '_match_finite_support', return_value=True):
                        operation.activate_deferred_roots(roles, GeometryTolerances())
            self.assertFalse(operation._support_evidence)
            self.assertIsNone(holder._facts)

    def test_live_operation_reuses_projection_through_selection_ownership_and_diagnostics(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        from dxf_import.models import GeometryTolerances
        import dxf_import.recognition as rec
        from tests.test_corner_brace_body_selection_activation import _body_lines
        from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate
        lines = (*_body_lines(plate=False), ((100., 5e-11), (1500., 5e-11)))
        group, contexts, _ = sources(lines)
        prepare(group, contexts)
        tolerances = GeometryTolerances()
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                patch.object(supports, '_project_tolerant_supports', wraps=supports._project_tolerant_supports) as producer, \
                patch.object(audit, '_audit_tolerant_support', wraps=audit._audit_tolerant_support) as check:
            with _CornerBraceRecognitionOperation(owner, contexts) as operation:
                candidates, _ = operation.candidates(group, tolerances)
                roles = {'corner_brace': candidates,
                    'waler': [_member_candidate((-200., -1000.), (-200., 1300.), handle='W')],
                    'strut': [_member_candidate((1800., -1000.), (1800., 1300.), handle='S')]}
                operation.activate_deferred_roots(roles, tolerances)
                route, = operation.canonical
                self.assertTrue(route.views)
                self.assertTrue(route.body_ranking.usable)
                holder = operation._support_evidence[group.key]
                view = route.views[0]
                with rec._corner_brace_root_provenance_checks(operation=owner.token,
                        _support_evidence=holder) as root_check:
                    self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=root_check))
                    self.assertFalse(rec._corner_brace_body_provenance_valid(
                        replace(view, operation=object()), _root_check=root_check))
                    self.assertFalse(rec._corner_brace_body_provenance_valid(
                        replace(view, context=replace(view.context, activity='pending')), _root_check=root_check))
                    self.assertFalse(rec._corner_brace_body_provenance_valid(
                        replace(view, body=replace(view.body, selected_track_ids=('MISSING', 'OTHER'))),
                        _root_check=root_check))
                    bad_comp = replace(view.computation, pieces=view.computation.pieces[:-1])
                    self.assertFalse(rec._corner_brace_body_provenance_valid(
                        replace(view, computation=bad_comp), _root_check=root_check))
                    terminal_cuts = dict(view.computation.terminal_cuts)
                    registered = terminal_cuts[view.body.signature]
                    self.assertTrue(registered)
                    terminal_cuts[view.body.signature] = (
                        replace(registered[0], carrier_id='FORGED'), *registered[1:])
                    corrupt_cuts = replace(view.computation, terminal_cuts=tuple(terminal_cuts.items()))
                    self.assertFalse(rec._corner_brace_body_provenance_valid(
                        replace(view, computation=corrupt_cuts), _root_check=root_check))
                self.assertEqual(1, producer.call_count)
                self.assertEqual(1, check.call_count)
            self.assertFalse(holder.valid_for(view.bundle))
            self.assertIsNone(holder._facts)
            self.assertFalse(operation._support_evidence)

    def test_corrupt_audit_aborts_and_expires_root_owner_without_legacy_retry(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation, _CornerBraceCanonicalFailure
        from dxf_import.models import GeometryTolerances
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            operation = _CornerBraceRecognitionOperation(owner, contexts)
            with self.assertRaisesRegex(_CornerBraceCanonicalFailure, 'certificate audit'), \
                    patch.object(audit, '_audit_tolerant_support', return_value=False), \
                    patch('dxf_import.recognition._corner_brace_candidates_from_group',
                          side_effect=AssertionError('legacy retry forbidden')):
                with operation:
                    operation.candidates(group, GeometryTolerances())
            self.assertFalse(operation._support_evidence)
            self.assertFalse(operation._roots)


if __name__ == '__main__':
    unittest.main()
