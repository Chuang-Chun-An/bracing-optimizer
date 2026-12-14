from tests.dxf_waler_fixtures import add_waler_face
import json
import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import ezdxf
from bracing_optimizer.presentation.cad_view_interaction import CADViewport

from dxf_import.candidate_points import (
    CandidatePointBuilder,
    CandidatePointStore,
    add_cad_candidate_points,
    apply_candidate_point_selection,
    associate_components_to_struts,
    select_engineering_line,
    set_cad_engineering_line,
)
from dxf_import.controllers import SelectionController
from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import (
    DEFAULT_LAYER_MAPPING,
    DXFImporter,
    Y1A_LAYER_MAPPING,
    Y29_FIRST_FLOOR_LAYER_MAPPING,
    Y29_LAYER_MAPPING,
    Y05_LAYER_MAPPING,
    default_layer_mapping_for_file,
    import_dxf,
    read_dxf_layers,
)
from dxf_import.waler_engineering_line_repair import (
    formalize_waler_engineering_line,
)
from tests.sample_dxf_assets import (
    SAMPLE_DXF_PATHS,
    Y05_DXF_PATH,
    Y05_THIRD_FLOOR_DXF_PATH,
    Y1A_DXF_PATH,
    Y29_DXF_PATH,
    Y29_FIRST_FLOOR_DXF_PATH,
)
from dxf_import.models import (
    CandidatePoint,
    Column,
    CoordinateSystem,
    DXFImportError,
    GeometryTolerances,
    SelectionState,
    SourceGeometry,
    SourceText,
    Strut,
    Waler,
    apply_coordinate_system,
    coordinate_system_from_candidate,
    normalize_project_coordinate,
    parse_coordinate_origin,
)
from dxf_import.preview import (
    CandidateTreeAdapter,
    PreviewController,
    PreviewRenderer,
    PreviewScene,
    RenderDirty,
    RenderScheduler,
)
from dxf_import.recognition import (
    _Candidate,
    _refine_corner_brace_axis_intersections,
    _refine_corner_brace_axis_intersections_legacy,
    rectangle_centerline,
)
from dxf_import.validation import (
    build_problem_records,
    build_validation_overview,
    validate_candidate_point_pair,
)
from window_layout import fit_window_geometry_to_work_areas


LAYERS = ("WALER", "STRUT", "BRACE", "EMPTY")


class DXFLayerPreselectionTests(unittest.TestCase):
    def test_explicit_saved_and_case_settings_stop_before_inference(self):
        layer = "ES-圍令背填"
        cases = (
            ({layer: "ignore"}, {layer: "輔助線"}, "忽略"),
            ({layer: "waler_secondary"}, {layer: "輔助線"}, "圍令（第二層）"),
            ({}, Y29_FIRST_FLOOR_LAYER_MAPPING, "連續壁"),
            ({}, {layer: "忽略"}, "忽略"),
            # Invalid or empty explicit values must reach existing validation,
            # rather than becoming a trigger to infer a replacement.
            ({layer: ""}, {}, ""),
            ({layer: "illegal"}, {}, "illegal"),
            ({}, {layer: ""}, ""),
        )
        for saved, mapping, expected in cases:
            with self.subTest(saved=saved, mapping=mapping):
                with patch("dxf_import.dialog.infer_layer_usage") as inference:
                    self.assertEqual(
                        DXFImportDialog._initial_layer_use(layer, saved, mapping), expected,
                    )
                    inference.assert_not_called()

    def test_case_entry_presence_does_not_depend_on_mapping_truthiness(self):
        class FalsyMapping(dict):
            def __bool__(self):
                return False

        mapping = FalsyMapping({"圍令": "忽略"})
        with patch("dxf_import.dialog.infer_layer_usage") as inference:
            self.assertEqual(DXFImportDialog._initial_layer_use("圍令", {}, mapping), "忽略")
            inference.assert_not_called()

    def test_case_templates_ignore_unlisted_layers_and_preserve_partial_saved_values(self):
        saved = {"圍令": "waler_secondary", "新增-托樑": "beam"}
        for layer, expected in (
            ("圍令", "圍令（第二層）"), ("新增-托樑", "托梁"),
            ("新增圍令", "忽略"), ("無對應", "忽略"),
        ):
            with self.subTest(layer=layer):
                with patch("dxf_import.dialog.infer_layer_usage") as inference:
                    self.assertEqual(
                        DXFImportDialog._initial_layer_use(layer, saved, Y29_FIRST_FLOOR_LAYER_MAPPING),
                        expected,
                    )
                    inference.assert_not_called()

    def test_all_sample_templates_and_project_code_matches_skip_name_inference(self):
        sources = (Y29_FIRST_FLOOR_DXF_PATH, Y1A_DXF_PATH, Y05_DXF_PATH,
                   Y05_THIRD_FLOOR_DXF_PATH, "Y1A_新版.dxf", "施工圖-Y05-rev2.dxf")
        for source in sources:
            with self.subTest(source=source):
                mapping = default_layer_mapping_for_file(source)
                self.assertGreater(len(mapping), 0)
                with patch("dxf_import.dialog.infer_layer_usage") as inference:
                    for layer, expected in mapping.items():
                        self.assertEqual(DXFImportDialog._initial_layer_use(layer, {}, mapping), expected)
                    self.assertEqual(DXFImportDialog._initial_layer_use("新增-托樑", {}, mapping), "忽略")
                    self.assertEqual(DXFImportDialog._initial_layer_use("新增圍令", {}, mapping), "忽略")
                    inference.assert_not_called()

    def test_unlisted_y29_filename_does_not_borrow_current_first_floor_mapping(self):
        self.assertEqual({}, default_layer_mapping_for_file("Y29車站.dxf"))

    def test_unknown_case_partial_saved_values_still_allow_name_inference(self):
        for mapping in (None, {}):
            with self.subTest(mapping=mapping):
                saved = {"圍令": "waler_secondary"}
                self.assertEqual(DXFImportDialog._initial_layer_use("圍令", saved, mapping), "圍令（第二層）")
                self.assertEqual(DXFImportDialog._initial_layer_use("新增-托樑", saved, mapping), "托梁")

    def test_unknown_files_use_chinese_names_without_borrowing_other_case_tables(self):
        for filename in ("unknown.dxf", "Y290.dxf", "MY05.dxf", "Y05-to-Y29.dxf"):
            mapping = default_layer_mapping_for_file(filename)
            self.assertEqual(mapping, {})
            for layer, expected in (
                ("ES-圍令背填", "圍令（第一層）"), ("S-BEAM", "忽略"),
                ("細線", "忽略"), ("ES-LH350x350", "忽略"),
            ):
                with self.subTest(filename=filename, layer=layer):
                    self.assertEqual(DXFImportDialog._initial_layer_use(layer, {}, mapping), expected)

    def test_case_layer_keys_preserve_exact_identity_without_literal_inference(self):
        mapping = {"ES-圍令背填": "輔助線"}
        self.assertEqual(DXFImportDialog._initial_layer_use("ES-圍令背填", {}, mapping), "輔助線")
        for layer in (" ES-圍令背填", "ES-圍令背填 ", "es-圍令背填", "ＥＳ-圍令背填"):
            with self.subTest(layer=layer):
                self.assertEqual(DXFImportDialog._initial_layer_use(layer, {}, mapping), "忽略")
        # Canonically equivalent Unicode keys remain distinct as before.
        self.assertEqual(
            DXFImportDialog._initial_layer_use("e\u0301圍令", {}, {"é圍令": "輔助線"}),
            "忽略",
        )


class DXFInputRecognitionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.counter = 0

    def tearDown(self):
        self.temp_dir.cleanup()

    @unittest.skipUnless(Y29_DXF_PATH.is_file(), "Y29 DXF test asset unavailable")
    def test_y29_w14_candidate_line_can_be_adopted_as_formal_contact_face(self):
        importer = DXFImporter(Y29_DXF_PATH).read()
        roles = {
            layer: DXFImportDialog.USE_TO_ROLE[label]
            for layer, label in Y29_LAYER_MAPPING.items()
            if layer in importer.layer_names
        }
        result = importer.convert(layer_roles=roles)
        waler = next(item for item in result.walers if "58D" in item.source_handles)
        candidate = next(item for item in waler.line_candidates if item.id == "line_1")
        points = {point.id: point for point in waler.candidate_points}

        self.assertEqual(waler.id, "W14")
        self.assertEqual(waler.selected_start_point_id, "P01")
        self.assertEqual(waler.selected_end_point_id, "P02")
        self.assertEqual(waler.recommended_start_point_id, "P01")
        self.assertEqual(waler.recommended_end_point_id, "P02")
        self.assertEqual(points["P01"].world_point, waler.world_start)
        self.assertEqual(points["P02"].world_point, waler.world_end)
        self.assertEqual(candidate.world_start, points["P01"].world_point)
        self.assertEqual(candidate.world_end, points["P02"].world_point)

        store = CandidatePointStore(
            min(
                importer.tolerances.duplicate_tolerance_mm,
                importer.tolerances.endpoint_tolerance_mm,
                1.0,
            )
        )
        store.register_component(waler.id, waler.candidate_points)
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_workflow = SimpleNamespace(world_result=result, revision=0)
        dialog.candidate_point_store = store
        session = dialog._build_waler_formalization_session(waler.id)
        self.assertEqual(session.selected_start_point_id, "P01")
        self.assertEqual(session.selected_end_point_id, "P02")

        staged = formalize_waler_engineering_line(
            result,
            waler.source_handles,
            candidate.world_start,
            candidate.world_end,
            input_kind="manual_candidate_points",
            selected_candidate_id=candidate.id,
        )

        repaired = next(item for item in staged.walers if "58D" in item.source_handles)
        review = next(
            item for item in staged.waler_contact_reviews
            if item.waler_id == repaired.id
        )
        self.assertEqual(repaired.id, "W14")
        self.assertEqual(repaired.contact_face_state, "formal")
        self.assertEqual(repaired.engineering_line_authority, "manual_repair")
        self.assertEqual(repaired.selected_candidate_id, "line_1")
        self.assertEqual(repaired.source_width_state, "unique")
        self.assertAlmostEqual(repaired.source_width, 400.0)
        self.assertIsNotNone(review.support_normal_world)
        self.assertFalse(
            {
                "WALER_ENVELOPE_AMBIGUOUS",
                "WALER_ENVELOPE_UNRESOLVED",
                "WALER_CONTACT_FACE_AMBIGUOUS",
                "WALER_CONTACT_FACE_UNRESOLVED",
            }
            & {
                message.code
                for message in staged.messages
                if message.role == "waler"
                and tuple(message.source_handles) == ("58D",)
            }
        )
        self.assertFalse(staged.can_import)

    @unittest.skipUnless(Y29_DXF_PATH.is_file(), "Y29 DXF test asset unavailable")
    def test_y29_w14_cad_line_uses_same_formalization_contract(self):
        importer = DXFImporter(Y29_DXF_PATH).read()
        roles = {
            layer: DXFImportDialog.USE_TO_ROLE[label]
            for layer, label in Y29_LAYER_MAPPING.items()
            if layer in importer.layer_names
        }
        result = importer.convert(layer_roles=roles)
        waler = next(item for item in result.walers if "58D" in item.source_handles)
        candidate = waler.line_candidates[0]

        staged = formalize_waler_engineering_line(
            result,
            waler.source_handles,
            candidate.world_start,
            candidate.world_end,
            input_kind="cad_manual",
        )

        repaired = next(item for item in staged.walers if "58D" in item.source_handles)
        self.assertEqual(repaired.contact_face_state, "formal")
        self.assertEqual(repaired.engineering_line_authority, "manual_repair")
        self.assertEqual(repaired.selection_source, "cad_manual")
        self.assertEqual(repaired.source_width_state, "unique")

    def new_doc(self):
        doc = ezdxf.new("R2010")
        for layer in LAYERS:
            doc.layers.add(layer)
        return doc

    def test_layer_defaults_are_scoped_by_project_code_and_saved_selection_wins(self):
        self.assertEqual(
            DXFImportDialog.LAYER_USE_OPTIONS,
            (
                "圍令（第一層）",
                "圍令（第二層）",
                "支撐",
                "斜撐",
                "中間柱",
                "托梁",
                "角撐",
                "連續壁",
                "輔助線",
                "忽略",
            ),
        )
        expected_defaults = {
            "L-SITE-WALL": "連續壁",
            "ES-圍令L1H350x350": "圍令（第一層）",
            "ES-LH350x350": "支撐",
            "ES-大斜撐_支撐350x350": "斜撐",
            "!T1 (站體)_角撐": "角撐",
            "ES-中間樁NO": "中間柱",
            "ES-C250x90": "托梁",
            "DIM-軸線U": "輔助線",
            "DIM-軸線X": "輔助線",
        }
        expected_y29_defaults = {
            "圍令": "圍令（第一層）",
            "支撐": "支撐",
            "斜撐": "斜撐",
            "細線": "連續壁",
            "s": "中間柱",
            "S-GRID": "輔助線",
            "S-GRID-IDEN": "輔助線",
            "壓梁": "托梁",
            "壓樑": "托梁",
            "角撐": "角撐",
        }
        # Matches the layers of the current y29第一層.dxf (user decision
        # 2026-12-14, triage-existing-failing-tests).
        expected_y29_first_floor_defaults = {
            "ES-壓樑": "托梁",
            "ES-LH350x350": "支撐",
            "ES-C300x90": "托梁",
            "ES-(大斜撐)_支撐": "斜撐",
            "第一層圍令": "圍令（第一層）",
            "ES_角撐": "角撐",
            "ES_角撐400": "角撐",
            "第二層圍令": "圍令（第二層）",
            "ES-托梁": "托梁",
            "ES-圍令背填": "連續壁",
            "SE-DW": "輔助線",
        }
        expected_y05_defaults = {
            "I-WALL": "連續壁",
            "0": "連續壁",
            "圍令": "圍令（第一層）",
            "支撐": "支撐",
            "托梁": "托梁",
            "斜撐": "斜撐",
            "S-BEAM": "角撐",
            "S-GRID": "輔助線",
            "S-GRID-IDEN": "輔助線",
            "S-COLS": "中間柱",
        }
        self.assertEqual(DEFAULT_LAYER_MAPPING, expected_defaults)
        self.assertEqual(Y1A_LAYER_MAPPING, expected_defaults)
        self.assertEqual(Y29_LAYER_MAPPING, expected_y29_defaults)
        self.assertEqual(
            Y29_FIRST_FLOOR_LAYER_MAPPING,
            expected_y29_first_floor_defaults,
        )
        self.assertEqual(Y05_LAYER_MAPPING, expected_y05_defaults)
        self.assertEqual(
            default_layer_mapping_for_file("C:/drawings/Y1A擋土支撐簡化版.dxf"),
            expected_defaults,
        )
        self.assertEqual(
            default_layer_mapping_for_file("C:/drawings/Y29_TEST.DXF"),
            {},
        )
        self.assertEqual(
            default_layer_mapping_for_file("C:/drawings/Y29第一層.DXF"),
            expected_y29_first_floor_defaults,
        )
        self.assertEqual(
            default_layer_mapping_for_file(Y29_FIRST_FLOOR_DXF_PATH),
            expected_y29_first_floor_defaults,
        )
        self.assertTrue(
            set(expected_y29_first_floor_defaults).issubset(
                read_dxf_layers(Y29_FIRST_FLOOR_DXF_PATH)
            )
        )
        self.assertEqual(
            default_layer_mapping_for_file(
                "C:/drawings/670-CO-Y05-FW-圖紙 - 005 - "
                "Y05站 安全支撐系統 第一層支撐平面圖.DXF"
            ),
            expected_y05_defaults,
        )
        self.assertEqual(
            default_layer_mapping_for_file("C:/drawings/Y1A_2026-10-05.dxf"),
            expected_defaults,
        )
        self.assertEqual(
            default_layer_mapping_for_file("C:/drawings/Y29車站_修正版.dxf"),
            {},
        )
        self.assertEqual(
            default_layer_mapping_for_file("C:/drawings/施工圖-Y05-rev2.dxf"),
            expected_y05_defaults,
        )
        self.assertEqual(default_layer_mapping_for_file("other.dxf"), {})
        self.assertEqual(default_layer_mapping_for_file("Y290.dxf"), {})
        self.assertEqual(default_layer_mapping_for_file("MY05.dxf"), {})
        self.assertEqual(default_layer_mapping_for_file("Y05-to-Y29.dxf"), {})
        self.assertNotIn("圍令", Y1A_LAYER_MAPPING)
        self.assertNotIn("L-SITE-WALL", Y29_LAYER_MAPPING)
        self.assertNotIn("I-WALL", Y1A_LAYER_MAPPING)
        self.assertNotIn("I-WALL", Y29_LAYER_MAPPING)
        self.assertTrue(
            DXFImportDialog._saved_classification_matches_file(
                "C:/new/Y29_test.dxf",
                {"source_path": "D:/old/Y29_TEST.DXF"},
            )
        )
        self.assertFalse(
            DXFImportDialog._saved_classification_matches_file(
                "Y1A擋土支撐簡化版.dxf",
                {"source_path": "Y29_test.dxf"},
            )
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "L-SITE-WALL", {}, Y1A_LAYER_MAPPING
            ),
            "連續壁",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "L-SITE-WALL",
                {"L-SITE-WALL": "ignore"},
            ),
            "忽略",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "PROJECT-WALL",
                {"PROJECT-WALL": "continuous_wall"},
            ),
            "連續壁",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "PROJECT-WALL", {}, Y1A_LAYER_MAPPING
            ),
            "忽略",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "ES-LH350x350", {}, Y1A_LAYER_MAPPING
            ),
            "支撐",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "ES-LH350x350",
                {"ES-LH350x350": "ignore"},
            ),
            "忽略",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "ES-LH350x350-extra", {}, Y1A_LAYER_MAPPING
            ),
            "忽略",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "ES-中間樁NO", {}, Y1A_LAYER_MAPPING
            ),
            "中間柱",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "!T1 (站體)_角撐", {}, Y1A_LAYER_MAPPING
            ),
            "角撐",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "ES-C250x90", {}, Y1A_LAYER_MAPPING
            ),
            "托梁",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "細線", {}, Y29_LAYER_MAPPING
            ),
            "連續壁",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "細線", {}, Y1A_LAYER_MAPPING
            ),
            "忽略",
        )
        self.assertEqual(
            DXFImportDialog._initial_layer_use(
                "Existing_Wall",
                {"Existing_Wall": "auxiliary"},
            ),
            "輔助線",
        )

    def test_continuous_wall_is_preview_only_and_never_becomes_a_component(self):
        doc = self.new_doc()
        doc.layers.add("L-SITE-WALL")
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        wall_entity = model.add_line(
            (-250, -250),
            (1250, -250),
            dxfattribs={"layer": "L-SITE-WALL"},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"continuous_wall_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "BRACE": "brace",
                "L-SITE-WALL": "continuous_wall",
            },
        )

        self.assertEqual(
            result.layer_classification["L-SITE-WALL"],
            "continuous_wall",
        )
        self.assertEqual(
            result.selected_layers["continuous_wall"],
            ("L-SITE-WALL",),
        )
        self.assertEqual(result.source_entity_counts["continuous_wall"], 1)
        wall_geometry = tuple(
            geometry
            for geometry in result.source_geometry
            if geometry.role == "continuous_wall"
        )
        self.assertEqual(len(wall_geometry), 1)
        self.assertEqual(wall_geometry[0].source_layer, "L-SITE-WALL")
        self.assertFalse(
            any(message.role == "continuous_wall" for message in result.messages)
        )
        engineering_members = (
            *result.walers,
            *result.struts,
            *result.braces,
            *result.columns,
            *result.beams,
            *result.corner_braces,
        )
        self.assertNotIn(
            str(wall_entity.dxf.handle),
            {
                handle
                for member in engineering_members
                for handle in member.source_handles
            },
        )
        self.assertNotIn(
            str(wall_entity.dxf.handle),
            {
                handle
                for member in engineering_members
                for point in member.candidate_points
                for handle in point.source_handles
            },
        )

        debug = result.to_debug_dict()
        self.assertIn(
            {
                "layer_name": "L-SITE-WALL",
                "layer_type": "continuous_wall",
            },
            debug["layer_assignments"],
        )
        self.assertEqual(debug["summary"]["continuous_wall_geometry"], 1)

    def test_import_recognizes_material_width_and_face_to_face_backfill(self):
        doc = self.new_doc()
        doc.layers.add("L-SITE-WALL")
        model = doc.modelspace()
        model.add_lwpolyline(
            [(0, -350), (2000, -350), (2000, 0), (0, 0)],
            close=True,
            dxfattribs={"layer": "WALER"},
        )
        model.add_lwpolyline(
            [(0, 2000), (2000, 2000), (2000, 2350), (0, 2350)],
            close=True,
            dxfattribs={"layer": "WALER"},
        )
        model.add_lwpolyline(
            [(825, 0), (1175, 0), (1175, 2000), (825, 2000)],
            close=True,
            dxfattribs={"layer": "STRUT"},
        )
        model.add_line(
            (-250, -450), (2250, -450),
            dxfattribs={"layer": "L-SITE-WALL"},
        )
        model.add_line(
            (-250, 2450), (2250, 2450),
            dxfattribs={"layer": "L-SITE-WALL"},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"width_backfill_{self.counter}.dxf"
        doc.saveas(path)

        material_specs = (
            {"Usage": "圍令", "Spec": "H350x350"},
            {"Usage": "支撐", "Spec": "H350x350"},
        )
        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "L-SITE-WALL": "continuous_wall",
            },
            material_specs=material_specs,
        )

        self.assertTrue(result.can_import, result.messages)
        self.assertEqual(
            {member.material_spec for member in result.walers},
            {"H350x350"},
        )
        self.assertEqual(result.struts[0].material_spec, "H350x350")
        self.assertEqual(
            sorted(
                review.original_backfill_mm
                for review in result.waler_contact_reviews
            ),
            [100.0, 100.0],
        )
        project_rows = result.to_project_rows()
        self.assertEqual(project_rows["walers"][0]["material_spec"], "H350x350")
        self.assertEqual(project_rows["struts"][0]["material_spec"], "H350x350")

    def convert(self, doc, *, tolerances=None):
        self.counter += 1
        path = Path(self.temp_dir.name) / f"case_{self.counter}.dxf"
        doc.saveas(path)
        result = import_dxf(
            path,
            waler_layer="WALER",
            strut_layer="STRUT",
            brace_layer="BRACE",
            tolerances=tolerances,
        )
        return result, path

    @staticmethod
    def add_horizontal_walers(model):
        add_waler_face(model, (0, 0), (1000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, 1000), (1000, 1000), offset=(0, 350), dxfattribs={'layer': 'WALER'})

    @staticmethod
    def add_vertical_walers(model):
        add_waler_face(model, (0, -200), (0, 1200), offset=(-350, 0), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (1000, -200), (1000, 1200), offset=(350, 0), dxfattribs={'layer': 'WALER'})

    @staticmethod
    def add_default_strut_and_brace(model):
        model.add_line((500, 0), (500, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})

    @staticmethod
    def outline_around(start, end, half_width=20):
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy / length * half_width, dx / length * half_width
        return [
            (start[0] + nx, start[1] + ny),
            (start[0] - nx, start[1] - ny),
            (end[0] - nx, end[1] - ny),
            (end[0] + nx, end[1] + ny),
        ]

    def test_reads_declared_layers_including_empty_layer(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        result, path = self.convert(doc)
        self.assertIn("EMPTY", read_dxf_layers(path))

    def test_remembered_preview_geometry_is_moved_back_from_disconnected_monitor(self):
        primary_only = ((0, 0, 1920, 1040),)
        self.assertEqual(
            fit_window_geometry_to_work_areas(
                "1100x800+2100+100",
                "1100x800+80+80",
                primary_only,
            ),
            "1100x800+820+100",
        )

    def test_remembered_preview_geometry_stays_on_an_active_second_monitor(self):
        dual_monitors = (
            (0, 0, 1920, 1040),
            (1920, 0, 3840, 1040),
        )
        self.assertEqual(
            fit_window_geometry_to_work_areas(
                "1100x800+2100+100",
                "1100x800+80+80",
                dual_monitors,
            ),
            "1100x800+2100+100",
        )

    def test_remembered_preview_geometry_supports_left_side_monitor(self):
        dual_monitors = (
            (-1920, 0, 0, 1040),
            (0, 0, 1920, 1040),
        )
        self.assertEqual(
            fit_window_geometry_to_work_areas(
                "1100x800-1800+100",
                "1100x800+80+80",
                dual_monitors,
            ),
            "1100x800-1800+100",
        )

    def test_preview_source_geometry_excludes_ignored_layers(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        model.add_line((5000, 5000), (6000, 5000), dxfattribs={"layer": "0"})
        result, _path = self.convert(doc)

        self.assertFalse(
            any(geometry.role == "ignore" for geometry in result.source_geometry)
        )
        visible = DXFImportDialog._preview_source_geometry(result)
        self.assertTrue(visible)
        self.assertTrue(all(geometry.role != "ignore" for geometry in visible))
        info = {item.name: item for item in result.layer_info}
        self.assertEqual(info["EMPTY"].entity_count, 0)

    def test_auxiliary_layer_is_preview_only_and_has_independent_visibility(self):
        doc = self.new_doc()
        doc.layers.add("AUXILIARY")
        doc.layers.add("IGNORED")
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        auxiliary_entity = model.add_line(
            (-500, 500),
            (1500, 500),
            dxfattribs={"layer": "AUXILIARY"},
        )
        ignored_entity = model.add_line(
            (5000, 5000),
            (6000, 5000),
            dxfattribs={"layer": "IGNORED"},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"auxiliary_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "BRACE": "brace",
                "AUXILIARY": "auxiliary",
                "IGNORED": "ignore",
            },
        )

        self.assertEqual(result.layer_classification["AUXILIARY"], "auxiliary")
        self.assertEqual(result.selected_layers["auxiliary"], ("AUXILIARY",))
        self.assertEqual(result.source_entity_counts["auxiliary"], 1)
        auxiliary_geometry = tuple(
            geometry
            for geometry in result.source_geometry
            if geometry.role == "auxiliary"
        )
        self.assertEqual(len(auxiliary_geometry), 1)
        self.assertEqual(auxiliary_geometry[0].source_layer, "AUXILIARY")
        self.assertNotIn(
            str(ignored_entity.dxf.handle),
            {item.handle for item in result.entity_debug},
        )
        self.assertFalse(
            any(message.role == "auxiliary" for message in result.messages)
        )
        engineering_members = (
            *result.walers,
            *result.struts,
            *result.braces,
            *result.columns,
            *result.beams,
            *result.corner_braces,
        )
        self.assertNotIn(
            "AUXILIARY",
            {member.source_layer for member in engineering_members},
        )
        self.assertNotIn(
            str(auxiliary_entity.dxf.handle),
            {
                handle
                for member in engineering_members
                for handle in member.source_handles
            },
        )

        auxiliary_only = DXFImportDialog._visible_preview_source_geometry(
            result,
            show_source=False,
            show_auxiliary=True,
        )
        self.assertTrue(auxiliary_only)
        self.assertTrue(
            all(geometry.role == "auxiliary" for geometry in auxiliary_only)
        )
        engineering_only = DXFImportDialog._visible_preview_source_geometry(
            result,
            show_source=True,
            show_auxiliary=False,
        )
        self.assertTrue(engineering_only)
        self.assertTrue(
            all(geometry.role != "auxiliary" for geometry in engineering_only)
        )
        self.assertEqual(
            DXFImportDialog._visible_preview_source_geometry(
                result,
                show_source=False,
                show_auxiliary=False,
            ),
            (),
        )

        debug = result.to_debug_dict()
        self.assertIn(
            {"layer_name": "AUXILIARY", "layer_type": "auxiliary"},
            debug["layer_assignments"],
        )
        self.assertEqual(debug["summary"]["auxiliary_geometry"], 1)

    def test_auxiliary_source_text_supports_nested_blocks_and_stays_preview_only(self):
        doc = self.new_doc()
        doc.layers.add("AUXILIARY")
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        model.add_text(
            "Direct TEXT",
            dxfattribs={"layer": "AUXILIARY", "insert": (100, 200)},
        )
        model.add_mtext(
            "Direct MTEXT",
            dxfattribs={"layer": "AUXILIARY", "insert": (200, 300)},
        )

        attributed = doc.blocks.new("ATTRIBUTED_TEXT")
        attributed.add_attdef(
            "AXIS",
            insert=(10, 20),
            text="Default axis",
            dxfattribs={"layer": "AUXILIARY"},
        )
        nested = doc.blocks.new("NESTED_TEXT")
        attributed_ref = nested.add_blockref(
            "ATTRIBUTED_TEXT",
            (1000, 2000),
            dxfattribs={"layer": "AUXILIARY"},
        )
        attributed_ref.add_auto_attribs({"AXIS": "A-1"})
        model.add_blockref(
            "NESTED_TEXT",
            (3000, 4000),
            dxfattribs={"layer": "AUXILIARY"},
        )

        definition = doc.blocks.new("UNBOUND_DEFINITION")
        definition.add_attdef(
            "NOTE",
            insert=(30, 40),
            text="Unbound ATTDEF",
            dxfattribs={"layer": "AUXILIARY"},
        )
        model.add_blockref(
            "UNBOUND_DEFINITION",
            (5000, 6000),
            dxfattribs={"layer": "AUXILIARY"},
        )

        self.counter += 1
        path = Path(self.temp_dir.name) / f"source_text_{self.counter}.dxf"
        doc.saveas(path)
        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "BRACE": "brace",
                "AUXILIARY": "auxiliary",
            },
        )

        self.assertEqual(
            {item.source_entity_type for item in result.source_texts},
            {"TEXT", "MTEXT", "ATTRIB", "ATTDEF"},
        )
        by_text = {item.text: item for item in result.source_texts}
        self.assertEqual(by_text["A-1"].position, (4010.0, 6020.0))
        self.assertEqual(
            by_text["Unbound ATTDEF"].position,
            (5030.0, 6040.0),
        )
        self.assertTrue(
            all(item.role == "auxiliary" for item in result.source_texts)
        )
        self.assertNotIn("source_texts", result.to_project_rows())
        self.assertNotIn("source_texts", result.to_debug_dict())

    def test_y05_third_floor_layer_defaults_match_reference_without_changing_first_floor(self):
        expected_uses = {
            "0": "忽略",
            "S-COLS": "中間柱",
            "S-BEAM": "角撐",  # user decision 2026-12-14: keep the release spec value
            "I-WALL": "忽略",
            "G-ANNO-SYMB": "忽略",
            "S-GRID": "輔助線",
            "S-GRID-IDEN": "輔助線",
            "A-ANNO-DIMS": "忽略",
            "A-ANNO-DIMS-200": "忽略",
            "Defpoints": "忽略",
            "S-BEAM-IDEN": "忽略",
            "A-ANNO-SYMB": "忽略",
            "G-ANNO-TEXT": "忽略",
            "G-ANNO-NPLT": "忽略",
            "G-ANNO-TTLB": "忽略",
            "G-ANNO-TTLB-MEDM": "忽略",
            "G-ANNO-SCHD": "忽略",
            "_細線_": "忽略",
            "支撐": "支撐",
            "圍令": "圍令（第一層）",
            "角撐": "角撐",
            "托梁": "托梁",
        }
        mapping = default_layer_mapping_for_file(Y05_THIRD_FLOOR_DXF_PATH)
        self.assertEqual(
            {
                layer: DXFImportDialog._initial_layer_use(layer, {}, mapping)
                for layer in read_dxf_layers(Y05_THIRD_FLOOR_DXF_PATH)
            },
            expected_uses,
        )
        self.assertEqual(
            default_layer_mapping_for_file("C:/drawings/y05第三層支撐平面圖.DXF"),
            mapping,
        )
        for source in (Y05_DXF_PATH, "C:/drawings/施工圖-Y05-rev2.dxf"):
            with self.subTest(source=source):
                first_floor = default_layer_mapping_for_file(source)
                self.assertEqual(first_floor, Y05_LAYER_MAPPING)
                self.assertEqual(first_floor["0"], "連續壁")
                self.assertEqual(first_floor["I-WALL"], "連續壁")
                self.assertEqual(first_floor["S-BEAM"], "角撐")
        self.assertEqual(
            DXFImportDialog._initial_layer_use("I-WALL", {"I-WALL": "continuous_wall"}, mapping),
            "連續壁",
        )

    def test_rectangle_waler_and_four_line_waler_each_make_one_model(self):
        doc = self.new_doc()
        model = doc.modelspace()
        model.add_lwpolyline(
            [(0, -20), (1000, -20), (1000, 20), (0, 20)],
            close=True,
            dxfattribs={"layer": "WALER"},
        )
        upper = [(0, 980), (1000, 980), (1000, 1330), (0, 1330)]
        for start, end in zip(upper, upper[1:] + upper[:1]):
            model.add_line(start, end, dxfattribs={"layer": "WALER"})
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        self.assertEqual(len(result.walers), 2)
        self.assertTrue(all(not member.centerline_computed for member in result.walers))
        self.assertTrue(all(member.engineering_line_kind == "inner_line" for member in result.walers))
        self.assertEqual(
            {member.recognition_method for member in result.walers},
            {"closed_outline_axis", "loose_line_widest"},
        )
        self.assertEqual(sorted(member.start[1] for member in result.walers), [20.0, 980.0])
        self.assertEqual(sorted(member.end[1] for member in result.walers), [20.0, 980.0])
        self.assertEqual(result.struts[0].start[1], 20.0)
        self.assertEqual(result.struts[0].end[1], 980.0)
        self.assertEqual(
            sorted(row["StartY"] for row in result.to_project_rows()["walers"]),
            [20.0, 980.0],
        )
        self.assertTrue(result.can_import)

    def test_existing_centerline_waler_is_rejected_as_source_error(self):
        doc = self.new_doc()
        model = doc.modelspace()
        first = model.add_line((0, 0), (1000, 0), dxfattribs={"layer": "WALER"})
        second = model.add_line((0, 1000), (1000, 1000), dxfattribs={"layer": "WALER"})
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        self.assertEqual(result.walers, ())
        self.assertFalse(result.can_import)
        self.assertEqual({handle for message in result.messages if message.code == "WALER_LOOSE_UNPAIRED_SOURCE"
                          for handle in message.source_handles}, {first.dxf.handle, second.dxf.handle})

    def test_manual_waler_candidate_replaces_result_and_solver_row(self):
        doc = self.new_doc()
        model = doc.modelspace()
        model.add_lwpolyline(
            [(0, -20), (1000, -20), (1000, 20), (0, 20)],
            close=True,
            dxfattribs={"layer": "WALER"},
        )
        model.add_lwpolyline(
            [(0, 980), (1000, 980), (1000, 1020), (0, 1020)],
            close=True,
            dxfattribs={"layer": "WALER"},
        )
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        lower = min(result.walers, key=lambda member: member.start[1])
        self.assertEqual(len(lower.line_candidates), 3)
        self.assertEqual(lower.line_candidates[2].label, "中心線")
        self.assertEqual(lower.selected_candidate_id, "line_1")
        source_before = result.source_geometry

        corrected = select_engineering_line(result, lower.id, "line_2")
        corrected_lower = next(member for member in corrected.walers if member.id == lower.id)
        self.assertEqual(corrected_lower.selection_source, "manual_candidate_points")
        self.assertEqual(corrected_lower.selected_candidate_id, "line_2")
        self.assertEqual(corrected_lower.start[1], -20.0)
        self.assertEqual(corrected.source_geometry, source_before)
        solver_row = next(
            row
            for row in corrected.to_project_rows()["walers"]
            if row["WalerID"] == lower.id
        )
        self.assertEqual(solver_row["StartY"], -20.0)
        self.assertIn(
            "line_candidates",
            corrected.to_debug_dict()["converted"]["walers"][0],
        )

    def test_manual_strut_boundary_reconnects_and_respects_local_coordinates(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_vertical_walers(model)
        model.add_lwpolyline(
            [(0, 480), (1000, 480), (1000, 520), (0, 520)],
            close=True,
            dxfattribs={"layer": "STRUT"},
        )
        model.add_line((0, 100), (1000, 900), dxfattribs={"layer": "BRACE"})
        result, _path = self.convert(doc)
        local_result = apply_coordinate_system(
            result,
            CoordinateSystem("local", 100.0, 200.0, "user_input"),
        )
        self.assertGreaterEqual(len(local_result.struts[0].line_candidates), 3)

        corrected = select_engineering_line(local_result, "S1", "line_2")
        member = corrected.struts[0]
        self.assertEqual(member.selection_source, "manual_candidate_points")
        self.assertTrue(member.from_waler and member.to_waler)
        self.assertEqual(member.local_start, corrected.coordinate_system.transform(member.world_start))
        row = corrected.to_project_rows()["struts"][0]
        self.assertEqual((row["StartX"], row["StartY"]), member.local_start)

    def test_cad_temp_line_becomes_selected_candidate_and_solver_geometry(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        source_before = result.source_geometry

        corrected = set_cad_engineering_line(
            result,
            "S1",
            (400.0, 0.0),
            (400.0, 1000.0),
        )
        member = corrected.struts[0]
        self.assertEqual(member.selected_candidate_id, "cad_manual_line")
        self.assertEqual(member.selection_source, "cad_manual")
        self.assertEqual(member.world_start, (400.0, 0.0))
        self.assertEqual(member.world_end, (400.0, 1000.0))
        self.assertEqual(corrected.source_geometry, source_before)
        self.assertEqual(
            corrected.to_project_rows()["struts"][0]["StartX"],
            400.0,
        )

    def test_candidate_points_have_recommended_and_selected_exact_endpoints(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)

        member = result.struts[0]
        self.assertGreaterEqual(len(member.candidate_points), 2)
        start = next(
            point
            for point in member.candidate_points
            if point.id == member.recommended_start_point_id
        )
        end = next(
            point
            for point in member.candidate_points
            if point.id == member.recommended_end_point_id
        )
        self.assertEqual(member.selected_start_point_id, start.id)
        self.assertEqual(member.selected_end_point_id, end.id)
        self.assertEqual(start.world_point, member.world_start)
        self.assertEqual(end.world_point, member.world_end)
        self.assertIn("start", start.recommended_for)
        self.assertIn("end", end.recommended_for)
        self.assertEqual(start.valid_for, ("start",))
        self.assertEqual(end.valid_for, ("end",))
        self.assertNotIn(
            end.id,
            {
                point.id
                for point in member.candidate_points
                if "start" in point.valid_for
            },
        )
        self.assertNotIn(
            start.id,
            {
                point.id
                for point in member.candidate_points
                if "end" in point.valid_for
            },
        )

    def test_waler_candidates_include_all_source_vertices_split_by_midpoint(self):
        world_start = (222483.0000000001, -438778.989920837)
        world_end = (226024.05567242217, -443090.0831589252)
        source_vertices = (
            (222283.0, -438778.989920837),
            (222283.0, -439860.0002),
            (225833.0, -443149.2248),
            (226215.1113, -443030.9415),
            (226104.8601, -442855.8093),
            (222683.0, -439685.3126),
            (222683.0, -438778.989920837),
        )
        source_geometry = SourceGeometry(
            role="waler",
            source_handle="58D",
            points=source_vertices,
            closed=True,
            source_layer="圍令",
            source_entity_type="LWPOLYLINE",
        )
        waler = Waler(
            id="W14",
            start=world_start,
            end=world_end,
            source_layer="圍令",
            source_handles=("58D",),
            source_entity_types=("LWPOLYLINE",),
            recognition_method="existing_inner_line",
            centerline_computed=False,
            source_width=400.0,
            confidence=1.0,
        )

        built = CandidatePointBuilder(
            (source_geometry,),
            (waler,),
            GeometryTolerances(),
        ).build(waler)

        source_candidates = {
            point.world_point: point
            for point in built.candidate_points
            if "source_geometry_vertex" in point.point_types
        }
        self.assertEqual(set(source_candidates), set(source_vertices))
        self.assertEqual(len(source_candidates), len(source_vertices))
        self.assertEqual(
            source_candidates[(222283.0, -439860.0002)].valid_for,
            ("start",),
        )
        self.assertEqual(
            source_candidates[(222683.0, -439685.3126)].valid_for,
            ("start",),
        )
        self.assertEqual(
            source_candidates[(226215.1113, -443030.9415)].valid_for,
            ("end",),
        )

    def test_candidate_local_coordinates_recalculate_from_world_without_double_origin(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        world_point = result.struts[0].candidate_points[0].world_point

        local = apply_coordinate_system(
            result,
            CoordinateSystem("local", 100.0, -200.0, "user_input"),
        )
        reapplied = apply_coordinate_system(
            local,
            CoordinateSystem("local", 100.0, -200.0, "user_input"),
        )
        expected = world_point[0] - 100.0, world_point[1] + 200.0
        self.assertEqual(local.struts[0].candidate_points[0].world_point, world_point)
        self.assertEqual(local.struts[0].candidate_points[0].local_point, expected)
        self.assertEqual(reapplied.struts[0].candidate_points[0].local_point, expected)

    def test_cad_candidates_stay_pending_until_explicit_apply(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        original_start = result.struts[0].world_start

        pending, start_id, end_id = add_cad_candidate_points(
            result,
            "S1",
            (400.0, 0.0),
            (400.0, 1000.0),
        )
        self.assertEqual(pending.struts[0].world_start, original_start)
        committed = apply_candidate_point_selection(
            pending,
            "S1",
            start_id,
            end_id,
            selection_source="cad_manual",
        )
        self.assertEqual(committed.struts[0].world_start, (400.0, 0.0))
        self.assertEqual(committed.struts[0].selection_source, "cad_manual")
        self.assertEqual(committed.to_project_rows()["struts"][0]["StartX"], 400.0)

    def test_replacing_cad_candidates_keeps_the_current_formal_endpoints(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        first_pending, first_start, first_end = add_cad_candidate_points(
            result,
            "S1",
            (400.0, 0.0),
            (400.0, 1000.0),
        )
        committed = apply_candidate_point_selection(
            first_pending,
            "S1",
            first_start,
            first_end,
            selection_source="cad_manual",
        )

        second_pending, _second_start, _second_end = add_cad_candidate_points(
            committed,
            "S1",
            (600.0, 0.0),
            (600.0, 1000.0),
        )
        member = second_pending.struts[0]
        self.assertEqual(member.world_start, (400.0, 0.0))
        point_ids = {point.id for point in member.candidate_points}
        self.assertIn(member.selected_start_point_id, point_ids)
        self.assertIn(member.selected_end_point_id, point_ids)

    def test_candidate_pair_validation_blocks_same_point(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        member = result.struts[0]
        messages = validate_candidate_point_pair(
            member,
            member.selected_start_point_id,
            member.selected_start_point_id,
        )
        self.assertEqual(messages[0].severity, "error")
        self.assertEqual(messages[0].code, "ZERO_LENGTH_CANDIDATE_LINE")

    def test_candidate_hit_test_uses_canvas_pixel_distance_and_keeps_overlap(self):
        hits = DXFImportDialog._preview_candidate_hits(
            (100.0, 100.0),
            (("P01", (104.0, 100.0)), ("P02", (106.0, 100.0))),
            tolerance_pixels=8.0,
        )
        self.assertEqual(hits, ("P01", "P02"))

    def test_error_segment_hit_test_keeps_all_overlapping_identities(self):
        hits = PreviewController.segment_hits(
            (100.0, 100.0),
            (
                ("review-b", (90.0, 104.0), (110.0, 104.0)),
                ("review-a", (90.0, 102.0), (110.0, 102.0)),
                ("outside", (90.0, 120.0), (110.0, 120.0)),
            ),
            tolerance_pixels=8.0,
        )

        self.assertEqual(hits, ("review-a", "review-b"))
        self.assertEqual(
            PreviewController.segment_hits(
                (100.0, 100.0),
                tuple(reversed((
                    ("review-b", (90.0, 104.0), (110.0, 104.0)),
                    ("review-a", (90.0, 102.0), (110.0, 102.0)),
                ))),
                tolerance_pixels=8.0,
            ),
            ("review-a", "review-b"),
        )
        self.assertEqual(
            PreviewController.segment_hits(
                (100.0, 100.0),
                (("outside", (90.0, 120.0), (110.0, 120.0)),),
                tolerance_pixels=8.0,
            ),
            (),
        )

    def test_preview_endpoint_hit_test_uses_visible_marker_pixels(self):
        hits = DXFImportDialog._preview_endpoint_hits(
            (100.0, 100.0),
            (("start", (106.0, 100.0)), ("end", (130.0, 100.0))),
            tolerance_pixels=12.0,
        )
        self.assertEqual(hits, ("start",))
        overlapping = DXFImportDialog._preview_endpoint_hits(
            (100.0, 100.0),
            (("start", (104.0, 100.0)), ("end", (106.0, 100.0))),
            tolerance_pixels=12.0,
        )
        self.assertEqual(overlapping, ("start", "end"))

    def test_user_layer_classification_supports_multiple_layers_and_auxiliary_roles(self):
        doc = self.new_doc()
        for layer in (
            "FRAME_A",
            "FRAME_B",
            "MISLEADING_WALER_NAME",
            "SUPPORT_SECOND",
            "DIAGONAL",
            "VERTICAL_AUX",
            "BEARER_AUX",
            "CORNER_AUX",
        ):
            doc.layers.add(layer)
        model = doc.modelspace()
        add_waler_face(model, (0, 0), (1000, 0), offset=(0, -350), dxfattribs={'layer': 'FRAME_A'})
        add_waler_face(model, (0, 1000), (1000, 1000), offset=(0, 350), dxfattribs={'layer': 'FRAME_B'})
        model.add_line(
            (250, 0),
            (250, 1000),
            dxfattribs={"layer": "MISLEADING_WALER_NAME"},
        )
        model.add_line((750, 0), (750, 1000), dxfattribs={"layer": "SUPPORT_SECOND"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "DIAGONAL"})
        model.add_line((100, 600), (900, 600), dxfattribs={"layer": "VERTICAL_AUX"})
        model.add_lwpolyline(
            [(100, 480), (900, 480), (900, 520), (100, 520)],
            close=True,
            dxfattribs={"layer": "BEARER_AUX"},
        )
        # A formal 300 mm CornerBrace centered from the lower Waler at
        # (0, 0) to the Strut at (250, 900).  This test exercises layer
        # classification, so its fixture must not rely on the removed generic
        # single-line CornerBrace fallback.
        axis_length = math.hypot(250, 900)
        offset_x = -900 / axis_length * 150
        offset_y = 250 / axis_length * 150
        model.add_lwpolyline(
            [
                (offset_x, offset_y),
                (250 + offset_x, 900 + offset_y),
                (250 - offset_x, 900 - offset_y),
                (-offset_x, -offset_y),
            ],
            close=True,
            dxfattribs={"layer": "CORNER_AUX"},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"classified_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "FRAME_A": "waler",
                "FRAME_B": "waler",
                "MISLEADING_WALER_NAME": "strut",
                "SUPPORT_SECOND": "strut",
                "DIAGONAL": "brace",
                "VERTICAL_AUX": "column",
                "BEARER_AUX": "beam",
                "CORNER_AUX": "corner_brace",
            },
        )
        self.assertEqual(len(result.walers), 2)
        self.assertEqual(len(result.struts), 2)
        self.assertEqual(len(result.braces), 1)
        self.assertEqual(len(result.columns), 1)
        self.assertEqual(len(result.beams), 1)
        self.assertEqual(len(result.corner_braces), 1)
        self.assertEqual(
            result.selected_layers["waler"],
            ("FRAME_A", "FRAME_B"),
        )
        self.assertEqual(
            result.struts[0].source_layer,
            "MISLEADING_WALER_NAME",
        )
        self.assertTrue(result.can_import)
        rows = result.to_project_rows()
        self.assertEqual(len(rows["columns"]), 1)
        self.assertEqual(len(rows["beams"]), 1)
        self.assertEqual(len(rows["corner_braces"]), 1)
        first_strut_row = next(
            row for row in rows["struts"] if row["StartX"] == 250.0
        )
        self.assertEqual(first_strut_row["BeamPositions"], "500")
        self.assertEqual(first_strut_row["ColumnPositions"], "600")
        self.assertEqual(first_strut_row["AssociatedColumnIDs"], "C1")
        self.assertEqual(first_strut_row["AssociatedBeamIDs"], "BM1")
        self.assertEqual(result.struts[0].associated_columns, ("C1",))
        self.assertEqual(result.struts[0].associated_beams, ("BM1",))
        self.assertEqual(result.struts[1].associated_columns, ())
        self.assertEqual(result.struts[1].associated_beams, ("BM1",))
        self.assertEqual(result.columns[0].associated_strut_id, "S1")
        self.assertEqual(result.beams[0].associated_strut_id, "S1")
        self.assertEqual(rows["columns"][0]["AssociatedStrutID"], "S1")
        self.assertEqual(rows["beams"][0]["AssociatedStrutID"], "S1")
        self.assertEqual(result.beams[0].associated_strut_ids, ("S1", "S2"))
        self.assertEqual(len(result.beams[0].crossings), 2)
        self.assertEqual(len(result.component_associations), 3)
        self.assertEqual(
            {item["component_id"] for item in result.to_debug_dict()["component_associations"]},
            {"C1", "BM1"},
        )
        self.assertEqual(first_strut_row["FromBraceToWalerStartLen"], 250.0)
        corrected = select_engineering_line(result, "BM1", "line_2")
        corrected_strut_row = next(
            row
            for row in corrected.to_project_rows()["struts"]
            if row["StartX"] == 250.0
        )
        self.assertIn(corrected_strut_row["BeamPositions"], {"480", "520"})
        self.assertNotEqual(
            corrected_strut_row["BeamPositions"],
            first_strut_row["BeamPositions"],
        )

    def test_component_association_uses_nearest_valid_strut_and_rebuilds_after_edit(self):
        doc = self.new_doc()
        for layer in ("COLUMN", "BEAM"):
            doc.layers.add(layer)
        model = doc.modelspace()
        add_waler_face(model, (0, 0), (1000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, 1000), (1000, 1000), offset=(0, 350), dxfattribs={'layer': 'WALER'})
        model.add_line((200, 0), (200, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((800, 0), (800, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})
        model.add_line((700, 400), (820, 400), dxfattribs={"layer": "COLUMN"})
        model.add_lwpolyline(
            [(180, 680), (320, 680), (320, 720), (180, 720)],
            close=True,
            dxfattribs={"layer": "BEAM"},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"association_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "BRACE": "brace",
                "COLUMN": "column",
                "BEAM": "beam",
            },
        )
        self.assertEqual(result.columns[0].associated_strut_id, "S2")
        self.assertEqual(result.beams[0].associated_strut_id, "S1")
        self.assertEqual(result.struts[0].associated_beams, ("BM1",))
        self.assertEqual(result.struts[1].associated_columns, ("C1",))

        localized = apply_coordinate_system(
            result,
            CoordinateSystem("local", 100.0, 200.0),
        )
        column_association = next(
            item
            for item in localized.component_associations
            if item.component_id == "C1"
        )
        self.assertEqual(column_association.world_projection_point, (800.0, 400.0))
        self.assertEqual(column_association.local_projection_point, (700.0, 200.0))
        localized_again = apply_coordinate_system(
            localized,
            CoordinateSystem("local", 100.0, 200.0),
        )
        self.assertEqual(
            next(
                item
                for item in localized_again.component_associations
                if item.component_id == "C1"
            ).local_projection_point,
            (700.0, 200.0),
        )

        pending, start_id, end_id = add_cad_candidate_points(
            result,
            "S1",
            (740, 0),
            (740, 1000),
        )
        corrected = apply_candidate_point_selection(
            pending,
            "S1",
            start_id,
            end_id,
            selection_source="cad_manual",
        )
        self.assertEqual(corrected.columns[0].associated_strut_id, "S1")
        self.assertEqual(corrected.struts[0].associated_columns, ("C1",))
        self.assertEqual(corrected.struts[1].associated_columns, ())

    def test_bent_mline_beam_keeps_path_and_creates_every_strut_crossing(self):
        doc = self.new_doc()
        doc.layers.add("BEAM")
        model = doc.modelspace()
        add_waler_face(model, (0, 0), (1000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, 1000), (1000, 1000), offset=(0, 350), dxfattribs={'layer': 'WALER'})
        model.add_line((250, 0), (250, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((750, 0), (750, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})
        beam_path = ((100, 200), (500, 200), (500, 800), (900, 800))
        model.add_mline(
            beam_path,
            dxfattribs={"layer": "BEAM", "justification": 1},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"bent_mline_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "BRACE": "brace",
                "BEAM": "beam",
            },
        )

        self.assertEqual(len(result.beams), 1)
        beam = result.beams[0]
        self.assertEqual(beam.recognition_method, "mline_center_path")
        self.assertEqual(beam.world_path, beam_path)
        self.assertEqual(beam.associated_strut_ids, ("S1", "S2"))
        self.assertEqual(
            tuple(crossing.world_point for crossing in beam.crossings),
            ((250.0, 200.0), (750.0, 800.0)),
        )
        self.assertEqual(result.struts[0].beam_positions, (200.0,))
        self.assertEqual(result.struts[1].beam_positions, (800.0,))
        self.assertEqual(len(result.beam_crossings), 2)

        localized = apply_coordinate_system(
            result,
            CoordinateSystem("local", 100.0, 50.0),
        )
        self.assertEqual(localized.beams[0].world_path, beam_path)
        self.assertEqual(
            localized.beams[0].local_path,
            ((0.0, 150.0), (400.0, 150.0), (400.0, 750.0), (800.0, 750.0)),
        )
        self.assertEqual(
            tuple(crossing.local_point for crossing in localized.beam_crossings),
            ((150.0, 150.0), (650.0, 750.0)),
        )

    def test_top_justified_mline_beam_uses_section_center_not_outer_rail(self):
        doc = self.new_doc()
        doc.layers.add("BEAM")
        model = doc.modelspace()
        add_waler_face(model, (0, 0), (1000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, 1000), (1000, 1000), offset=(0, 350), dxfattribs={'layer': 'WALER'})
        model.add_line((250, 0), (250, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((750, 0), (750, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})
        model.add_mline(
            ((100, 400), (900, 400)),
            dxfattribs={
                "layer": "BEAM",
                "justification": 0,
                "scale_factor": 100.0,
            },
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"top_mline_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "BRACE": "brace",
                "BEAM": "beam",
            },
        )

        beam = result.beams[0]
        self.assertEqual(beam.world_path, ((100.0, 350.0), (900.0, 350.0)))
        self.assertEqual(beam.source_width, 100.0)
        self.assertEqual(
            tuple(crossing.world_point for crossing in beam.crossings),
            ((250.0, 350.0), (750.0, 350.0)),
        )
        self.assertEqual(result.struts[0].beam_positions, (350.0,))
        self.assertEqual(result.struts[1].beam_positions, (350.0,))

    def test_corner_brace_pair_uses_original_axis_member_intersections(self):
        doc = self.new_doc()
        doc.layers.add("CORNER")
        model = doc.modelspace()
        add_waler_face(model, (0, 0), (2000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, 2000), (2000, 2000), offset=(0, 350), dxfattribs={'layer': 'WALER'})
        model.add_line((1000, 0), (1000, 2000), dxfattribs={"layer": "STRUT"})
        block = doc.blocks.new("CORNER_PAIR")

        def add_brace(first_start, first_end, second_start, second_end):
            block.add_line(first_start, first_end)
            block.add_line(second_start, second_end)
            block.add_line(first_start, second_start)
            block.add_line(first_end, second_end)

        add_brace(
            (80.0, 190.0),
            (880.0, 1256.6666666667),
            (320.0, 10.0),
            (1120.0, 1076.6666666667),
        )
        add_brace(
            (1680.0, 10.0),
            (880.0, 1076.6666666667),
            (1920.0, 190.0),
            (1120.0, 1256.6666666667),
        )
        model.add_blockref(
            "CORNER_PAIR",
            (0, 0),
            dxfattribs={"layer": "CORNER"},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"corner_pair_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "CORNER": "corner_brace",
            },
        )

        self.assertEqual(len(result.corner_braces), 2)
        self.assertEqual(
            {member.recognition_method for member in result.corner_braces},
            {"corner_brace_complete_tracks"},
        )
        self.assertEqual(
            {
                tuple(
                    (round(point[0], 6), round(point[1], 6))
                    for point in (member.world_start, member.world_end)
                )
                for member in result.corner_braces
            },
            {
                ((125.0, 0.0), (1000.0, 1166.666667)),
                ((1000.0, 1166.666667), (1875.0, 0.0)),
            },
        )
        strut = result.struts[0]
        self.assertEqual(strut.from_brace_to_waler_start_len, 875.0)
        self.assertEqual(strut.from_brace_to_waler_end_len, 875.0)
        self.assertFalse(
            any(
                message.code == "MULTIPLE_MODELS_FROM_ONE_SOURCE"
                for message in result.messages
            )
        )

    def test_parallel_edge_corner_brace_extends_to_member_centerlines(self):
        doc = self.new_doc()
        doc.layers.add("CORNER")
        model = doc.modelspace()
        add_waler_face(model, (0, 0), (2000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, 2000), (2000, 2000), offset=(0, 350), dxfattribs={'layer': 'WALER'})
        model.add_line((1000, 0), (1000, 2000), dxfattribs={"layer": "STRUT"})
        block = doc.blocks.new("PARALLEL_CORNER")
        first_start = (80.0, 190.0)
        first_end = (880.0, 1256.6666666667)
        second_start = (320.0, 10.0)
        second_end = (1120.0, 1076.6666666667)
        block.add_line(first_start, first_end)
        block.add_line(second_start, second_end)
        block.add_line(first_start, second_start)
        block.add_line(first_end, second_end)
        model.add_blockref(
            "PARALLEL_CORNER",
            (0, 0),
            dxfattribs={"layer": "CORNER"},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"parallel_corner_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "CORNER": "corner_brace",
            },
        )

        self.assertEqual(len(result.corner_braces), 1)
        corner = result.corner_braces[0]
        self.assertEqual(corner.recognition_method, "corner_brace_visible_body_length")
        self.assertAlmostEqual(corner.world_start[0], 125.0)
        self.assertAlmostEqual(corner.world_start[1], 0.0)
        self.assertAlmostEqual(corner.world_end[0], 1000.0)
        self.assertAlmostEqual(corner.world_end[1], 1166.6666666667)
        selected_start = next(
            point
            for point in corner.candidate_points
            if point.id == corner.selected_start_point_id
        )
        selected_end = next(
            point
            for point in corner.candidate_points
            if point.id == corner.selected_end_point_id
        )
        self.assertAlmostEqual(selected_start.world_point[0], 125.0)
        self.assertAlmostEqual(selected_start.world_point[1], 0.0)
        self.assertAlmostEqual(selected_end.world_point[0], 1000.0)
        self.assertAlmostEqual(selected_end.world_point[1], 1166.6666666667)
        self.assertEqual(
            result.struts[0].from_brace_to_waler_start_len,
            875.0,
        )
        self.assertEqual(len(result.corner_brace_connections), 1)
        connection = result.corner_brace_connections[0]
        self.assertAlmostEqual(connection.baseline_waler_attachment[0], 125.0)
        self.assertAlmostEqual(connection.baseline_waler_attachment[1], 0.0)
        self.assertAlmostEqual(connection.baseline_strut_attachment[0], 1000.0)
        self.assertAlmostEqual(
            connection.baseline_strut_attachment[1], 1166.6666666667
        )
        self.assertAlmostEqual(
            connection.fixed_length_mm,
            math.hypot(875.0, 1166.6666666667),
        )

    @staticmethod
    def _corner_refinement_candidate(
        start,
        end,
        recognition_method,
        *,
        boundary_lines=(),
        source_points=(),
        handle="H-CORNER",
    ):
        return _Candidate(
            start=start,
            end=end,
            recognition_method=recognition_method,
            centerline_computed=True,
            source_width=80.0,
            confidence=0.9,
            layer="CORNER",
            handles={handle},
            entity_types={"LINE"},
            block_instances=[],
            source_keys={handle},
            warnings=[],
            boundary_lines=tuple(boundary_lines),
            recognized_axis=(start, end),
            reference_point=(
                (start[0] + end[0]) / 2.0,
                (start[1] + end[1]) / 2.0,
            ),
            source_points=tuple(source_points),
        )

    @staticmethod
    def _corner_refinement_members(waler_line, strut_line):
        waler = DXFInputRecognitionTests._corner_refinement_candidate(
            *waler_line,
            "existing_inner_line",
            handle="H-WALER",
        )
        strut = DXFInputRecognitionTests._corner_refinement_candidate(
            *strut_line,
            "existing_centerline",
            handle="H-STRUT",
        )
        return waler, strut

    # F 6.1: the four tests below keep the retired legacy axis refinement as a
    # test oracle (no production caller). The formal refinement only accepts
    # unified-core candidates that carry structured Body evidence.
    def test_formal_refinement_rejects_candidates_without_body_evidence(self):
        waler, strut = self._corner_refinement_members(
            ((0.0, 0.0), (1000.0, 0.0)),
            ((500.0, 0.0), (500.0, 1000.0)),
        )
        corner = self._corner_refinement_candidate(
            (200.0, 200.0),
            (400.0, 400.0),
            "parallel_edges_midline",
        )
        with self.assertRaisesRegex(AssertionError, "without structured Body evidence"):
            _refine_corner_brace_axis_intersections(
                {"waler": (waler,), "strut": (strut,), "corner_brace": (corner,)},
                GeometryTolerances(),
            )

    def test_corner_refinement_requires_reliable_axis_for_non_legacy_method(self):
        waler, strut = self._corner_refinement_members(
            ((0.0, 0.0), (1000.0, 0.0)),
            ((500.0, 0.0), (500.0, 1000.0)),
        )
        corner = self._corner_refinement_candidate(
            (200.0, 200.0),
            (400.0, 400.0),
            "existing_centerline",
            boundary_lines=(((200.0, 200.0), (400.0, 400.0)),),
        )
        before = (
            corner.start,
            corner.end,
            corner.recognition_method,
            corner.recognized_axis,
            corner.reference_point,
        )

        messages = _refine_corner_brace_axis_intersections_legacy(
            {"waler": (waler,), "strut": (strut,), "corner_brace": (corner,)},
            GeometryTolerances(),
        )

        self.assertEqual(messages, [])
        self.assertEqual(
            (
                corner.start,
                corner.end,
                corner.recognition_method,
                corner.recognized_axis,
                corner.reference_point,
            ),
            before,
        )

    def test_connection_plate_without_rails_keeps_legacy_face_fallback(self):
        waler, strut = self._corner_refinement_members(
            ((0.0, 0.0), (1000.0, 0.0)),
            ((500.0, 0.0), (500.0, 1000.0)),
        )
        source_points = (
            (100.0, 0.0),
            (300.0, 0.0),
            (500.0, 300.0),
            (500.0, 550.0),
        )
        corner = self._corner_refinement_candidate(
            (200.0, 0.0),
            (500.0, 425.0),
            "connection_plate_midpoints",
            boundary_lines=(
                ((100.0, 0.0), (300.0, 0.0)),
                ((500.0, 300.0), (500.0, 550.0)),
            ),
            source_points=source_points,
        )

        messages = _refine_corner_brace_axis_intersections_legacy(
            {"waler": (waler,), "strut": (strut,), "corner_brace": (corner,)},
            GeometryTolerances(),
        )

        self.assertEqual(messages, [])
        self.assertEqual(corner.recognition_method, "connection_face_midpoints")
        self.assertEqual((corner.start, corner.end), ((200.0, 0.0), (500.0, 425.0)))

    def test_reliable_corner_axis_failure_is_atomic(self):
        rails = (
            ((200.0, 200.0), (450.0, 450.0)),
            ((240.0, 160.0), (490.0, 410.0)),
        )
        cases = (
            (
                "missing_waler_intersection",
                ((700.0, 0.0), (900.0, 0.0)),
                ((500.0, 0.0), (500.0, 1000.0)),
                (200.0, 200.0),
                (450.0, 450.0),
                rails,
            ),
            (
                "missing_strut_intersection",
                ((0.0, 0.0), (1000.0, 0.0)),
                ((500.0, 600.0), (500.0, 1000.0)),
                (200.0, 200.0),
                (450.0, 450.0),
                rails,
            ),
            (
                "corrected_axis_too_short",
                ((-100.0, 0.0), (100.0, 0.0)),
                ((50.0, 0.0), (50.0, 100.0)),
                (0.0, 0.0),
                (50.0, 50.0),
                (
                    ((-100.0, -80.0), (200.0, 220.0)),
                    ((-80.0, -100.0), (220.0, 200.0)),
                ),
            ),
        )
        for name, waler_line, strut_line, start, end, boundary_lines in cases:
            with self.subTest(name=name):
                waler, strut = self._corner_refinement_members(
                    waler_line,
                    strut_line,
                )
                corner = self._corner_refinement_candidate(
                    start,
                    end,
                    "parallel_edges_midline",
                    boundary_lines=boundary_lines,
                )
                before = (
                    corner.start,
                    corner.end,
                    corner.recognition_method,
                    corner.recognized_axis,
                    corner.reference_point,
                )

                messages = _refine_corner_brace_axis_intersections_legacy(
                    {
                        "waler": (waler,),
                        "strut": (strut,),
                        "corner_brace": (corner,),
                    },
                    GeometryTolerances(),
                )

                self.assertEqual(
                    (
                        corner.start,
                        corner.end,
                        corner.recognition_method,
                        corner.recognized_axis,
                        corner.reference_point,
                    ),
                    before,
                )
                self.assertEqual(
                    [message.code for message in messages],
                    ["CORNER_BRACE_CONNECTION_POINT_FAILED"],
                )
                self.assertEqual(messages[0].source_handles, ("H-CORNER",))

    def test_reliable_corner_axis_preserves_reverse_endpoint_selection(self):
        waler, strut = self._corner_refinement_members(
            ((0.0, 0.0), (1000.0, 0.0)),
            ((500.0, 0.0), (500.0, 1000.0)),
        )
        corner = self._corner_refinement_candidate(
            (450.0, 450.0),
            (200.0, 200.0),
            "parallel_edges_midline",
            boundary_lines=(
                ((200.0, 200.0), (450.0, 450.0)),
                ((240.0, 160.0), (490.0, 410.0)),
            ),
        )

        messages = _refine_corner_brace_axis_intersections_legacy(
            {"waler": (waler,), "strut": (strut,), "corner_brace": (corner,)},
            GeometryTolerances(),
        )

        self.assertEqual(messages, [])
        self.assertEqual(corner.recognition_method, "brace_centerline_intersections")
        self.assertEqual((corner.start, corner.end), ((40.0, 0.0), (500.0, 460.0)))

    def test_h_section_column_uses_section_center_for_strut_association(self):
        doc = self.new_doc()
        doc.layers.add("COLUMN")
        model = doc.modelspace()
        add_waler_face(model, (0, 0), (1000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, 1000), (1000, 1000), offset=(0, 350), dxfattribs={'layer': 'WALER'})
        model.add_line((200, 0), (200, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((800, 0), (800, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})
        model.add_lwpolyline(
            [
                (740, 280),
                (860, 280),
                (860, 320),
                (820, 320),
                (820, 480),
                (860, 480),
                (860, 520),
                (740, 520),
                (740, 480),
                (780, 480),
                (780, 320),
                (740, 320),
            ],
            close=True,
            dxfattribs={"layer": "COLUMN"},
        )
        self.counter += 1
        path = Path(self.temp_dir.name) / f"h_section_column_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "BRACE": "brace",
                "COLUMN": "column",
            },
        )

        column = result.columns[0]
        self.assertEqual(column.recognition_method, "column_section_centroid")
        self.assertAlmostEqual(column.reference_point[0], 800.0)
        self.assertAlmostEqual(column.reference_point[1], 400.0)
        self.assertEqual(column.associated_strut_id, "S2")
        self.assertAlmostEqual(column.association_station, 400.0)
        self.assertEqual(result.struts[1].associated_columns, ("C1",))
        self.assertEqual(result.struts[1].column_positions, (400.0,))

        localized = apply_coordinate_system(
            result,
            CoordinateSystem("local", 100.0, 200.0),
        )
        self.assertEqual(localized.columns[0].world_reference_point, (800.0, 400.0))
        self.assertEqual(localized.columns[0].reference_point, (700.0, 200.0))
        self.assertEqual(localized.columns[0].local_reference_point, (700.0, 200.0))

    def test_component_outside_strut_effective_length_blocks_import(self):
        doc = self.new_doc()
        doc.layers.add("COLUMN")
        model = doc.modelspace()
        add_waler_face(model, (0, 0), (1000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, 1000), (1000, 1000), offset=(0, 350), dxfattribs={'layer': 'WALER'})
        model.add_line((500, 0), (500, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})
        model.add_line((440, 1300), (560, 1300), dxfattribs={"layer": "COLUMN"})
        self.counter += 1
        path = Path(self.temp_dir.name) / f"unassociated_{self.counter}.dxf"
        doc.saveas(path)

        result = import_dxf(
            path,
            layer_roles={
                "WALER": "waler",
                "STRUT": "strut",
                "BRACE": "brace",
                "COLUMN": "column",
            },
        )
        self.assertFalse(result.can_import)
        self.assertEqual(result.columns[0].associated_strut_id, "")
        self.assertTrue(
            any(message.code == "COLUMN_NOT_ASSOCIATED" for message in result.messages)
        )

    def test_column_association_allows_section_aware_500_mm_offset(self):
        strut = Strut(
            id="S1",
            start=(0.0, 0.0),
            end=(0.0, 1000.0),
            source_layer="STRUT",
            source_handles=("S",),
            source_entity_types=("LINE",),
            recognition_method="existing_centerline",
            centerline_computed=False,
            source_width=350.0,
            from_waler="W1",
            to_waler="W2",
            confidence=1.0,
        )
        column = Column(
            id="C1",
            start=(290.0, 500.0),
            end=(710.0, 500.0),
            source_layer="COLUMN",
            source_handles=("C",),
            source_entity_types=("INSERT",),
            recognition_method="column_section_centroid",
            centerline_computed=True,
            source_width=420.0,
            confidence=1.0,
            reference_point=(500.0, 500.0),
            world_reference_point=(500.0, 500.0),
        )

        associated_struts, columns, _beams, _records, messages = (
            associate_components_to_struts((strut,), (column,), ())
        )

        self.assertEqual(columns[0].associated_strut_id, "S1")
        self.assertAlmostEqual(columns[0].association_distance, 500.0)
        self.assertEqual(associated_struts[0].associated_columns, ("C1",))
        self.assertEqual(associated_struts[0].column_positions, (500.0,))
        self.assertFalse(
            any(message.code == "COLUMN_NOT_ASSOCIATED" for message in messages)
        )

    def test_rectangle_strut_with_centerline_prefers_existing_line(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_vertical_walers(model)
        block = doc.blocks.new(name="STRUT_WITH_CENTER")
        block.add_lwpolyline([(0, -20), (1000, -20), (1000, 20), (0, 20)], close=True)
        block.add_line((0, 0), (1000, 0))
        block.add_text("S")
        insert = model.add_blockref("STRUT_WITH_CENTER", (0, 500), dxfattribs={"layer": "STRUT"})
        model.add_line((0, 100), (1000, 900), dxfattribs={"layer": "BRACE"})
        result, _path = self.convert(doc)
        self.assertEqual(len(result.struts), 1)
        member = result.struts[0]
        self.assertEqual(member.recognition_method, "existing_centerline")
        self.assertFalse(member.centerline_computed)
        self.assertEqual(member.source_handles, (insert.dxf.handle,))
        self.assertIn("INSERT", member.source_entity_types)
        self.assertIn("LWPOLYLINE", member.source_entity_types)
        self.assertNotIn("TEXT", member.source_entity_types)
        self.assertEqual((member.from_waler, member.to_waler), ("W1", "W2"))

    def test_rectangle_only_strut_computes_one_centerline(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_vertical_walers(model)
        model.add_lwpolyline(
            [(0, 480), (1000, 480), (1000, 520), (0, 520)],
            close=True,
            dxfattribs={"layer": "STRUT"},
        )
        model.add_line((0, 100), (1000, 900), dxfattribs={"layer": "BRACE"})
        result, _path = self.convert(doc)
        self.assertEqual(len(result.struts), 1)
        self.assertEqual(result.struts[0].recognition_method, "closed_outline_axis")
        self.assertTrue(result.struts[0].centerline_computed)

    def test_diagonal_rectangle_brace_below_minimum_width_is_rejected(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_vertical_walers(model)
        model.add_line((0, 500), (1000, 500), dxfattribs={"layer": "STRUT"})
        outline = model.add_lwpolyline(
            self.outline_around((0, 0), (1000, 1000), 20),
            close=True,
            dxfattribs={"layer": "BRACE"},
        )
        result, _path = self.convert(doc)
        self.assertEqual(result.braces, ())
        width_messages = tuple(
            message
            for message in result.messages
            if message.code == "BRACE_BODY_WIDTH_TOO_SMALL"
        )
        self.assertEqual(len(width_messages), 1)
        self.assertEqual(width_messages[0].source_handles, (outline.dxf.handle,))
        self.assertFalse(result.can_import)

    def test_invalid_narrow_outline_does_not_merge_into_legal_centerline(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_vertical_walers(model)
        model.add_line((0, 500), (1000, 500), dxfattribs={"layer": "STRUT"})
        line = model.add_line((0, 0), (1000, 1000), dxfattribs={"layer": "BRACE"})
        outline = model.add_lwpolyline(
            self.outline_around((0, 0), (1000, 1000), 20),
            close=True,
            dxfattribs={"layer": "BRACE"},
        )
        result, _path = self.convert(doc)
        self.assertEqual(len(result.braces), 1)
        self.assertEqual(result.braces[0].recognition_method, "existing_centerline")
        self.assertEqual(result.braces[0].source_handles, (line.dxf.handle,))
        width_problem = next(
            item for item in build_problem_records(result)
            if item.code == "BRACE_BODY_WIDTH_TOO_SMALL"
        )
        self.assertEqual(width_problem.source_handles, (outline.dxf.handle,))
        self.assertNotIn("DUPLICATED_COMPONENT", {message.code for message in result.messages})

    def test_rotated_and_scaled_insert_uses_world_coordinates(self):
        doc = self.new_doc()
        model = doc.modelspace()
        angle = math.radians(30)
        start = (100.0, 200.0)
        end = (100 + 1000 * math.cos(angle), 200 + 1000 * math.sin(angle))
        normal = (-math.sin(angle), math.cos(angle))
        for point in (start, end):
            model.add_line(
                (point[0] - normal[0] * 200, point[1] - normal[1] * 200),
                (point[0] + normal[0] * 200, point[1] + normal[1] * 200),
                dxfattribs={"layer": "WALER"},
            )
        block = doc.blocks.new(name="ROTATED_STRUT")
        block.add_lwpolyline([(0, -5), (500, -5), (500, 5), (0, 5)], close=True)
        block.add_line((0, 0), (500, 0))
        insert = model.add_blockref(
            "ROTATED_STRUT",
            start,
            dxfattribs={"layer": "STRUT", "rotation": 30, "xscale": 2, "yscale": 3},
        )
        model.add_line(start, end, dxfattribs={"layer": "BRACE"})
        result, _path = self.convert(doc)
        member = result.struts[0]
        self.assertAlmostEqual(_distance(member.start, start), 0, places=5)
        self.assertAlmostEqual(_distance(member.end, end), 0, places=5)
        instance = member.block_instances[0]
        self.assertEqual(instance.block_name, "ROTATED_STRUT")
        self.assertEqual(instance.handle, insert.dxf.handle)
        self.assertEqual(instance.rotation, 30)
        self.assertEqual(instance.xscale, 2)
        self.assertEqual(instance.yscale, 3)

    def test_near_waler_endpoint_is_connected_and_snapped(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        model.add_line((500, 100), (500, 900), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 100), (900, 900), dxfattribs={"layer": "BRACE"})
        result, _path = self.convert(doc)
        self.assertEqual((result.struts[0].from_waler, result.struts[0].to_waler), ("W1", "W2"))
        self.assertEqual(result.struts[0].start[1], 0)
        self.assertEqual(result.struts[0].end[1], 1000)

    def test_unconnected_endpoint_blocks_solver_export(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        model.add_line((500, 0), (500, 500), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})
        result, _path = self.convert(doc)
        self.assertFalse(result.can_import)
        self.assertIn("STRUT_ONE_END_NOT_CONNECTED", {message.code for message in result.messages})
        connection_problem = next(
            item for item in build_problem_records(result)
            if item.code == "STRUT_ONE_END_NOT_CONNECTED"
        )
        self.assertEqual(connection_problem.component, "S1")
        self.assertEqual(connection_problem.severity, "error")
        with self.assertRaises(DXFImportError):
            result.to_project_rows()

    def test_numerically_equal_waler_relations_block_connection(self):
        doc = self.new_doc()
        model = doc.modelspace()
        add_waler_face(model, (-500, 0), (1000, 0), offset=(0, -350), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (0, -500), (0, 500), offset=(-350, 0), dxfattribs={'layer': 'WALER'})
        add_waler_face(model, (-500, 1000), (1000, 1000), offset=(0, 350), dxfattribs={'layer': 'WALER'})
        model.add_line((5, 5), (500, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})
        result, _path = self.convert(doc)
        ambiguity = next(
            message
            for message in result.messages
            if message.code == "AMBIGUOUS_WALER_CONNECTION"
            and message.role == "strut"
        )
        self.assertEqual(ambiguity.severity, "error")
        self.assertFalse(result.can_import)
        self.assertEqual(result.struts[0].from_waler, "")

    def test_summary_precedes_full_debug_and_append_ids_are_remapped(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        result, _path = self.convert(doc)
        debug = result.to_debug_dict()
        self.assertEqual(next(iter(debug)), "summary")
        self.assertTrue(debug["summary"]["can_import"])
        json.dumps(debug)
        rows = result.to_project_rows(
            {
                "walers": [{"WalerID": "W1"}],
                "struts": [{"StrutID": "S1"}],
                "braces": [{"BraceID": "B1"}],
            }
        )
        self.assertEqual([row["WalerID"] for row in rows["walers"]], ["W2", "W3"])
        self.assertEqual(rows["struts"][0]["FromWaler"], "W2")

    def test_local_coordinate_system_preserves_world_and_feeds_local_rows(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        world_result, _path = self.convert(doc)
        original_geometry = world_result.source_geometry
        local_result = apply_coordinate_system(
            world_result,
            CoordinateSystem("local", 100.0, -200.0, "user_input"),
        )
        member = local_result.struts[0]
        self.assertEqual(member.world_start, (500.0, 0.0))
        self.assertEqual(member.world_end, (500.0, 1000.0))
        self.assertEqual(member.local_start, (400.0, 200.0))
        self.assertEqual(member.local_end, (400.0, 1200.0))
        self.assertEqual(member.start, member.local_start)
        self.assertEqual(member.end, member.local_end)
        self.assertEqual(world_result.struts[0].start, (500.0, 0.0))
        self.assertEqual(local_result.source_geometry, original_geometry)
        rows = local_result.to_project_rows()
        self.assertEqual(rows["struts"][0]["StartX"], 400.0)
        self.assertEqual(rows["struts"][0]["StartY"], 200.0)
        self.assertEqual(
            local_result.to_debug_dict()["coordinate_system"],
            {
                "mode": "local",
                "origin_x": 100.0,
                "origin_y": -200.0,
                "source": "user_input",
            },
        )

    def test_project_rows_normalize_coordinates_to_one_millimetre_only_at_boundary(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        self.add_default_strut_and_brace(model)
        world_result, _path = self.convert(doc)
        local_result = apply_coordinate_system(
            world_result,
            CoordinateSystem("local", 100.4, -200.4, "selected_candidate_point"),
        )

        member = local_result.struts[0]
        self.assertAlmostEqual(member.local_start[0], 399.6)
        self.assertAlmostEqual(member.local_start[1], 200.4)
        row = local_result.to_project_rows()["struts"][0]
        self.assertEqual((row["StartX"], row["StartY"]), (400, 200))
        self.assertIsInstance(row["StartX"], int)

    def test_selected_candidate_uses_exact_world_point_as_local_origin(self):
        candidate = CandidatePoint(
            id="P01",
            component_id="W1",
            world_point=(338238.2870494365, -725295.5694823606),
            local_point=(0.0, 0.0),
            point_type="endpoint",
            label="正式起點",
        )

        coordinate_system = coordinate_system_from_candidate(candidate)

        self.assertEqual(coordinate_system.mode, "local")
        self.assertEqual(coordinate_system.source, "selected_candidate_point")
        self.assertEqual(
            (coordinate_system.origin_x, coordinate_system.origin_y),
            candidate.world_point,
        )
        self.assertEqual(coordinate_system.transform(candidate.world_point), (0.0, 0.0))

    def test_one_millimetre_normalization_rounds_half_away_from_zero(self):
        self.assertEqual(normalize_project_coordinate(10.49), 10)
        self.assertEqual(normalize_project_coordinate(10.5), 11)
        self.assertEqual(normalize_project_coordinate(-10.49), -10)
        self.assertEqual(normalize_project_coordinate(-10.5), -11)

    def test_coordinate_origin_validation_messages(self):
        with self.assertRaisesRegex(DXFImportError, "請輸入原點座標"):
            parse_coordinate_origin("", "20")
        with self.assertRaisesRegex(DXFImportError, "原點座標格式錯誤"):
            parse_coordinate_origin("not-a-number", "20")
        with self.assertRaisesRegex(DXFImportError, "原點座標格式錯誤"):
            parse_coordinate_origin("NaN", "20")
        self.assertEqual(parse_coordinate_origin("338238.287", "-725295.570"), (338238.287, -725295.57))

    def test_rectangle_centerline_supports_rotation(self):
        centerline = rectangle_centerline([(0, 0), (10, 10), (8, 12), (-2, 2)])
        self.assertIsNotNone(centerline)
        start, end = centerline
        self.assertAlmostEqual(start[0], -1)
        self.assertAlmostEqual(start[1], 1)
        self.assertAlmostEqual(end[0], 9)
        self.assertAlmostEqual(end[1], 11)

    def test_component_too_short_uses_central_tolerance_configuration(self):
        doc = self.new_doc()
        model = doc.modelspace()
        self.add_horizontal_walers(model)
        model.add_line((500, 0), (500, 1000), dxfattribs={"layer": "STRUT"})
        model.add_line((100, 0), (900, 1000), dxfattribs={"layer": "BRACE"})
        result, _path = self.convert(
            doc,
            tolerances=GeometryTolerances(minimum_component_length_mm=2000),
        )
        self.assertIn("COMPONENT_TOO_SHORT", {message.code for message in result.messages})
        self.assertFalse(result.can_import)


class _IdleQueue:
    def __init__(self):
        self.callbacks = []

    def after_idle(self, callback):
        self.callbacks.append(callback)
        return len(self.callbacks)

    def flush(self):
        while self.callbacks:
            callbacks, self.callbacks = self.callbacks, []
            for callback in callbacks:
                callback()


class _FakeTree:
    def __init__(self):
        self.rows = {}
        self._selection = ()
        self.focused = ""

    def get_children(self):
        return tuple(self.rows)

    def delete(self, *iids):
        for iid in iids:
            self.rows.pop(iid, None)
        if any(iid in self._selection for iid in iids):
            self._selection = ()

    def insert(self, _parent, _position, *, iid, values):
        self.rows[iid] = {"values": tuple(values), "tags": ()}

    def exists(self, iid):
        return iid in self.rows

    def selection(self):
        return self._selection

    def selection_set(self, iid):
        self._selection = (iid,)

    def focus(self, iid):
        self.focused = iid

    def see(self, _iid):
        return None

    def item(self, iid, **options):
        self.rows[iid].update(options)

    def tag_configure(self, _tag, **_options):
        return None


class _FakeCanvas:
    def __init__(self):
        self.next_id = 1
        self.items = {}

    def _create(self, kind, coordinates, options):
        item_id = self.next_id
        self.next_id += 1
        self.items[item_id] = {
            "kind": kind,
            "coordinates": tuple(coordinates),
            "tags": tuple(options.get("tags", ())),
            **options,
        }
        return item_id

    def create_line(self, *coordinates, **options):
        return self._create("line", coordinates, options)

    def create_oval(self, *coordinates, **options):
        return self._create("oval", coordinates, options)

    def create_text(self, *coordinates, **options):
        return self._create("text", coordinates, options)

    def create_rectangle(self, *coordinates, **options):
        return self._create("rectangle", coordinates, options)

    def delete(self, target):
        if target == "all":
            self.items.clear()
            return
        for item_id in tuple(self.items):
            if target in self.items[item_id]["tags"]:
                del self.items[item_id]

    def find_all(self):
        return tuple(self.items)

    def itemconfigure(self, target, **options):
        if isinstance(target, int):
            targets = (target,) if target in self.items else ()
        else:
            targets = tuple(
                item_id
                for item_id, item in self.items.items()
                if target in item["tags"]
            )
        for item_id in targets:
            self.items[item_id].update(options)

    def gettags(self, item_id):
        return self.items[item_id]["tags"]


class DXFSelectionArchitectureTests(unittest.TestCase):
    def test_hidden_source_layer_keeps_only_focused_geometry_rendered(self):
        canvas = _FakeCanvas()
        scene = PreviewScene()
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.result = SimpleNamespace(
            coordinate_system=CoordinateSystem(),
            excluded_sources=(),
        )
        dialog.review_items = ()
        dialog.canvas = canvas
        dialog.preview_renderer = PreviewRenderer(canvas, scene)
        dialog.preview_scene = scene
        dialog.preview_viewport = CADViewport(
            view_bounds=(-10.0, 20.0, -10.0, 20.0),
            canvas_width=100.0,
            canvas_height=100.0,
        )
        dialog.focus_handles = {"FOCUS"}
        dialog.show_source_var = SimpleNamespace(get=lambda: False)
        dialog.show_auxiliary_var = SimpleNamespace(get=lambda: True)

        dialog._draw_source_geometry_layer(
            (
                SourceGeometry(
                    "beam",
                    "FOCUS",
                    ((0.0, 0.0), (10.0, 0.0)),
                    False,
                ),
                SourceGeometry(
                    "beam",
                    "HIDDEN",
                    ((0.0, 5.0), (10.0, 5.0)),
                    False,
                ),
            )
        )
        dialog._update_source_layer_visibility()

        focused = canvas.items[scene.source_handle_items["FOCUS"][0]]
        hidden = canvas.items[scene.source_handle_items["HIDDEN"][0]]
        self.assertEqual(focused["fill"], "#1565c0")
        self.assertEqual(focused["state"], "normal")
        self.assertEqual(hidden["state"], "hidden")

    def test_error_column_uses_red_cross_and_label_without_status_ring(self):
        class StrictCanvas(_FakeCanvas):
            def create_oval(self, *coordinates, **options):
                self.assert_no_internal_options(options)
                return super().create_oval(*coordinates, **options)

            @staticmethod
            def assert_no_internal_options(options):
                if "component_id" in options:
                    raise AssertionError(
                        "component_id must not be forwarded as a Tk oval option"
                    )

        column = Column(
            id="C30",
            start=(-10.0, 0.0),
            end=(10.0, 0.0),
            source_layer="s",
            source_handles=("HANDLE_C30",),
            source_entity_types=("INSERT",),
            recognition_method="block_reference",
            centerline_computed=True,
            source_width=20.0,
            confidence=1.0,
        )
        canvas = StrictCanvas()
        scene = PreviewScene()
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.result = SimpleNamespace(
            walers=(),
            struts=(),
            braces=(),
            columns=(column,),
            beams=(),
            corner_braces=(),
        )
        dialog.problem_records = (
            SimpleNamespace(severity="error", member_ids=(column.id,)),
        )
        # Preview issue levels now come from the Review item presentation
        # category (which also carries the newer "pending" level).
        dialog.review_items = (
            SimpleNamespace(
                status="recognized",
                member_id=column.id,
                presentation_category="error",
            ),
        )
        dialog.focus_member_ids = set()
        dialog.canvas_member_hit_lines = []
        dialog.preview_viewport = CADViewport(
            view_bounds=(-50.0, 50.0, -50.0, 50.0),
            canvas_width=200.0,
            canvas_height=200.0,
        )
        dialog.preview_renderer = PreviewRenderer(canvas, scene)

        dialog._draw_engineering_members()

        labels = {
            item.get("text")
            for item in canvas.items.values()
            if item["kind"] == "text"
        }
        self.assertIn(column.id, labels)
        column_items = [
            canvas.items[item_id]
            for item_id in scene.component_items[column.id]
        ]
        self.assertEqual(len(column_items), 3)
        self.assertNotIn("oval", {item["kind"] for item in column_items})
        self.assertEqual(
            {item.get("fill") for item in column_items},
            {"#d32f2f"},
        )
        self.assertEqual(
            dialog.canvas_member_hit_lines,
            [(column.id, (92.0, 100.0), (108.0, 100.0))],
        )

    def test_step3_selection_updates_step4_immediately_for_every_member_group(self):
        class Variable:
            def __init__(self, value=False):
                self.value = value

            def get(self):
                return self.value

            def set(self, value):
                self.value = value

        class Controller:
            def __init__(self):
                self.selected_ids = []

            def select_component(self, member_id, source):
                self.selected_ids.append((member_id, source))
                return True

        member_ids = ("W1", "S1", "B1", "C1", "BM1", "CB1")
        tree = _FakeTree()
        controller = Controller()
        panel_updates = []
        render_requests = []
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog._updating_member_tree = False
        dialog.member_tree = tree
        dialog.member_tree_selection = SimpleNamespace(syncing=False)
        dialog.member_by_tree_iid = {
            f"member_{member_id}": member_id for member_id in member_ids
        }
        dialog.selected_problem = None
        dialog.focus_member_ids = set()
        dialog.focus_handles = set()
        dialog.selected_only_var = Variable(False)
        dialog.selection_controller = controller
        dialog.candidate_action_status_var = Variable("")
        dialog.preview_viewport = CADViewport()
        dialog.preview_fit_all = True
        dialog.render_scheduler = SimpleNamespace(request=render_requests.append)
        dialog.review_workflow = SimpleNamespace(
            review_item_for_member=lambda _member_id: None,
        )
        dialog._update_selected_member_panel = lambda: panel_updates.append(
            controller.selected_ids[-1][0]
        )

        for member_id in member_ids:
            tree._selection = (f"member_{member_id}",)
            dialog._on_member_selected()

        self.assertEqual(
            controller.selected_ids,
            [(member_id, "component_tree") for member_id in member_ids],
        )
        self.assertEqual(panel_updates, list(member_ids))
        self.assertEqual(
            render_requests,
            [RenderDirty.FULL_SCENE] * len(member_ids),
        )

    def test_source_text_uses_local_origin_and_auxiliary_visibility_layer(self):
        canvas = _FakeCanvas()
        scene = PreviewScene()
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.result = SimpleNamespace(
            coordinate_system=CoordinateSystem("local", 100.0, 200.0)
        )
        dialog.preview_renderer = PreviewRenderer(canvas, scene)
        dialog.preview_viewport = CADViewport(
            view_bounds=(-10.0, 10.0, -10.0, 10.0),
            canvas_width=200.0,
            canvas_height=200.0,
        )

        dialog._draw_source_text_layer(
            (
                SourceText(
                    "auxiliary",
                    "TEXT_HANDLE",
                    "Axis A",
                    (100.0, 200.0),
                    1.0,
                    0.0,
                    "AUXILIARY",
                    "TEXT",
                ),
            )
        )

        self.assertEqual(len(canvas.items), 1)
        item = next(iter(canvas.items.values()))
        self.assertEqual(item["coordinates"], (100.0, 100.0))
        self.assertEqual(
            item["tags"],
            ("auxiliary_geometry", "preview_role_auxiliary"),
        )
        self.assertEqual(scene.auxiliary_geometry_items, [1])
        self.assertEqual(scene.source_handle_items["TEXT_HANDLE"], [1])

    def test_form_wheel_direction_supports_windows_and_linux_events(self):
        self.assertEqual(
            DXFImportDialog._form_wheel_units(SimpleNamespace(delta=120)),
            -1,
        )
        self.assertEqual(
            DXFImportDialog._form_wheel_units(SimpleNamespace(delta=-120)),
            1,
        )
        self.assertEqual(
            DXFImportDialog._form_wheel_units(SimpleNamespace(num=4, delta=0)),
            -1,
        )
        self.assertEqual(
            DXFImportDialog._form_wheel_units(SimpleNamespace(num=5, delta=0)),
            1,
        )

    def test_form_scroll_routing_detects_inner_widget_boundaries(self):
        class Scrollable:
            def __init__(self, first, last):
                self.view = first, last

            def yview(self):
                return self.view

        at_top = Scrollable(0.0, 0.4)
        in_middle = Scrollable(0.3, 0.7)
        at_bottom = Scrollable(0.6, 1.0)

        self.assertFalse(DXFImportDialog._widget_can_scroll(at_top, -1))
        self.assertTrue(DXFImportDialog._widget_can_scroll(at_top, 1))
        self.assertTrue(DXFImportDialog._widget_can_scroll(in_middle, -1))
        self.assertTrue(DXFImportDialog._widget_can_scroll(in_middle, 1))
        self.assertTrue(DXFImportDialog._widget_can_scroll(at_bottom, -1))
        self.assertFalse(DXFImportDialog._widget_can_scroll(at_bottom, 1))

    def test_review_detail_mousewheel_scrolls_only_inside_detail_content(self):
        class Scrollable:
            def __init__(self, first, last):
                self.view = first, last
                self.scroll_calls = []

            def yview(self):
                return self.view

            def yview_scroll(self, units, mode):
                self.scroll_calls.append((units, mode))

        class DetailWidget:
            def __init__(self, master, widget_class="TLabel"):
                self.master = master
                self.widget_class = widget_class

            def winfo_class(self):
                return self.widget_class

        content = SimpleNamespace(master=None)
        label = DetailWidget(content)
        canvas = Scrollable(0.2, 0.8)
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_detail_content = content
        dialog.review_detail_canvas = canvas

        result = dialog._on_review_detail_mousewheel(
            SimpleNamespace(widget=label, delta=-120, num=0)
        )

        self.assertEqual(result, "break")
        self.assertEqual(canvas.scroll_calls, [(1, "units")])

    def test_review_detail_mousewheel_leaves_tree_scrolling_independent(self):
        class Scrollable:
            def __init__(self):
                self.scroll_calls = []

            def yview(self):
                return (0.2, 0.8)

            def yview_scroll(self, units, mode):
                self.scroll_calls.append((units, mode))

        class TreeWidget:
            def __init__(self, master):
                self.master = master

            def winfo_class(self):
                return "Treeview"

        content = SimpleNamespace(master=None)
        tree = TreeWidget(content)
        canvas = Scrollable()
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_detail_content = content
        dialog.review_detail_canvas = canvas

        result = dialog._on_review_detail_mousewheel(
            SimpleNamespace(widget=tree, delta=-120, num=0)
        )

        self.assertIsNone(result)
        self.assertEqual(canvas.scroll_calls, [])

    def test_review_detail_mousewheel_ignores_widgets_outside_detail(self):
        class Scrollable:
            def __init__(self):
                self.scroll_calls = []

            def yview(self):
                return (0.2, 0.8)

            def yview_scroll(self, units, mode):
                self.scroll_calls.append((units, mode))

        content = SimpleNamespace(master=None)
        outside = SimpleNamespace(master=None)
        canvas = Scrollable()
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_detail_content = content
        dialog.review_detail_canvas = canvas

        result = dialog._on_review_detail_mousewheel(
            SimpleNamespace(widget=outside, delta=-120, num=0)
        )

        self.assertIsNone(result)
        self.assertEqual(canvas.scroll_calls, [])

    @staticmethod
    def candidate(identifier, x, y, recommended_for=()):
        return CandidatePoint(
            identifier,
            (float(x), float(y)),
            (float(x), float(y)),
            "test_point",
            identifier,
            recommended_for=tuple(recommended_for),
            point_types=("test_point",),
        )

    def make_controller(self):
        points = (
            self.candidate("P01", 0, 0, ("start",)),
            self.candidate("P02", 10, 0, ("end",)),
            self.candidate("P03", 2, 0),
        )
        member = SimpleNamespace(
            id="S1",
            candidate_points=points,
            selected_start_point_id="P01",
            selected_end_point_id="P02",
            recommended_start_point_id="P01",
            recommended_end_point_id="P02",
            selection_source="auto",
            start=(0.0, 0.0),
            end=(10.0, 0.0),
        )
        store = CandidatePointStore(0.1)
        store.register_component(member.id, points)
        state = SelectionState()
        dirty = []
        controller = SelectionController(
            state,
            store,
            lambda identifier: member if identifier == member.id else None,
            dirty.append,
        )
        return member, store, state, dirty, controller

    def test_selection_state_is_idempotent_and_records_source(self):
        _member, _store, state, dirty, controller = self.make_controller()
        self.assertTrue(controller.select_component("S1", "canvas"))
        revision = state.revision
        self.assertEqual(state.selection_source, "canvas")
        self.assertFalse(controller.select_component("S1", "component_tree"))
        self.assertEqual(state.revision, revision)
        dirty.clear()
        self.assertTrue(controller.select_candidate_point("P03", "canvas"))
        self.assertEqual(state.selected_candidate_point_id, "P03")
        self.assertEqual(state.selected_candidate_source, "canvas")
        self.assertEqual(state.pending_start_point_id, "P01")
        self.assertEqual(state.pending_end_point_id, "P02")
        self.assertFalse(dirty[-1] & RenderDirty.FULL_SCENE)
        self.assertFalse(dirty[-1] & RenderDirty.COMPONENT_LAYER)
        self.assertFalse(dirty[-1] & RenderDirty.CANDIDATE_LAYER)
        revision = state.revision
        self.assertFalse(controller.select_candidate_point("P03", "candidate_tree"))
        self.assertEqual(state.revision, revision)
        self.assertEqual(state.selected_candidate_source, "candidate_tree")
        controller.set_hovered_candidate("P02")
        self.assertEqual(state.selected_candidate_source, "candidate_tree")

    def test_hover_pending_and_formal_selection_are_separate(self):
        member, _store, state, _dirty, controller = self.make_controller()
        controller.select_component("S1", "programmatic")
        controller.set_hovered_candidate("P03")
        self.assertEqual(state.hovered_candidate_point_id, "P03")
        self.assertEqual(state.selected_start_point_id, "P01")
        self.assertEqual(state.pending_start_point_id, "P01")
        self.assertEqual(member.start, (0.0, 0.0))
        controller.begin_pick_start()
        controller.select_candidate_point("P03", "candidate_tree")
        self.assertEqual(state.pending_start_point_id, "P03")
        self.assertEqual(state.selected_start_point_id, "P01")
        self.assertEqual(member.start, (0.0, 0.0))
        controller.cancel_pending()
        self.assertEqual(state.pending_start_point_id, "P01")
        controller.swap_pending_points()
        self.assertEqual(
            (state.pending_start_point_id, state.pending_end_point_id),
            ("P02", "P01"),
        )
        controller.restore_recommended_points()
        self.assertEqual(
            (state.pending_start_point_id, state.pending_end_point_id),
            ("P01", "P02"),
        )
        self.assertEqual(
            (state.selected_start_point_id, state.selected_end_point_id),
            ("P01", "P02"),
        )

    def test_candidate_tree_selection_is_incremental_and_generation_guarded(self):
        _member, store, state, _dirty, controller = self.make_controller()
        controller.select_component("S1", "programmatic")
        queue = _IdleQueue()
        tree = _FakeTree()
        adapter = CandidateTreeAdapter(tree, queue.after_idle)
        adapter.rebuild(
            "S1",
            store.component_points("S1"),
            lambda point: (point.id, point.label),
        )
        self.assertEqual(adapter.rebuild_count, 1)
        self.assertTrue(adapter.sync_selection("P03"))
        self.assertTrue(adapter.syncing)
        self.assertEqual(adapter.point_id_for_iid(tree.selection()[0]), "P03")
        queue.flush()
        self.assertFalse(adapter.syncing)
        adapter.update_row("P03", ("P03", "updated"))
        adapter.set_hover("P03")
        adapter.set_hover("")
        self.assertEqual(adapter.rebuild_count, 1)
        self.assertFalse(adapter.sync_selection("P03"))

    def test_render_scheduler_coalesces_and_preserves_reentrant_updates(self):
        queue = _IdleQueue()
        rendered = []
        scheduler = None

        def render(dirty):
            rendered.append(dirty)
            if len(rendered) == 1:
                scheduler.request(RenderDirty.HOVER)

        scheduler = RenderScheduler(queue.after_idle, render)
        scheduler.request(RenderDirty.CANDIDATE_SELECTION)
        scheduler.request(RenderDirty.TEMP_LINE)
        self.assertEqual(len(queue.callbacks), 1)
        queue.flush()
        self.assertEqual(len(rendered), 2)
        self.assertTrue(rendered[0] & RenderDirty.CANDIDATE_SELECTION)
        self.assertTrue(rendered[0] & RenderDirty.TEMP_LINE)
        self.assertEqual(rendered[1], RenderDirty.HOVER)

    def test_preview_layer_delete_preserves_unrelated_item_ids(self):
        canvas = _FakeCanvas()
        scene = PreviewScene()
        renderer = PreviewRenderer(canvas, scene)
        source_id = renderer.create_line(
            "source_geometry", 0, 0, 10, 0, source_handle="H1"
        )
        member_id = renderer.create_line(
            "engineering_members", 0, 0, 0, 10, component_id="S1"
        )
        candidate_id = renderer.create_oval(
            "candidate_overlay",
            0,
            0,
            5,
            5,
            candidate_point_id="P01",
        )
        renderer.delete_layer("candidate_overlay")
        self.assertIn(source_id, canvas.items)
        self.assertIn(member_id, canvas.items)
        self.assertNotIn(candidate_id, canvas.items)
        self.assertEqual(scene.source_handle_items["H1"], [source_id])
        self.assertEqual(scene.component_items["S1"], [member_id])
        self.assertNotIn("P01", scene.candidate_point_items)


def _distance(first, second):
    return math.hypot(first[0] - second[0], first[1] - second[1])


if __name__ == "__main__":
    unittest.main()
    apply_coordinate_system,
