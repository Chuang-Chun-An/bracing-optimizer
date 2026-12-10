"""The cross-route proof helper must retain finite coverage and provenance."""
from dataclasses import replace
import copy
import unittest
from contextlib import ExitStack
from unittest.mock import patch

from dxf_import.corner_brace_visible_support import _exact_interval
from tests import test_dxf_corner_brace_end_plate_ownership as fixtures


class WorkflowPhysicalOwnershipComparisonTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.OwnershipWorkflowTests(); self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.workflow = self.fixture.workflow()
        self.record, = tuple(d for d in self.workflow.world_result.entity_debug
            if d.status == 'end_plate_ownership' and d.handle == self.fixture.handle)

    def admitted_body(self):
        admission, = tuple(item for item in self.workflow.world_result._corner_brace_admission_evidence
            if item.admitted)
        body, = tuple(body for body in self.workflow.world_result.corner_brace_body_evidence
            if body.signature == admission.body_signature)
        return body

    def changed_body(self, body):
        other = copy.copy(self.workflow)
        other.world_result = replace(other.world_result, corner_brace_body_evidence=tuple(
            body if original.signature == body.signature else original
            for original in other.world_result.corner_brace_body_evidence))
        self.assertEqual(5, len(other.world_result.corner_brace_body_evidence))
        return other

    def test_raw_and_piece_namespaces_compare_full_same_physical_proof(self):
        import json
        state = self.workflow.serialize_review_state(layer_roles=self.fixture.roles)
        other = self.fixture.workflow(json.loads(json.dumps(state)))
        self.assertEqual(self.fixture.evidence(self.workflow), self.fixture.evidence(other))
        self.assertEqual(self.fixture.physical_bodies(self.workflow), self.fixture.physical_bodies(other))
        proof = self.fixture.physical_bodies(self.workflow)
        self.assertEqual(5, len(proof['bodies']))
        self.assertEqual((1, 4), (sum(a['admitted'] for a in proof['admissions']),
            sum(not a['admitted'] for a in proof['admissions'])))
        self.assertEqual(1, len(proof['ownership_participants']))

    def test_staged_source_core_resume_preserves_all_candidate_and_ownership_evidence(self):
        import json
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
        with ExitStack() as stack:
            stack.enter_context(patch.object(Operation, 'candidates', Operation._stage_source_candidates))
            for target in (
                'dxf_import.importer._corner_brace_candidates_from_group',
                'dxf_import.recognition._corner_brace_candidates_from_group',
                'dxf_import.recognition.build_corner_brace_body_hypotheses',
                'dxf_import.recognition.classify_corner_brace_end_plates',
                'dxf_import.recognition._refine_corner_brace_axis_intersections_legacy',
                'dxf_import.corner_brace_recognition._terminal_plates',
            ):
                stack.enter_context(patch(target, side_effect=AssertionError('Old algorithm called: ' + target)))
            fresh = self.fixture.workflow()
            state = fresh.serialize_review_state(layer_roles=self.fixture.roles)
            resumed = self.fixture.workflow(json.loads(json.dumps(state)))
            self.assertEqual(self.fixture.evidence(fresh), self.fixture.evidence(resumed))
            proof = self.fixture.physical_bodies(fresh)
            self.assertEqual(proof, self.fixture.physical_bodies(resumed))
            self.assertEqual(5, len(proof['bodies']))
            self.assertEqual((1, 4), (sum(a['admitted'] for a in proof['admissions']),
                sum(not a['admitted'] for a in proof['admissions'])))
            self.assertEqual(1, len(proof['ownership_participants']))

    def test_unknown_source_id_is_not_removed_from_comparison(self):
        context, _ = self.fixture.comparison.context(self.workflow, self.record)
        with self.assertRaisesRegex(AssertionError, 'Unknown finite source'):
            context.walk({'line': ((0., 0.), (1., 0.)), 'segment_ids': ('UNKNOWN',)})

    def test_missing_finite_coverage_is_rejected(self):
        context, _ = self.fixture.comparison.context(self.workflow, self.record)
        with self.assertRaisesRegex(AssertionError, 'finite raw coverage'):
            context.source_reference(((0., 0.), (10000., 0.)), 'edge')

    def test_short_source_id_cannot_claim_whole_carrier_authority(self):
        context, _ = self.fixture.comparison.context(self.workflow, self.record)
        available = tuple((identifier, source) for identifier, source in context.sources.items()
            if _exact_interval(source['line'])[0] == _exact_interval(((-350., 50.), (-350., 150.)))[0])
        short = tuple((i,s) for i,s in available if _exact_interval(s['line'])[1:] == (50,150))
        self.assertTrue(short)
        for identifier, source in short:
            reference = context.source_reference(identifier, 'edge', {'line': ((-350., 0.), (-350., 300.))})
            self.assertEqual(('50','150'), tuple(map(str, context.table[reference['source_ref']]['finite_interval'])))

    def test_changed_measurement_is_not_a_namespace_equivalence(self):
        body = self.admitted_body()
        other = self.changed_body(replace(body, rail_separation_mm=body.rail_separation_mm+1))
        self.assertNotEqual(self.fixture.physical_bodies(self.workflow), self.fixture.physical_bodies(other))

    def test_rejected_body_measurement_is_still_compared(self):
        rejected = tuple(a.body_signature for a in self.workflow.world_result._corner_brace_admission_evidence
            if not a.admitted)
        self.assertEqual(4, len(rejected))
        for body in self.workflow.world_result.corner_brace_body_evidence:
            if body.signature in rejected:
                with self.subTest(body=body.signature):
                    other = self.changed_body(replace(body, rail_separation_mm=body.rail_separation_mm+1))
                    self.assertNotEqual(self.fixture.physical_bodies(self.workflow), self.fixture.physical_bodies(other))

    def test_missing_rejected_body_is_not_ignored(self):
        rejected = next(a for a in self.workflow.world_result._corner_brace_admission_evidence if not a.admitted)
        other = copy.copy(self.workflow)
        other.world_result = replace(other.world_result, corner_brace_body_evidence=tuple(
            b for b in other.world_result.corner_brace_body_evidence if b.signature != rejected.body_signature))
        with self.assertRaisesRegex(AssertionError, 'Body/admission inventory mismatch'):
            self.fixture.physical_bodies(other)

    def test_rejected_admission_facts_are_still_compared(self):
        other = copy.copy(self.workflow)
        other.world_result = replace(other.world_result, _corner_brace_admission_evidence=tuple(
            a if a.admitted else replace(a, rejection_reasons=(*a.rejection_reasons, 'changed_fact'))
            for a in other.world_result._corner_brace_admission_evidence))
        self.assertNotEqual(self.fixture.physical_bodies(self.workflow), self.fixture.physical_bodies(other))

    def test_missing_original_fragment_is_rejected_even_when_a_long_line_covers_it(self):
        assessment, view = self.fixture.comparison.proofs[self.record.detail]
        self.fixture.comparison.proofs[self.record.detail] = assessment, replace(view, raw=view.raw[:-1])
        with self.assertRaises(AssertionError):
            self.fixture.evidence(self.workflow)

    def test_wrong_root_cannot_share_a_physical_proof(self):
        assessment, view = self.fixture.comparison.proofs[self.record.detail]
        self.fixture.comparison.proofs[self.record.detail] = assessment, replace(view, root_key='corner_brace:OTHER')
        with self.assertRaises(AssertionError):
            self.fixture.evidence(self.workflow)

    def test_terminal_outside_real_coverage_is_rejected(self):
        body = self.admitted_body()
        other = self.changed_body(replace(body,
            terminal_plate_evidence=(((10000., 0.), (10000., 300.)),)))
        with self.assertRaises(AssertionError):
            self.fixture.physical_bodies(other)

    def test_covered_terminal_subset_without_both_rail_contacts_is_rejected(self):
        body = self.admitted_body()
        terminal = tuple(((0., 50.), (0., 150.)) if line[0][0] == line[1][0] == 0.
                         else line for line in body.terminal_plate_evidence)
        self.assertNotEqual(body.terminal_plate_evidence, terminal)
        other = self.changed_body(replace(body, terminal_plate_evidence=terminal))
        with self.assertRaisesRegex(AssertionError, 'both actual rail contacts'):
            self.fixture.physical_bodies(other)
