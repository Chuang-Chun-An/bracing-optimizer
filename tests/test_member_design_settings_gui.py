from dataclasses import replace
import tkinter as tk
import unittest
from unittest.mock import Mock

from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MemberAssignment, MemberDesignSettings, MemberDesignZone, MemberForm, ZoneForms,
)
from bracing_optimizer.domain.support_design import settings_from_data
from bracing_optimizer.presentation.dialogs.support_design_settings_dialog import (
    DesignDialogBeam, DesignDialogContext, DesignDialogMember, SupportDesignSettingsDialog,
)


class MemberDesignDialogTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args)
        self.settings = MemberDesignSettings(
            forms=(MemberForm('w', 'waler', 'RC'), MemberForm('s', 'strut', 'H400x350'), MemberForm('bm', 'beam')),
            zones=(MemberDesignZone('A', 'A', 0, ZoneForms(waler='w', strut='s')), MemberDesignZone('B', 'B')),
            assignments=(MemberAssignment('strut', 'S1', 'A'), MemberAssignment('waler', 'S1', 'A'),
                         MemberAssignment('strut', 'S4', 'B'), MemberAssignment('waler', 'W2', 'B'),
                         MemberAssignment('brace', 'B2', 'B'), MemberAssignment('corner_brace', 'C2', 'B')),
            beam_settings=(BeamDesignSetting('AUX1', 'bm', 0),))
        members = (DesignDialogMember('strut:S1', 'S1', 'A', source_width=349, shared_group='G', member_id='S1'),
                   DesignDialogMember('strut:S2', 'S2', source_width=348.9, shared_group='G', member_id='S2'),
                   DesignDialogMember('strut:S4', 'S4', 'B', member_id='S4'),
                   DesignDialogMember('waler:S1', 'S1', 'A', role='waler', member_id='S1'),
                   DesignDialogMember('waler:W2', 'W2', 'B', role='waler', member_id='W2'),
                   DesignDialogMember('brace:B1', 'B1', role='brace', member_id='B1'),
                   DesignDialogMember('brace:B2', 'B2', 'B', role='brace', member_id='B2'),
                   DesignDialogMember('corner_brace:C1', 'C1', role='corner_brace', member_id='C1'),
                   DesignDialogMember('corner_brace:C2', 'C2', 'B', role='corner_brace', member_id='C2'))
        context = DesignDialogContext(self.settings, members, {'strut': ('H400x350',), 'waler': ('RC',)}, '目前工程',
            beams=(DesignDialogBeam('AUX1', 'BM1', ('S1／A／0.000 m',)), DesignDialogBeam('AUX2', 'BM2')))
        self.submit = Mock(return_value=False)
        self.context = context
        self.editor = SupportDesignSettingsDialog(self.root, context, self.submit)
        self.editor.window.withdraw()
        self.root.update()

    def open_with_preview(self):
        """Reopen with a preview that records every settings value it is given."""
        self.editor.close()
        self.previews, self.shown_while_computing = [], []

        def preview(settings):
            self.previews.append(settings)
            self.shown_while_computing.append(self.editor.beam_relations.get())
            if self.preview_error is not None:
                raise self.preview_error
            zones = {(a.role, a.member_id): a.zone_id for a in settings.assignments}
            heights = {beam.member_id: beam.elevation_mm for beam in settings.beam_settings}
            return {key: (f"{key}｜S1 {zones.get(('strut', 'S1'))}｜{heights.get(key)}",)
                    for key in ('AUX1', 'AUX2')}
        self.preview_error = None
        self.editor = SupportDesignSettingsDialog(
            self.root, replace(self.context, beam_relations_preview=preview), self.submit)
        self.editor.window.withdraw()
        self.root.update()
        return self.editor

    def show_page(self, page):
        self.editor.notebook.select(page)
        self.root.update()

    def test_relation_preview_waits_for_the_beam_page_and_uses_the_latest_draft(self):
        editor = self.open_with_preview()
        self.assertEqual(self.previews, [])
        editor.right_list.selection_set('strut:S1')
        editor.move_left()
        self.assertEqual(editor.left_list.get_children(), ('strut:S1', 'strut:S2'))
        editor.left_list.selection_set('strut:S1', 'strut:S2')
        editor.move_right()
        self.assertEqual(editor.right_list.get_children(), ('strut:S1', 'strut:S2'))
        editor.right_list.selection_set('strut:S1')
        editor.move_left()
        editor.zone_name.set('新名稱')
        editor.zone_elevation.set('1.250')
        self.assertTrue(editor.sync_fields())
        self.show_page(editor.form_page)
        editor.form_material.set('H400x350')
        self.assertTrue(editor.sync_fields())
        self.assertEqual(self.previews, [])

        self.show_page(editor.beam_page)
        current = settings_from_data(editor._raw_settings())
        self.assertEqual(self.previews, [current])
        self.assertEqual((current.zones[0].name, current.zones[0].elevation_mm), ('新名稱', 1250))
        self.assertEqual(self.shown_while_computing, ['正在更新關聯…'])
        self.assertEqual(editor.beam_relations.get(), 'AUX1｜S1 None｜0')
        self.assertFalse(self.errors)

    def test_relation_preview_is_reused_until_the_draft_changes(self):
        editor = self.open_with_preview()
        self.show_page(editor.beam_page)
        self.show_page(editor.zone_page)
        self.show_page(editor.beam_page)
        editor.beam_list.selection_set('AUX2')
        self.root.update()
        self.assertEqual(editor.beam_relations.get(), 'AUX2｜S1 A｜None')
        self.assertEqual(len(self.previews), 1)
        editor.beam_elevation.set('-3.500')
        self.assertTrue(editor.sync_fields())
        self.assertEqual(len(self.previews), 2)
        self.assertEqual(editor.beam_relations.get(), 'AUX2｜S1 A｜-3500')
        self.assertFalse(self.errors)

    def test_failed_relation_preview_keeps_the_draft_and_retries(self):
        editor = self.open_with_preview()
        editor.right_list.selection_set('strut:S1')
        editor.move_left()
        self.preview_error = ValueError('關聯計算失敗')
        self.show_page(editor.beam_page)
        self.assertEqual(editor.notebook.select(), str(editor.zone_page))
        self.assertIn('關聯計算失敗', self.editor.error_var.get())
        self.assertEqual(editor.beam_relations.get(), '關聯無法更新，請查看錯誤訊息。')
        self.assertNotIn('strut:S1', editor.assignments)
        self.preview_error = None
        self.show_page(editor.beam_page)
        self.assertEqual(len(self.previews), 2)
        self.assertEqual(editor.beam_relations.get(), 'AUX1｜S1 None｜0')
        self.assertEqual(editor.error_var.get(), '')
        self.assertFalse(self.errors)

    def test_three_tabs_four_role_slots_and_beams_never_enter_zone_lists(self):
        editor = self.editor
        self.assertEqual([editor.notebook.tab(tab, 'text') for tab in editor.notebook.tabs()], ['設計分區', '構件型式', '托梁'])
        self.assertEqual(editor.left_list.get_children(), ('strut:S2',))
        self.assertEqual(editor.right_list.get_children(), ('strut:S1',))
        self.assertEqual(set(editor.zone_form_combos), {'waler', 'strut', 'brace', 'corner_brace'})
        self.assertEqual(editor.zone_form_combos['brace'].get(), '')
        self.assertEqual(len(editor.beam_list.get_children()), 2)
        self.assertFalse(self.errors)

    def test_unchanged_confirmation_and_move_out_back_are_normalized_noop(self):
        editor = self.editor
        editor.right_list.selection_set('strut:S1')
        editor.move_left()
        editor.left_list.selection_set('strut:S1')
        editor.move_right()
        editor.apply()
        self.assertEqual(self.submit.call_args.args[0], self.settings)
        self.assertFalse(editor.window.winfo_exists())

    def test_only_explicit_selected_lane_moves_and_switching_kind_clears_focus(self):
        editor = self.editor
        editor.right_list.selection_set('strut:S1')
        editor.move_left()
        self.assertNotIn('strut:S1', editor.assignments)
        self.assertEqual(editor.assignments['waler:S1'], 'A')
        self.assertNotIn('strut:S2', editor.assignments)
        editor.member_role_var.set('圍令')
        editor._select_member_role()
        self.assertEqual(editor.right_list.get_children(), ('waler:S1',))
        self.assertFalse(editor.right_list.selection())
        self.assertEqual(editor.right_list.focus(), '')
        self.assertFalse(self.errors)

    def test_other_zone_members_are_hidden_until_explicitly_unassigned(self):
        editor = self.editor
        for role_label, visible, hidden in (
            ('支撐', 'strut:S2', 'strut:S4'),
            ('圍令', None, 'waler:W2'),
            ('斜撐', 'brace:B1', 'brace:B2'),
            ('角撐', 'corner_brace:C1', 'corner_brace:C2'),
        ):
            with self.subTest(role=role_label):
                editor.member_role_var.set(role_label)
                editor._select_member_role()
                self.assertEqual(editor.left_list.get_children(), (visible,) if visible else ())
                self.assertNotIn(hidden, editor.left_list.get_children())
                editor.search_var.set(hidden.rsplit(':', 1)[-1])
                self.root.update()
                self.assertEqual(editor.left_list.get_children(), ())
                editor.search_var.set('')

        editor.member_role_var.set('斜撐')
        editor._select_member_role()
        self.assertEqual(editor.left_list.get_children(), ('brace:B1',))
        self.assertNotIn('brace:B2', editor.left_list.get_children())
        editor.search_var.set('B2')
        self.root.update()
        self.assertEqual(editor.left_list.get_children(), ())
        editor.search_var.set('')
        editor._load_zone('B')
        editor.right_list.selection_set('brace:B2')
        editor.move_left()
        self.assertNotIn('brace:B2', editor.assignments)
        editor._load_zone('A')
        self.assertIn('brace:B2', editor.left_list.get_children())
        editor.left_list.selection_set('brace:B2')
        editor.move_right()
        self.assertEqual(editor.assignments['brace:B2'], 'A')
        self.assertEqual(editor.assignments['waler:W2'], 'B')
        self.submit.assert_not_called()

    def test_stale_other_zone_selection_cannot_overwrite_assignment(self):
        editor = self.editor
        editor.members['strut:S3'] = DesignDialogMember(
            'strut:S3', 'S3', shared_group='G', member_id='S3')
        editor._refresh_members()
        editor.left_list.selection_set(('strut:S2', 'strut:S3'))
        editor.assignments['strut:S2'] = 'B'
        editor.move_right()
        self.assertEqual(editor.assignments['strut:S2'], 'B')
        self.assertEqual(editor.assignments['strut:S3'], 'A')
        self.assertEqual(editor.assignments['strut:S1'], 'A')
        self.submit.assert_not_called()

    def test_height_and_beam_changes_cancel_together_and_precision_errors_remain_editable(self):
        editor = self.editor
        editor.zone_elevation.set('-3.500')
        editor.beam_elevation.set('-3.700')
        self.assertTrue(editor.sync_fields())
        self.assertEqual(editor.zones['A']['elevation_mm'], -3500)
        self.assertEqual(editor.beams['AUX1']['elevation_mm'], -3700)
        editor.zone_elevation.set('0.0001')
        self.assertFalse(editor.sync_fields())
        self.assertIn('精度', editor.error_var.get())
        editor.zone_elevation.set('-3.500')
        self.assertTrue(editor.sync_fields())
        editor.close()
        self.submit.assert_not_called()
        self.assertEqual(self.settings.zones[0].elevation_mm, 0)

    def test_form_kind_filter_and_rename_sync_slots_and_beams_without_role_mutation(self):
        editor = self.editor
        self.assertEqual(editor.current_form, 's')
        editor.form_id.set('ST01')
        self.assertTrue(editor.sync_fields())
        self.assertEqual(editor.zones['A']['form_ids']['strut'], 'ST01')
        editor.form_role_var.set('托梁')
        editor._select_form_role()
        self.assertEqual(editor.current_form, 'bm')
        editor.form_id.set('BM-T')
        self.assertTrue(editor.sync_fields())
        self.assertEqual(editor.beams['AUX1']['form_id'], 'BM-T')
        editor.delete_form()
        self.assertIn('仍被引用', editor.error_var.get())
        self.assertFalse(self.errors)

    def test_support_width_boundary_is_preserved_and_other_roles_have_no_width_warning(self):
        editor = self.editor
        editor.right_list.selection_set('strut:S1')
        editor._select_member(editor.right_list)
        self.assertIn('寬度相符', editor.width_var.get())
        editor.left_list.selection_set('strut:S2')
        editor.move_right()
        editor.right_list.selection_set('strut:S2')
        editor._select_member(editor.right_list)
        self.assertIn('寬度差 1.1 mm', editor.width_var.get())
        self.assertEqual(str(editor.width_label.cget('foreground')), '#9a6700')
        editor.member_role_var.set('圍令')
        editor._select_member_role()
        editor.right_list.selection_set('waler:S1')
        editor._select_member(editor.right_list)
        self.assertNotIn('寬度差', editor.width_var.get())
