"""Saved Beam owners survive sequential deduplication, not partial adoption."""
import copy
from dataclasses import replace
from itertools import permutations
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import DXFImportError, GeometryTolerances
from dxf_import.recognition import _Candidate, _deduplicate_candidates
from dxf_import.review_workflow import DXFReviewWorkflow


def candidate(handle):
    return _Candidate((0., 0.), (1000., 0.), 'parallel_edges_midline', True,
                      100., 1., 'BEAM', {handle}, {'INSERT'}, [], {'beam:' + handle}, [])


def context(handles=('A', 'B', 'C'), value=-1200):
    owner = 'beam:' + '|'.join(handles)
    return ElevationContext(
        records=(ElevationRecord(owner, 'beam', owner, 'beam', value, 'active'),),
        preserved_subjects=frozenset((owner,)),
        source_bindings=tuple(('beam:' + h, owner) for h in handles),
        prepare_unassigned_sources=True,
    )


def deduplicate(values, current, role='beam'):
    return _deduplicate_candidates(values, role, GeometryTolerances(), current)[0]


class BeamElevationReassemblyTests(unittest.TestCase):
    def test_three_and_four_sources_keep_complete_owner_in_all_input_orders(self):
        for handles in (('A', 'B', 'C'), ('A', 'B', 'C', 'D')):
            for value in (0, -1200):
                current = context(handles, value)
                for order in permutations(handles):
                    with self.subTest(handles=order, value=value):
                        before = copy.deepcopy(current)
                        kept = deduplicate([candidate(h) for h in order], current)
                        self.assertEqual(len(kept), 1)
                        self.assertEqual(kept[0].handles, set(handles))
                        self.assertEqual(current.reading('beam', kept[0]).value_mm, value)
                        self.assertEqual(current, before)
                        self.assertEqual(set(kept[0].elevation_sources), {'beam:' + h for h in handles})

    def test_partial_group_never_gets_complete_owners_setting(self):
        current = context(('A', 'B', 'C', 'D'))
        kept = deduplicate([candidate(h) for h in ('A', 'B', 'C')], current)
        self.assertFalse(any(m.handles == {'A', 'B', 'C', 'D'} for m in kept))
        self.assertTrue(all(current.reading('beam', m).value_mm is None
                            for m in kept if len(m.handles) > 1))

    def test_missing_binding_or_containment_alone_cannot_extend_merge(self):
        for bindings in ((), context().source_bindings[:-1]):
            current = replace(context(), source_bindings=bindings)
            kept = deduplicate([candidate(h) for h in ('A', 'B', 'C')], current)
            self.assertGreater(len(kept), 1)

    def test_unavailable_owner_or_constituent_does_not_extend_merge(self):
        for key in ('beam:A', 'beam:A|B', 'beam:A|B|C'):
            current = replace(context(), unavailable_subjects=frozenset((key,)))
            kept = deduplicate([candidate(h) for h in ('A', 'B', 'C')], current)
            self.assertGreater(len(kept), 1)

    def test_cleared_requires_review_and_dormant_values_do_not_extend_merge(self):
        for value, status in ((None, 'active'), (0, 'requires_review'), (0, 'dormant')):
            current = context()
            current = replace(current, records=(replace(current.records[0], value_mm=value, status=status),))
            kept = deduplicate([candidate(h) for h in ('A', 'B', 'C')], current)
            self.assertGreater(len(kept), 1)

    def test_different_owner_or_elevation_is_not_joined(self):
        first = context(('A', 'B'))
        for value in (-1200, 0):
            other = ElevationRecord('beam:C', 'beam', 'beam:C', 'beam', value, 'active')
            current = replace(first, records=(*first.records, other),
                preserved_subjects=first.preserved_subjects | {'beam:C'})
            kept = deduplicate([candidate(h) for h in ('A', 'B', 'C')], current)
            self.assertEqual(len(kept), 2)

    def test_conflicting_binding_does_not_use_last_match(self):
        current = context()
        other = ElevationRecord('beam:X', 'beam', 'beam:X', 'beam', 0, 'active')
        current = replace(current, records=(*current.records, other),
            source_bindings=(*current.source_bindings, ('beam:C', 'beam:X')))
        self.assertGreater(len(deduplicate([candidate(h) for h in ('A', 'B', 'C')], current)), 1)

    def test_overlapping_independent_source_or_duplicate_identity_blocks_extension(self):
        current = context()
        for altered, extra in ((replace(current, preserved_subjects=current.preserved_subjects | {'beam:A'}), []),
                               (current, [candidate('A')])):
            kept = deduplicate([candidate(h) for h in ('A', 'B', 'C')] + extra, altered)
            self.assertFalse(any(m.handles == {'A', 'B', 'C'} for m in kept))

    def test_axis_and_path_geometry_gates_are_not_bypassed(self):
        for points in (((0., 500.), (1000., 500.)),
                       ((0., 0.), (500., 500.), (1000., 0.))):
            values = [candidate(h) for h in ('A', 'B', 'C')]
            values[-1].path_points = points
            if len(points) == 2:
                values[-1].start, values[-1].end = points
            kept = deduplicate(values, context())
            self.assertGreater(len(kept), 1)

    def test_no_saved_owner_and_other_roles_keep_original_behavior(self):
        self.assertEqual(len(deduplicate([candidate(h) for h in ('A', 'B', 'C')],
            ElevationContext(prepare_unassigned_sources=True))), 1)
        current = context()
        for role in ('waler', 'strut', 'brace', 'corner_brace'):
            other = replace(current,
                records=tuple(replace(r, identity=r.identity.replace('beam:', role + ':'), role=role,
                    source_identity=r.source_identity.replace('beam:', role + ':')) for r in current.records),
                source_bindings=tuple((s.replace('beam:', role + ':'), o.replace('beam:', role + ':'))
                    for s, o in current.source_bindings))
            self.assertGreater(len(deduplicate([candidate(h) for h in ('A', 'B', 'C')], other, role)), 1)

    def test_proof_is_source_preparation_only_and_rejects_joist_slots(self):
        current = context()
        self.assertEqual(replace(current, prepare_unassigned_sources=False)._beam_reassembly_owners(
            [candidate(h) for h in ('A', 'B', 'C')]), {})
        values = [candidate(h) for h in ('A', 'B', 'C')]
        values[-1].joist_assembly_key = 'paired-root'
        values[-1].joist_axis_slot = 0
        self.assertEqual(current._beam_reassembly_owners(values), {})


class BeamReassemblyWorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'beams.dxf'
        doc = ezdxf.new('R2018')
        self.roles = {'W': 'waler', 'S': 'strut', 'B': 'beam'}
        for layer in self.roles:
            doc.layers.new(layer)
        model = doc.modelspace()
        for y in (0., 5000.):
            model.add_lwpolyline([(0., y), (10000., y), (10000., y + 350.), (0., y + 350.)],
                                 close=True, dxfattribs={'layer': 'W'})
        model.add_line((5000., 350.), (5000., 5000.), dxfattribs={'layer': 'S'})
        block = doc.blocks.new('BEAM')
        block.add_lwpolyline([(-500., 0.), (500., 0.), (500., 100.), (-500., 100.)], close=True)
        self.groups = tuple(tuple(model.add_blockref('BEAM', (5000., y),
            dxfattribs={'layer': 'B'}).dxf.handle for _ in range(count))
            for count, y in ((3, 2000.), (4, 3500.)))
        doc.saveas(self.path)

    def session(self, **options):
        return DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
            support_design_enabled=True, support_design_version=2, **options)

    def fresh(self):
        session = self.session()
        session.recognize(self.roles)
        self.assertEqual({tuple(sorted(m.source_handles)) for m in session.world_result.beams},
                         {tuple(sorted(g)) for g in self.groups})
        return session

    def test_fresh_cached_and_disk_keep_exact_members_settings_and_bindings(self):
        fresh = self.fresh()
        settings = fresh.support_design_state.settings
        fresh.set_support_design_settings(replace(settings,
            beam_settings=tuple(replace(b, elevation_mm=-1200) for b in settings.beam_settings)),
            expected_revision=fresh.revision, source_fingerprint=fresh.importer.source_fingerprint)
        state = json.loads(json.dumps(fresh.serialize_review_state()))
        before = copy.deepcopy(state)
        source_bytes = self.path.read_bytes()
        for cache in (fresh.world_result, None):
            with self.subTest(cached=cache is not None):
                resumed = self.session(initial_state=state, initial_world_result=cache, resume_review=True)
                if resumed.world_result is None:
                    resumed.recognize(self.roles)
                for name in ('walers', 'struts', 'beams', 'source_member_catalogue',
                             'source_elevation_bindings', 'messages', 'component_associations'):
                    self.assertEqual(getattr(resumed.world_result, name), getattr(fresh.world_result, name), name)
                self.assertEqual(resumed.support_design_state.settings, fresh.support_design_state.settings)
                self.assertEqual(resumed.member_elevations.to_data(), fresh.member_elevations.to_data())
                self.assertTrue(all(resumed.elevation('beam', m.id).value_mm == -1200
                                    for m in resumed.world_result.beams))
                # Only real original source aliases are published, no A|B intermediates.
                self.assertEqual({s for s, _ in resumed.world_result.source_elevation_bindings if s.startswith('beam:')},
                                 {'beam:' + h for group in self.groups for h in group})
        self.assertEqual(state, before)
        self.assertEqual(self.path.read_bytes(), source_bytes)

    def test_changed_source_fingerprint_cannot_authorize_saved_elevation(self):
        fresh = self.fresh()
        state = fresh.serialize_review_state()
        doc = ezdxf.readfile(self.path)
        doc.entitydb[self.groups[0][-1]].dxf.insert = (8000., 2500.)
        doc.saveas(self.path)
        before = copy.deepcopy(state)
        # The existing v2 recovery guard rejects changed content even before
        # recognition. The new dedup path must not bypass that earlier gate.
        with self.assertRaisesRegex(DXFImportError, '來源已變更'):
            self.session(initial_state=state, resume_review=True)
        self.assertEqual(state, before)

    def test_failure_abort_and_stale_publish_do_not_mutate_live(self):
        fresh = self.fresh()
        before = fresh.serialize_review_state()
        world, result, revision = fresh.world_result, fresh.result, fresh.revision
        original = ElevationContext._beam_reassembly_owners
        calls = []

        def fail(current, members):
            answer = original(current, members)
            calls.append(bool(answer))
            raise RuntimeError('cancel Beam preparation')

        with patch.object(ElevationContext, '_beam_reassembly_owners', fail):
            with self.assertRaisesRegex(RuntimeError, 'cancel Beam preparation'):
                fresh.recognize(self.roles)
        self.assertIn(True, calls)
        self.assertEqual(fresh.serialize_review_state(), before)
        self.assertIs(fresh.world_result, world)
        self.assertIs(fresh.result, result)
        self.assertEqual(fresh.revision, revision)

        def stale(current, members):
            answer = original(current, members)
            # Simulate a concurrent revision, not a prepared-side write.
            fresh.revision += 1
            return answer

        with patch.object(ElevationContext, '_beam_reassembly_owners', stale):
            with self.assertRaisesRegex(DXFImportError, 'Review 已變更'):
                fresh.recognize(self.roles)
        self.assertIs(fresh.world_result, world)
        self.assertIs(fresh.result, result)
        self.assertEqual(fresh.support_design_state.settings.to_data(), before['support_design_settings'])
        self.assertEqual(fresh.member_elevations.to_data(), before['center_elevations'])

    def test_fingerprint_changed_during_preparation_rejects_publish(self):
        fresh = self.fresh()
        before = fresh.serialize_review_state()
        world, result = fresh.world_result, fresh.result
        original = ElevationContext._beam_reassembly_owners

        def changed(current, members):
            answer = original(current, members)
            fresh.importer._source_fingerprint = 'changed during prepare'
            return answer

        with patch.object(ElevationContext, '_beam_reassembly_owners', changed):
            with self.assertRaisesRegex(DXFImportError, 'Review 已變更'):
                fresh.recognize(self.roles)
        self.assertIs(fresh.world_result, world)
        self.assertIs(fresh.result, result)
        self.assertEqual(fresh.support_design_state.settings.to_data(), before['support_design_settings'])
        self.assertEqual(fresh.member_elevations.to_data(), before['center_elevations'])


if __name__ == '__main__':
    unittest.main()
