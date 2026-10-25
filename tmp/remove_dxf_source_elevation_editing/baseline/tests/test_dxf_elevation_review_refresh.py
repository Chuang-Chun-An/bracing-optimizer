"""Real-dialog regression for issue tables after engineering elevation edits."""

import logging
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH


@unittest.skipUnless(Y1A_DXF_PATH.is_file(), "Y1A DXF test asset unavailable")
class ElevationReviewRefreshGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            raise unittest.SkipTest(f"Tk display unavailable: {exc}")
        root.destroy()
        with patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR):
            importer = DXFImporter(Y1A_DXF_PATH).read()
            session = DXFReviewWorkflow(importer, Y1A_DXF_PATH)
            session.recognize({layer: DXFImportDialog.USE_TO_ROLE[label]
                               for layer, label in Y1A_LAYER_MAPPING.items()
                               if layer in importer.layer_names})
        cls.initial_state = session.serialize_review_state()
        cls.initial_result = session.world_result

    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.callback_errors = []
        self.root.report_callback_exception = lambda *args: self.callback_errors.append(args)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch.object(DXFImportDialog, '_ui_state_path',
                                      return_value=Path(folder.name) / 'ui.json'))
        self.dialog = DXFImportDialog(
            self.root, Y1A_DXF_PATH, initial_state=self.initial_state,
            resume_review=True, initial_world_result=self.initial_result,
        )
        self.root.update()
        self.assertFalse(self.callback_errors)
        self.addCleanup(self.cancel_callbacks)

    def cancel_callbacks(self):
        for identifier in self.root.tk.call('after', 'info'):
            self.root.after_cancel(identifier)

    @staticmethod
    def descendants(parent):
        for widget in parent.winfo_children():
            yield widget
            yield from ElevationReviewRefreshGuiTests.descendants(widget)

    def select_member(self, identifier):
        dialog = self.dialog
        dialog.member_tree.selection_set(dialog.member_tree_iid_by_member_id[identifier])
        dialog.member_tree.event_generate('<<TreeviewSelect>>')
        self.root.update()
        self.assertEqual(dialog.selected_member_id, identifier)

    def apply_brace_group(self, value):
        self.dialog._open_elevation_settings()
        widgets = tuple(self.descendants(self.dialog.elevation_settings_window))
        checkbox = next(w for w in widgets if isinstance(w, ttk.Checkbutton)
                        and str(w.cget('text')) == '斜撐')
        row = checkbox.grid_info()['row']
        entry = next(w for w in checkbox.master.winfo_children()
                     if isinstance(w, ttk.Entry) and w.grid_info().get('row') == row)
        checkbox.invoke()
        entry.delete(0, 'end')
        entry.insert(0, value)
        next(w for w in widgets if isinstance(w, ttk.Button)
             and str(w.cget('text')) == '套用').invoke()
        self.root.update()
        self.assertIsNone(self.dialog.elevation_settings_window)
        self.assertFalse(self.callback_errors)

    def error_codes(self):
        return [record.code for record in self.dialog.problem_record_by_iid.values()
                if record.severity == 'error']

    def assert_current_detail(self, identifier, expected_codes):
        dialog = self.dialog
        expected = dialog.review_workflow.review_item_for_member(identifier)
        self.assertEqual(dialog._selected_review_item(), expected)
        self.assertEqual(tuple(dialog.detail_problem_record_by_iid.values()), expected.problems)
        self.assertEqual({record.code for record in expected.problems if record.severity == 'error'},
                         set(expected_codes))
        self.assertEqual(len(dialog.detail_problem_tree.get_children()), len(expected.problems))
        self.assertEqual(tuple(dialog.problem_record_by_iid.values()), dialog.problem_records)

    def test_group_edit_refreshes_waler_brace_and_global_issues_and_clears_them(self):
        self.select_member('W1')
        self.assert_current_detail('W1', ())
        self.apply_brace_group('-1')
        self.assertEqual(self.error_codes().count('WALER_CONTACT_FACE_UNRESOLVED'), 2)
        self.assertEqual(self.error_codes().count('BRACE_NOT_CONNECTED'), 16)
        self.assert_current_detail('W1', ('WALER_CONTACT_FACE_UNRESOLVED',))
        self.assertEqual(self.dialog._member_issue_levels()['W1'], 'error')
        self.select_member('B1')
        self.assert_current_detail('B1', ('BRACE_NOT_CONNECTED',))
        self.apply_brace_group('0')
        self.assert_current_detail('B1', ())
        self.assertEqual(self.error_codes(), [])
        self.select_member('W1')
        self.assert_current_detail('W1', ())
        self.assertNotIn('W1', self.dialog._member_issue_levels())

    def test_individual_edit_refreshes_selected_detail_and_global_issues(self):
        self.select_member('B1')
        self.assert_current_detail('B1', ())
        for value, errors in (('-1', ('BRACE_NOT_CONNECTED',)), ('0', ())):
            self.dialog.center_elevation_var.set(value)
            self.dialog.center_elevation_entry.focus_force()
            self.dialog.center_elevation_entry.event_generate('<Return>')
            self.root.update()
            self.assertFalse(self.callback_errors)
            self.assert_current_detail('B1', errors)
            self.assertEqual(self.error_codes(), list(errors))


class ElevationSourceReviewRefreshGuiTests(unittest.TestCase):
    def test_source_edit_refreshes_split_members_and_their_issue_tables(self):
        from tests.test_dxf_elevation_sources import ElevationSourcePipelineTests

        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Tk display unavailable: {exc}')
        root.withdraw()
        self.addCleanup(root.destroy)
        callback_errors = []
        root.report_callback_exception = lambda *args: callback_errors.append(args)
        fixture = ElevationSourcePipelineTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        preferences = fixture.path.parent / 'ui.json'
        self.enterContext(patch.object(DXFImportDialog, '_ui_state_path', return_value=preferences))
        dialog = DXFImportDialog(
            root, fixture.path, initial_state=fixture.session.serialize_review_state(),
            resume_review=True, initial_world_result=fixture.session.world_result,
        )
        root.update()
        self.assertFalse(callback_errors)

        def cancel_callbacks():
            for identifier in root.tk.call('after', 'info'):
                root.after_cancel(identifier)
        self.addCleanup(cancel_callbacks)
        combined = next(member for member in dialog.result.walers if len(member.source_handles) == 2)
        dialog.member_tree.selection_set(dialog.member_tree_iid_by_member_id[combined.id])
        dialog.member_tree.event_generate('<<TreeviewSelect>>')
        root.update()
        self.assertEqual(len(dialog.result.walers), 2)
        dialog._open_elevation_settings()
        widgets = tuple(ElevationReviewRefreshGuiTests.descendants(dialog.elevation_settings_window))
        source_box = next(widget for widget in widgets if isinstance(widget, ttk.LabelFrame)
                          and str(widget.cget('text')) == '整合前來源的個別高程')
        source_widgets = tuple(ElevationReviewRefreshGuiTests.descendants(source_box))
        choice = next(widget for widget in source_widgets if isinstance(widget, ttk.Combobox))
        index = next(index for index, label in enumerate(choice.cget('values'))
                     if str(label).startswith(f'waler:{fixture.first}｜'))
        choice.current(index)
        choice.event_generate('<<ComboboxSelected>>')
        root.update()
        entry = next(widget for widget in source_widgets
                     if isinstance(widget, ttk.Entry) and not isinstance(widget, ttk.Combobox))
        entry.delete(0, 'end')
        entry.insert(0, '-1')
        next(widget for widget in source_widgets if isinstance(widget, ttk.Button)
             and str(widget.cget('text')) == '套用此來源').invoke()
        root.update()
        self.assertFalse(callback_errors)
        self.assertIsNone(dialog.elevation_settings_window)
        self.assertEqual(len(dialog.result.walers), 3)
        self.assertEqual(set(dialog.review_item_by_key), {item.key for item in dialog.review_items})
        self.assertEqual(set(dialog.member_tree_iid_by_member_id),
                         {item.member_id for item in dialog.review_items if item.member_id})
        self.assertEqual(tuple(dialog.problem_record_by_iid.values()), dialog.problem_records)
        current = dialog.review_workflow.review_item_for_member(dialog.selected_member_id)
        self.assertEqual(dialog._selected_review_item(), current)
        self.assertEqual(tuple(dialog.detail_problem_record_by_iid.values()), current.problems)


if __name__ == '__main__':
    unittest.main()
