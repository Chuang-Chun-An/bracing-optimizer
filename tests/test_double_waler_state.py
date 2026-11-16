"""Double-Waler source intent survives parent exclusion and exact-source rebuild."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

import ezdxf

from dxf_import.double_waler_adapter import prepare_double_waler_group
from dxf_import.double_waler_models import DoubleWalerState
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.dxf_waler_fixtures import add_waler_face
from tests.test_double_waler_sources import source_group


def prepared_state():
    route = prepare_double_waler_group(source_group(), GeometryTolerances(), "waler")
    return DoubleWalerState(tuple(candidate.double_waler for candidate in route.candidates))


class DoubleWalerStateTests(unittest.TestCase):
    def test_nested_v1_roundtrip_preserves_source_components_and_unpair_intent(self):
        state = prepared_state()
        state = replace(state, suppressed_assemblies=(state.members[0].assembly_key,))
        restored = DoubleWalerState.from_dict(json.loads(json.dumps(state.to_dict())))
        self.assertEqual(restored, state)
        self.assertEqual(restored.with_members(()), state)
        self.assertEqual(restored.with_members(state.members), state)

    def test_invalid_versions_partial_pairs_and_orphan_unpair_are_rejected(self):
        for change in ({"version": True}, {"version": 2}, {"extra": 1},
                       {"members": []}, {"suppressed_assemblies": ["unknown"]}):
            with self.subTest(change=change):
                raw = prepared_state().to_dict()
                raw.update(change)
                if change == {"members": []}:
                    raw["members"] = prepared_state().to_dict()["members"][:1]
                with self.assertRaises(ValueError):
                    DoubleWalerState.from_dict(raw)

    def test_known_exact_components_can_rebuild_despite_child_source_protection(self):
        state = prepared_state()
        route = prepare_double_waler_group(source_group(), GeometryTolerances(), "waler",
                                           protected=True, known_members=state.members)
        self.assertTrue(route.outcome.accepted)
        self.assertEqual(tuple(candidate.double_waler for candidate in route.candidates), state.members)

    def test_changed_source_cannot_reuse_old_protected_components(self):
        group = source_group()
        group.primitives = [replace(primitive, points=[(x + 10., y) for x, y in primitive.points])
                            for primitive in group.primitives]
        route = prepare_double_waler_group(group, GeometryTolerances(), "waler", protected=True,
                                           known_members=prepared_state().members)
        self.assertFalse(route.outcome.accepted)
        self.assertEqual(route.candidates, ())
        self.assertEqual(route.outcome.problem_code, "DOUBLE_WALER_SOURCE_REQUIRES_REVIEW")


class DoubleWalerParentLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "double.dxf"
        doc = ezdxf.new()
        for layer in ("WALER", "STRUT"):
            doc.layers.new(layer)
        block = doc.blocks.new("DOUBLE")
        for y in (0., 207., 414., 621., 828.):
            block.add_line((0., y), (20000., y))
        root = doc.modelspace().add_blockref("DOUBLE", (0., 0.), dxfattribs={"layer": "WALER"})
        self.root = root.dxf.handle
        add_waler_face(doc.modelspace(), (0., -10000.), (20000., -10000.), offset=(0., -350.),
                       dxfattribs={"layer": "WALER"})
        doc.modelspace().add_line((5000., -10000.), (5000., 0.), dxfattribs={"layer": "STRUT"})
        doc.saveas(self.path)
        self.importer = DXFImporter(self.path).read()
        self.workflow = DXFReviewWorkflow(self.importer, self.path)
        self.workflow.recognize({"WALER": "waler", "STRUT": "strut"})

    def children(self, result):
        return tuple(member for member in result.walers if self.root in member.source_handles)

    def test_excluding_either_child_removes_both_and_restore_keeps_subjects(self):
        children = self.children(self.workflow.world_result)
        self.assertEqual(len(children), 2)
        subjects = {member.split_subject for member in children}
        item = next(item for item in self.workflow.review_items if item.member_id == children[0].id)
        plan, restoring, _identity = self.workflow.plan_source_exclusion_for_item(item)
        self.assertFalse(restoring)
        self.workflow.commit_source_exclusion_plan(plan)
        self.assertEqual(self.children(self.workflow.world_result), ())
        item = next(item for item in self.workflow.review_items if item.status == "excluded" and self.root in item.source_handles)
        plan, restoring, _identity = self.workflow.plan_source_exclusion_for_item(item)
        self.assertTrue(restoring)
        self.workflow.commit_source_exclusion_plan(plan)
        self.assertEqual({member.split_subject for member in self.children(self.workflow.world_result)}, subjects)

    def test_pause_resume_rebuilds_same_children_without_manual_split_operations(self):
        before = {member.split_subject for member in self.children(self.workflow.world_result)}
        saved = self.workflow.serialize_review_state()
        self.assertEqual(saved["double_waler_state"]["version"], 1)
        self.assertNotIn("waler_splits", saved)
        resumed = DXFReviewWorkflow(self.importer, self.path, initial_state=saved, resume_review=True)
        resumed.recognize({"WALER": "waler", "STRUT": "strut"})
        self.assertEqual({member.split_subject for member in self.children(resumed.world_result)}, before)
        self.assertEqual(resumed.world_result.waler_splits.operations, ())

    def test_old_policy_or_changed_geometry_tolerances_do_not_reuse_automatic_memory_cache(self):
        saved = self.workflow.serialize_review_state()
        before = self.workflow.world_result
        for stale in (replace(before, double_waler_geometry_policy=()),
                      replace(before, double_waler_geometry_tolerances=None),
                      replace(before, double_waler_geometry_tolerances=replace(self.importer.tolerances,
                              maximum_brace_axis_extension_mm=601.))):
            with self.subTest(stale_policy=stale.double_waler_geometry_policy):
                resumed = DXFReviewWorkflow(self.importer, self.path, initial_state=saved,
                                            initial_world_result=stale, resume_review=True)
                self.assertIsNone(resumed.world_result)

    def test_memory_and_disk_resume_keep_same_physical_faces_and_real_connections(self):
        saved = self.workflow.serialize_review_state()
        baseline = self.workflow.world_result
        disk = DXFReviewWorkflow(self.importer, self.path, initial_state=json.loads(json.dumps(saved)), resume_review=True)
        disk.recognize({"WALER": "waler", "STRUT": "strut"})
        memory = DXFReviewWorkflow(self.importer, self.path, initial_state=saved,
                                   initial_world_result=baseline, resume_review=True)
        for current in (disk.world_result, memory.world_result):
            self.assertIsNotNone(current)
            self.assertEqual(tuple((member.split_subject, member.world_start, member.world_end, member.engineering_line_authority)
                                   for member in self.children(current)),
                             tuple((member.split_subject, member.world_start, member.world_end, member.engineering_line_authority)
                                   for member in self.children(baseline)))
            self.assertEqual(tuple((member.world_start, member.world_end, member.from_waler, member.to_waler)
                                   for member in current.struts),
                             tuple((member.world_start, member.world_end, member.from_waler, member.to_waler)
                                   for member in baseline.struts))


if __name__ == "__main__":
    unittest.main()
