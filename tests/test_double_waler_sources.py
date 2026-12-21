"""Double-Waler source preparation and opaque child engineering subjects."""
from dataclasses import asdict, replace
import unittest

from dxf_import.double_waler_adapter import prepare_double_waler_group
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _Candidate, _GeometryGroup, _Primitive
from dxf_import.waler_identity import waler_subject_identity
from dxf_import.member_elevations import ElevationRecord, MemberElevations
from dxf_import.source_exclusion import (capture_manual_overrides, manual_override_from_mapping, manual_override_to_mapping,
    manual_overrides_from_review_state, replay_manual_overrides, resolve_pending_manual_input, shared_handle_conflicts)
from dxf_import.validation import build_review_items
from tests.test_double_support import dxf_result
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH


def source_group():
    return _GeometryGroup(
        "INSERT:A1", "waler", "WALER",
        [_Primitive([(0., y), (20000., y)], False, "LINE", "A1")
         for y in (0., 207., 414., 621., 828.)],
        {"A1"}, {"LINE", "INSERT"}, [], root_handle="A1", root_entity_type="INSERT",
    )


class DoubleWalerSourceTests(unittest.TestCase):
    def prepare(self, group=None, **kwargs):
        return prepare_double_waler_group(group or source_group(), GeometryTolerances(),
                                          "waler", **kwargs)

    def test_two_own_envelopes_keep_real_parent_handles_and_distinct_subjects(self):
        route = self.prepare()
        self.assertTrue(route.outcome.accepted)
        members = [DXFImporter._make_waler(i, candidate)
                   for i, candidate in enumerate(route.candidates, 1)]
        self.assertEqual([member.source_handles for member in members], [("A1",), ("A1",)])
        self.assertEqual(len({waler_subject_identity(member) for member in members}), 2)
        self.assertEqual({member.double_waler.slot for member in members}, {0, 1})
        self.assertEqual(len({member.double_waler.assembly_key for member in members}), 1)
        self.assertEqual([member.source_width for member in members], [414., 414.])
        self.assertEqual([len(candidate.waler_envelope_facts) for candidate in route.candidates], [1, 1])
        self.assertTrue(all(candidate.waler_envelope_facts[0].split_subject == member.split_subject
                            for candidate, member in zip(route.candidates, members)))

    def test_component_identity_does_not_depend_on_primitive_order_or_line_direction(self):
        original = self.prepare().candidates
        group = source_group()
        group.primitives = [replace(primitive, points=list(reversed(primitive.points)))
                            for primitive in reversed(group.primitives)]
        reversed_candidates = self.prepare(group).candidates
        self.assertEqual([candidate.split_subject for candidate in original],
                         [candidate.split_subject for candidate in reversed_candidates])
        for candidate in original:
            candidate.material_spec = "individually editable"
        self.assertEqual([candidate.split_subject for candidate in original],
                         [candidate.split_subject for candidate in reversed_candidates])

    def test_only_the_proven_two_components_bypass_one_source_guard(self):
        candidates = self.prepare().candidates
        messages = []
        DXFImporter._validate_one_model_per_source({"waler": candidates}, messages)
        self.assertEqual(messages, [])
        ordinary = _Candidate((0., 0.), (20000., 0.), "existing_centerline", False,
                               0., 1., "WALER", {"A1"}, {"LINE"}, [], {"A1"}, [])
        DXFImporter._validate_one_model_per_source({"waler": (*candidates, ordinary)}, messages)
        self.assertTrue(any(message.code == "MULTIPLE_MODELS_FROM_ONE_SOURCE" for message in messages))

    def test_elevation_identity_is_child_specific_before_materialization(self):
        candidates = self.prepare().candidates
        context = ElevationContext(fresh=True)
        identities = [context.identity("waler", candidate) for candidate in candidates]
        self.assertEqual(len(set(identities)), 2)
        self.assertEqual(identities, [candidate.split_subject.identity for candidate in candidates])
        self.assertEqual(identities, [context.identity("waler", candidate.waler_envelope_facts[0])
                                      for candidate in candidates])

    def test_existing_manual_or_independent_parent_authority_is_not_replaced(self):
        for kwargs in ({"protected": True}, {"reliable_single": True}):
            with self.subTest(kwargs=kwargs):
                route = self.prepare(**kwargs)
                self.assertFalse(route.outcome.triggered)
                self.assertEqual(route.candidates, ())

    def test_double_membership_cannot_be_attached_to_a_different_parent(self):
        member = DXFImporter._make_waler(1, self.prepare().candidates[0])
        with self.assertRaises(ValueError):
            replace(member, source_handles=("UNRELATED",))

    def test_manual_materials_restore_by_child_not_shared_handles_or_display_id(self):
        members = tuple(replace(DXFImporter._make_waler(i, candidate),
                                material_spec=spec, material_spec_source="manual")
                        for i, (candidate, spec) in enumerate(zip(self.prepare().candidates, ("TYPE-A", "TYPE-B")), 1))
        raw = {"source_path": "drawing.dxf", "converted": {"walers": [asdict(member) for member in members]}}
        current = replace(dxf_result((), (), ()), walers=(replace(members[1], id="W100", material_spec="", material_spec_source=""),
                                                         replace(members[0], id="W200", material_spec="", material_spec_source="")))
        restored, report = replay_manual_overrides(current, manual_overrides_from_review_state(raw))
        self.assertEqual((len(report.preserved), report.needs_review), (2, ()))
        self.assertEqual([(member.id, member.material_spec) for member in restored.walers],
                         [("W100", "TYPE-B"), ("W200", "TYPE-A")])
        self.assertEqual([member.material_spec for member in current.walers], ["", ""])

    def test_legacy_parent_only_material_is_not_guessed_onto_one_of_two_children(self):
        members = tuple(DXFImporter._make_waler(i, candidate)
                        for i, candidate in enumerate(self.prepare().candidates, 1))
        raw_member = asdict(replace(members[0], material_spec="PARENT", material_spec_source="manual"))
        raw_member.pop("split_subject")
        current = replace(dxf_result((), (), ()), walers=members)
        restored, report = replay_manual_overrides(current, manual_overrides_from_review_state(
            {"source_path": "drawing.dxf", "converted": {"walers": [raw_member]}}))
        self.assertEqual((report.preserved, len(report.needs_review)), ((), 1))
        self.assertEqual([member.material_spec for member in restored.walers], ["", ""])

    def test_both_child_manual_inputs_capture_and_replay_without_root_collision(self):
        members = tuple(replace(DXFImporter._make_waler(i, candidate), material_spec=spec,
                                material_spec_source="manual")
                        for i, (candidate, spec) in enumerate(zip(self.prepare().candidates, ("A", "B")), 1))
        original = replace(dxf_result((), (), ()), walers=members)
        overrides = capture_manual_overrides(original)
        self.assertEqual(len(overrides), 2)
        self.assertEqual(len({override.subject_identity for override in overrides}), 2)
        # Round-trip through the formal save serializer, not raw asdict().
        self.assertEqual(tuple(manual_override_from_mapping(manual_override_to_mapping(override))
                               for override in overrides), overrides)
        current = replace(original, walers=tuple(replace(member, id=f"W{100-i}", material_spec="", material_spec_source="")
                                                 for i, member in enumerate(reversed(members))))
        restored, report = replay_manual_overrides(current, overrides)
        self.assertEqual([member.material_spec for member in restored.walers], ["B", "A"])
        self.assertFalse(report.needs_review)

    def test_per_child_elevation_records_do_not_collide_or_copy_partner_value(self):
        members = tuple(DXFImporter._make_waler(i, candidate)
                        for i, candidate in enumerate(self.prepare().candidates, 1))
        result = replace(dxf_result((), (), ()), walers=members, layer_classification={"WALER": "waler"})
        elevations = MemberElevations()
        elevations.reconcile(result)
        self.assertEqual(elevations.collisions, set())
        for member, value in zip(members, (-12000, -13000)):
            identity = waler_subject_identity(member)
            elevations.records[identity] = ElevationRecord(identity, "waler", "waler:A1", "primary_support", value)
        elevations.reconcile(result)
        self.assertEqual([elevations.reading("waler", member.id).value_mm for member in members], [-12000, -13000])

    def test_shared_parent_is_one_exclusion_scope_without_false_handle_conflict(self):
        members = tuple(DXFImporter._make_waler(i, candidate)
                        for i, candidate in enumerate(self.prepare().candidates, 1))
        result = replace(dxf_result((), (), ()), walers=members, layer_classification={"WALER": "waler"})
        items = tuple(item for item in build_review_items(result) if item.role == "waler")
        self.assertEqual(len(items), 2)
        self.assertEqual(shared_handle_conflicts(items[0], items, result), ())

    def test_respecifying_one_child_does_not_clear_partner_pending_geometry(self):
        members = tuple(replace(DXFImporter._make_waler(i, candidate), selection_source="cad_manual")
                        for i, candidate in enumerate(self.prepare().candidates, 1))
        result = replace(dxf_result((), (), ()), walers=members)
        result = replace(result, pending_manual_overrides=capture_manual_overrides(result))
        updated = resolve_pending_manual_input(result, "waler", ("A1",), geometry=True,
                                                waler_subject=members[0].split_subject)
        self.assertEqual(len(updated.pending_manual_overrides), 1)
        self.assertEqual(updated.pending_manual_overrides[0].waler_subject, members[1].split_subject)

    @unittest.skipUnless(Y05_THIRD_FLOOR_DXF_PATH.exists(), "Y05 third-floor source unavailable")
    def test_real_1272_source_prepares_two_frozen_components(self):
        importer = DXFImporter(Y05_THIRD_FLOOR_DXF_PATH).read()
        entity = importer.document.entitydb["1272"]
        group, = importer._geometry_groups("waler", entity.dxf.layer, (entity,), [], [])
        route = self.prepare(group)
        self.assertTrue(route.outcome.accepted, route.outcome)
        self.assertAlmostEqual(route.outcome.width_mm, 828.)
        self.assertEqual(len(route.candidates), 2)
        self.assertTrue(all(candidate.handles == {"1272"} for candidate in route.candidates))
        self.assertTrue(all(abs(candidate.source_width - 414.) < 1e-6 for candidate in route.candidates))
        self.assertTrue(all(candidate.start[0] < candidate.end[0] for candidate in route.candidates))


if __name__ == "__main__":
    unittest.main()
