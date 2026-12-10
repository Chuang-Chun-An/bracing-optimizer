"""Native Review presentation of ordinary initial settings and source facts."""
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_dxf_initial_design_settings import two_level_source


class InitialDesignPresentationTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'drawing.dxf'
        self.enterContext(patch.object(DXFImportDialog, '_ui_state_path', return_value=self.path.with_suffix('.json')))

    def inspect(self, roles, expected_spec, expected_width):
        session = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
            support_design_enabled=True, support_design_version=2,
            material_specs=({'Usage': '圍令', 'Spec': 'RC'},))
        session.recognize(roles)
        settings = session.support_design_state.settings
        self.assertTrue(settings.forms)
        self.assertTrue(all(f.material_spec == '' for f in settings.forms))
        with patch('tkinter.messagebox.showwarning') as warning, patch('tkinter.messagebox.askyesno') as ask:
            dialog = DXFImportDialog(self.root, self.path, initial_state=session.serialize_review_state(),
                initial_world_result=session.world_result, resume_review=True,
                support_design_enabled=True, support_design_version=2,
                material_specs=session.material_specs)
            self.root.update()
            member = dialog.review_workflow.result.walers[0]
            rows = dict(dialog._engineering_data_rows(member))
            self.assertEqual(rows['材料規格'], '—')  # Existing blank-value presentation.
            self.assertEqual(rows['圖面材料判讀'], expected_spec)
            self.assertEqual(rows['圖面判讀來源'], 'HATCH 外框' if expected_spec == 'RC' else '—')
            self.assertEqual(rows['圖面寬度（mm）'], dialog._engineering_width_display(expected_width))
            item = dialog.review_workflow.review_item_for_member(member.id)
            self.assertIsNotNone(item)
            dialog._selected_review_item = lambda: item
            dialog._open_waler_contact_adjustment()
            self.root.update()
            self.assertEqual(dialog._waler_contact_target_id, member.id)
            self.assertIsNotNone(dialog.waler_contact_window)
            review = next(
                value
                for value in dialog.review_workflow.world_result.waler_contact_reviews
                if value.waler_id == member.id
            )
            self.assertEqual(
                dialog.waler_contact_value_vars['adopted_waler_width_mm'].get(),
                dialog._dimension_text(review.adopted_waler_width_mm),
            )
            dialog._close_waler_contact_adjustment()
            for waler in dialog.review_workflow.result.walers:
                info = dict(dialog._engineering_data_rows(waler))
                self.assertEqual(info['中心高程（m）'], '0.100' if waler.source_layer == 'SECONDARY' else '0.000')
            self.assertFalse(self.errors)
            warning.assert_not_called()
            ask.assert_not_called()
            for identifier in self.root.tk.call('after', 'info'):
                self.root.after_cancel(identifier)

    def test_hatch_rc_is_source_information_while_design_material_stays_blank(self):
        from tests.test_dxf_hatch_waler_recognition import _add_edge_hatch
        document = ezdxf.new('R2018')
        for layer in ('WALER', 'STRUT'):
            document.layers.new(layer)
        model = document.modelspace()
        for y in (0., 5000.):
            _add_edge_hatch(model, ((0., y), (10000., y), (10000., y+800.), (0., y+800.)))
        model.add_line((5000.,800.),(5000.,5000.),dxfattribs={'layer':'STRUT'})
        document.saveas(self.path)
        self.inspect({'WALER':'waler', 'STRUT':'strut'}, 'RC', 800.)

    def test_general_350_width_is_source_information_without_material_selection(self):
        self.inspect(two_level_source(self.path), '—', 350.)
