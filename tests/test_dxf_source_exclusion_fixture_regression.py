from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_repair as corner_brace_repair
from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.source_exclusion import canonical_source_identity, manual_overrides_from_review_state
from dxf_import.member_elevations import ElevationRecord, MemberElevations, elevation_identity
from tests.sample_dxf_assets import Y05_DXF_PATH, Y29_DXF_PATH
from tests.elevation_fixtures import set_review_test_planes


PROJECT_CASES = Path(__file__).resolve().parents[1] / "project_cases"
Y05_PROJECT = PROJECT_CASES / "Y05車站第一層支撐" / "project.json"
Y29_PROJECT = PROJECT_CASES / "Y29車站第一層支撐" / "project.json"


def _review_state(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))["dxf_import_state"]


def _workflow(path: Path, project_path: Path) -> DXFReviewWorkflow:
    state = _review_state(project_path)
    importer = DXFImporter(path).read()
    # This replay regression supplies the user facts for its planar fixture
    # before recognition, so missing legacy elevations do not change its IDs.
    planar = DXFReviewWorkflow(importer, path, initial_world_result=importer.convert(
        layer_roles=state["layer_classification"]))
    if planar.world_result is None:
        planar.recognize(state["layer_classification"])
    planar_state = planar.serialize_review_state(layer_roles=state["layer_classification"])
    for key in ("center_elevations", "elevation_independent_subjects"):
        state[key] = planar_state[key]
    elevations = MemberElevations(state["center_elevations"])
    for override in manual_overrides_from_review_state(state):
        if override.corner_brace_repair is not None:
            member = SimpleNamespace(source_handles=override.source_handles,
                                     repair_provenance=override.corner_brace_repair)
            identity = elevation_identity("corner_brace", member)
            elevations.records[identity] = ElevationRecord(identity, "corner_brace",
                canonical_source_identity("corner_brace", override.source_handles), "primary_support", 0)
    state["center_elevations"] = elevations.to_data()
    workflow = DXFReviewWorkflow(
        importer,
        path,
        initial_state=state,
        resume_review=True,
    )
    workflow.recognize(state["layer_classification"])
    set_review_test_planes(workflow)
    return workflow


def _candidate_store_projection(plan):
    store = plan.candidate_point_store
    return tuple(
        (identifier, store.component_points(identifier))
        for identifier in store.component_ids()
    )


def _plan_projection(plan):
    return (
        plan.excluded_sources,
        plan.world_result,
        plan.result,
        plan.problem_records,
        plan.review_items,
        dict(plan.review_confirmations),
        _candidate_store_projection(plan),
        plan.manual_replay,
        plan.effects,
    )


Y05_REPAIR_SOURCES = ("1041", "104C", "105F", "106D", "10FB", "1125", "113E", "11B4", "11E9", "FB7", "FEC")


def _repaired_by_source(world_result):
    return {
        member.source_handles: member
        for member in world_result.corner_braces
        if member.repair_provenance is not None
    }


def _assert_saved_repairs_replayed(case, world_result, replay):
    """Every saved Y05 repair is formal at its exact adopted line (F 6.1).

    Under the unified core nine of the eleven sources are recognized
    automatically and recognition renumbers members: the manual input still
    wins, a repair whose display ID changed stays pending as needs_review,
    and none is disabled or lost.
    """
    repaired = _repaired_by_source(world_result)
    case.assertEqual(set(repaired), {(handle,) for handle in Y05_REPAIR_SOURCES})
    for handles, member in repaired.items():
        provenance = member.repair_provenance
        case.assertEqual(sum(value.source_handles == handles for value in world_result.corner_braces), 1)
        case.assertEqual((member.world_start, member.world_end),
                         (provenance.adopted_world_start, provenance.adopted_world_end), handles)
        case.assertEqual(provenance.subject_key.target_kind, "unresolved")
    case.assertEqual(replay.disabled, ())
    case.assertFalse(set(replay.preserved) & set(replay.needs_review))
    case.assertEqual(len(replay.preserved) + len(replay.needs_review), len(Y05_REPAIR_SOURCES))
    renumbered = sum(member.id != member.repair_provenance.preferred_display_id
                     for member in repaired.values())
    case.assertEqual(len(replay.needs_review), renumbered)


@unittest.skipUnless(
    Y05_DXF_PATH.is_file() and Y05_PROJECT.is_file(),
    "Y05 DXF/project fixture unavailable",
)
class Y05SourceExclusionReplayRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = _workflow(Y05_DXF_PATH, Y05_PROJECT)

    def test_paired_joist_exclusion_matches_full_validation_oracle(self):
        workflow = self.workflow
        selected = next(
            item for item in workflow.review_items
            if item.display_id == "BM29" and "E91" in item.source_handles
        )

        optimized, restoring, identity = workflow.plan_source_exclusion_for_item(
            selected
        )
        with patch.object(
            corner_brace_repair,
            "_candidate_passes_existing_validation",
            side_effect=corner_brace_repair._candidate_passes_full_validation,
        ):
            canonical, canonical_restoring, canonical_identity = (
                workflow.plan_source_exclusion_for_item(selected)
            )

        self.assertFalse(restoring)
        self.assertEqual((restoring, identity), (canonical_restoring, canonical_identity))
        self.assertEqual(_plan_projection(optimized), _plan_projection(canonical))
        _assert_saved_repairs_replayed(self, optimized.world_result, optimized.manual_replay)
        self.assertEqual(
            [
                member.id
                for member in workflow.world_result.beams
                if "E91" in member.source_handles
            ],
            ["BM28", "BM29"],
        )
        self.assertFalse(
            any("E91" in member.source_handles for member in optimized.world_result.beams)
        )
        self.assertEqual(
            len(
                [
                    member
                    for member in optimized.world_result.corner_braces
                    if member.repair_provenance is not None
                ]
            ),
            11,
        )

    def test_s14_exclusion_replays_stable_references_and_same_target_entities(self):
        workflow = self.workflow
        selected = next(
            item
            for item in workflow.review_items
            if item.display_id == "S14" and "D1A" in item.source_handles
        )
        planned, restoring, identity = workflow.plan_source_exclusion_for_item(
            selected
        )
        with patch.object(
            corner_brace_repair,
            "_candidate_passes_existing_validation",
            side_effect=corner_brace_repair._candidate_passes_full_validation,
        ):
            canonical, canonical_restoring, canonical_identity = (
                workflow.plan_source_exclusion_for_item(selected)
            )

        self.assertFalse(restoring)
        self.assertEqual(identity, "strut:D1A")
        self.assertEqual(
            (restoring, identity),
            (canonical_restoring, canonical_identity),
        )
        self.assertEqual(_plan_projection(planned), _plan_projection(canonical))
        _assert_saved_repairs_replayed(self, planned.world_result, planned.manual_replay)
        self.assertEqual(dict(workflow.review_confirmations), {})
        self.assertEqual(dict(planned.review_confirmations), {})
        # The braces carried by the excluded strut (formerly CB28～CB31), by
        # identity rather than by renumbered display ID (F 6.1).
        excluded_strut_ids = {
            value.id
            for value in workflow.world_result.struts
            if canonical_source_identity("strut", value.source_handles) == identity
        }
        carried_ids = {
            value.corner_brace_id
            for value in workflow.world_result.corner_brace_connections
            if value.strut_id in excluded_strut_ids
        }
        removed_source_handles = {
            value.source_handles
            for value in workflow.world_result.corner_braces
            if value.id in carried_ids
        }
        self.assertEqual(len(removed_source_handles), 4)
        self.assertFalse(
            removed_source_handles.intersection(
                value.source_handles for value in planned.world_result.corner_braces
            )
        )

        # Saved CB66～CB70 are addressed by their stable repair source; the
        # unified core renumbers display IDs (F 6.1).
        before_corners = {
            value.source_handles[0]: value
            for value in _repaired_by_source(workflow.world_result).values()
        }
        after_corners = {
            value.source_handles[0]: value
            for value in _repaired_by_source(planned.world_result).values()
        }
        before_connections = {
            value.corner_brace_id: value
            for value in workflow.world_result.corner_brace_connections
        }
        after_connections = {
            value.corner_brace_id: value
            for value in planned.world_result.corner_brace_connections
        }
        before_walers = {value.id: value for value in workflow.world_result.walers}
        after_walers = {value.id: value for value in planned.world_result.walers}
        before_struts = {value.id: value for value in workflow.world_result.struts}
        after_struts = {value.id: value for value in planned.world_result.struts}

        expected_targets = {
            # saved CB66～CB70
            "11B4": ("W5", "W5", "waler:B29", "S5", "S5", "strut:B05"),
            "11E9": ("W6", "W6", "waler:B34", "S5", "S5", "strut:B05"),
            # The saved-state protected single LINE subjects C72 / CA2 now
            # remain source errors without W* numbers. Exact targets are kept.
            "113E": ("W11", "W11", "waler:1647", "S21", "S20", "strut:D74"),
            "1125": ("W11", "W11", "waler:1647", "S20", "S19", "strut:D4B"),
            "10FB": ("W11", "W11", "waler:1647", "S19", "S18", "strut:D34"),
        }
        expected_references = {
            "11B4": ("11D0",),
            "11E9": ("1205",),
            "113E": ("113F",),
            "1125": ("1126",),
            "10FB": ("110D",),
        }
        for source, expected in expected_targets.items():
            before_connection = before_connections[before_corners[source].id]
            after_connection = after_connections[after_corners[source].id]
            actual = (
                before_connection.waler_id,
                after_connection.waler_id,
                canonical_source_identity(
                    "waler",
                    before_walers[before_connection.waler_id].source_handles,
                ),
                before_connection.strut_id,
                after_connection.strut_id,
                canonical_source_identity(
                    "strut",
                    before_struts[before_connection.strut_id].source_handles,
                ),
            )
            self.assertEqual(actual, expected)
            self.assertEqual(
                canonical_source_identity(
                    "waler",
                    after_walers[after_connection.waler_id].source_handles,
                ),
                expected[2],
            )
            self.assertEqual(
                canonical_source_identity(
                    "strut",
                    after_struts[after_connection.strut_id].source_handles,
                ),
                expected[5],
            )

            before_provenance = before_corners[source].repair_provenance
            after_provenance = after_corners[source].repair_provenance
            self.assertIsNotNone(before_provenance)
            self.assertIsNotNone(after_provenance)
            assert before_provenance is not None
            assert after_provenance is not None
            self.assertEqual(before_provenance.manual_secondary_references, ())
            reference_handles = before_provenance.selected_template_reference.subject_key.source_handles
            self.assertEqual(reference_handles, expected_references[source])
            # Display member IDs are presentation only: each must name the
            # current member that actually owns the same template source.
            for result, provenance in ((workflow.world_result, before_provenance),
                                       (planned.world_result, after_provenance)):
                self.assertEqual(
                    [value.id for value in result.corner_braces if value.source_handles == reference_handles],
                    [provenance.selected_template_reference.member_id],
                )
            self.assertEqual(
                after_provenance.selected_template_reference.subject_key,
                before_provenance.selected_template_reference.subject_key,
            )

        reviewed_ids = {
            item.member_id
            for item in planned.review_items
            if item.role == "corner_brace" and item.status == "recognized"
        }
        self.assertTrue({member.id for member in _repaired_by_source(planned.world_result).values()}
                        .issubset(reviewed_ids))

    def test_multi_pending_matches_same_final_canonical_exclusion_set(self):
        workflow = _workflow(Y05_DXF_PATH, Y05_PROJECT)
        paired_siblings = tuple(
            item
            for item in workflow.review_items
            if item.display_id in {"BM28", "BM29"}
            and "E91" in item.source_handles
        )
        self.assertEqual(len(paired_siblings), 2)
        strut = next(
            item
            for item in workflow.review_items
            if item.display_id == "S14" and "D1A" in item.source_handles
        )

        workflow.mark_source_exclusion(paired_siblings[0])
        workflow.mark_source_exclusion(paired_siblings[1])
        self.assertEqual(
            workflow.pending_source_exclusion_draft.identities,
            ("beam:E91",),
        )
        workflow.mark_source_exclusion(strut)
        draft = workflow.pending_source_exclusion_draft
        self.assertEqual(len(draft.sources), 2)

        pending_plan = workflow.plan_pending_source_exclusions()
        canonical_plan = workflow.plan_source_exclusion_change(
            (*workflow.excluded_sources, *draft.sources)
        )

        self.assertEqual(_plan_projection(pending_plan), _plan_projection(canonical_plan))
        self.assertEqual(pending_plan.manual_replay.preserved, canonical_plan.manual_replay.preserved)
        self.assertEqual(pending_plan.manual_replay.needs_review, canonical_plan.manual_replay.needs_review)
        _assert_saved_repairs_replayed(self, pending_plan.world_result, pending_plan.manual_replay)
        self.assertEqual(
            {
                member.id: member.repair_provenance
                for member in pending_plan.world_result.corner_braces
                if member.repair_provenance is not None
            },
            {
                member.id: member.repair_provenance
                for member in canonical_plan.world_result.corner_braces
                if member.repair_provenance is not None
            },
        )


@unittest.skipUnless(
    Y29_DXF_PATH.is_file() and Y29_PROJECT.is_file(),
    "Y29 DXF/project fixture unavailable",
)
class Y29SourceExclusionReplayRegressionTests(unittest.TestCase):
    def test_manual_waler_exclude_pause_resume_and_restore(self):
        workflow = _workflow(Y29_DXF_PATH, Y29_PROJECT)
        selected = next(
            item for item in workflow.review_items
            if item.role == "waler" and "58D" in item.source_handles
        )
        plan, restoring, identity = workflow.plan_source_exclusion_for_item(selected)
        self.assertFalse(restoring)
        workflow.commit_source_exclusion_plan(plan)
        self.assertIn("W11 人工正式工程線", workflow.last_manual_replay_report.disabled)

        saved = workflow.serialize_review_state(
            layer_roles=workflow.world_result.layer_classification,
        )
        resumed_importer = DXFImporter(Y29_DXF_PATH).read()
        resumed = DXFReviewWorkflow(
            resumed_importer,
            Y29_DXF_PATH,
            initial_state=saved,
            resume_review=True,
        )
        resumed.recognize(saved["layer_classification"])
        excluded = resumed.review_item_for_identity(
            resumed.review_items,
            identity,
            excluded=True,
        )
        self.assertIsNotNone(excluded)
        restore, restoring, restored_identity = resumed.plan_source_exclusion_for_item(
            excluded
        )
        self.assertTrue(restoring)
        self.assertEqual(restored_identity, identity)
        resumed.commit_source_exclusion_plan(restore)

        restored = next(
            member for member in resumed.world_result.walers
            if "58D" in member.source_handles
        )
        self.assertEqual(restored.engineering_line_authority, "manual_repair")
        self.assertIn(
            "W11 人工正式工程線",
            resumed.last_manual_replay_report.preserved,
        )

    def test_multi_pending_round_trip_and_single_restore_stay_canonical(self):
        workflow = _workflow(Y29_DXF_PATH, Y29_PROJECT)
        selected = tuple(
            next(
                item
                for item in workflow.review_items
                if item.display_id == display_id and handle in item.source_handles
            )
            for display_id, handle in (("W11", "58D"), ("S1", "D7"))
        )
        for item in selected:
            workflow.mark_source_exclusion(item)
        draft = workflow.pending_source_exclusion_draft
        pending_plan = workflow.plan_pending_source_exclusions()
        canonical_plan = workflow.plan_source_exclusion_change(
            (*workflow.excluded_sources, *draft.sources)
        )
        self.assertEqual(_plan_projection(pending_plan), _plan_projection(canonical_plan))
        workflow.commit_source_exclusion_plan(pending_plan)

        saved = workflow.serialize_review_state(
            layer_roles=workflow.world_result.layer_classification,
        )
        self.assertNotIn("pending_source_exclusion", saved)
        resumed_importer = DXFImporter(Y29_DXF_PATH).read()
        resumed = DXFReviewWorkflow(
            resumed_importer,
            Y29_DXF_PATH,
            initial_state=saved,
            resume_review=True,
        )
        resumed.recognize(saved["layer_classification"])
        self.assertEqual(
            {source.identity for source in resumed.excluded_sources},
            {source.identity for source in pending_plan.excluded_sources},
        )
        waler_identity = canonical_source_identity("waler", ("58D",))
        excluded_waler = resumed.review_item_for_identity(
            resumed.review_items,
            waler_identity,
            excluded=True,
        )
        self.assertIsNotNone(excluded_waler)
        restore, restoring, identity = resumed.plan_source_exclusion_for_item(
            excluded_waler
        )
        self.assertTrue(restoring)
        self.assertEqual(identity, waler_identity)
        resumed.commit_source_exclusion_plan(restore)
        restored = next(
            member
            for member in resumed.world_result.walers
            if "58D" in member.source_handles
        )
        self.assertEqual(restored.engineering_line_authority, "manual_repair")


if __name__ == "__main__":
    unittest.main()
