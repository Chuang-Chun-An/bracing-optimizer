"""Real Tk checks for member-only elevation editing, including the Y1A DXF."""

from collections import Counter
import copy
import tkinter as tk
from tkinter import ttk
import unittest

from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.member_elevations import ROLE_COLLECTIONS, elevation_identity
from dxf_import.models import SelectionState
from dxf_import.review_workflow import DXFReviewWorkflow
from tests import test_dxf_elevation_sources as source_fixtures
from tests.sample_dxf_assets import Y1A_DXF_PATH


def descendants(parent):
    for child in parent.winfo_children():
        yield child
        yield from descendants(child)


class MemberElevationGuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Tk display unavailable: {exc}')
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.callback_errors = []
        self.root.report_callback_exception = lambda *error: self.callback_errors.append(error)
        fixture = source_fixtures.ElevationSourcePipelineTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.dialog = self.make_dialog(fixture.session)

    def make_dialog(self, workflow):
        # Build only the two production panels, without unrelated preview windows.
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.tk, dialog.ttk = tk, ttk
        dialog.window = self.root
        dialog.review_workflow = workflow
        dialog.result = workflow.result
        dialog.engineering_data_rows_frame = ttk.Frame(self.root)
        dialog.engineering_empty_var = tk.StringVar()
        dialog.selection_state = SelectionState(selected_component_id=workflow.result.walers[0].id)
        dialog._selected_member = lambda: workflow.member_by_id(dialog.selected_member_id)
        dialog._sync_review_workflow_state = lambda: setattr(dialog, 'result', workflow.result)

        def refresh():
            dialog._sync_review_workflow_state()
            dialog._update_engineering_data_panel(dialog._selected_member())

        dialog._refresh_result_views = refresh
        return dialog

    def test_legacy_individual_panel_reopens_without_group_editor_or_state_change(self):
        workflow = self.dialog.review_workflow
        before, revision = copy.deepcopy(workflow.serialize_review_state()), workflow.revision
        self.assertTrue(any(subject.catalogue_only for subject in workflow.member_elevations.subjects))
        self.assertFalse(hasattr(self.dialog, '_open_elevation_settings'))
        self.assertFalse(hasattr(self.dialog, '_elevation_settings_draft'))
        for _ in range(2):
            self.dialog._update_engineering_data_panel(workflow.result.walers[0])
            self.assertIsNotNone(self.dialog.center_elevation_entry)
            self.assertEqual(workflow.serialize_review_state(), before)
            self.assertEqual(workflow.revision, revision)
        self.assertFalse(self.callback_errors)

    def test_v2_has_no_group_or_individual_elevation_bypass(self):
        from tests import test_dxf_member_design as fixtures
        fixture = fixtures.DxfMemberDesignTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.commit(fixture.settings())
        dialog = self.make_dialog(fixture.session)
        dialog._update_engineering_data_panel(fixture.session.result.walers[0])
        self.assertIsNone(dialog.center_elevation_entry)
        self.assertFalse(any(isinstance(widget, ttk.Button) and widget.cget('text') == '套用'
                             for widget in descendants(dialog.engineering_data_rows_frame)))
        self.assertFalse(hasattr(dialog, '_open_elevation_settings'))
        before = fixture.session.serialize_review_state()
        from dxf_import.models import DXFImportError
        with self.assertRaisesRegex(DXFImportError, '設計分區'):
            dialog._commit_review_member_elevation()
        self.assertEqual(fixture.session.serialize_review_state(), before)

    def test_selection_targets_current_member_and_stale_source_context_is_rejected(self):
        dialog = self.dialog
        workflow = dialog.review_workflow
        first, second = workflow.result.walers
        dialog._update_engineering_data_panel(first)
        self.assertEqual(dialog.center_elevation_context[:2], ('waler', first.id))
        dialog.selection_state = SelectionState(selected_component_id=second.id)
        dialog._update_engineering_data_panel(second)
        self.assertFalse(any(isinstance(widget, ttk.Combobox)
                             for widget in descendants(dialog.engineering_data_rows_frame)))
        self.assertEqual(dialog.center_elevation_context[:2], ('waler', second.id))
        before_first = workflow.elevation('waler', first.id)
        history = dict(workflow.member_elevations.group_values_mm)
        dialog.center_elevation_var.set('-2')
        dialog._commit_review_member_elevation()
        self.assertEqual(workflow.elevation('waler', second.id).value_mm, -2000)
        self.assertEqual(workflow.elevation('waler', first.id), before_first)
        self.assertEqual(workflow.member_elevations.group_values_mm, history)
        # A callback retained from the removed picker cannot bypass the workflow.
        source = next(subject for subject in workflow.member_elevations.subjects if subject.catalogue_only)
        dialog.center_elevation_context = (source.role, source.member_id, workflow.revision,
                                           workflow._current_source_fingerprint())
        before = workflow.serialize_review_state()
        dialog.center_elevation_var.set('-4')
        dialog._commit_review_member_elevation()
        self.assertIn('重新選取目前', dialog.center_elevation_status_var.get())
        self.assertEqual(workflow.serialize_review_state(), before)
        # Refresh binds the input back to the currently selected member.
        dialog._update_engineering_data_panel(workflow.member_by_id(second.id))
        for text in ('invalid', '', '-2'):
            before, revision = workflow.serialize_review_state(), workflow.revision
            dialog.center_elevation_var.set(text)
            dialog._commit_review_member_elevation()
            self.assertEqual(workflow.serialize_review_state(), before)
            self.assertEqual(workflow.revision, revision)
        self.assertFalse(self.callback_errors)

    @unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A sample DXF unavailable')
    def test_y1a_keeps_sixteen_braces_and_shared_outline_centerline_elevations(self):
        importer = DXFImporter(Y1A_DXF_PATH).read()
        usage = {label: role for role, label in USAGE_LABELS.items()}
        roles = {layer: usage[label] for layer, label in default_layer_mapping_for_file(Y1A_DXF_PATH).items()
                 if layer in importer.layer_names}
        workflow = DXFReviewWorkflow(importer, Y1A_DXF_PATH)
        workflow.recognize(roles)
        dialog = self.make_dialog(workflow)
        self.assertFalse(hasattr(dialog, '_open_elevation_settings'))
        self.assertEqual(len(workflow.result.braces), 16)
        sources = [subject for subject in workflow.member_elevations.subjects if subject.catalogue_only]
        # Brace sources stay 32; the unified CornerBrace lifecycle also lists
        # all 52 Y1A CornerBrace sources in the same source catalogue.
        self.assertEqual(Counter(subject.role for subject in sources), {'brace': 32, 'corner_brace': 52})
        owners = dict(workflow.world_result.source_elevation_bindings)
        catalogue = {elevation_identity(role, member): member
                     for role, member in workflow.world_result.source_member_catalogue}
        for brace in workflow.result.braces:
            identity = elevation_identity('brace', brace)
            bound = [catalogue[key] for key, owner in owners.items() if owner == identity]
            self.assertEqual(len(bound), 2)
            self.assertEqual({member.source_entity_types for member in bound}, {('LINE',), ('LWPOLYLINE',)})
        brace = next(member for member in workflow.result.braces if member.id == 'B5')
        self.assertEqual(set(brace.source_handles), {'CF856', 'CF85A'})
        before = {(role, member.id): workflow.elevation(role, member.id)
                  for role, collection in ROLE_COLLECTIONS.items()
                  for member in getattr(workflow.result, collection)}
        bindings = dict(workflow.member_elevations.source_bindings)
        history = dict(workflow.member_elevations.group_values_mm)
        dialog.selection_state = SelectionState(selected_component_id=brace.id)
        dialog._update_engineering_data_panel(brace)
        self.assertFalse(any(isinstance(widget, ttk.Combobox)
                             for widget in descendants(dialog.engineering_data_rows_frame)))
        dialog.center_elevation_var.set('-3.5')
        dialog._commit_review_member_elevation()
        self.assertFalse(self.callback_errors)
        self.assertEqual(dialog.center_elevation_status_var.get(), '')
        self.assertEqual(len(workflow.result.braces), 16)
        self.assertEqual(workflow.member_elevations.source_bindings, bindings)
        self.assertEqual(workflow.member_elevations.group_values_mm, history)
        for key, reading in before.items():
            actual = workflow.elevation(*key)
            self.assertEqual(actual.value_mm, -3500 if key == ('brace', 'B5') else reading.value_mm)
        for handle in ('CF856', 'CF85A'):
            self.assertEqual(workflow.elevation('brace', f'source:brace:{handle}').value_mm, -3500)
