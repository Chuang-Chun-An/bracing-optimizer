from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.member_elevations import MemberElevations
from dxf_import.models import DXFImportError


class ElevationSourcePipelineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "two_planes.dxf"
        doc = ezdxf.new("R2018")
        doc.layers.new("WALE")
        doc.layers.new("SUPPORT")
        msp = doc.modelspace()
        outline = [(0, 0), (10000, 0), (10000, 350), (0, 350)]
        self.first = msp.add_lwpolyline(outline, close=True, dxfattribs={"layer": "WALE"}).dxf.handle
        self.second = msp.add_lwpolyline(outline, close=True, dxfattribs={"layer": "WALE"}).dxf.handle
        msp.add_lwpolyline([(0, 5000), (10000, 5000), (10000, 5350), (0, 5350)],
                           close=True, dxfattribs={"layer": "WALE"})
        msp.add_line((5000, 350), (5000, 5000), dxfattribs={"layer": "SUPPORT"})
        doc.saveas(self.path)
        self.roles = {"WALE": "waler", "SUPPORT": "strut"}
        self.session = self.workflow()
        self.session.recognize(self.roles)

    def workflow(self, state=None):
        return DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_state=state)

    def subject_for(self, handle):
        return next(subject for subject in self.session.member_elevations.subjects
                    if subject.role == "waler" and subject.source_identity == f"waler:{handle}")

    def restore_legacy_source_elevation(self, handle, text):
        """Build old saved source assignments without the retired user command."""
        staged = self.session._elevation_state()
        subject = self.subject_for(handle)
        staged.set_individual(subject.role, subject.member_id, text)
        saved = self.session.serialize_review_state()
        saved['center_elevations'] = staged.to_data()
        # Exercise the real decoder and recognition path of a fresh session.
        saved_path = self.path.parent / 'legacy_review.json'
        saved_path.write_text(json.dumps(saved), encoding='utf-8')
        self.session = self.workflow(json.loads(saved_path.read_text(encoding='utf-8')))
        self.session.recognize(self.roles)

    def formal_for(self, handle):
        return next(member for member in self.session.world_result.walers
                    if member.source_handles == (handle,))

    def test_canonical_edit_changes_the_actual_terminal_evidence_and_round_trips(self):
        from dxf_import.importer import _resolve_waler_contact_geometry
        combined = next(member for member in self.session.world_result.walers if len(member.source_handles) == 2)
        observed = []

        def inspect(candidates, tolerances, **kwargs):
            context = kwargs['elevation_context']
            for candidate in candidates.get('waler', ()):
                if len(candidate.handles) == 2:
                    observed.extend((context.reading('waler', candidate).value_mm,
                                     context.reading('waler', fact).value_mm)
                                    for fact in candidate.waler_envelope_facts)
            return _resolve_waler_contact_geometry(candidates, tolerances, **kwargs)

        with patch('dxf_import.importer._resolve_waler_contact_geometry', side_effect=inspect):
            self.session.set_member_elevation('waler', combined.id, '-1')
        self.assertTrue(observed)
        self.assertEqual(set(observed), {(-1000, -1000)})
        self.assertEqual(self.session.elevation('waler', self.subject_for(self.first).member_id).value_mm, -1000)
        state = self.session.serialize_review_state()
        elevations = MemberElevations(state['center_elevations'])
        self.assertTrue(elevations.source_bindings)
        self.assertFalse(set(elevations.records) & set(elevations.source_bindings))
        saved_path = self.path.parent / 'canonical_review.json'
        saved_path.write_text(json.dumps(state), encoding='utf-8')
        restored = self.workflow(json.loads(saved_path.read_text(encoding='utf-8')))
        restored.recognize(self.roles)
        member = next(member for member in restored.world_result.walers if len(member.source_handles) == 2)
        self.assertEqual(restored.elevation('waler', member.id).value_mm, -1000)

    def test_source_and_missing_targets_are_rejected_before_parsing_without_mutation(self):
        source = self.subject_for(self.first)
        state = self.session.serialize_review_state()
        revision = self.session.revision
        snapshot = self.session.snapshot
        with patch.object(self.session.importer, 'convert') as recognize:
            for identifier in (source.member_id, 'missing'):
                for text in ('-1', '0', '', 'invalid'):
                    with self.subTest(identifier=identifier, text=text):
                        with self.assertRaisesRegex(DXFImportError, '重新選取目前'):
                            self.session.set_member_elevation('waler', identifier, text)
                        self.assertEqual(self.session.revision, revision)
                        self.assertEqual(self.session.serialize_review_state(), state)
                        self.assertEqual(self.session.snapshot, snapshot)
            recognize.assert_not_called()

    def test_failed_current_member_stage_does_not_commit(self):
        combined = next(member for member in self.session.world_result.walers if len(member.source_handles) == 2)
        state = self.session.serialize_review_state()
        revision = self.session.revision
        with patch.object(self.session.importer, 'convert', side_effect=RuntimeError('stage failed')):
            with self.assertRaisesRegex(RuntimeError, 'stage failed'):
                self.session.set_member_elevation('waler', combined.id, '-1')
        self.assertEqual(self.session.revision, revision)
        self.assertEqual(self.session.serialize_review_state(), state)

    def test_rejected_intermediate_owner_does_not_hide_a_qualified_source_assignment(self):
        from dataclasses import replace
        from dxf_import.member_elevations import elevation_identity
        from dxf_import.elevation_context import ElevationContext
        role, source = next((role, member) for role, member in self.session.world_result.source_member_catalogue
                            if role == 'waler' and member.source_handles == (self.first,))
        identity = elevation_identity(role, source)
        result = replace(self.session.world_result, walers=(), struts=(),
                         source_member_catalogue=((role, source),),
                         source_elevation_bindings=((identity, 'waler:REJECTED'),))
        elevations = MemberElevations()
        elevations.reconcile(result)
        elevations.initialize_fresh_subjects()
        self.assertNotIn(identity, elevations.source_bindings)
        self.assertEqual(elevations.reading(role, source.id).value_mm, 0)
        saved = MemberElevations(elevations.to_data())
        context = ElevationContext(tuple(saved.records.values()))
        self.assertEqual(context.reading(role, source).value_mm, 0)

    def test_restored_cache_cannot_reuse_connections_with_different_assignments(self):
        stale = self.session.world_result
        combined = next(member for member in stale.walers if len(member.source_handles) == 2)
        self.session.set_member_elevation('waler', combined.id, '-1')
        state = self.session.serialize_review_state()
        restored = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_state=state,
                                     initial_world_result=stale, resume_review=True)
        member = next(member for member in restored.world_result.walers if len(member.source_handles) == 2)
        self.assertEqual(restored.world_result.elevation_context.reading('waler', member).value_mm, -1000)
        support, = restored.world_result.struts
        self.assertNotIn(member.id, (support.from_waler, support.to_waler))

    def test_binding_decoder_rejects_duplicate_values_missing_owners_and_chains(self):
        import copy
        original = self.session.serialize_review_state()['center_elevations']
        binding = original['source_bindings']['owners'][0]
        for change in ('missing', 'duplicate', 'chain', 'version', 'duplicate_value'):
            data = copy.deepcopy(original)
            with self.subTest(change=change):
                if change == 'missing':
                    data['source_bindings']['owners'][0]['owner_identity'] = 'waler:MISSING'
                elif change == 'duplicate':
                    data['source_bindings']['owners'].append(dict(binding))
                elif change == 'chain':
                    data['source_bindings']['owners'].append(dict(binding, identity='waler:EXTRA',
                                                                  owner_identity=binding['identity']))
                elif change == 'version':
                    data['source_bindings']['format_version'] = True
                else:
                    owner = next(record for record in data['assignments'] if record['identity'] == binding['owner_identity'])
                    data['assignments'].append(dict(owner, identity=binding['identity']))
                with self.assertRaises(ValueError):
                    MemberElevations(data)

    def test_legacy_separated_sources_restore_before_final_dedup(self):
        first, second = self.subject_for(self.first), self.subject_for(self.second)
        self.assertTrue(first.catalogue_only)
        self.assertTrue(second.catalogue_only)
        self.assertEqual(len(self.session.world_result.walers), 2)
        self.restore_legacy_source_elevation(self.first, "-1.000")
        self.assertEqual(len(self.session.world_result.walers), 3)
        self.assertEqual(self.session.elevation("waler", self.subject_for(self.first).member_id).value_mm, -1000)
        self.assertEqual(self.session.elevation("waler", self.subject_for(self.second).member_id).value_mm, 0)
        # Candidate alternatives must not leak into the Project mapping port.
        values = self.session.result.project_elevation_values(self.session.serialize_review_state())
        self.assertEqual(set(values["waler"]), {member.id for member in self.session.world_result.walers})

    def test_existing_independent_sources_are_not_merged_after_edit_or_disk_resume(self):
        self.restore_legacy_source_elevation(self.first, "-1")
        self.session.set_member_elevation("waler", self.formal_for(self.second).id, "-1")
        self.session.recognize(self.roles)
        self.assertEqual(len(self.session.world_result.walers), 3)
        restored = self.workflow(self.session.serialize_review_state())
        restored.recognize(self.roles)
        self.assertEqual(len(restored.world_result.walers), 3)

    def test_hatch_boundary_suppression_is_scoped_before_it_discards_a_source(self):
        doc = ezdxf.readfile(self.path)
        doc.modelspace().delete_entity(doc.entitydb[self.second])
        hatch = doc.modelspace().add_hatch(dxfattribs={"layer": "WALE"})
        hatch.paths.add_polyline_path([(0, 0), (10000, 0), (10000, 350), (0, 350)], is_closed=True)
        hatch_handle = hatch.dxf.handle
        doc.saveas(self.path)
        self.session = self.workflow()
        self.session.recognize(self.roles)
        self.assertEqual(len(self.session.world_result.walers), 2)
        boundary = self.subject_for(self.first)
        self.assertTrue(boundary.catalogue_only)
        self.restore_legacy_source_elevation(self.first, "-0.001")
        self.assertEqual(len(self.session.world_result.walers), 3)
        self.assertTrue(any(member.source_handles == (hatch_handle,) and member.material_spec == "RC"
                            for member in self.session.world_result.walers))
        self.assertTrue(any(member.source_handles == (self.first,) for member in self.session.world_result.walers))
        self.session.set_member_elevation('waler', self.formal_for(self.first).id, '0')
        self.assertEqual(len(self.session.world_result.walers), 3)
        restored = self.workflow(self.session.serialize_review_state())
        restored.recognize(self.roles)
        self.assertEqual(len(restored.world_result.walers), 3)
        self.assertTrue(any(message.code == 'DUPLICATE_ENGINEERING_COMPONENT' for message in restored.world_result.messages))

    def test_other_plane_waler_never_contributes_terminal_side_evidence(self):
        self.restore_legacy_source_elevation(self.first, "-1")
        upper = next(member for member in self.session.world_result.walers if member.source_handles == (self.first,))
        lower = next(member for member in self.session.world_result.walers if member.source_handles == (self.second,))
        strut, = self.session.world_result.struts
        self.assertNotIn(upper.id, (strut.from_waler, strut.to_waler))
        self.assertIn(lower.id, (strut.from_waler, strut.to_waler))
        for point in strut.candidate_points:
            if point.point_type == "waler_intersection":
                self.assertNotIn(self.first, point.source_handles)

    def test_legacy_connected_independent_contours_restore_before_consolidation(self):
        from tests.dxf_waler_fixtures import add_waler_face
        doc = ezdxf.readfile(self.path)
        model = doc.modelspace()
        for entity in tuple(model.query('LWPOLYLINE[layer=="WALE"]')):
            model.delete_entity(entity)
        self.first = add_waler_face(model, (0, 0), (5000, 0), offset=(0, -350), dxfattribs={'layer': 'WALE'}).dxf.handle
        self.second = add_waler_face(model, (5000, 0), (10000, 0), offset=(0, -350), dxfattribs={'layer': 'WALE'}).dxf.handle
        add_waler_face(model, (0, 5000), (10000, 5000), offset=(0, 350), dxfattribs={'layer': 'WALE'})
        doc.saveas(self.path)
        self.session = self.workflow()
        self.session.recognize(self.roles)
        selected = self.subject_for(self.first)
        self.assertIsNotNone(selected)
        self.assertIsNotNone(self.subject_for(self.second))
        self.restore_legacy_source_elevation(self.first, '-1')
        self.assertTrue(any(member.source_handles == (self.first,) for member in self.session.world_result.walers))
        self.assertTrue(any(member.source_handles == (self.second,) for member in self.session.world_result.walers))
