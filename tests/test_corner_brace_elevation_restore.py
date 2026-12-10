"""Actual public Workflow restore, with independent formal/catalogue owners."""
from contextlib import ExitStack
from dataclasses import asdict, replace
import copy
import json
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_elevation as elevation
import dxf_import.corner_brace_recognition as core
from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.member_elevations import elevation_identity
from tests import test_dxf_corner_brace_end_plate_ownership as fixtures


class CornerBraceElevationRestoreTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.OwnershipWorkflowTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def session(self, value='-3'):
        session = self.fixture.workflow()
        session.set_member_elevation('corner_brace', session.world_result.corner_braces[0].id, '-3')
        if value != '-3':
            session.set_member_elevation('corner_brace', session.world_result.corner_braces[0].id, value)
        return session

    def payload(self, session):
        return session.serialize_review_state(layer_roles=self.fixture.roles)['center_elevations']

    def exclude(self, session):
        item, = tuple(i for i in session.review_items if i.role == 'corner_brace' and i.status == 'recognized')
        plan, restoring, _ = session.plan_source_exclusion_for_item(item)
        self.assertFalse(restoring)
        session.commit_source_exclusion_plan(plan)

    def restore(self, session):
        item, = tuple(i for i in session.review_items if i.role == 'corner_brace' and i.status == 'excluded')
        plan, restoring, _ = session.plan_source_exclusion_for_item(item)
        self.assertTrue(restoring)
        session.commit_source_exclusion_plan(plan)

    def test_nonzero_record_and_zero_catalogue_owner_restore_exact_payload(self):
        session = self.session()
        before = self.payload(session)
        corners = [r for r in before['assignments'] if r['role'] == 'corner_brace']
        self.assertEqual([-3000, 0], sorted(r['value_mm'] for r in corners))
        self.assertEqual(2, len({r['identity'] for r in corners}))
        line = session.world_result.corner_braces[0].world_start, session.world_result.corner_braces[0].world_end
        self.exclude(session)
        self.assertTrue(all(r.status == 'dormant' for r in session.member_elevations.records.values() if r.role == 'corner_brace'))
        self.restore(session)
        self.assertEqual(before, self.payload(session))
        self.assertEqual(line, (session.world_result.corner_braces[0].world_start, session.world_result.corner_braces[0].world_end))
        self.assertEqual(-3000, session.elevation('corner_brace', session.world_result.corner_braces[0].id).value_mm)

    def test_zero_is_an_active_value_and_does_not_merge_distinct_owners(self):
        session = self.session('0')
        before = self.payload(session)
        corners = [r for r in before['assignments'] if r['role'] == 'corner_brace']
        self.assertEqual(2, len(corners))
        self.assertTrue(all(r['value_mm'] == 0 for r in corners))
        self.exclude(session); self.restore(session)
        self.assertEqual(before, self.payload(session))
        self.assertEqual(0, session.elevation('corner_brace', 'CB1').value_mm)

    def test_two_cycles_do_not_accumulate_dormant_records_or_drop_bindings(self):
        session = self.session(); before = self.payload(session)
        for _ in range(2):
            self.exclude(session); self.restore(session)
            self.assertEqual(before, self.payload(session))

    def test_excluded_disk_roundtrip_restores_existing_records_without_new_fields(self):
        session = self.session(); before = self.payload(session)
        self.exclude(session)
        saved = json.loads(json.dumps(session.serialize_review_state(layer_roles=self.fixture.roles)))
        resumed = self.fixture.workflow(saved)
        self.restore(resumed)
        self.assertEqual(before, self.payload(resumed))
        for word in ('_saved_views', '_current_views', '_operation', 'SupportBundle', 'ReplayTrace', 'alias_registry'):
            self.assertNotIn(word, json.dumps(resumed.serialize_review_state()))

    def test_restoration_uses_new_tokens_and_remains_protected_with_zero_core_calls(self):
        session = self.session(); tokens = []; routes = []
        before = self.payload(session)
        enter = _CornerBraceReplayOperation.__enter__; record = _CornerBraceRecognitionOperation.record
        def entered(owner):
            value = enter(owner); tokens.append(owner.token); return value
        def recorded(operation, route):
            routes.append(route); return record(operation, route)
        with patch.object(_CornerBraceReplayOperation, '__enter__', entered), \
             patch.object(_CornerBraceRecognitionOperation, 'record', recorded), \
             patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('protected core forbidden')) as build:
            self.exclude(session); self.restore(session)
        self.assertEqual(0, build.call_count)
        self.assertEqual(2, len(tokens)); self.assertIsNot(tokens[0], tokens[1])
        self.assertTrue(routes)
        self.assertTrue(all(
            r.route in {'legacy', 'legacy-admission'}
            and r.context.authority == 'protected'
            and r.canonical_calls == 0
            for r in routes
        ))
        # Admission is published by current late activation, while protected
        # roots retain their legacy route. Require the actual same-operation
        # evidence instead of the retired eager branch's internal label.
        completed = tuple(r for r in routes
            if r.operation is tokens[1] and r.computation is not None)
        self.assertTrue(completed)
        for route in completed:
            self.assertEqual('legacy', route.route)
            self.assertIs(route.deferred.operation, tokens[1])
            self.assertIs(route.deferred.context, route.context)
            self.assertEqual(route.root, route.deferred.root)
            self.assertTrue(route.admissions)
            self.assertEqual(
                tuple(body.signature for body in route.deferred.bodies),
                tuple(admission.body_signature for admission in route.admissions),
            )
            self.assertTrue(all(a.group_key == route.root for a in route.admissions))
            self.assertEqual(
                {a.body_signature for a in route.admissions if a.admitted},
                {body.signature for body in route.computation.bodies},
            )
            self.assertEqual(
                {a.body_signature for a in route.admissions if not a.admitted},
                {c.corner_brace_body_evidence.signature for c in route.stopped_candidates
                    if not c.corner_brace_admission_evidence.admitted},
            )
        self.assertEqual(before, self.payload(session))

    def test_other_roles_and_their_complete_elevation_records_do_not_change(self):
        session = self.session()
        fields = ('walers', 'struts', 'braces', 'columns', 'beams')
        members = {f: copy.deepcopy(getattr(session.world_result, f)) for f in fields}
        records = {k: v for k, v in session.member_elevations.records.items() if v.role != 'corner_brace'}
        self.exclude(session); self.restore(session)
        self.assertEqual(members, {f: getattr(session.world_result, f) for f in fields})
        self.assertEqual(records, {k: v for k, v in session.member_elevations.records.items() if v.role != 'corner_brace'})

    def rejected_catalogue(self, transform):
        session = self.session(); self.exclude(session)
        original = elevation._produce_corner_brace_elevation_bindings
        observed = []
        def produce(current, records, **kwargs):
            current, kwargs = transform(current, kwargs)
            result = original(current, records, **kwargs)
            observed.append(result.source_elevation_bindings)
            return result
        old_records = dict(session.member_elevations.records)
        with patch.object(elevation, '_produce_corner_brace_elevation_bindings', produce):
            self.restore(session)
        after = session.member_elevations.records
        self.assertEqual(set(old_records), set(after))
        self.assertEqual({k: r.value_mm for k, r in old_records.items()}, {k: r.value_mm for k, r in after.items()})
        zero, = tuple(r for r in after.values() if r.role == 'corner_brace' and r.value_mm == 0)
        self.assertEqual('requires_review', zero.status)
        self.assertNotEqual('來源已排除', zero.reason)
        self.assertTrue(session.missing_elevations())
        self.assertTrue(observed)
        return session

    def test_missing_current_catalogue_preserves_zero_record_for_review(self):
        self.rejected_catalogue(lambda current, kwargs: (replace(current,
            source_member_catalogue=tuple(p for p in current.source_member_catalogue if p[0] != 'corner_brace')), kwargs))

    def test_ambiguous_catalogue_targets_do_not_choose_first(self):
        def duplicate(current, kwargs):
            row, = tuple(p for p in current.source_member_catalogue if p[0] == 'corner_brace')
            return replace(current, source_member_catalogue=(*current.source_member_catalogue,
                (row[0], replace(row[1], id='second-source-alternative')))), kwargs
        self.rejected_catalogue(duplicate)

    def test_missing_operation_mapping_does_not_restore_by_name(self):
        self.rejected_catalogue(lambda current, kwargs: (current, {**kwargs, '_current_views': ()}))

    def test_cross_operation_token_is_rejected(self):
        self.rejected_catalogue(lambda current, kwargs: (current, {**kwargs,
            '_operation': _CornerBraceReplayOperation(source_fingerprint=current.source_fingerprint)}))

    def test_atomic_coverage_gap_is_rejected(self):
        def broken(current, kwargs):
            view, = kwargs['_current_views']
            first = replace(view.intervals[0], atoms=())
            return current, {**kwargs, '_current_views': (replace(view, intervals=(first, *view.intervals[1:])),)}
        self.rejected_catalogue(broken)

    def test_wrong_root_trace_is_rejected(self):
        def broken(current, kwargs):
            view, = kwargs['_current_views']
            return current, {**kwargs, '_current_views': (replace(view, root_key='corner_brace:OTHER'),)}
        self.rejected_catalogue(broken)

    def test_unknown_authority_is_not_upgraded_by_restore(self):
        def broken(current, kwargs):
            view, = kwargs['_current_views']
            return current, {**kwargs, '_current_views': (replace(view, context=replace(view.context, authority='unknown')),)}
        self.rejected_catalogue(broken)

    def test_excluded_activity_trace_cannot_revive_a_source(self):
        def broken(current, kwargs):
            view, = kwargs['_current_views']
            return current, {**kwargs, '_current_views': (replace(view, context=replace(view.context, activity='excluded')),)}
        self.rejected_catalogue(broken)

    def test_different_role_does_not_claim_corner_catalogue_owner(self):
        self.rejected_catalogue(lambda current, kwargs: (replace(current, source_member_catalogue=tuple(
            ('beam' if role == 'corner_brace' else role, member) for role, member in current.source_member_catalogue)), kwargs))

    def test_rebuild_failure_has_zero_adopt_commit_and_no_live_mutation(self):
        session = self.session(); self.exclude(session)
        before = session.serialize_review_state(); revision = session.revision
        with patch.object(elevation, '_produce_corner_brace_elevation_bindings', side_effect=RuntimeError('rebuild failed')), \
             patch.object(session, '_adopt_source_exclusion_plan', side_effect=AssertionError('adopt forbidden')) as adopt, \
             patch.object(session, 'commit_source_exclusion_plan', side_effect=AssertionError('commit forbidden')) as commit, \
             patch.object(session, 'apply_candidate_change', side_effect=AssertionError('automatic forbidden')) as automatic:
            item, = tuple(i for i in session.review_items if i.role == 'corner_brace' and i.status == 'excluded')
            with self.assertRaisesRegex(RuntimeError, 'rebuild failed'):
                session.plan_source_exclusion_for_item(item)
            self.assertEqual((0, 0, 0), (adopt.call_count, commit.call_count, automatic.call_count))
        self.assertEqual(before, session.serialize_review_state()); self.assertEqual(revision, session.revision)

    def test_source_without_any_current_body_keeps_both_records_for_review(self):
        session = self.rejected_catalogue(lambda current, kwargs: (replace(current,
            corner_braces=(), corner_brace_relationship_assessments=(),
            source_member_catalogue=tuple(p for p in current.source_member_catalogue if p[0] != 'corner_brace')), kwargs))
        self.assertFalse(session.world_result.corner_braces)
        self.assertTrue(all(r.status == 'requires_review' for r in session.member_elevations.records.values() if r.role == 'corner_brace'))

    def test_missing_catalogue_does_not_disable_the_independent_unique_formal_owner(self):
        session = self.rejected_catalogue(lambda current, kwargs: (replace(current,
            source_member_catalogue=tuple(p for p in current.source_member_catalogue if p[0] != 'corner_brace')), kwargs))
        self.assertEqual(-3000, session.elevation('corner_brace', 'CB1').value_mm)

    def test_new_multiple_relationship_stop_does_not_offer_relationship_selection(self):
        import ezdxf
        doc = ezdxf.readfile(self.fixture.path)
        handle = doc.modelspace().add_line((900., -500.), (900., 800.),
            dxfattribs={'layer': 'STRUT'}).dxf.handle
        doc.saveas(self.fixture.path)
        session = self.fixture.workflow()
        item, = tuple(i for i in session.review_items if i.role == 'corner_brace' and i.status == 'unresolved')
        plan = session.plan_corner_brace_repair(item)
        strut, = tuple(s for s in session.world_result.struts if s.source_handles == (handle,))
        self.assertFalse(tuple(c for c in plan.candidates if c.target_strut_id == strut.id))
        self.assertFalse(tuple(
            candidate for candidate in plan.candidates
            if candidate.kind == 'body_relationship_selection'
        ))
        stopped = tuple(
            evidence for evidence in session.world_result._corner_brace_admission_evidence
            if 'multiple_finite_relationships' in evidence.rejection_reasons
        )
        self.assertTrue(stopped)
        self.assertFalse(session.world_result.corner_braces)

    def test_same_fingerprint_excluded_cache_is_rejected_after_source_restoration(self):
        session = self.session(); self.exclude(session)
        excluded = session.world_result
        self.restore(session)
        self.assertEqual(excluded.source_fingerprint, session.world_result.source_fingerprint)
        self.assertIsNone(session._valid_initial_world_result(excluded))
        self.assertTrue(all(r.status == 'active' for r in session.member_elevations.records.values()
                            if r.role == 'corner_brace'))


if __name__ == '__main__':
    unittest.main()
