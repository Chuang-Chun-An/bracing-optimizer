"""Candidate settings persist without granting formal Waler authority."""
import copy
from dataclasses import replace
import json
import unittest

from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.initial_design_settings import initialize_design_settings
from dxf_import.member_design_projection import review_design_elevations
from dxf_import.member_elevations import ElevationRecord, MemberElevations, elevation_identity
from dxf_import.models import ExcludedSource
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _Candidate, _deduplicate_candidates
from dxf_import.review_workflow import DXFReviewWorkflow
from unittest.mock import patch
from tests import test_dxf_waler_loose_line_integration as loose_fixture


class WalerCandidateInitialDesignTests(unittest.TestCase):
    def setUp(self):
        self.fixture = loose_fixture.LooseLineImporterTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def fresh(self, *, layer='W'):
        fixture = self.fixture
        block = fixture.doc.blocks.new('ROOT')
        block.add_line((0., 0.), (20000., 0.))
        block.add_line((0., 350.), (20000., 350.))
        root = fixture.model.add_blockref('ROOT', (0., 0.), dxfattribs={'layer': layer})
        raw = fixture.rails(layer=layer, start=1., end=19999.)
        fixture.model.add_line((10000., 350.), (10000., 2000.), dxfattribs={'layer': 'S'})
        fixture.doc.saveas(fixture.path)
        mapping = {'W': 'waler', 'W2': 'waler_secondary', 'S': 'strut'}
        session = self.session()
        session.recognize(mapping)
        candidate, = (m for role, m in session.world_result.source_member_catalogue
                      if role == 'waler' and set(m.source_handles) == set(raw))
        return session, root.dxf.handle, candidate

    def session(self, **options):
        return DXFReviewWorkflow(DXFImporter(self.fixture.path).read(), self.fixture.path,
            support_design_enabled=True, support_design_version=2, **options)

    def test_fresh_cached_and_disk_keep_candidate_settings_and_original_blocker(self):
        fresh, root, candidate = self.fresh()
        key = elevation_identity('waler', candidate)
        settings = fresh.support_design_state.settings
        self.assertEqual(resolve_member_design(settings, 'waler', key).elevation_mm, 0)
        state = json.loads(json.dumps(fresh.serialize_review_state()))
        records = {row['identity']: row for row in state['center_elevations']['assignments']}
        self.assertEqual(records[key]['value_mm'], 0)
        baseline = copy.deepcopy(state)
        for cache in (fresh.world_result, None):
            with self.subTest(cached=cache is not None):
                resumed = self.session(initial_state=state, initial_world_result=cache, resume_review=True)
                if resumed.world_result is None:
                    resumed.recognize(fresh.layer_roles)
                current = resumed.world_result
                self.assertEqual(current.walers, fresh.world_result.walers)
                self.assertEqual(current.struts, fresh.world_result.struts)
                self.assertEqual(current.source_member_catalogue, fresh.world_result.source_member_catalogue)
                self.assertEqual(current.messages, fresh.world_result.messages)
                self.assertEqual(resumed.support_design_state.settings, settings)
                self.assertEqual(resumed.member_elevations.to_data(), fresh.member_elevations.to_data())
                self.assertEqual(len(current.walers), 1)
                self.assertEqual(current.walers[0].source_handles, (root,))
                self.assertTrue(any(m.code == 'WALER_LOOSE_SOURCE_AUTHORITY_UNRESOLVED'
                    and m.source_handles == candidate.source_handles for m in current.messages))
                self.assertFalse(resumed.completion_status().can_import)
                self.assertFalse(current.corner_brace_connections)
                self.assertEqual(state, baseline)

    def test_secondary_candidate_uses_saved_100_not_primary_zero(self):
        session, _root, candidate = self.fresh(layer='W2')
        key = elevation_identity('waler', candidate)
        self.assertEqual(resolve_member_design(session.support_design_state.settings, 'waler', key).elevation_mm, 100)
        self.assertEqual(session._elevation_state().reading('waler', candidate.id).value_mm, 100)
        resumed = self.session(initial_state=session.serialize_review_state(), resume_review=True)
        resumed.recognize(session.layer_roles)
        self.assertEqual(resumed.world_result.walers, session.world_result.walers)
        self.assertEqual(resumed.world_result.source_member_catalogue, session.world_result.source_member_catalogue)

    def test_legacy_missing_candidate_setting_is_not_initialized_on_resume(self):
        fresh, _root, candidate = self.fresh()
        key = elevation_identity('waler', candidate)
        state = fresh.serialize_review_state()
        state['center_elevations']['assignments'] = [r for r in state['center_elevations']['assignments'] if r['identity'] != key]
        state['support_design_settings']['assignments'] = [a for a in state['support_design_settings']['assignments'] if a['member_id'] != key]
        before = copy.deepcopy(state)
        resumed = self.session(initial_state=state, resume_review=True)
        resumed.recognize(fresh.layer_roles)
        self.assertIsNone(resolve_member_design(resumed.support_design_state.settings, 'waler', key).elevation_mm)
        self.assertNotIn(key, resumed.member_elevations.records)
        self.assertEqual(state, before)

    def test_ambiguous_manual_excluded_invalid_and_old_candidates_get_no_default(self):
        session, _root, original = self.fresh()
        candidate = replace(original, id='source:waler:X', source_handles=('X',))
        base = replace(session.world_result, walers=(), struts=(), braces=(), beams=(), corner_braces=(),
            source_member_catalogue=(('waler', candidate),),
            elevation_context=ElevationContext(initial_source_values=(('waler:X', 0),)))
        variants = (
            replace(base, source_member_catalogue=(('waler', candidate), ('waler', replace(candidate, id='other')))),
            replace(base, source_member_catalogue=(('waler', replace(candidate, selection_source='cad_manual')),)),
            replace(base, excluded_sources=(ExcludedSource('waler', ('X',)),)),
            replace(base, source_member_catalogue=(('waler', replace(candidate, end=candidate.start)),)),
            replace(base, source_member_catalogue=(('waler', replace(candidate, start=(float('nan'), 0.))),)),
            replace(base, layer_classification={'W': 'ignore'}),
            replace(base, elevation_context=ElevationContext()),
            replace(base, elevation_context=ElevationContext((ElevationRecord('waler:X', 'waler', 'waler:X',
                'primary_support', 0, status='requires_review'),), initial_source_values=(('waler:X', 0),))),
        )
        for index, world in enumerate(variants):
            with self.subTest(index=index):
                self.assertEqual(initialize_design_settings(world, MemberDesignSettings(), frozenset({'waler:X'})),
                                 MemberDesignSettings())
        self.assertEqual(initialize_design_settings(base, MemberDesignSettings(), frozenset()), MemberDesignSettings())
        self.assertEqual(len(initialize_design_settings(base, MemberDesignSettings(), frozenset({'waler:X'})).assignments), 1)

    def test_clear_projection_removes_candidate_value_without_mutating_input(self):
        session, _root, candidate = self.fresh()
        key = elevation_identity('waler', candidate)
        state = session._elevation_state()
        before = state.to_data()
        settings = replace(session.support_design_state.settings,
            assignments=tuple(a for a in session.support_design_state.settings.assignments if a.member_id != key))
        cleared = review_design_elevations(state, session.world_result, settings)
        self.assertNotIn(key, cleared.records)
        self.assertEqual(state.to_data(), before)

    def test_candidate_projection_never_overwrites_another_owner(self):
        session, root, candidate = self.fresh()
        key = elevation_identity('waler', candidate)
        owner = 'waler:' + root
        # An existing producer binding is not authority to write a second
        # candidate setting into the formal owner's record.
        state = session._elevation_state()
        state.records.pop(key)
        original = replace(state.records[owner], value_mm=-3000, status='requires_review', reason='protected')
        state.records[owner] = original
        world = replace(session.world_result, source_elevation_bindings=((key, owner),))
        projected = review_design_elevations(state, world, session.support_design_state.settings)
        self.assertEqual(projected.records[owner], original)
        self.assertNotIn(key, projected.records)

    def test_formal_catalogue_copy_is_once_and_other_roles_are_not_extended(self):
        session, _root, candidate = self.fresh()
        world = session.world_result
        eligible = frozenset('waler:' + h for _role, m in world.source_member_catalogue for h in m.source_handles)
        settings = initialize_design_settings(world, MemberDesignSettings(), eligible)
        self.assertEqual(len(settings.assignments), 2)
        other = replace(world, walers=(), struts=(), braces=(), beams=(), corner_braces=(),
            source_member_catalogue=(('strut', replace(world.struts[0], source_handles=('X',))),),
            elevation_context=ElevationContext(initial_source_values=(('strut:X', 0),)))
        self.assertEqual(initialize_design_settings(other, MemberDesignSettings(), frozenset({'strut:X'})),
                         MemberDesignSettings())

    def test_initialization_failure_does_not_publish_candidate_settings(self):
        session, _root, _candidate = self.fresh()
        world = session.world_result
        before = session.serialize_review_state()
        revision = session.revision
        # Use the real new-source path in a separate session so its first
        # assignment fails inside the existing prepared transaction.
        fresh = self.session()
        with patch('dxf_import.initial_design_settings.initialize_design_settings', side_effect=RuntimeError('abort')):
            with self.assertRaisesRegex(RuntimeError, 'abort'):
                fresh.recognize(session.layer_roles)
        self.assertIsNone(fresh.world_result)
        self.assertEqual(fresh.support_design_state.settings, MemberDesignSettings())
        self.assertEqual(fresh.member_elevations.records, {})
        self.assertEqual(session.serialize_review_state(), before)
        self.assertIs(session.world_result, world)
        self.assertEqual(session.revision, revision)


class LooseCandidateAuthorityPreservationTests(unittest.TestCase):
    def test_saved_candidate_value_cannot_skip_complete_source_conflict(self):
        def candidate(handles, method):
            return _Candidate((0., 175.), (20000., 175.), method, True, 350., 1., 'W',
                              set(handles), {'LINE'}, [], set(handles), [])
        full = candidate(('A',), 'parallel_edges_midline')
        loose = candidate(('B', 'C'), 'loose_line_widest')
        records = (ElevationRecord('waler:A', 'waler', 'waler:A', 'primary_support', 0),
                   ElevationRecord('waler:B|C', 'waler', 'waler:B|C', 'primary_support', 0))
        context = ElevationContext(records, preserved_subjects=frozenset(r.identity for r in records))
        kept, messages = _deduplicate_candidates((full, loose), 'waler', GeometryTolerances(), elevation_context=context)
        self.assertEqual(kept, [full])
        self.assertEqual([(m.code, m.source_handles) for m in messages],
                         [('WALER_LOOSE_SOURCE_AUTHORITY_UNRESOLVED', ('B', 'C'))])
        self.assertEqual(full.handles, {'A'})
        self.assertEqual(loose.handles, {'B', 'C'})
        # Different valid elevations remain distinct engineering facts; this
        # check must not become a geometry-only cross-elevation rejection.
        other = replace(context, records=(records[0], replace(records[1], value_mm=100)))
        kept, messages = _deduplicate_candidates((full, loose), 'waler', GeometryTolerances(), elevation_context=other)
        self.assertEqual(kept, [full, loose])
        self.assertFalse(messages)
        hatch = candidate(('A',), 'hatch_rc_outline_axis')
        _kept, messages = _deduplicate_candidates((hatch, loose), 'waler', GeometryTolerances(), elevation_context=context)
        self.assertFalse(any(m.code == 'WALER_LOOSE_SOURCE_AUTHORITY_UNRESOLVED' for m in messages))
