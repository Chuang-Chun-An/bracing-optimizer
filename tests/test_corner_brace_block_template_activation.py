"""Actual deferred routing, local proof registration and complete fallback."""
from dataclasses import replace
from contextlib import contextmanager
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_recognition as core
import dxf_import.corner_brace_body_ranking as ranking
import dxf_import.corner_brace_block_body_templates as templates
import dxf_import.recognition as rec
from dxf_import.corner_brace_activation import _CornerBraceTemplateRetry
from dxf_import.models import GeometryTolerances
from tests.test_corner_brace_block_body_templates import template_sources, activate


@contextmanager
def _body_only_templates():
    """The unchanged complete-backend route when new T8 proof is unavailable.

    Keep the original fallback assertions as controls for the still-supported
    body-only template. Qualified collection stopping is tested separately.
    """
    with patch.object(templates, '_make_block_body_collection', side_effect=
            templates._CornerBraceTemplateMiss('isolated_new_skip_qualification_miss')):
        yield


def workflow_with_two_instances():
    from tests.test_corner_brace_body_selection_activation import _workflow, ROLES
    session,roots=_workflow()
    document=session.importer.document
    model=document.modelspace()
    definition=document.blocks.get(roots[0].dxf.name)
    # A plain body fixture avoids making the late-gate test depend on the
    # endpoint-detail example's independent floating 25 mm qualification.
    for entity in tuple(definition)[4:]:
        definition.delete_entity(entity)
    for entity in tuple(model):
        if entity.dxf.layer in ('W','S'):
            copy=entity.copy()
            copy.translate(5000.,0.,0.)
            model.add_entity(copy)
    model.add_blockref(roots[0].dxf.name,(5000.,0.),dxfattribs={'layer':'S-BEAM'})
    return session,ROLES


class BlockTemplateActivationTests(unittest.TestCase):
    @_body_only_templates()
    def test_first_local_failure_stays_unresolved_and_next_insert_becomes_prototype(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
        original=Operation.activate_deferred_roots
        def missing_first_strut(operation,roles,*args,**kwargs):
            roles['strut']=[m for m in roles['strut'] if m.handles!={'strut-0'}]
            return original(operation,roles,*args,**kwargs)
        with patch.object(Operation,'activate_deferred_roots',missing_first_strut):
            with template_sources(deferred=True) as (_doc,roots,groups,operation,_source):
                roles=activate(operation,roots)
                first,second=(operation._roots[g.key] for g in groups)
                self.assertNotEqual('prototype',first.template_mode)
                self.assertTrue(first.stopped_candidates)
                self.assertTrue(all(not a.admitted for a in first.admissions))
                self.assertEqual('prototype',second.template_mode)
                source,template=next(iter(operation._body_templates.values()))
                self.assertEqual(second.root,template.prototype_root)
                self.assertEqual(1,len(roles['corner_brace']))

    def test_later_insert_skips_full_core_and_ranking_with_own_current_provenance(self):
        with patch.object(core,'_build_canonical_geometry',wraps=core._build_canonical_geometry) as build, \
                patch.object(ranking,'_rank_corner_brace_body_units',wraps=ranking._rank_corner_brace_body_units) as rank:
            with template_sources(deferred=True) as (_doc,roots,groups,operation,_source):
                self.assertEqual(0,build.call_count)
                self.assertTrue(all(r.deferred.geometry is None for r in operation.canonical))
                roles=activate(operation,roots)
                first,second=(operation._roots[g.key] for g in groups)
                self.assertEqual('prototype',first.template_mode)
                self.assertEqual('template',second.template_mode)
                self.assertEqual((1,1),(build.call_count,rank.call_count))
                self.assertIsNone(second.body_ranking)
                self.assertEqual(1,len(second.deferred.geometry.bodies))
                self.assertEqual((),second.deferred.geometry.pairs)
                self.assertTrue(all(rec._corner_brace_body_provenance_valid(v,
                    _root_check=rec._CornerBraceRootProvenanceChecks(operation.owner.token,
                        _support_evidence=operation._support_evidence[second.root])) for v in second.views))
                # The private measurement is not a generally valid full core.
                self.assertFalse(rec._corner_brace_root_provenance_valid(
                    second.bundle,second.computation,second.context))
                evidence=operation._support_evidence[second.root]
                forged=replace(second.deferred.geometry)
                self.assertFalse(evidence.template_valid_for(forged))
                with operation.measurement_views(roles['corner_brace'],GeometryTolerances()):
                    self.assertEqual([],rec._refine_corner_brace_axis_intersections(roles,GeometryTolerances()))
                operation.finalize_body_dispositions(roles)
                self.assertTrue(all(c.corner_brace_body_disposition.status=='finite_unit_winner'
                                    for c in roles['corner_brace']))
                for candidate in roles['corner_brace']:
                    self.assertEqual(candidate.handles,
                        {candidate.corner_brace_group_key.partition(':')[2]})

    def test_expected_template_miss_rebuilds_one_full_core_but_no_support_projection(self):
        from dxf_import.corner_brace_support_audit import _audit_tolerant_support
        import dxf_import.corner_brace_support_audit as audit
        import dxf_import.corner_brace_visible_support as support
        def miss(*args,**kwargs):
            raise templates._CornerBraceTemplateMiss('test_current_selected_window_invalid')
        with patch.object(templates,'_apply_block_body_template',miss), \
                patch.object(core,'_build_canonical_geometry',wraps=core._build_canonical_geometry) as build, \
                patch.object(support,'_project_tolerant_supports',wraps=support._project_tolerant_supports) as producer, \
                patch.object(audit,'_audit_tolerant_support',wraps=_audit_tolerant_support) as checked:
            with template_sources(deferred=True) as (_doc,roots,groups,operation,_source):
                self.assertEqual((2,2),(producer.call_count,checked.call_count))
                roles=activate(operation,roots)
                second=operation._roots[groups[1].key]
                self.assertEqual('fallback',second.template_mode)
                self.assertIn('test_current_selected',second.template_reason)
                self.assertEqual(2,build.call_count)
                self.assertEqual((2,2),(producer.call_count,checked.call_count))
                self.assertEqual(2,len(roles['corner_brace']))

    @_body_only_templates()
    def test_current_admission_failure_uses_original_complete_body_selection_once(self):
        original=core._admit_corner_brace_body
        def stopped(body,*args,**kwargs):
            admission=original(body,*args,**kwargs)
            if body.signature.startswith('TEMPLATE-BODY:'):
                return replace(admission,admitted=False,rejection_reasons=('current_template_test_gate',))
            return admission
        with patch.object(core,'_admit_corner_brace_body',stopped), \
                patch.object(core,'_build_canonical_geometry',wraps=core._build_canonical_geometry) as build:
            with template_sources(deferred=True) as (_doc,roots,groups,operation,_source):
                roles=activate(operation,roots)
                target=operation._roots[groups[1].key]
                self.assertEqual('fallback',target.template_mode)
                self.assertEqual('current_template_admission_failed',target.template_reason)
                self.assertEqual(2,build.call_count)
                self.assertIsNotNone(target.body_ranking)
                self.assertEqual(2,len(roles['corner_brace']))

    def test_template_registration_cannot_outlive_owner_or_replace_body_membership(self):
        with template_sources(deferred=True) as (_doc,roots,groups,operation,_source):
            activate(operation,roots)
            target=operation._roots[groups[1].key]
            evidence=operation._support_evidence[target.root]
            view,=target.views
            with rec._corner_brace_root_provenance_checks(operation=operation.owner.token,
                    _support_evidence=evidence) as checked:
                self.assertTrue(rec._corner_brace_body_provenance_valid(view,_root_check=checked))
                body=replace(view.body,signature='FORGED')
                self.assertFalse(rec._corner_brace_body_provenance_valid(
                    replace(view,body=body),_root_check=checked))
                operation.owner.abort()
                self.assertFalse(rec._corner_brace_body_provenance_valid(view,_root_check=checked))
        self.assertFalse(evidence.template_valid_for(target.deferred.geometry))

    @_body_only_templates()
    def test_ownership_failure_discards_template_and_preserves_original_blocker(self):
        original=core._canonical_finite_ownership
        seen=[]
        def blocked(geometry,*args,**kwargs):
            result=original(geometry,*args,**kwargs)
            if type(geometry) is templates._CornerBraceTemplateGeometry:
                seen.append(geometry.root_key)
                return replace(result,assessment=replace(result.assessment,retained_bodies=()))
            return result
        with patch.object(core,'_canonical_finite_ownership',blocked):
            with template_sources(deferred=True) as (_doc,roots,groups,operation,_source):
                roles=activate(operation,roots)
                self.assertEqual([groups[1].key],seen)
                self.assertEqual('fallback',operation._roots[groups[1].key].template_mode)
                self.assertEqual(2,len(roles['corner_brace']))

    def test_non_expected_template_exception_aborts_without_running_complete_fallback(self):
        def broken(*args,**kwargs):
            raise RuntimeError('unexpected template corruption')
        with patch.object(templates,'_apply_block_body_template',broken), \
                patch.object(core,'_build_canonical_geometry',wraps=core._build_canonical_geometry) as build:
            with self.assertRaisesRegex(RuntimeError,'unexpected template corruption'):
                with template_sources(deferred=True) as (_doc,roots,_groups,operation,_source):
                    activate(operation,roots)
            self.assertEqual(1,build.call_count)

    @_body_only_templates()
    def test_late_prototype_failure_invalidates_all_pending_dependents(self):
        with template_sources(deferred=True) as (_doc,roots,groups,operation,_source):
            roles=activate(operation,roots)
            with self.assertRaises(_CornerBraceTemplateRetry) as caught:
                operation.finalize_body_dispositions({'corner_brace':[], 'corner_brace_evidence':[]})
            failure=caught.exception
            self.assertEqual({g.key for g in groups},set(failure.roots))
            old_bundles={r.root:r.bundle for r in operation.canonical}
            operation.restart_after_template_failure(failure)
            contexts=operation.bind_context(tuple(replace(c) for c in operation.contexts))
            self.assertIs(contexts,operation.contexts)
            for root,group in zip(roots,groups):
                operation.candidates(group,GeometryTolerances(),_block_source=root)
                self.assertIs(old_bundles[group.key],operation._roots[group.key].bundle)
            roles=activate(operation,roots)
            self.assertFalse(operation._body_templates)
            self.assertEqual({'fallback'},{r.template_mode for r in operation.canonical})
            self.assertEqual(2,len(roles['corner_brace']))
            self.assertEqual(2,len(operation._full_geometry))
            with self.assertRaises(AssertionError):operation.restart_after_template_failure(failure)

    @_body_only_templates()
    def test_actual_workflow_late_connection_failure_retries_before_single_adoption(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
        import dxf_import.corner_brace_visible_support as support
        import dxf_import.corner_brace_support_audit as audit
        original=Operation.finalize_result_body_dispositions
        calls=[]
        def disconnect_prototype_once(operation,result):
            calls.append(tuple(r.template_mode for r in operation.canonical))
            if len(calls)==1:
                self.assertEqual(('prototype','template'),calls[-1])
                # Real late formalization no longer has a connection for the
                # prototype. The stage must be discarded, not adopted as an
                # unresolved template generation or silently considered valid.
                first=result.corner_braces[0].id
                result=replace(result,corner_brace_connections=tuple(c for c in
                    result.corner_brace_connections if c.corner_brace_id!=first))
            return original(operation,result)
        with patch.object(Operation,'finalize_result_body_dispositions',disconnect_prototype_once), \
                patch.object(core,'_build_canonical_geometry',wraps=core._build_canonical_geometry) as build, \
                patch.object(support,'_project_tolerant_supports',wraps=support._project_tolerant_supports) as producer, \
                patch.object(audit,'_audit_tolerant_support',wraps=audit._audit_tolerant_support) as checked:
            session,roles=workflow_with_two_instances()
            session.recognize(roles)
            self.assertEqual([('prototype','template'),('fallback','fallback')],calls)
            self.assertEqual(2,build.call_count)
            self.assertEqual((2,2),(producer.call_count,checked.call_count))
            self.assertEqual(2,len(session.world_result.corner_braces))
            self.assertEqual(2,len(session.world_result.corner_brace_connections))
            self.assertEqual(1,session.revision)

    def test_actual_workflow_keeps_template_owner_and_registry_out_of_serializers(self):
        import json
        session,roles=workflow_with_two_instances()
        session.recognize(roles)
        self.assertEqual(2,len(session.world_result.corner_braces))
        for payload in (session.serialize_review_state(),session.world_result.to_debug_dict()):
            encoded=json.dumps(payload)
            for private in ('_CornerBraceTemplateGeometry','_CornerBraceBlockSource',
                            'content_key','_body_templates','local_midline','_template_registration'):
                self.assertNotIn(private,encoded)

    @_body_only_templates()
    def test_actual_importer_late_finite_failure_keeps_owner_live_for_single_fallback(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
        import dxf_import.corner_brace_visible_support as support
        original=Operation.finalize_body_dispositions
        calls=[]
        def withdraw_once(operation,roles):
            calls.append(tuple(r.template_mode for r in operation.canonical))
            if len(calls)==1:
                first=next(iter(operation.canonical)).root
                roles['corner_brace']=[c for c in roles['corner_brace']
                    if c.corner_brace_group_key!=first]
            return original(operation,roles)
        with patch.object(Operation,'finalize_body_dispositions',withdraw_once), \
                patch.object(support,'_project_tolerant_supports',wraps=support._project_tolerant_supports) as producer:
            session,roles=workflow_with_two_instances()
            session.recognize(roles)
            self.assertEqual([('prototype','template'),('fallback','fallback')],calls)
            self.assertEqual(2,producer.call_count)
            self.assertEqual(2,len(session.world_result.corner_brace_connections))
            self.assertEqual(1,session.revision)


class TemplateProtectionLifecycleTests(unittest.TestCase):
    """T1: confirmation / saved records alone never change the template answer."""

    def test_confirmed_disk_resume_keeps_template_routes_and_formal_geometry(self):
        import json
        import struct
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
        from dxf_import.review_workflow import DXFReviewWorkflow
        original=Operation.finalize_result_body_dispositions
        seen=[]
        def observe(operation,result):
            seen.append(tuple((r.root,r.template_mode,r.context.authority) for r in operation.canonical))
            return original(operation,result)
        def formal(workflow):
            world=workflow.world_result
            bits=lambda p:tuple(struct.pack('>d',v) for v in p)
            return sorted((c.body_geometry_evidence.group_key,bits(c.start)+bits(c.end),
                           tuple((x.waler_id,x.strut_id) for x in world.corner_brace_connections
                                 if x.corner_brace_id==c.id)) for c in world.corner_braces)
        with patch.object(Operation,'candidates',Operation._stage_source_candidates), \
                patch.object(rec,'_corner_brace_candidates_from_group',side_effect=AssertionError('old recognizer')), \
                patch.object(Operation,'finalize_result_body_dispositions',observe):
            session,roles=workflow_with_two_instances()
            session.recognize(roles)
            corners=tuple(i for i in session.unconfirmed_formal_review_items() if i.role=='corner_brace')
            self.assertEqual(2,len(corners))
            for item in corners:
                self.assertTrue(session.confirm(item))
            state=json.loads(json.dumps(session.serialize_review_state()))
            resumed=DXFReviewWorkflow(session.importer,session.file_path,initial_state=state,resume_review=True)
            resumed.recognize(roles)
        fresh,restored=seen[0],seen[-1]
        self.assertEqual(['prototype','template'],sorted(mode for _,mode,_ in fresh))
        self.assertEqual({'auto-only'},{authority for *_,authority in fresh})
        self.assertEqual({'protected'},{authority for *_,authority in restored})
        self.assertEqual([(root,mode) for root,mode,_ in fresh],[(root,mode) for root,mode,_ in restored])
        self.assertEqual(2,len(session.world_result.corner_brace_connections))
        self.assertEqual(formal(session),formal(resumed))


if __name__=='__main__':unittest.main()
