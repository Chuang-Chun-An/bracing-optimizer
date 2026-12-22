"""Task 3: shared draft, final qualification and atomic live Workflow publish."""
from copy import copy, deepcopy
from dataclasses import is_dataclass, replace
from collections.abc import Mapping
import unittest
from unittest.mock import patch

import tests.test_double_waler_state as source_fixtures
from tests.test_dxf_manual_double_support import workflow, strut, pair as support_pair
from tests.test_waler_pair_projection import source_result, pair_for
from dxf_import.candidate_points import CandidatePointStore
from dxf_import.models import DXFImportError, ManualDoubleSupportPair
from dxf_import.waler_pair_models import (
    WalerPairSettings, WalerPairDefinition, WalerPairDraftChanges, WalerPairState,
    waler_source_reference, parse_waler_pair_settings, serialize_waler_pair_settings,
)


def mixed_session():
    base = source_result()
    fourth = replace(base.walers[2], id='W4', source_handles=('HW4',),
                     start=(30000., -2000.), end=(30000., 5000.),
                     world_start=(30000., -2000.), world_end=(30000., 5000.))
    supports = []
    for identifier, y in (('S1', 0.), ('S2', 1280.)):
        member = strut(identifier, y)
        supports.append(replace(member, start=(20000., y), end=(30000., y),
            world_start=(20000., y), world_end=(30000., y), from_waler='W3', to_waler='W4'))
    return workflow(replace(base, walers=(*base.walers, fourth), struts=tuple(supports)))


def snapshot(session):
    values = {key: (value.__dict__ if hasattr(value, '__dict__') and not is_dataclass(value) else value)
              for key, value in session.__dict__.items() if key not in {'importer', 'file_path'}}
    view = {key: dict(value) if isinstance(value, Mapping) else value for key, value in session.snapshot.__dict__.items()}
    # The established serializer prunes its own confirmation map. Read its
    # payload on a probe so taking a failure snapshot cannot prune live state.
    probe = copy(session)
    probe.review_confirmations = dict(session.review_confirmations)
    return deepcopy((values, probe.serialize_review_state(), view,
                     session.importer.source_fingerprint, session.importer.tolerances))


class WalerPairWorkflowDraftTests(unittest.TestCase):
    def test_v2_effective_design_and_elevation_survive_atomic_commit(self):
        from bracing_optimizer.domain.member_design import (
            MemberDesignSettings, MemberDesignZone, MemberForm, MemberAssignment, ZoneForms,
        )
        from dxf_import.member_elevations import elevation_identity
        from dxf_import.design_zones import ReviewDesignState
        session = mixed_session()
        current = session.world_result
        settings = MemberDesignSettings(forms=(MemberForm('WF', 'waler', 'H400'),),
            zones=(MemberDesignZone('Z', 'zone', 10, ZoneForms(waler='WF')),),
            assignments=tuple(MemberAssignment(role, elevation_identity(role, member), 'Z')
                for role, members in (('waler', current.walers), ('strut', current.struts)) for member in members))
        session.support_design_state = ReviewDesignState(settings)
        session._rebuild_derived_state()
        ab = pair_for(session.world_result)
        draft = session.add_double_waler_to_draft(session.double_support_settings_draft(), ab)
        session.commit_double_support_settings(draft)
        self.assertEqual(session.support_design_state.settings, settings)
        self.assertEqual({m.material_spec for m in session.world_result.walers}, {'H400'})
        self.assertEqual({session.elevation('waler', m.id).value_mm for m in session.world_result.walers}, {10})
        self.assertTrue(next(r for r in session.waler_pair_draft_projection(session.double_support_settings_draft()).resolutions
                             if r.pair == ab).current_valid)

    def test_two_pages_keep_one_draft_and_commit_once_without_aliases(self):
        session = mixed_session()
        ab = pair_for(session.world_result)
        before, revision = snapshot(session), session.revision
        draft = session.add_double_support_to_draft(session.double_support_settings_draft(), support_pair())
        draft = session.add_double_waler_to_draft(draft, ab)
        self.assertEqual(session.double_support_draft_settings(draft)[0].origin, 'manual')
        found = next(r for r in session.waler_pair_draft_projection(draft).resolutions if r.pair == ab)
        self.assertEqual(found.state, WalerPairState.DRAFT_ADDED)
        self.assertEqual(snapshot(session), before)
        original_elevations, original_store = session.member_elevations, session.candidate_point_store
        original_world = session.world_result
        self.assertTrue(session.commit_double_support_settings(draft).changed)
        self.assertEqual(session.revision, revision+1)
        self.assertEqual(session.manual_double_support_data.definitions, (support_pair(),))
        self.assertEqual(session.waler_pair_settings.manual_pairs, (ab,))
        self.assertIsNot(session.member_elevations, original_elevations)
        self.assertIsNot(session.candidate_point_store, original_store)
        self.assertIsNot(session.world_result.layer_classification, original_world.layer_classification)
        with self.assertRaises(DXFImportError):
            session.commit_double_support_settings(draft)

    def test_c_only_can_be_added_committed_and_retained_then_removed_before_repairing_partner(self):
        session = mixed_session()
        current = session.world_result
        second = current.walers[1]
        session.world_result = replace(current, walers=(current.walers[0],
            replace(second, end=(10000., 5010.), world_end=(10000., 5010.)), *current.walers[2:]))
        ab, ac = pair_for(session.world_result), pair_for(session.world_result, 0, 2)
        draft = session.double_support_settings_draft()
        assessed = session.assess_double_waler_addition(draft, ab)
        self.assertTrue(assessed.can_add)
        self.assertFalse(assessed.current_valid)
        session.commit_double_support_settings(session.add_double_waler_to_draft(draft, ab))
        with self.assertRaises(DXFImportError):
            session.add_double_waler_to_draft(session.double_support_settings_draft(), ac)
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), ab, origin='manual')
        draft = session.add_double_waler_to_draft(draft, ac)
        self.assertEqual(session.waler_pair_settings.manual_pairs, (ab,))
        session.commit_double_support_settings(draft)
        self.assertEqual(session.waler_pair_settings.manual_pairs, (ac,))
        self.assertIn(ab, session.waler_pair_settings.excluded_auto_pairs)

    def test_new_add_remove_and_committed_remove_readd_are_exact_noops(self):
        session = mixed_session()
        ab = pair_for(session.world_result)
        before = snapshot(session)
        draft = session.add_double_waler_to_draft(session.double_support_settings_draft(), ab)
        draft = session.remove_double_waler_from_draft(draft, ab, origin='manual')
        self.assertFalse(session.commit_double_support_settings(draft).changed)
        self.assertEqual(snapshot(session), before)
        session.commit_double_support_settings(session.add_double_waler_to_draft(session.double_support_settings_draft(), ab))
        before = snapshot(session)
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), ab, origin='manual')
        draft = session.add_double_waler_to_draft(draft, ab)
        self.assertFalse(session.commit_double_support_settings(draft).changed)
        self.assertEqual(snapshot(session), before)

    def test_stale_full_owner_baseline_revision_fingerprint_policy_and_token_are_rejected(self):
        variants = [
            lambda s: setattr(s, 'revision', s.revision+1),
            lambda s: setattr(s.importer, 'source_fingerprint', 'B'*64),
            lambda s: setattr(s, 'world_result', replace(s.world_result, source_fingerprint='B'*64)),
            lambda s: s.review_confirmations.update({'new': 'confirmation'}),
            lambda s: s.double_support_decisions.update({support_pair().identity: False}),
            lambda s: setattr(s, 'waler_pair_settings', WalerPairSettings(excluded_auto_pairs=(pair_for(s.world_result),))),
            lambda s: s.world_result.layer_classification.update({'changed': 'beam'}),
            lambda s: setattr(s.importer, 'tolerances', replace(s.importer.tolerances, endpoint_tolerance_mm=3.)),
            lambda s: s.candidate_point_store.rebuild(()),
        ]
        for index, mutate in enumerate(variants):
            session = mixed_session()
            draft = session.add_double_waler_to_draft(session.double_support_settings_draft(), pair_for(session.world_result))
            mutate(session)
            before = snapshot(session)
            with self.subTest(index=index), self.assertRaises(DXFImportError):
                session.commit_double_support_settings(draft)
            self.assertEqual(snapshot(session), before)
        session = mixed_session()
        draft = session.double_support_settings_draft()
        with self.assertRaises(DXFImportError):
            session.commit_double_support_settings(replace(draft, operation_token=''))

    def test_forged_overlap_missing_reference_and_nonexistent_exclusion_commit_neither_page(self):
        session = mixed_session()
        ab, ac = pair_for(session.world_result), pair_for(session.world_result, 0, 2)
        draft = session.add_double_support_to_draft(session.double_support_settings_draft(), support_pair())
        bad = [WalerPairDraftChanges(added=(ab, ac)), WalerPairDraftChanges(excluded=(ab,)),
               WalerPairDraftChanges(removed=(ab,)), WalerPairDraftChanges(added=(ab, ab))]
        before = snapshot(session)
        with self.assertRaises(DXFImportError):
            session.add_double_waler_to_draft(draft, 'arbitrary text')
        for changes in bad:
            with self.subTest(changes=changes), self.assertRaises(DXFImportError):
                session.commit_double_support_settings(replace(draft, waler_changes=changes))
            self.assertEqual(snapshot(session), before)
        # A support failure cannot publish an otherwise valid Waler addition.
        draft = session.add_double_waler_to_draft(session.double_support_settings_draft(), ab)
        forged = replace(draft, manual_pairs=(ManualDoubleSupportPair(('missing',), ('other',)),))
        with self.assertRaises(DXFImportError):
            session.commit_double_support_settings(forged)
        self.assertEqual(snapshot(session), before)

    def test_unresolved_manual_is_removable_by_saved_key_and_does_not_guess_occupancy(self):
        session = mixed_session()
        ab, ac = pair_for(session.world_result), pair_for(session.world_result, 0, 2)
        session.waler_pair_settings = WalerPairSettings(manual_pairs=(ab,))
        session.world_result = replace(session.world_result,
            walers=tuple(m for m in session.world_result.walers if m.id != 'W2'))
        draft = session.double_support_settings_draft()
        self.assertTrue(session.assess_double_waler_addition(draft, ac).can_add)
        draft = session.remove_double_waler_from_draft(draft, ab, origin='manual')
        draft = session.add_double_waler_to_draft(draft, ac)
        session.commit_double_support_settings(draft)
        self.assertEqual(session.waler_pair_settings.manual_pairs, (ac,))
        self.assertIn(ab, session.waler_pair_settings.excluded_auto_pairs)

    def test_quarantine_preserves_raw_on_support_only_commit_and_blocks_waler_edits(self):
        session = mixed_session()
        raw = {'format_version': 77, 'future': [None, {'opaque': 3}]}
        session.waler_pair_settings = parse_waler_pair_settings({'double_waler_settings': raw})
        draft = session.add_double_support_to_draft(session.double_support_settings_draft(), support_pair())
        with self.assertRaises(DXFImportError):
            session.add_double_waler_to_draft(draft, pair_for(session.world_result))
        session.commit_double_support_settings(draft)
        self.assertEqual(serialize_waler_pair_settings(session.waler_pair_settings), raw)
        self.assertEqual(session.manual_double_support_data.definitions, (support_pair(),))

    def test_support_stays_strict_and_keeps_one_endpoint_occupation(self):
        session = mixed_session()
        current = session.world_result
        second = current.struts[1]
        session.world_result = replace(current, struts=(current.struts[0], replace(second,
            end=(second.end[0]+6., second.end[1]), world_end=(second.end[0]+6., second.end[1]))))
        with self.assertRaises(DXFImportError):
            session.add_double_support_to_draft(session.double_support_settings_draft(), support_pair())
        session.manual_double_support_data = replace(session.manual_double_support_data, definitions=(support_pair(),))
        session.world_result = replace(current, struts=(current.struts[0],))
        session._rebuild_derived_state()
        choices, unavailable = session.double_support_addition_options(session.double_support_settings_draft())
        self.assertIn('S1', unavailable)
        self.assertFalse(any(member.id == 'S1' for member in choices))

    def test_final_recheck_ignores_earlier_assessment_and_external_dirty_project_history_stay_unchanged(self):
        session = mixed_session()
        ab = pair_for(session.world_result)
        draft = session.add_double_waler_to_draft(session.double_support_settings_draft(), ab)
        before = snapshot(session)
        external = {'dirty': False, 'project_rows': [{'SharedLayoutGroup': 'existing'}], 'history': [1, 2]}
        external_before = deepcopy(external)
        from bracing_optimizer.application.waler_group_contract import WalerGroupContract, WalerGroupIssue
        bad = WalerGroupContract(issues=(WalerGroupIssue('WALER_GROUP_BOTH_CONNECTED', 'private', (), 'unsafe'),))
        with patch('dxf_import.waler_pair_projection.build_waler_group_contract', return_value=bad), self.assertRaises(DXFImportError):
            session.commit_double_support_settings(draft)
        self.assertEqual(snapshot(session), before)
        self.assertEqual(external, external_before)

    def test_b_appearing_only_after_private_rebuild_rejects_both_pages(self):
        session = mixed_session()
        draft = session.add_double_support_to_draft(session.double_support_settings_draft(), support_pair())
        draft = session.add_double_waler_to_draft(draft, pair_for(session.world_result))
        before = snapshot(session)
        original = type(session)._rebuild_derived_state
        def late_relationship(prepared, *args, **kwargs):
            original(prepared, *args, **kwargs)
            member = prepared.world_result.struts[0]
            member = replace(member, start=(0., 0.), end=(10000., 0.),
                world_start=(0., 0.), world_end=(10000., 0.), from_waler='W1', to_waler='W2')
            prepared.world_result = replace(prepared.world_result, struts=(member, *prepared.world_result.struts[1:]))
        with patch.object(type(session), '_rebuild_derived_state', late_relationship), self.assertRaises(DXFImportError):
            session.commit_double_support_settings(draft)
        self.assertEqual(snapshot(session), before)


class WalerPairWorkflowPermissionTests(unittest.TestCase):
    def setUp(self):
        fixture = source_fixtures.DoubleWalerParentLifecycleTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.session = fixture.workflow
        self.children = tuple(sorted(fixture.children(self.session.world_result), key=lambda m: m.start[1]))
        self.ab = WalerPairDefinition(*(waler_source_reference(m, self.session.world_result.layer_classification) for m in self.children))

    def test_forged_manual_cannot_replace_auto_without_explicit_exclusion(self):
        session = self.session
        draft = replace(session.double_support_settings_draft(), waler_changes=WalerPairDraftChanges(added=(self.ab,)))
        before = snapshot(session)
        with self.assertRaises(DXFImportError):
            session.commit_double_support_settings(draft)
        self.assertEqual(snapshot(session), before)

    def test_quarantine_also_locks_legacy_unpair_api_and_forged_legacy_draft(self):
        session = self.session
        session.waler_pair_settings = parse_waler_pair_settings({'double_waler_settings': {'format_version': 9}})
        draft = session.double_support_settings_draft()
        assembly = self.children[0].double_waler.assembly_key
        before = snapshot(session)
        with self.assertRaises(DXFImportError):
            session.unpair_double_waler_in_draft(draft, assembly)
        with self.assertRaises(DXFImportError):
            session.commit_double_support_settings(replace(draft, unpair_double_walers=(assembly,)))
        self.assertEqual(snapshot(session), before)

    def test_workflow_complete_exact_child_lifecycle_and_safe_unconnected_third(self):
        session = self.session
        # Supply an independent existing-centerline Waler fact with no formal
        # relationships. The original imported third already has a Strut and
        # therefore is a B-blocking both-connected counterexample below.
        extra = replace(source_result().walers[-1], id='independent', start=(0., 3000.), end=(20000., 3000.),
            world_start=(0., 3000.), world_end=(20000., 3000.))
        session.world_result = replace(session.world_result, walers=(*session.world_result.walers, extra))
        session._rebuild_derived_state()
        independent = waler_source_reference(extra, session.world_result.layer_classification)
        ac = WalerPairDefinition(waler_source_reference(self.children[0], session.world_result.layer_classification), independent)
        wrong = WalerPairDefinition(waler_source_reference(self.children[1], session.world_result.layer_classification), independent)
        revision = session.revision
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), self.ab, origin='auto')
        session.commit_double_support_settings(draft)
        self.assertIn(self.ab, session.waler_pair_settings.excluded_auto_pairs)
        self.assertFalse(session.world_result.double_waler_state.suppressed_assemblies)  # no dual-write
        self.assertFalse(next(m for m in session.world_result.walers if m.id == self.children[1].id).has_available_layout_line)
        session.commit_double_support_settings(session.add_double_waler_to_draft(session.double_support_settings_draft(), self.ab))
        self.assertIn(self.ab, session.waler_pair_settings.manual_pairs)
        self.assertIn(self.ab, session.waler_pair_settings.excluded_auto_pairs)
        far = next(m for m in session.world_result.walers if m.id == self.children[1].id)
        self.assertEqual(far.engineering_line_authority, 'paired_face')
        self.assertFalse(any(far.id in (s.from_waler, s.to_waler) for s in session.world_result.struts))
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), self.ab, origin='manual')
        with self.assertRaises(DXFImportError):
            session.add_double_waler_to_draft(draft, wrong)
        draft = session.add_double_waler_to_draft(draft, ac)
        session.commit_double_support_settings(draft)
        self.assertEqual(session.waler_pair_settings.manual_pairs, (ac,))
        self.assertFalse(any(m.engineering_line_authority.startswith('paired_') for m in session.world_result.walers))
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), ac, origin='manual')
        draft = session.add_double_waler_to_draft(draft, self.ab)
        session.commit_double_support_settings(draft)
        self.assertEqual(next(m for m in session.world_result.walers if m.id == far.id).engineering_line_authority, 'paired_face')
        self.assertEqual(session.revision, revision+4)

    def test_imported_connected_third_is_b_blocked_even_with_two_independent_lines(self):
        session = self.session
        third = next(m for m in session.world_result.walers if m not in self.children)
        ac = WalerPairDefinition(waler_source_reference(self.children[0], session.world_result.layer_classification),
                                waler_source_reference(third, session.world_result.layer_classification))
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), self.ab, origin='auto')
        assessed = session.assess_double_waler_addition(draft, ac)
        self.assertFalse(assessed.can_add)
        self.assertIn('WALER_GROUP_BOTH_CONNECTED', {i.code for i in assessed.issues})

    def test_any_stage_or_prepublication_failure_isolates_all_owners_and_importer(self):
        session = self.session
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), self.ab, origin='auto')
        draft = session.add_double_waler_to_draft(draft, self.ab)
        before = snapshot(session)
        importer = session.importer
        importer_before = (importer.source_fingerprint, importer.tolerances,
                           tuple(str(e.dxf.all_existing_dxf_attribs()) for e in importer._document.modelspace()))
        hooks = ('dxf_import.waler_pair_projection._permission_proofs',
                 'dxf_import.candidate_points.associate_components_to_struts',
                 'dxf_import.review_workflow.build_problem_records',
                 'dxf_import.review_workflow.build_review_items',
                 'dxf_import.review_workflow.valid_review_confirmations',
                 'dxf_import.review_workflow.DXFReviewWorkflow._mutation_result')
        for hook in hooks:
            with self.subTest(hook=hook), patch(hook, side_effect=RuntimeError('late settings failure')):
                with self.assertRaisesRegex(RuntimeError, 'late settings failure'):
                    session.commit_double_support_settings(draft)
            self.assertEqual(snapshot(session), before)
            self.assertIs(session.importer, importer)
        # A real mutable owner writes first, then fails: its generation and
        # nested indices must remain private even this late in the transaction.
        rebuild = CandidatePointStore.rebuild
        def failing_store(store, *args, **kwargs):
            rebuild(store, *args, **kwargs)
            raise RuntimeError('cache failed after rebuilding')
        with patch.object(CandidatePointStore, 'rebuild', failing_store), self.assertRaisesRegex(RuntimeError, 'cache failed'):
            session.commit_double_support_settings(draft)
        self.assertEqual(snapshot(session), before)
        self.assertEqual((importer.source_fingerprint, importer.tolerances,
            tuple(str(e.dxf.all_existing_dxf_attribs()) for e in importer._document.modelspace())), importer_before)

    def test_after_rebuild_late_baseline_change_prevents_publish_without_rolling_back_external_change(self):
        session = self.session
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), self.ab, origin='auto')
        world, settings = session.world_result, session.waler_pair_settings
        original = type(session)._mutation_result
        def concurrent_edit(prepared, *args, **kwargs):
            result = original(prepared, *args, **kwargs)
            session.review_confirmations['later-independent-change'] = 'new'
            return result
        with patch.object(type(session), '_mutation_result', concurrent_edit), self.assertRaises(DXFImportError):
            session.commit_double_support_settings(draft)
        self.assertIs(session.world_result, world)
        self.assertEqual(session.waler_pair_settings, settings)
        self.assertEqual(session.review_confirmations['later-independent-change'], 'new')


if __name__ == '__main__':
    unittest.main()
