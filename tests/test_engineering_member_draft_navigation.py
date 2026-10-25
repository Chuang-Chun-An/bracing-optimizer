"""Draft decisions precede persistence, project replacement and shutdown."""

from unittest.mock import Mock, patch
from types import SimpleNamespace

from tests import test_project_navigation_guard as navigation
from bracing_optimizer.presentation.project_navigation import NavigationGuardOutcome, ProjectSaveOutcome


class MemberDraftNavigationTests(navigation.ProjectNavigationFixture):
    def build_app(self):
        app = super().build_app()
        app._field_label = lambda _table, field: field
        app._reload_member_draft_display = Mock()
        app._confirm_engineering_impact = Mock(return_value=True)
        app._ask_member_draft_action = Mock(return_value="stay")
        app._member_draft = app._new_member_draft("walers", 0)
        app._member_draft.values["EndX"] = "1200"
        return app

    def test_open_cancel_target_does_not_resolve_or_touch_draft(self):
        app = self.build_app()
        app._select_project_case_for_open.return_value = None
        before = self.snapshot(app)
        app._load_selected_project_case()
        app._ask_member_draft_action.assert_not_called()
        app.load_project_case.assert_not_called()
        self.assert_snapshot_unchanged(before, app)
        self.assertEqual(app._member_draft.values["EndX"], "1200")

    def test_clean_project_pending_draft_cannot_bypass_navigation(self):
        app = self.build_app()
        app.project_dirty = False
        before = self.snapshot(app)
        app._reset_to_new_project = Mock()
        app._new_project()
        app._load_selected_project_case()
        app._reset_to_new_project.assert_not_called()
        app.load_project_case.assert_not_called()
        self.assertEqual(app._ask_member_draft_action.call_count, 2)
        self.assert_snapshot_unchanged(before, app)

    def test_apply_still_requires_dirty_decision_and_cancel_keeps_applied_input(self):
        app = self.build_app()
        app.project_dirty = False
        app._ask_member_draft_action.return_value = "apply"
        with patch("main.messagebox.askyesnocancel", return_value=None) as dirty:
            self.assertEqual(app._guard_unsaved_project_changes(), NavigationGuardOutcome.CANCELLED)
        dirty.assert_called_once()
        self.assertEqual(app.walers[0]["EndX"], 1200)
        self.assertTrue(app.project_dirty)
        self.assertFalse(app._member_draft_modified())

    def test_discard_draft_then_new_uses_formal_input_without_saving(self):
        app = self.build_app()
        app.project_dirty = False
        app._ask_member_draft_action.return_value = "discard"
        observed = []
        app._reset_to_new_project = lambda: observed.append(app.walers[0]["EndX"])
        with patch("main.messagebox.askyesnocancel") as dirty:
            app._new_project()
        dirty.assert_not_called()
        self.assertEqual(observed, [1000])
        self.assertFalse(app._member_draft_modified())

    def test_applied_input_survives_save_failure_or_save_as_cancel(self):
        for outcome in (ProjectSaveOutcome.cancelled(), ProjectSaveOutcome.failed("failure")):
            with self.subTest(outcome=outcome):
                app = self.build_app()
                app._ask_member_draft_action.return_value = "apply"
                app._save_current_project = Mock(return_value=outcome)
                with patch("main.messagebox.askyesnocancel", return_value=True):
                    self.assertEqual(app._guard_unsaved_project_changes(), NavigationGuardOutcome.CANCELLED)
                self.assertEqual(app.walers[0]["EndX"], 1200)
                self.assertTrue(app.project_dirty)

    def test_invalid_draft_stops_save_save_as_validate_and_all_solvers(self):
        app = self.build_app()
        app._member_draft.values["EndX"] = "invalid"
        app._ask_member_draft_action.return_value = "apply"
        app.save_project_case = Mock()
        app._ensure_solver_input_builders = Mock()
        app._ensure_solver_operation_registry = Mock()
        with patch("main.ProjectDataValidator") as validator, patch("main.simpledialog.askstring") as name:
            self.assertEqual(app._save_current_project().status.value, "cancelled")
            self.assertEqual(app._save_project_as().status.value, "cancelled")
            self.assertFalse(app.validate_data())
            for entry in (app._open_support_solver, app._open_waler_solver,
                          app._open_waler_global_solver, app._open_single_support_solver):
                entry()
        validator.assert_not_called()
        name.assert_not_called()
        app.save_project_case.assert_not_called()
        app._ensure_solver_input_builders.assert_not_called()
        app._ensure_solver_operation_registry.assert_not_called()
        self.assertEqual(app._member_draft.values["EndX"], "invalid")

    def test_close_stay_and_invalid_apply_keep_window_and_draft(self):
        for action in ("stay", "apply"):
            with self.subTest(action=action):
                app = self.build_app()
                app._member_draft.values["EndX"] = "invalid"
                app._ask_member_draft_action.return_value = action
                with patch("main.messagebox.askyesnocancel") as dirty:
                    app._on_main_window_close()
                dirty.assert_not_called()
                app.root.destroy.assert_not_called()
                self.assertEqual(app._member_draft.values["EndX"], "invalid")

    def test_guard_reentry_and_child_dialog_stop_outer_action(self):
        app = self.build_app()
        app._resolving_member_draft = True
        self.assertFalse(app._resolve_pending_engineering_draft())
        app._resolving_member_draft = False
        app._member_jack_dialog = Mock()
        app._member_jack_dialog.winfo_exists.return_value = True
        self.assertFalse(app._resolve_pending_engineering_draft())
        app._member_jack_dialog.lift.assert_called_once()
        app._ask_member_draft_action.assert_not_called()

    def test_stay_stops_row_mutations_and_completed_dxf_adoption(self):
        app = self.build_app()
        before = self.snapshot(app)
        # These commands must stop before reading selection or staging mutations.
        for operation in (app.add_row, app.delete_row, lambda: app._move_current_table_row(1)):
            operation()
            self.assert_snapshot_unchanged(before, app)
        app._coerce_dxf_dialog_outcome = Mock(return_value=SimpleNamespace(action="complete"))
        app._remember_dxf_review = Mock()
        app._complete_dxf_review = Mock()
        self.assertIsNone(app._handle_dxf_review_outcome(object(), "source.dxf"))
        app._remember_dxf_review.assert_not_called()
        app._complete_dxf_review.assert_not_called()
        self.assert_snapshot_unchanged(before, app)
