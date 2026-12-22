"""Gate A: pure source binding, complete occupancy and existing engineering gates."""
from dataclasses import replace
import unittest

from bracing_optimizer.application.waler_group_contract import (
    require_waler_group_contract,
)
from bracing_optimizer.application.solver_input_builder import SolverInputBuildError, WalerInputBuilder
from dxf_import.elevation_context import ElevationContext
from dxf_import.models import ExcludedSource, Waler, CornerBrace, GeometryTolerances
from dxf_import.waler_identity import WalerSubjectKey
from dxf_import.waler_pair_models import (
    WalerPairDefinition, WalerPairSettings, WalerPairDraftChanges, WalerPairState,
    waler_source_reference, parse_waler_pair_settings,
    serialize_waler_pair_settings,
)
from dxf_import.waler_pair_projection import (
    prepare_waler_pair_settings, assess_waler_pair_addition, classify_waler_group_issue,
)
from dxf_import.waler_pair_permission_context import WalerPairReviewContext
from dxf_import.waler_pair_engineering import pair_engineering_data
from tests.test_dxf_manual_double_support import drawing, strut
from tests.test_dxf_elevation_relations import auxiliary, context as heights


def source_result(*supports):
    current = drawing(*supports)
    third = replace(current.walers[1], id='W3', source_handles=('HW3',),
                    start=(20000., -2000.), end=(20000., 5000.),
                    world_start=(20000., -2000.), world_end=(20000., 5000.))
    return replace(current, source_fingerprint='A' * 64, walers=(*current.walers, third))


def pair_for(result, first=0, second=1):
    return WalerPairDefinition(*(waler_source_reference(result.walers[i], result.layer_classification)
                                 for i in (first, second)))


def review_context(result, token='prepare', revision=0):
    return WalerPairReviewContext(revision, result.source_fingerprint, 'exact-source-baseline', token)


def prepare(result, settings=None, **kwargs):
    return prepare_waler_pair_settings(result, settings or WalerPairSettings(), review_context(result), **kwargs)


def outcome(prepared, pair, origin='manual'):
    return next(item for item in prepared.projection.resolutions if item.pair == pair and item.origin == origin)


class WalerPairProjectionTests(unittest.TestCase):
    def test_active_and_invalid_bound_both_block_third_and_reverse_duplicate(self):
        base = source_result()
        for current in (base, replace(base, walers=(replace(base.walers[0], material_spec='different'), *base.walers[1:]))):
            ab, ac = pair_for(current), pair_for(current, 0, 2)
            settings = WalerPairSettings(manual_pairs=(ab,))
            staged = prepare(current, settings)
            found = outcome(staged, ab)
            self.assertTrue(found.occupies)
            self.assertTrue(found.can_project_group)
            self.assertEqual(staged.projection.occupancy.owner(ab.first), ab)
            for proposed in (ac, WalerPairDefinition(ab.second, ab.first)):
                assessed = assess_waler_pair_addition(current, settings, proposed, review_context(current))
                self.assertFalse(assessed.can_add)
                self.assertEqual(assessed.issues[0].code, 'WALER_PAIR_OCCUPIED')
        self.assertEqual(found.state, WalerPairState.INVALID)

    def test_final_draft_releases_committed_pair_and_new_pair_occupies_only_private_result(self):
        current = source_result()
        ab, ac = pair_for(current), pair_for(current, 0, 2)
        settings = WalerPairSettings(manual_pairs=(ab,))
        draft = WalerPairDraftChanges(removed=(ab,), added=(ac,))
        staged = prepare(current, settings, draft=draft)
        self.assertEqual(outcome(staged, ac).state, WalerPairState.DRAFT_ADDED)
        self.assertEqual(outcome(staged, ab).state, WalerPairState.DRAFT_REMOVED)
        self.assertEqual(staged.projection.occupancy.owner(ac.first), ac)
        self.assertEqual(settings.manual_pairs, (ab,))
        # Even the prepared final draft cannot be reused with changed sources.
        with self.assertRaises(ValueError):
            staged.require_current(replace(current, walers=current.walers[:-1]), settings,
                                   GeometryTolerances(), review_context(current), review_inputs=(None, draft, ()))

    def test_partial_unresolved_and_changed_content_do_not_reserve_live_endpoint(self):
        current = source_result()
        ab, ac = pair_for(current), pair_for(current, 0, 2)
        missing = replace(current, walers=(current.walers[0], current.walers[2]))
        settings = WalerPairSettings(manual_pairs=(ab,))
        staged = prepare(missing, settings, requires_review=(ac,))
        self.assertEqual(outcome(staged, ab).state, WalerPairState.UNRESOLVED)
        self.assertEqual(sum(bool(identifier) for identifier in outcome(staged, ab).member_ids), 1)
        self.assertEqual(outcome(staged, ac).state, WalerPairState.REQUIRES_REVIEW)
        self.assertFalse(staged.projection.occupancy.entries)
        self.assertTrue(assess_waler_pair_addition(missing, settings, ac, review_context(missing)).can_add)
        self.assertEqual(staged.effective_settings, settings)

    def test_restored_sources_create_whole_block_conflict_without_winner_or_raw_loss(self):
        current = source_result()
        ab, ac = pair_for(current), pair_for(current, 0, 2)
        raw = {'format_version': 1, 'manual_pairs': [ab.to_dict(), ac.to_dict()], 'excluded_auto_pairs': []}
        settings = parse_waler_pair_settings({'double_waler_settings': raw})
        missing = replace(current, walers=(current.walers[0], current.walers[2]))
        self.assertEqual(prepare(missing, settings).projection.occupancy.owner(ac.first), ac)
        staged = prepare(current, settings)
        self.assertTrue(staged.projection.quarantine.locked)
        self.assertTrue(all(item.state == WalerPairState.QUARANTINED for item in staged.projection.resolutions))
        self.assertFalse(staged.projection.occupancy.entries)
        self.assertFalse(staged.permissions)
        self.assertEqual(serialize_waler_pair_settings(settings), raw)
        self.assertFalse(assess_waler_pair_addition(current, settings, ab, review_context(current)).can_add)
        with self.assertRaises(ValueError):
            prepare(current, settings, draft=WalerPairDraftChanges(removed=(ab,)))

    def test_changed_content_suppresses_same_manual_and_auto_fallback_without_losing_record(self):
        current = source_result()
        ab = pair_for(current)
        settings = WalerPairSettings(manual_pairs=(ab,))
        staged = prepare(current, settings, requires_review=(ab,))
        self.assertEqual(len(staged.projection.resolutions), 1)
        self.assertEqual(outcome(staged, ab).state, WalerPairState.REQUIRES_REVIEW)
        self.assertFalse(staged.projection.occupancy.entries)
        self.assertFalse(staged.permissions)
        self.assertEqual(staged.effective_settings, settings)

    def test_missing_corrupt_excluded_usage_duplicate_and_overlapping_roots_fail_source_binding(self):
        base = source_result()
        ab = pair_for(base)
        excluded = ExcludedSource('waler', base.walers[0].source_handles)
        variants = [replace(base, excluded_sources=(excluded,)),
                    replace(base, walers=(*base.walers, replace(base.walers[0], id='duplicate'))),
                    replace(base, walers=(*base.walers, replace(base.walers[0], id='overlap', source_handles=('HW1', 'EXTRA')))),
                    replace(base, layer_classification={'STRUT': 'strut', 'WALER': 'beam'})]
        for current in variants:
            with self.subTest(current=current):
                assessed = assess_waler_pair_addition(current, WalerPairSettings(), ab, review_context(current))
                self.assertFalse(assessed.can_add)
                self.assertTrue(any(issue.layer == 'A' for issue in assessed.issues))
        bad = parse_waler_pair_settings({'double_waler_settings': {'format_version': 3}})
        staged = prepare(base, bad)
        self.assertTrue(staged.projection.quarantine.locked)
        self.assertFalse(staged.projection.occupancy.entries)

    def test_stable_source_binding_survives_display_id_and_coordinates_without_geometric_guess(self):
        current = source_result()
        ab = pair_for(current)
        renamed = replace(current, walers=tuple(replace(member, id='new-' + member.id,
                    start=(member.start[0]+12, member.start[1]+3), end=(member.end[0]+12, member.end[1]+3),
                    world_start=(member.world_start[0]+12, member.world_start[1]+3),
                    world_end=(member.world_end[0]+12, member.world_end[1]+3)) for member in current.walers))
        found = outcome(prepare(renamed, WalerPairSettings(manual_pairs=(ab,))), ab)
        self.assertTrue(found.bound)
        self.assertEqual(set(found.member_ids), {'new-W1', 'new-W2'})
        self.assertEqual(pair_for(renamed), ab)

    def test_split_leaf_is_distinct_and_hidden_subject_is_not_selectable(self):
        current = source_result()
        first = current.walers[0]
        leaf = replace(first, split_subject=WalerSubjectKey.fresh('waler:HW1'))
        sibling = replace(leaf, id='W4', split_subject=WalerSubjectKey.fresh('waler:HW1'))
        current = replace(current, walers=(leaf, current.walers[1], sibling))
        ab = pair_for(current)
        self.assertTrue(assess_waler_pair_addition(current, WalerPairSettings(), ab, review_context(current)).can_add)
        from dxf_import.waler_split_state import WalerRootEvidence, WalerNodeInput, WalerSplitOperation, WalerSplitState
        from uuid import uuid4
        root = WalerRootEvidence('waler:HW1', current.source_fingerprint, first.start, first.end, 'WALER')
        node = WalerNodeInput('waler:HW1', first.start, first.end)
        operation = WalerSplitOperation(str(uuid4()), current.source_fingerprint, 'waler:HW1', 'waler:HW1',
            (str(uuid4()), str(uuid4())), 100., 'waler:HW1', 'waler:HW1')
        children = tuple(replace(node, subject=subject) for subject in operation.children)
        hidden = replace(source_result(), waler_splits=WalerSplitState((operation,), (root,), (node, *children)))
        self.assertFalse(assess_waler_pair_addition(hidden, WalerPairSettings(), pair_for(hidden), review_context(hidden)).can_add)

    def test_exact_issue_codes_unknown_fails_closed_and_message_is_irrelevant(self):
        expected = {'MEMBERS': 'A', 'GEOMETRY': 'B', 'AXIS': 'C', 'DIRECTION': 'C',
                    'LENGTH': 'C', 'ELEVATION': 'C', 'MATERIAL': 'C', 'PENDING_CONNECTION': 'C', 'BOTH_CONNECTED': 'B'}
        for suffix, layer in expected.items():
            self.assertEqual(classify_waler_group_issue('WALER_GROUP_' + suffix, 'arbitrary text').layer, layer)
        self.assertEqual(classify_waler_group_issue('NEW_UNRECOGNIZED', '材料 高程').layer, 'B')

    def test_length_five_and_five_point_zero_zero_one_reuses_main_gate(self):
        base = source_result()
        for difference, valid in ((5., True), (5.001, False)):
            member = replace(base.walers[1], end=(10000., 5000.+difference), world_end=(10000., 5000.+difference))
            current = replace(base, walers=(base.walers[0], member, base.walers[2]))
            assessed = assess_waler_pair_addition(current, WalerPairSettings(), pair_for(current), review_context(current))
            self.assertTrue(assessed.can_add)
            self.assertEqual(assessed.current_valid, valid)
            data = pair_engineering_data(current, ('W1', 'W2'))
            if valid:
                self.assertTrue(require_waler_group_contract(data).groups)
            else:
                self.assertEqual(assessed.issues[0].code, 'WALER_GROUP_LENGTH')
                with self.assertRaises(SolverInputBuildError):
                    require_waler_group_contract(data)
                with self.assertRaises(SolverInputBuildError):
                    WalerInputBuilder.build_all(data)
                # A saved C intention gets the same assessment on later projection.
                self.assertEqual(outcome(prepare(current, WalerPairSettings(manual_pairs=(pair_for(current),))),
                                         pair_for(current)).issues, assessed.issues)

    def test_axis_direction_height_and_material_conditions_are_c_and_remain_occupied(self):
        base = source_result()
        first, second, third = base.walers
        cases = [
            (replace(base, walers=(first, replace(second, end=(14000., 5000.), world_end=(14000., 5000.)), third)), 'AXIS'),
            (replace(base, walers=(first, replace(second, start=second.end, end=second.start,
                world_start=second.end, world_end=second.start), third)), 'DIRECTION'),
            (replace(base, elevation_context=heights(('waler', first, 0), ('waler', second, 1))), 'ELEVATION'),
            (replace(base, elevation_context=ElevationContext()), 'ELEVATION'),
            (replace(base, walers=(first, replace(second, material_spec='different'), third)), 'MATERIAL'),
        ]
        for current, code in cases:
            ab = pair_for(current)
            with self.subTest(code=code):
                assessed = assess_waler_pair_addition(current, WalerPairSettings(), ab, review_context(current))
                self.assertTrue(assessed.can_add, assessed.issues)
                self.assertIn('WALER_GROUP_' + code, {i.code for i in assessed.issues})
                self.assertTrue(all(i.layer == 'C' for i in assessed.issues))
                self.assertTrue(outcome(prepare(current, WalerPairSettings(manual_pairs=(ab,))), ab).occupies)
        # Equal blank material follows the existing Main material fallback.
        self.assertTrue(assess_waler_pair_addition(base, WalerPairSettings(), pair_for(base), review_context(base)).current_valid)
        self.assertTrue(WalerInputBuilder.build_all(pair_engineering_data(base, ('W1', 'W2'))))

    def test_zero_one_two_formal_relationships_and_independent_pending(self):
        base = source_result()
        support = strut('S1', 0.)
        cases = [((), True, None), ((replace(support, to_waler='W3'),), True, None),
                 ((support,), False, 'WALER_GROUP_BOTH_CONNECTED')]
        for members, can_add, code in cases:
            current = replace(base, struts=members)
            assessed = assess_waler_pair_addition(current, WalerPairSettings(), pair_for(current), review_context(current))
            self.assertEqual(assessed.can_add, can_add, assessed.issues)
            if code:
                self.assertIn(code, {i.code for i in assessed.issues})
        current = replace(base, struts=(replace(support, to_waler=''),),
            elevation_context=heights(*(('waler', m, 0) for m in base.walers), ('strut', support, 1)))
        assessed = assess_waler_pair_addition(current, WalerPairSettings(), pair_for(current), review_context(current))
        self.assertTrue(assessed.can_add, assessed.issues)
        self.assertIn('WALER_GROUP_PENDING_CONNECTION', {i.code for i in assessed.issues})

    def test_cross_source_missing_independent_line_is_b(self):
        base = source_result()
        current = replace(base, walers=(replace(base.walers[0], contact_face_state='provisional'), *base.walers[1:]))
        assessed = assess_waler_pair_addition(current, WalerPairSettings(), pair_for(current), review_context(current))
        self.assertFalse(assessed.can_add)
        self.assertIn('WALER_PAIR_ENGINEERING_LINE', {i.code for i in assessed.issues})

    def test_effective_review_v2_design_and_empty_form_do_not_use_source_fallback(self):
        from bracing_optimizer.domain.member_design import MemberDesignSettings, MemberForm, MemberDesignZone, MemberAssignment, ZoneForms
        from dxf_import.member_elevations import elevation_identity
        from dxf_import.design_zones import ReviewDesignState
        base = source_result()
        base = replace(base, walers=tuple(replace(m, material_spec='source-'+m.id) for m in base.walers))
        for spec in ('effective', ''):
            settings = MemberDesignSettings(forms=(MemberForm('F', 'waler', spec),),
                zones=(MemberDesignZone('Z', 'zone', 10, ZoneForms(waler='F')),),
                assignments=tuple(MemberAssignment('waler', elevation_identity('waler', m), 'Z') for m in base.walers))
            review = {'support_design_settings': ReviewDesignState(settings).to_data()}
            staged = prepare(base, WalerPairSettings(manual_pairs=(pair_for(base),)), review_state=review)
            self.assertEqual({m.material_spec for m in staged.result.walers}, {spec})
            self.assertEqual({staged.result.elevation_context.reading('waler', m).value_mm for m in staged.result.walers}, {10})
            self.assertTrue(outcome(staged, pair_for(base)).current_valid)
        self.assertEqual({m.material_spec for m in base.walers}, {'source-W1', 'source-W2', 'source-W3'})

    def test_formal_corner_uses_existing_contribution_and_connection_projection(self):
        from dxf_import.elevation_relations import revalidate_elevation_relations
        from bracing_optimizer.application.waler_connection_facts import build_waler_connection_facts
        base = source_result()
        corner = auxiliary(CornerBrace, 'CB1', (10000., 1000.), (9000., 0.))
        support = strut('S1', 0.)
        current = replace(base, corner_braces=(corner,), struts=(support,),
            elevation_context=heights(*(('waler', m, 0) for m in base.walers), ('strut', support, 0), ('corner_brace', corner, 0)))
        current = revalidate_elevation_relations(current, GeometryTolerances())
        self.assertTrue(current.corner_brace_connections)
        data = pair_engineering_data(current, ('W1', 'W2'))
        facts = build_waler_connection_facts(data)
        refs = [r for f in facts.values() for r in f.references if r.role == 'corner_brace']
        self.assertTrue(refs)
        active = [r for r in refs if not r.pending]
        self.assertEqual([(r.member_id, r.endpoint, r.source_key) for r in active],
                         [('S1', 'ToWaler', 'corner_brace:CB1')])
        # Preserve the existing port's inactive-field diagnostics conservatively.
        self.assertTrue(all(r.source_key for r in refs))
        self.assertTrue(data.engineering_constraint_sources.fields)
        assessed = assess_waler_pair_addition(current, WalerPairSettings(), pair_for(current), review_context(current))
        self.assertFalse(assessed.can_add)


if __name__ == '__main__':
    unittest.main()
