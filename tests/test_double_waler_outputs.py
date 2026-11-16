from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

import ezdxf
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest, SaveProjectRequest
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus, ProjectPersistenceError, ProjectSerializer
from bracing_optimizer.infrastructure.excel_result_export import ExcelResultExporter
from bracing_optimizer.infrastructure.dxf_result_export import export_results_to_dxf, ExportCoordinateSystem, DXFExportMode, APP_ID
from main import SupportInputApp
from tests.test_double_waler_results import pair_candidate


class DoubleWalerOutputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.data, candidate = pair_candidate()
        self.results = ProjectResultModel().stage_single_waler_result(candidate, self.data.walers,
                                                                     project_data=self.data).project_results
        self.results.refresh_history_projection(self.data)
        self.app = SupportInputApp.__new__(SupportInputApp)
        self.app.project_data = self.data
        self.app._project_results = self.results

    def test_material_summary_excel_and_dxf_count_six_physical_steel_pieces_and_two_own_gaps(self):
        details = self.results.collect_visible_material_details()
        self.assertEqual(len(details), 6)
        self.assertEqual({row.member_id for row in details}, {"W1", "W2"})
        usage = self.results.collect_visible_material_usage()
        self.assertEqual(sum(usage.values()), 6)
        summary = ProjectResultModel.build_material_summary(usage, lambda *args: 99, unlimited_quantity=99)
        excel = ExcelResultExporter().export(self.folder / "pair.xlsx", details, summary, project_name="pair")
        self.assertEqual((excel.detail_row_count, excel.material_quantity), (6, 6))
        plans = self.app._visible_dxf_export_plans()
        self.assertEqual(len(plans), 2)
        self.assertEqual(sorted(plan.gap for plan in plans), [0., 5.])
        report = export_results_to_dxf(self.folder / "pair.dxf", plans, self.data.walers, (), (),
                                      ExportCoordinateSystem("world"), export_mode=DXFExportMode.RESULT_ONLY)
        self.assertEqual(report.result_waler_count, 2)
        document = ezdxf.readfile(report.output_path)
        dimensions = [(tuple(tag.value for tag in entity.get_xdata(APP_ID)), entity)
                      for entity in document.modelspace().query("DIMENSION")]
        steel = [(tags, entity) for tags, entity in dimensions if entity.get_measurement() in (6000., 8000.)]
        self.assertEqual(len(steel), 6)
        self.assertEqual({round(entity.dxf.defpoint2.y) for tags, entity in steel}, {0, 414})

    def test_preview_and_png_keep_three_segments_at_each_own_location_and_partner_tail_gap(self):
        figure = Figure(figsize=(8, 3))
        FigureCanvasAgg(figure)
        axes = figure.add_subplot()
        axes.set_xlim(-100., 20200.)
        axes.set_ylim(-500., 1000.)
        surface = SimpleNamespace(ax=axes, disposed=False)
        for item in self.results.result_items.values():
            self.app._draw_single_waler_solution_overlay(item["result"], surface=surface)
        steel = [line for line in axes.lines if line.get_linewidth() == 6.]
        self.assertEqual(len(steel), 6)
        self.assertEqual({tuple(line.get_ydata()) for line in steel}, {(0., 0.), (414., 414.)})
        gaps = [line for line in axes.lines if line.get_linestyle() == "--"]
        self.assertEqual(len(gaps), 1)
        self.assertEqual(tuple(gaps[0].get_xdata()), (20000., 20005.))
        figure.savefig(self.folder / "pair.png")
        self.assertGreater((self.folder / "pair.png").stat().st_size, 1000)

    def test_schema_six_result_format_one_roundtrip_without_dxf_keeps_both_plans_links_and_selection(self):
        service = ProjectService()
        payload = service.build_project_payload(BuildProjectPayloadRequest("pair", self.data, self.results,
            DxfWorkflowStatus.NONE, None, None))
        self.assertEqual((payload["schema_version"], payload["result"]["format_version"]), (6, 1))
        path = self.folder / "pair.json"
        service.save_project(SaveProjectRequest(path, payload, None, None, None, None, True))
        before = path.read_bytes()
        loaded = service.load_project(path)
        current = loaded.hydrated_project
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(current.project_data.walers, self.data.walers)
        self.assertEqual(current.project_data.member_elevations, self.data.member_elevations)
        self.assertEqual(current.project_results.plan_records, self.results.plan_records)
        self.assertEqual(current.project_results.selected_plan_ids, self.results.selected_plan_ids)
        current.project_results.refresh_history_projection(current.project_data)
        self.assertEqual(sorted(item["result"]["selected_plan"]["gap"] for item in current.project_results.result_items.values()), [0, 5])
        bad = deepcopy(payload)
        bad["input_data"]["walers"][0]["SharedLayoutGroup"] = True
        with self.assertRaises(ProjectPersistenceError):
            service.save_project(SaveProjectRequest(path, bad, path, None, None, None, True))
        self.assertEqual(path.read_bytes(), before)
        for version in (4, 5):
            bad = deepcopy(payload)
            bad["schema_version"] = version
            bad["input_data"]["walers"][0].pop("SharedLayoutGroup")
            with self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.prepare_for_load(bad)


if __name__ == "__main__":
    unittest.main()
