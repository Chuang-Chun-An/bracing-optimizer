"""Immutable real-source acceptance; display numbering is intentionally not identity."""
import unittest

from bracing_optimizer.application.project_data import DEFAULT_MATERIAL_SPECS
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.source_exclusion import source_file_fingerprint
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH
from tests.test_dxf_waler_topology_recovery import LAYER_ROLE_BY_LABEL


@unittest.skipUnless(Y05_THIRD_FLOOR_DXF_PATH.is_file(), "Y05 third-floor source asset unavailable")
class Y05DoubleWalerAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = source_file_fingerprint(Y05_THIRD_FLOOR_DXF_PATH)
        importer = DXFImporter(Y05_THIRD_FLOOR_DXF_PATH).read()
        roles = {layer: LAYER_ROLE_BY_LABEL[label] for layer, label in
                 default_layer_mapping_for_file(Y05_THIRD_FLOOR_DXF_PATH).items() if layer in importer.layer_names}
        cls.result = importer.convert(layer_roles=roles, material_specs=DEFAULT_MATERIAL_SPECS)
        cls.children = tuple(sorted((member for member in cls.result.walers if member.source_handles == ("1272",)),
                                    key=lambda member: member.double_waler.slot))

    def test_root_1272_has_two_own_414_envelopes_whole_width_828_and_zero_gap(self):
        self.assertEqual(len(self.children), 2)
        first, second = self.children
        self.assertNotEqual(first.split_subject, second.split_subject)
        self.assertEqual(first.double_waler.assembly_key, second.double_waler.assembly_key)
        for member in self.children:
            self.assertAlmostEqual(member.source_width, 414., places=5)
            self.assertAlmostEqual(member.double_waler.source_axis[0][0], -39000., places=5)
            self.assertAlmostEqual(member.double_waler.source_axis[1][0], 39000., places=5)
        axis_y = sum(member.double_waler.source_axis[0][1] for member in self.children) / 2
        self.assertAlmostEqual(axis_y, 8386., places=5)
        lower = min(point[1] for member in self.children for face in member.double_waler.outer_faces for point in face)
        upper = max(point[1] for member in self.children for face in member.double_waler.outer_faces for point in face)
        self.assertAlmostEqual(upper - lower, 828., places=5)
        self.assertAlmostEqual(first.double_waler.outer_faces[1][0][1], second.double_waler.outer_faces[0][0][1], places=5)
        self.assertEqual(source_file_fingerprint(Y05_THIRD_FLOOR_DXF_PATH), self.before)

    def test_only_near_child_is_connected_partner_has_own_face_and_unified_corners_have_real_hosts(self):
        near, partner = self.children
        self.assertEqual((near.engineering_line_authority, partner.engineering_line_authority), ("automatic", "paired_face"))
        self.assertAlmostEqual(near.world_start[1], 7972., places=5)
        self.assertAlmostEqual(partner.world_start[1], 8386., places=5)
        self.assertEqual((partner.world_start, partner.world_end), partner.double_waler.outer_faces[0])
        self.assertEqual(sum(near.id in (member.from_waler, member.to_waler) for member in self.result.struts), 15)
        self.assertFalse(any(partner.id in (member.from_waler, member.to_waler)
                             for member in (*self.result.struts, *self.result.braces)))
        self.assertFalse(any(connection.waler_id == partner.id for connection in self.result.corner_brace_connections))
        corner_ids = {member.id for member in self.result.corner_braces}
        connections = self.result.corner_brace_connections
        self.assertEqual(76, len(corner_ids))
        self.assertEqual(corner_ids, {connection.corner_brace_id for connection in connections})
        self.assertTrue(all(member.relationship_assessment.hard_valid for member in self.result.corner_braces))
        waler_ids = {member.id for member in self.result.walers}
        strut_ids = {member.id for member in self.result.struts}
        self.assertTrue(all(connection.waler_id in waler_ids and connection.strut_id in strut_ids
                            for connection in connections))
        formerly_body_unresolved = {
            "15A5", "178D", "181D", "18AD", "18AE", "18AF", "18B0", "18B1",
            "1941", "19D1", "19D2", "19D3", "19D4", "19D5", "19D6", "19D7",
        }
        self.assertTrue(formerly_body_unresolved.issubset({
            handle for member in self.result.corner_braces for handle in member.source_handles
        }))
        self.assertFalse(any(message.code.startswith("CORNER_BRACE_") and "UNRESOLVED" in message.code
                             for message in self.result.messages))


if __name__ == "__main__":
    unittest.main()
