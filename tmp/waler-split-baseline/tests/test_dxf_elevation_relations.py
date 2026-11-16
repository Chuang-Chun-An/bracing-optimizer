from dataclasses import replace
import unittest

from dxf_import.candidate_points import (associate_components_to_struts, connect_components_to_walers,
                                         attach_corner_braces_to_struts)
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord, elevation_identity
from dxf_import.models import Beam, Brace, Column, CornerBrace, GeometryTolerances, Strut, Waler
from dxf_import.support_pairing import detect_double_support_candidates
from dxf_import.validation import validate_duplicate_engineering_members
from dxf_import.elevation_relations import revalidate_elevation_relations


def auxiliary(cls, identifier, start, end, **changes):
    return cls(id=identifier, start=start, end=end, source_layer='L', source_handles=(identifier,),
               source_entity_types=('LINE',), recognition_method='existing_centerline',
               centerline_computed=False, source_width=0., confidence=1., **changes)


def strut(identifier='S1', y=0.):
    return Strut(identifier, (0., y), (5000., y), 'L', (identifier,), ('LINE',),
                 'existing_centerline', False, 0., 'W1', 'W2', 1.)


def context(*facts):
    return ElevationContext(tuple(ElevationRecord(elevation_identity(role, member), role,
                                                  role + ':' + '|'.join(member.source_handles),
                                                  'beam' if role == 'beam' else 'primary_support', value)
                                  for role, member, value in facts))


class ElevationRelationTests(unittest.TestCase):
    def test_manual_corner_target_is_retained_without_selecting_another_plane(self):
        from tests.test_dxf_corner_brace_repair import CornerBraceRepairWorkflowTests
        from tests.test_dxf_member_elevations import workflow
        session, target = CornerBraceRepairWorkflowTests()._workflow()
        plan = session.plan_corner_brace_repair(target.key)
        session.commit_corner_brace_repair(plan, plan.candidates[0].id)
        original = next(corner for corner in session.world_result.corner_braces if corner.id == target.member_id)
        provenance = original.repair_provenance
        session.set_member_elevation('corner_brace', original.id, '-1')
        changed = next(corner for corner in session.world_result.corner_braces if corner.id == original.id)
        self.assertEqual(changed.repair_provenance, provenance)
        self.assertFalse(any(connection.corner_brace_id == original.id for connection in session.world_result.corner_brace_connections))
        self.assertTrue(any(message.code == 'ELEVATION_RELATION_REQUIRES_REVIEW' for message in session.world_result.messages))
        self.assertFalse(session.world_result.can_import)
        saved = session.serialize_review_state()
        self.assertTrue(any(override.get('corner_brace_repair') == __import__('dataclasses').asdict(provenance)
                            for override in saved['manual_overrides']))
        restored = workflow(session.world_result, initial_state=saved, resume_review=True)
        restored.set_member_elevation('corner_brace', original.id, '0')
        self.assertTrue(any(connection.corner_brace_id == original.id for connection in restored.world_result.corner_brace_connections))
        self.assertEqual(next(corner for corner in restored.world_result.corner_braces if corner.id == original.id).repair_provenance, provenance)

    def test_failed_manual_relation_replay_retains_the_complete_input(self):
        from tests.test_dxf_member_elevations import result, waler
        from dxf_import.models import SourceManualOverride
        from dxf_import.source_exclusion import replay_manual_overrides, capture_manual_overrides
        override = SourceManualOverride('waler', ('HW',), display_id='W1', has_waler_contact_input=True,
                                        original_backfill_mm=0., adopted_backfill_mm=-1.,
                                        original_waler_width_mm=400., adopted_waler_width_mm=400.)
        current = result(walers=(waler(),), elevation_context=ElevationContext(fresh=True))
        replayed, report = replay_manual_overrides(current, (override,))
        self.assertTrue(report.needs_review)
        self.assertEqual(replayed.pending_manual_overrides, (override,))
        self.assertIn(override, capture_manual_overrides(replayed))
        self.assertFalse(replayed.can_import)

    def test_endpoint_candidates_and_saved_pairs_are_both_qualified(self):
        first = auxiliary(Waler, 'W1', (0., -1000.), (0., 1000.))
        other_plane = replace(first, id='W0', source_handles=('W0',))
        last = auxiliary(Waler, 'W2', (5000., -1000.), (5000., 1000.))
        member = strut()
        brace = Brace('B1', member.start, member.end, 'L', ('B1',), ('LINE',),
                      'existing_centerline', False, 0., 'W1', 'W2', 1.)
        heights = context(('waler', first, 0), ('waler', other_plane, 1), ('waler', last, 0),
                          ('strut', member, 0), ('brace', brace, 0))
        supports, _, messages = connect_components_to_walers((member,), (), (other_plane, first, last),
                                                              elevation_context=heights)
        self.assertEqual((supports[0].from_waler, supports[0].to_waler), ('W1', 'W2'))
        self.assertFalse(any(message.code == 'AMBIGUOUS_WALER_CONNECTION' for message in messages))
        _, braces, _ = connect_components_to_walers((), (brace,), (other_plane, first, last),
                                                    committed_connections={'B1': ('W0', 'W2')},
                                                    elevation_context=heights)
        self.assertFalse(braces[0].has_formal_connection)
        self.assertEqual((braces[0].from_waler, braces[0].to_waler), ('', ''))

    def test_review_automatic_relation_reselects_existing_same_plane_alternatives(self):
        from tests.test_dxf_member_elevations import result, workflow
        first=auxiliary(Waler,'W1',(0.,-1000.),(0.,1000.))
        last=auxiliary(Waler,'W2',(5000.,-1000.),(5000.,1000.))
        alternatives=(replace(first,id='W0',source_handles=('W0',)),
                      replace(last,id='W3',source_handles=('W3',)))
        session=workflow(result(walers=(first,last,*alternatives),struts=(strut(),)))
        for member in alternatives:
            session.set_member_elevation('waler',member.id,'0.001')
        self.assertEqual((session.world_result.struts[0].from_waler,session.world_result.struts[0].to_waler),('W1','W2'))
        session.set_member_elevation('strut','S1','0.001')
        self.assertEqual((session.world_result.struts[0].from_waler,session.world_result.struts[0].to_waler),('W0','W3'))

    def test_crossing_and_brace_contact_do_not_cross_planes_or_add_brace_station(self):
        support = strut()
        beam = auxiliary(Beam, 'BM1', (1000., -1000.), (1000., 1000.))
        brace = Brace('B1', (0., 500.), (5000., 500.), 'L', ('B1',), ('LINE',),
                      'existing_centerline', False, 0., 'W1', 'W2', 1.)
        heights = context(('strut', support, 1), ('beam', beam, 0), ('brace', brace, 0))
        supports, _, beams, _, _ = associate_components_to_struts((support,), (), (beam,),
                                                                 braces=(brace,), elevation_context=heights)
        self.assertEqual(supports[0].beam_positions, ())
        self.assertEqual(beams[0].crossings, ())
        self.assertEqual(len(beams[0].brace_contacts), 1)
        heights = context(('strut', support, 0), ('beam', beam, 0), ('brace', brace, 1))
        supports, _, beams, _, _ = associate_components_to_struts((support,), (), (beam,),
                                                                 braces=(brace,), elevation_context=heights)
        self.assertEqual(supports[0].beam_positions, (1000.,))
        self.assertEqual(beams[0].brace_contacts, ())

    def test_saved_joist_pair_rechecks_both_slots_and_finite_current_geometry(self):
        support = strut()
        column = auxiliary(Column, 'C1', (1259., -50.), (1259., 50.))
        beams = tuple(auxiliary(Beam, 'BM' + str(slot), (station, -1000.), (station, 1000.),
                                joist_assembly_key='ROOT', joist_axis_slot=slot)
                      for slot, station in enumerate((1000., 1518.)))
        # A pair shares one source root; slots retain distinct identities.
        beams = tuple(replace(beam, source_handles=('ROOT',)) for beam in beams)
        heights = context(('strut', support, 0), *(('beam', beam, 0) for beam in beams))
        supports, _, saved, _, messages = associate_components_to_struts((support,), (column,), beams,
                                                                         elevation_context=heights)
        self.assertEqual(supports[0].beam_positions, (1000., 1518.))
        self.assertFalse(any(message.severity == 'error' for message in messages))
        changed = context(('strut', support, 0), ('beam', beams[0], 0), ('beam', beams[1], 1))
        supports, _, rejected, _, messages = associate_components_to_struts((support,), (column,), saved,
                                                                            elevation_context=changed)
        self.assertEqual(supports[0].beam_positions, ())
        self.assertTrue(all(not beam.crossings for beam in rejected))
        self.assertTrue(any(message.code == 'BIM_JOIST_PAIR_UNPAIRED' for message in messages))
        moved = strut(y=2000.)
        supports, _, rejected, _, _ = associate_components_to_struts((moved,), (column,), saved,
                                                                     elevation_context=heights)
        self.assertEqual(supports[0].beam_positions, ())

    def test_column_rule_is_unchanged_while_pair_and_duplicate_require_same_height(self):
        first, second = strut(), strut('S2')
        column = auxiliary(Column, 'C1', (1000., -50.), (1000., 50.))
        heights = context(('strut', first, 0), ('strut', second, 1))
        self.assertEqual(detect_double_support_candidates((first, second), elevation_context=heights), ())
        self.assertEqual(validate_duplicate_engineering_members(((first, second),), GeometryTolerances(),
                                                                 elevation_context=heights), ())
        first_result = associate_components_to_struts((first, second), (column,), (), elevation_context=heights)
        baseline = associate_components_to_struts((first, second), (column,), ())
        self.assertEqual(first_result[1], baseline[1])
        same = context(('strut', first, 0), ('strut', second, 0))
        self.assertTrue(validate_duplicate_engineering_members(((first, second),), GeometryTolerances(),
                                                                elevation_context=same))

    def test_explicit_pair_loses_shared_effects_and_never_selects_a_third_partner(self):
        from tests.test_dxf_member_elevations import result, workflow
        from dxf_import.models import ManualDoubleSupportPair
        supports = (strut(), strut('S2', 1000.), strut('S3', -1000.))
        walers = (auxiliary(Waler, 'W1', (0., -2000.), (0., 2000.)),
                  auxiliary(Waler, 'W2', (5000., -2000.), (5000., 2000.)))
        column = replace(auxiliary(Column, 'C1', (1259., 100.), (1259., 900.)), source_width=800.)
        heights = context(*(('strut', member, 0) for member in supports),
                          *(('waler', member, 0) for member in walers))
        current = revalidate_elevation_relations(result(walers=walers, struts=supports, columns=(column,),
                                                        elevation_context=heights), GeometryTolerances())
        session = workflow(current)
        candidate = next(candidate for candidate in current.double_support_candidates
                         if {candidate.first_strut_id, candidate.second_strut_id} == {'S1', 'S2'})
        definition = ManualDoubleSupportPair(supports[0].source_handles, supports[1].source_handles)
        draft = session.add_double_support_to_draft(session.double_support_settings_draft(), definition)
        session.commit_double_support_settings(draft)
        self.assertEqual(sum('C1' in member.associated_columns for member in session.world_result.struts), 2)
        decision = session.manual_double_support_data
        session.set_member_elevation('strut', 'S2', '.001')
        self.assertEqual(session.manual_double_support_data, decision)
        self.assertFalse(any(candidate.is_formally_accepted for candidate in session.world_result.double_support_candidates))
        self.assertEqual(sum('C1' in member.associated_columns for member in session.world_result.struts), 1)
        self.assertTrue(any(message.code == 'MANUAL_DOUBLE_SUPPORT_INVALID' for message in session.world_result.messages))
        self.assertFalse(session.world_result.double_support_settings[0].valid)
        revision = session.revision
        draft = session.remove_double_support_from_draft(session.double_support_settings_draft(), definition, origin='manual')
        session.commit_double_support_settings(draft)
        self.assertTrue(all(value is False for value in session.double_support_decisions.values()))
        self.assertFalse(any(message.code == 'MANUAL_DOUBLE_SUPPORT_INVALID' for message in session.world_result.messages))

    def test_corner_attachment_requires_the_corner_host_and_waler_to_share_a_plane(self):
        support = strut()
        waler = auxiliary(Waler, 'W1', (0., -2000.), (0., 2000.))
        corner = auxiliary(CornerBrace, 'CB1', (0., 1000.), (1000., 0.))
        for corner_mm, support_mm, waler_mm, expected in ((0, 0, 0, 1000.), (1, 0, 0, 0.),
                                                         (0, 1, 0, 0.), (0, 0, 1, 0.)):
            with self.subTest(heights=(corner_mm, support_mm, waler_mm)):
                heights = context(('strut', support, support_mm), ('waler', waler, waler_mm),
                                  ('corner_brace', corner, corner_mm))
                attached, = attach_corner_braces_to_struts((support,), (waler,), (corner,), elevation_context=heights)
                self.assertEqual(attached.from_brace_to_waler_end_len, expected)

    def test_other_plane_corner_template_can_repair_a_target_on_its_own_plane(self):
        from tests.test_dxf_corner_brace_repair import _result
        from tests.test_dxf_member_elevations import workflow
        current, target = _result()
        extra_walers = tuple(replace(member, id=identifier, source_handles=('OTHER-' + identifier,))
                             for member, identifier in zip(current.walers, ('W3', 'W4')))
        session = workflow(replace(current, walers=(*current.walers, *extra_walers)))
        for role, identifier in (('waler', 'W3'), ('waler', 'W4'), ('strut', 'S2'), ('corner_brace', 'CB10')):
            session.set_member_elevation(role, identifier, '-1')
        target = next(item for item in session.review_items if item.member_id == 'CB71')
        plan = session.plan_corner_brace_repair(target.key)
        self.assertTrue(plan.candidates)
        self.assertTrue(any(reference.member_id == 'CB10' for reference in plan.candidates[0].primary_references))
        session.commit_corner_brace_repair(plan, plan.candidates[0].id)
        adopted = next(connection for connection in session.world_result.corner_brace_connections
                       if connection.corner_brace_id == 'CB71')
        self.assertEqual((adopted.strut_id, adopted.waler_id), ('S1', 'W1'))
