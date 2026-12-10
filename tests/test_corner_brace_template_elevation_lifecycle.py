"""Template qualification reads only its own proved physical elevation owner."""
from dataclasses import replace
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_activation import (
    _CornerBraceRecognitionOperation as Operation, _CornerBraceCanonicalFailure,
)
from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_corner_brace_block_template_activation import (
    _body_only_templates, workflow_with_two_instances,
)
import dxf_import.corner_brace_recognition as core


class TemplateElevationLifecycleTests(unittest.TestCase):
    def fresh(self):
        base, roles = workflow_with_two_instances()
        session = DXFReviewWorkflow(base.importer, base.importer.file_path,
            support_design_enabled=True, support_design_version=2)
        session.recognize(roles)
        return session, roles

    def restored(self, session):
        importer = DXFImporter('unused.dxf')
        importer._document = session.importer.document
        importer._source_fingerprint = session.importer.source_fingerprint
        return DXFReviewWorkflow(importer, importer.file_path,
            initial_state=session.serialize_review_state(), resume_review=True,
            support_design_enabled=True, support_design_version=2)

    @_body_only_templates()
    def test_disk_rebuild_keeps_body_template_and_exact_formal_geometry(self):
        with patch.object(Operation, 'candidates', Operation._stage_source_candidates):
            session, roles = self.fresh()
            restored = self.restored(session)
            modes = []
            original = Operation.finalize_body_dispositions

            def observe(operation, current):
                modes.append(tuple(r.template_mode for r in operation.canonical))
                return original(operation, current)

            with patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build, \
                    patch.object(Operation, 'finalize_body_dispositions', observe):
                restored.recognize(roles)
            self.assertEqual(1, build.call_count)
            self.assertEqual([('prototype', 'template')], modes)
            self.assertEqual(session.world_result.corner_braces, restored.world_result.corner_braces)
            self.assertEqual(session.world_result.corner_brace_connections,
                             restored.world_result.corner_brace_connections)
            self.assertEqual(session.member_elevations.to_data(), restored.member_elevations.to_data())

    def check_gate(self, mutate, expected):
        original = Operation._template_finite_success
        outcomes = []

        def observe(operation, route, candidates, roles, tolerances, context):
            before = (context, tuple(c.corner_brace_body_evidence for c in candidates))
            altered = mutate(context)
            result = original(operation, route, candidates, roles, tolerances, altered)
            outcomes.append(result)
            self.assertEqual(before, (context, tuple(c.corner_brace_body_evidence for c in candidates)))
            return result

        with patch.object(Operation, 'candidates', Operation._stage_source_candidates), _body_only_templates():
            session, roles = self.fresh()
            restored = self.restored(session)
            with patch.object(Operation, '_template_finite_success', observe):
                restored.recognize(roles)
        self.assertTrue(outcomes)
        self.assertEqual({expected}, set(outcomes))

    def test_existing_physical_owner_is_read_without_mutation_or_alias(self):
        self.check_gate(lambda context: context, True)

    def test_missing_owner_is_not_zero_or_inferred_from_root(self):
        self.check_gate(lambda context: replace(context,
            records=tuple(r for r in context.records if r.role != 'corner_brace')), False)

    def test_different_elevation_keeps_gate_closed(self):
        self.check_gate(lambda context: replace(context, records=tuple(
            replace(r, value_mm=r.value_mm + 100) if r.role == 'corner_brace' else r
            for r in context.records)), False)

    def test_requires_review_value_does_not_grant_template_qualification(self):
        self.check_gate(lambda context: replace(context, records=tuple(
            replace(r, status='requires_review', reason='test original blocker')
            if r.role == 'corner_brace' else r for r in context.records)), False)

    def test_foreign_physical_owner_is_not_borrowed(self):
        self.check_gate(lambda context: replace(context, records=tuple(
            replace(r, identity='foreign:' + r.identity) if r.role == 'corner_brace' else r
            for r in context.records)), False)

    @_body_only_templates()
    def test_foreign_view_aborts_before_publishing_restored_world(self):
        original = Operation._template_finite_success

        def corrupt(operation, route, candidates, roles, tolerances, context):
            route = replace(route, views=tuple(replace(v, operation=object()) for v in route.views))
            return original(operation, route, candidates, roles, tolerances, context)

        with patch.object(Operation, 'candidates', Operation._stage_source_candidates):
            session, roles = self.fresh()
            restored = self.restored(session)
            before = restored.member_elevations.to_data()
            revision = restored.revision
            with patch.object(Operation, '_template_finite_success', corrupt):
                with self.assertRaises(_CornerBraceCanonicalFailure):
                    restored.recognize(roles)
            self.assertIsNone(restored.world_result)
            self.assertEqual(before, restored.member_elevations.to_data())
            self.assertEqual(revision, restored.revision)


if __name__ == '__main__':
    unittest.main()
