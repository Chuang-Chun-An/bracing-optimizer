from copy import deepcopy
from dataclasses import asdict, replace
import json
from pathlib import Path
import unittest

import ezdxf

from dxf_import.double_waler_models import DoubleWalerState
from dxf_import.double_waler_persistence import validate_double_waler_references
from dxf_import.double_waler_recovery import match_double_waler_sources
from dxf_import.review_recovery import match_critical_members, rebind_manual_overrides, ReviewRecoveryStatus
from dxf_import.review_recovery_planner import ReviewRecoveryPlanner
from dxf_import.source_exclusion import source_file_fingerprint
from tests import test_double_waler_state as fixtures


class DoubleWalerRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.DoubleWalerParentLifecycleTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.session = self.fixture.workflow

    def match(self, first, second):
        return match_double_waler_sources(first, second, geometry_tolerance_mm=5., ambiguity_tolerance_mm=.1)

    def test_child_aware_match_and_manual_rebind_do_not_collide_on_shared_parent(self):
        children = self.fixture.children(self.session.world_result)
        self.session.set_material_spec(children[0].id, "H400x400")
        self.session.set_material_spec(children[1].id, "H350x350")
        saved = self.session.serialize_review_state()
        result = self.session.world_result
        old = result.double_waler_state
        members = tuple(replace(member, assembly_key="e" * 64, parent_handles=("NEW-ROOT",)) for member in old.members)
        current = DoubleWalerState(members)
        by_slot = {member.slot: member for member in members}
        walers = tuple(replace(waler, source_handles=("NEW-ROOT",),
                              double_waler=by_slot[waler.double_waler.slot], split_subject=by_slot[waler.double_waler.slot].subject)
                       if waler.double_waler is not None else waler for waler in result.walers)
        candidate = replace(result, walers=tuple(reversed(walers)), double_waler_state=current)
        matches = match_critical_members(saved, candidate, geometry_tolerance_mm=5., ambiguity_tolerance_mm=.1)
        self.assertTrue(matches.compatible, matches)
        child_matches = tuple(match for match in matches.matches if match.saved_waler_subject is not None)
        self.assertEqual(len(child_matches), 2)
        self.assertEqual({match.candidate_waler_subject for match in child_matches}, {member.subject for member in members})
        from dxf_import.source_exclusion import manual_overrides_from_review_state
        rebound = rebind_manual_overrides(manual_overrides_from_review_state(saved), matches.matches)
        choices = {override.waler_subject: override.material_spec for override in rebound.rebound if override.waler_subject is not None}
        self.assertEqual(choices, {by_slot[0].subject: "H400x400", by_slot[1].subject: "H350x350"})

    def test_ambiguous_parent_or_missing_child_never_reuses_source_intent(self):
        old = self.session.world_result.double_waler_state
        alternatives = tuple(replace(member, assembly_key=key * 64, parent_handles=(key.upper(),))
                             for key in ("a", "b") for member in old.members)
        result = self.match(old, DoubleWalerState(alternatives))
        self.assertEqual(result.assemblies, ())
        self.assertEqual(result.unmatched, (old.members[0].assembly_key,))
        self.assertEqual(self.match(old, DoubleWalerState()).members, ())

    def test_outer_faces_are_required_and_parent_source_proof_cannot_substitute_for_child_geometry(self):
        old = self.session.world_result.double_waler_state
        changed = tuple(replace(member, assembly_key="f" * 64,
                        outer_faces=tuple(tuple((x, y + 10.) for x, y in line) for line in member.outer_faces))
                        for member in old.members)
        self.assertEqual(self.match(old, DoubleWalerState(changed)).assemblies, ())

    def test_changed_content_recovery_preserves_unpair_and_individual_material_intent(self):
        children = self.fixture.children(self.session.world_result)
        self.session.set_material_spec(children[0].id, "H400x400")
        self.session.set_material_spec(children[1].id, "H350x350")
        assembly = children[0].double_waler.assembly_key
        self.session.commit_double_support_settings(self.session.unpair_double_waler_in_draft(
            self.session.double_support_settings_draft(), assembly))
        saved = self.session.serialize_review_state()
        candidate = Path(self.fixture.temp.name) / "changed.dxf"
        doc = ezdxf.readfile(self.fixture.path)
        doc.modelspace().add_point((123., 456.))
        doc.saveas(candidate)
        recovery = ReviewRecoveryPlanner(geometry_tolerance_mm=5., ambiguity_tolerance_mm=.1).plan(
            candidate, source_file_fingerprint(candidate), saved, "baseline")
        self.assertEqual(recovery.status, ReviewRecoveryStatus.COMPATIBLE_RECOVERY_AVAILABLE, recovery.detail_lines)
        state = recovery.plan.stage.recovered_state
        self.assertIn(assembly, state["double_waler_state"]["suppressed_assemblies"])
        current_children = tuple(member for member in recovery.plan.stage.world_result.walers if member.double_waler is not None)
        self.assertEqual({member.material_spec for member in current_children}, {"H400x400", "H350x350"})
        self.assertEqual(len(current_children), 2)
        self.assertTrue(any(not member.has_available_layout_line for member in current_children))
        self.assertEqual(state["review_state_version"], 2)
        self.assertEqual(state["double_waler_state"]["version"], 1)

    def test_structural_persistence_rejects_partial_duplicate_or_foreign_children_and_bool_coordinates(self):
        raw = json.loads(json.dumps(self.session.serialize_review_state()))
        self.assertEqual(validate_double_waler_references(raw), self.session.world_result.double_waler_state)
        children = [member for member in raw["converted"]["walers"] if member.get("double_waler")]
        for mutation in ("partial", "duplicate", "foreign", "bool", "orphan"):
            value = deepcopy(raw)
            members = value["converted"]["walers"]
            indices = [index for index, member in enumerate(members) if member.get("double_waler")]
            if mutation == "partial":
                members.pop(indices[1])
            elif mutation == "duplicate":
                members.append(deepcopy(members[indices[0]]))
            elif mutation == "foreign":
                members[indices[0]]["source_handles"] = ["OTHER"]
            elif mutation == "bool":
                value["double_waler_state"]["members"][0]["source_axis"][0][0] = True
            else:
                value.pop("double_waler_state")
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                validate_double_waler_references(value)


if __name__ == "__main__":
    unittest.main()
