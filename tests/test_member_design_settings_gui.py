import tkinter as tk
import unittest
from unittest.mock import Mock

from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MemberAssignment, MemberDesignSettings, MemberDesignZone, MemberForm, ZoneForms,
)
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
            assignments=(MemberAssignment('strut', 'S1', 'A'), MemberAssignment('waler', 'S1', 'A')),
            beam_settings=(BeamDesignSetting('AUX1', 'bm', 0),))
        members = (DesignDialogMember('strut:S1', 'S1', 'A', source_width=349, shared_group='G', member_id='S1'),
                   DesignDialogMember('strut:S2', 'S2', source_width=348.9, shared_group='G', member_id='S2'),
                   DesignDialogMember('waler:S1', 'S1', 'A', role='waler', member_id='S1'),
                   DesignDialogMember('brace:B1', 'B1', role='brace', member_id='B1'))
        context = DesignDialogContext(self.settings, members, {'strut': ('H400x350',), 'waler': ('RC',)}, '目前工程',
            beams=(DesignDialogBeam('AUX1', 'BM1', ('S1／A／0.000 m',)), DesignDialogBeam('AUX2', 'BM2')))
        self.submit = Mock(return_value=False)
        self.editor = SupportDesignSettingsDialog(self.root, context, self.submit)
        self.editor.window.withdraw()
        self.root.update()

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
