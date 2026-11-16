from __future__ import annotations

import copy
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from dxf_import.models import DXFImportError
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.review_recovery import match_critical_members
from dxf_import.review_recovery_planner import ReviewRecoveryPlanner
from dxf_import.source_exclusion import source_file_fingerprint
from dxf_import.waler_identity import waler_subject_identity
from dxf_import.waler_split_state import WalerSplitState
from dxf_import.waler_split_persistence import validate_waler_split_references
from tests.waler_split_fixtures import open_split_workflow, write_split_dxf
from tests.test_dxf_waler_contact_adjustment import _result as contact_result
from tests.test_dxf_member_elevations import workflow
from dxf_import.elevation_context import ElevationContext


class WalerSplitLifecycleTests(unittest.TestCase):
    def test_adjusted_baselines_replay_once_and_siblings_keep_own_dimensions(self):
        session = open_split_workflow(self.path)
        dimensions = dict(original_backfill_mm=0, adopted_backfill_mm=100,
                          original_waler_width_mm=350, adopted_waler_width_mm=350)
        session.apply_waler_contact_adjustment("W1", **dimensions)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        first, second = session.world_result.walers[:2]
        self.assertEqual((first.start[0], second.start[0]), (100, 100))
        session.apply_waler_contact_adjustment(first.id, **{**dimensions, "adopted_waler_width_mm": 400})
        saved = session.serialize_review_state()
        resumed = DXFReviewWorkflow(session.importer, self.path, initial_state=saved, resume_review=True)
        resumed.recognize(session.layer_roles)
        self.assertEqual([w.start[0] for w in resumed.world_result.walers[:2]], [150, 100])
        reviews = {review.waler_id: review for review in resumed.world_result.waler_contact_reviews}
        self.assertEqual(reviews[resumed.world_result.walers[0].id].adopted_waler_width_mm, 400)
        self.assertEqual(reviews[resumed.world_result.walers[1].id].adopted_waler_width_mm, 350)
        self.assertFalse(any(message.code == "WALER_CONTACT_BASELINE_CHANGED" for message in resumed.world_result.messages))
        self.assertTrue(any(message.code == "ACTIVE_WALER_CUT_INVALID" for message in resumed.world_result.messages))

    def test_manual_formal_child_edit_targets_only_one_subject(self):
        session = open_split_workflow(self.path)
        session.world_result = replace(session.world_result, walers=tuple(replace(waler,
            engineering_line_authority="manual_repair", selection_source="cad_manual") if waler.id == "W1" else waler
            for waler in session.world_result.walers))
        session._rebuild_derived_state()
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        first, second = session.world_result.walers[:2]
        session.set_material_spec(second.id, "H450")
        before_review = next(review for review in session.world_result.waler_contact_reviews if review.waler_id == second.id)
        start, end, _ = session.add_cad_candidate_line(first.id, first.start, first.end)
        plan = session.plan_waler_engineering_line_repair(first.id, start, end, "cad_manual")
        session.commit_waler_engineering_line_repair(plan)
        sibling = next(w for w in session.world_result.walers if w.id == second.id)
        self.assertEqual(sibling.material_spec, "H450")
        self.assertEqual(sibling.split_subject, second.split_subject)
        self.assertEqual(next(review for review in session.world_result.waler_contact_reviews if review.waler_id == second.id), before_review)
        self.assertTrue(session.world_result.can_import, session.world_result.messages)

    def test_corner_offsets_and_formal_brace_map_to_current_child_then_cancel(self):
        session = workflow(replace(contact_result(), source_fingerprint="FP", elevation_context=ElevationContext(fresh=True)))
        facts = session.waler_split_baseline("W1")
        self.assertTrue(facts.required_corners)
        self.assertTrue(any(point.constraint_sources for point in facts.forbidden_points))
        self.assertIn(4500., [point.reference.station_mm for point in facts.forbidden_points])
        with self.assertRaises(DXFImportError):
            session.plan_waler_split("W1", 4600)
        session.commit_waler_split(session.plan_waler_split("W1", 7000))
        self.assertTrue(session.world_result.corner_brace_connections)
        self.assertTrue(session.world_result.braces[0].has_formal_connection)
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertEqual(len(session.world_result.walers), 2)
        self.assertEqual(len(session.world_result.corner_brace_connections), 1)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "split.dxf"
        write_split_dxf(self.path)

    def test_real_dxf_each_usage_split_resume_raw_source_unchanged(self):
        raw = self.path.read_bytes()
        for usage in ("waler", "waler_secondary"):
            with self.subTest(usage=usage):
                session = open_split_workflow(self.path, usage=usage)
                untouched = session.world_result.walers[1]
                session.commit_waler_split(session.plan_waler_split("W1", 4000))
                self.assertEqual(session.world_result.walers[-1], untouched)
                self.assertTrue(session.world_result.can_import, session.world_result.messages)
                saved = json.loads(json.dumps(session.serialize_review_state()))
                resumed = DXFReviewWorkflow(session.importer, self.path, initial_state=saved, resume_review=True)
                resumed.recognize(session.layer_roles)
                self.assertEqual([waler_subject_identity(w) for w in resumed.world_result.walers],
                                 [waler_subject_identity(w) for w in session.world_result.walers])
                self.assertTrue(resumed.world_result.can_import, resumed.world_result.messages)
                self.assertEqual(self.path.read_bytes(), raw)

    def test_root_atomic_pending_exclusion_single_recognition_and_restore(self):
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        children = [item for item in session.review_items if item.split_subject is not None]
        first, second = children
        saved_keys = {waler_subject_identity(w) for w in session.world_result.walers}
        session.mark_source_exclusion(first)
        session.mark_source_exclusion(second)
        self.assertEqual(len(session.pending_source_exclusion_draft.sources), 1)
        self.assertTrue(session.pending_source_exclusion_contains(second))
        snapshot = session.snapshot
        with self.assertRaises(DXFImportError):
            session.plan_waler_split(first.member_id, 500)
        with self.assertRaises(DXFImportError):
            session.plan_cancel_last_waler_split()
        self.assertEqual(session.snapshot, snapshot)
        with patch.object(session.importer, "convert", wraps=session.importer.convert) as convert:
            plan = session.plan_pending_source_exclusions()
            session.commit_source_exclusion_plan(plan)
            self.assertEqual(convert.call_count, 1)
        self.assertTrue(all(w.split_subject is None for w in session.world_result.walers))
        self.assertEqual(session.waler_splits.operations[-1].status, "dormant")
        excluded = next(item for item in session.review_items if item.status == "excluded")
        restore, restoring, _identity = session.plan_source_exclusion_for_item(excluded)
        self.assertTrue(restoring)
        session.commit_source_exclusion_plan(restore)
        self.assertEqual({waler_subject_identity(w) for w in session.world_result.walers}, saved_keys)

    def test_usage_change_during_exclusion_quarantines_without_borrowing_old_height_or_duplicate_parent(self):
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        child = next(item for item in session.review_items if item.split_subject is not None)
        session.mark_source_exclusion(child)
        session.commit_source_exclusion_plan(session.plan_pending_source_exclusions())
        session.recognize({"WALER": "waler_secondary", "STRUT": "strut"})
        self.assertEqual(session.waler_splits.operations[-1].status, "requires_review")
        validate_waler_split_references(session.serialize_review_state())
        excluded = next(item for item in session.review_items if item.status == "excluded")
        plan, _, _ = session.plan_source_exclusion_for_item(excluded)
        session.commit_source_exclusion_plan(plan)
        self.assertFalse(any(member.split_subject is not None for member in session.world_result.walers))
        before = tuple(session.world_result.walers)
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertEqual(tuple(session.world_result.walers), before)
        self.assertEqual(len({member.source_handles for member in session.world_result.walers}), len(session.world_result.walers))

    def test_recursive_station_is_current_child_not_ancestor(self):
        write_split_dxf(self.path, length=20000, support_stations=(12000, 13000))
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 8000))
        rear = session.world_result.walers[1]
        facts = session.waler_split_baseline(rear.id)
        self.assertIn(4000, [point.reference.station_mm for point in facts.forbidden_points])
        with self.assertRaises(DXFImportError):
            session.plan_waler_split(rear.id, 4100)

    def test_invalid_cut_can_be_cancelled_without_resurrecting_invalid_connection(self):
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        front = session.world_result.walers[0]
        session.set_member_elevation("waler", front.id, "-1")
        self.assertFalse(session.world_result.can_import)
        self.assertFalse(session.world_result.struts[0].from_waler)
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertFalse(session.world_result.struts[0].from_waler)
        self.assertFalse(session.waler_splits.operations)

    def test_later_valid_support_edit_into_clearance_blocks_complete_but_cancel_preserves_edit(self):
        write_split_dxf(self.path, support_stations=(2000,))
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        start, end, _ = session.add_cad_candidate_line("S1", (0., 1850.), (10000., 0.))
        session.apply_candidate_change("S1", start, end, "cad_manual")
        self.assertTrue(any(message.code == "ACTIVE_WALER_CUT_INVALID" for message in session.world_result.messages))
        self.assertFalse(session.world_result.can_import)
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertEqual(session.world_result.struts[0].start, (0., 1850.))
        self.assertTrue(session.world_result.struts[0].from_waler)
        self.assertFalse(any(message.code == "ACTIVE_WALER_CUT_INVALID" for message in session.world_result.messages))

    def test_dormant_cancel_preserves_exclusion_and_frozen_root_manual_input(self):
        session = open_split_workflow(self.path)
        session.set_material_spec("W1", "H400")
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        child = next(item for item in session.review_items if item.split_subject is not None)
        session.mark_source_exclusion(child)
        session.commit_source_exclusion_plan(session.plan_pending_source_exclusions())
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertTrue(session.excluded_sources)
        self.assertFalse(session.waler_splits.operations)
        excluded = next(item for item in session.review_items if item.status == "excluded")
        plan, _, _ = session.plan_source_exclusion_for_item(excluded)
        session.commit_source_exclusion_plan(plan)
        restored = next(w for w in session.world_result.walers if w.source_handles == ("31",))
        self.assertEqual(restored.material_spec, "H400")

    def test_post_split_disappearance_and_new_forbidden_point_cannot_erase_pre_protection(self):
        write_split_dxf(self.path, support_stations=(2000,))
        session = open_split_workflow(self.path)
        from dxf_import.waler_split_relations import rebuild_split_relations
        for change in ("lost", "new_point"):
            baseline = session.world_result
            def altered(*args, **kwargs):
                stage, transfers = rebuild_split_relations(*args, **kwargs)
                strut = stage.struts[0]
                changed = replace(strut, from_waler="") if change == "lost" else replace(strut, from_brace_to_waler_end_len=1900)
                return replace(stage, struts=(changed,)), transfers
            with self.subTest(change=change), patch("dxf_import.waler_split_transaction.rebuild_split_relations", side_effect=altered):
                with self.assertRaises(DXFImportError):
                    session.plan_waler_split("W1", 4000)
            self.assertIs(session.world_result, baseline)

    def test_pre_split_gate_rejection_does_not_call_child_factory_or_terminal_rebuild(self):
        session = open_split_workflow(self.path)
        with patch("dxf_import.waler_split_transaction.create_split_children") as children, patch(
            "dxf_import.waler_split_transaction.rebuild_split_relations") as rebuild:
            with self.assertRaises(DXFImportError):
                session.plan_waler_split("W1", 2100)
            children.assert_not_called()
            rebuild.assert_not_called()

    def test_root_critical_match_once_for_three_leaves_and_no_candidate_reuse(self):
        session = open_split_workflow(self.path)
        baseline = session.world_result
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        session.commit_waler_split(session.plan_waler_split(session.world_result.walers[1].id, 1000))
        saved = session.serialize_review_state()
        matching = match_critical_members(saved, baseline, geometry_tolerance_mm=1., ambiguity_tolerance_mm=.01)
        self.assertTrue(matching.compatible, matching)
        self.assertEqual(len([match for match in matching.matches if match.role == "waler"]), 2)
        self.assertEqual(len({(m.role, m.candidate_index) for m in matching.matches}), len(matching.matches))

    def test_global_history_undo_preserves_later_edits_to_other_root(self):
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        first = session.world_result.walers[0]
        session.set_material_spec("W2", "H450")
        session.commit_waler_split(session.plan_waler_split("W2", 4000))
        session.set_material_spec(first.id, "H400")
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertEqual(next(w for w in session.world_result.walers if w.id == first.id).material_spec, "H400")
        self.assertEqual(next(w for w in session.world_result.walers if w.source_handles == ("32",)).material_spec, "H450")
        self.assertEqual(len(session.waler_splits.operations), 1)

    def test_geometry_only_root_recovery_disables_intent_and_retains_original_fingerprint(self):
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        saved = session.serialize_review_state()
        fingerprint = session.importer.source_fingerprint
        write_split_dxf(self.path, prefix_count=1)
        # The candidate has no restored elevation authority and therefore uses
        # provisional rectangle axes. Keep every ordinary critical Waler within
        # this test's existing matching tolerance as required by the scenario.
        planner = ReviewRecoveryPlanner(geometry_tolerance_mm=250., ambiguity_tolerance_mm=.01)
        recovery = planner.plan(self.path, source_file_fingerprint(self.path), saved, "BASE")
        self.assertIsNotNone(recovery.plan, recovery.detail_lines)
        splits = WalerSplitState.from_dict(recovery.plan.stage.recovered_state["waler_splits"])
        self.assertEqual(splits.operations[0].status, "disabled")
        self.assertEqual(splits.operations[0].source_fingerprint, fingerprint)
        self.assertFalse(any(w.split_subject is not None for w in recovery.plan.stage.world_result.walers))

    def test_failed_replay_retains_intent_and_hides_failed_parent_until_safe_cancel(self):
        write_split_dxf(self.path, support_stations=(2000,))
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        start, end, _ = session.add_cad_candidate_line("S1", (0., 1850.), (10000., 0.))
        session.apply_candidate_change("S1", start, end, "cad_manual")
        resumed = DXFReviewWorkflow(session.importer, self.path, initial_state=session.serialize_review_state(), resume_review=True)
        resumed.recognize(session.layer_roles)
        self.assertEqual(resumed.waler_splits.operations[-1].status, "requires_review")
        self.assertFalse(any(w.source_handles == ("31",) for w in resumed.world_result.walers))
        self.assertFalse(resumed.world_result.can_import)
        resumed.commit_cancel_last_waler_split(resumed.plan_cancel_last_waler_split())
        self.assertFalse(resumed.waler_splits.operations)
        self.assertTrue(any(w.source_handles == ("31",) for w in resumed.world_result.walers))
        self.assertFalse(any(message.code.startswith("WALER_SPLIT_") for message in resumed.world_result.messages))
        self.assertFalse(resumed.world_result.struts[0].from_waler)

    def test_changed_content_quarantines_old_intent_and_cancel_never_activates_children(self):
        session = open_split_workflow(self.path)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        session.set_material_spec(session.world_result.walers[0].id, "H400")
        saved = session.serialize_review_state()
        import ezdxf
        document = ezdxf.readfile(self.path)
        document.modelspace().add_text("new revision")
        document.saveas(self.path)
        planner = ReviewRecoveryPlanner(geometry_tolerance_mm=1., ambiguity_tolerance_mm=.01)
        recovery = planner.plan(self.path, source_file_fingerprint(self.path), saved, "BASE")
        self.assertIsNotNone(recovery.plan, recovery.detail_lines)
        state = recovery.plan.stage.copy_recovered_state()
        split_state = WalerSplitState.from_dict(state["waler_splits"])
        self.assertEqual(split_state.operations[0].status, "requires_review")
        self.assertFalse(any(w.split_subject is not None for w in recovery.plan.stage.world_result.walers))
        self.assertFalse(any(w.material_spec == "H400" for w in recovery.plan.stage.world_result.walers))
        from dxf_import.importer import DXFImporter
        resumed = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_state=state, resume_review=True)
        resumed.recognize(session.layer_roles)
        before = tuple(resumed.world_result.walers)
        resumed.commit_cancel_last_waler_split(resumed.plan_cancel_last_waler_split())
        self.assertEqual(tuple(resumed.world_result.walers), before)
        self.assertFalse(resumed.waler_splits.operations)


if __name__ == "__main__":
    unittest.main()
