"""Own physical faces, borrowed layout permissions, and revocation boundaries."""
from dataclasses import replace
import unittest

from dxf_import.candidate_points import CandidatePointBuilder, connect_components_to_walers
from dxf_import.double_waler_contact_refresh import refresh_double_waler_contacts
from dxf_import.double_waler_contacts import first_double_waler_contacts
from dxf_import.models import GeometryTolerances, ValidationMessage, SourceManualOverride
from dxf_import.waler_contact_face import WalerTerminalRelation
from tests.test_double_waler_state import DoubleWalerParentLifecycleTests


class DoubleWalerContactTests(unittest.TestCase):
    def setUp(self):
        self.fixture = DoubleWalerParentLifecycleTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.result = self.fixture.workflow.world_result
        self.children = self.fixture.children(self.result)
        self.tolerances = GeometryTolerances()

    def test_only_near_child_has_real_connection_and_partner_uses_own_face(self):
        near, far = sorted(self.children, key=lambda waler: waler.start[1])
        self.assertEqual(self.result.struts[0].to_waler, near.id)
        self.assertEqual((near.engineering_line_authority, far.engineering_line_authority),
                         ("automatic", "paired_face"))
        self.assertEqual((near.start[1], far.start[1]), (0., 414.))
        self.assertIn((far.start, far.end), far.double_waler.outer_faces)
        self.assertFalse(any(far.id in (member.from_waler, member.to_waler)
                             for member in (*self.result.struts, *self.result.braces)))
        review = next(item for item in self.result.waler_contact_reviews if item.waler_id == far.id)
        self.assertEqual(review.support_normal_world, (0., -1.))

    def no_connections(self):
        return refresh_double_waler_contacts(replace(self.result, struts=(), braces=(), messages=()), self.tolerances)

    def test_two_without_connections_have_own_layout_axes_but_no_formal_contacts(self):
        result = self.no_connections()
        children = self.fixture.children(result)
        for waler in children:
            self.assertEqual(waler.engineering_line_authority, "paired_axis")
            self.assertEqual(waler.contact_face_state, "not_applicable")
            self.assertFalse(waler.has_formal_contact_face)
            self.assertTrue(waler.has_available_layout_line)
            self.assertEqual((waler.start, waler.end), waler.double_waler.source_axis)
        self.assertFalse(any(message.code == "WALER_CONTACT_FACE_UNRESOLVED" for message in result.messages))

    def test_layout_axes_are_not_candidate_intersections_or_nearest_contacts(self):
        children = self.fixture.children(self.no_connections())
        source = self.result.struts[0]
        member = replace(source, from_waler="", to_waler="", start=(5000., -100.), end=(5000., 700.),
                         world_start=(5000., -100.), world_end=(5000., 700.))
        built = CandidatePointBuilder((), children, self.tolerances).build(member)
        self.assertFalse(any("waler_intersection" in point.point_type for point in built.candidate_points))
        connected, _, _ = connect_components_to_walers((member,), (), children, self.tolerances)
        self.assertEqual((connected[0].from_waler, connected[0].to_waler), ("", ""))

    def test_new_real_connection_replaces_axis_with_physical_faces(self):
        axes = self.no_connections()
        refreshed = refresh_double_waler_contacts(replace(axes, struts=self.result.struts), self.tolerances)
        near, far = sorted(self.fixture.children(refreshed), key=lambda waler: waler.start[1])
        self.assertEqual((near.start[1], far.start[1]), (0., 414.))
        self.assertEqual((near.engineering_line_authority, far.engineering_line_authority),
                         ("automatic", "paired_face"))

    def test_unpair_revokes_borrowed_authority_without_deleting_physical_children(self):
        state = replace(self.result.double_waler_state,
                        suppressed_assemblies=(self.children[0].double_waler.assembly_key,))
        refreshed = refresh_double_waler_contacts(replace(self.result, double_waler_state=state), self.tolerances)
        children = self.fixture.children(refreshed)
        self.assertEqual({waler.split_subject for waler in children}, {waler.split_subject for waler in self.children})
        near, far = sorted(children, key=lambda waler: waler.start[1])
        self.assertTrue(near.has_formal_contact_face)
        self.assertFalse(far.has_available_layout_line)
        self.assertEqual(far.engineering_line_authority, "automatic")

    def test_pending_relation_is_not_zero_connection_permission(self):
        result = replace(self.no_connections(), messages=(ValidationMessage(
            "error", "ELEVATION_RELATION_REQUIRES_REVIEW", "pending", "waler", self.children[0].source_handles),))
        refreshed = refresh_double_waler_contacts(result, self.tolerances)
        self.assertTrue(all(not waler.has_available_layout_line for waler in self.fixture.children(refreshed)))

    def ranked(self, *, coincident=False, unrelated=False):
        ranked = []
        for waler in self.children:
            metadata = waler.double_waler
            faces = self.children[0].double_waler.outer_faces if coincident else metadata.outer_faces
            relation = WalerTerminalRelation(waler.source_handles, metadata.source_axis, faces,
                                            waler.split_subject, metadata)
            ranked.append((0., waler.source_handles, relation, (5000., metadata.source_axis[0][1])))
        if unrelated:
            relation = WalerTerminalRelation(("OTHER",), ((0., -1.), (20000., -1.)),
                                            (((0., -1.), (20000., -1.)),))
            ranked.append((0., ("OTHER",), relation, (5000., -1.)))
        return tuple(ranked)

    def test_first_surface_only_removes_far_proven_sibling_and_preserves_other_competitors(self):
        selected = first_double_waler_contacts(self.ranked(unrelated=True),
                                               ((5000., -10000.), (5000., 828.)), "end", self.tolerances)
        self.assertEqual(len(selected), 2)
        self.assertEqual(selected[0][2].double_waler.slot, self.children[0].double_waler.slot)
        self.assertEqual(selected[1][1], ("OTHER",))

    def test_equal_first_surfaces_remain_ambiguous(self):
        ranked = self.ranked(coincident=True)
        self.assertEqual(first_double_waler_contacts(ranked, ((5000., -10000.), (5000., 828.)),
                                                    "end", self.tolerances), ranked)

    def test_near_vertical_owner_and_partner_faces_keep_source_group_direction(self):
        from dxf_import.double_waler_adapter import prepare_double_waler_group
        from dxf_import.double_waler_contacts import resolve_double_waler_contact_permissions
        from dxf_import.geometry import _dot, _vector
        from dxf_import.waler_contact_face import (
            MemberGeometryFacts, build_member_terminal_evidence, resolve_waler_contact_faces,
        )
        from tests.test_double_waler_sources import source_group
        group = source_group()
        group.primitives = [replace(primitive, points=[(y, 0.), (y + delta, 20000.)])
                            for primitive, y, delta in zip(group.primitives,
                                (0., 207., 414., 621., 828.), (-1e-8, 1e-8, 0., -1e-8, 1e-8))]
        route = prepare_double_waler_group(group, self.tolerances, "waler")
        self.assertTrue(route.outcome.accepted)
        facts = tuple(candidate.waler_envelope_facts[0] for candidate in route.candidates)
        member = MemberGeometryFacts("strut", ("S",), ((-10000., 10000.), (828., 10000.)))
        topology = build_member_terminal_evidence((member,), facts, self.tolerances)
        contact = resolve_waler_contact_faces(facts, topology.evidence, self.tolerances)
        contact = resolve_double_waler_contact_permissions(facts, topology, contact)
        self.assertEqual(len(contact.resolutions), 2)
        self.assertEqual({item.engineering_line_authority for item in contact.resolutions},
                         {"automatic", "paired_face"})
        for resolution in contact.resolutions:
            self.assertGreater(_dot(_vector(*resolution.selected_face),
                                    _vector(*route.outcome.symmetry_axis)), 0.)

    def test_withdrawn_pending_manual_member_is_not_reinterpreted_as_zero_connection(self):
        source = self.result.struts[0]
        override = SourceManualOverride("strut", source.source_handles, geometry_selection_source="cad",
                                       geometry_coordinate_space="world", world_start=source.world_start, world_end=source.world_end)
        withdrawn = replace(source, from_waler="", to_waler="")
        current = replace(self.no_connections(), struts=(withdrawn,), pending_manual_overrides=(override,))
        refreshed = refresh_double_waler_contacts(current, self.tolerances)
        self.assertTrue(all(not member.has_available_layout_line for member in self.fixture.children(refreshed)))

    def test_contact_adjustment_uses_partner_own_normal_and_survives_relation_refresh(self):
        from dxf_import.waler_contact_adjustment import apply_waler_contact_adjustment
        near, far = sorted(self.children, key=lambda member: member.start[1])
        adjusted = apply_waler_contact_adjustment(self.result, far.id, original_backfill_mm=0.,
            adopted_backfill_mm=0., original_waler_width_mm=414., adopted_waler_width_mm=400.)
        before = next(member for member in adjusted.walers if member.id == far.id)
        refreshed = refresh_double_waler_contacts(adjusted, self.tolerances)
        after = next(member for member in refreshed.walers if member.id == far.id)
        self.assertEqual((after.world_start, after.world_end), (before.world_start, before.world_end))
        self.assertEqual(after.engineering_line_authority, "paired_face")
        self.assertFalse(any(after.id in (member.from_waler, member.to_waler) for member in refreshed.struts))

    def test_shared_parent_raw_vertices_are_limited_to_each_child_corridor(self):
        geometry = next(item for item in self.result.source_geometry if item.source_handle in self.children[0].source_handles)
        geometry = replace(geometry, points=tuple((1000., y) for y in (0., 207., 414., 621., 828.)))
        for child in self.children:
            rebuilt = CandidatePointBuilder((geometry,), self.result.walers, self.tolerances).build(child)
            ys = [point.world_point[1] for point in rebuilt.candidate_points if point.point_type == "source_geometry_vertex"]
            self.assertTrue(ys)
            lower = min(point[1] for face in child.double_waler.outer_faces for point in face)
            upper = max(point[1] for face in child.double_waler.outer_faces for point in face)
            self.assertTrue(all(lower <= y <= upper for y in ys))


if __name__ == "__main__":
    unittest.main()
