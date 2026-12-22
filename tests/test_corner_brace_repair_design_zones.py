"""bind-design-zones-through-corner-brace-repair: repaired CornerBrace keeps its design zone."""

from __future__ import annotations

from dataclasses import replace
import json
import unittest

from bracing_optimizer.domain.member_design import (
    MemberAssignment, MemberDesignSettings, MemberDesignZone, ZoneForms,
)
from dxf_import.corner_brace_repair import _bind_repaired_corner_brace_identity
from dxf_import.design_zones import ReviewDesignState, member_design_entries
from dxf_import.member_elevations import elevation_identity
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.corner_brace_repair import apply_corner_brace_repair, plan_corner_brace_repair
from dxf_import.design_zones import review_design_from_data
from dxf_import.member_design_projection import validate_review_design_projection
from dxf_import.member_elevations import MemberElevations
from tests import test_dxf_corner_brace_repair as repair_fixtures


def _settings(world, zones=(("Z", -3500),), zone_for=lambda role, key: "Z"):
    assignments = []
    for role, collection in (("waler", world.walers), ("strut", world.struts),
                             ("corner_brace", world.corner_braces)):
        for member in collection:
            key = elevation_identity(role, member)
            if key:
                assignments.append(MemberAssignment(role, key, zone_for(role, key)))
    return MemberDesignSettings(
        forms=(),
        zones=tuple(MemberDesignZone(zone_id, zone_id, value, ZoneForms()) for zone_id, value in zones),
        assignments=tuple(assignments),
    )


def _use_settings(workflow, settings):
    workflow.support_design_state = ReviewDesignState(settings)
    workflow._rebuild_derived_state()


def _repair_key(world):
    corner = next(value for value in world.corner_braces if value.repair_provenance is not None)
    return corner, elevation_identity("corner_brace", corner)


class RepairKeyValidationTests(unittest.TestCase):
    def test_corner_brace_accepts_repair_subject_key(self):
        key = json.dumps(["corner_brace", {"role": "corner_brace", "source_handles": ["T1"]}],
                         sort_keys=True, separators=(",", ":"))
        settings = MemberDesignSettings(
            forms=(), zones=(MemberDesignZone("Z", "Z", 0, ZoneForms()),),
            assignments=(MemberAssignment("corner_brace", key, "Z"),))
        self.assertEqual(ReviewDesignState(settings).assignments, ((key, "Z"),))

    def test_other_roles_and_empty_payload_keep_rejection(self):
        for role, key in (
            ("strut", json.dumps(["corner_brace", {"source_handles": ["T1"]}])),
            ("strut", json.dumps(["strut", {"source_handles": ["T1"]}])),
            ("corner_brace", json.dumps(["corner_brace", {}])),
            ("corner_brace", json.dumps(["corner_brace", "T1"])),
        ):
            with self.subTest(role=role, key=key):
                settings = MemberDesignSettings(
                    forms=(), zones=(MemberDesignZone("Z", "Z", 0, ZoneForms()),),
                    assignments=(MemberAssignment(role, key, "Z"),))
                with self.assertRaisesRegex(ValueError, "來源身分與構件種類不符"):
                    ReviewDesignState(settings)


class RepairedCornerBraceDesignZoneTests(unittest.TestCase):
    def _repaired(self):
        workflow, target = repair_fixtures.CornerBraceRepairWorkflowTests()._workflow()
        before = workflow.world_result
        settings = _settings(before)
        _use_settings(workflow, settings)
        old_key = elevation_identity(
            "corner_brace", next(value for value in before.corner_braces if value.id == "CB71"))
        plan = workflow.plan_corner_brace_repair(target.key)
        workflow.commit_corner_brace_repair(plan, plan.candidates[0].id)
        return workflow, settings, old_key

    def test_repair_keeps_existing_zone_through_identity_binding(self):
        workflow, settings, old_key = self._repaired()
        world = workflow.world_result
        repaired, new_key = _repair_key(world)
        self.assertEqual(repaired.id, "CB71")
        self.assertNotEqual(old_key, new_key)
        self.assertEqual([pair for pair in world.source_elevation_bindings if pair[0] == old_key],
                         [(old_key, new_key)])
        self.assertEqual(workflow.elevation("corner_brace", "CB71").value_mm, -3500)
        self.assertEqual(world.elevation_context.reading("corner_brace", repaired).value_mm, -3500)
        self.assertTrue(any(value.corner_brace_id == "CB71" for value in world.corner_brace_connections))
        # Settings are not rewritten; the existing key resolves the repaired member.
        self.assertEqual(workflow.support_design_state.settings.assignments, settings.assignments)
        entries = member_design_entries(world, workflow.review_items, workflow.support_design_state,
                                        tolerances=workflow.importer.tolerances)
        corner = [entry for entry in entries if entry.role == "corner_brace" and entry.key == old_key]
        self.assertEqual([(entry.member_id, entry.zone_id, entry.eligible) for entry in corner],
                         [("CB71", "Z", True)])
        self.assertFalse([entry for entry in entries if entry.role == "corner_brace" and not entry.member_id])

    def test_reassigning_repaired_member_uses_new_zone(self):
        workflow, settings, old_key = self._repaired()
        settings = replace(
            settings,
            zones=(*settings.zones, MemberDesignZone("Z2", "Z2", -4200, ZoneForms())),
            assignments=tuple(replace(item, zone_id="Z2") if item.member_id == old_key else item
                              for item in settings.assignments),
        )
        mutation = workflow.set_support_design_settings(
            settings, expected_revision=workflow.revision,
            source_fingerprint=workflow._current_source_fingerprint())
        self.assertTrue(mutation.changed)
        self.assertEqual(workflow.elevation("corner_brace", "CB71").value_mm, -4200)

    def test_saved_state_keeps_binding_and_validates_projection(self):
        workflow, settings, old_key = self._repaired()
        _repaired, new_key = _repair_key(workflow.world_result)
        saved = json.loads(json.dumps(workflow.serialize_review_state()))
        owners = saved["center_elevations"]["source_bindings"]["owners"]
        self.assertIn((old_key, new_key), [(item["identity"], item["owner_identity"]) for item in owners])
        # The saved v2 projection is checked through the saved aliases: the
        # repaired owner's value is only explained by the original assignment.
        validate_review_design_projection(settings, saved["center_elevations"])
        without = json.loads(json.dumps(saved["center_elevations"]))
        without.pop("source_bindings")
        with self.assertRaisesRegex(ValueError, "高程投影與分區"):
            validate_review_design_projection(settings, without)

    def test_repairing_again_moves_aliases_instead_of_chaining(self):
        workflow, settings, old_key = self._repaired()
        _first, first_key = _repair_key(workflow.world_result)
        item = next(value for value in workflow.review_items
                    if value.role == "corner_brace" and value.member_id == "CB71")
        plan = workflow.plan_corner_brace_repair(item.key)
        workflow.commit_corner_brace_repair(plan, plan.candidates[-1].id)
        world = workflow.world_result
        _second, second_key = _repair_key(world)
        self.assertNotEqual(first_key, second_key)
        bindings = dict(world.source_elevation_bindings)
        self.assertFalse(set(bindings) & set(bindings.values()))
        self.assertEqual(bindings[old_key], second_key)
        self.assertEqual(bindings[first_key], second_key)
        self.assertEqual(workflow.elevation("corner_brace", "CB71").value_mm, -3500)
        entry = next(value for value in workflow.support_design_entries() if value.member_id == "CB71")
        self.assertEqual((entry.key, entry.zone_id), (old_key, "Z"))
        saved = json.loads(json.dumps(workflow.serialize_review_state()))
        MemberElevations(saved["center_elevations"])  # chain-free aliases load
        validate_review_design_projection(settings, saved["center_elevations"])

    def test_importer_alias_of_the_repaired_owner_follows_it(self):
        workflow, target = repair_fixtures.CornerBraceRepairWorkflowTests()._workflow()
        world = workflow.world_result
        existing = next(value for value in world.corner_braces if value.id == "CB71")
        old_key = elevation_identity("corner_brace", existing)
        plan = workflow.plan_corner_brace_repair(target.key)
        workflow.commit_corner_brace_repair(plan, plan.candidates[0].id)
        repaired, new_key = _repair_key(workflow.world_result)
        staged = replace(workflow.world_result,
                         source_elevation_bindings=(("corner_brace:ALIAS", old_key),))
        bound = _bind_repaired_corner_brace_identity(staged, existing, repaired)
        self.assertEqual(dict(bound.source_elevation_bindings),
                         {"corner_brace:ALIAS": new_key, old_key: new_key})

    def test_conflicting_binding_is_not_created_or_rewritten(self):
        workflow, target = repair_fixtures.CornerBraceRepairWorkflowTests()._workflow()
        world = workflow.world_result
        existing = next(value for value in world.corner_braces if value.id == "CB71")
        old_key = elevation_identity("corner_brace", existing)
        plan = workflow.plan_corner_brace_repair(target.key)
        workflow.commit_corner_brace_repair(plan, plan.candidates[0].id)
        repaired, new_key = _repair_key(workflow.world_result)
        base = replace(workflow.world_result, source_elevation_bindings=())
        for preset in (((old_key, "corner_brace:OTHER"),), (("corner_brace:OTHER", new_key),)):
            with self.subTest(preset=preset):
                staged = replace(base, source_elevation_bindings=preset)
                self.assertIs(_bind_repaired_corner_brace_identity(staged, existing, repaired), staged)
        mismatched = replace(repaired, source_handles=("OTHER",))
        self.assertIs(_bind_repaired_corner_brace_identity(base, existing, mismatched), base)

    def test_unresolved_source_creates_member_without_binding_and_can_join_zone(self):
        result, target = repair_fixtures._result(target_kind="unresolved")
        plan = plan_corner_brace_repair(result, target, base_revision=0,
                                        review_items=repair_fixtures._items(result, target))
        updated, member_id = apply_corner_brace_repair(result, target, plan, plan.candidates[0].id,
                                                       explicit_adoption=True)
        self.assertEqual(updated.source_elevation_bindings, result.source_elevation_bindings)
        workflow = DXFReviewWorkflow(repair_fixtures.CornerBraceRepairWorkflowTests._Importer(),
                                     "fixture.dxf", initial_world_result=updated)
        world = workflow.world_result
        created = next(value for value in world.corner_braces if value.id == member_id)
        new_key = elevation_identity("corner_brace", created)
        settings = _settings(world, zone_for=lambda role, key: "Z")
        settings = replace(settings, assignments=tuple(
            item for item in settings.assignments if item.member_id != new_key))
        _use_settings(workflow, settings)
        entries = member_design_entries(world, workflow.review_items, workflow.support_design_state,
                                        tolerances=workflow.importer.tolerances)
        entry = next(value for value in entries if value.member_id == member_id)
        self.assertEqual((entry.key, entry.zone_id), (new_key, None))
        self.assertTrue(entry.eligible, entry.reason)
        self.assertFalse(workflow.elevation("corner_brace", member_id).is_set)
        joined = replace(settings, assignments=(*settings.assignments,
                                                MemberAssignment("corner_brace", new_key, "Z")))
        workflow.set_support_design_settings(
            joined, expected_revision=workflow.revision,
            source_fingerprint=workflow._current_source_fingerprint())
        self.assertEqual(workflow.elevation("corner_brace", member_id).value_mm, -3500)
        # Saved settings carry the repair key and load back unchanged.
        restored = review_design_from_data(workflow.support_design_state.settings.to_data())
        self.assertIn(("corner_brace", new_key, "Z"),
                      [(item.role, item.member_id, item.zone_id) for item in restored.settings.assignments])


if __name__ == "__main__":
    unittest.main()
