"""Current v2 Y05 acceptance, separate from historical recognition oracles."""
from dataclasses import replace
import hashlib
import unittest

from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.pair_settings_transaction import settings_baseline, settings_review_inputs
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.waler_pair_permission_context import WalerPairReviewContext
from dxf_import.waler_pair_projection import prepare_waler_pair_settings
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH


@unittest.skipUnless(Y05_THIRD_FLOOR_DXF_PATH.is_file(), 'Official Y05 source unavailable')
class CurrentY05PairReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Y05_THIRD_FLOOR_DXF_PATH
        cls.source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        importer = DXFImporter(path).read()
        labels = {label:usage for usage,label in USAGE_LABELS.items()}
        mapping = {layer:labels[label] for layer,label in default_layer_mapping_for_file(path).items()
                   if layer in importer.layer_names}
        cls.workflow = DXFReviewWorkflow(importer, path, support_design_enabled=True, support_design_version=2)
        cls.workflow.recognize(mapping)
        cls.world = cls.workflow.world_result
        context = WalerPairReviewContext(cls.workflow.revision, importer.source_fingerprint,
            settings_baseline(cls.workflow), 'current-y05-pair-acceptance')
        cls.prepared = prepare_waler_pair_settings(cls.world, cls.workflow.waler_pair_settings, context,
            tolerances=importer.tolerances, review_state=settings_review_inputs(cls.workflow))

    def test_normal_source_keeps_all_formals_relationships_geometry_and_messages(self):
        world, staged = self.world, self.prepared.result
        self.assertEqual(len(world.corner_braces), 76)
        self.assertEqual(len(world.corner_brace_connections), 76)
        self.assertFalse(any(m.role == 'corner_brace' for m in world.messages))
        for name in ('corner_braces', 'corner_brace_connections', 'struts', 'braces', 'walers', 'messages'):
            self.assertEqual(getattr(world,name), getattr(staged,name), name)
        self.assertFalse(any(o.issues for o in self.prepared.projection.resolutions))
        self.assertFalse(any(a.completion_blocked for a in self.prepared.relationships))
        self.assertEqual(hashlib.sha256(Y05_THIRD_FLOOR_DXF_PATH.read_bytes()).hexdigest(), self.source_hash)

    def test_root_1272_has_normal_info_not_historical_error_and_keeps_real_gate(self):
        children = tuple(sorted((m for m in self.world.walers if m.source_handles == ('1272',)),
                                key=lambda m:m.double_waler.slot))
        self.assertEqual(len(children),2)
        near, far = children
        self.assertEqual((near.engineering_line_authority,near.contact_face_state), ('automatic','formal'))
        self.assertEqual((far.engineering_line_authority,far.contact_face_state), ('paired_face','formal'))
        items = {item.member_id:item for item in self.workflow.review_items}
        for member in children:
            item = items[member.id]
            self.assertEqual(item.highest_severity,'info')
            problem = next(p for p in item.problems if p.code == 'DOUBLE_WALER_RECOGNIZED')
            self.assertIn('已辨識為雙圍令',problem.description)
            self.assertNotIn('無法完成',problem.description)
        self.assertFalse(any(c.waler_id == far.id for c in self.world.corner_brace_connections))
        self.assertFalse(self.world.can_import)  # Other real project errors are not cleared.
        self.assertFalse(self.workflow.completion_status().can_import)


if __name__ == '__main__':
    unittest.main()
