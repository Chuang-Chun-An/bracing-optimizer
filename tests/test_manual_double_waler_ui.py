"""Real ttk Waler add/remove/details lifecycle and DPI checks."""
from dataclasses import replace
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk, font
import unittest
from unittest.mock import Mock, patch

from dxf_import.double_support_settings import DoubleSupportSettingsEditor
from dxf_import.models import DXFImportError
from dxf_import.waler_pair_models import WalerPairSettings
from dxf_import.waler_pair_view import member_pair_fields
from tests.test_waler_pair_workflow import mixed_session, snapshot
from tests.test_waler_pair_projection import pair_for
from tests.test_waler_group_projection import automatic_result
from tests.test_dxf_manual_double_support import workflow


# Uses the real Windows keyboard focus: tools.verify never runs two such modules at once.
VERIFY_REQUIRES_FOREGROUND = True


class ManualDoubleWalerUITests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk();self.addCleanup(self.root.destroy)
        self.root.geometry('220x60+0+0')
        self.session = mixed_session()
        self.dialog = SimpleNamespace(tk=tk, ttk=ttk, window=self.root, review_workflow=self.session,
            _sync_review_workflow_state=Mock(), _refresh_result_views=Mock(),
            _show_workflow_confirmation_invalidations=Mock(), _show_double_support_settings_error=Mock())

    def editor(self):
        editor = DoubleSupportSettingsEditor(self.dialog)
        editor.notebook.select(editor.waler_tab);self.root.update()
        return editor

    def choose(self, editor, first='W1', second='W2'):
        child = editor.waler_page.add_dialog
        child.variables[0].set(first);child.variables[1].set(second)
        child.assess();self.root.update()
        return child

    def test_add_search_arbitrary_text_same_member_and_cancel_are_draft_only(self):
        editor = self.editor();before = snapshot(self.session)
        page = editor.waler_page
        page.open_add();child = page.add_dialog
        self.assertEqual([v.get() for v in child.variables], ['', ''])
        self.assertEqual(tuple(child.options), ('W1', 'W2', 'W3', 'W4'))
        for values in (('W', 'W2'), ('W1', 'W1'), ('arbitrary', 'W2')):
            self.choose(editor, *values)
            self.assertTrue(child.add_button.instate(['disabled']))
        self.choose(editor)
        self.assertFalse(child.add_button.instate(['disabled']))
        child.add()
        self.assertEqual(len(editor.draft.waler_changes.added), 1)
        row = next(iter(page.rows.values()))
        self.assertEqual(row.origin, 'manual');self.assertIn('待套用', row.status)
        self.assertEqual(snapshot(self.session), before)
        self.assertEqual(member_pair_fields(self.session.result, 'W1')['SharedLayoutGroup'], '')
        page.open_add();self.root.update();editor.child.focus_force();self.root.update()
        editor.child.event_generate('<Escape>');self.root.update()
        self.assertIsNone(editor.child)
        self.assertEqual(len(editor.draft.waler_changes.added), 1)
        editor.window.focus_force();self.root.update();editor.window.event_generate('<Escape>');self.root.update()
        self.assertFalse(editor.window.winfo_exists())
        self.assertEqual(snapshot(self.session), before)
        self.dialog._sync_review_workflow_state.assert_not_called()

    def test_c_only_can_join_and_apply_both_pages_once_with_panel_refresh(self):
        current = self.session.world_result
        self.session.world_result = replace(current, walers=(current.walers[0],
            replace(current.walers[1], end=(10000., 5010.), world_end=(10000., 5010.)), *current.walers[2:]))
        self.session._rebuild_derived_state()
        editor = self.editor();editor.waler_page.open_add()
        child = self.choose(editor)
        self.assertIn('待驗證', child.summary.get());self.assertFalse(child.add_button.instate(['disabled']))
        child.toggle_detail();self.root.update()
        self.assertIn('長差', child.detail.get('1.0', 'end'))
        child.add()
        editor.notebook.select(editor.support_tab);editor.open_add()
        for var, value in zip(editor.variables, ('S1', 'S2')):
            var.set(value)
        editor.assess();editor.add()
        revision = self.session.revision
        editor.apply()
        self.assertEqual(self.session.revision, revision+1)
        self.assertEqual(len(self.session.waler_pair_settings.manual_pairs), 1)
        self.assertEqual(len(self.session.manual_double_support_data.definitions), 1)
        self.dialog._sync_review_workflow_state.assert_called_once()
        self.dialog._refresh_result_views.assert_called_once_with(rebuild_candidate_tree=False)
        self.assertEqual(member_pair_fields(self.session.result, 'W1')['SharedLayoutGroup'], 'G1')

    def test_remove_auto_then_add_same_children_is_manual_and_keeps_exclusion(self):
        self.session = workflow(automatic_result());self.dialog.review_workflow = self.session
        editor = self.editor();page = editor.waler_page
        key = next(iter(page.rows));page.tree.selection_set(key);page.selected()
        self.assertEqual(page.remove_button['text'], '排除自動配對')
        page.remove()
        row = next(iter(page.rows.values()))
        self.assertIn('可人工新增同組重建', row.status)
        self.assertTrue(page.remove_button.instate(['disabled']))
        page.open_add();child = self.choose(editor)
        self.assertFalse(child.add_button.instate(['disabled']))
        child.add();editor.apply()
        pair = pair_for(self.session.world_result)
        self.assertEqual(self.session.waler_pair_settings.manual_pairs, (pair,))
        self.assertEqual(self.session.waler_pair_settings.excluded_auto_pairs, (pair,))

    def test_select_and_details_are_read_only_and_cached_but_apply_rechecks(self):
        pair = pair_for(self.session.world_result)
        self.session.commit_double_support_settings(self.session.add_double_waler_to_draft(self.session.double_support_settings_draft(), pair))
        editor = self.editor();page = editor.waler_page;before = snapshot(self.session)
        key = next(key for key, row in page.rows.items() if row.origin == 'manual')
        with patch('dxf_import.waler_pair_projection.prepare_waler_pair_settings', side_effect=AssertionError):
            page.tree.selection_set(key);page.selected();page.refresh();editor.refresh()
        with patch.object(type(self.session), 'waler_pair_draft_preparation', wraps=self.session.waler_pair_draft_preparation) as assess:
            page.toggle_detail();page.selected();page.toggle_detail();page.toggle_detail();page.refresh()
            self.assertEqual(assess.call_count, 1)
        self.assertEqual(snapshot(self.session), before)
        with patch.object(type(self.session), 'commit_double_support_settings', side_effect=DXFImportError('fresh recheck')) as commit:
            editor.apply()
        commit.assert_called_once();self.assertTrue(editor.window.winfo_exists())
        self.dialog._show_double_support_settings_error.assert_called_once()
        self.session.revision += 1
        page.selected()
        self.assertIn('變更', page.detail.get('1.0', 'end'))
        self.assertTrue(page.add_button.instate(['disabled']))
        self.assertTrue(page.remove_button.instate(['disabled']))
        editor.close()

    def test_occupied_hint_and_stale_add_keep_editor_and_live_unchanged(self):
        pair = pair_for(self.session.world_result)
        self.session.commit_double_support_settings(self.session.add_double_waler_to_draft(self.session.double_support_settings_draft(), pair))
        editor = self.editor();page = editor.waler_page;page.open_add()
        child = self.choose(editor, 'W1', 'W3')
        self.assertNotIn('W1', child.options);self.assertIn('W2', child.summary.get())
        self.assertTrue(child.add_button.instate(['disabled']))
        self.session.revision += 1;before = snapshot(self.session)
        child.add();self.assertTrue(child.window.winfo_exists())
        self.assertEqual(snapshot(self.session), before)
        editor.close()

    def test_minimum_windows_and_scrollbars_keep_actions_reachable_at_all_scales(self):
        for ratio in (1., 1.25, 1.5):
            with self.subTest(scale=ratio):
                self.root.tk.call('tk', 'scaling', 96/72*ratio)
                for name in ('TkDefaultFont', 'TkHeadingFont', 'TkTextFont'):
                    current = font.nametofont(name, root=self.root);current.configure(size=current.actual('size'))
                editor = self.editor();editor.window.geometry('620x420');self.root.update()
                page = editor.waler_page;page.open_add();child = self.choose(editor)
                child.toggle_detail();self.root.update()
                for button, window in ((page.add_button, editor.window), (page.remove_button, editor.window), (child.add_button, child.window)):
                    self.assertTrue(button.winfo_ismapped())
                    self.assertGreaterEqual(button.winfo_rooty(), window.winfo_rooty())
                    self.assertLessEqual(button.winfo_rooty()+button.winfo_height(), window.winfo_rooty()+window.winfo_height())
                self.assertTrue(page.tree.winfo_ismapped())
                self.assertTrue(page.tree['xscrollcommand']);self.assertTrue(page.tree['yscrollcommand'])
                self.assertLessEqual(child.window.winfo_reqheight(), self.root.winfo_screenheight())
                editor.close()

    def test_window_close_protocol_discards_child_then_outer_drafts(self):
        editor = self.editor();before = snapshot(self.session)
        editor.waler_page.open_add();child = self.choose(editor)
        child.window.tk.call('eval', child.window.protocol('WM_DELETE_WINDOW'))
        self.assertIsNone(editor.child)
        self.assertFalse(editor.draft.waler_changes.added)
        editor.waler_page.open_add();child = self.choose(editor);child.add()
        editor.window.tk.call('eval', editor.window.protocol('WM_DELETE_WINDOW'))
        self.assertFalse(editor.window.winfo_exists())
        self.assertEqual(snapshot(self.session), before)

    def test_pending_selected_row_uses_explicit_rebuild_and_quarantine_disables_waler_edit(self):
        pair = pair_for(self.session.world_result)
        self.session.waler_pair_settings = WalerPairSettings(manual_pairs=(pair,))
        self.session.waler_pending_settings = self.session.waler_pair_settings
        self.session._rebuild_derived_state()
        editor = self.editor();page = editor.waler_page
        key = next(iter(page.rows));page.tree.selection_set(key);page.selected()
        self.assertIn('來源待確認', page.rows[key].status)
        page.open_add();child = self.choose(editor, 'W1', 'W3')
        self.assertIn('明確重建', child.window.title())
        self.assertFalse(child.add_button.instate(['disabled']))
        child.add();self.assertEqual(editor.draft.waler_review_resolved, (pair,))
        self.assertEqual(self.session.waler_pending_settings.manual_pairs, (pair,))
        editor.apply();self.assertFalse(self.session.waler_pending_settings.manual_pairs)
        from dxf_import.waler_pair_models import parse_waler_pair_settings
        self.session.waler_pair_settings = parse_waler_pair_settings({'double_waler_settings': {'format_version': 99}})
        self.session._rebuild_derived_state()
        editor = self.editor();page = editor.waler_page
        self.assertTrue(page.add_button.instate(['disabled']))
        page.tree.selection_set(next(iter(page.rows)));page.selected()
        self.assertTrue(page.remove_button.instate(['disabled']))
        page.toggle_detail();self.assertIn('完整資料已保留', page.detail.get('1.0', 'end'))
        editor.close()
