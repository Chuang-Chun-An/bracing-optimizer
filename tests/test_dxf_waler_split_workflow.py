from __future__ import annotations

import unittest
import json
from dataclasses import replace
from unittest.mock import patch

from dxf_import.models import DXFImportError
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.waler_split_persistence import validate_waler_split_references
from dxf_import.waler_identity import waler_subject_identity
from tests.test_dxf_member_elevations import workflow
from tests.test_dxf_waler_split import split_result
from tests.test_dxf_manual_double_support import drawing, strut, pair
from dxf_import.support_pairing import rebuild_double_support_projection


class WalerSplitWorkflowTests(unittest.TestCase):
    def test_changed_fingerprint_rejects_before_child_factory(self):
        session = workflow(split_result())
        session.importer.source_fingerprint = "CHANGED"
        with patch("dxf_import.waler_split_transaction.create_split_children") as factory:
            with self.assertRaises(DXFImportError):
                session.plan_waler_split("W1", 8000)
            factory.assert_not_called()
    def test_cache_only_hydrates_actual_child_and_dormant_parent_elevations(self):
        session = workflow(split_result())
        session.commit_waler_split(session.plan_waler_split("W1", 8000))
        child = session.world_result.walers[1]
        session.set_member_elevation("waler", child.id, "-3.5")
        cached = DXFReviewWorkflow(session.importer, "probe.dxf", initial_world_result=session.world_result)
        self.assertEqual(cached.elevation("waler", child.id).value_mm, -3500)
        self.assertEqual(cached.member_elevations.records["waler:HW"].status, "dormant")
        self.assertEqual(cached.member_elevations.records["waler:HW"].value_mm, 0)

    def test_missing_parent_actual_elevation_fails_before_factory(self):
        session = workflow(split_result())
        session.member_elevations.records.clear()
        session.member_elevations.group_values_mm["primary_support"] = 0
        with patch("dxf_import.waler_split_transaction.create_split_children") as factory:
            with self.assertRaises(DXFImportError):
                session.plan_waler_split("W1", 8000)
            factory.assert_not_called()

    def test_same_revision_evidence_tamper_and_staged_tamper_are_rejected(self):
        session = workflow(split_result())
        plan = session.plan_waler_split("W1", 8000)
        key = "waler:HW"
        session.member_elevations.records[key] = replace(session.member_elevations.records[key], value_mm=1)
        with self.assertRaises(DXFImportError):
            session.commit_waler_split(plan)
        session.member_elevations.records[key] = replace(session.member_elevations.records[key], value_mm=0)
        plan.prepared.world_result = replace(plan.prepared.world_result, walers=())
        with self.assertRaises(DXFImportError):
            session.commit_waler_split(plan)
        self.assertEqual(len(session.world_result.walers), 1)

    def test_every_staging_projection_failure_leaves_live_owners_untouched(self):
        targets = ("dxf_import.waler_split_transaction.create_split_children",
                   "dxf_import.waler_split_transaction.rebuild_split_relations",
                   "dxf_import.waler_split_transaction.validate_preserved_relations",
                   "dxf_import.review_workflow.build_problem_records",
                   "dxf_import.review_workflow.build_review_items",
                   "dxf_import.review_workflow.valid_review_confirmations",
                   "dxf_import.candidate_points.CandidatePointStore.rebuild")
        for target in targets:
            session = workflow(split_result())
            snapshot = session.__dict__.copy()
            with self.subTest(target=target), patch(target, side_effect=RuntimeError("injected staging failure")):
                with self.assertRaises(RuntimeError):
                    session.plan_waler_split("W1", 8000)
            for name, value in snapshot.items():
                self.assertEqual(session.__dict__[name], value, name)

    def test_disk_and_cache_resume_preserve_keys_leaf_inputs_and_elevation_owner(self):
        baseline = split_result()
        session = workflow(baseline)
        session.commit_waler_split(session.plan_waler_split("W1", 8000))
        first, second = session.world_result.walers
        session.set_material_spec(first.id, "H400")
        session.set_member_elevation("waler", second.id, "-3.5")
        saved = json.loads(json.dumps(session.serialize_review_state()))
        self.assertEqual(session.world_result.to_debug_dict()["waler_splits"], saved["waler_splits"])
        validate_waler_split_references(saved)
        self.assertEqual(saved["manual_overrides"], [])
        expected = {waler_subject_identity(w): (w.material_spec, session.elevation("waler", w.id).value_mm)
                    for w in session.world_result.walers}
        for cache in (None, session.world_result):
            with self.subTest(cache=cache is not None):
                resumed = DXFReviewWorkflow(session.importer, "probe.dxf", initial_state=saved,
                                           resume_review=True, initial_world_result=cache)
                if resumed.world_result is None:
                    resumed.recognize({})
                actual = {waler_subject_identity(w): (w.material_spec, resumed.elevation("waler", w.id).value_mm)
                          for w in resumed.world_result.walers}
                self.assertEqual(actual, expected)
                self.assertEqual(resumed.waler_splits.operations[0].status, "active")

    def pair_session(self, manual=False):
        current = replace(drawing(strut("S1", 0.), strut("S2", 1000.)), source_fingerprint="FP",
                          manual_double_support_pairs=(pair(),) if manual else ())
        current = rebuild_double_support_projection(current)
        return workflow(current)

    def test_double_support_auto_and_manual_exact_child_topology_and_rollback(self):
        for manual in (False, True):
            with self.subTest(manual=manual):
                session = self.pair_session(manual)
                before = session.world_result
                # station 2500 is 500 mm from both lanes. Clearance passes,
                # but the two lanes would land on different children.
                with self.assertRaises(DXFImportError):
                    session.plan_waler_split("W1", 2500)
                self.assertIs(session.world_result, before)
                session.commit_waler_split(session.plan_waler_split("W1", 4000))
                lanes = session.world_result.struts
                self.assertEqual(lanes[0].from_waler, lanes[1].from_waler)
                effective = [p for p in session.world_result.double_support_candidates if p.is_formally_accepted]
                self.assertEqual(len(effective), 1)
                self.assertEqual(effective[0].origin, "manual" if manual else "auto")
                self.assertEqual(lanes[0].terminal_topology[0].waler_subject,
                                 session.world_result.walers[0].split_subject)
                session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
                self.assertEqual(session.world_result.struts[0].from_waler, session.world_result.struts[1].from_waler)

    def test_cancel_cannot_drop_current_valid_pair_before_checking(self):
        session = self.pair_session(manual=True)
        session.commit_waler_split(session.plan_waler_split("W1", 4000))
        baseline = session.world_result
        from dxf_import.waler_split_relations import rebuild_split_relations
        def dropped(*args, **kwargs):
            stage, transfers = rebuild_split_relations(*args, **kwargs)
            return replace(stage, double_support_candidates=()), transfers
        with patch("dxf_import.waler_split_transaction.rebuild_split_relations", side_effect=dropped):
            with self.assertRaises(DXFImportError):
                session.plan_cancel_last_waler_split()
        self.assertIs(session.world_result, baseline)
        self.assertEqual(len(session.waler_splits.operations), 1)

    def test_split_recut_and_lifo_restores_frozen_input_preserves_other_edits(self):
        session = workflow(split_result())
        plan = session.plan_waler_split("W1", "8000")
        self.assertEqual(len(session.world_result.walers), 1)
        revision = session.revision
        session.commit_waler_split(plan)
        self.assertEqual(session.revision, revision + 1)
        self.assertFalse(session.commit_waler_split(plan).changed)
        first, second = session.world_result.walers
        self.assertEqual((first.end, second.start), ((8000., 0.), (8000., 0.)))
        self.assertEqual(session.elevation("waler", first.id).value_mm, 0)
        self.assertEqual(session.member_elevations.records["waler:HW"].status, "dormant")
        session.set_material_spec(first.id, "H400")
        plan2 = session.plan_waler_split(second.id, 5000)
        session.commit_waler_split(plan2)
        self.assertEqual([w.end[0] - w.start[0] for w in session.world_result.walers], [8000, 5000, 7000])
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertEqual(len(session.world_result.walers), 2)
        self.assertEqual(session.world_result.walers[0].material_spec, "H400")
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertEqual(len(session.world_result.walers), 1)
        self.assertEqual(session.world_result.walers[0].material_spec, "")
        self.assertEqual(session.member_elevations.records["waler:HW"].status, "active")
        self.assertIsNone(session.plan_cancel_last_waler_split())

    def test_stale_and_adoption_failure_leave_every_live_owner_unchanged(self):
        session = workflow(split_result())
        plan = session.plan_waler_split("W1", 8000)
        snapshot = session.__dict__.copy()
        original = session._adopt_waler_split_plan
        def fail(value):
            original(value)
            raise RuntimeError("adoption failure")
        with patch.object(session, "_adopt_waler_split_plan", side_effect=fail):
            with self.assertRaises(RuntimeError):
                session.commit_waler_split(plan)
        for key, value in snapshot.items():
            self.assertEqual(session.__dict__[key], value, key)
        session.set_material_spec("W1", "H400")
        with self.assertRaises(DXFImportError):
            session.commit_waler_split(plan)


if __name__ == "__main__":
    unittest.main()
