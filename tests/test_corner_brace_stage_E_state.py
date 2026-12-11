"""Stage E elevation, confirmation and cache safety, without activation."""
from dataclasses import asdict, replace
import copy
import json
from types import SimpleNamespace
import unittest

from dxf_import.member_elevations import MemberElevations, elevation_identity
from dxf_import.review_confirmation import confirm_review_item, review_confirmation_signature, review_item_is_confirmed
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.models import GeometryTolerances
from dxf_import.validation import build_review_items
from tests.corner_brace_review_fixtures import load_fixture, load_canonical_review
from tests.test_corner_brace_elevation_transition import transition_pair


class RealElevationCorpusTests(unittest.TestCase):
    def test_52_Y1A_actual_operation_transitions_not_saved_geometry_substitution(self):
        from tests.corner_brace_elevation_fixtures import real_Y1A_transition
        evidence = real_Y1A_transition()
        self.assertEqual(52, evidence['subjects'])
        self.assertEqual((0, 0, 0), evidence['canonical_calls'])
        self.assertTrue(evidence['expired_operation_rejected'])

    def test_Y1A_exclusion_and_restore_need_new_operation_and_never_revive_excluded_owner(self):
        from tests.corner_brace_elevation_fixtures import real_Y1A_transition
        from dxf_import.models import ExcludedSource
        tokens=[]
        excluded=real_Y1A_transition(excluded_sources=(ExcludedSource('corner_brace',('CD52C',)),),_test_tokens=tokens)
        restored=real_Y1A_transition(_test_tokens=tokens)
        self.assertEqual(2,len(excluded['excluded_rows']))
        self.assertEqual(50,len(excluded['rows']))
        self.assertEqual(52,len(restored['rows']))
        self.assertEqual(2,len(tokens));self.assertIsNot(tokens[0],tokens[1])

    def test_52_historical_Y29_saved_compatibility_never_claims_runtime_authority(self):
        from dxf_import.corner_brace_elevation import _finite_rails, _relationship, _produce_corner_brace_elevation_bindings
        corpus = next(r['state'] for r in load_fixture('saved-review-corpus.json.gz') if r['label']=='project_cases/123/project.json')
        original = copy.deepcopy(corpus)
        current = load_canonical_review('Y29_test')['world_result']  # Frozen JSON; no excluded DXF access.
        before = MemberElevations(corpus['center_elevations'])
        corner = tuple(r for r in before.records.values() if r.role=='corner_brace')
        self.assertEqual(52, len(corner))
        for record in corner:
            old, = tuple(m for m in corpus['converted']['corner_braces']
                if m['body_geometry_evidence'] and json.loads(record.identity)[1]==m['body_geometry_evidence']['signature'])
            key = (_finite_rails(old['body_geometry_evidence']), _relationship(old['relationship_assessment']))
            matches = tuple(m for m in current.corner_braces if m.body_geometry_evidence.group_key==old['body_geometry_evidence']['group_key']
                and (_finite_rails(asdict(m.body_geometry_evidence)), _relationship(asdict(m.relationship_assessment)))==key)
            self.assertEqual(1, len(matches))
        unchanged = _produce_corner_brace_elevation_bindings(current, tuple(before.records.values()),
            _saved_state=corpus, _operation=object())
        self.assertEqual(current.source_elevation_bindings, unchanged.source_elevation_bindings)
        before.reconcile(unchanged)
        for record in corner:
            self.assertEqual(record, before.records[record.identity])
        self.assertTrue(before.missing())
        self.assertEqual(original, corpus)
        self.assertTrue(all(record.identity not in before.source_bindings for record in corner))


class PhysicalConfirmationTests(unittest.TestCase):
    def fixture(self):
        _, world, record, _ = transition_pair()
        world = replace(world, messages=())
        item, = tuple(i for i in build_review_items(world) if i.role=='corner_brace' and i.status=='recognized')
        return world, item

    def test_physical_key_does_not_inherit_confirmation_after_engineering_fact_changes(self):
        from dxf_import.elevation_context import ElevationContext
        world, item = self.fixture()
        confirmations = confirm_review_item(world, item)
        original = dict(confirmations)
        member = world.corner_braces[0]
        record = next(r for r in (transition_pair()[2],))
        for changed in (
            replace(world, corner_braces=(replace(member, source_width=member.source_width+1),)),
            replace(world, corner_braces=(replace(member, relationship_assessment=replace(member.relationship_assessment,
                strut_source_handles=('OTHER',))),)),
            replace(world, elevation_context=ElevationContext((replace(record,
                identity=elevation_identity('corner_brace',member),value_mm=-3000),))),
        ):
            self.assertFalse(review_item_is_confirmed(changed, item, confirmations))
        self.assertEqual(original, confirmations)
        self.assertTrue(review_item_is_confirmed(world, item, confirmations))

    def test_display_rename_is_not_authority_and_duplicate_formal_subject_cannot_inherit(self):
        world, item = self.fixture(); confirmations=confirm_review_item(world,item)
        renamed=replace(world,corner_braces=(replace(world.corner_braces[0],id='CB99'),))
        renamed_item,=tuple(i for i in build_review_items(renamed) if i.role=='corner_brace' and i.status=='recognized')
        self.assertEqual(review_confirmation_signature(world,item),review_confirmation_signature(renamed,renamed_item))
        collision=replace(world,corner_braces=(*world.corner_braces,replace(world.corner_braces[0],id='CB2')))
        self.assertIsNone(review_confirmation_signature(collision,item))
        self.assertFalse(review_item_is_confirmed(collision,item,confirmations))


class CornerBraceCacheGuardTests(unittest.TestCase):
    def fixture(self):
        _, world, _, _ = transition_pair()
        importer=SimpleNamespace(source_fingerprint=world.source_fingerprint,layer_names=world.layer_names,
            tolerances=GeometryTolerances(),convert=lambda **kwargs:world)
        session=DXFReviewWorkflow(importer,'fixture.dxf')
        session.layer_roles=dict(world.layer_classification)
        return session,world

    def test_missing_stale_policy_and_current_context_reject_cached_body(self):
        session, world=self.fixture()
        self.assertIsNone(session._valid_initial_world_result(world))
        guarded=replace(world,_corner_brace_review_guard=session._corner_brace_cache_guard(world))
        self.assertIs(guarded,session._valid_initial_world_result(guarded))
        self.assertIsNone(session._valid_initial_world_result(replace(guarded,_corner_brace_review_guard=('old',))))
        for change in ('elevation','confirmation','pending','source','tolerances','manual_authority'):
            with self.subTest(change=change):
                other=copy.copy(session)
                if change=='elevation':
                    other.member_elevations=MemberElevations();_,_,record,_=transition_pair()
                    other.member_elevations.records[record.identity]=record
                elif change=='confirmation':other.review_confirmations={'corner_brace:T1':'OLD'}
                elif change=='pending':
                    from dxf_import.models import SourceManualOverride
                    guarded=replace(guarded,pending_manual_overrides=(SourceManualOverride('corner_brace',('T1',)),))
                elif change=='source':other.importer=SimpleNamespace(**{**session.importer.__dict__,'source_fingerprint':'changed'})
                elif change=='tolerances':other.importer=SimpleNamespace(**{**session.importer.__dict__,'tolerances':replace(session.importer.tolerances,endpoint_tolerance_mm=11.)})
                else:other.initial_state={'manual_overrides':[{'explicit':'protected'}]}
                self.assertIsNone(other._valid_initial_world_result(guarded))

    def test_every_remaining_guard_input_change_rejects_the_cached_body(self):
        """Each guard input changes the digest itself, not only some other cache check."""
        from dxf_import.models import ExcludedSource
        from dxf_import.review_workflow import PendingSourceExclusionDraft, ReviewDesignState
        from dxf_import.design_zones import MemberDesignSettings
        session, world = self.fixture()
        guarded = replace(world, _corner_brace_review_guard=session._corner_brace_cache_guard(world))
        self.assertIs(guarded, session._valid_initial_world_result(guarded))
        source = ExcludedSource('corner_brace', ('T1',))
        for change in ('pending_exclusion_draft', 'design_settings', 'independent_subjects',
                       'saved_excluded_sources', 'layer_classification', 'source_elevation_bindings'):
            with self.subTest(change=change):
                other, candidate = copy.copy(session), guarded
                if change == 'pending_exclusion_draft':
                    other._pending_source_exclusion_draft = PendingSourceExclusionDraft(
                        session.revision, str(world.source_fingerprint), 1, (source,))
                elif change == 'design_settings':
                    other.support_design_state = ReviewDesignState(MemberDesignSettings())
                elif change == 'independent_subjects':
                    other._saved_elevation_independent_subjects = frozenset({'corner_brace:T1'})
                elif change == 'saved_excluded_sources':
                    other.initial_state = {**session.initial_state, 'excluded_sources': [asdict(source)]}
                elif change == 'layer_classification':
                    candidate = replace(guarded, layer_classification={
                        **world.layer_classification, 'PROBE-LAYER': 'corner_brace'})
                else:
                    candidate = replace(guarded, source_elevation_bindings=(
                        *guarded.source_elevation_bindings, ('corner_brace:T1', 'corner_brace:OTHER')))
                self.assertNotEqual(guarded._corner_brace_review_guard,
                                    other._corner_brace_cache_guard(candidate))
                self.assertIsNone(other._valid_initial_world_result(candidate))

    def test_runtime_guard_is_not_a_serialized_policy_or_mapping(self):
        session,world=self.fixture();before=world.to_debug_dict()
        guarded=replace(world,_corner_brace_review_guard=session._corner_brace_cache_guard(world))
        self.assertEqual(before,guarded.to_debug_dict())
        self.assertFalse(any(isinstance(x,dict) for x in guarded._corner_brace_review_guard))

    def test_seven_real_paused_payloads_reject_unmarked_cache_without_losing_manual_pending_or_excluded_state(self):
        from unittest.mock import patch
        from dxf_import.source_exclusion import manual_overrides_from_review_state
        fixtures=load_fixture('B1-cached-manual-runtime-resume-payload.json.gz')
        self.assertEqual(7,len(fixtures))
        for name,row in fixtures.items():
            with self.subTest(case=name):
                state=json.loads(json.dumps(row['initial']))
                original=copy.deepcopy(state)
                _,base,_,_=transition_pair()
                base=replace(base,source_fingerprint=state['source_fingerprint'],
                    layer_classification=state['layer_classification'],layer_names=tuple(state['layer_names']))
                importer=SimpleNamespace(source_fingerprint=base.source_fingerprint,layer_names=base.layer_names,
                    tolerances=GeometryTolerances(),convert=lambda **kwargs:base)
                with patch.object(DXFReviewWorkflow,'recognize',side_effect=AssertionError('no implicit adoption')) as automatic:
                    session=DXFReviewWorkflow(importer,'fixture.dxf',initial_state=state,
                        initial_world_result=base,resume_review=True)
                    self.assertIsNone(session.world_result)
                    serialized=json.loads(json.dumps(session.serialize_review_state()))
                    reopened=DXFReviewWorkflow(importer,'fixture.dxf',initial_state=serialized,
                        initial_world_result=base,resume_review=True)
                self.assertEqual(0,automatic.call_count)
                self.assertEqual(MemberElevations(state['center_elevations']).to_data(),reopened.member_elevations.to_data())
                self.assertEqual(manual_overrides_from_review_state(state),manual_overrides_from_review_state(serialized))
                self.assertEqual(session.excluded_sources,reopened.excluded_sources)
                self.assertEqual(state,original)
                self.assertNotIn('_corner_brace_review_guard',serialized)
                self.assertTrue({'_operation','_saved_views','_current_views','alias_registry'}.isdisjoint(serialized))
