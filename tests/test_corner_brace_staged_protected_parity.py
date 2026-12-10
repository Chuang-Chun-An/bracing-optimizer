"""Task 3.4: saved/protected facts must not change staged CornerBrace geometry.

Real Y1A through the private staged entry with every old recognizer forbidden.
Run A is fresh (auto-only); run B adds a confirmation-only record to every
CornerBrace root, which makes each root `protected` without changing any
source geometry. Body, finite Terminal cuts, Ownership, admission, unit
dispositions, members and connections must be identical. Signatures are
projected out of those comparisons and asserted separately (task 4.1): the
saved label must not change any Body/admission/formal identity.
"""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.dialog import DXFImportDialog
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_corner_brace_standalone_handoff import source_only

_SIGNATURE_KEYS = {'signature', 'body_signature'}


def _strip(value):
    """Drop authority-bearing signature identities; keep all finite geometry."""
    if isinstance(value, dict):
        return tuple(sorted((k, _strip(v)) for k, v in value.items() if k not in _SIGNATURE_KEYS))
    if isinstance(value, (list, tuple)):
        return tuple(_strip(v) for v in value)
    return value


def _projection(result):
    bodies = Counter(_strip(asdict(b)) for b in result.corner_brace_body_evidence)
    members = Counter(_strip(dict(asdict(m), id=None)) for m in result.corner_braces)
    connections = Counter(_strip(asdict(c)) for c in result.corner_brace_connections)
    dispositions = Counter((d.status, d.blocking) for d in result._corner_brace_body_dispositions)
    messages = Counter((m.code, m.severity, tuple(m.source_handles)) for m in result.messages
                       if m.role == 'corner_brace')
    return dict(bodies=bodies, members=members, connections=connections,
                dispositions=dispositions, messages=messages)


class StagedProtectedParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        importer = DXFImporter(Y1A_DXF_PATH).read()
        cls.roles = {layer: DXFImportDialog.USE_TO_ROLE[Y1A_LAYER_MAPPING.get(layer, '忽略')]
                     for layer in importer.layer_names}
        cls.finalizer_calls = []
        original = _CornerBraceRecognitionOperation.finalize_body_dispositions

        def counted(operation, roles):
            cls.finalizer_calls[-1] += 1
            return original(operation, roles)

        cls.workflow = DXFReviewWorkflow(importer, Y1A_DXF_PATH)
        cls.fresh = cls._staged(counted)
        cls.roots = tuple(sorted({b.group_key for b in cls.fresh.corner_brace_body_evidence}))
        cls.workflow.review_confirmations = {root: 'saved-confirmation'
                                             for root in cls.roots}
        cls.protected = cls._staged(counted)
        cls.workflow.review_confirmations = {}

    @classmethod
    def _staged(cls, counted):
        cls.finalizer_calls.append(0)
        with ExitStack() as stack:
            source_only(stack)
            stack.enter_context(patch.object(_CornerBraceRecognitionOperation,
                                             'finalize_body_dispositions', counted))
            result, _ = cls.workflow._recognize_staged((), layer_roles=cls.roles)
        return result

    def test_confirmation_only_roots_are_actually_protected(self):
        self.workflow.review_confirmations = {root: 'saved-confirmation'
                                              for root in self.roots}
        try:
            scopes = self.workflow._corner_brace_scope_context(
                self.roles, ElevationContext(fresh=True), (), ())
        finally:
            self.workflow.review_confirmations = {}
        by_root = {scope.root_key: scope for scope in scopes}
        self.assertTrue(self.roots)
        self.assertTrue(all(by_root[root].authority == 'protected' for root in self.roots))

    def test_same_geometry_gives_identical_finite_engineering_result(self):
        self.assertEqual(52, len(self.fresh.corner_braces))
        self.assertEqual(52, len(self.fresh.corner_brace_connections))
        fresh, protected = _projection(self.fresh), _projection(self.protected)
        for key in fresh:
            with self.subTest(part=key):
                self.assertEqual(fresh[key], protected[key])

    def test_saved_labels_do_not_change_physical_identity_and_identities_stay_unique(self):
        # Task 4.1: a confirmation-only (protected) label is bookkeeping, not
        # source geometry, so every Body/admission/formal key is unchanged.
        def keys(result):
            return dict(
                bodies=[b.signature for b in result.corner_brace_body_evidence],
                admissions=[a.body_signature for a in result._corner_brace_admission_evidence],
                formals=[c.body_geometry_evidence.signature for c in result.corner_braces])
        fresh, protected = keys(self.fresh), keys(self.protected)
        for part in fresh:
            with self.subTest(part=part):
                self.assertTrue(fresh[part])
                self.assertEqual(sorted(fresh[part]), sorted(protected[part]))
                self.assertEqual(len(fresh[part]), len(set(fresh[part])))

    def test_cd52c_finite_terminal_cuts_do_not_change_when_protected(self):
        def cuts(result):
            return sorted(b.terminal_plate_evidence for b in result.corner_brace_body_evidence
                          if b.group_key == 'corner_brace:CD52C')
        self.assertIn('corner_brace:CD52C', self.roots)
        self.assertTrue(cuts(self.fresh))
        self.assertEqual(cuts(self.fresh), cuts(self.protected))

    def test_stopped_raw_lines_remain_and_finalizer_runs_once_per_operation(self):
        self.assertEqual([1, 1], self.finalizer_calls)
        stopped = [d for d in self.fresh._corner_brace_body_dispositions
                   if d.status != 'successful_unit_winner']
        self.assertTrue(stopped)
        # Stopped/losing Bodies stay as structured evidence of their own root
        # (raw lines kept in that root's source graph), never dropped.
        self.assertTrue(all(d.root_key in self.roots for d in stopped))
        self.assertEqual(Counter(d.root_key for d in stopped),
                         Counter(d.root_key for d in self.protected._corner_brace_body_dispositions
                                 if d.status != 'successful_unit_winner'))


if __name__ == '__main__':
    unittest.main()
