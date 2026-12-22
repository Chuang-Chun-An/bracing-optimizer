"""Existing design keys survive only current, uniquely proved Body bindings."""
import copy
from dataclasses import asdict, replace
import json
import logging
import unittest

from bracing_optimizer.domain.member_elevation import same_member_elevation
from bracing_optimizer.domain.member_design import (
    MemberAssignment, MemberDesignSettings, MemberDesignZone, MemberForm, ZoneForms,
)
from dxf_import.corner_brace_elevation import _produce_corner_brace_elevation_bindings
from dxf_import.design_zones import ReviewDesignState, design_entries
from dxf_import.design_zone_annotation_projection import review_zone_geometry
from dxf_import.member_design_projection import (
    review_design_elevations, review_design_key, validate_review_design_projection,
)
from dxf_import.member_elevations import MemberElevations, elevation_identity
from dxf_import.validation import build_review_items
from tests.test_corner_brace_elevation_transition import transition_pair


class CornerBraceDesignOwnerTests(unittest.TestCase):
    def fixture(self, *, status='active', value=1375):
        saved, current, record, kwargs = transition_pair()
        record = replace(record, status=status)
        state = MemberElevations()
        state.records[record.identity] = record
        current = _produce_corner_brace_elevation_bindings(current, (record,), _saved_result=saved, **kwargs)
        current = replace(current, messages=())
        settings = MemberDesignSettings(
            forms=(MemberForm('C-T1', 'corner_brace'),),
            zones=(MemberDesignZone('Z1', 'User zone', value, ZoneForms(corner_brace='C-T1')),),
            assignments=(MemberAssignment('corner_brace', record.identity, 'Z1'),))
        key = elevation_identity('corner_brace', current.corner_braces[0])
        self.assertEqual(key, dict(current.source_elevation_bindings)[record.identity])
        return current, state, settings, record, key

    def test_current_owner_reads_original_key_height_entries_and_annotation_without_mutation(self):
        result, state, settings, record, key = self.fixture()
        before = copy.deepcopy((asdict(result), state.to_data(), settings.to_data()))
        self.assertEqual(record.identity, review_design_key(settings, 'corner_brace', key, result.source_elevation_bindings))
        projected = review_design_elevations(state, result, settings)
        self.assertEqual(1375, projected.reading('corner_brace', 'CB1').value_mm)
        self.assertEqual(replace(record, identity=key), projected.records[key])
        items = build_review_items(result)
        entries = [e for e in design_entries(result, items, ReviewDesignState(settings)) if e.role == 'corner_brace']
        self.assertEqual(1, len(entries))
        self.assertEqual((record.identity, 'CB1', 'Z1', True),
            (entries[0].key, entries[0].member_id, entries[0].zone_id, entries[0].eligible))
        facts = [f for f in review_zone_geometry(result, settings) if f.member_key[0] == 'corner_brace']
        self.assertEqual(1, len(facts))
        self.assertEqual(before, (asdict(result), state.to_data(), settings.to_data()))
        serialized = json.loads(json.dumps(projected.to_data()))
        validate_review_design_projection(settings, serialized)
        self.assertEqual(projected.to_data(), MemberElevations(serialized).to_data())

    def test_saved_or_local_alias_is_not_current_proof(self):
        result, state, settings, record, key = self.fixture()
        state.source_bindings[record.identity] = key
        missing = replace(result, source_elevation_bindings=())
        projected = review_design_elevations(state, missing, settings)
        self.assertFalse(projected.reading('corner_brace', 'CB1').is_set)
        self.assertEqual(record, projected.records[record.identity])
        self.assertEqual(key, review_design_key(settings, 'corner_brace', key))

    def test_multiple_keys_non_bijective_and_other_roles_are_not_guessed(self):
        result, _state, settings, record, key = self.fixture()
        direct = replace(settings, assignments=(*settings.assignments, MemberAssignment('corner_brace', key, 'Z1')))
        self.assertIsNone(review_design_key(direct, 'corner_brace', key, result.source_elevation_bindings))
        self.assertIsNone(review_design_key(settings, 'corner_brace', key,
            (*result.source_elevation_bindings, (record.identity, 'other-owner'))))
        for role in ('waler', 'strut', 'brace', 'beam'):
            self.assertEqual(key, review_design_key(settings, role, key, result.source_elevation_bindings))

    def test_clear_and_requires_review_survive_passive_projection(self):
        result, state, settings, record, key = self.fixture(status='requires_review')
        projected = review_design_elevations(state, result, settings)
        self.assertEqual(replace(record, identity=key), projected.records[key])
        self.assertFalse(projected.reading('corner_brace', 'CB1').is_set)
        explicit = review_design_elevations(state, result, settings, reset_keys=frozenset({record.identity}))
        self.assertEqual(1375, explicit.reading('corner_brace', 'CB1').value_mm)
        for cleared in (replace(settings, assignments=()),
                        replace(settings, zones=(replace(settings.zones[0], elevation_mm=None),))):
            self.assertFalse(review_design_elevations(state, result, cleared).reading('corner_brace', 'CB1').is_set)

    def test_proven_design_owner_does_not_confirm_changed_terminal_evidence(self):
        from dxf_import.review_confirmation import confirm_review_item, review_item_is_confirmed
        result, _state, _settings, _record, _key = self.fixture()
        item, = (i for i in build_review_items(result) if i.role == 'corner_brace')
        confirmed = confirm_review_item(result, item)
        self.assertTrue(review_item_is_confirmed(result, item, confirmed))
        member, = result.corner_braces
        changed = replace(result, corner_braces=(replace(member, body_geometry_evidence=replace(
            member.body_geometry_evidence, terminal_plate_evidence=(((0., 0.), (0., 300.)),))),))
        self.assertFalse(review_item_is_confirmed(changed, item, confirmed))

    def test_engineering_data_display_reads_the_same_original_zone(self):
        from types import SimpleNamespace
        from dxf_import.dialog import DXFImportDialog
        result, _state, settings, _record, _key = self.fixture()
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_workflow = SimpleNamespace(world_result=result,
            support_design_state=ReviewDesignState(settings), _uses_member_design=lambda: True)
        design = dialog._support_design_for_member(result.corner_braces[0])
        self.assertEqual(('Z1', 'User zone', 1375), (design.zone_id, design.zone_name, design.elevation_mm))


class Y1ADesignOwnerResumeTests(unittest.TestCase):
    def test_disk_resume_preserves_all_original_corner_assignments_and_elevations(self):
        from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
        from dxf_import.review_workflow import DXFReviewWorkflow
        from tests.sample_dxf_assets import Y1A_DXF_PATH
        from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles
        if not Y1A_DXF_PATH.is_file():
            self.skipTest('Y1A DXF asset unavailable')
        session = DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
            support_design_enabled=True, support_design_version=2)
        logger = logging.getLogger('ezdxf')
        self.addCleanup(logger.setLevel, logger.level)
        logger.setLevel(logging.ERROR)
        session.recognize(_internal_layer_roles(session.importer, Y1A_LAYER_MAPPING))
        settings = session.support_design_state.settings
        state = json.loads(json.dumps(session.serialize_review_state()))
        resumed = DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
            initial_state=state, resume_review=True, support_design_enabled=True, support_design_version=2)
        resumed.recognize(session.layer_roles)
        self.assertEqual(settings, resumed.support_design_state.settings)
        self.assertEqual(52, len(resumed.world_result.corner_braces))
        self.assertEqual(52, len(resumed.world_result.corner_brace_connections))
        self.assertFalse(resumed.missing_elevations())
        elevations = resumed._elevation_state()
        for member in resumed.world_result.corner_braces:
            self.assertEqual(0, elevations.reading('corner_brace', member.id).value_mm)
        self.assertEqual(0, resumed.elevation('corner_brace', resumed.world_result.corner_braces[0].id).value_mm)
        entries = [e for e in resumed.support_design_entries() if e.role == 'corner_brace']
        self.assertEqual(52, len(entries))
        self.assertTrue(all(e.member_id and e.eligible and e.zone_id for e in entries))
        self.assertEqual({a.member_id for a in settings.assignments if a.role == 'corner_brace'}, {e.key for e in entries})
        saved = resumed.serialize_review_state()
        validate_review_design_projection(settings, saved['center_elevations'])
        from dxf_import.member_design_port import project_member_design_values
        handed, values = project_member_design_values(resumed.result, saved)
        self.assertEqual(settings, handed)
        self.assertEqual({e.key: e.member_id for e in entries}, values['corner_brace'])
        self.assert_post_commit_elevations_agree(session)
        self.assert_post_commit_elevations_agree(resumed)
        # Same original design key -> same effective value before and after the disk Resume.
        def by_key(workflow):
            return {e.key: (workflow.elevation('corner_brace', e.member_id).value_mm,
                            workflow.elevation('corner_brace', e.member_id).requires_review)
                    for e in workflow.support_design_entries() if e.role == 'corner_brace'}
        self.assertEqual(52, len(by_key(session)))
        self.assertEqual(by_key(session), by_key(resumed))

    def assert_post_commit_elevations_agree(self, workflow):
        """Task 4.2: the Workflow resolver and the World context give one effective state.

        Records are not compared literally; only effective value / review status and the
        final CornerBrace relationships that consume them.
        """
        world = workflow.world_result
        effective = workflow._elevation_state()
        readings = {}
        for role, members in (('corner_brace', world.corner_braces), ('waler', world.walers),
                              ('strut', world.struts)):
            for member in members:
                own, context = effective.reading(role, member.id), world.elevation_context.reading(role, member)
                self.assertEqual((own.value_mm, own.requires_review), (context.value_mm, context.requires_review),
                                 (role, member.id))
                readings[role, member.id] = own
        for connection in world.corner_brace_connections:
            corner = readings['corner_brace', connection.corner_brace_id]
            self.assertTrue(same_member_elevation(corner, readings['waler', connection.waler_id]), connection)
            self.assertTrue(same_member_elevation(corner, readings['strut', connection.strut_id]), connection)


if __name__ == '__main__':
    unittest.main()
