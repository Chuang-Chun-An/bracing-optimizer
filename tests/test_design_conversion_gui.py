import copy
import tkinter as tk
import unittest
from unittest.mock import patch

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
from dxf_import.importer import DXFImporter
from main import SupportInputApp
from tests import test_dxf_constraint_sources as source_fixtures


class DesignConversionGuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.geometry('1200x850+20+20')
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args)
        self.app = SupportInputApp(self.root)
        self.root.update()
        self.app.project_data = ProjectDataModel(struts=[{'StrutID': 'S1', 'Zoning': 'A', 'material_spec': '甲'}],
            material_specs=[{'Usage': '支撐', 'Spec': value} for value in ('甲', '乙')])
        self.app._project_results = ProjectResultModel(last_calculated_time='original')
        self.app._member_draft = None
        self.app.project_dirty = False
        self.addCleanup(self.cancel_callbacks)

    def cancel_callbacks(self):
        self.root.update()
        for identifier in self.root.tk.call('after', 'info'):
            self.root.after_cancel(identifier)

    def test_cancel_preserves_legacy_and_missing_height_can_convert_without_zero(self):
        before = copy.deepcopy(self.app.project_data.__dict__)
        editor = self.app._open_support_design_settings()
        self.assertIsNotNone(editor.context.conversion)
        editor.zone_elevation.set('-3.500')
        editor.sync_fields()
        editor.close()
        self.assertEqual(self.app.project_data.__dict__, before)
        self.assertFalse(self.app.project_dirty)
        editor = self.app._open_support_design_settings()
        editor.apply()
        self.assertTrue(self.app.project_data.uses_member_design)
        self.assertFalse(self.app.project_data.member_elevations['struts'])
        self.assertEqual(self.app.struts[0]['material_spec'], '甲')
        self.assertEqual(self.app._project_results.last_calculated_time, 'original')
        self.assertTrue(self.app.project_dirty)
        self.assertFalse(self.errors)

    def test_mixed_material_requires_explicit_slot_selection_and_difference_confirmation(self):
        self.app.project_data.replace_table('struts', [{'StrutID': 'S1', 'Zoning': 'A', 'material_spec': '甲'},
                                                      {'StrutID': 'S2', 'Zoning': 'A', 'material_spec': '乙'}])
        editor = self.app._open_support_design_settings()
        editor.apply()
        self.assertIn('待處理', editor.error_var.get())
        self.assertFalse(self.app.project_data.uses_member_design)
        editor.zone_form_combos['strut'].current(1)
        editor.sync_fields()
        editor.apply()
        self.assertIn('確認', editor.error_var.get())
        editor.conversion_checkbox.invoke()
        editor.apply()
        self.assertTrue(self.app.project_data.uses_member_design)
        self.assertEqual([row['material_spec'] for row in self.app.struts], ['甲', '甲'])
        self.assertFalse(self.errors)

    def test_paused_review_child_stages_then_outer_commit_adopts_both_owners_without_recognition(self):
        fixture = source_fixtures.DxfConstraintSourcePortTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.app.project_data = ProjectDataModel()
        self.app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        self.app.dxf_last_import_debug = fixture.session.serialize_review_state()
        original = copy.deepcopy(self.app.dxf_last_import_debug)
        with patch.object(DXFImporter, 'convert', side_effect=AssertionError('conversion recognized')):
            parent = self.app._open_support_design_settings()
            parent.apply()
            self.assertIn('暫停', parent.error_var.get())
            parent.context.conversion.open_paused_review()
            child = self.app._paused_design_conversion_dialog
            child.add_zone()
            child.zone_elevation.set('0')
            child.add_form()
            child.zone_form_combos['strut'].current(1)
            child.left_list.selection_set(child.left_list.get_children())
            child.move_right()
            child.form_role_var.set('圍令')
            child._select_form_role()
            child.add_form()
            child.zone_form_combos['waler'].current(1)
            child.member_role_var.set('圍令')
            child._select_member_role()
            child.left_list.selection_set(child.left_list.get_children())
            child.move_right()
            self.assertFalse(child._conversion_report.unresolved, child._conversion_report)
            child.conversion_checkbox.invoke()
            child.apply()
            self.assertEqual(self.app.dxf_last_import_debug, original)
            self.assertFalse(self.app.project_data.uses_member_design)
            parent.apply()
        self.assertTrue(self.app.project_data.uses_member_design)
        self.assertEqual(self.app.dxf_last_import_debug['support_design_settings']['format_version'], 2)
        self.assertFalse(self.app.project_data.support_design_settings.zones)
        self.assertTrue(self.app.dxf_last_import_debug['support_design_settings']['zones'])
        self.assertFalse(self.errors)
