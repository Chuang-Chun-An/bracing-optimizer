"""Direct caller handoff uses the existing finite-result finalizer once.

The private source entry is enabled only by the test harness until Gate A/B;
this does not authorize public dispatch retirement.
"""
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict, fields, replace
import unittest
from unittest.mock import patch

from bracing_optimizer.application.solver_input_builder import SolverInputBuildError
from dxf_import.corner_brace_activation import (
    _CornerBraceCanonicalFailure, _CornerBraceRecognitionOperation, _CornerBraceTemplateRetry,
)
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter, import_dxf
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import ExcludedSource
from dxf_import.source_protection import SourceProtection
from tests.test_corner_brace_replay_trace import importer_fixture


def connected_fixture():
    workflow, root, roles = importer_fixture()
    model = workflow.importer.document.modelspace()
    # A genuine corner: diagonal body joins a Strut to that same Strut's
    # terminal Waler, not an unrelated third Waler.
    model.add_lwpolyline(((1650., -1500.), (1750., -1500.),
        (1750., 2000.), (1650., 2000.)), close=True, dxfattribs={'layer': 'S'})
    for elevation in (-1500., 2000.):
        model.add_lwpolyline(((-500., elevation - 50.), (2200., elevation - 50.),
            (2200., elevation + 50.), (-500., elevation + 50.)), close=True,
            dxfattribs={'layer': 'W'})
    rails = (((400., -1500.), (1700., -200.)), ((600., -1700.), (1900., -400.)))
    for line, (start, end) in zip(workflow.importer.document.blocks['REPLAY_TRACE'], rails):
        line.dxf.start, line.dxf.end = start, end
    return workflow, root, roles


def source_only(stack):
    stack.enter_context(patch.object(_CornerBraceRecognitionOperation, 'candidates',
                                    _CornerBraceRecognitionOperation._stage_source_candidates))
    for name in ('dxf_import.importer._corner_brace_candidates_from_group',
                 'dxf_import.recognition._corner_brace_candidates_from_group',
                 'dxf_import.recognition.build_corner_brace_body_hypotheses',
                 'dxf_import.recognition._refine_corner_brace_axis_intersections_legacy',
                 'dxf_import.corner_brace_recognition._terminal_plates'):
        stack.enter_context(patch(name, side_effect=AssertionError('old algorithm forbidden')))


class StandaloneHandoffTests(unittest.TestCase):
    def test_actual_direct_result_is_finalized_once_after_conversion_and_owner_is_closed(self):
        workflow, _, roles = connected_fixture()
        before = deepcopy(workflow.serialize_review_state())
        observed, calls = [], []
        original = _CornerBraceRecognitionOperation.finalize_result_body_dispositions

        def finish(operation, result):
            calls.append(result)
            self.assertTrue(operation.active)
            self.assertTrue(result.corner_brace_body_evidence)
            observed.append((operation, operation.owner))
            return original(operation, result)

        with ExitStack() as stack:
            source_only(stack)
            stack.enter_context(patch.object(_CornerBraceRecognitionOperation,
                'finalize_result_body_dispositions', finish))
            result = workflow.importer._convert_with_standalone_operation(layer_roles=roles)
        self.assertEqual(1, len(calls))
        self.assertEqual(1, len(result.corner_braces))
        self.assertEqual(1, len(result.corner_brace_connections))
        self.assertEqual((), result._corner_brace_review_guard)
        self.assertEqual(before, workflow.serialize_review_state())
        self.assertIsNone(workflow.world_result)
        operation, owner = observed[0]
        self.assertFalse(operation.active)
        self.assertFalse(owner.active)
        self.assertEqual({}, operation._roots)
        self.assertTrue(result._corner_brace_body_dispositions)
        self.assertTrue(all(d.status != 'finite_unit_winner'
                            for d in result._corner_brace_body_dispositions))
        self.assertTrue(any(d.status == 'successful_unit_winner' and not d.blocking
                            for d in result._corner_brace_body_dispositions))

    def test_shared_core_workflow_and_direct_keep_every_result_field_except_review_cache_guard(self):
        workflow, _, roles = connected_fixture()
        with ExitStack() as stack:
            source_only(stack)
            direct = workflow.importer._convert_with_standalone_operation(
                layer_roles=roles, elevation_context=ElevationContext(fresh=True))
            reviewed, _ = workflow._recognize_staged((), layer_roles=roles)
        for field in fields(direct):
            with self.subTest(field=field.name):
                if field.name == '_corner_brace_review_guard':
                    self.assertEqual((), direct._corner_brace_review_guard)
                    self.assertTrue(reviewed._corner_brace_review_guard)
                else:
                    # asdict includes fields excluded by dataclass comparison,
                    # notably selected sources and the complete source audit.
                    self.assertEqual(asdict(direct)[field.name], asdict(reviewed)[field.name])

    def test_missing_elevation_unknown_protection_and_exclusion_never_gain_formal_connections(self):
        for kind in ('missing', 'unknown', 'excluded'):
            workflow, root, roles = connected_fixture()
            inputs = dict(layer_roles=roles)
            if kind == 'missing':
                inputs['elevation_context'] = ElevationContext()
            elif kind == 'unknown':
                inputs['source_protection'] = SourceProtection(unresolved=True)
            else:
                inputs['excluded_sources'] = (ExcludedSource('corner_brace', (root.dxf.handle,)),)
            with self.subTest(kind=kind), ExitStack() as stack:
                source_only(stack)
                result = workflow.importer._convert_with_standalone_operation(**inputs)
                self.assertFalse(result.corner_brace_connections)
                self.assertIsNone(workflow.world_result)
                if kind != 'missing':
                    self.assertFalse(result.corner_braces)
                # Reliable Review geometry need not disappear merely because
                # no engineering elevation is set. It must gain no relation.
                if kind != 'excluded':
                    self.assertTrue(result.corner_brace_body_evidence)
                    self.assertTrue(any(d.blocking for d in result._corner_brace_body_dispositions))

    def test_core_and_final_handoff_exceptions_expire_owner_and_preserve_live_workflow(self):
        for target in ('dxf_import.corner_brace_recognition._build_canonical_geometry',
                       'dxf_import.elevation_relations.revalidate_elevation_relations',
                       'dxf_import.corner_brace_activation._CornerBraceRecognitionOperation.finalize_result_body_dispositions'):
            workflow, _, roles = connected_fixture()
            before = deepcopy(workflow.serialize_review_state())
            owners = []
            original_enter = _CornerBraceReplayOperation.__enter__

            def entered(owner):
                owners.append(owner)
                return original_enter(owner)

            with self.subTest(target=target), ExitStack() as stack:
                source_only(stack)
                stack.enter_context(patch.object(_CornerBraceReplayOperation, '__enter__', entered))
                stack.enter_context(patch(target, side_effect=RuntimeError('direct handoff failure')))
                with self.assertRaisesRegex(_CornerBraceCanonicalFailure, 'direct handoff failure'):
                    workflow.importer._convert_with_standalone_operation(layer_roles=roles)
            self.assertTrue(owners)
            self.assertTrue(all(not owner.active and not owner._views for owner in owners))
            self.assertEqual(before, workflow.serialize_review_state())

    def test_supplied_protected_record_keeps_original_value_and_status_through_complete_handoff(self):
        workflow, root, roles = connected_fixture()
        identity = 'corner_brace:' + root.dxf.handle
        record = ElevationRecord(identity, 'corner_brace', identity, 'primary_support',
                                 1375, 'requires_review', 'original')
        context = ElevationContext(records=(record,))
        protection = SourceProtection(frozenset((root.dxf.handle,)))
        observed = []
        original = _CornerBraceRecognitionOperation.finalize_result_body_dispositions

        def finish(operation, result):
            observed.extend(route.context for route in operation.canonical)
            return original(operation, result)

        with ExitStack() as stack:
            source_only(stack)
            stack.enter_context(patch.object(_CornerBraceRecognitionOperation,
                'finalize_result_body_dispositions', finish))
            result = workflow.importer._convert_with_standalone_operation(layer_roles=roles,
                elevation_context=context, source_protection=protection)
        self.assertEqual((record,), context.records)
        self.assertEqual((record,), result.elevation_context.records)
        self.assertTrue(observed)
        self.assertTrue(all(s.authority == 'protected' and s.elevation_status == 'requires_review'
                            and s.elevation_owner == identity for s in observed))
        self.assertFalse(result.corner_brace_connections)
        self.assertTrue(any(d.blocking for d in result._corner_brace_body_dispositions))

    def test_uncommitted_template_retry_rebinds_same_context_and_finalizes_only_successful_pass(self):
        workflow, _, roles = connected_fixture()
        before = deepcopy(workflow.serialize_review_state())
        calls, owners = [], []
        original = _CornerBraceRecognitionOperation.finalize_result_body_dispositions

        def finish(operation, result):
            calls.append(result)
            owners.append(operation.owner)
            self.assertFalse(operation._retry_pending)
            if len(calls) == 1:
                raise _CornerBraceTemplateRetry(tuple(route.root for route in operation.canonical))
            return original(operation, result)

        with ExitStack() as stack:
            source_only(stack)
            stack.enter_context(patch.object(_CornerBraceRecognitionOperation,
                'finalize_result_body_dispositions', finish))
            result = workflow.importer._convert_with_standalone_operation(layer_roles=roles)
        self.assertEqual(2, len(calls))
        self.assertIs(owners[0], owners[1])
        self.assertFalse(owners[0].active)
        self.assertEqual(1, len(result.corner_brace_connections))
        self.assertEqual(before, workflow.serialize_review_state())

    def test_convenience_api_and_existing_cli_build_inputs_reach_the_same_standalone_handoff(self):
        # Simulate only F's future dispatcher routing. Production convert is
        # unchanged; the real helper/CLI and inner conversion run unchanged.
        original_convert = DXFImporter.convert
        results = []

        def dispatch(importer, **inputs):
            if inputs.get('_corner_brace_routes') is not None:
                return original_convert(importer, **inputs)
            result = importer._convert_with_standalone_operation(**inputs)
            results.append(result)
            return result

        for caller in ('helper', 'cli'):
            workflow, _, roles = connected_fixture()
            with self.subTest(caller=caller), ExitStack() as stack:
                source_only(stack)
                stack.enter_context(patch.object(DXFImporter, 'convert', dispatch))
                stack.enter_context(patch.object(DXFImporter, 'read', return_value=workflow.importer))
                if caller == 'helper':
                    result = import_dxf('unused.dxf', layer_roles=roles)
                    self.assertIs(results[-1], result)
                else:
                    import tools.measure_global_waler_candidate_pool as cli
                    mapping = {'W': '圍令（第一層）', 'S': '支撐', 'S-BEAM': '角撐'}
                    stack.enter_context(patch.object(cli, 'default_layer_mapping_for_file', return_value=mapping))
                    # The CLI builds a ProjectDataModel without member
                    # elevations, so the existing elevation gate rejects it
                    # after the DXF handoff. Verified identical on the
                    # unpatched original convert path: pre-existing CLI
                    # behavior, not part of this handoff, and never patched
                    # by filling 0 mm.
                    with self.assertRaises(SolverInputBuildError):
                        cli.build_inputs('Y1A')
                    result = results[-1]
                self.assertEqual(1, len(result.corner_brace_connections))
                self.assertTrue(any(d.status == 'successful_unit_winner' and not d.blocking
                                    for d in result._corner_brace_body_dispositions))
                self.assertIsNone(workflow.world_result)


if __name__ == '__main__':
    unittest.main()
