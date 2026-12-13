"""Task 3.5: staged CornerBrace consumers reach no bypass of the finite evidence.

Real Y1A through the private staged entry with every old recognizer forbidden
(`source_only`, plus the legacy ownership reference). Observers check, while
the operation is still live, that generic deduplication receives no
non-canonical CornerBrace candidate, that the source catalogue holds only
canonical candidates carrying Body evidence, and that every formal CornerBrace
and connection traces to an admitted Body with one hard-valid relationship.
Four-corpus evidence: tmp/unify_corner_brace_review_lifecycle_20261210/
stage-c18-bypass-retirement (see the change's apply-log).
"""
from __future__ import annotations

from contextlib import ExitStack
import unittest
from unittest.mock import patch

import dxf_import.recognition as recognition
from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_corner_brace_standalone_handoff import source_only


class StagedBypassRetirementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        importer = DXFImporter(Y1A_DXF_PATH).read()
        roles = {layer: DXFImportDialog.USE_TO_ROLE[Y1A_LAYER_MAPPING.get(layer, '忽略')]
                 for layer in importer.layer_names}
        cls.dedup_corner_roots = []
        cls.catalogue = None
        cls.live_routes = None
        operations = []
        original_init = Operation.__init__
        original_dedup = recognition._deduplicate_candidates
        original_catalogue = DXFImporter._make_source_catalogue

        def init(operation, *args, **kwargs):
            original_init(operation, *args, **kwargs)
            operations.append(operation)

        def dedup(candidates, role, *args, **kwargs):
            if role == 'corner_brace':
                cls.dedup_corner_roots.extend(c.corner_brace_group_key for c in candidates)
            return original_dedup(candidates, role, *args, **kwargs)

        def catalogue(source_catalogue_candidates):
            cls.live_routes = {route.root: route.route
                               for operation in operations for route in operation._roots.values()}
            cls.catalogue = tuple(
                (c.corner_brace_group_key, c.corner_brace_body_evidence is not None)
                for c in source_catalogue_candidates.get('corner_brace', ()))
            return original_catalogue(source_catalogue_candidates)

        with ExitStack() as stack:
            source_only(stack)
            stack.enter_context(patch('dxf_import.recognition.classify_corner_brace_end_plates',
                                      side_effect=AssertionError('old algorithm forbidden')))
            stack.enter_context(patch.object(Operation, '__init__', init))
            stack.enter_context(patch('dxf_import.recognition._deduplicate_candidates', dedup))
            stack.enter_context(patch('dxf_import.importer._deduplicate_candidates', dedup))
            stack.enter_context(patch.object(DXFImporter, '_make_source_catalogue',
                                             staticmethod(catalogue)))
            cls.result, _ = DXFReviewWorkflow(importer, Y1A_DXF_PATH)._recognize_staged(
                (), layer_roles=roles)

    def canonical_roots(self):
        self.assertIsNotNone(self.live_routes)
        return {root for root, route in self.live_routes.items() if route == 'canonical'}

    def test_every_root_is_canonical(self):
        self.assertEqual(26, len(self.live_routes))
        self.assertEqual({'canonical'}, set(self.live_routes.values()))

    def test_generic_dedup_receives_no_non_canonical_corner_brace(self):
        self.assertFalse(set(self.dedup_corner_roots) - self.canonical_roots())

    def test_source_catalogue_holds_only_canonical_body_backed_corner_braces(self):
        self.assertEqual(52, len(self.catalogue))
        self.assertEqual(set(), {root for root, has_body in self.catalogue
                                 if root not in self.canonical_roots() or not has_body})

    def test_formal_corner_braces_and_connections_trace_to_admitted_bodies(self):
        admitted = {a.body_signature for a in self.result._corner_brace_admission_evidence
                    if a.admitted}
        self.assertEqual(52, len(self.result.corner_braces))
        for brace in self.result.corner_braces:
            with self.subTest(brace=brace.id):
                self.assertIsNotNone(brace.body_geometry_evidence)
                self.assertIn(brace.body_geometry_evidence.signature, admitted)
                self.assertTrue(brace.relationship_assessment.hard_valid)
        formal_ids = {brace.id for brace in self.result.corner_braces}
        self.assertEqual(52, len(self.result.corner_brace_connections))
        self.assertTrue(all(connection.corner_brace_id in formal_ids
                            for connection in self.result.corner_brace_connections))


if __name__ == '__main__':
    unittest.main()
