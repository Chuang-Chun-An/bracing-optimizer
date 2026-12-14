"""D3: restoring an excluded Waler recomputes corner relations from current facts."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
import logging
import unittest
from unittest.mock import patch

from bracing_optimizer.domain.member_design import MemberDesignZone, assign_member_zone
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles


@unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A DXF asset unavailable')
class WalerRestoreUsesCurrentRelationsTests(unittest.TestCase):
    def setUp(self):
        self.session = DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
                                         support_design_enabled=True, support_design_version=2)
        with patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR):
            self.session.recognize(_internal_layer_roles(self.session.importer, Y1A_LAYER_MAPPING))
        self.w3 = next(m for m in self.session.world_result.walers if m.id == 'W3')

    def exclude_and_restore_w3(self):
        item = next(i for i in self.session.review_items if i.member_id == 'W3')
        plan, restoring, _ = self.session.plan_source_exclusion_for_item(item)
        self.assertFalse(restoring)
        self.session.commit_source_exclusion_plan(plan)
        self.assertNotIn(self.w3.source_handles, {m.source_handles for m in self.session.world_result.walers})
        excluded = next(i for i in self.session.review_items if i.status == 'excluded'
                        and set(i.source_handles) == set(self.w3.source_handles))
        plan, restoring, _ = self.session.plan_source_exclusion_for_item(excluded)
        self.assertTrue(restoring)
        self.session.commit_source_exclusion_plan(plan)

    def test_restore_reconnects_and_respects_a_corner_brace_changed_meanwhile(self):
        world = self.session.world_result
        self.assertEqual(Counter(c.waler_id for c in world.corner_brace_connections), {'W3': 26, 'W2': 26})
        settings = self.session.support_design_state.settings
        # Connectable: W3's own source and geometry qualify, so current
        # relations are recomputed; no initial zones are created for it.
        self.exclude_and_restore_w3()
        world = self.session.world_result
        restored = next(m for m in world.walers if m.source_handles == self.w3.source_handles)
        self.assertEqual(restored.id, 'W3')
        self.assertEqual(restored.source_handles, self.w3.source_handles)
        self.assertEqual((restored.world_start, restored.world_end), (self.w3.world_start, self.w3.world_end))
        self.assertEqual(Counter(c.waler_id for c in world.corner_brace_connections), {'W3': 26, 'W2': 26})
        self.assertEqual(self.session.support_design_state.settings, settings)
        # Not connectable: a W3 corner brace moved to another height keeps the
        # current height; restoring W3 does not revive its historical host.
        connection = next(c for c in world.corner_brace_connections if c.waler_id == 'W3')
        corner = connection.corner_brace_id
        entry = next(e for e in self.session.support_design_entries()
                     if e.role == 'corner_brace' and e.member_id == corner)
        zero = next(z for z in settings.zones if z.elevation_mm == 0)
        lowered = assign_member_zone(replace(settings, zones=(*settings.zones,
            MemberDesignZone('DZ-LOW', '角撐降低', -500, zero.form_ids))), 'corner_brace', entry.key, 'DZ-LOW')
        self.session.set_support_design_settings(lowered, expected_revision=self.session.revision,
            source_fingerprint=self.session._current_source_fingerprint())
        self.assertFalse(any(c.corner_brace_id == corner for c in self.session.world_result.corner_brace_connections))
        self.assertEqual(len(self.session.world_result.corner_brace_connections), 51)
        self.exclude_and_restore_w3()
        world = self.session.world_result
        self.assertEqual(len(world.corner_braces), 52)
        self.assertEqual(len(world.corner_brace_connections), 51)
        self.assertEqual(self.session.elevation('corner_brace', corner).value_mm, -500)
        self.assertFalse(any(c.corner_brace_id == corner for c in world.corner_brace_connections))
        self.assertEqual(self.session.support_design_state.settings, lowered)


if __name__ == '__main__':
    unittest.main()
