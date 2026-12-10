"""Live T8 collection adoption, complete-backend misses and local stop policy."""
from copy import deepcopy
from dataclasses import replace
import json
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_activation as activation
import dxf_import.corner_brace_block_body_templates as templates
import dxf_import.corner_brace_recognition as core
import dxf_import.corner_brace_template_qualification as qualification
import dxf_import.recognition as rec
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from tests.test_corner_brace_block_body_templates import template_sources, activate
from tests.test_corner_brace_block_template_activation import workflow_with_two_instances
from tests.test_corner_brace_body_ranking import (
    Y05_FINITE_SUPPORTS, Y05_MEMBERS, Y1A_FINITE_SUPPORTS, Y1A_MEMBERS,
)
from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate


TOL = GeometryTolerances()


def _roles(roots, members):
    roles = dict(corner_brace=[], waler=[], strut=[])
    for index, root in enumerate(roots):
        for role, line in zip(('waler', 'strut'), members):
            transformed = tuple((float(p.x), float(p.y)) for p in
                root.matrix44().transform_vertices((*point, 0.) for point in line))
            roles[role].append(_member_candidate(*transformed, handle=f'{role}-{index}'))
    return roles


class IndependentTemplateActivationTests(unittest.TestCase):
    def test_repeated_provenance_check_revalidates_live_template_definition(self):
        with template_sources(deferred=True) as (_doc, roots, groups, operation, _source):
            activate(operation, roots)
            target = operation._roots[groups[1].key]
            evidence = operation._support_evidence[target.root]
            view, = target.views
            with rec._corner_brace_root_provenance_checks(
                    operation=operation.owner.token, _support_evidence=evidence) as check:
                self.assertTrue(rec._corner_brace_body_provenance_valid(view, _root_check=check))
                target.block_source.definition[0].dxf.end = (1700., 0., 0.)
                self.assertFalse(target.block_source.current())
                self.assertFalse(rec._corner_brace_body_provenance_valid(view, _root_check=check))

    def test_target_calls_no_complete_backend_and_keeps_cuts_and_own_provenance(self):
        original = core._canonical_finite_ownership
        full_roots = []

        def full_only_first(geometry, *args, **kwargs):
            self.assertIs(type(geometry), core._CanonicalGeometry)
            full_roots.append(geometry.root_key)
            return original(geometry, *args, **kwargs)

        with patch.object(core, '_canonical_finite_ownership', full_only_first), \
                patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build:
            with template_sources(deferred=True) as (_doc, roots, groups, operation, _source):
                roles = activate(operation, roots)
                first, target = (operation._roots[g.key] for g in groups)
                self.assertEqual([first.root], full_roots)
                self.assertEqual(1, build.call_count)
                self.assertIsInstance(next(iter(operation._body_templates.values()))[1],
                                      templates._CornerBraceBlockBodyCollection)
                self.assertTrue(operation._independent_template(target))
                self.assertFalse(hasattr(target.computation, 'assessment'))
                self.assertTrue(dict(target.computation.terminal_cuts)[target.computation.bodies[0].signature])
                candidate = next(c for c in roles['corner_brace'] if c.corner_brace_group_key == target.root)
                self.assertIsNone(candidate.corner_brace_end_plate_ownership)
                self.assertTrue(candidate.corner_brace_finite_trace.valid_for(candidate))
                self.assertEqual({roots[1].dxf.handle}, candidate.handles)
                self.assertTrue(all(s.source_handle == roots[1].dxf.handle for s in target.computation.sources))
                detail = json.loads(operation.template_debug_summary(target))
                self.assertEqual('not_executed', detail['calculation'])
                self.assertNotIn('contour_count', detail)
                self.assertEqual(first.root, detail['prototype_root'])
                collection = target.deferred.geometry.template
                legacy = templates._apply_block_body_template(collection.fallback_template,
                    target.block_source,target.bundle,target.context,operation.owner,
                    operation._support_evidence[target.root],TOL)
                self.assertEqual(legacy.bodies[0].signature,target.deferred.geometry.bodies[0].signature)
                self.assertEqual(tuple(t.id for t in legacy.tracks),
                    tuple(t.id for t in target.deferred.geometry.tracks))

    def test_first_local_failure_still_publishes_reliable_body_for_next_instance(self):
        original = activation._CornerBraceRecognitionOperation.activate_deferred_roots

        def missing_first_strut(operation, roles, *args, **kwargs):
            roles['strut'] = [m for m in roles['strut'] if m.handles != {'strut-0'}]
            return original(operation, roles, *args, **kwargs)

        with patch.object(activation._CornerBraceRecognitionOperation,
                          'activate_deferred_roots', missing_first_strut):
            with template_sources(deferred=True) as (_doc, roots, groups, operation, _source):
                roles = activate(operation, roots)
                first, target = (operation._roots[g.key] for g in groups)
                self.assertEqual('prototype', first.template_mode)
                self.assertTrue(first.stopped_candidates)
                self.assertTrue(all(not a.admitted for a in first.admissions))
                self.assertTrue(operation._independent_template(target))
                self.assertEqual(1, len(roles['corner_brace']))
                operation.finalize_body_dispositions(roles)
                self.assertEqual(first.root, next(iter(operation._body_templates.values()))[1].prototype_root)

    def test_target_admission_false_keeps_body_and_never_retries(self):
        original = core._admit_corner_brace_body

        def stop_template(body, *args, **kwargs):
            admission = original(body, *args, **kwargs)
            return (replace(admission, admitted=False, rejection_reasons=('isolated_current_gate',))
                    if body.signature.startswith('TEMPLATE-BODY:') else admission)

        with patch.object(core, '_admit_corner_brace_body', stop_template), \
                patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build:
            with template_sources(deferred=True) as (_doc, roots, groups, operation, _source):
                roles = activate(operation, roots)
                target = operation._roots[groups[1].key]
                self.assertTrue(operation._independent_template(target))
                self.assertEqual(1, build.call_count)
                self.assertEqual(1, len(target.computation.bodies))
                self.assertEqual(1, len(target.stopped_candidates))
                self.assertEqual(('isolated_current_gate',), target.admissions[0].rejection_reasons)
                self.assertTrue(target.stopped_candidates[0].corner_brace_body_disposition.blocking)
                self.assertTrue(target.pending_stop_messages)
                operation.finalize_body_dispositions(roles)
                self.assertEqual(1, build.call_count)
                self.assertEqual(1, len(roles['corner_brace']))

    def test_pre_adoption_miss_preserves_existing_body_template_and_complete_ownership(self):
        def miss(*args, **kwargs):
            raise templates._CornerBraceTemplateMiss('isolated_new_collection_guard')

        with patch.object(qualification, '_validate_bound_template_relationships', miss), \
                patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build:
            with template_sources(deferred=True) as (_doc, roots, groups, operation, _source):
                roles = activate(operation, roots)
                target = operation._roots[groups[1].key]
                self.assertEqual('template', target.template_mode)
                self.assertFalse(operation._independent_template(target))
                self.assertIn('isolated_new_collection_guard', target.template_reason)
                self.assertTrue(hasattr(target.computation, 'assessment'))
                self.assertEqual(1, build.call_count)
                self.assertEqual(2, len(roles['corner_brace']))

    def test_complete_dual_collection_binds_all_units_and_only_trusts_real_source_models(self):
        with template_sources(deferred=True, lines=Y1A_FINITE_SUPPORTS,
                placements=((0., 0.), (100000., 100000.)), second_rotation=0.) as values:
            _doc, roots, groups, operation, _source = values
            roles = _roles(roots, Y1A_MEMBERS)
            operation.activate_deferred_roots(roles, TOL)
            target = operation._roots[groups[1].key]
            self.assertTrue(operation._independent_template(target))
            self.assertEqual(2, len(target.unit_plan.units))
            self.assertEqual(2, len(target.computation.bodies))
            self.assertEqual(4, len(roles['corner_brace']))
            operation.project_candidates(roles, [])
            messages = []
            DXFImporter._validate_one_model_per_source(roles, messages, _corner_brace_routes=operation)
            self.assertEqual([], messages)
            untrusted = []
            DXFImporter._validate_one_model_per_source(roles, untrusted)
            self.assertEqual(2, sum(m.code == 'MULTIPLE_MODELS_FROM_ONE_SOURCE' for m in untrusted))
            candidates = [c for c in roles['corner_brace'] if c.corner_brace_group_key == target.root]
            self.assertFalse(operation.independent_source_models([candidates[0], candidates[0]], roots[1].dxf.handle))
            forged = replace(candidates[0], corner_brace_body_evidence=replace(
                candidates[0].corner_brace_body_evidence, midline=((0., 0.), (1000., 0.))))
            self.assertFalse(operation.independent_source_models([forged, candidates[1]], roots[1].dxf.handle))

    def test_actual_18b0_family_misses_new_proof_without_changing_general_selection(self):
        with template_sources(deferred=True, lines=Y05_FINITE_SUPPORTS,
                placements=((0., 0.), (100000., 100000.)), second_rotation=0.) as values:
            _doc, roots, groups, operation, _source = values
            roles = _roles(roots, Y05_MEMBERS)
            operation.activate_deferred_roots(roles, TOL)
            first, target = (operation._roots[g.key] for g in groups)
            self.assertEqual(31, len(first.deferred.geometry.bodies))
            self.assertEqual(1, len(first.body_ranking.active_signatures))
            self.assertEqual('complete_pure_geometry_unit_plan_required', first.template_reason)
            self.assertFalse(operation._independent_template(target))
            self.assertTrue(hasattr(target.computation, 'assessment'))
            self.assertEqual(2, len(roles['corner_brace']))

    def test_complete_dual_ledger_survives_every_local_active_subset(self):
        waler, strut = Y1A_MEMBERS
        cut = strut[0][0]
        choices = ((), ((waler[0], (cut, waler[0][1])),),
                   (((cut, waler[0][1]), waler[1]),), (waler,))
        for mask, first_walers in enumerate(choices):
            with self.subTest(mask=mask), template_sources(deferred=True,
                    lines=Y1A_FINITE_SUPPORTS, placements=((0.,0.),(100000.,100000.)),
                    second_rotation=37.) as values:
                _doc, roots, groups, operation, _source = values
                roles = dict(corner_brace=[], waler=[], strut=[])
                expected = []
                for index, (root, walers) in enumerate(zip(roots, (first_walers, choices[3-mask]))):
                    expected.append(2 if walers == (waler,) else len(walers))
                    for role, lines in (('waler',walers),('strut',(strut,))):
                        for ordinal, line in enumerate(lines):
                            actual = tuple((float(p.x),float(p.y)) for p in
                                root.matrix44().transform_vertices((*point,0.) for point in line))
                            roles[role].append(_member_candidate(*actual,handle=f'{role}-{index}-{ordinal}'))
                operation.activate_deferred_roots(roles,TOL)
                first, target = (operation._roots[g.key] for g in groups)
                collection = next(iter(operation._body_templates.values()))[1]
                self.assertIsInstance(collection,templates._CornerBraceBlockBodyCollection)
                self.assertEqual(2,len(collection.qualification.units))
                self.assertTrue(operation._independent_template(target))
                self.assertEqual(2,len(target.computation.bodies))
                prototype_bodies = {unit.prototype_signature for unit in collection.qualification.units}
                self.assertEqual(6,len(first.admissions))
                self.assertEqual((0,3,3,6)[mask],sum(a.admitted for a in first.admissions))
                self.assertEqual(expected,[sum(a.admitted for a in first.admissions
                    if a.body_signature in prototype_bodies),sum(a.admitted for a in target.admissions)])
                self.assertEqual(2-expected[1],len(target.stopped_candidates))
                operation.finalize_body_dispositions(roles)
                self.assertEqual(collection,next(iter(operation._body_templates.values()))[1])

    def test_registered_finite_evidence_cannot_be_forged_copied_or_used_after_abort(self):
        with template_sources(deferred=True) as (_doc, roots, groups, operation, _source):
            roles = activate(operation, roots)
            target = operation._roots[groups[1].key]
            evidence = operation._support_evidence[target.root]
            self.assertFalse(evidence.template_finite_valid_for(replace(target.computation)))
            candidate = next(c for c in roles['corner_brace'] if c.corner_brace_group_key == target.root)
            trace = candidate.corner_brace_finite_trace
            self.assertTrue(trace.valid_for(candidate))
            self.assertIsNone(deepcopy(candidate).corner_brace_finite_trace)
            forged = replace(candidate, corner_brace_body_evidence=replace(
                candidate.corner_brace_body_evidence, signature='FOREIGN'))
            self.assertFalse(trace.valid_for(forged))
            operation.owner.abort()
            self.assertFalse(trace.valid_for(candidate))

    def test_second_qualified_root_adapter_failure_cannot_partially_adopt_workflow(self):
        original = core._canonical_finite_bodies
        original_ownership = core._canonical_finite_ownership
        original_record = activation._CornerBraceRecognitionOperation.record
        finite_roots, completed_full_roots, operations = [], [], []

        def complete_first(geometry, *args, **kwargs):
            result = original_ownership(geometry, *args, **kwargs)
            completed_full_roots.append(type(geometry).__name__)
            return result

        def fail_target(geometry, *args, **kwargs):
            finite_roots.append(type(geometry).__name__)
            if type(geometry) is templates._CornerBraceTemplateGeometry:
                raise RuntimeError('second template root failure')
            return original(geometry, *args, **kwargs)

        def record(operation, route):
            operations.append(operation)
            return original_record(operation, route)

        session, roles = workflow_with_two_instances()
        with patch.object(core, '_canonical_finite_bodies', fail_target), \
                patch.object(core, '_canonical_finite_ownership', complete_first), \
                patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build, \
                patch.object(activation._CornerBraceRecognitionOperation, 'record', record), \
                patch.object(session, '_rebuild_derived_state',
                             side_effect=AssertionError('partial adoption forbidden')) as rebuild:
            with self.assertRaisesRegex(RuntimeError, 'second template root failure'):
                session.recognize(roles)
        self.assertEqual(['_CanonicalGeometry'], completed_full_roots)
        self.assertEqual(['_CornerBraceTemplateGeometry'], finite_roots)
        self.assertEqual(1, build.call_count)
        self.assertIsNone(session.world_result)
        self.assertIsNone(session.result)
        self.assertEqual(0, session.revision)
        self.assertEqual(0, rebuild.call_count)
        self.assertTrue(operations)
        self.assertTrue(all(not operation.active and not operation._roots
                            and not operation._body_templates and not operation._support_evidence
                            for operation in operations))

    def test_post_adoption_error_cannot_be_wrapped_as_successful_complete_retry(self):
        def broken(*args, **kwargs):
            raise templates._CornerBraceTemplateMiss('unexpected_post_adoption_error')

        with patch.object(activation._CornerBraceRecognitionOperation, '_activate_template_root', broken), \
                patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build:
            with self.assertRaisesRegex(activation._CornerBraceCanonicalFailure, 'unexpected_post_adoption_error'):
                with template_sources(deferred=True) as (_doc, roots, _groups, operation, _source):
                    activate(operation, roots)
            self.assertEqual(1, build.call_count)

    def test_unknown_registry_type_is_corruption_not_a_normal_miss(self):
        original = activation._CornerBraceRecognitionOperation._prepare_block_root

        def corrupt_next(operation,route,*args,**kwargs):
            if operation._body_templates:
                key, (source, _template) = next(iter(operation._body_templates.items()))
                operation._body_templates[key] = (source,object())
            return original(operation,route,*args,**kwargs)

        with patch.object(activation._CornerBraceRecognitionOperation,'_prepare_block_root',corrupt_next), \
                patch.object(core,'_build_canonical_geometry',wraps=core._build_canonical_geometry) as build:
            with self.assertRaisesRegex(activation._CornerBraceCanonicalFailure,'Unknown template registry'):
                with template_sources(deferred=True) as (_doc,roots,_groups,operation,_source):
                    activate(operation,roots)
            self.assertEqual(1,build.call_count)

    def test_late_connection_false_is_not_retried_or_replaced_and_other_instance_survives(self):
        original = activation._CornerBraceRecognitionOperation.finalize_result_body_dispositions
        calls = []

        def disconnect_first(operation, result):
            calls.append(tuple(r.template_mode for r in operation.canonical))
            first = result.corner_braces[0].id
            changed = replace(result, corner_brace_connections=tuple(c for c in
                result.corner_brace_connections if c.corner_brace_id != first))
            return original(operation, changed)

        with patch.object(activation._CornerBraceRecognitionOperation,
                          'finalize_result_body_dispositions', disconnect_first), \
                patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build:
            session, roles = workflow_with_two_instances()
            session.recognize(roles)
            self.assertEqual([('prototype', 'template')], calls)
            self.assertEqual(1, build.call_count)
            self.assertEqual(2, len(session.world_result.corner_braces))
            self.assertEqual(1, len(session.world_result.corner_brace_connections))
            states = [d.status for d in session.world_result._corner_brace_body_dispositions]
            self.assertIn('unresolved', states)
            self.assertIn('successful_unit_winner', states)
            self.assertEqual(1, session.revision)
            encoded = json.dumps(session.serialize_review_state())
            self.assertNotIn('_CornerBraceTemplateFiniteTrace', encoded)
            self.assertNotIn('_template_finite_registration', encoded)


if __name__ == '__main__':
    unittest.main()
