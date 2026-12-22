"""Thread ownership, progress and terminal lifecycle using real Tk widgets."""

import tempfile
import threading
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from dxf_import.dialog import DXFImportDialog
from dxf_import.models import DXFImportError
from dxf_import.recognition_progress import RecognitionProgress
from tests.test_dxf_recognition_progress import create_progress_fixture
from tests.recognition_gui_helpers import wait_for_recognition
from tests.sample_dxf_assets import Y1A_DXF_PATH
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.review_workflow import DXFReviewWorkflow


class RecognitionDialogTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.addCleanup(self.destroy_root)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "progress.dxf"
        create_progress_fixture(self.path)
        self.callback_errors = []
        self.root.report_callback_exception = lambda *args: self.callback_errors.append(args)
        self.enterContext(patch.object(DXFImportDialog, "_load_ui_state", return_value={}))
        self.enterContext(patch.object(DXFImportDialog, "_save_ui_state"))
        self.enterContext(patch.object(DXFImportDialog, "_open_preview_window"))
        self.errors = self.enterContext(patch("tkinter.messagebox.showerror"))
        self.dialog = DXFImportDialog(self.root, self.path,
            support_design_enabled=True, support_design_version=2)
        self.root.update()

    def destroy_root(self):
        for token in self.root.tk.call("after", "info"):
            self.root.tk.call("after", "cancel", token)
        self.root.destroy()

    def pump_until(self, predicate):
        deadline = time.perf_counter() + 10
        while not predicate():
            self.root.update()
            if time.perf_counter() >= deadline:
                self.fail("Tk condition did not become true")

    def test_worker_queue_stage_elapsed_and_action_guards(self):
        dialog = self.dialog
        started, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        original = dialog.review_workflow.recognize
        worker_threads, ui_threads, texts = [], [], []
        main_thread = threading.get_ident()
        dialog.status_var.trace_add("write", lambda *_: texts.append(dialog.status_var.get()))
        def recognize(roles, *, progress_callback):
            worker_threads.append(threading.get_ident())
            progress_callback(RecognitionProgress("corner_brace", "S-BEAM"))
            started.set()
            if not release.wait(10):
                raise AssertionError("Test failed to release worker")
            return original(roles)
        original_refresh = dialog._refresh_result_views
        def refresh():
            ui_threads.append(threading.get_ident())
            self.assertTrue(dialog._recognition_projecting)
            self.assertIn("10/10", dialog.status_var.get())
            original_refresh()
        with patch.object(dialog.review_workflow, "recognize", side_effect=recognize) as run, \
             patch.object(dialog, "_refresh_result_views", side_effect=refresh):
            dialog._convert_preview()
            self.pump_until(lambda: started.is_set() and "S-BEAM" in dialog.status_var.get())
            run_id = dialog._recognition_run_id
            start_time = dialog._recognition_started
            dialog._convert_preview()
            self.assertEqual(dialog._recognition_run_id, run_id)
            self.assertEqual(dialog._recognition_started, start_time)
            self.assertTrue(dialog.pause_button.instate(["disabled"]))
            self.assertTrue(dialog.layer_settings_button.instate(["disabled"]))
            self.assertEqual(str(dialog.recognition_progressbar.cget("mode")), "indeterminate")
            revision = dialog.review_workflow.revision
            for command in (dialog._pause, dialog._cancel, dialog._close_dialog,
                            dialog._apply, dialog._open_layer_settings,
                            dialog._confirm_selected_review_item):
                command()
                self.assertIn("請等待", dialog.status_var.get())
            self.assertEqual(dialog.review_workflow.revision, revision)
            self.assertTrue(dialog.window.winfo_exists())
            dialog.window.tk.call(dialog.window.protocol("WM_DELETE_WINDOW"))
            self.assertIn("請等待", dialog.status_var.get())
            self.assertIsNone(dialog.world_result)
            dialog._recognition_started -= 2
            self.pump_until(lambda: "00:02" in dialog.status_var.get())
            release.set()
            wait_for_recognition(dialog)
            run.assert_called_once()
        self.assertEqual(ui_threads, [main_thread])
        self.assertNotEqual(worker_threads, [main_thread])
        self.assertTrue(any("10/10" in text for text in texts))
        self.assertFalse(any("%" in text or "剩餘" in text for text in texts))
        self.assertIsNotNone(dialog.world_result)
        self.assertFalse(dialog.pause_button.instate(["disabled"]))
        self.assertFalse(dialog.recognition_progressbar.winfo_manager())
        self.assertFalse(self.callback_errors)
        self.errors.assert_not_called()

    def test_errors_and_late_messages_leave_stable_state(self):
        dialog = self.dialog
        main_thread = threading.get_ident()
        observed_threads = []
        def show_error(*args, **kwargs):
            observed_threads.append(threading.get_ident())
            self.assertFalse(dialog._recognition_running)
            self.assertFalse(dialog.recognition_progressbar.winfo_manager())
        self.errors.side_effect = show_error
        for error in (DXFImportError("來源錯誤"), RuntimeError("unexpected")):
            with self.subTest(error=type(error).__name__), \
                 patch.object(dialog.review_workflow, "recognize", side_effect=error):
                dialog._perform_conversion()
                wait_for_recognition(dialog)
                stable_text = dialog.status_var.get()
                self.assertIn(str(error), stable_text)
                self.assertTrue(dialog.apply_button.instate(["disabled"]))
                self.assertFalse(dialog.pause_button.instate(["disabled"]))
                run_id = dialog._recognition_run_id
                dialog._recognition_queue.put((run_id, "progress", RecognitionProgress("waler", "old")))
                dialog._poll_recognition(run_id)
                dialog._complete_recognition(run_id - 1, "success", None)
                self.assertEqual(dialog.status_var.get(), stable_text)
                self.assertIsNone(dialog._recognition_poll_id)
        self.assertEqual(observed_threads, [main_thread, main_thread])
        self.assertFalse(self.callback_errors)

    def test_thread_start_failure_releases_controls(self):
        with patch("dxf_import.dialog.Thread.start", side_effect=RuntimeError("cannot start")):
            self.dialog._perform_conversion()
        self.assertFalse(self.dialog._recognition_running)
        self.assertFalse(self.dialog.pause_button.instate(["disabled"]))
        self.assertIn("cannot start", self.dialog.status_var.get())
        self.assertFalse(self.dialog.recognition_progressbar.winfo_manager())

    def test_forced_destroy_ignores_worker_completion(self):
        dialog = self.dialog
        release = threading.Event()
        self.addCleanup(release.set)
        def recognize(*args, **kwargs):
            release.wait(10)
            raise DXFImportError("after destruction")
        with patch.object(dialog.review_workflow, "recognize", side_effect=recognize):
            dialog._perform_conversion()
            run_id = dialog._recognition_run_id
            dialog.window.destroy()
            release.set()
            dialog._recognition_worker.join(10)
            self.assertFalse(dialog._recognition_worker.is_alive())
            dialog._poll_recognition(run_id)
            dialog._complete_recognition(run_id, "error", DXFImportError("late"))
        self.assertFalse(dialog._recognition_running)
        self.errors.assert_not_called()
        self.assertFalse(self.callback_errors)

    @unittest.skipUnless(Y1A_DXF_PATH.is_file(), "Official Y1A fixture unavailable")
    def test_official_fixture_background_equals_synchronous(self):
        importer = DXFImporter(Y1A_DXF_PATH).read()
        mapping = default_layer_mapping_for_file(Y1A_DXF_PATH)
        roles = {layer: DXFImportDialog.USE_TO_ROLE[mapping.get(layer, "忽略")]
                 for layer in importer.layer_names}
        plain = DXFReviewWorkflow(importer, Y1A_DXF_PATH,
            support_design_enabled=True, support_design_version=2)
        plain.recognize(roles)
        dialog = DXFImportDialog(self.root, Y1A_DXF_PATH,
            support_design_enabled=True, support_design_version=2)
        dialog._perform_conversion()
        wait_for_recognition(dialog, timeout=120)
        self.assertEqual(dialog.world_result, plain.world_result)
        self.assertEqual(dialog.review_workflow.review_items, plain.review_items)
        self.assertEqual(dialog.review_workflow.revision, plain.revision)
        state = dialog._build_review_state()
        # Dialog adds its existing diagnostics snapshot/coordinate UI; the
        # authoritative serialized workflow inputs are compared independently.
        self.assertEqual(dialog.review_workflow.serialize_review_state(), plain.serialize_review_state())
        for name in ("progress", "elapsed", "run_id", "worker"):
            self.assertNotIn(name, state)
        self.errors.assert_not_called()
        self.assertFalse(self.callback_errors)


if __name__ == "__main__":
    unittest.main()
