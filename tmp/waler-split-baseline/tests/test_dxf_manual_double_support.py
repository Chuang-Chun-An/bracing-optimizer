from __future__ import annotations

from dataclasses import asdict, replace
import math
import unittest
import json
from types import SimpleNamespace
from unittest.mock import patch

from dxf_import.elevation_context import ElevationContext
from dxf_import.models import (
    DoubleSupportSetting, DXFImportResult, ManualDoubleSupportPair, Strut, Waler,
    DXFImportError, GeometryTolerances,
    Beam, Column,
    StrutTerminalTopology,
    ExcludedSource,
)
from dxf_import.support_pairing import (
    assess_manual_double_support_pair, detect_double_support_candidates,
    double_support_occupation,
    rebuild_double_support_projection, manual_double_support_from_review_state,
    serialize_manual_double_support,
)
from dxf_import.review_workflow import DXFReviewWorkflow


def strut(identifier: str, y: float, *, angle: float = 0., length: float = 10000.) -> Strut:
    radians = math.radians(angle)
    return Strut(
        identifier, (0., y), (length*math.cos(radians), y+length*math.sin(radians)),
        "STRUT", ("H"+identifier,), ("LINE",), "existing_centerline", False,
        350., "W1", "W2", 1.,
    )


def drawing(*members: Strut) -> DXFImportResult:
    from dxf_import.waler_loose_line_recognition import waler_loose_policy_signature
    walers = tuple(Waler(
        identifier, (x, -2000.), (x, 5000.), "WALER", ("H"+identifier,),
        ("LINE",), "existing_centerline", False, 350., 1.,
    ) for identifier, x in (("W1", 0.), ("W2", 10000.)))
    return DXFImportResult(
        "manual.dxf", ("STRUT", "WALER"), {"strut": ("STRUT",), "waler": ("WALER",)},
        (), walers, tuple(members), (), (), (), {"strut": len(members)},
        elevation_context=ElevationContext(fresh=True),
        waler_loose_geometry_policy=waler_loose_policy_signature(),
        waler_loose_geometry_tolerances=GeometryTolerances(),
    )


def pair(first: str = "S1", second: str = "S2") -> ManualDoubleSupportPair:
    return ManualDoubleSupportPair(("H"+first,), ("H"+second,))


class ManualPairAssessmentTests(unittest.TestCase):
    def test_definition_is_unordered_normalized_and_has_no_acceptance(self):
        definition = ManualDoubleSupportPair((" hs2 ", "HS2"), ("hs1",))
        self.assertEqual(definition, pair())
        self.assertEqual(set(asdict(definition)), {"first_source_handles", "second_source_handles"})
        for handles in (((), ("HS2",)), (("HS1",), ("hs1",)), (("",), ("HS2",))):
            with self.subTest(handles=handles), self.assertRaises(ValueError):
                ManualDoubleSupportPair(*handles)

    def test_spacing_outside_auto_can_be_configured_without_mutation(self):
        result = drawing(strut("S1", 0.), strut("S2", 1280.))
        assessment = assess_manual_double_support_pair(result, pair())
        self.assertTrue(assessment.valid, assessment.reasons)
        self.assertEqual(assessment.measurement.centerline_spacing, 1280.)
        self.assertTrue(assessment.reminders)
        self.assertEqual(detect_double_support_candidates(result.struts), ())
        self.assertEqual(result.double_support_candidates, ())
        self.assertFalse(assessment.measurement.is_formally_accepted)

    def test_auto_angle_is_not_the_formal_angle_limit(self):
        for angle, valid in ((3., True), (5., True), (5.01, False)):
            with self.subTest(angle=angle):
                result = drawing(strut("S1", 0.), strut("S2", 1000., angle=angle))
                assessment = assess_manual_double_support_pair(result, pair())
                self.assertEqual(assessment.valid, valid, assessment.reasons)
                self.assertTrue(assessment.reminders)

    def test_formal_length_boundary_not_auto_250_mm(self):
        for difference, valid in ((5., True), (5.1, False), (250., False)):
            with self.subTest(difference=difference):
                result = drawing(strut("S1", 0.), strut("S2", 1000., length=10000.+difference))
                assessment = assess_manual_double_support_pair(result, pair())
                self.assertEqual(assessment.valid, valid, assessment.reasons)

    def test_same_exact_walers_in_opposite_axis_directions(self):
        second = strut("S2", 1000.)
        second = replace(second, start=second.end, end=second.start,
                         world_start=second.end, world_end=second.start,
                         from_waler="W2", to_waler="W1")
        assessment = assess_manual_double_support_pair(drawing(strut("S1", 0.), second), pair())
        self.assertTrue(assessment.valid, assessment.reasons)

    def test_missing_and_ambiguous_sources_are_not_guessed(self):
        first, second = strut("S1", 0.), strut("S2", 1000.)
        for result in (drawing(first), drawing(first, second, replace(second, id="S3"))):
            with self.subTest(result=result):
                assessment = assess_manual_double_support_pair(result, pair())
                self.assertFalse(assessment.valid)
                self.assertIsNone(assessment.measurement)

    def test_missing_elevations_and_one_mm_difference_block(self):
        first, second = strut("S1", 0.), strut("S2", 1000.)
        for context in (None, ElevationContext(), ElevationContext(
            fresh=True, session_values=(), unavailable_subjects=frozenset({"strut:HS2"}),
        )):
            result = replace(drawing(first, second), elevation_context=context)
            assessment = assess_manual_double_support_pair(result, pair())
            self.assertFalse(assessment.valid, assessment)
        class DifferentPlane:
            def compatible(self, left_role, left, right_role, right):
                return left.id == right.id
        self.assertFalse(assess_manual_double_support_pair(
            replace(drawing(first, second), elevation_context=DifferentPlane()), pair(),
        ).valid)

    def test_unreliable_zero_or_nonfinite_axes_block(self):
        first, second = strut("S1", 0.), strut("S2", 1000.)
        for invalid in (replace(second, source_axis_supported=False),
                        strut("S2", 1000., length=0.),
                        replace(second, world_end=(float("nan"), 1000.))):
            with self.subTest(invalid=invalid):
                self.assertFalse(assess_manual_double_support_pair(drawing(first, invalid), pair()).valid)

    def test_exact_waler_identity_and_missing_endpoint_block(self):
        first, second = strut("S1", 0.), strut("S2", 1000.)
        for invalid in (replace(second, to_waler="W3"), replace(second, from_waler="")):
            with self.subTest(invalid=invalid):
                self.assertFalse(assess_manual_double_support_pair(drawing(first, invalid), pair()).valid)
        contradictory = replace(second, terminal_topology_authoritative=True, terminal_topology=(
            StrutTerminalTopology("start", ("UNRELATED",)), StrutTerminalTopology("end", ("HW2",))))
        self.assertFalse(assess_manual_double_support_pair(drawing(first, contradictory), pair()).valid)

    def test_formal_setting_occupation_includes_invalid_manual_reservation(self):
        for origin, valid in (("auto", True), ("manual", True), ("manual", False)):
            setting = DoubleSupportSetting(pair(), "S1", "S2", origin, valid, ("高程不同",) if not valid else ())
            occupied = double_support_occupation((setting,))
            assessment = assess_manual_double_support_pair(
                drawing(strut("S1", 0.), strut("S3", 1280.)), pair("S1", "S3"), occupied=occupied,
            )
            self.assertFalse(assessment.valid)
            self.assertIn("S2", "；".join(assessment.reasons))
            self.assertIn("原配對", "；".join(assessment.reasons))

    def test_orphan_does_not_invent_current_member_occupation(self):
        setting = DoubleSupportSetting(pair(), "S1", "", "manual", False, ("來源缺失",))
        self.assertEqual(set(double_support_occupation((setting,))), {("HS1",)})


def workflow(result: DXFImportResult) -> DXFReviewWorkflow:
    return DXFReviewWorkflow(SimpleNamespace(
        source_fingerprint=result.source_fingerprint, layer_names=result.layer_names,
        tolerances=GeometryTolerances(),
    ), result.source_path, initial_world_result=result)


class ManualPairLifecycleTests(unittest.TestCase):
    def test_manual_associations_rows_summary_and_application_share_one_active_pair(self):
        from tests.test_dxf_elevation_relations import auxiliary
        from tests.test_double_support import dxf_column
        from dxf_import.candidate_points import rebuild_component_associations
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.application.project_service import ApplyDxfReviewRequest, ProjectService
        from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
        first, second = strut("S1", 0.), strut("S2", 1280.)
        second = replace(second, start=second.end, end=second.start,
                         world_start=second.end, world_end=second.start, from_waler="W2", to_waler="W1")
        result = replace(drawing(first, second), manual_double_support_pairs=(pair(),),
            columns=(dxf_column("C1", (3000., 640.), source_width=1600.),),
            beams=(auxiliary(Beam, "B1", (2000., -1000.), (5000., 3000.)),))
        result = rebuild_component_associations(result)
        self.assertEqual([member.column_positions for member in result.struts], [(3000.,), (7000.,)])
        rows = result.to_project_rows()["struts"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(result.summary()["double_support_groups"], 1)
        self.assertEqual(rows[0]["SharedLayoutGroup"], rows[1]["SharedLayoutGroup"])
        self.assertTrue(rows[0]["SharedLayoutGroup"])
        self.assertEqual([row["FromWaler"] for row in rows], ["W1", "W1"])
        self.assertNotEqual(rows[0]["BeamPositions"], rows[1]["BeamPositions"])
        self.assertEqual([row["Zoning"] for row in rows], ["", ""])
        review = workflow(result)
        staged = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
            ProjectDataModel(), DxfWorkflowStatus.REVIEW, "replace", review.world_result,
            review.serialize_review_state()))
        self.assertEqual(len(staged.imported_rows["struts"]), 2)
        self.assertEqual(staged.dxf_import_state["manual_double_support_pairs"]["format_version"], 1)
        invalid = rebuild_component_associations(replace(result, struts=(first, replace(second, source_axis_supported=False))))
        self.assertEqual(invalid.summary()["double_support_groups"], 0)
        self.assertFalse(invalid.can_import)
        with self.assertRaises(DXFImportError):
            invalid.to_project_rows()

    def test_endpoint_rebuild_reassesses_definition_without_losing_it(self):
        from dxf_import.candidate_points import add_cad_candidate_points, apply_candidate_point_selection
        result = rebuild_double_support_projection(replace(drawing(strut("S1", 0.), strut("S2", 1280.)),
            manual_double_support_pairs=(pair(),)))
        result, start_id, end_id = add_cad_candidate_points(result, "S2", (0., 1280.), (10300., 1280.))
        changed = apply_candidate_point_selection(result, "S2", start_id, end_id)
        self.assertEqual(changed.manual_double_support_pairs, (pair(),))
        self.assertFalse(changed.double_support_settings[0].valid)
        result, start_id, end_id = add_cad_candidate_points(changed, "S2", (0., 1280.), (10000., 1280.))
        repaired = apply_candidate_point_selection(result, "S2", start_id, end_id)
        self.assertTrue(repaired.double_support_settings[0].valid, repaired.double_support_settings[0].reasons)

    def test_waler_contact_rebuild_keeps_and_reassesses_immutable_manual_context(self):
        from dxf_import.waler_contact_adjustment import initialize_waler_contact_review, apply_waler_contact_adjustment
        result = rebuild_double_support_projection(replace(drawing(strut("S1", 0.), strut("S2", 1280.)),
            manual_double_support_pairs=(pair(),)))
        result = initialize_waler_contact_review(result)
        changed = apply_waler_contact_adjustment(result, "W1", original_backfill_mm=0., adopted_backfill_mm=2.,
            original_waler_width_mm=350., adopted_waler_width_mm=350.)
        self.assertEqual(changed.manual_double_support_pairs, (pair(),))
        self.assertTrue(changed.double_support_settings[0].valid)
        self.assertNotEqual(result.struts[0].world_start, changed.struts[0].world_start)

    def test_waler_engineering_line_rebuild_retains_manual_definition_and_current_outcome(self):
        from tests.test_dxf_waler_engineering_line_repair import _connected_fixture, _adopt
        fixture = _connected_fixture()
        second = replace(fixture.struts[0], id="S2", source_handles=("SECOND",),
                         start=(600., 0.), end=(600., 1000.), world_start=(600., 0.), world_end=(600., 1000.))
        definition = ManualDoubleSupportPair(fixture.struts[0].source_handles, second.source_handles)
        fixture = replace(fixture, struts=(*fixture.struts, second), manual_double_support_pairs=(definition,),
                          elevation_context=ElevationContext(fresh=True))
        staged = rebuild_double_support_projection(fixture)
        self.assertFalse(staged.double_support_settings[0].valid)
        repaired = _adopt(staged)
        self.assertEqual(repaired.manual_double_support_pairs, (definition,))
        self.assertTrue(repaired.double_support_settings[0].valid, repaired.double_support_settings[0].reasons)

    def test_source_exclusion_restore_and_recognition_keep_the_same_pair_intent(self):
        original = drawing(strut("S1", 0.), strut("S2", 1280.), strut("S3", -1000.))
        review = workflow(original)
        draft = review.remove_double_support_from_draft(review.double_support_settings_draft(), pair("S1", "S3"), origin="auto")
        review.commit_double_support_settings(review.add_double_support_to_draft(draft, pair()))
        def convert(**kwargs):
            excluded = tuple(kwargs["excluded_sources"])
            return replace(original, struts=tuple(member for member in original.struts
                if not any(item.source_handles == member.source_handles for item in excluded)),
                excluded_sources=excluded, elevation_context=kwargs["elevation_context"])
        review.importer.convert = convert
        excluded = review.plan_source_exclusion_change((ExcludedSource("strut", ("HS2",)),))
        review.commit_source_exclusion_plan(excluded)
        self.assertEqual(review.manual_double_support_data.definitions, (pair(),))
        self.assertFalse(review.world_result.double_support_settings[0].valid)
        self.assertFalse(review.world_result.can_import)
        restored = review.plan_source_exclusion_change(())
        review.commit_source_exclusion_plan(restored)
        self.assertTrue(review.world_result.double_support_settings[0].valid,
                        review.world_result.double_support_settings[0].reasons)

    def test_auto_formal_length_gate_recovers_without_becoming_rejected(self):
        result = drawing(strut("S1", 0.), strut("S2", 1000., length=10010.))
        result = rebuild_double_support_projection(result)
        self.assertTrue(result.double_support_candidate_graph)
        self.assertFalse(result.double_support_settings)
        fixed = rebuild_double_support_projection(replace(result, struts=(result.struts[0], strut("S2", 1000.))))
        self.assertEqual(len(fixed.double_support_settings), 1)

    def test_legacy_invalid_decision_has_problem_command_without_pending_setting(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1280.)))
        review.double_support_decisions[pair().identity] = True
        review._rebuild_derived_state()
        self.assertFalse(review.world_result.double_support_settings)
        record = next(item for item in review.problem_records if item.code == "DOUBLE_SUPPORT_LEGACY_REQUIRES_REVIEW")
        self.assertEqual(review.legacy_double_support_decisions_for_problem(record), (pair().identity,))
        review.cancel_legacy_double_support_decision(pair().identity, expected_revision=review.revision)
        self.assertFalse(any(item.code == "DOUBLE_SUPPORT_LEGACY_REQUIRES_REVIEW" for item in review.problem_records))

    def test_full_graph_ambiguity_does_not_occupy_or_block_manual_choice(self):
        result = drawing(strut("S1", 0.), strut("S2", 1000.), strut("S3", -1000.))
        result = rebuild_double_support_projection(result)
        self.assertEqual(len(result.double_support_candidate_graph), 2)
        self.assertEqual(result.double_support_settings, ())
        active = rebuild_double_support_projection(replace(result, manual_double_support_pairs=(pair(),)))
        self.assertEqual(len(active.double_support_candidate_graph), 2)
        self.assertEqual([(item.origin, item.valid) for item in active.double_support_settings], [("manual", True)])
        self.assertEqual(sum(item.is_formally_accepted for item in active.double_support_candidates), 1)
        self.assertTrue(all(message.severity == "info" for message in active.messages))

    def test_legacy_true_cannot_formalize_ambiguous_graph_and_false_cannot_block_manual(self):
        result = drawing(strut("S1", 0.), strut("S2", 1000.), strut("S3", -1000.))
        for accepted in (True, False):
            stage = rebuild_double_support_projection(replace(result,
                double_support_auto_decisions=((pair().identity, accepted),)))
            self.assertFalse(stage.double_support_settings)
            stage = rebuild_double_support_projection(replace(stage, manual_double_support_pairs=(pair(),)))
            self.assertTrue(stage.double_support_settings[0].valid)

    def test_invalid_manual_reserves_real_source_and_recovers_same_pair(self):
        original = drawing(strut("S1", 0.), strut("S2", 1280.), strut("S3", -1000.))
        stage = rebuild_double_support_projection(replace(original, manual_double_support_pairs=(pair(),)))
        missing = rebuild_double_support_projection(replace(stage, struts=(original.struts[0], original.struts[2])))
        self.assertFalse(missing.can_import)
        self.assertEqual(len(missing.double_support_settings), 1)
        self.assertFalse(missing.double_support_settings[0].valid)
        self.assertEqual(set(double_support_occupation(missing.double_support_settings)), {("HS1",)})
        self.assertFalse(any(item.is_formally_accepted for item in missing.double_support_candidates))
        restored = rebuild_double_support_projection(replace(missing, struts=original.struts))
        self.assertTrue(restored.double_support_settings[0].valid)
        self.assertTrue(restored.can_import)

    def test_source_collision_and_duplicate_occupation_have_no_winner(self):
        result = drawing(strut("S1", 0.), strut("S2", 1280.), strut("S3", -1280.))
        for definitions in ((pair(), pair("S1", "S3")), (pair(), pair())):
            stage = rebuild_double_support_projection(replace(result, manual_double_support_pairs=definitions))
            self.assertFalse(stage.can_import)
            self.assertTrue(all(not item.valid for item in stage.double_support_settings))
            self.assertFalse(any(item.is_formally_accepted for item in stage.double_support_candidates))
        collision = replace(result.struts[2], source_handles=("HS1", "EXTRA"))
        self.assertFalse(assess_manual_double_support_pair(replace(result, struts=(*result.struts[:2], collision)), pair()).valid)

    def test_draft_add_remove_noop_and_atomic_apply_revision(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1280.)))
        before, revision = review.world_result, review.revision
        draft = review.add_double_support_to_draft(review.double_support_settings_draft(), pair())
        self.assertIs(review.world_result, before)
        self.assertEqual(review.revision, revision)
        cancelled = review.remove_double_support_from_draft(draft, pair(), origin="manual")
        self.assertFalse(review.commit_double_support_settings(cancelled).changed)
        self.assertEqual(review.double_support_decisions, {})
        self.assertTrue(review.commit_double_support_settings(draft).changed)
        self.assertEqual(review.revision, revision+1)
        self.assertEqual(review.world_result.double_support_settings[0].origin, "manual")
        self.assertTrue(review.world_result.double_support_candidates[-1].is_formally_accepted)
        self.assertFalse(review.commit_double_support_settings(review.double_support_settings_draft()).changed)

    def test_existing_auto_requires_explicit_exclusion_before_partner_change(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1000.), strut("S3", -1280.)))
        draft = review.double_support_settings_draft()
        with self.assertRaisesRegex(DXFImportError, "S2"):
            review.add_double_support_to_draft(draft, pair("S1", "S3"))
        draft = review.remove_double_support_from_draft(draft, pair(), origin="auto")
        draft = review.add_double_support_to_draft(draft, pair("S1", "S3"))
        review.commit_double_support_settings(draft)
        self.assertEqual(review.manual_double_support_data.definitions, (pair("S1", "S3"),))
        self.assertIs(review.double_support_decisions[pair().identity], False)

    def test_forged_draft_cannot_steal_auto_or_overlap_manual(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1000.), strut("S3", -1280.)))
        before = review.snapshot
        forged = replace(review.double_support_settings_draft(), manual_pairs=(pair("S1", "S3"),))
        with self.assertRaises(DXFImportError):
            review.commit_double_support_settings(forged)
        self.assertEqual(review.snapshot, before)

    def test_remove_committed_manual_suppresses_auto_recreate_is_manual(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1000.)))
        draft = review.remove_double_support_from_draft(review.double_support_settings_draft(), pair(), origin="auto")
        draft = review.add_double_support_to_draft(draft, pair())
        review.commit_double_support_settings(draft)
        draft = review.remove_double_support_from_draft(review.double_support_settings_draft(), pair(), origin="manual")
        review.commit_double_support_settings(draft)
        self.assertFalse(review.world_result.double_support_settings)
        self.assertFalse(review.double_support_decisions[pair().identity])
        draft = review.add_double_support_to_draft(review.double_support_settings_draft(), pair())
        review.commit_double_support_settings(draft)
        self.assertEqual(review.world_result.double_support_settings[0].origin, "manual")

    def test_failure_and_stale_leave_all_live_state_unchanged(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1280.)))
        draft = review.add_double_support_to_draft(review.double_support_settings_draft(), pair())
        before = review.snapshot
        for hook in ("dxf_import.review_workflow.build_problem_records",
                     "dxf_import.review_workflow.build_review_items",
                     "dxf_import.review_workflow.valid_review_confirmations",
                     "dxf_import.candidate_points.associate_components_to_struts",
                     "dxf_import.review_workflow.DXFReviewWorkflow._mutation_result"):
            with self.subTest(hook=hook), patch(hook, side_effect=RuntimeError("staging failed")):
                with self.assertRaisesRegex(RuntimeError, "staging failed"):
                    review.commit_double_support_settings(draft)
            self.assertEqual(review.snapshot, before)
        review.revision += 1
        with self.assertRaisesRegex(DXFImportError, "重新開啟"):
            review.commit_double_support_settings(draft)
        self.assertFalse(review.manual_double_support_data.definitions)

    def test_saved_invalid_baseline_can_remain_while_adding_elsewhere(self):
        review = workflow(drawing(strut("S1", 0.), strut("S3", 5000.), strut("S4", 6280.)))
        review.manual_double_support_data = replace(review.manual_double_support_data, definitions=(pair(),))
        review._rebuild_derived_state()
        draft = review.add_double_support_to_draft(review.double_support_settings_draft(), pair("S3", "S4"))
        review.commit_double_support_settings(draft)
        self.assertEqual([item.valid for item in review.world_result.double_support_settings], [False, True])
        self.assertFalse(review.world_result.can_import)

    def test_member_options_are_safe_and_report_occupied_partner(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1000.), strut("S3", 4000.)))
        available, occupied = review.double_support_addition_options(review.double_support_settings_draft())
        self.assertEqual([item.id for item in available], ["S3"])
        self.assertIn("S2", occupied["S1"])

    def test_remove_and_readd_identical_baseline_is_noop_without_rejection(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1280.)))
        review.commit_double_support_settings(review.add_double_support_to_draft(review.double_support_settings_draft(), pair()))
        before = review.snapshot
        draft = review.remove_double_support_from_draft(review.double_support_settings_draft(), pair(), origin="manual")
        draft = review.add_double_support_to_draft(draft, pair())
        self.assertFalse(review.commit_double_support_settings(draft).changed)
        self.assertEqual(review.snapshot, before)
        self.assertEqual(review.double_support_decisions, {})

    def test_pending_source_exclusion_blocks_pair_draft_and_commit(self):
        from dxf_import.review_workflow import PendingSourceExclusionDraft
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1280.)))
        draft = review.add_double_support_to_draft(review.double_support_settings_draft(), pair())
        review._pending_source_exclusion_draft = PendingSourceExclusionDraft(
            review.revision, review.importer.source_fingerprint, 1, (ExcludedSource("strut", ("HS2",)),), "PENDING")
        before = review.snapshot
        with self.assertRaises(DXFImportError):
            review.commit_double_support_settings(draft)
        with self.assertRaises(DXFImportError):
            review.double_support_settings_draft()
        self.assertEqual(review.snapshot, before)

    def test_changed_fingerprint_rejects_draft_even_if_handles_and_revision_match(self):
        review = workflow(drawing(strut("S1", 0.), strut("S2", 1280.)))
        draft = review.add_double_support_to_draft(review.double_support_settings_draft(), pair())
        review.world_result = replace(review.world_result, source_fingerprint="CHANGED")
        review.importer.source_fingerprint = "CHANGED"
        before = review.snapshot
        with self.assertRaises(DXFImportError):
            review.commit_double_support_settings(draft)
        self.assertEqual(review.snapshot, before)

    def test_fully_missing_manual_pair_is_retained_and_can_be_removed(self):
        review = workflow(drawing())
        review.manual_double_support_data = replace(review.manual_double_support_data, definitions=(pair(),))
        review._rebuild_derived_state()
        setting = review.world_result.double_support_settings[0]
        self.assertEqual((setting.first_strut_id, setting.second_strut_id), ("", ""))
        self.assertFalse(setting.valid)
        self.assertEqual(double_support_occupation((setting,)), {})
        draft = review.remove_double_support_from_draft(review.double_support_settings_draft(), pair(), origin="manual")
        review.commit_double_support_settings(draft)
        self.assertEqual(review.manual_double_support_data.definitions, ())
        self.assertEqual(review.world_result.double_support_settings, ())
        self.assertIs(review.double_support_decisions[pair().identity], False)


class ManualPairPersistenceTests(unittest.TestCase):
    def test_same_fingerprint_resume_uses_source_keys_and_revalidates_renumbered_ids(self):
        result = drawing(strut("S1", 0.), strut("S2", 1280.))
        review = workflow(result)
        review.commit_double_support_settings(review.add_double_support_to_draft(review.double_support_settings_draft(), pair()))
        state = json.loads(json.dumps(review.serialize_review_state()))
        renumbered = replace(result, struts=(replace(result.struts[0], id="S9"), replace(result.struts[1], id="S7")))
        restored = DXFReviewWorkflow(review.importer, result.source_path, initial_state=state,
                                     initial_world_result=renumbered, resume_review=True)
        self.assertEqual(restored.manual_double_support_data.definitions, (pair(),))
        setting = restored.world_result.double_support_settings[0]
        self.assertEqual((setting.first_strut_id, setting.second_strut_id), ("S9", "S7"))
        self.assertTrue(setting.valid, setting.reasons)
        invalid_source = replace(renumbered, struts=(renumbered.struts[0],))
        invalid = DXFReviewWorkflow(review.importer, result.source_path, initial_state=state,
                                   initial_world_result=invalid_source, resume_review=True)
        self.assertFalse(invalid.world_result.can_import)
        self.assertEqual(invalid.serialize_review_state()["manual_double_support_pairs"], state["manual_double_support_pairs"])

    def test_v1_normalizes_and_only_serializes_definitions(self):
        block = {"format_version": 1, "pairs": [{"first_source_handles": [" hs2 "], "second_source_handles": ["hs1"]}]}
        data = manual_double_support_from_review_state({"manual_double_support_pairs": block})
        self.assertEqual(data.definitions, (pair(),))
        serialized = serialize_manual_double_support(data)
        self.assertEqual(serialized["pairs"], [asdict(pair()) | {
            "first_source_handles": ["HS1"], "second_source_handles": ["HS2"]}])
        self.assertEqual(manual_double_support_from_review_state({}).definitions, ())

    def test_unknown_and_malformed_data_roundtrip_losslessly(self):
        for block in ({"format_version": 9, "pairs": ["do not lose"]},
                      {"format_version": 1, "pairs": [None, {"first_source_handles": [], "second_source_handles": ["H"]}]},
                      {"format_version": 1, "pairs": [{"first_source_handles": ["H"], "second_source_handles": ["H"]}]}):
            with self.subTest(block=block):
                data = manual_double_support_from_review_state({"manual_double_support_pairs": block})
                self.assertTrue(data.errors)
                self.assertEqual(serialize_manual_double_support(data), block)
                result = rebuild_double_support_projection(replace(drawing(), manual_double_support_errors=data.errors))
                self.assertFalse(result.can_import)

    def test_workflow_pause_data_has_no_derived_fields_and_keeps_invalid_pair(self):
        review = workflow(drawing(strut("S1", 0.)))
        review.manual_double_support_data = replace(review.manual_double_support_data, definitions=(pair(),))
        review._rebuild_derived_state()
        state = json.loads(json.dumps(review.serialize_review_state()))
        self.assertEqual(state["manual_double_support_pairs"]["pairs"], [{
            "first_source_handles": ["HS1"], "second_source_handles": ["HS2"]}])
        self.assertEqual(state["review_state_version"], 2)
        self.assertFalse(review.world_result.can_import)
        self.assertEqual(manual_double_support_from_review_state(state).definitions, (pair(),))


if __name__ == "__main__":
    unittest.main()
