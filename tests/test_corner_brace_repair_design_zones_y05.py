"""bind-design-zones-through-corner-brace-repair: Y05 L1 repair -> save -> resume (real drawing)."""

from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import unittest

from bracing_optimizer.domain.member_design import MemberDesignZone, resolve_member_design

from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.review_workflow import DXFReviewWorkflow

Y05_L1_DXF_PATH = (Path(__file__).resolve().parents[1] / "assets" / "sample_dxf"
                   / "670-CO-Y05-FW-圖紙 - 005 - Y05站 安全支撐系統 第一層支撐平面圖.dxf")


def _open(**kwargs):
    importer = DXFImporter(str(Y05_L1_DXF_PATH)).read()
    labels = {label: usage for usage, label in USAGE_LABELS.items()}
    mapping = {layer: labels[label]
               for layer, label in default_layer_mapping_for_file(str(Y05_L1_DXF_PATH)).items()
               if layer in importer.layer_names}
    workflow = DXFReviewWorkflow(importer, str(Y05_L1_DXF_PATH), support_design_enabled=True,
                                 support_design_version=2, **kwargs)
    return workflow, mapping


def _state(workflow, member_id):
    world = workflow.world_result
    corner = next(value for value in world.corner_braces if value.id == member_id)
    entry = next((value for value in workflow.support_design_entries() if value.member_id == member_id), None)
    design = (resolve_member_design(workflow.support_design_state.settings, "corner_brace", entry.key)
              if entry is not None and entry.key else None)
    return {
        "repaired": corner.repair_provenance is not None,
        "material": (design.form_id, design.material_spec) if design is not None else None,
        "review": workflow.elevation("corner_brace", member_id).value_mm,
        "world": world.elevation_context.reading("corner_brace", corner).value_mm,
        "zone": getattr(entry, "zone_id", None),
        "connected": any(value.corner_brace_id == member_id for value in world.corner_brace_connections),
        "messages": sorted({message.code for message in world.messages
                            if message.role == "corner_brace"
                            and tuple(message.source_handles) == tuple(corner.source_handles)}),
    }


@unittest.skipUnless(Y05_L1_DXF_PATH.is_file(), "Y05 L1 sample DXF unavailable")
class Y05RepairedCornerBraceDesignZoneRoundTripTests(unittest.TestCase):
    def test_repaired_corner_brace_keeps_zone_after_save_resume_rerepair_and_reassign(self):
        workflow, mapping = _open()
        workflow.recognize(mapping)
        chosen = None
        for item in workflow.review_items:
            if item.role != "corner_brace" or item.status != "recognized":
                continue
            plan = workflow.plan_corner_brace_repair(item.key)
            if plan.candidates:
                chosen = (item, plan)
                break
        self.assertIsNotNone(chosen, "Y05 L1 has no repairable recognized corner brace")
        item, plan = chosen
        before = _state(workflow, item.member_id)
        self.assertTrue(before["connected"])
        self.assertIsNotNone(before["zone"])
        workflow.commit_corner_brace_repair(plan, plan.candidates[0].id)
        expected = dict(before, repaired=True)
        self.assertEqual(_state(workflow, item.member_id), expected)
        self.assertFalse([entry for entry in workflow.support_design_entries()
                          if entry.role == "corner_brace" and not entry.member_id])

        saved = json.loads(json.dumps(workflow.serialize_review_state()))
        resumed, _ = _open(initial_state=saved, resume_review=True)
        if resumed.world_result is None:
            resumed.recognize(mapping)
        self.assertEqual(_state(resumed, item.member_id), expected)
        self.assertNotIn(item.member_id,
                         [override.display_id for override in resumed.world_result.pending_manual_overrides])

        # Repair the same member again on the resumed review: no alias chain,
        # the original assignment still resolves it.
        again = next(value for value in resumed.review_items
                     if value.role == "corner_brace" and value.member_id == item.member_id)
        second = resumed.plan_corner_brace_repair(again.key)
        self.assertTrue(second.candidates)
        resumed.commit_corner_brace_repair(second, second.candidates[-1].id)
        bindings = dict(resumed.world_result.source_elevation_bindings)
        self.assertFalse(set(bindings) & set(bindings.values()))
        self.assertEqual(_state(resumed, item.member_id), expected)

        # Reassign to another zone at the same height (a different height would
        # legitimately disconnect it from its Waler/Strut), then save and resume.
        settings = resumed.support_design_state.settings
        entry = next(value for value in resumed.support_design_entries() if value.member_id == item.member_id)
        source_zone = next(zone for zone in settings.zones if zone.id == entry.zone_id)
        moved = MemberDesignZone("DZ-REPAIR-TEST", "DZ-REPAIR-TEST", source_zone.elevation_mm,
                                 source_zone.form_ids)
        settings = replace(settings, zones=(*settings.zones, moved), assignments=tuple(
            replace(assignment, zone_id=moved.id)
            if (assignment.role, assignment.member_id) == ("corner_brace", entry.key) else assignment
            for assignment in settings.assignments))
        resumed.set_support_design_settings(settings, expected_revision=resumed.revision,
                                            source_fingerprint=resumed._current_source_fingerprint())
        reassigned = dict(expected, zone=moved.id)
        self.assertEqual(_state(resumed, item.member_id), reassigned)
        saved = json.loads(json.dumps(resumed.serialize_review_state()))
        reopened, _ = _open(initial_state=saved, resume_review=True)
        if reopened.world_result is None:
            reopened.recognize(mapping)
        self.assertEqual(_state(reopened, item.member_id), reassigned)


if __name__ == "__main__":
    unittest.main()
