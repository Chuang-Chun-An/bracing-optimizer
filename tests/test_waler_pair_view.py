"""Task 6 read-only list/details and engineering panel, independent of Tk."""
from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import patch

from dxf_import.dialog import DXFImportDialog
from dxf_import.models import DXFImportError
from dxf_import.waler_pair_models import WalerPairSettings, WalerPairState, parse_waler_pair_settings
from dxf_import.waler_pair_view import draft_rows, settings_rows, addition_options, WalerDetails, member_pair_fields, pair_status
from tests.test_waler_pair_projection import pair_for
from tests.test_waler_pair_workflow import mixed_session, snapshot
from tests.test_waler_group_projection import automatic_result


class WalerPairViewTests(unittest.TestCase):
    def test_details_distinguish_normal_direct_partner_and_unknown_scope(self):
        from tests import test_double_waler_state as fixtures
        from tests.test_waler_pair_relationship_errors import relationship_failure
        fixture = fixtures.DoubleWalerParentLifecycleTests(); fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        session = fixture.workflow; world = session.world_result
        children = tuple(sorted(fixture.children(world), key=lambda m:m.start[1]))
        draft = session.double_support_settings_draft()
        row = draft_rows(session, draft)[0][0]
        normal = WalerDetails(session).text(draft, row)
        self.assertIn('已辨識為雙圍令', normal)
        self.assertNotIn('共同工程資料尚未完成', normal)
        # Unresolved corner braces never change the pair details (user decision
        # 2026-12-16, relax-double-waler-pair-corner-brace-blocking).
        for kwargs in ({}, {'root_only':True}):
            session.world_result = relationship_failure(world, children, **kwargs)
            session._rebuild_derived_state()
            draft = session.double_support_settings_draft(); row = draft_rows(session, draft)[0][0]
            text = WalerDetails(session).text(draft, row)
            self.assertIn('已辨識為雙圍令', text)
            self.assertNotIn('共同工程資料尚未完成', text)
            self.assertNotIn('伙伴 ' + children[0].id, text)
            self.assertNotIn('範圍待釐清', text)
        # Direct/partner and unknown scope are still distinguished for Struts.
        from bracing_optimizer.application.waler_connection_facts import WalerConnectionFacts, WalerConnectionReference
        from dxf_import.models import SourceManualOverride
        from dxf_import.waler_pair_relationships import current_connection_facts
        def with_pending_strut(result):
            facts = dict(current_connection_facts(result))
            near = children[0].id
            facts[near] = WalerConnectionFacts(near, (*facts[near].references,
                WalerConnectionReference('strut', 'S9', 'ToWaler', '', True)))
            return facts
        session.world_result = world
        with patch('dxf_import.waler_pair_projection.current_connection_facts', with_pending_strut):
            session._rebuild_derived_state()
            draft = session.double_support_settings_draft(); row = draft_rows(session, draft)[0][0]
            text = WalerDetails(session).text(draft, row)
        self.assertIn('已辨識為雙圍令，但共同工程資料尚未完成', text)
        self.assertIn('伙伴 ' + children[0].id, text)
        self.assertIn('本支未發現直接連接', text)
        self.assertNotIn('WALER_PAIR_ENGINEERING_LINE', text)
        session.world_result = replace(world, pending_manual_overrides=(SourceManualOverride('strut', ('9Z',), 'S9'),))
        session._rebuild_derived_state()
        draft = session.double_support_settings_draft(); row = draft_rows(session, draft)[0][0]
        text = WalerDetails(session).text(draft, row)
        self.assertIn('範圍待釐清', text)
        self.assertNotIn('本支未發現直接連接', text)

    def test_list_and_options_bind_only_without_engineering_rebuild_and_sort_naturally(self):
        session = mixed_session();current = session.world_result
        session.world_result = replace(current, walers=(*current.walers,
            replace(current.walers[0], id='W10', source_handles=('HW10',))))
        session._rebuild_derived_state()
        draft = session.double_support_settings_draft();before = snapshot(session)
        with patch('dxf_import.waler_pair_projection.prepare_waler_pair_settings', side_effect=AssertionError), \
             patch('dxf_import.waler_pair_projection.derive_configured_double_waler_contacts', side_effect=AssertionError), \
             patch.object(type(session), '_double_support_draft_world', side_effect=AssertionError):
            self.assertEqual(draft_rows(session, draft)[0], ())
            options, unavailable = addition_options(session, draft)
            self.assertEqual(tuple(options), ('W1', 'W2', 'W3', 'W4', 'W10'))
            self.assertFalse(unavailable)
        self.assertEqual(snapshot(session), before)

    def test_invalid_bound_occupied_and_quarantine_options_do_not_offer_occupied_sources(self):
        session = mixed_session();ab = pair_for(session.world_result)
        second = session.world_result.walers[1]
        session.world_result = replace(session.world_result, walers=(session.world_result.walers[0],
            replace(second, end=(10000., 5010.), world_end=(10000., 5010.)), *session.world_result.walers[2:]))
        session.waler_pair_settings = WalerPairSettings(manual_pairs=(ab,));session._rebuild_derived_state()
        draft = session.double_support_settings_draft()
        options, unavailable = addition_options(session, draft)
        self.assertNotIn('W1', options);self.assertIn('W2', unavailable['W1'])
        rows, projection = draft_rows(session, draft)
        self.assertEqual(len(rows), 1);self.assertEqual(len(projection.occupancy.entries), 2)
        cache = WalerDetails(session)
        self.assertIn('長差', cache.text(draft, rows[0]))
        assessed = cache.assessment(draft, ab, 'manual')
        self.assertIn('目前失效', pair_status(assessed, assessed=True))
        session.waler_pair_settings = parse_waler_pair_settings({'double_waler_settings': {'format_version': 19}})
        session._rebuild_derived_state();draft = session.double_support_settings_draft()
        self.assertFalse(draft_rows(session, draft)[0][0].removable)
        with self.assertRaises(DXFImportError):
            addition_options(session, draft)

    def test_details_cache_tracks_draft_and_complete_live_baseline_and_is_read_only(self):
        session = mixed_session();ab = pair_for(session.world_result)
        session.commit_double_support_settings(session.add_double_waler_to_draft(session.double_support_settings_draft(), ab))
        draft = session.double_support_settings_draft();row = draft_rows(session, draft)[0][0]
        before = snapshot(session);cache = WalerDetails(session)
        with patch.object(type(session), 'waler_pair_draft_preparation', wraps=session.waler_pair_draft_preparation) as assess:
            first = cache.text(draft, row)
            self.assertEqual(cache.text(draft, row), first)
            self.assertEqual(assess.call_count, 1)
            self.assertIn('工程線', first);self.assertIn('有效材料', first);self.assertIn('中心高程', first)
            self.assertIn('真實角撐關係', first)
            self.assertEqual(snapshot(session), before)
            session.revision += 1
            with self.assertRaises(DXFImportError):
                cache.text(draft, row)
            new = session.double_support_settings_draft();cache.text(new, row)
            self.assertEqual(assess.call_count, 2)

    def test_details_cache_rejects_source_or_material_change_without_revision_increment(self):
        for field in ('source_fingerprint', 'material_spec'):
            session = mixed_session();ab = pair_for(session.world_result)
            session.waler_pair_settings = WalerPairSettings(manual_pairs=(ab,));session._rebuild_derived_state()
            draft = session.double_support_settings_draft();row = draft_rows(session, draft)[0][0];cache = WalerDetails(session)
            cache.text(draft, row)
            current = session.world_result
            session.world_result = replace(current, source_fingerprint='B'*64) if field == 'source_fingerprint' else replace(current,
                walers=(replace(current.walers[0], material_spec='H400'), *current.walers[1:]))
            with self.assertRaises(DXFImportError):
                cache.text(draft, row)

    def test_unresolved_pending_excluded_and_quarantined_use_distinct_status_and_no_fake_partner(self):
        session = mixed_session();base = session.world_result;ab = pair_for(base)
        settings = WalerPairSettings(manual_pairs=(ab,))
        unresolved = replace(base, walers=base.walers[1:], waler_pair_settings=settings)
        row = settings_rows(unresolved)[0][0]
        self.assertIn('來源待確認', row.status);self.assertNotEqual(row.second, 'W2')
        self.assertEqual(member_pair_fields(unresolved, 'W2')['WalerPairPartner'], '—')
        pending = replace(base, waler_pair_settings=settings, waler_pairs_requires_review=(ab,))
        self.assertIn('內容已變更', settings_rows(pending)[0][0].status)
        self.assertEqual(member_pair_fields(pending, 'W1')['SharedLayoutGroup'], '')
        excluded = replace(base, waler_pair_settings=WalerPairSettings(excluded_auto_pairs=(ab,)))
        self.assertIn('可人工新增同組重建', member_pair_fields(excluded, 'W1')['WalerPairStatus'])
        self.assertEqual(member_pair_fields(base, 'W1')['WalerPairStatus'], '未配對')

    def test_panel_auto_w9_w10_append_mapping_and_labels_use_committed_snapshot_without_rebuilding(self):
        base = automatic_result()
        current = replace(base, walers=tuple(replace(member, id=f'W{index}') for index, member in enumerate(base.walers, 9)))
        dialog = DXFImportDialog.__new__(DXFImportDialog);dialog.result = current;dialog.import_mode = 'append'
        existing = {'walers': [{'WalerID': 'W1', 'SharedLayoutGroup': 'G1'}, {'WalerID': 'W3'}]}
        dialog.existing_project_rows = existing
        signature = deepcopy(current.to_debug_dict())
        with patch('dxf_import.waler_pair_projection.prepare_waler_pair_settings', side_effect=AssertionError), \
             patch('dxf_import.waler_pair_projection.derive_configured_double_waler_contacts', side_effect=AssertionError):
            rows = [dict(dialog._engineering_data_rows(member)) for member in current.walers]
        self.assertEqual([r['雙圍令群組'] for r in rows], ['G2', 'G2'])
        self.assertEqual([r['配對伙伴'] for r in rows], ['W10', 'W9'])
        self.assertEqual({r['配對來源'] for r in rows}, {'自動'})
        self.assertEqual(current.to_debug_dict(), signature)
        formal, mapping = current.to_project_rows_with_mapping(existing)
        self.assertEqual({r['SharedLayoutGroup'] for r in formal['walers']}, {'G2'})
        self.assertEqual(tuple(mapping['waler'].values()), ('W2', 'W4'))

    def test_main_panel_keeps_c_intention_and_draft_does_not_leak_until_apply(self):
        session = mixed_session();base = session.world_result
        session.world_result = replace(base, walers=(base.walers[0], replace(base.walers[1], material_spec='different'), *base.walers[2:]))
        session._rebuild_derived_state();ab = pair_for(session.world_result)
        draft = session.add_double_waler_to_draft(session.double_support_settings_draft(), ab)
        self.assertEqual(member_pair_fields(session.result, 'W1')['SharedLayoutGroup'], '')
        session.commit_double_support_settings(draft)
        before = snapshot(session)
        fields = member_pair_fields(session.result, 'W1')
        self.assertEqual(fields['SharedLayoutGroup'], 'G1');self.assertEqual(fields['WalerPairOrigin'], '人工')
        self.assertIn('待驗證', fields['WalerPairStatus'])
        self.assertEqual(snapshot(session), before)

    def test_panel_g_reordering_changes_names_without_moving_partner_or_intentions(self):
        base = mixed_session().world_result
        original, early = pair_for(base, 2, 3), pair_for(base)
        settings = WalerPairSettings(manual_pairs=(original,), excluded_auto_pairs=(original,))
        first = replace(base, waler_pair_settings=settings)
        self.assertEqual(member_pair_fields(first, 'W3')['SharedLayoutGroup'], 'G1')
        changed = replace(first, waler_pair_settings=settings.with_intents(
            manual_pairs=(original, early), excluded_auto_pairs=settings.excluded_auto_pairs))
        fields = member_pair_fields(changed, 'W3')
        self.assertEqual(fields['SharedLayoutGroup'], 'G2')
        self.assertEqual(fields['WalerPairPartner'], 'W4')
        rows, mapping = changed.to_project_rows_with_mapping()
        row = next(row for row in rows['walers'] if row['WalerID'] == mapping['waler']['W3'])
        self.assertEqual(row['SharedLayoutGroup'], fields['SharedLayoutGroup'])
        self.assertEqual(changed.waler_pair_settings.excluded_auto_pairs, (original,))

    def test_excluded_details_use_staged_revoked_lines_instead_of_live_auto_grants(self):
        from tests.test_dxf_manual_double_support import workflow
        session = workflow(automatic_result())
        pair = pair_for(session.world_result)
        self.assertTrue(any(m.engineering_line_authority.startswith('paired_') for m in session.world_result.walers))
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), pair, origin='auto')
        row = next(row for row in draft_rows(session, draft)[0] if row.origin == 'auto')
        before = snapshot(session);text = WalerDetails(session).text(draft, row)
        self.assertIn('占用：無', text)
        self.assertIn('接觸狀態：provisional', text)
        self.assertNotIn('工程線：paired_', text)
        self.assertIn('原證據伙伴 subject', text)
        self.assertEqual(snapshot(session), before)
