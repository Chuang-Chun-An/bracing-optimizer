import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from dataclasses import FrozenInstanceError, fields

import ezdxf

from dxf_import.recognition_progress import STAGES, RecognitionProgress, ProgressReporter
from dxf_import.recognition_progress_view import STAGE_LABELS, progress_text
from dxf_import.importer import DXFImporter
from dxf_import.models import DXFImportError
from dxf_import.review_workflow import DXFReviewWorkflow


def create_progress_fixture(path):
    document = ezdxf.new("R2018")
    for layer in ("圍令", "支撐", "圍令-L2"):
        document.layers.add(layer)
    space = document.modelspace()
    for y in (-350, 10000):
        hatch = space.add_hatch(dxfattribs={"layer": "圍令"})
        hatch.paths.add_polyline_path(((0, y), (10000, y), (10000, y+350), (0, y+350)), is_closed=True)
    space.add_lwpolyline(((4800, 0), (5200, 0), (5200, 10000), (4800, 10000)),
                        close=True, dxfattribs={"layer": "支撐"})
    document.saveas(path)
    return {"圍令": "waler", "支撐": "strut", "圍令-L2": "waler_secondary"}


class WorkflowProgressTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "progress.dxf"
        self.roles = create_progress_fixture(self.path)

    def workflow(self):
        return DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
                                 support_design_enabled=True, support_design_version=2)

    def test_observed_result_and_payload_equal_unobserved(self):
        plain, observed = self.workflow(), self.workflow()
        events = []
        mutation = plain.recognize(self.roles)
        self.assertEqual(mutation, observed.recognize(self.roles, progress_callback=events.append))
        self.assertEqual(plain.world_result, observed.world_result)
        self.assertEqual(plain.review_items, observed.review_items)
        self.assertEqual(plain.revision, observed.revision)
        self.assertEqual(plain.serialize_review_state(), observed.serialize_review_state())
        self.assertEqual(list(dict.fromkeys(e.stage_id for e in events)), list(STAGES[:9]))
        self.assertEqual([e.layer_name for e in events if e.stage_id == "waler"],
                         [None, "圍令", "圍令-L2"])
        for role in ("brace", "corner_brace", "column", "beam"):
            self.assertEqual([e.layer_name for e in events if e.stage_id == role], [None])
        self.assertFalse(any("progress" in key for key in observed.serialize_review_state()))

    def test_errors_do_not_report_success_or_change_failure_semantics(self):
        plain, observed = self.workflow(), self.workflow()
        before = observed.revision
        events = []
        for workflow in (plain, observed):
            with self.assertRaises(DXFImportError):
                workflow.recognize({"missing": "waler"},
                    **({"progress_callback": events.append} if workflow is observed else {}))
        self.assertEqual(plain.world_result, observed.world_result)
        self.assertEqual(observed.revision, before)
        self.assertEqual([e.stage_id for e in events], ["prepare"])

    def test_real_staging_retry_keeps_progress_monotonic(self):
        from dxf_import.corner_brace_activation import _CornerBraceTemplateRetry, _CornerBraceRecognitionOperation
        workflow = self.workflow()
        original = workflow._recognize_staged_with_trace
        events = []
        attempts = []
        def staged(*args, **kwargs):
            attempts.append(True)
            if len(attempts) == 1:
                kwargs["progress"]("corner_brace", "S-BEAM")
                raise _CornerBraceTemplateRetry(frozenset())
            return original(*args, **kwargs)
        with patch.object(workflow, "_recognize_staged_with_trace", side_effect=staged), \
             patch.object(_CornerBraceRecognitionOperation, "restart_after_template_failure") as restart:
            workflow.recognize(self.roles, progress_callback=events.append)
        self.assertEqual(len(attempts), 2)
        restart.assert_called_once()
        indices = [e.stage_index for e in events]
        self.assertEqual(indices, sorted(indices))
        self.assertEqual(events[2], RecognitionProgress("corner_brace"))

    def test_broken_observer_preserves_full_result(self):
        plain, observed = self.workflow(), self.workflow()
        plain.recognize(self.roles)
        def broken(_event):
            raise RuntimeError("observation failed")
        with self.assertLogs("dxf_import.recognition_progress", level="ERROR"):
            observed.recognize(self.roles, progress_callback=broken)
        self.assertEqual(plain.world_result, observed.world_result)


class ProgressContractTests(unittest.TestCase):
    def test_sequence_payload_and_labels(self):
        self.assertEqual(len(STAGES), 10)
        self.assertEqual(set(STAGES), set(STAGE_LABELS))
        self.assertEqual([RecognitionProgress(s).stage_index for s in STAGES], list(range(1, 11)))
        self.assertEqual({f.name for f in fields(RecognitionProgress)}, {"stage_id", "layer_name"})
        with self.assertRaises(FrozenInstanceError):
            RecognitionProgress("prepare").stage_id = "review"

    def test_layers_empty_roles_and_elapsed_text(self):
        events = []
        report = ProgressReporter(events.append)
        report("waler", " 圍令-L1 ")
        report("waler", "圍令-L2")
        report("strut")
        self.assertEqual(events[-1].layer_name, None)
        self.assertEqual([e.stage_index for e in events], [2, 2, 3])
        text = progress_text(events[0], 92.7)
        self.assertIn("2/10", text)
        self.assertIn(" 圍令-L1 ", text)
        self.assertIn("01:32", text)
        self.assertNotIn("%", text)
        self.assertNotIn("剩餘", text)

    def test_retry_preserves_high_water_and_clears_layer(self):
        events = []
        report = ProgressReporter(events.append)
        report("prepare")
        report("corner_brace", "S-BEAM")
        report.retry()
        for stage in STAGES[:5]:
            report(stage)
        report("column")
        self.assertEqual([e.stage_index for e in events], [1, 5, 5, 6])
        self.assertIsNone(events[2].layer_name)

    def test_optional_and_failed_observer_never_raise(self):
        for stage in STAGES:
            ProgressReporter()(stage)
        def broken(_event):
            raise RuntimeError("observer only")
        report = ProgressReporter(broken)
        with self.assertLogs("dxf_import.recognition_progress", level="ERROR"):
            report("prepare")
        report("waler")


if __name__ == "__main__":
    unittest.main()
