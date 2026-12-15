from tests.dxf_waler_fixtures import add_waler_face
import copy
import json
import shutil
import tempfile
import unittest
from tests.recognition_gui_helpers import recognize_and_wait
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import ezdxf

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import (
    PausedReviewRelinkRequest,
    PausedReviewRelinkStatus,
)
from bracing_optimizer.infrastructure.project_persistence import (
    DxfAssetManager,
    DxfCompatibilityChecker,
    DxfWorkflowStatus,
    ProjectPersistenceError,
    ProjectSerializer,
    dxf_workflow_status_from_payload,
)
from dxf_import.dialog import (
    DXFImportDialog,
    DXFImportDialogOutcome,
)
from dxf_import.importer import DXFImporter, Y29_LAYER_MAPPING
from dxf_import.models import (
    CoordinateSystem,
    DXFImportError,
    DXFImportResult,
    ValidationMessage,
    Waler,
)
from dxf_import.models import GeometryTolerances
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.source_exclusion import source_file_fingerprint
from dxf_import.validation import build_problem_records
from main import SupportInputApp
from tests.sample_dxf_assets import Y05_DXF_PATH, Y29_DXF_PATH


def create_dxf(path: Path, *, offset: float = 0.0) -> Path:
    document = ezdxf.new("R2018")
    document.modelspace().add_line((offset, 0), (offset + 1000, 0))
    document.saveas(path)
    return path


def empty_result(
    source: Path,
    *,
    messages=(),
) -> DXFImportResult:
    return DXFImportResult(
        source_path=str(source),
        source_fingerprint=source_file_fingerprint(source),
        layer_names=("0",),
        selected_layers={},
        layer_info=(),
        walers=(),
        struts=(),
        braces=(),
        entity_debug=(),
        messages=tuple(messages),
        source_entity_counts={},
        layer_classification={"0": "ignore"},
    )


def review_state(source: Path, **updates):
    state = {
        "review_state_version": 1,
        "source_path": str(source),
        "source_fingerprint": source_file_fingerprint(source),
        "layer_classification": {"0": "ignore"},
        "coordinate_system": {
            "mode": "local",
            "origin_x": 125.0,
            "origin_y": -75.0,
            "source": "selected_candidate_point",
        },
        "import_mode": "replace",
        "excluded_sources": [],
        "manual_overrides": [],
        "double_support_decisions": [],
    }
    state.update(updates)
    return state


class FakeButton:
    def __init__(self, managed=False):
        self.managed = managed

    def pack(self, **_kwargs):
        self.managed = True

    def pack_forget(self):
        self.managed = False

    def winfo_manager(self):
        return "pack" if self.managed else ""


class FakeVariable:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class DxfLayerPreselectionWorkflowTests(unittest.TestCase):
    """Exercise real initialization, refresh, Pause and Resume without preview IO."""

    def setUp(self):
        import tkinter as tk

        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.root.withdraw()
        self.addCleanup(self.destroy_root)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.source = Path(temporary.name) / "new-case.dxf"
        document = ezdxf.new("R2018")
        for layer in ("圍令", "支撐", "圍令背填"):
            document.layers.add(layer)
        model = document.modelspace()
        for y in (-350, 10000):
            hatch = model.add_hatch(dxfattribs={"layer": "圍令"})
            hatch.paths.add_polyline_path(
                ((0, y), (10000, y), (10000, y + 350), (0, y + 350)),
                is_closed=True,
            )
        model.add_lwpolyline(
            ((4800, 0), (5200, 0), (5200, 10000), (4800, 10000)),
            close=True, dxfattribs={"layer": "支撐"},
        )
        model.add_line((15000, 0), (15000, 3000), dxfattribs={"layer": "圍令背填"})
        document.saveas(self.source)
        for method, options in (
            ("_load_ui_state", {"return_value": {}}),
            ("_save_ui_state", {}),
            ("_open_preview_window", {}),
        ):
            patcher = patch.object(DXFImportDialog, method, **options)
            patcher.start()
            self.addCleanup(patcher.stop)
        error_patcher = patch("tkinter.messagebox.showerror", side_effect=AssertionError("Unexpected conversion error"))
        error_patcher.start()
        self.addCleanup(error_patcher.stop)

    def destroy_root(self):
        for timer in self.root.tk.call("after", "info"):
            # Child widgets own their registered Tcl commands; let their
            # destroy() delete them after cancelling the pending timer only.
            self.root.tk.call("after", "cancel", timer)
        self.root.destroy()

    def dialog(self, **kwargs):
        dialog = DXFImportDialog(self.root, self.source, cad_event_watcher=Mock(), **kwargs)
        dialog.window.withdraw()
        return dialog

    def test_real_initialization_uses_partial_saved_legacy_and_restore_gate(self):
        cases = (
            ({}, "圍令（第一層）"),
            ({"initial_state": {"layer_classification": {"圍令背填": "ignore"}}}, "忽略"),
            ({"initial_state": {"layer_assignments": [
                {"layer_name": "圍令背填", "layer_type": "auxiliary"},
            ]}}, "輔助線"),
            ({"initial_state": {
                "source_path": "different-source.dxf",
                "layer_classification": {"圍令背填": "auxiliary"},
            }}, "圍令（第一層）"),
            ({"initial_state": {"layer_classification": {"圍令背填": "auxiliary"}},
              "restore_saved_layer_classification": False}, "圍令（第一層）"),
        )
        for kwargs, expected in cases:
            with self.subTest(kwargs=kwargs):
                dialog = self.dialog(**kwargs)
                self.assertEqual(dialog.layer_use_vars["圍令背填"].get(), expected)
                self.assertEqual(dialog.layer_use_vars["圍令"].get(), "圍令（第一層）")
                self.assertEqual(dialog.layer_use_vars["支撐"].get(), "支撐")
                dialog.window.destroy()

    def test_manual_choices_survive_actual_refresh_and_re_recognition(self):
        dialog = self.dialog()
        self.assertEqual(dialog.layer_use_vars["圍令背填"].get(), "圍令（第一層）")
        with patch("dxf_import.dialog.infer_layer_usage", side_effect=AssertionError("Re-inference after initialization")) as inference:
            for label, usage in (("輔助線", "auxiliary"), ("忽略", "ignore"), ("圍令（第二層）", "waler_secondary")):
                with self.subTest(usage=usage):
                    dialog.layer_use_vars["圍令背填"].set(label)
                    recognize_and_wait(dialog)
                    dialog._refresh_result_views()
                    recognize_and_wait(dialog)
                    self.assertEqual(dialog.layer_use_vars["圍令背填"].get(), label)
                    self.assertEqual(dialog.world_result.layer_classification["圍令背填"], usage)
            inference.assert_not_called()

    def test_known_template_initialization_and_conversion_ignore_unlisted_layers(self):
        self.source = self.source.rename(self.source.with_name(Y05_DXF_PATH.name))
        with patch("dxf_import.dialog.infer_layer_usage", side_effect=AssertionError("Template must skip inference")) as inference:
            dialog = self.dialog()
            self.assertEqual(dialog.layer_use_vars["圍令"].get(), "圍令（第一層）")
            self.assertEqual(dialog.layer_use_vars["支撐"].get(), "支撐")
            self.assertEqual(dialog.layer_use_vars["圍令背填"].get(), "忽略")
            recognize_and_wait(dialog)
            self.assertEqual(dialog.world_result.layer_classification["圍令背填"], "ignore")
            dialog.layer_use_vars["圍令背填"].set("輔助線")
            recognize_and_wait(dialog)
            self.assertEqual(dialog.world_result.layer_classification["圍令背填"], "auxiliary")
            inference.assert_not_called()

    def test_manual_choices_roundtrip_pause_json_disk_and_cached_resume(self):
        for label, usage in (("輔助線", "auxiliary"), ("忽略", "ignore"), ("圍令（第二層）", "waler_secondary")):
            with self.subTest(usage=usage):
                dialog = self.dialog()
                recognize_and_wait(dialog)
                baseline_keys = set(dialog._build_review_state())
                dialog.layer_use_vars["圍令背填"].set(label)
                recognize_and_wait(dialog)
                cached_world = dialog.world_result
                expected = dict(dialog._current_layer_roles())
                dialog._pause()
                self.assertEqual(dialog.dialog_action, "pause")
                state = json.loads(json.dumps(dialog.review_state))
                self.assertEqual(set(state), baseline_keys)
                self.assertEqual(state["review_state_version"], 2)
                self.assertEqual(state["layer_classification"], expected)
                self.assertEqual(
                    {item["layer_name"]: item["layer_type"] for item in state["layer_assignments"]}, expected,
                )
                for cache in (None, cached_world):
                    with patch("dxf_import.dialog.infer_layer_usage") as inference:
                        restored = self.dialog(initial_state=state, resume_review=True, initial_world_result=cache)
                        inference.assert_not_called()
                    if cache is not None:
                        # Dialog initialization may rebuild projections while
                        # replaying saved decisions, so verify cache contents.
                        self.assertIsNotNone(restored.world_result)
                        self.assertEqual(restored.world_result.layer_classification, expected)
                        self.assertEqual(restored.world_result.source_fingerprint, cached_world.source_fingerprint)
                    else:
                        self.assertIsNone(restored.world_result)
                    self.assertEqual(restored.layer_use_vars["圍令背填"].get(), label)
                    recognize_and_wait(restored)
                    self.assertEqual(restored.world_result.layer_classification, expected)
                    self.assertEqual(restored._build_review_state()["layer_classification"]["圍令背填"], usage)
                    restored.window.destroy()


class DxfReviewWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.source = create_dxf(self.root / "review.dxf")

    def tearDown(self):
        self.temp_dir.cleanup()

    def app(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.root = None
        app.project_cases_dir = self.root / "projects"
        app.project_cases_dir.mkdir(exist_ok=True)
        app.project_data = ProjectDataModel(
            walers=[{
                "WalerID": "W-OLD",
                "StartX": 0,
                "StartY": 0,
                "EndX": 1000,
                "EndY": 0,
            }]
        )
        app._project_results = ProjectResultModel()
        app.current_project_path = None
        app.project_dirty = False
        app.project_dirty_reason = ""
        app.dxf_last_import_debug = None
        app.dxf_workflow_status = DxfWorkflowStatus.NONE
        app.dxf_review_session = None
        app.dxf_asset = None
        app.dxf_asset_status_report = None
        app.last_dxf_compatibility_report = None
        app.dxf_asset_manager = DxfAssetManager()
        app.dxf_compatibility_checker = DxfCompatibilityChecker()
        app.solver_memory = {}
        app.support_candidate_cache = {}
        app.dxf_dialog_active = False
        app.dxf_import_status = ""
        app.dxf_import_error = ""
        app.cad_event_watcher = None
        app._refresh_tree = lambda _name: None
        app._refresh_results_tree = lambda **_kwargs: None
        app._refresh_project_case_list = lambda **_kwargs: None
        app.update_preview = lambda **_kwargs: None
        app.show_result = lambda _text: None
        return app

    def outcome(self, *, action="pause", result=None, state=None):
        result = result or empty_result(self.source)
        return DXFImportDialogOutcome(
            action=action,
            review_state=state or review_state(self.source),
            import_mode="replace",
            result=result,
            world_result=result,
        )

    def provisional_waler_workflow(self):
        fingerprint = source_file_fingerprint(self.source)
        waler = Waler(
            id="W14",
            start=(0.0, 0.0),
            end=(1000.0, 0.0),
            source_layer="WALER",
            source_handles=("58D",),
            source_entity_types=("LWPOLYLINE",),
            recognition_method="closed_outline_axis",
            centerline_computed=True,
            source_width=400.0,
            confidence=0.9,
            contact_face_state="provisional",
            source_width_state="unique",
        )
        result = DXFImportResult(
            source_path=str(self.source),
            source_fingerprint=fingerprint,
            layer_names=("WALER",),
            selected_layers={"waler": ("WALER",)},
            layer_info=(),
            walers=(waler,),
            struts=(),
            braces=(),
            entity_debug=(),
            messages=(
                ValidationMessage(
                    "error",
                    "WALER_ENVELOPE_AMBIGUOUS",
                    "ambiguous",
                    "waler",
                    ("58D",),
                ),
            ),
            source_entity_counts={},
        )
        importer = SimpleNamespace(
            source_fingerprint=fingerprint,
            layer_names=("WALER",),
            tolerances=GeometryTolerances(),
        )
        return DXFReviewWorkflow(
            importer,
            self.source,
            initial_world_result=result,
        )

    def test_generic_candidate_change_does_not_formalize_provisional_waler(self):
        workflow = self.provisional_waler_workflow()
        start_id, end_id, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 50.0), (1000.0, 50.0)
        )

        workflow.apply_candidate_change(
            "W14", start_id, end_id, "cad_manual"
        )

        self.assertEqual(workflow.world_result.walers[0].contact_face_state, "provisional")
        self.assertEqual(
            workflow.world_result.walers[0].engineering_line_authority,
            "automatic",
        )

    def test_waler_repair_plan_is_nonmutating_and_commit_is_atomic(self):
        workflow = self.provisional_waler_workflow()
        start_id, end_id, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 50.0), (1000.0, 50.0)
        )
        before = workflow.world_result

        plan = workflow.plan_waler_engineering_line_repair(
            "W14", start_id, end_id, "cad_manual"
        )

        self.assertIs(workflow.world_result, before)
        self.assertEqual(plan.world_result.walers[0].contact_face_state, "formal")
        mutation = workflow.commit_waler_engineering_line_repair(plan)
        self.assertTrue(mutation.changed)
        self.assertEqual(workflow.world_result.walers[0].world_start, (0.0, 50.0))
        self.assertEqual(
            workflow.world_result.walers[0].engineering_line_authority,
            "manual_repair",
        )
        self.assertNotIn(
            "WALER_ENVELOPE_AMBIGUOUS",
            {message.code for message in workflow.world_result.messages},
        )

    def test_manual_repair_waler_re_adopts_cad_line_only_after_successful_commit(self):
        workflow = self.provisional_waler_workflow()
        first_start, first_end, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 50.0), (1000.0, 50.0)
        )
        first_plan = workflow.plan_waler_engineering_line_repair(
            "W14", first_start, first_end, "manual_candidate_points"
        )
        workflow.commit_waler_engineering_line_repair(first_plan)
        old_formal = workflow.world_result.walers[0]

        second_start, second_end, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 75.0), (1000.0, 75.0)
        )
        self.assertEqual(workflow.world_result.walers[0].world_start, old_formal.world_start)
        self.assertEqual(workflow.world_result.walers[0].world_end, old_formal.world_end)
        self.assertEqual(
            workflow.world_result.walers[0].engineering_line_authority,
            "manual_repair",
        )

        second_plan = workflow.plan_waler_engineering_line_repair(
            "W14", second_start, second_end, "cad_manual"
        )
        before_commit = workflow.world_result
        self.assertIs(workflow.world_result, before_commit)
        self.assertEqual(workflow.world_result.walers[0].world_start, old_formal.world_start)

        workflow.commit_waler_engineering_line_repair(second_plan)

        repaired = workflow.world_result.walers[0]
        self.assertEqual(repaired.world_start, (0.0, 75.0))
        self.assertEqual(repaired.world_end, (1000.0, 75.0))
        self.assertEqual(repaired.selection_source, "cad_manual")
        self.assertEqual(repaired.engineering_line_authority, "manual_repair")

    def test_manual_repair_waler_failed_re_adoption_keeps_old_formal_line(self):
        workflow = self.provisional_waler_workflow()
        first_start, first_end, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 50.0), (1000.0, 50.0)
        )
        workflow.commit_waler_engineering_line_repair(
            workflow.plan_waler_engineering_line_repair(
                "W14", first_start, first_end, "manual_candidate_points"
            )
        )
        old_formal = workflow.world_result.walers[0]
        second_start, second_end, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 75.0), (1000.0, 75.0)
        )
        plan = workflow.plan_waler_engineering_line_repair(
            "W14", second_start, second_end, "cad_manual"
        )
        workflow.set_coordinate_origin((10.0, 20.0))
        before_failure = workflow.world_result

        with self.assertRaisesRegex(DXFImportError, "已變更"):
            workflow.commit_waler_engineering_line_repair(plan)

        self.assertIs(workflow.world_result, before_failure)
        current = workflow.world_result.walers[0]
        self.assertEqual(current.world_start, old_formal.world_start)
        self.assertEqual(current.world_end, old_formal.world_end)
        self.assertEqual(current.engineering_line_authority, "manual_repair")

    def test_waler_repair_commit_rejects_stale_revision_without_mutation(self):
        workflow = self.provisional_waler_workflow()
        start_id, end_id, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 50.0), (1000.0, 50.0)
        )
        plan = workflow.plan_waler_engineering_line_repair(
            "W14", start_id, end_id, "cad_manual"
        )
        workflow.set_coordinate_origin((10.0, 20.0))
        before = workflow.world_result

        with self.assertRaisesRegex(DXFImportError, "已變更"):
            workflow.commit_waler_engineering_line_repair(plan)

        self.assertIs(workflow.world_result, before)
        self.assertEqual(workflow.world_result.walers[0].contact_face_state, "provisional")

    def test_waler_repair_resolver_failure_keeps_all_live_workflow_state(self):
        workflow = self.provisional_waler_workflow()
        start_id, end_id, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 50.0), (1000.0, 50.0)
        )
        before_world = workflow.world_result
        before_result = workflow.result
        before_revision = workflow.revision
        before_confirmations = dict(workflow.review_confirmations)
        before_store = copy.deepcopy(workflow.candidate_point_store.__dict__)

        with patch(
            "dxf_import.waler_engineering_line_repair.build_manual_member_terminal_evidence",
            side_effect=RuntimeError("resolver failed"),
        ):
            with self.assertRaisesRegex(RuntimeError, "resolver failed"):
                workflow.plan_waler_engineering_line_repair(
                    "W14", start_id, end_id, "cad_manual"
                )

        self.assertIs(workflow.world_result, before_world)
        self.assertIs(workflow.result, before_result)
        self.assertEqual(workflow.revision, before_revision)
        self.assertEqual(workflow.review_confirmations, before_confirmations)
        self.assertEqual(workflow.candidate_point_store.__dict__, before_store)

    def test_waler_repair_commit_guards_fingerprint_and_exact_identity(self):
        workflow = self.provisional_waler_workflow()
        start_id, end_id, _mutation = workflow.add_cad_candidate_line(
            "W14", (0.0, 50.0), (1000.0, 50.0)
        )
        plan = workflow.plan_waler_engineering_line_repair(
            "W14", start_id, end_id, "cad_manual"
        )
        original_fingerprint = workflow.importer.source_fingerprint
        workflow.importer.source_fingerprint = "DIFFERENT"

        with self.assertRaisesRegex(DXFImportError, "來源已變更"):
            workflow.commit_waler_engineering_line_repair(plan)
        self.assertEqual(workflow.world_result.walers[0].contact_face_state, "provisional")

        workflow.importer.source_fingerprint = original_fingerprint
        workflow.world_result = replace(
            workflow.world_result,
            walers=(
                replace(workflow.world_result.walers[0], source_handles=("OTHER",)),
            ),
        )
        with self.assertRaises(DXFImportError):
            workflow.commit_waler_engineering_line_repair(plan)
        self.assertEqual(workflow.world_result.walers[0].source_handles, ("OTHER",))
        self.assertEqual(workflow.world_result.walers[0].contact_face_state, "provisional")

    def test_plain_language_projection_keeps_blocking_and_counts_unchanged(self):
        messages = (
            ValidationMessage(
                "warning",
                "WALER_SOURCE_OVERLAP",
                "圍令來源 A 與 B 有重大重疊。",
                "waler",
                ("A", "B"),
            ),
            ValidationMessage(
                "error",
                "WALER_CONTACT_FINALIZE_FAILED",
                "staged finalization failed: RuntimeError('internal')",
                "waler",
                ("A",),
            ),
            ValidationMessage(
                "critical",
                "BRACE_TERMINAL_VERDICT_MISSING",
                "terminal verdict missing",
                "brace",
                ("C",),
            ),
        )
        result = empty_result(self.source, messages=messages)
        original_truth = tuple(
            (
                message.severity,
                message.code,
                message.role,
                message.source_handles,
                message.member_ids,
            )
            for message in result.messages
        )

        records = build_problem_records(result)

        self.assertEqual(
            original_truth,
            tuple(
                (
                    message.severity,
                    message.code,
                    message.role,
                    message.source_handles,
                    message.member_ids,
                )
                for message in result.messages
            ),
        )
        self.assertEqual(
            [record.code for record in records],
            [
                "BRACE_TERMINAL_VERDICT_MISSING",
                "WALER_CONTACT_FINALIZE_FAILED",
                "WALER_SOURCE_OVERLAP",
            ],
        )
        self.assertFalse(result.can_import)
        self.assertEqual(
            sum(message.severity in {"error", "critical"} for message in result.messages),
            2,
        )
        self.assertEqual(
            sum(message.severity == "warning" for message in result.messages),
            1,
        )

        warning_only = empty_result(self.source, messages=(messages[0],))
        build_problem_records(warning_only)
        self.assertTrue(warning_only.can_import)

    def test_brace_axis_extension_rebuilds_across_exclusion_restore_and_resume(self):
        source = self.root / "brace-extension.dxf"
        document = ezdxf.new("R2018")
        document.layers.add("WALER")
        document.layers.add("STRUT")
        document.layers.add("BRACE")
        model = document.modelspace()
        add_waler_face(model, (0.0, -500.0), (0.0, 500.0), offset=(-350, 0), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (2000.0, -500.0), (2000.0, 500.0), offset=(350, 0), dxfattribs={'layer': 'WALER'})
        model.add_line((500.0, 0.0), (1500.0, 0.0), dxfattribs={"layer": "BRACE"})
        document.saveas(source)
        roles = {"WALER": "waler", "STRUT": "strut", "BRACE": "brace"}

        importer = DXFImporter(source).read()
        workflow = DXFReviewWorkflow(importer, source)
        workflow.recognize(roles)
        self.assertIsNotNone(workflow.world_result)
        brace = workflow.world_result.braces[0]
        self.assertEqual((brace.start, brace.end), ((0.0, 0.0), (2000.0, 0.0)))
        self.assertEqual((brace.from_waler, brace.to_waler), ("W1", "W2"))
        self.assertEqual(
            sum(
                message.code == "BRACE_AXIS_EXTENDED_TO_WALER"
                for message in workflow.world_result.messages
            ),
            2,
        )

        brace_item = next(
            item
            for item in workflow.review_items
            if item.role == "brace" and item.member_id == brace.id
        )
        self.assertTrue(workflow.confirm(brace_item))
        self.assertTrue(workflow.is_review_item_confirmed(brace_item))

        first_waler_item = next(
            item
            for item in workflow.review_items
            if item.role == "waler" and item.member_id == "W1"
        )
        exclusion_plan, restoring, _identity = workflow.plan_source_exclusion_for_item(
            first_waler_item
        )
        self.assertFalse(restoring)
        workflow.commit_source_exclusion_plan(exclusion_plan)
        excluded_brace = workflow.world_result.braces[0]
        self.assertEqual((excluded_brace.from_waler, excluded_brace.to_waler), ("", ""))
        self.assertFalse(excluded_brace.has_formal_connection)
        self.assertEqual(excluded_brace.recommended_start_point_id, "")
        self.assertEqual(excluded_brace.recommended_end_point_id, "")
        self.assertFalse(workflow.is_review_item_confirmed(brace_item))

        excluded_waler_item = next(
            item
            for item in workflow.review_items
            if item.role == "waler" and item.status == "excluded"
        )
        restore_plan, restoring, _identity = workflow.plan_source_exclusion_for_item(
            excluded_waler_item
        )
        self.assertTrue(restoring)
        workflow.commit_source_exclusion_plan(restore_plan)
        restored_brace = workflow.world_result.braces[0]
        self.assertEqual(
            (restored_brace.from_waler, restored_brace.to_waler),
            ("W1", "W2"),
        )

        state = workflow.serialize_review_state(layer_roles=roles)
        resumed_importer = DXFImporter(source).read()
        resumed = DXFReviewWorkflow(
            resumed_importer,
            source,
            initial_state=state,
            resume_review=True,
        )
        resumed.recognize(roles)
        resumed_brace = resumed.world_result.braces[0]
        self.assertEqual(
            (resumed_brace.start, resumed_brace.end),
            ((0.0, 0.0), (2000.0, 0.0)),
        )
        self.assertEqual(
            (resumed_brace.from_waler, resumed_brace.to_waler),
            ("W1", "W2"),
        )
        self.assertNotIn("brace_waler_connections", state)

    @unittest.skipUnless(
        Y29_DXF_PATH.is_file(),
        "Y29 DXF test asset unavailable",
    )
    def test_y29_b15_exclusion_restore_invalidates_formal_pair_and_confirmation(self):
        source = Y29_DXF_PATH
        importer = DXFImporter(source).read()
        roles = {
            layer: DXFImportDialog.USE_TO_ROLE[label]
            for layer, label in Y29_LAYER_MAPPING.items()
            if layer in importer.layer_names
        }
        workflow = DXFReviewWorkflow(importer, source)
        workflow.recognize(roles)
        initial = next(
            brace
            for brace in workflow.world_result.braces
            if "71E" in brace.source_handles
        )
        self.assertFalse(initial.has_formal_connection)

        duplicate_waler_item = next(
            item
            for item in workflow.review_items
            if item.role == "waler" and "69F" in item.source_handles
        )
        exclusion_plan, restoring, _identity = workflow.plan_source_exclusion_for_item(
            duplicate_waler_item
        )
        self.assertFalse(restoring)
        workflow.commit_source_exclusion_plan(exclusion_plan)

        resolved = next(
            brace
            for brace in workflow.world_result.braces
            if "71E" in brace.source_handles
        )
        self.assertTrue(resolved.has_formal_connection)
        resolved_item = next(
            item
            for item in workflow.review_items
            if item.role == "brace" and item.member_id == resolved.id
        )
        self.assertTrue(workflow.confirm(resolved_item))
        self.assertTrue(workflow.is_review_item_confirmed(resolved_item))

        excluded_item = next(
            item
            for item in workflow.review_items
            if item.status == "excluded" and "69F" in item.source_handles
        )
        restore_plan, restoring, _identity = workflow.plan_source_exclusion_for_item(
            excluded_item
        )
        self.assertTrue(restoring)
        workflow.commit_source_exclusion_plan(restore_plan)

        restored = next(
            brace
            for brace in workflow.world_result.braces
            if "71E" in brace.source_handles
        )
        self.assertFalse(restored.has_formal_connection)
        self.assertEqual((restored.from_waler, restored.to_waler), ("", ""))
        self.assertEqual(restored.recommended_start_point_id, "")
        self.assertEqual(restored.recommended_end_point_id, "")
        self.assertFalse(workflow.is_review_item_confirmed(resolved_item))

    def test_explicit_workflow_is_one_way(self):
        app = self.app()

        app._transition_dxf_workflow(DxfWorkflowStatus.REVIEW)
        app._transition_dxf_workflow(DxfWorkflowStatus.COMPLETED)

        with self.assertRaises(RuntimeError):
            app._transition_dxf_workflow(DxfWorkflowStatus.REVIEW)

    def test_pause_with_blocking_error_keeps_project_data_unchanged(self):
        app = self.app()
        before = app.project_data.to_case_data()
        blocked = empty_result(
            self.source,
            messages=(ValidationMessage("error", "UNRESOLVED", "待修"),),
        )

        action = app._handle_dxf_review_outcome(
            self.outcome(result=blocked),
            self.source,
        )

        self.assertEqual(action, "pause")
        self.assertEqual(app._current_dxf_workflow_status(), DxfWorkflowStatus.REVIEW)
        self.assertEqual(app.project_data.to_case_data(), before)
        self.assertTrue(app.project_dirty)

    def test_dialog_x_uses_pause_not_cancel(self):
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        calls = []
        dialog.allow_pause = True
        dialog._pause = lambda: calls.append("pause")
        dialog._cancel = lambda: calls.append("cancel")

        dialog._close_dialog()

        self.assertEqual(calls, ["pause"])

    def test_pause_captures_layer_coordinate_and_mode(self):
        result = replace(empty_result(self.source), layer_names=("0", "GRID"),
                         layer_classification={"0": "ignore", "GRID": "auxiliary"})
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.file_path = self.source
        dialog.importer = SimpleNamespace(
            source_fingerprint=result.source_fingerprint,
            layer_names=("0", "GRID"),
            tolerances=GeometryTolerances(),
        )
        dialog.review_workflow = DXFReviewWorkflow(
            dialog.importer,
            self.source,
            initial_world_result=result,
        )
        dialog.layer_use_vars = {
            "0": FakeVariable("忽略"),
            "GRID": FakeVariable("輔助線"),
        }
        dialog.coordinate_mode_var = FakeVariable("local")
        dialog.mode_var = FakeVariable("append")
        dialog.initial_state = {}
        dialog._initial_state_matches_source = False
        dialog.review_workflow.set_coordinate_origin((12.5, -8.0))
        dialog._sync_review_workflow_state()

        state = dialog._build_review_state()

        self.assertEqual(
            state["layer_classification"],
            {"0": "ignore", "GRID": "auxiliary"},
        )
        self.assertEqual(state["coordinate_system"]["mode"], "local")
        self.assertEqual(state["coordinate_system"]["origin_x"], 12.5)
        self.assertEqual(state["coordinate_system"]["origin_y"], -8.0)
        self.assertEqual(state["import_mode"], "append")
        self.assertEqual(state["review_state_version"], 2)
        self.assertEqual(state["review_confirmations"], {})

    def test_continue_button_depends_only_on_workflow(self):
        app = self.app()
        app.dxf_start_import_button = FakeButton(True)
        app.dxf_continue_import_button = FakeButton(False)

        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app._refresh_dxf_workflow_ui()
        self.assertFalse(app.dxf_start_import_button.managed)
        self.assertTrue(app.dxf_continue_import_button.managed)

        app.dxf_workflow_status = DxfWorkflowStatus.COMPLETED
        app._refresh_dxf_workflow_ui()
        self.assertFalse(app.dxf_start_import_button.managed)
        self.assertFalse(app.dxf_continue_import_button.managed)

    def test_cached_and_disk_resume_create_fresh_collapsed_visibility_state(self):
        for cached in (True, False):
            with self.subTest(cached=cached):
                app = self.app()
                state = review_state(self.source)
                result = empty_result(self.source) if cached else None
                app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
                app.dxf_last_import_debug = state
                app.dxf_review_session = (
                    {"source_fingerprint": state["source_fingerprint"], "world_result": result}
                    if cached else None
                )
                app.dxf_asset_status_report = DxfAssetManager().runtime_report(self.source)
                instances = []
                initial_states = []

                class Dialog(DXFImportDialog):
                    def __init__(self, *_args, **kwargs):
                        self.tk = SimpleNamespace(BooleanVar=FakeVariable, StringVar=FakeVariable)
                        self.ui_state = {
                            "role_visibility": {"brace": False, "auxiliary": False},
                            "show_source": False,
                        }
                        self._initialize_preview_visibility_state()
                        instances.append(self)
                        initial_states.append((
                            self.preview_visibility_expanded,
                            self.preview_visibility_summary_var.get(),
                            self.show_source_var.get(),
                            kwargs["initial_world_result"],
                        ))

                    def show(self):
                        self.preview_visibility_expanded = True
                        return DXFImportDialogOutcome("pause", state, "replace", result, result)

                with patch("main.DXFImportDialog", Dialog):
                    self.assertEqual(app._continue_dxf_import(), "pause")
                    self.assertEqual(app._continue_dxf_import(), "pause")

                self.assertIsNot(instances[0], instances[1])
                self.assertEqual(initial_states, [(False, "已顯示 7/9", False, result)] * 2)

    def test_same_session_resume_passes_current_world_result(self):
        app = self.app()
        result = empty_result(self.source)
        state = review_state(self.source)
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_review_session = {
            "source_fingerprint": state["source_fingerprint"],
            "world_result": result,
        }
        app.dxf_asset_status_report = DxfAssetManager().runtime_report(self.source)
        captured = {}

        class Dialog:
            def __init__(self, *_args, **kwargs):
                captured.update(kwargs)

            def show(self):
                return DXFImportDialogOutcome(
                    "pause",
                    state,
                    "replace",
                    result,
                    result,
                )

        with patch("main.DXFImportDialog", Dialog):
            action = app._continue_dxf_import()

        self.assertEqual(action, "pause")
        self.assertIs(captured["initial_world_result"], result)
        self.assertTrue(captured["resume_review"])

    def test_disk_resume_rebuild_path_does_not_pass_derived_result(self):
        app = self.app()
        state = review_state(self.source)
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_review_session = None
        app.dxf_asset_status_report = DxfAssetManager().runtime_report(self.source)
        captured = {}

        class Dialog:
            def __init__(self, *_args, **kwargs):
                captured.update(kwargs)

            def show(self):
                return DXFImportDialogOutcome(
                    "pause",
                    state,
                    "replace",
                    None,
                    None,
                )

        with patch("main.DXFImportDialog", Dialog):
            app._continue_dxf_import()

        self.assertIsNone(captured["initial_world_result"])
        self.assertTrue(captured["resume_review"])

    def test_changed_layer_roles_force_rerecognition_in_same_session(self):
        app = self.app()
        result = empty_result(self.source)
        state = review_state(
            self.source,
            layer_classification={"0": "auxiliary"},
        )
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_review_session = {
            "source_fingerprint": state["source_fingerprint"],
            "world_result": result,
        }
        app.dxf_asset_status_report = DxfAssetManager().runtime_report(self.source)
        captured = {}

        class Dialog:
            def __init__(self, *_args, **kwargs):
                captured.update(kwargs)

            def show(self):
                return DXFImportDialogOutcome(
                    "pause",
                    state,
                    "replace",
                    None,
                    None,
                )

        with patch("main.DXFImportDialog", Dialog):
            app._continue_dxf_import()

        self.assertIsNone(captured["initial_world_result"])

    def test_saved_coordinate_system_is_restored_as_project_local(self):
        coordinate = DXFImportDialog._coordinate_system_from_review_state(
            review_state(self.source)
        )

        self.assertEqual(coordinate, CoordinateSystem(
            "local",
            125.0,
            -75.0,
            "selected_candidate_point",
        ))

    def test_review_save_load_uses_managed_copy_and_restores_workflow(self):
        app = self.app()
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = review_state(
            self.source,
            excluded_sources=[{
                "role": "beam",
                "source_handles": ["6EF"],
                "source_layers": ["BEAM"],
                "source_entity_types": ["LWPOLYLINE"],
                "reason": "user_excluded",
            }],
            review_confirmations={"strut:HS": "ABC123"},
            column_association_decisions=[{
                "column_source_handles": ["HC25"],
                "candidate_strut_sources": [["HS20"], ["HS35"]],
                "selected_strut_sources": [["HS35"]],
                "source_fingerprint": source_file_fingerprint(self.source),
                "column_display_id": "C25",
            }],
        )
        app.dxf_asset_status_report = DxfAssetManager().runtime_report(self.source)

        saved_path = app.save_project_case("paused")
        saved = json.loads(saved_path.read_text(encoding="utf-8"))
        loaded = self.app()
        loaded.load_project_case("paused", silent=True)
        resume_source, _fingerprint = loaded._review_resume_source()

        self.assertEqual(saved["dxf_workflow_status"], "REVIEW")
        self.assertEqual(
            saved["dxf_import_state"]["excluded_sources"][0]["source_handles"],
            ["6EF"],
        )
        self.assertEqual(
            saved["dxf_import_state"]["review_confirmations"],
            {"strut:HS": "ABC123"},
        )
        self.assertEqual(
            loaded._current_dxf_workflow_status(),
            DxfWorkflowStatus.REVIEW,
        )
        self.assertEqual(
            loaded.dxf_last_import_debug["review_confirmations"],
            {"strut:HS": "ABC123"},
        )
        self.assertEqual(
            loaded.dxf_last_import_debug["column_association_decisions"],
            saved["dxf_import_state"]["column_association_decisions"],
        )
        self.assertEqual(resume_source, saved_path.parent / "source" / "source.dxf")

    def test_compatible_recovery_save_load_keeps_schema_and_defers_managed_copy(self):
        candidate = create_dxf(self.root / "recovered-source.dxf", offset=5000)
        app = self.app()
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        original = review_state(self.source)
        recovered = review_state(
            candidate,
            review_state_version=2,
            validation_messages=[{
                "severity": "warning",
                "code": "RECOVERY_REVIEW_REQUIRED",
            }],
        )
        app.dxf_last_import_debug = original
        app.dxf_review_session = {
            "source_fingerprint": original["source_fingerprint"],
            "world_result": empty_result(self.source),
        }
        recovery_summary = object()
        result = SimpleNamespace(
            accepted=True,
            status=PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE,
            relinked_state=recovered,
            dxf_status_report=DxfAssetManager().accepted_relink_report(
                candidate,
                summary="recovered",
            ),
            workflow_status=DxfWorkflowStatus.REVIEW,
            dirty_reason="recovered",
            recovery_summary=recovery_summary,
            candidate_world_result=empty_result(candidate),
        )
        managed_path = (
            app.project_cases_dir / "recovered" / "source" / "source.dxf"
        )

        app._adopt_paused_review_relink(result)

        self.assertFalse(managed_path.exists())
        self.assertIs(app.last_dxf_recovery_summary, recovery_summary)

        saved_path = app.save_project_case("recovered")
        saved = json.loads(saved_path.read_text(encoding="utf-8"))
        loaded = self.app()
        loaded.load_project_case("recovered", silent=True)

        self.assertTrue(managed_path.is_file())
        self.assertEqual(
            source_file_fingerprint(managed_path),
            source_file_fingerprint(candidate),
        )
        self.assertEqual(saved["schema_version"], 6)
        self.assertEqual(
            saved["dxf_import_state"]["review_state_version"],
            2,
        )
        self.assertNotIn("recovery_summary", saved["dxf_import_state"])
        self.assertNotIn("recovery_plan", saved["dxf_import_state"])
        self.assertEqual(
            loaded._current_dxf_workflow_status(),
            DxfWorkflowStatus.REVIEW,
        )
        self.assertEqual(
            loaded.dxf_last_import_debug["source_fingerprint"],
            recovered["source_fingerprint"],
        )
        self.assertIsNone(loaded.last_dxf_recovery_summary)

    def test_same_sha_different_path_can_resume(self):
        copied = self.root / "renamed.dxf"
        shutil.copy2(self.source, copied)
        app = self.app()
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = review_state(self.source)
        app.dxf_asset_status_report = DxfAssetManager().runtime_report(copied)

        source, _fingerprint = app._review_resume_source()

        self.assertEqual(source, copied)

    def test_relink_routes_review_and_non_review_to_separate_workflows(self):
        review_app = self.app()
        review_app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        review_app._relink_paused_dxf_review = Mock(return_value="review")

        self.assertEqual(review_app._relink_dxf(), "review")
        review_app._relink_paused_dxf_review.assert_called_once_with()

        completed_app = self.app()
        completed_app.dxf_workflow_status = DxfWorkflowStatus.COMPLETED
        completed_app._relink_paused_dxf_review = Mock()
        with patch("main.filedialog.askopenfilename", return_value="") as picker:
            self.assertIsNone(completed_app._relink_dxf())

        picker.assert_called_once()
        completed_app._relink_paused_dxf_review.assert_not_called()

    def test_paused_review_exact_relink_preserves_state_and_resumes(self):
        candidate = self.root / "renamed.dxf"
        shutil.copy2(self.source, candidate)
        app = self.app()
        result = empty_result(self.source)
        state = review_state(
            self.source,
            excluded_sources=[{"role": "beam", "source_handles": ["6EF"]}],
            review_confirmations={"strut:HS": "ABC123"},
        )
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = copy.deepcopy(state)
        app.dxf_review_session = {
            "source_fingerprint": state["source_fingerprint"],
            "world_result": result,
        }
        app.dxf_asset_status_report = DxfAssetManager().runtime_report(self.source)
        app.solver_memory["kept"] = object()
        app.support_candidate_cache["kept"] = object()
        before_project = app.project_data.to_case_data()
        before_project_results = app._project_results
        before_solver = dict(app.solver_memory)
        before_support_cache = dict(app.support_candidate_cache)
        captured = {}

        class Dialog:
            def __init__(self, *_args, **kwargs):
                captured.update(kwargs)

            def show(self):
                return DXFImportDialogOutcome(
                    "pause",
                    copy.deepcopy(app.dxf_last_import_debug),
                    "replace",
                    result,
                    result,
                )

        with patch("main.filedialog.askopenfilename", return_value=str(candidate)):
            with patch("main.messagebox.askretrycancel") as retry:
                with patch("main.messagebox.askyesno") as confirmation:
                    with patch("main.DXFImportDialog", Dialog):
                        action = app._relink_dxf()

        self.assertEqual(action, "pause")
        retry.assert_not_called()
        confirmation.assert_not_called()
        self.assertEqual(
            app.dxf_last_import_debug["source_path"],
            str(candidate.resolve()),
        )
        self.assertEqual(
            app.dxf_last_import_debug["excluded_sources"],
            state["excluded_sources"],
        )
        self.assertEqual(
            app.dxf_last_import_debug["review_confirmations"],
            state["review_confirmations"],
        )
        self.assertIs(captured["initial_world_result"], result)
        self.assertTrue(captured["resume_review"])
        self.assertEqual(
            app._current_dxf_workflow_status(),
            DxfWorkflowStatus.REVIEW,
        )
        self.assertEqual(app.project_data.to_case_data(), before_project)
        self.assertIs(app._project_results, before_project_results)
        self.assertEqual(app.solver_memory, before_solver)
        self.assertEqual(app.support_candidate_cache, before_support_cache)
        self.assertTrue(app.project_dirty)

    def test_paused_review_relink_file_picker_cancel_is_no_op(self):
        app = self.app()
        state = review_state(self.source)
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.project_dirty = False
        app._ensure_project_service = Mock()

        with patch("main.filedialog.askopenfilename", return_value=""):
            result = app._relink_dxf()

        self.assertIsNone(result)
        app._ensure_project_service.assert_not_called()
        self.assertIs(app.dxf_last_import_debug, state)
        self.assertFalse(app.project_dirty)

    def test_paused_review_compatible_recovery_reject_is_no_op(self):
        candidate = create_dxf(self.root / "changed.dxf", offset=5000)
        app = self.app()
        state = review_state(self.source)
        session = {
            "source_fingerprint": state["source_fingerprint"],
            "world_result": empty_result(self.source),
        }
        report = DxfAssetManager().runtime_report(self.source)
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_review_session = session
        app.dxf_asset_status_report = report
        app.last_dxf_recovery_summary = None
        app.project_dirty = False
        summary = object()
        service = Mock()
        service.evaluate_paused_review_relink.return_value = SimpleNamespace(
            status=PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE,
            plan=object(),
            summary="compatible",
            detail_lines=(),
            recovery_summary=summary,
        )
        app._ensure_project_service = Mock(return_value=service)

        with patch("main.filedialog.askopenfilename", return_value=str(candidate)):
            with patch("main.confirm_review_recovery", return_value=False) as confirm:
                result = app._relink_paused_dxf_review()

        self.assertIsNone(result)
        confirm.assert_called_once_with(None, summary)
        service.commit_paused_review_relink.assert_not_called()
        self.assertIs(app.dxf_last_import_debug, state)
        self.assertIs(app.dxf_review_session, session)
        self.assertIs(app.dxf_asset_status_report, report)
        self.assertFalse(app.project_dirty)

    def test_paused_review_compatible_recovery_accepts_and_resumes(self):
        candidate = create_dxf(self.root / "changed.dxf", offset=5000)
        app = self.app()
        state = review_state(self.source)
        recovered = copy.deepcopy(state)
        recovered["source_path"] = str(candidate.resolve())
        recovered["source_fingerprint"] = source_file_fingerprint(candidate)
        candidate_world = empty_result(candidate)
        report = DxfAssetManager().runtime_report(candidate)
        recovery_summary = object()
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_review_session = {
            "source_fingerprint": state["source_fingerprint"],
            "world_result": empty_result(self.source),
        }
        app.last_dxf_recovery_summary = None
        app.project_dirty = False
        before_project = app.project_data.to_case_data()
        service = Mock()
        plan = object()
        service.evaluate_paused_review_relink.return_value = SimpleNamespace(
            status=PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE,
            plan=plan,
            summary="compatible",
            detail_lines=(),
            recovery_summary=recovery_summary,
        )
        service.commit_paused_review_relink.return_value = SimpleNamespace(
            accepted=True,
            status=PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE,
            relinked_state=recovered,
            dxf_status_report=report,
            workflow_status=DxfWorkflowStatus.REVIEW,
            dirty_reason="recovered",
            recovery_summary=recovery_summary,
            candidate_world_result=candidate_world,
        )
        app._ensure_project_service = Mock(return_value=service)
        captured = {}

        class Dialog:
            def __init__(self, *_args, **kwargs):
                captured.update(kwargs)

            def show(self):
                return DXFImportDialogOutcome(
                    "pause",
                    copy.deepcopy(recovered),
                    "replace",
                    candidate_world,
                    candidate_world,
                )

        with patch("main.filedialog.askopenfilename", return_value=str(candidate)):
            with patch("main.confirm_review_recovery", return_value=True):
                with patch("main.DXFImportDialog", Dialog):
                    result = app._relink_paused_dxf_review()

        self.assertEqual(result, "pause")
        service.commit_paused_review_relink.assert_called_once_with(
            plan,
            current_saved_state=state,
            current_workflow_status=DxfWorkflowStatus.REVIEW,
        )
        self.assertEqual(app.dxf_last_import_debug, recovered)
        self.assertIs(
            app.dxf_review_session["world_result"],
            candidate_world,
        )
        self.assertEqual(
            app.dxf_review_session["source_fingerprint"],
            recovered["source_fingerprint"],
        )
        self.assertIs(app.last_dxf_recovery_summary, recovery_summary)
        self.assertTrue(app.project_dirty)
        self.assertEqual(app.project_data.to_case_data(), before_project)
        self.assertIs(captured["initial_world_result"], candidate_world)
        self.assertTrue(captured["resume_review"])

    def test_paused_review_content_mismatch_retries_from_original_state(self):
        first = create_dxf(self.root / "changed-1.dxf", offset=5000)
        second = create_dxf(self.root / "changed-2.dxf", offset=9000)
        app = self.app()
        state = review_state(self.source)
        session = {"source_fingerprint": state["source_fingerprint"], "world_result": None}
        report = DxfAssetManager().runtime_report(self.source)
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_review_session = session
        app.dxf_asset_status_report = report
        app.project_dirty = False
        before_project = app.project_data.to_case_data()

        with patch(
            "main.filedialog.askopenfilename",
            side_effect=(str(first), str(second), ""),
        ):
            with patch(
                "main.messagebox.askretrycancel",
                side_effect=(True, True),
            ) as retry:
                result = app._relink_dxf()

        self.assertIsNone(result)
        self.assertEqual(retry.call_count, 2)
        self.assertIs(app.dxf_last_import_debug, state)
        self.assertIs(app.dxf_review_session, session)
        self.assertIs(app.dxf_asset_status_report, report)
        self.assertFalse(app.project_dirty)
        self.assertEqual(app.project_data.to_case_data(), before_project)

    def test_paused_review_validation_failure_preserves_original_state(self):
        invalid = self.root / "invalid.dxf"
        invalid.write_text("not a dxf", encoding="utf-8")
        app = self.app()
        state = review_state(self.source)
        session = {
            "source_fingerprint": state["source_fingerprint"],
            "world_result": empty_result(self.source),
        }
        report = DxfAssetManager().runtime_report(self.source)
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_review_session = session
        app.dxf_asset_status_report = report
        app.project_dirty = False

        with patch("main.filedialog.askopenfilename", return_value=str(invalid)):
            with patch("main.messagebox.askretrycancel", return_value=False):
                result = app._relink_dxf()

        self.assertIsNone(result)
        self.assertIs(app.dxf_last_import_debug, state)
        self.assertIs(app.dxf_review_session, session)
        self.assertIs(app.dxf_asset_status_report, report)
        self.assertFalse(app.project_dirty)
        self.assertEqual(
            app._current_dxf_workflow_status(),
            DxfWorkflowStatus.REVIEW,
        )

    def test_missing_resume_source_offers_paused_review_relink(self):
        app = self.app()
        state = review_state(
            self.source,
            source_path=str(self.root / "missing.dxf"),
        )
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_asset_status_report = None
        app._relink_paused_dxf_review = Mock(return_value="pause")

        with patch("main.messagebox.askretrycancel", return_value=True) as retry:
            result = app._continue_dxf_import()

        self.assertEqual(result, "pause")
        retry.assert_called_once()
        app._relink_paused_dxf_review.assert_called_once_with()

    def test_paused_review_relink_adoption_failure_rolls_back(self):
        candidate = self.root / "candidate.dxf"
        shutil.copy2(self.source, candidate)
        app = self.app()
        state = review_state(self.source)
        report = DxfAssetManager().runtime_report(self.source)
        compatibility = object()
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_asset_status_report = report
        app.last_dxf_compatibility_report = compatibility
        app.project_dirty = False
        app.project_dirty_reason = ""
        service = app._ensure_project_service()
        evaluation = service.evaluate_paused_review_relink(
            PausedReviewRelinkRequest(
                candidate_path=candidate,
                saved_state=state,
                workflow_status=DxfWorkflowStatus.REVIEW,
            )
        )
        committed = service.commit_paused_review_relink(
            evaluation.plan,
            current_saved_state=state,
            current_workflow_status=DxfWorkflowStatus.REVIEW,
        )
        refresh_calls = 0

        def fail_once():
            nonlocal refresh_calls
            refresh_calls += 1
            if refresh_calls == 1:
                raise RuntimeError("refresh failed")

        app._refresh_project_status_display = fail_once

        with self.assertRaises(RuntimeError):
            app._adopt_paused_review_relink(committed)

        self.assertIs(app.dxf_last_import_debug, state)
        self.assertIs(app.dxf_asset_status_report, report)
        self.assertIs(app.last_dxf_compatibility_report, compatibility)
        self.assertFalse(app.project_dirty)
        self.assertEqual(app.project_dirty_reason, "")

    def test_compatible_recovery_adoption_failure_rolls_back_entire_truth_set(self):
        candidate = create_dxf(self.root / "candidate-changed.dxf", offset=5000)
        app = self.app()
        state = review_state(self.source)
        old_world = empty_result(self.source)
        old_session = {
            "source_fingerprint": state["source_fingerprint"],
            "world_result": old_world,
        }
        old_report = DxfAssetManager().runtime_report(self.source)
        old_compatibility = object()
        old_recovery = object()
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_review_session = old_session
        app.dxf_asset_status_report = old_report
        app.last_dxf_compatibility_report = old_compatibility
        app.last_dxf_recovery_summary = old_recovery
        app.project_dirty = False
        app.project_dirty_reason = ""
        recovered = copy.deepcopy(state)
        recovered["source_path"] = str(candidate.resolve())
        recovered["source_fingerprint"] = source_file_fingerprint(candidate)
        result = SimpleNamespace(
            accepted=True,
            status=PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE,
            relinked_state=recovered,
            dxf_status_report=DxfAssetManager().runtime_report(candidate),
            workflow_status=DxfWorkflowStatus.REVIEW,
            dirty_reason="recovered",
            recovery_summary=object(),
            candidate_world_result=empty_result(candidate),
        )
        refresh_calls = 0

        def fail_once():
            nonlocal refresh_calls
            refresh_calls += 1
            if refresh_calls == 1:
                raise RuntimeError("refresh failed")

        app._refresh_project_status_display = fail_once

        with self.assertRaises(RuntimeError):
            app._adopt_paused_review_relink(result)

        self.assertIs(app.dxf_last_import_debug, state)
        self.assertIs(app.dxf_review_session, old_session)
        self.assertIs(app.dxf_asset_status_report, old_report)
        self.assertIs(app.last_dxf_compatibility_report, old_compatibility)
        self.assertIs(app.last_dxf_recovery_summary, old_recovery)
        self.assertFalse(app.project_dirty)
        self.assertEqual(app.project_dirty_reason, "")

    def test_same_name_different_bytes_rejects_resume(self):
        state = review_state(self.source)
        create_dxf(self.source, offset=5000)
        app = self.app()
        app.dxf_workflow_status = DxfWorkflowStatus.REVIEW
        app.dxf_last_import_debug = state
        app.dxf_asset_status_report = DxfAssetManager().runtime_report(self.source)

        with self.assertRaises(DXFImportError):
            app._review_resume_source()

    def test_successful_complete_commits_then_transitions(self):
        app = self.app()

        action = app._handle_dxf_review_outcome(
            self.outcome(action="complete"),
            self.source,
        )

        self.assertEqual(action, "complete")
        self.assertEqual(app.walers, [])
        self.assertEqual(
            app._current_dxf_workflow_status(),
            DxfWorkflowStatus.COMPLETED,
        )
        self.assertIsNone(app.dxf_review_session)

    def test_completed_workflow_round_trips_without_resume_capability(self):
        app = self.app()
        app._handle_dxf_review_outcome(
            self.outcome(action="complete"),
            self.source,
        )

        saved_path = app.save_project_case("completed")
        loaded = self.app()
        loaded.load_project_case("completed", silent=True)

        saved = json.loads(saved_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["dxf_workflow_status"], "COMPLETED")
        self.assertEqual(
            loaded._current_dxf_workflow_status(),
            DxfWorkflowStatus.COMPLETED,
        )
        with self.assertRaises(RuntimeError):
            loaded._run_dxf_review_dialog(
                self.source,
                initial_state=loaded.dxf_last_import_debug,
                resume_review=True,
            )

    def test_validation_failure_stays_review_and_preserves_project(self):
        app = self.app()
        before = app.project_data.to_case_data()
        blocked = empty_result(
            self.source,
            messages=(ValidationMessage("error", "BLOCKED", "尚未完成"),),
        )

        with self.assertRaises(DXFImportError):
            app._handle_dxf_review_outcome(
                self.outcome(action="complete", result=blocked),
                self.source,
            )

        self.assertEqual(app.project_data.to_case_data(), before)
        self.assertEqual(app._current_dxf_workflow_status(), DxfWorkflowStatus.REVIEW)

    def test_project_commit_failure_rolls_back_and_stays_review(self):
        app = self.app()
        before = app.project_data
        app._refresh_results_tree = lambda **_kwargs: (_ for _ in ()).throw(
            ValueError("commit failed")
        )

        with self.assertRaises(ValueError):
            app._handle_dxf_review_outcome(
                self.outcome(action="complete"),
                self.source,
            )

        self.assertIs(app.project_data, before)
        self.assertEqual(app._current_dxf_workflow_status(), DxfWorkflowStatus.REVIEW)

    def test_completed_internal_resume_guard(self):
        app = self.app()
        app.dxf_workflow_status = DxfWorkflowStatus.COMPLETED

        with self.assertRaises(RuntimeError):
            app._run_dxf_review_dialog(
                self.source,
                initial_state=review_state(self.source),
                resume_review=True,
            )

    def test_main_updates_do_not_reverse_completed_workflow(self):
        app = self.app()
        app.dxf_workflow_status = DxfWorkflowStatus.COMPLETED

        app._handle_input_data_changed(table_name="material_specs")

        self.assertEqual(
            app._current_dxf_workflow_status(),
            DxfWorkflowStatus.COMPLETED,
        )

    @unittest.skipUnless(
        Y29_DXF_PATH.is_file(),
        "Y29 DXF test asset unavailable",
    )
    def test_y29_overlap_truth_rebuilds_across_exclusion_restore_and_resume(self):
        source = Y29_DXF_PATH
        importer = DXFImporter(source).read()
        roles = {
            layer: DXFImportDialog.USE_TO_ROLE[label]
            for layer, label in Y29_LAYER_MAPPING.items()
            if layer in importer.layer_names
        }
        workflow = DXFReviewWorkflow(importer, source)
        workflow.recognize(roles)

        self.assertTrue(
            any(
                message.code == "WALER_OVERLAP_COMPETITION"
                and {"69C", "721"}.issubset(set(message.source_handles))
                for message in workflow.world_result.messages
            )
        )
        self.assertEqual(
            {
                waler.contact_face_state
                for waler in workflow.world_result.walers
                if {"69C", "721"} & set(waler.source_handles)
            },
            {"formal"},
        )

        w17_item = next(
            item
            for item in workflow.review_items
            if item.role == "waler" and "69C" in item.source_handles
        )
        exclude_plan, restoring, _identity = workflow.plan_source_exclusion_for_item(
            w17_item
        )
        self.assertFalse(restoring)
        workflow.commit_source_exclusion_plan(exclude_plan)

        remaining = next(
            waler
            for waler in workflow.world_result.walers
            if "721" in waler.source_handles
        )
        self.assertEqual(remaining.contact_face_state, "formal")
        self.assertFalse(
            any(
                message.code
                in {"WALER_SOURCE_OVERLAP", "WALER_OVERLAP_COMPETITION"}
                and {"69C", "721"} & set(message.source_handles)
                for message in workflow.world_result.messages
            )
        )

        excluded_item = next(
            item
            for item in workflow.review_items
            if item.status == "excluded" and "69C" in item.source_handles
        )
        restore_plan, restoring, _identity = workflow.plan_source_exclusion_for_item(
            excluded_item
        )
        self.assertTrue(restoring)
        workflow.commit_source_exclusion_plan(restore_plan)

        self.assertTrue(
            any(
                message.code == "WALER_OVERLAP_COMPETITION"
                and {"69C", "721"}.issubset(set(message.source_handles))
                for message in workflow.world_result.messages
            )
        )
        self.assertEqual(
            {
                waler.contact_face_state
                for waler in workflow.world_result.walers
                if {"69C", "721"} & set(waler.source_handles)
            },
            {"formal"},
        )

        paused_state = workflow.serialize_review_state(layer_roles=roles)
        resumed = DXFReviewWorkflow(
            importer,
            source,
            initial_state=paused_state,
            resume_review=True,
        )
        resumed.recognize(roles)

        self.assertTrue(
            any(
                message.code == "WALER_OVERLAP_COMPETITION"
                and {"69C", "721"}.issubset(set(message.source_handles))
                for message in resumed.world_result.messages
            )
        )
        self.assertEqual(
            {
                waler.contact_face_state
                for waler in resumed.world_result.walers
                if {"69C", "721"} & set(waler.source_handles)
            },
            {"formal"},
        )


class DxfWorkflowPersistenceTests(unittest.TestCase):
    def payload(self, state=None, workflow=None):
        payload = {
            "schema_version": 3,
            "project_information": {"project_name": "workflow"},
            "input_data": {"walers": [], "struts": [], "braces": []},
            "dxf_import_state": copy.deepcopy(state),
            "dxf_asset": None,
            "result": None,
        }
        if workflow is not None:
            payload["dxf_workflow_status"] = workflow
        return payload

    def test_review_requires_review_state(self):
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate(self.payload(workflow="REVIEW"))

    def test_legacy_state_defaults_to_completed(self):
        self.assertEqual(
            dxf_workflow_status_from_payload(self.payload(state={})),
            DxfWorkflowStatus.COMPLETED,
        )

    def test_legacy_project_without_dxf_context_defaults_to_none(self):
        self.assertEqual(
            dxf_workflow_status_from_payload(self.payload()),
            DxfWorkflowStatus.NONE,
        )


class FinalizationDiagnosticWorkflowTests(unittest.TestCase):
    """Exercise the real importer, shared repair transaction and durable replay."""

    def setUp(self):
        from tests.test_dxf_waler_engineering_line_repair import _write_natural_dxf
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name) / "finalization.dxf"
        _write_natural_dxf(self.source)
        self.roles = {"WALER": "waler", "STRUT": "strut"}

    def workflow(self, **kwargs):
        flow = DXFReviewWorkflow(DXFImporter(self.source).read(), self.source, **kwargs)
        flow.recognize(self.roles)
        return flow

    @staticmethod
    def target(flow):
        return next(w for w in flow.world_result.walers if w.world_start[1] == 175.0)

    def plan(self, flow, kind="manual_candidate_points"):
        target = self.target(flow)
        if kind == "cad_manual":
            start, end, _mutation = flow.add_cad_candidate_line(
                target.id, target.world_start, target.world_end,
            )
        else:
            start, end = target.selected_start_point_id, target.selected_end_point_id
        before = self.committed(flow)
        plan = flow.plan_waler_engineering_line_repair(target.id, start, end, kind)
        self.assertEqual(self.committed(flow), before)
        return plan

    @staticmethod
    def committed(flow):
        return (
            flow.world_result, flow.result, flow.problem_records, flow.review_items,
            dict(flow.review_confirmations), copy.deepcopy(flow.candidate_point_store.__dict__),
            flow.revision,
        )

    def assert_current(self, flow):
        from dxf_import.validation import build_review_items
        self.assertEqual(self.target(flow).engineering_line_authority, "manual_repair")
        self.assertFalse(any(m.role == "strut" and m.code == "WALER_CONTACT_FINALIZE_FAILED"
                             for m in flow.world_result.messages))
        self.assertFalse(any(r.code == "WALER_CONTACT_FINALIZE_FAILED" for r in flow.problem_records))
        self.assertEqual(flow.problem_records, build_problem_records(flow.result, flow.importer.tolerances))
        self.assertEqual(flow.review_items, build_review_items(flow.result, flow.problem_records))

    def test_point_cad_and_readoption_commit_the_same_current_diagnostics(self):
        outcomes = []
        for kind in ("manual_candidate_points", "cad_manual"):
            flow = self.workflow()
            plan = self.plan(flow, kind)
            flow.commit_waler_engineering_line_repair(plan)
            self.assert_current(flow)
            self.assertTrue(flow.result.can_import)
            outcomes.append(tuple((s.world_start, s.world_end, s.from_waler, s.to_waler)
                                  for s in flow.world_result.struts))
            second = self.plan(flow, kind)
            flow.commit_waler_engineering_line_repair(second)
            self.assert_current(flow)
        self.assertEqual(outcomes[0], outcomes[1])

    def test_complete_invalid_and_ambiguous_old_provenance_commit_atomically(self):
        from dxf_import.source_exclusion import capture_manual_overrides, replay_manual_overrides
        for ambiguous in (False, True):
            flow = self.workflow()
            world = flow.world_result
            if ambiguous:
                old = next(m for m in world.messages if m.role == "strut"
                           and m.code == "WALER_CONTACT_FINALIZE_FAILED")
                retained = replace(old, source_handles=tuple(h for s in world.struts for h in s.source_handles))
                world = replace(world, messages=tuple(retained if m is old else m for m in world.messages))
            else:
                world = replace(world, walers=tuple(
                    replace(w, contact_face_state="provisional") if w.world_start[1] == 3000.0 else w
                    for w in world.walers
                ))
            flow.world_result = world
            flow._rebuild_derived_state()
            plan = self.plan(flow)
            flow.commit_waler_engineering_line_repair(plan)
            self.assertFalse(flow.result.can_import)
            self.assertEqual(self.target(flow).engineering_line_authority, "manual_repair")
            if ambiguous:
                self.assertTrue(any(m is retained for m in flow.world_result.messages))
                self.assertEqual(sum(m.code == "WALER_CONTACT_FINALIZE_FAILED" and m.role == "strut"
                                     for m in flow.world_result.messages), 1)
            else:
                self.assert_current(flow)
                self.assertIn("WALER_CONTACT_FACE_UNRESOLVED", {m.code for m in flow.world_result.messages})
            replayed, _report = replay_manual_overrides(world, capture_manual_overrides(flow.world_result))
            self.assertFalse(replayed.can_import)
            self.assertEqual(self.target(SimpleNamespace(world_result=replayed)).engineering_line_authority,
                             "manual_repair")
            if ambiguous:
                self.assertIn(retained, replayed.messages)
            else:
                self.assertFalse(any(m.role == "strut" and m.code == "WALER_CONTACT_FINALIZE_FAILED"
                                     for m in replayed.messages))
                self.assertIn("WALER_CONTACT_FACE_UNRESOLVED", {m.code for m in replayed.messages})

    def test_incomplete_third_member_rolls_back_every_committed_field(self):
        import dxf_import.waler_engineering_line_repair as repair
        for failure in (None, "exception", "inconsistent", "partial"):
            flow = self.workflow()
            third = replace(flow.world_result.struts[0], id="S3", source_handles=("THIRD",))
            old = next(m for m in flow.world_result.messages
                       if m.role == "strut" and m.code == "WALER_CONTACT_FINALIZE_FAILED")
            third_failure = replace(old, source_handles=third.source_handles)
            flow.world_result = replace(
                flow.world_result, struts=(*flow.world_result.struts, third),
                messages=(*flow.world_result.messages, third_failure),
            )
            flow._rebuild_derived_state()
            before = self.committed(flow)
            assess = repair._assess_current_member
            completed = []
            def incomplete(*args):
                if args[1].id == "S3":
                    if failure == "exception":
                        raise RuntimeError("incomplete third member")
                    if failure == "inconsistent":
                        return repair._CurrentMemberAssessment(("strut", ("WRONG",)), ())
                    if failure == "partial":
                        return repair._CurrentMemberAssessment(("strut", ("THIRD",)), None)
                    return None
                result = assess(*args)
                completed.append(result.key)
                return result
            with patch.object(repair, "_assess_current_member", side_effect=incomplete):
                with self.assertRaises((DXFImportError, RuntimeError)):
                    self.plan(flow)
            self.assertEqual(len(completed), 2)
            self.assertEqual(self.committed(flow), before)
            # S3 is a fabricated Strut without an elevation record, so its own
            # failure carries the missing-elevation suffix (explain-missing-elevation-blocking A3).
            from dxf_import.elevation_missing_diagnostics import annotate_missing_elevation
            self.assertIn(annotate_missing_elevation(third_failure), flow.world_result.messages)

    def test_stale_commit_and_projection_failure_leave_complete_old_state(self):
        flow = self.workflow()
        plan = self.plan(flow)
        before = self.committed(flow)
        with patch("dxf_import.review_workflow.build_problem_records", side_effect=RuntimeError("projection")):
            with self.assertRaises(RuntimeError):
                flow.commit_waler_engineering_line_repair(plan)
        self.assertEqual(self.committed(flow), before)
        flow.revision += 1
        before = self.committed(flow)
        with self.assertRaises(DXFImportError):
            flow.commit_waler_engineering_line_repair(plan)
        self.assertEqual(self.committed(flow), before)

    def test_replay_resume_and_exact_source_restore_use_current_assessment(self):
        from dxf_import.source_exclusion import capture_manual_overrides, replay_manual_overrides
        flow = self.workflow()
        flow.commit_waler_engineering_line_repair(self.plan(flow))
        self.assert_current(flow)
        fresh = self.workflow().world_result
        replayed, _report = replay_manual_overrides(fresh, capture_manual_overrides(flow.world_result))
        self.assertFalse(any(m.role == "strut" and m.code == "WALER_CONTACT_FINALIZE_FAILED"
                             for m in replayed.messages))
        self.assertTrue(replayed.can_import)
        saved = flow.serialize_review_state(layer_roles=self.roles)
        for cache in (None, flow.world_result):
            resumed = self.workflow(initial_state=saved, resume_review=True, initial_world_result=cache)
            self.assert_current(resumed)
            self.assertTrue(resumed.result.can_import)
        target = self.target(flow)
        item = flow.review_item_for_member(target.id)
        exclusion, restoring, _identity = flow.plan_source_exclusion_for_item(item)
        self.assertFalse(restoring)
        flow.commit_source_exclusion_plan(exclusion)
        self.assertFalse(any(w.source_handles == target.source_handles for w in flow.world_result.walers))
        item = next(i for i in flow.review_items
                    if i.status == "excluded" and i.source_handles == target.source_handles)
        restore, restoring, _identity = flow.plan_source_exclusion_for_item(item)
        self.assertTrue(restoring)
        flow.commit_source_exclusion_plan(restore)
        self.assert_current(flow)
        self.assertTrue(flow.result.can_import)


if __name__ == "__main__":
    unittest.main()
