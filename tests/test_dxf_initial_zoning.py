"""Legacy/raw ingestion remains manual; only fresh v2 Review initializes zones."""
import copy
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch
from types import SimpleNamespace
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_service import ApplyDxfReviewRequest, ProjectService
from bracing_optimizer.application.solver_input_builder import SolverInputBuildError, SupportInputBuilder
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
from dxf_import.models import DXFImportResult, DoubleSupportCandidate, Strut, Waler


def waler(identifier, start, end):
    return Waler(
        id=identifier,
        start=start,
        end=end,
        source_layer="WALER",
        source_handles=(f"H-{identifier}",),
        source_entity_types=("LINE",),
        recognition_method="existing_centerline",
        centerline_computed=False,
        source_width=350,
        confidence=1.0,
    )


def strut(identifier, y, *, start_x=0, end_x=10000, walers=("WL", "WR")):
    return Strut(
        id=identifier,
        start=(start_x, y),
        end=(end_x, y),
        source_layer="STRUT",
        source_handles=(f"H-{identifier}",),
        source_entity_types=("LINE",),
        recognition_method="existing_centerline",
        centerline_computed=False,
        source_width=350,
        from_waler=walers[0],
        to_waler=walers[1],
        confidence=1.0,
    )


def result(*, walers, struts, candidates=()):
    return DXFImportResult(
        source_path="reviewed.dxf",
        layer_names=("WALER", "STRUT"),
        selected_layers={"waler": ("WALER",), "strut": ("STRUT",)},
        layer_info=(),
        walers=tuple(walers),
        struts=tuple(struts),
        braces=(),
        entity_debug=(),
        messages=(),
        source_entity_counts={"waler": len(walers), "strut": len(struts)},
        double_support_candidates=tuple(candidates),
    )



class ManualZoningIngressTests(unittest.TestCase):
    def test_v2_review_initializes_while_legacy_and_v1_remain_unassigned(self):
        import tempfile
        from pathlib import Path
        from dxf_import.importer import DXFImporter
        from dxf_import.review_workflow import DXFReviewWorkflow
        from tests.test_dxf_initial_design_settings import two_level_source
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'modes.dxf'
            roles = two_level_source(path)
            # Legacy historically initializes all elevations at zero. Use a
            # single Waler layer to avoid a true same-plane duplicate blocker.
            roles['SECONDARY'] = 'ignore'
            for enabled, version in ((False, 1), (True, 1), (True, 2)):
                with self.subTest(enabled=enabled, version=version):
                    session = DXFReviewWorkflow(DXFImporter(path).read(), path,
                        support_design_enabled=enabled, support_design_version=version)
                    session.recognize(roles)
                    self.assertEqual(len(session.result.struts), 1)
                    if version == 2:
                        entries = [e for e in session.support_design_entries() if e.role == 'strut']
                        self.assertTrue(entries[0].zone_id)
                    elif enabled:
                        self.assertFalse(session.support_design_state.assignments)
                    self.assert_unassigned(session.result)  # Raw rows never gain a second zoning authority.

    def test_only_formally_accepted_shared_pairs_become_initial_units(self):
        from dxf_import.initial_support_zoning import support_units_from_result
        for status, count in (('eligible', 1), ('pending_waler', 2)):
            source = self.source(candidates=(self.candidate(status),))
            before = copy.deepcopy(source)
            units = support_units_from_result(source)
            self.assertEqual(len(units), count)
            self.assertEqual(source, before)
            if count == 1:
                self.assertEqual(units[0].member_ids, ('S1', 'S2'))
                self.assertEqual(units[0].position.y, 500.)

    def source(self, struts=None, candidates=()):
        return result(walers=(waler("WL",(0,-1000),(0,2000)),waler("WR",(10000,-1000),(10000,2000))),
                      struts=struts or (strut("S1",0),strut("S2",1000)),candidates=candidates)

    def assert_unassigned(self,source):
        before=copy.deepcopy(source)
        rows=source.to_project_rows()["struts"]
        self.assertEqual([row["Zoning"] for row in rows],[""]*len(source.struts))
        self.assertEqual(source,before)
        for row in rows:
            self.assertEqual(row["RequiredJoints"],[{"position":None,"jack_side":"any"}]*3)
        return rows

    def stage(self,source,mode="replace",current=None):
        return ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
            current_project_data=current or ProjectDataModel(),current_workflow_status=DxfWorkflowStatus.REVIEW,
            import_mode=mode,review_result=source))

    def test_continuous_waler_chains_do_not_assign_zoning(self):
        self.assert_unassigned(self.source())

    def test_different_waler_pairs_do_not_assign_zoning(self):
        self.assert_unassigned(self.source((strut("S1",0),strut("S2",1000,walers=("", "")))))

    def test_order_endpoint_reversal_and_large_gap_do_not_assign_zoning(self):
        first=strut("S1",0);second=strut("S2",100000)
        reverse=replace(second,start=second.end,end=second.start,world_start=second.end,world_end=second.start)
        self.assert_unassigned(self.source((reverse,first)))

    def test_length_mismatch_middle_support_does_not_create_groups(self):
        self.assert_unassigned(self.source((strut("S1",0),strut("S2",500,end_x=12000),strut("S3",1000))))

    def test_missing_topology_does_not_use_spatial_fallback(self):
        self.assert_unassigned(self.source((strut("S1",0,walers=("","")),strut("S2",1000,walers=("","")))))

    def test_conflicting_topology_does_not_create_grouping_diagnostics(self):
        source=self.source((strut("S1",0),strut("S2",1000,walers=("UNKNOWN","OTHER"))))
        self.assert_unassigned(source)
        self.assertEqual(source.messages,())

    def candidate(self,status="eligible"):
        return DoubleSupportCandidate(id="D1",first_strut_id="S1",second_strut_id="S2",centerline_spacing=1000,
            angle_difference_deg=0,overlap_ratio=1,length_difference=0,confidence=1,accepted=status=="eligible",
            qualification_status=status)

    def test_accepted_shared_layout_is_kept_but_zoning_is_blank(self):
        rows=self.assert_unassigned(self.source(candidates=(self.candidate(),)))
        self.assertTrue(rows[0]["SharedLayoutGroup"])
        self.assertEqual(rows[0]["SharedLayoutGroup"],rows[1]["SharedLayoutGroup"])
        self.assertEqual(rows[0]["FromWaler"],rows[1]["FromWaler"])

    def test_pending_shared_is_not_promoted(self):
        rows=self.assert_unassigned(self.source(candidates=(self.candidate("pending_waler"),)))
        self.assertTrue(all(not row["SharedLayoutGroup"] for row in rows))

    def test_retired_initial_zoning_field_and_entrypoint(self):
        source=self.source()
        self.assertFalse(hasattr(source,"with_initial_zoning"))
        self.assertNotIn("initial_zoning",Strut.__dataclass_fields__)
        object.__setattr__(source.struts[0],"initial_zoning","DXF-Z99")
        self.assert_unassigned(source)

    def test_replace_staging_keeps_current_state_and_new_rows_blank(self):
        current=ProjectDataModel(struts=[{"StrutID":"OLD","Zoning":"DESIGN"}]);before=current.to_case_data()
        staged=self.stage(self.source(),current=current)
        self.assertEqual(current.to_case_data(),before)
        self.assertEqual([row["Zoning"] for row in staged.project_data.struts],["",""])
        self.assertEqual([row["Zoning"] for row in staged.imported_rows["struts"]],["",""])

    def test_append_preserves_design_membership_and_uses_no_auto_name(self):
        current=ProjectDataModel(struts=[{"StrutID":"OLD","Zoning":"DXF-Z1"}]);before=current.to_case_data()
        staged=self.stage(self.source(),"append",current)
        self.assertEqual(current.to_case_data(),before)
        self.assertEqual([row["Zoning"] for row in staged.project_data.struts],["DXF-Z1","",""])
        staged.project_data.struts[1]["RequiredJoints"][0]["position"]=3000
        self.assertIsNone(staged.project_data.struts[2]["RequiredJoints"][0]["position"])

    def test_project_boundary_never_calls_a_stale_grouping_hook(self):
        source=self.source()
        object.__setattr__(source,"with_initial_zoning",Mock(side_effect=AssertionError("retired")))
        self.stage(source)
        source.with_initial_zoning.assert_not_called()

    def test_review_state_is_still_required(self):
        with self.assertRaises(ValueError):
            ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(current_project_data=ProjectDataModel(),
                current_workflow_status=DxfWorkflowStatus.NONE,import_mode="replace",review_result=self.source()))

    def test_main_unassigned_supports_show_guidance_without_opening_dialog(self):
        from main import SupportInputApp
        app=SimpleNamespace(_complete_engineering_edits_before_solver=lambda:True,
            _check_calculation_basics=lambda:True,validate_data=lambda:True,struts=[{"Zoning":""}],show_result=Mock())
        with patch("main.ZoningSelectionDialog") as dialog:
            SupportInputApp._open_support_solver(app)
        dialog.assert_not_called()
        app.show_result.assert_called_once()

    def test_shared_internal_length_constraint_is_not_removed_by_import(self):
        source=self.source((strut("S1",0),strut("S2",1000,end_x=10100)),(self.candidate(),))
        source=replace(source,walers=(source.walers[0],replace(source.walers[1],
            start=(9900,-1000),end=(10200,2000))))
        staged=self.stage(source)
        from tests.elevation_fixtures import set_test_elevations
        set_test_elevations(staged.project_data)
        for row in staged.project_data.struts:row["Zoning"]="DESIGN"
        with self.assertRaises(SolverInputBuildError) as caught:
            SupportInputBuilder().build_zone(staged.project_data,"DESIGN")
        self.assertIn("ZONING_LENGTH_OUT_OF_TOLERANCE",[issue.code for issue in caught.exception.geometry_issues])
