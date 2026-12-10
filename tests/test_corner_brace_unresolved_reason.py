"""Unresolved root text must describe actual Body/admission evidence."""
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from tests.test_corner_brace_source_formats import source_fixture, ROLES
from tests.test_corner_brace_body_selection_activation import _activated, _body_lines


class CornerBraceUnresolvedReasonTests(unittest.TestCase):
    def recognize(self, kind):
        workflow, root, _group, _scopes = source_fixture(kind)
        with patch.object(_CornerBraceRecognitionOperation, 'candidates',
                _CornerBraceRecognitionOperation._stage_source_candidates), patch(
                'dxf_import.recognition._corner_brace_candidates_from_group',
                side_effect=AssertionError('Old recognizer must not supply this diagnostic')):
            workflow.recognize(ROLES)
        message, = tuple(m for m in workflow.world_result.messages if m.role == 'corner_brace')
        self.assertEqual('CORNER_BRACE_BODY_UNRESOLVED', message.code)
        self.assertEqual('error', message.severity)
        self.assertEqual((root.dxf.handle,), message.source_handles)
        self.assertEqual((), workflow.world_result.corner_braces)
        self.assertEqual((), workflow.world_result.corner_brace_connections)
        self.assertFalse(workflow.completion_status().can_import)
        return workflow.world_result, message

    def test_actual_zero_body_reports_zero_and_keeps_source_and_blocker(self):
        result, message = self.recognize('LINE')
        self.assertEqual((), result.corner_brace_body_evidence)
        self.assertEqual((), result._corner_brace_admission_evidence)
        self.assertTrue(result.source_geometry)
        self.assertIn('body_hypothesis_count=0;', message.message)
        self.assertIn('reason=zero_body_hypotheses.', message.message)
        self.assertNotIn('multiple_body_hypotheses', message.message)

    def test_reliable_body_without_host_does_not_claim_zero_body_or_ambiguity(self):
        result, message = self.recognize('INSERT')
        self.assertEqual(1, len(result.corner_brace_body_evidence))
        admission, = result._corner_brace_admission_evidence
        self.assertFalse(admission.admitted)
        self.assertEqual(('zero_finite_relationships',), admission.rejection_reasons)
        self.assertIn('body_hypothesis_count=1;', message.message)
        self.assertIn('reason=zero_finite_relationships.', message.message)
        self.assertNotIn('zero_body_hypotheses', message.message)
        self.assertNotIn('multiple_body_hypotheses', message.message)

    def test_actual_multiple_body_tie_remains_an_error_not_a_zero_body(self):
        with patch.object(_CornerBraceRecognitionOperation, 'candidates',
                _CornerBraceRecognitionOperation._stage_source_candidates):
            with _activated(_body_lines(second_short=12., plate=False)) as (operation, _roles, messages, _group):
                route, = operation.canonical
                self.assertGreater(len(route.deferred.geometry.bodies), 1)
                self.assertFalse(route.body_ranking.ready)
                errors = [m for m in messages if m.code == 'CORNER_BRACE_BODY_UNRESOLVED']
                self.assertTrue(errors)
                self.assertTrue(all(m.severity == 'error' for m in errors))
                self.assertTrue(all('reason=multiple_body_hypotheses.' in m.message for m in errors))


if __name__ == '__main__':
    unittest.main()
