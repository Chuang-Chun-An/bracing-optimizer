"""The all-root counterfactual must not accidentally consume the formal route."""
import unittest
from unittest.mock import Mock, patch

import dxf_import.corner_brace_recognition as core
from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from tests.test_corner_brace_route_activation import group_context, T


class CanonicalOracleRouteIsolationTests(unittest.TestCase):
    def test_isolated_consolidation_reaches_the_oracle_observer_and_restores_dispatch(self):
        from tests.corner_brace_diagnostic_oracle import _oracle_candidate_dispatch
        original = _CornerBraceRecognitionOperation.deduplicate
        callback = Mock(return_value=(['isolated'], ['message']))
        events = []
        with _oracle_candidate_dispatch(Mock(), deduplicate=callback):
            operation = _CornerBraceRecognitionOperation(None, None)
            self.assertEqual((['isolated'], ['message']),
                operation.deduplicate(('candidate',), T, elevation_context='context', _events=events))
            callback.assert_called_once_with(('candidate',), 'corner_brace', T,
                elevation_context='context', _corner_events=events)
        self.assertIs(original, _CornerBraceRecognitionOperation.deduplicate)

    def test_isolated_consolidation_error_never_runs_generic_or_formal_dedup(self):
        from tests.corner_brace_diagnostic_oracle import _oracle_candidate_dispatch
        original = _CornerBraceRecognitionOperation.deduplicate
        with self.assertRaisesRegex(RuntimeError, 'oracle observer failed'):
            with _oracle_candidate_dispatch(Mock(), deduplicate=Mock(side_effect=RuntimeError('oracle observer failed'))):
                _CornerBraceRecognitionOperation(None, None).deduplicate((), T)
        self.assertIs(original, _CornerBraceRecognitionOperation.deduplicate)

    def test_oracle_dispatch_is_scoped_and_formal_route_is_restored(self):
        from tests.corner_brace_diagnostic_oracle import _oracle_candidate_dispatch
        group, contexts = group_context()
        expected = ([], [])
        callback = Mock(return_value=expected)
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner, \
             _CornerBraceRecognitionOperation(owner, contexts) as operation:
            with _oracle_candidate_dispatch(callback), \
                 patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('formal route in isolated oracle')) as blocked:
                self.assertIs(expected, operation.candidates(group, T))
                self.assertEqual(0, blocked.call_count)
                self.assertEqual(1, callback.call_count)
                self.assertEqual((), operation.canonical)
            with patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as actual:
                operation.candidates(group, T)
                self.assertEqual(1, actual.call_count)
                self.assertEqual('canonical', operation.canonical[0].route)

    def test_oracle_error_is_not_replaced_by_formal_or_legacy_success(self):
        from tests.corner_brace_diagnostic_oracle import _oracle_candidate_dispatch
        group, contexts = group_context()
        original = _CornerBraceRecognitionOperation.candidates
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner, \
             _CornerBraceRecognitionOperation(owner, contexts) as operation:
            with self.assertRaisesRegex(ValueError, 'oracle computation failure'):
                with _oracle_candidate_dispatch(Mock(side_effect=ValueError('oracle computation failure'))), \
                     patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('formal retry forbidden')) as blocked:
                    operation.candidates(group, T)
            self.assertEqual(0, blocked.call_count)
            self.assertIs(original, _CornerBraceRecognitionOperation.candidates)
            self.assertTrue(owner.active)


if __name__ == '__main__':
    unittest.main()
