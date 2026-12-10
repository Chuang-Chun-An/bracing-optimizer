"""The canonical observer consumes events, never its temporary boundaries."""
from copy import deepcopy
from dataclasses import asdict, replace
from types import SimpleNamespace
import math
import unittest
from unittest.mock import patch

import dxf_import.recognition as rec
from dxf_import.models import GeometryTolerances
from dxf_import.corner_brace_diagnostics import _isolate_canonical_corner_candidates
from tests.test_corner_brace_diagnostic_producer import unresolved

T = GeometryTolerances()
LINES = tuple(((float(x), -100.), (float(x), 100.)) for x in range(64))


def inputs():
    originals, _ = unresolved()
    base = originals[0]
    return tuple(replace(base, handles=set(base.handles), entity_types=set(base.entity_types),
        source_keys=set(base.source_keys), warnings=list(base.warnings), block_instances=list(base.block_instances),
        confidence=.95-index*.01, boundary_lines=LINES[:count]) for index, count in enumerate((16, 32, 64)))


def full_events(values, context=None):
    events = []
    pool, messages = rec._deduplicate_candidates(values, 'corner_brace', T, context, _corner_events=events)
    return tuple(events), pool, messages


class DiagnosticObservationProjectionTests(unittest.TestCase):
    def test_events_only_uses_same_decisions_and_returns_no_candidate_pool(self):
        values = inputs()
        expected, pool, messages = full_events(deepcopy(values))
        actual = rec._corner_brace_consolidation_observation(deepcopy(values), T)
        self.assertEqual(expected, actual)
        self.assertEqual(2, len(actual))
        self.assertEqual(1, len(pool))
        self.assertEqual(LINES, pool[0].boundary_lines)
        self.assertEqual([], messages)
        self.assertTrue(all(type(e).__name__ == '_CornerBraceConsolidationEvent' for e in actual))

    def test_safe_observation_does_not_execute_discarded_boundary_predicates(self):
        values = inputs()
        expected, _, _ = full_events(deepcopy(values))
        with patch.object(rec, '_same_line', side_effect=AssertionError('Discarded boundary output')):
            actual = rec._corner_brace_consolidation_observation(deepcopy(values), T)
            self.assertEqual(expected, actual)
            with self.assertRaisesRegex(AssertionError, 'Discarded boundary'):
                full_events(deepcopy(values))

    def test_live_canonical_candidates_and_all_their_evidence_remain_exact(self):
        values = inputs()
        before = tuple(asdict(c) for c in values)
        expected, _, _ = full_events(deepcopy(values))
        events = []
        kept, messages = _isolate_canonical_corner_candidates(values, T,
            scope_identity=('fixture-fingerprint', 'explicit-root', 'auto-only'), _events=events)
        self.assertEqual(before, tuple(asdict(c) for c in values))
        self.assertEqual(list(values), kept)
        self.assertEqual([], messages)
        self.assertEqual(expected, tuple(events))

    def test_unknown_boundary_dependent_context_retains_original_projection(self):
        class Context:
            def __init__(self): self.seen = []
            def identity(self, role, member): return 'explicit-fixture-owner'
            def can_deduplicate(self, role, first, second):
                pair = (len(first.boundary_lines), len(second.boundary_lines))
                self.seen.append(pair)
                return pair[0] >= pair[1]//2
        values = inputs();first, second = Context(), Context()
        expected, _, _ = full_events(deepcopy(values), first)
        actual = rec._corner_brace_consolidation_observation(deepcopy(values), T, elevation_context=second)
        self.assertEqual(expected, actual)
        self.assertEqual(first.seen, second.seen)
        self.assertIn((32, 64), second.seen)

    def test_unknown_candidate_type_and_nonfinite_boundary_bypass_omission(self):
        values = inputs()
        variants = (tuple(SimpleNamespace(**vars(c)) for c in deepcopy(values)),
                    tuple(replace(c, boundary_lines=(*c.boundary_lines, ((0., 0.), (math.inf, 0.)))) for c in values))
        original = rec._same_line
        for variant in variants:
            with self.subTest(kind=type(variant[0]).__name__):
                expected, _, _ = full_events(deepcopy(variant))
                with patch.object(rec, '_same_line', wraps=original) as predicate:
                    actual = rec._corner_brace_consolidation_observation(deepcopy(variant), T)
                self.assertEqual(expected, actual)
                self.assertGreater(predicate.call_count, 0)

    def test_unknown_invalid_boundary_does_not_hide_original_error(self):
        values = inputs()
        invalid = (values[0], replace(values[1], boundary_lines=(None,)))
        with self.assertRaises(TypeError):
            full_events(deepcopy(invalid))
        with self.assertRaises(TypeError):
            rec._corner_brace_consolidation_observation(deepcopy(invalid), T)


if __name__ == '__main__':
    unittest.main()
