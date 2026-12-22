"""Task 4: source-owned groups and exact formal conversion naming, without UI."""
from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import patch

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.solver_input_builder import WalerInputBuilder, SolverInputBuildError
from dxf_import.double_waler_adapter import prepare_double_waler_group
from dxf_import.double_waler_models import DoubleWalerState
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.models import (
    Beam, Column, CornerBrace, DXFImportError, ExcludedSource, GeometryTolerances, ValidationMessage,
)
from dxf_import.waler_group_projection import project_waler_groups
from dxf_import.waler_pair_models import WalerPairSettings, WalerPairDefinition, parse_waler_pair_settings
from dxf_import.waler_pair_permission_context import evidence_signature
from dxf_import.waler_pair_projection import bind_waler_pair_sources
from tests.test_double_waler_sources import source_group
from tests.test_dxf_manual_double_support import workflow, pair as support_pair
from tests.test_dxf_elevation_relations import auxiliary
from tests.test_waler_pair_projection import source_result, pair_for, prepare, outcome
from tests.test_waler_pair_workflow import mixed_session, snapshot


def automatic_result():
    route = prepare_double_waler_group(source_group(), GeometryTolerances(), 'waler')
    members = tuple(DXFImporter._make_waler(i, candidate) for i, candidate in enumerate(route.candidates, 1))
    return replace(source_result(), walers=members,
                   double_waler_state=DoubleWalerState(tuple(m.double_waler for m in members)))


class WalerGroupProjectionTests(unittest.TestCase):
    def assert_conversion_matches(self, result, existing=None):
        projected = project_waler_groups(result, existing)
        rows, mapping = result.to_project_rows_with_mapping(existing)
        by_id = {row['WalerID']: row for row in rows['walers']}
        for group in projected.groups:
            self.assertEqual(tuple(mapping['waler'][key] for key in group.member_ids), group.project_ids)
            self.assertEqual({by_id[key]['SharedLayoutGroup'] for key in group.project_ids}, {group.group_id})
        self.assertEqual(sum(bool(row['SharedLayoutGroup']) for row in rows['walers']), 2*len(projected.groups))
        return projected, rows

    def test_auto_and_manual_share_formal_projection_without_single_member_mutation(self):
        for base, origin in ((automatic_result(), 'auto'), (source_result(), 'manual')):
            pair = pair_for(base)
            result = replace(base, waler_pair_settings=WalerPairSettings(manual_pairs=(pair,))) if origin == 'manual' else base
            groups, _ = self.assert_conversion_matches(result)
            self.assertEqual(len(groups.groups), 1)
            self.assertEqual(groups.groups[0].origin, origin)
            self.assertEqual(groups.groups[0].pair, pair)
            self.assertTrue(all(m.to_project_row()['SharedLayoutGroup'] == '' for m in result.walers))

    def test_exclusion_legacy_suppression_and_manual_override_use_same_source_pair(self):
        base = automatic_result()
        pair = pair_for(base)
        for excluded in (
            replace(base, waler_pair_settings=WalerPairSettings(excluded_auto_pairs=(pair,))),
            replace(base, double_waler_state=replace(base.double_waler_state,
                suppressed_assemblies=(base.walers[0].double_waler.assembly_key,))),
        ):
            self.assertFalse(self.assert_conversion_matches(excluded)[0].groups)
            manual = replace(excluded, waler_pair_settings=WalerPairSettings(
                manual_pairs=(pair,), excluded_auto_pairs=(pair,)))
            self.assertEqual(self.assert_conversion_matches(manual)[0].groups[0].origin, 'manual')
            self.assertEqual(manual.waler_pair_settings.excluded_auto_pairs, (pair,))

    def test_partial_ambiguous_excluded_and_wrong_usage_sources_never_emit_half_group(self):
        base = source_result()
        settings = WalerPairSettings(manual_pairs=(pair_for(base),))
        for current in (
            replace(base, walers=base.walers[1:]),
            replace(base, walers=(base.walers[2],)),
            replace(base, walers=(*base.walers, replace(base.walers[0], id='duplicate'))),
            replace(base, walers=(base.walers[0], replace(base.walers[1], id=base.walers[0].id))),
            replace(base, excluded_sources=(ExcludedSource('waler', base.walers[0].source_handles),)),
            replace(base, layer_classification={'WALER': 'beam'}),
        ):
            with self.subTest(ids=tuple(m.id for m in current.walers)):
                self.assertFalse(self.assert_conversion_matches(replace(current, waler_pair_settings=settings))[0].groups)

    def test_requires_review_and_whole_block_quarantine_disable_auto_fallback(self):
        base = automatic_result()
        pair = pair_for(base)
        for current in (
            replace(base, waler_pair_settings=WalerPairSettings(manual_pairs=(pair,)),
                    waler_pairs_requires_review=(pair,)),
            replace(base, waler_pair_settings=parse_waler_pair_settings(
                {'double_waler_settings': {'format_version': 99, 'future': ['preserve']}})),
            replace(base, waler_pair_settings=parse_waler_pair_settings(
                {'double_waler_settings': {'format_version': 1, 'manual_pairs': [None]}})),
        ):
            self.assertFalse(self.assert_conversion_matches(current)[0].groups)
        base = source_result()
        conflict = replace(base, waler_pair_settings=WalerPairSettings(
            manual_pairs=(pair_for(base), pair_for(base, 0, 2))))
        self.assertTrue(bind_waler_pair_sources(conflict, conflict.waler_pair_settings).quarantine.locked)
        self.assertFalse(self.assert_conversion_matches(conflict)[0].groups)

    def test_c_invalid_but_bound_keeps_group_and_main_calculation_gate(self):
        base = source_result()
        member = replace(base.walers[1], end=(10000., 5010.), world_end=(10000., 5010.))
        base = replace(base, walers=(base.walers[0], member, base.walers[2]))
        pair = pair_for(base)
        settings = WalerPairSettings(manual_pairs=(pair,))
        prepared = prepare(base, settings)
        assessed = outcome(prepared, pair)
        self.assertTrue(assessed.can_project_group)
        self.assertFalse(assessed.current_valid)
        self.assertTrue(all(issue.layer == 'C' for issue in assessed.issues))
        result = prepared.result
        self.assertEqual(result.waler_pair_settings, settings)
        _, rows = self.assert_conversion_matches(result)
        data = ProjectDataModel(**{table: rows[table] for table in ('walers', 'struts', 'braces')})
        data.member_elevations['walers'] = {row['WalerID']: 0 for row in rows['walers']}
        with self.assertRaises(SolverInputBuildError):
            WalerInputBuilder.build_all(data)

    def test_reserved_names_and_role_group_namespaces_share_conversion_context(self):
        session = mixed_session()
        draft = session.add_double_support_to_draft(session.double_support_settings_draft(), support_pair())
        draft = session.add_double_waler_to_draft(draft, pair_for(session.world_result))
        session.commit_double_support_settings(draft)
        existing = {'walers': [{'WalerID': 'W1', 'SharedLayoutGroup': 'G1'}, {'WalerID': 'W3'}],
                    'struts': [{'StrutID': 'S1', 'SharedLayoutGroup': 'G2'}]}
        before = deepcopy(existing)
        groups, rows = self.assert_conversion_matches(session.result, existing)
        self.assertEqual([row['WalerID'] for row in rows['walers']], ['W2', 'W4', 'W5', 'W6'])
        self.assertEqual(set(groups.groups[0].project_ids), {'W2', 'W4'})
        self.assertEqual(groups.groups[0].group_id, 'G2')
        self.assertEqual({row['SharedLayoutGroup'] for row in rows['struts']}, {'G1'})
        self.assertEqual(existing, before)

    def test_earlier_pair_reorders_g_only_leaving_source_occupancy_partner_and_exclusion(self):
        base = mixed_session().world_result
        early, original = pair_for(base), pair_for(base, 2, 3)
        settings = WalerPairSettings(manual_pairs=(original,), excluded_auto_pairs=(original,))
        current = replace(base, waler_pair_settings=settings)
        first = self.assert_conversion_matches(current)[0].groups[0]
        self.assertEqual(first.group_id, 'G1')
        added = replace(current, waler_pair_settings=settings.with_intents(
            manual_pairs=(WalerPairDefinition(original.second, original.first), early),
            excluded_auto_pairs=settings.excluded_auto_pairs))
        groups, _ = self.assert_conversion_matches(added)
        changed = next(group for group in groups.groups if group.pair == original)
        self.assertEqual(changed.group_id, 'G2')
        self.assertEqual((changed.pair, changed.member_ids), (first.pair, first.member_ids))
        for result in (current, added):
            binding = bind_waler_pair_sources(result, result.waler_pair_settings)
            self.assertEqual(binding.occupancy.owner(original.first), original)
            self.assertEqual(binding.occupancy.owner(original.second), original)
            self.assertEqual(result.waler_pair_settings.excluded_auto_pairs, (original,))

    def test_rename_reorder_and_coordinate_change_rebind_sources_without_using_old_w_ids(self):
        base = source_result()
        pair = pair_for(base)
        changed = replace(base, walers=tuple(replace(member, id='renamed-'+member.id,
            start=(member.start[0]+7, member.start[1]+11), end=(member.end[0]+7, member.end[1]+11))
            for member in reversed(base.walers)), waler_pair_settings=WalerPairSettings(manual_pairs=(pair,)))
        groups, _ = self.assert_conversion_matches(changed)
        self.assertEqual(groups.groups[0].pair, pair)
        self.assertEqual(set(groups.groups[0].member_ids), {'renamed-W1', 'renamed-W2'})
        self.assertEqual(set(groups.groups[0].project_ids), {'W2', 'W3'})

    def test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group(self):
        base = mixed_session().result
        base = replace(base,
            columns=(auxiliary(Column, 'C1', (20001.4, 0.), (20001.4, 100.), associated_strut_id='S1'),),
            beams=(auxiliary(Beam, 'BM1', (21000.4, -10.), (21000.4, 2000.), associated_strut_ids=('S1', 'S2')),),
            corner_braces=(auxiliary(CornerBrace, 'CB1', (1.4, 2.6), (33.6, 44.1)),))
        baseline = base.to_project_rows()
        current = replace(base, waler_pair_settings=WalerPairSettings(manual_pairs=(pair_for(base),)))
        _, rows = self.assert_conversion_matches(current)
        for row in rows['walers']:
            row['SharedLayoutGroup'] = ''
        self.assertEqual(rows, baseline)

    def test_projection_reads_without_assessment_refresh_recognition_or_mutation(self):
        session = mixed_session()
        session.commit_double_support_settings(session.add_double_waler_to_draft(
            session.double_support_settings_draft(), pair_for(session.world_result)))
        before = snapshot(session)
        signature = evidence_signature(session.result)
        with patch('dxf_import.waler_pair_projection.prepare_waler_pair_settings', side_effect=AssertionError), \
             patch('dxf_import.waler_pair_projection.derive_configured_double_waler_contacts', side_effect=AssertionError), \
             patch('dxf_import.waler_pair_projection.build_waler_group_contract', side_effect=AssertionError), \
             patch.object(DXFImporter, 'convert', side_effect=AssertionError), \
             patch.object(WalerInputBuilder, 'build_all', side_effect=AssertionError):
            for _ in range(3):
                self.assert_conversion_matches(session.result)
        self.assertEqual(snapshot(session), before)
        self.assertEqual(evidence_signature(session.result), signature)

    def test_draft_is_invisible_until_commit_then_same_snapshot_carries_intentions(self):
        session = mixed_session()
        pair = pair_for(session.world_result)
        draft = session.add_double_waler_to_draft(session.double_support_settings_draft(), pair)
        self.assertFalse(project_waler_groups(session.result).groups)
        session.commit_double_support_settings(draft)
        self.assertEqual(session.result.waler_pair_settings, session.waler_pair_settings)
        self.assertEqual(session.world_result.waler_pair_settings, session.waler_pair_settings)
        self.assertEqual(self.assert_conversion_matches(session.result)[0].groups[0].pair, pair)
        removal = session.remove_double_waler_from_draft(session.double_support_settings_draft(), pair, origin='manual')
        self.assertTrue(project_waler_groups(session.result).groups)
        session.commit_double_support_settings(removal)
        self.assertFalse(self.assert_conversion_matches(session.result)[0].groups)
        self.assertEqual(session.waler_pair_settings.excluded_auto_pairs, (pair,))
        debug = session.result.to_debug_dict()
        for key in ('waler_pair_settings', 'waler_pairs_requires_review', 'double_waler_settings'):
            self.assertNotIn(key, debug)

    def test_group_display_does_not_bypass_missing_elevations_or_blocking_line_gate(self):
        base = source_result()
        pair = pair_for(base)
        settings = WalerPairSettings(manual_pairs=(pair,))
        probe = workflow(base)
        session = type(probe)(probe.importer, probe.file_path,
            initial_state={'review_state_version': 2, 'source_fingerprint': base.source_fingerprint},
            initial_world_result=replace(base, elevation_context=ElevationContext()), resume_review=True)
        session.waler_pair_settings = settings
        session._rebuild_derived_state()
        self.assertTrue(project_waler_groups(session.result).groups)
        self.assertTrue(session.completion_status().missing_elevations)
        self.assertFalse(session.completion_status().can_import)
        blocked = replace(session.result,
            walers=(replace(session.result.walers[0], contact_face_state='provisional'), *session.result.walers[1:]),
            messages=(ValidationMessage('error', 'WALER_ENGINEERING_LINE_FAILED', 'line requires repair'),))
        self.assertFalse(blocked.walers[0].has_available_layout_line)
        signature = evidence_signature(blocked)
        self.assertTrue(project_waler_groups(blocked).groups)
        with self.assertRaises(DXFImportError):
            blocked.to_project_rows()
        self.assertEqual(evidence_signature(blocked), signature)
