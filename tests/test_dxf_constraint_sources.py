from pathlib import Path
import tempfile
import unittest

import ezdxf

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_service import ProjectService, ApplyDxfReviewRequest
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow


class DxfConstraintSourcePortTests(unittest.TestCase):
    def test_v2_keeps_reliable_unreferenced_beam_and_corner_without_result(self):
        from dataclasses import replace
        from dxf_import.models import Beam, CornerBrace
        from tests.test_dxf_member_elevations import result, workflow
        from tests.test_dxf_elevation_relations import auxiliary
        from dxf_import.member_elevations import elevation_identity
        beam = auxiliary(Beam, 'BM1', (0., 0.), (1000., 0.))
        corner = auxiliary(CornerBrace, 'CB1', (0., 0.), (1000., 1000.))
        current = workflow(result(beams=(beam,), corner_braces=(corner,)))
        rows, mapping = current.result.to_project_rows_with_mapping()
        ids = {elevation_identity(role, member): 'stable-' + role
               for role, member in (('beam', beam), ('corner_brace', corner))}
        port = current.result.project_constraint_sources(current.serialize_review_state(), mapping, rows, auxiliary_ids=ids)
        self.assertEqual(port['format_version'], 2)
        self.assertEqual({source['member_id'] for source in port['sources']}, set(ids.values()))
        self.assertEqual(port['fields'], [])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'source.dxf'
        document = ezdxf.new('R2018')
        for layer in ('WALE', 'SUPPORT', 'BEAM'):
            document.layers.new(layer)
        model = document.modelspace()
        for y in (0, 5000):
            model.add_lwpolyline([(0, y), (10000, y), (10000, y + 350), (0, y + 350)],
                                close=True, dxfattribs={'layer': 'WALE'})
        model.add_line((5000, 350), (5000, 5000), dxfattribs={'layer': 'SUPPORT'})
        self.beam = model.add_line((4000, 350), (6000, 350), dxfattribs={'layer': 'BEAM'}).dxf.handle
        document.saveas(self.path)
        self.session = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path)
        self.session.recognize({'WALE': 'waler', 'SUPPORT': 'strut', 'BEAM': 'beam'})

    def apply(self, current, mode='append'):
        return ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
            current_project_data=current, current_workflow_status=DxfWorkflowStatus.REVIEW,
            import_mode=mode, review_result=self.session.result,
            review_state=self.session.serialize_review_state()))

    def test_same_conversion_mapping_keeps_zero_station_and_does_not_touch_legacy_rows(self):
        current = ProjectDataModel(walers=[{'WalerID': 'W1'}], struts=[{'StrutID': 'S1', 'BeamPositions': '0,900'}])
        before = current.to_case_data()
        staged = self.apply(current).project_data
        self.assertEqual(current.to_case_data(), before)
        self.assertEqual(staged.struts[0], current.struts[0])
        self.assertEqual(staged.struts[1]['StrutID'], 'S2')
        self.assertEqual(staged.struts[1]['BeamPositions'], '0')
        state = staged.engineering_constraint_sources
        self.assertTrue(state.sources)
        self.assertEqual(state.sources[0].key, 'beam:' + self.beam)
        self.assertEqual({record.host_id for record in state.fields}, {'S2'})
        field = next(record for record in state.fields if record.field == 'BeamPositions')
        self.assertEqual(field.contributions[0].values, (0.,))
        staged.validate_engineering_constraint_sources()

    def test_formal_auxiliary_high_values_are_required_by_the_source_port(self):
        state = self.session.serialize_review_state()
        state['center_elevations']['assignments'] = [record for record in state['center_elevations']['assignments']
                                                    if record['role'] != 'beam']
        with self.assertRaisesRegex(ValueError, '來源高程'):
            rows, mapping = self.session.result.to_project_rows_with_mapping()
            self.session.result.project_constraint_sources(state, mapping, rows)

    def test_shared_direction_reversal_maps_corner_endpoint_and_beam_station_in_the_same_conversion(self):
        from dataclasses import replace
        from dxf_import.models import Beam, CornerBrace, DoubleSupportCandidate, GeometryTolerances, Waler
        from dxf_import.elevation_relations import revalidate_elevation_relations
        from tests.test_dxf_elevation_relations import auxiliary, context, strut
        from tests.test_dxf_member_elevations import result, workflow
        walers = (auxiliary(Waler, 'W1', (0., -1000.), (0., 3000.)),
                  auxiliary(Waler, 'W2', (5000., -1000.), (5000., 3000.)))
        first = strut()
        second = replace(strut('S2', 1000.), start=(5000., 1000.), end=(0., 1000.),
                         world_start=(5000., 1000.), world_end=(0., 1000.),
                         from_waler='W2', to_waler='W1')
        beam = auxiliary(Beam, 'BM1', (3000., -1000.), (3000., 2000.))
        corner = auxiliary(CornerBrace, 'CB1', (5000., 2000.), (4000., 1000.))
        heights = context(*(('waler', member, 0) for member in walers), ('strut', first, 0),
                          ('strut', second, 0), ('beam', beam, 0), ('corner_brace', corner, 0))
        current = revalidate_elevation_relations(result(walers=walers, struts=(first, second), beams=(beam,),
            corner_braces=(corner,), elevation_context=heights, double_support_candidates=(
                DoubleSupportCandidate('DG1', 'S1', 'S2', 1000., 0., 1., 0., 1.),)), GeometryTolerances())
        self.session = workflow(current)
        staged = self.apply(ProjectDataModel(walers=[{'WalerID': 'W1'}], struts=[{'StrutID': 'S1'}])).project_data
        row = next(row for row in staged.struts if row['StrutID'] == 'S3')
        self.assertEqual(row['BeamPositions'], '3000')
        self.assertEqual(row['ToBraceToWalerEndLen'], 1000)
        fields = {record.field: record for record in staged.engineering_constraint_sources.fields if record.host_id == 'S3'}
        self.assertEqual(fields['BeamPositions'].contributions[0].values, (3000.,))
        self.assertEqual(fields['ToBraceToWalerEndLen'].contributions[0].values, (1000,))
        staged.validate_engineering_constraint_sources()
